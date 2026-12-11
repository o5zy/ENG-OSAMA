import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from catalog import *
from settings import get_language, set_language
from unittest.mock import patch
class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"db.sqlite"
        self.data=dict(kind="lecture",university=["جامعة تكريت","University of Tikrit"],year=4,term=1,subject=["الستيل","Steel"],title=["محاضرة 1","Lecture 1"],medium="document",value="test-file-id")
    def tearDown(self):
        self.temp.cleanup()
    def test_existing_preferences(self):
        set_language(9,"en",self.db)
        save_material(self.data,db=self.db)
        self.assertEqual(get_language(9,self.db),"en")
    def test_empty(self):
        text,buttons=catalog_view("lib:l:u:0","ar",self.db)
        self.assertIn("لا يوجد",text)
        self.assertEqual(len(buttons),1)
    def test_full_path_both_languages(self):
        mid=save_material(self.data,db=self.db)
        for lang in ("ar","en"):
            link="lib:l:u:0"
            for step in (":y:",":t:",":s:",":m:","get:"):
                _,buttons=catalog_view(link,lang,self.db)
                links=[b for _,b in buttons if step in b]
                if step==":t:": link=links[3]
                else: link=links[0]
                self.assertLessEqual(len(link.encode()),64)
            self.assertEqual(link,f"get:{mid}")
        self.assertEqual(get_material(mid,self.db)["value"],"test-file-id")
        self.assertIn("No published",catalog_view("lib:e:u:0","en",self.db)[0])
    def test_edit_delete_duplicate(self):
        mid=save_material(self.data,db=self.db)
        with self.assertRaises(sqlite3.IntegrityError): save_material(self.data,db=self.db)
        self.data.update(kind="exam",title=["امتحان","Exam"])
        self.assertEqual(save_material(self.data,mid,self.db),mid)
        self.assertEqual(get_material(mid,self.db)["section"],"e")
        self.assertTrue(delete_material(mid,self.db))
        self.assertFalse(delete_material(mid,self.db))
        self.assertIsNone(get_material(mid,self.db))
    def test_pagination(self):
        for i in range(10):
            data=dict(self.data,title=[str(i),str(i)])
            save_material(data,db=self.db)
        text,buttons=catalog_view("lib:l:m:1:0","en",self.db)
        self.assertEqual(sum(b.startswith("get:") for _,b in buttons),8)
        self.assertIn("lib:l:m:1:1",[b for _,b in buttons])
        text,buttons=catalog_view("lib:l:m:1:1","en",self.db)
        self.assertEqual(sum(b.startswith("get:") for _,b in buttons),2)
    def test_link_validation(self):
        for value in ("http://example.org","https://user:pass@example.org","javascript:alert(1)","https://","https://x/y z"):
            self.assertFalse(valid_link(value))
        self.assertTrue(valid_link("https://example.org/course"))
        self.data.update(kind="video")
        with self.assertRaises(ValueError): save_material(self.data,db=self.db)
        self.data.update(medium="link",value="https://example.org/course")
        self.assertTrue(save_material(self.data,db=self.db))
    def test_malformed_routes(self):
        for r in ("lib", "lib:z:u:0","lib:l:u:-1","lib:l:y:999","lib:l:m:1:9999999999999999999"):
            self.assertEqual(catalog_view(r,"ar",self.db)[1],[("↩ القائمة الرئيسية","page:home")])
if __name__=="__main__": unittest.main()
