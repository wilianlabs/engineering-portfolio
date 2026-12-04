"""Naive Bayes multinomial didático, versão 1.0.0, somente biblioteca padrão."""
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

LABELS = ['positivo', 'neutro', 'negativo']
VERSION = '1.0.0'


def tokens(text):
    clean = ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))
    words = re.findall(r'[a-z]+', clean)
    return words + [a+'_'+b for a,b in zip(words, words[1:])]


def fit(training):
    counts = {label: Counter(t for phrase in training[label] for t in tokens(phrase)) for label in LABELS}
    vocab = sorted(set().union(*(set(c) for c in counts.values())))
    if not vocab or any(not training[label] for label in LABELS):
        raise ValueError('Treino deve conter texto e as três classes.')
    return {'version': VERSION, 'alpha': 1.0, 'labels': LABELS, 'vocabulary': vocab,
            'counts': {label: dict(counts[label]) for label in LABELS},
            'totals': {label: sum(counts[label].values()) for label in LABELS},
            'documents': {label: len(training[label]) for label in LABELS}}


def predict(model, text):
    if not isinstance(text, str) or not text.strip() or len(text) > 1000:
        raise ValueError('Informe uma avaliação com 1 a 1000 caracteres.')
    features = tokens(text)
    if not features:
        raise ValueError('Informe texto com palavras.')
    vocab = set(model['vocabulary'])
    known = Counter(t for t in features if t in vocab)
    scores = {}
    for label in LABELS:
        score = math.log(model['documents'][label]/sum(model['documents'].values()))
        total = model['totals'][label] + model['alpha']*len(vocab)
        for term,n in known.items():
            score += n*math.log((model['counts'][label].get(term,0)+model['alpha'])/total)
        scores[label] = score
    peak = max(scores.values())
    exponentials = {label: math.exp(score-peak) for label,score in scores.items()}
    normalized = {label: value/sum(exponentials.values()) for label,value in exponentials.items()}
    label = max(LABELS, key=lambda c: (normalized[c], c=='neutro'))
    coverage = sum(known.values())/len(features)
    warning = 'Nenhum termo conhecido: resultado sem evidência lexical.' if not known else ('Vocabulário pouco coberto; revisão recomendada.' if coverage < .35 else 'Revise ironia, negação e contexto antes de usar.')
    return {'label': label, 'scores': normalized, 'coverage': coverage, 'warning': warning}


def evaluate(model, evaluation):
    matrix = {actual: {predicted: 0 for predicted in LABELS} for actual in LABELS}
    errors = []
    for actual in LABELS:
        for text in evaluation[actual]:
            result = predict(model,text)
            matrix[actual][result['label']] += 1
            if result['label'] != actual:
                errors.append({'text': text, 'expected': actual, 'predicted': result['label']})
    total = sum(sum(row.values()) for row in matrix.values())
    per_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        precision = tp/max(1,sum(matrix[actual][label] for actual in LABELS))
        recall = tp/max(1,sum(matrix[label].values()))
        per_class[label] = {'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0}
    return {'n':total,'accuracy':sum(matrix[x][x] for x in LABELS)/total,
            'macro_f1':sum(x['f1'] for x in per_class.values())/3,
            'baseline_majority_accuracy':len(evaluation[max(LABELS,key=lambda c:model['documents'][c])])/total,
            'confusion_actual_rows':matrix,'per_class':per_class,'errors':errors,
            'scope':'Avaliação sintética didática; não estima desempenho em clientes reais.'}


def train():
    root = Path(__file__).parent
    raw = (root/'corpus.json').read_bytes()
    corpus = json.loads(raw)
    training = {' '.join(tokens(t)) for phrases in corpus['train'].values() for t in phrases}
    evaluation = {' '.join(tokens(t)) for phrases in corpus['evaluation'].values() for t in phrases}
    if training & evaluation:
        raise ValueError('Texto duplicado entre treino e avaliação.')
    model = fit(corpus['train'])
    model['corpus_sha256'] = hashlib.sha256(raw).hexdigest()
    model['origin'] = corpus['origin']
    report = evaluate(model,corpus['evaluation'])
    report['corpus_sha256'] = model['corpus_sha256']
    (root/'model.json').write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf-8')
    (root/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    train()
