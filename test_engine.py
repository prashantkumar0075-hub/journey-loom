import unittest
from engine import *
class Checks(unittest.TestCase):
    def test_boundaries(self):
        for consent,push,t in product([True,False,None,'true',1],[True,False,None],[0,1,2,3,None,-1]):
            with self.subTest(consent=consent,push=push,t=t):
                p=dict(profiles()[1],EmailConsent=consent,PushConsent=push,Touches7d=t)
                self.assertEqual(next(plan([p],{})).get('channel'),('Email' if consent is True else 'Push' if push is True else None) if t in (0,1) else None)
    def test_duplicates(self):
        p=profiles()[1]
        self.assertTrue(all('hold' in e for e in plan([p,dict(p,EmailConsent=False)],{})))
    def test_segments(self):
        for d,s in [(89,'Repeat'),(90,'Winback'),(-1,None),(None,None)]:
            self.assertEqual(next(plan([dict(profiles()[1],DaysSinceOrder=d)],{})).get('segment'),s)
    def test_withdrawal(self):
        r=replay()
        self.assertEqual(r['second'][1]['hold'],'Consent hold')
        self.assertIn('channel',r['pilot'][1])
    def test_weak(self):
        self.assertEqual(analyse(replay()['events'][:10]),{})
        self.assertEqual(analyse([]),{})
    def test_duplicate_event(self):
        with self.assertRaises(ValueError): analyse(replay()['events'][:1]*2)
    def test_replay(self):
        r=replay()
        self.assertEqual(r,replay())
        self.assertNotIn('Winback',r['learning'])
        self.assertEqual(r['learning']['Welcome']['choice'],1)
        self.assertEqual(len(r['second']),360)
        self.assertEqual(list(plan(profiles()[::-1],{}))[::-1],r['pilot'])
    def test_reversal(self):
        events=replay()['events']
        self.assertEqual(analyse([dict(e,click=not e['click']) for e in events])['Welcome']['choice'],0)

from workbench import consume
class WorkbenchTests(unittest.TestCase):
    def test_export(self):
        r=consume(Path('planner.txt').read_text())
        self.assertEqual(sum(x.get('arm')!=y.get('arm') for x,y in zip(r['control'],r['second'])),55)
        self.assertEqual(Counter(x.get('channel','Held') for x in r['second']),dict(Email=311,Push=21,Held=28))
    def test_reject(self):
        raw=Path('planner.txt').read_text()
        for a,b in [('CEDAR','ORCHID'),('726','727'),('Hold','Email'),('TEST','A'),('TEST','B'),('{"record"','{"record":"wrong","record"'),('Assistant:',''),('Winback','Other')]:
            with self.subTest(a=a,b=b),self.assertRaises(ValueError): consume(raw.replace(a,b))
