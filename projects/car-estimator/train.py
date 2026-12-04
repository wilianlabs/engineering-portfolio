"""Regressão ridge em log-preço, transformação ajustada somente no treino."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import numpy as np

ROOT=Path(__file__).parent
CATEGORIES=['manufacturer','condition','fuel','transmission','type','drive']


def rows():
    with (ROOT/'sample.csv').open(encoding='utf-8',newline='') as file:
        return [{**r,'year':int(r['year']),'price':float(r['price'])} for r in csv.DictReader(file)]


def group(row):
    # Mesma descrição básica de veículo permanece no mesmo lado da separação.
    return '|'.join(str(row[key]).strip().lower() for key in ['year','manufacturer','model']+CATEGORIES[1:])


def split(data):
    train=[];test=[]
    for row in data:
        bucket=int(hashlib.sha256(('42|'+group(row)).encode()).hexdigest()[:8],16)%5
        (test if bucket==0 else train).append(row)
    if not train or not test:
        raise ValueError('Separação sem exemplos suficientes.')
    return train,test


def fit_transform(training):
    years=np.array([r['year'] for r in training],dtype=float)
    categories={key:sorted(value for value,n in Counter(r[key] for r in training).items() if n>=5) for key in CATEGORIES}
    return {'mean_year':float(years.mean()),'std_year':max(float(years.std()),1),
            'year_min':int(years.min()),'year_max':int(years.max()),'categories':categories,
            'known':{key:sorted(set(r[key] for r in training)) for key in CATEGORIES}}


def vector(row,transform):
    year=(float(row['year'])-transform['mean_year'])/transform['std_year']
    values=[1.,year,year*year]
    for key in CATEGORIES:
        options=transform['categories'][key]
        values.extend(1. if row[key]==option else 0. for option in options)
        values.append(1. if row[key] not in options else 0.)
    return values


def fit(training):
    transform=fit_transform(training)
    matrix=np.array([vector(row,transform) for row in training])
    target=np.log1p([row['price'] for row in training])
    penalty=np.eye(matrix.shape[1])*10.;penalty[0,0]=0
    coefficients=np.linalg.solve(matrix.T@matrix+penalty,matrix.T@target)
    return {'version':'1.0.0','method':'Ridge log-preço; alpha=10 fixo','transform':transform,
            'coefficients':coefficients.tolist(),'baseline_median_usd':float(np.median([r['price'] for r in training]))}


def predict(model,row,validate=True):
    transform=model['transform']
    if validate:
        try:
            year=float(row['year'])
            if not math.isfinite(year) or year!=int(year) or not transform['year_min']<=year<=transform['year_max']:
                raise ValueError('Ano fora do intervalo de treinamento.')
            for key in CATEGORIES:
                if row[key] not in transform['known'][key]:
                    raise ValueError('Categoria desconhecida: '+key)
        except (KeyError,TypeError) as error:
            raise ValueError('Informe todos os campos do veículo.') from error
    raw=float(np.array(vector(row,transform))@np.array(model['coefficients']))
    return max(0.,float(np.expm1(min(raw,20))))


def train():
    data=rows();training,test=split(data);model=fit(training)
    predicted=[predict(model,row,validate=False) for row in test]
    errors=np.abs(np.array(predicted)-np.array([r['price'] for r in test]))
    baseline=np.abs(np.array([r['price'] for r in test])-model['baseline_median_usd'])
    largest=sorted(zip(test,predicted,errors),key=lambda x:x[2],reverse=True)[:5]
    report={'train_n':len(training),'test_n':len(test),'groups_overlap':len({group(r) for r in training}&{group(r) for r in test}),
            'mae_usd':float(errors.mean()),'baseline_mae_usd':float(baseline.mean()),'median_absolute_error_usd':float(np.median(errors)),
            'p90_absolute_error_usd':float(np.quantile(errors,.9)),
            'largest_errors':[{'id':r['id'],'year':r['year'],'manufacturer':r['manufacturer'],'actual_usd':r['price'],'predicted_usd':round(p,2),'absolute_error_usd':round(float(e),2)} for r,p,e in largest],
            'test_ids':[r['id'] for r in test],
            'scope':'Avaliação interna histórica por grupos de descrição; não é preço de mercado atual, avaliação brasileira ou valor de transação.'}
    model['sample_sha256']=hashlib.sha256((ROOT/'sample.csv').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    report['sample_sha256']=model['sample_sha256']
    (ROOT/'model.json').write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='test_ids'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    train()
