import copy
import unittest
import numpy as np
from train import rows,split,group,fit,fit_transform,predict,vector


class TrainingTests(unittest.TestCase):
    def test_group_split_and_training_only_transform(self):
        training,test=split(rows())
        self.assertFalse({group(r) for r in training}&{group(r) for r in test})
        first=fit_transform(training)
        replica={**training[0],'id':'replica','price':training[0]['price']+100}
        new_train,new_test=split(training+test+[replica])
        self.assertIn(replica,new_train)
        self.assertNotIn(replica,new_test)
        self.assertEqual(first['mean_year'],float(np.mean([r['year'] for r in training])))
        unseen={**training[0],'manufacturer':'desconhecida'}
        self.assertEqual(len(vector(unseen,first)),len(vector(training[0],first)))

    def test_prediction_validation_baseline_and_no_mutation(self):
        training,test=split(rows());model=fit(training);before=copy.deepcopy(model)
        value=predict(model,training[0]);self.assertTrue(np.isfinite(value));self.assertGreaterEqual(value,0)
        self.assertEqual(model['baseline_median_usd'],float(np.median([r['price'] for r in training])))
        for change in [{'year':float('nan')},{'year':3000},{'manufacturer':'nova_marca'}]:
            with self.assertRaises(ValueError):
                predict(model,{**training[0],**change})
        self.assertEqual(model,before)


if __name__=='__main__':
    unittest.main()
