"""Smoke tests that do not require model weights."""
import json,unittest
from assistant import Index,ROOT,terms
class IndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.index=Index()
    def test_document(self):self.assertEqual(self.index.page_count,214);self.assertGreater(len(self.index.passages),200)
    def test_pages_valid(self):
        for x in self.index.passages:self.assertTrue(1<=x.page<=self.index.page_count)
    def test_recall(self):
        rows=json.loads((ROOT/'data/questions.json').read_text())
        known=[x for x in rows if x['gold_pages']]
        self.assertEqual(len(known),20)
        hits=sum(bool({p.page for p,s in self.index.retrieve(r['question'])}&set(r['gold_pages'])) for r in known)
        self.assertGreaterEqual(hits,18)
        print(f"Gold-page retrieval hits: {hits}/{len(known)} (not generation accuracy)")
    def test_unknown_terms(self):self.assertEqual(self.index.retrieve("zzzyyyyyxxx"),[])
if __name__=='__main__':unittest.main()
