"""Busca lexical e semântica latente, versão 1.0.0."""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
import numpy as np

ROOT=Path(__file__).parent
STOP=set('a o as os de da do das dos e em um uma para por com que se ao na no nas nos ou mais sua seu suas seus uma nao ser pode depois mesmo apenas'.split())


def tokens(text):
    normalized=''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))
    return [word for word in re.findall(r'[a-z]{2,}',normalized) if word not in STOP]


def sources(imports=None):
    docs=[{'id':path.name,'title':path.stem,'text':path.read_text(encoding='utf-8')} for path in sorted((ROOT/'documents').glob('*.md'))]
    return docs+(imports or [])


def chunks(documents):
    result=[]
    if not 1<=len(documents)<=30:
        raise ValueError('Use de 1 a 30 documentos.')
    for doc in documents:
        if not isinstance(doc.get('text'),str) or not doc['text'].strip() or len(doc['text'])>20000:
            raise ValueError('Documento deve ter de 1 a 20000 caracteres.')
        paragraphs=re.split(r'\n\s*\n',doc['text'])
        index=0
        for paragraph in paragraphs:
            if paragraph.strip().startswith('#') and '\n' not in paragraph.strip():
                continue
            words=paragraph.split()
            for start in range(0,len(words),100):
                text=' '.join(words[start:start+120])
                if not tokens(text):
                    continue
                index+=1
                result.append({'id':f"{doc['id']}#{index}",'source':doc['id'],'title':doc['title'],'text':text})
                if start+120>=len(words):
                    break
    if not result or len(result)>200:
        raise ValueError('A coleção precisa produzir entre 1 e 200 trechos.')
    return result


def build(documents,dimensions=6):
    parts=chunks(documents)
    counts=[Counter(tokens(part['text'])) for part in parts]
    allterms=Counter(t for row in counts for t in row)
    vocabulary=sorted(t for t,n in allterms.most_common(4000))
    positions={term:i for i,term in enumerate(vocabulary)}
    idf=np.array([np.log((1+len(parts))/(1+allterms[term]))+1 for term in vocabulary])
    matrix=np.zeros((len(parts),len(vocabulary)))
    for row,count in enumerate(counts):
        for term,n in count.items():
            if term in positions:
                matrix[row,positions[term]]=(1+np.log(n))*idf[positions[term]]
    norms=np.linalg.norm(matrix,axis=1,keepdims=True)
    matrix=np.divide(matrix,norms,out=np.zeros_like(matrix),where=norms>0)
    _,singular,vt=np.linalg.svd(matrix,full_matrices=False)
    k=min(dimensions,len(singular))
    basis=vt[:k].T
    embedded=matrix@basis
    canonical=json.dumps(documents,ensure_ascii=False,sort_keys=True)
    return {'version':'1.0.0','method':'TF-IDF + LSA/SVD','dimensions':k,'vocabulary':vocabulary,'idf':idf.tolist(),
            'lexical':matrix.tolist(),'basis':basis.tolist(),'embedded':embedded.tolist(),'chunks':parts,
            'source_sha256':hashlib.sha256(canonical.encode()).hexdigest()}


def search(index,query,mode='semantic',limit=5):
    if not isinstance(query,str) or not query.strip() or len(query)>500:
        raise ValueError('Consulta deve ter de 1 a 500 caracteres.')
    if mode not in ['semantic','lexical']:
        raise ValueError('Modo inválido.')
    positions={term:i for i,term in enumerate(index['vocabulary'])}
    queryvector=np.zeros(len(positions))
    for term,n in Counter(tokens(query)).items():
        if term in positions:
            i=positions[term];queryvector[i]=(1+np.log(n))*index['idf'][i]
    if not np.linalg.norm(queryvector):
        return []
    queryvector/=np.linalg.norm(queryvector)
    vectors=np.array(index['lexical'])
    if mode=='semantic':
        queryvector=queryvector@np.array(index['basis'])
        vectors=np.array(index['embedded'])
    denominator=np.linalg.norm(vectors,axis=1)*np.linalg.norm(queryvector)
    scores=np.divide(vectors@queryvector,denominator,out=np.zeros(len(vectors)),where=denominator>1e-12)
    order=sorted(range(len(scores)),key=lambda i:(-float(scores[i]),index['chunks'][i]['id']))
    return [{**index['chunks'][i],'score':round(float(scores[i]),6)} for i in order if scores[i]>1e-8][:limit]


def evaluate(index):
    queries=[('resgatar documentos excluídos','backup.md'),('trabalho assíncrono execução posterior','filas.md'),
             ('duas visitas no mesmo horário','agenda.md'),('quem pode consultar pedidos de outra pessoa','acesso.md'),
             ('confirmar valor pago pelo provedor','pagamento.md'),('datas ambíguas e células vazias','planilhas.md')]
    rows=[]
    for query,expected in queries:
        results={mode:search(index,query,mode) for mode in ['lexical','semantic']}
        rows.append({'query':query,'expected_source':expected,**{mode:[{'source':r['source'],'score':r['score']} for r in found] for mode,found in results.items()}})
    return {'scope':'Consultas didáticas fixas; ranking por trecho, documentos podem se repetir. Glossário também pode ser relevante.',
            'queries':rows,'top1':{mode:sum(bool(r[mode]) and r[mode][0]['source']==r['expected_source'] for r in rows)/len(rows) for mode in ['lexical','semantic']}}


if __name__=='__main__':
    index=build(sources());report=evaluate(index)
    (ROOT/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
