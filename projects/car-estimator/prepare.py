"""Obtém a amostra pública licenciada e gera CSV selecionado, sem localização ou contato."""
import csv
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT=Path(__file__).parent
URL='https://zenodo.org/api/records/15006920/files/cars-1k.json/content'
MD5='73eb7d97d047be14a49aa4c29b03dadd'
FIELDS=['id','year','manufacturer','model','condition','fuel','transmission','type','drive','price']


def prepare():
    cache=ROOT/'data/cars-1k.json'
    if cache.exists():
        raw=cache.read_bytes()
    else:
        raw=urllib.request.urlopen(URL,timeout=45).read(1_000_000)
    if hashlib.md5(raw).hexdigest()!=MD5:
        raise ValueError('Checksum da fonte diverge; não substituir a amostra sem revisão.')
    source=json.loads(raw)
    selected=[]
    rejected=0
    seen=set()
    for row in source['cases']:
        try:
            value={key:row[key] for key in FIELDS}
            if not 1950<=int(value['year'])<=2025 or not 500<=float(value['price'])<=200000:
                raise ValueError('Fora do escopo.')
            if any(not str(value[key]).strip() for key in FIELDS):
                raise ValueError('Ausência.')
            signature=tuple(str(value[key]) for key in FIELDS if key!='id')
            if signature in seen:
                rejected+=1
                continue
            seen.add(signature);selected.append(value)
        except (KeyError,ValueError,TypeError):
            rejected+=1
    with (ROOT/'sample.csv').open('w',encoding='utf-8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=FIELDS);writer.writeheader();writer.writerows(selected)
    info={'source_url':URL,'source_md5':MD5,'source_sha256':hashlib.sha256(raw).hexdigest(),
          'raw_rows':len(source['cases']),'selected_rows':len(selected),'rejected_or_duplicate':rejected,
          'selected_fields':FIELDS,'license':'CC BY 4.0','doi':'10.5281/zenodo.15006920',
          'creator':'Guillermo Jimenez-Diaz','publication':'2025-03-11','currency':'USD',
          'scope':'Amostra curada de anúncios usados nos EUA. Preços anunciados, sem datas individuais ou quilometragem nesta seleção.'}
    (ROOT/'provenance.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(info,ensure_ascii=False))


if __name__=='__main__':
    prepare()
