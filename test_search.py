import tempfile,unittest
from pathlib import Path
from catalog import save_material,delete_material
from moderation import submit,review,rename
from library_search import *

class SearchTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.db"
        self.data=dict(kind="lecture",university=["جامعة تكريت","University of Tikrit"],year=4,term=1,subject=["تصميم السّتيل","Steel Design"],title=["المحاضرة الأولى","Lecture 1"],medium="document",value="fake-id")
        self.mid=save_material(self.data,db=self.db)
    def tearDown(self): self.temp.cleanup()
    def add(self,**changes):
        return save_material(dict(self.data,**changes),db=self.db)
    def lookup(self,q="",**kw): return search_library(q,db=self.db,**kw)
    def test_normalization_and_bilingual(self):
        for q in ["STEEL DESIGN","ستيل","السَّتِيل","المحاضرة الاولى","lecture ١","تكريت Steel","Tikrit ستيل","محاضرات","المرحلة الرابعة"]:
            with self.subTest(q=q):
                n,rows=self.lookup(q)
                self.assertEqual(n,1)
                self.assertEqual(rows[0]["id"],self.mid)
        self.assertEqual(normalize("إِختِبَار ـ ٢"),"اختبار 2")
    def test_filters(self):
        other=self.add(kind="exam",university=["جامعة بغداد","University of Baghdad"],year=3,term=2,title=["امتحان","Exam"],value="other")
        self.assertEqual(self.lookup("steel",kind="exam")[1][0]["id"],other)
        self.assertEqual(self.lookup("steel",year=4,term=1)[0],1)
        self.assertEqual(self.lookup("steel",year=4,term=2)[0],0)
        uid=self.lookup("Baghdad")[1][0]["university_id"]
        self.assertEqual(self.lookup(university=uid,kind="exam")[0],1)
        self.assertEqual(self.lookup(university=uid,kind="lecture")[0],0)
        self.assertEqual(len(published_universities(db=self.db)),2)
    def test_rank_and_pages(self):
        exact=self.add(title=["ستيل","Steel Design"],value="exact")
        for i in range(10): self.add(title=[f"محاضرة {i}",f"Other {i}"],value=str(i))
        n,rows=self.lookup("Steel Design")
        self.assertEqual(n,12)
        self.assertEqual(rows[0]["id"],exact)
        p2=self.lookup("Steel Design",page=1)[1]
        p3=self.lookup("Steel Design",page=2)[1]
        self.assertEqual([len(rows),len(p2),len(p3)],[5,5,2])
        self.assertEqual(len({r["id"] for r in rows+p2+p3}),12)
    def test_live_updates_and_pending(self):
        payload=dict(self.data,title=["هيدروليك","Hydraulics"],value="test-pending")
        sid=submit(123,payload,db=self.db)
        self.assertEqual(self.lookup("Hydraulics")[0],0)
        mid=review(sid,True,db=self.db)["material_id"]
        self.assertEqual(self.lookup("Hydraulics")[0],1)
        uid=self.lookup("Hydraulics")[1][0]["university_id"]
        rename("u",uid,["جامعة جديدة","New University"],db=self.db)
        self.assertEqual(self.lookup("New University")[0],2)
        delete_material(mid,db=self.db)
        self.assertEqual(self.lookup("Hydraulics")[0],0)
    def test_safe_and_empty(self):
        self.assertEqual(self.lookup("unrelated xyz")[0],0)
        self.assertEqual(self.lookup("steel' OR 1=1 --")[0],0)
        for q in ["%","_", "a"*121," ".join(str(i) for i in range(13))]:
            with self.assertRaises(ValueError): self.lookup(q)
        self.assertEqual(self.lookup()[0],1)
        with self.assertRaises(ValueError): self.lookup(kind="bad")
        with self.assertRaises(ValueError): self.lookup(page=-1)
if __name__=="__main__":unittest.main()
