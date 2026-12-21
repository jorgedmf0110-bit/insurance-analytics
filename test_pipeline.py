import unittest
import pandas as pd
import sqlite3
from pipeline import clean,run

class Checks(unittest.TestCase):
    def test_conflict(self):
        with self.assertRaises(ValueError):
            clean(pd.DataFrame({'id':[1,1],'eur':[1,2]}))

    def test_clean(self):
        df=pd.DataFrame({'id':[1,1,2,3],'province':[' madrid ',' madrid ',None,None],'eur':[1,1,0,2]})
        ok,bad=clean(df)
        self.assertEqual(list(ok.province),['Madrid','Unknown'])
        self.assertEqual(list(bad.id),[2])

    def test_replay(self):
        run()
        first=pd.read_csv('reports/monthly.csv')
        run()
        pd.testing.assert_frame_equal(first,pd.read_csv('reports/monthly.csv'))
        with sqlite3.connect('data/insurance.db') as db:
            self.assertEqual(db.execute("SELECT sum(lost) FROM gold WHERE event='change'").fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM monthly WHERE change IS NULL').fetchone()[0],2)
