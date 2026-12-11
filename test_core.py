import tempfile
import unittest
from pathlib import Path
from ui import view, MENUS, OPTIONS
from settings import get_language, set_language
class CoreTests(unittest.TestCase):
    def test_menu_routes(self):
        for lang in ("ar","en"):
            for page in MENUS:
                msg, buttons = view(page,lang)
                self.assertTrue(msg)
                self.assertTrue(buttons)
                for label, data in buttons:
                    self.assertLessEqual(len(data.encode()),64)
                    self.assertTrue(label)
                    if data.startswith("page:"):
                        self.assertIn(data[5:],MENUS)
                    elif data.startswith("item:"):
                        self.assertIn(data.split(":")[2],[r[0] for r in OPTIONS[page]])
                        self.assertEqual(view(data,lang)[1][0][1],"page:"+page)
    def test_language_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"data"/"test.db"
            self.assertEqual(get_language(1,db),"ar")
            set_language(1,"en",db)
            self.assertEqual(get_language(1,db),"en")
            self.assertEqual(get_language(2,db),"ar")
            set_language(1,"ar",db)
            self.assertEqual(get_language(1,db),"ar")
            with self.assertRaises(ValueError): set_language(1,"bad",db)
    def test_unknown(self):
        self.assertEqual(view("unknown","ar"),view("home","ar"))
if __name__=="__main__":
    unittest.main()
