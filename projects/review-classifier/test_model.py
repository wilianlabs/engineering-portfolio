import copy
import json
import unittest
from pathlib import Path
from model import fit, predict, tokens, evaluate


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.corpus=json.loads((Path(__file__).parent/'corpus.json').read_text(encoding='utf-8'))
        self.model=fit(self.corpus['train'])

    def test_split_and_vocabulary_do_not_leak(self):
        train={' '.join(tokens(t)) for group in self.corpus['train'].values() for t in group}
        held={' '.join(tokens(t)) for group in self.corpus['evaluation'].values() for t in group}
        self.assertFalse(train & held)
        self.assertNotIn('centimetros',self.model['vocabulary'])
        before=copy.deepcopy(self.model)
        result=evaluate(self.model,self.corpus['evaluation'])
        self.assertEqual(result['n'],24)
        self.assertEqual(self.model,before)
        self.assertTrue(result['errors'])

    def test_outputs_unknown_words_and_validation(self):
        for text,label in [('Atendimento excelente e equipe atenciosa','positivo'),('Atendimento péssimo e equipe grosseira','negativo'),('A caixa contém duas peças','neutro')]:
            result=predict(self.model,text)
            self.assertEqual(result['label'],label)
            self.assertAlmostEqual(sum(result['scores'].values()),1)
        result=predict(self.model,'xilogravura zqxw')
        self.assertEqual(result['coverage'],0)
        self.assertIn('sem evidência',result['warning'])
        for value in ['',None,'x'*1001,'12345']:
            with self.assertRaises(ValueError):
                predict(self.model,value)


if __name__ == '__main__':
    unittest.main()
