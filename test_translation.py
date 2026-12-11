import os,sys,json,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
import glossary,translation_engine as engine
from settings import BASE

class GlossaryTests(unittest.TestCase):
    def test_dictionary_size_and_structure(self):
        self.assertEqual(len(glossary.ENTRIES),182)
        self.assertEqual(set(e["field"] for e in glossary.ENTRIES),set(glossary.FIELDS))
        self.assertTrue(all(e["en"] and e["ar"] for e in glossary.ENTRIES))
    def test_exact_bilingual_and_aliases(self):
        for q in ["Shear force","قوّة القص","قوة القص"]:
            self.assertEqual(glossary.exact(q)[0]["en"],"Shear force")
        self.assertEqual(glossary.exact("رفت")[0]["en"],"Raft foundation")
        self.assertEqual(glossary.exact("CBR")[0]["en"],"California bearing ratio")
        self.assertEqual(len(glossary.exact("PI")),2)
    def test_category_and_hints(self):
        self.assertTrue(glossary.lookup("bearing","soil"))
        self.assertFalse(glossary.lookup("bearing capacity","survey"))
        terms=[e["en"] for e in glossary.hints("The beam has a bending moment and shear force.")]
        self.assertIn("Bending moment",terms)
        self.assertIn("Shear force",terms)
        self.assertNotIn("Beam",[e["en"] for e in glossary.hints("a beaming light")])
        self.assertEqual(glossary.lookup("zzzznonexistent"),[])

class TranslationEngineTests(unittest.TestCase):
    def test_unavailable_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            with self.assertRaises(engine.TranslationUnavailable): engine.translate_sync("hello","en","ar",base)
            with self.assertRaises(ValueError): engine.translate_sync("hello","en","en",base)
            with self.assertRaises(ValueError): engine.translate_sync("x"*1601,"en","ar",base)
    def test_subprocess_protocol(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/".translation-ready").write_text("ok")
            # Real subprocess using a mock worker, not a linguistic model.
            (base/"translation_worker.py").write_text("import json,sys\nr=json.load(sys.stdin)\nprint(json.dumps({'translation':'mock:'+r['text']+' '+r['target']}))")
            with patch.object(engine,"worker_python",return_value=Path(sys.executable)):
                self.assertEqual(engine.translate_sync("اختبار","ar","en",base),"mock:اختبار en")
                (base/"translation_worker.py").write_text("print('invalid JSON')")
                with self.assertRaises(engine.TranslationFailed): engine.translate_sync("hello","en","ar",base)
    def test_environment_no_credentials(self):
        with patch.dict(os.environ,{"BOT_TOKEN":"secret","ADMIN_ID":"123"}):
            env=engine.env_for_worker(BASE)
            self.assertNotIn("BOT_TOKEN",env)
            self.assertNotIn("ADMIN_ID",env)
            self.assertEqual(env["ARGOS_DEVICE_TYPE"],"cpu")
    def test_worker_rejects_bad_request(self):
        p=subprocess.run([sys.executable,str(BASE/"translation_worker.py")],input=json.dumps({"text":"test","source":"en","target":"en"}),text=True,capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn("error",json.loads(p.stdout))
if __name__=="__main__":unittest.main()
