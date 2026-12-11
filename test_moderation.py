import sqlite3,tempfile,unittest
from pathlib import Path
from moderation import *
from catalog import get_material,admin_items,catalog_view,save_material

class ModerationTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"db.sqlite"
        self.data=dict(kind="lecture",university=["جامعة تكريت","University of Tikrit"],year=4,term=1,subject=["الستيل","Steel"],title=["محاضرة 1","Lecture 1"],medium="document",value="test-file-id")
    def tearDown(self): self.temp.cleanup()
    def test_pending_private_then_approval(self):
        sid=submit(1,self.data,self.db)
        self.assertEqual(len(admin_items(db=self.db)),0)
        self.assertEqual(list_submissions(uid=2,db=self.db),[])
        self.assertEqual(list_submissions(uid=1,db=self.db)[0]["status"],"pending")
        result=review(sid,True,self.db)
        self.assertEqual(get_material(result["material_id"],self.db)["value"],"test-file-id")
        self.assertEqual(get_submission(sid,self.db)["status"],"approved")
        self.assertIsNone(review(sid,True,self.db))
        self.assertEqual(len(admin_items(db=self.db)),1)
    def test_rejection(self):
        sid=submit(1,self.data,self.db)
        self.assertIsNotNone(review(sid,False,self.db))
        self.assertEqual(get_submission(sid,self.db)["status"],"rejected")
        self.assertIsNone(review(sid,True,self.db))
        self.assertFalse(admin_items(db=self.db))
    def test_duplicate_rollback(self):
        save_material(self.data,db=self.db)
        sid=submit(1,self.data,self.db)
        with self.assertRaises(sqlite3.IntegrityError): review(sid,True,self.db)
        self.assertEqual(get_submission(sid,self.db)["status"],"pending")
        self.assertEqual(len(admin_items(db=self.db)),1)
    def test_limits(self):
        submit(1,self.data,self.db)
        with self.assertRaises(ValueError): submit(1,self.data,self.db)
        for i in range(4): submit(1,dict(self.data,title=[str(i),str(i)]),self.db)
        with self.assertRaises(ValueError): submit(1,dict(self.data,title=["6","6"]),self.db)
        self.assertEqual(len(list_submissions(uid=1,db=self.db)),5)
        self.assertTrue(submit(2,self.data,self.db))
    def test_renaming(self):
        mid=save_material(self.data,db=self.db)
        u=classifications("u",db=self.db)[0]; s=classifications("s",db=self.db)[0]
        self.assertTrue(rename("u",u["id"],["جامعة اختبار","Test U"],self.db))
        self.assertTrue(rename("s",s["id"],["مادة اختبار","Test S"],self.db))
        self.assertEqual(admin_items(db=self.db)[0]["university"],"جامعة اختبار")
        self.assertEqual(admin_items(db=self.db)[0]["subject"],"مادة اختبار")
        self.assertIsNotNone(get_material(mid,self.db))
        self.assertEqual(stats(self.db),[1,1,1,0])
if __name__=="__main__": unittest.main()
