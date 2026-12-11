"""Transactional submission queue; pending material is never public."""
import json
from catalog import connect, save_material
from settings import DB
from contextlib import contextmanager

@contextmanager
def queue(db=DB):
    with connect(db) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS submissions(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
            CHECK(status IN ('pending','approved','rejected')),
            material_id INTEGER, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            reviewed TEXT)""")
        c.execute("CREATE INDEX IF NOT EXISTS submission_status ON submissions(status,user_id)")
        yield c

def submit(uid,data,db=DB):
    clean={k:data[k] for k in ("kind","university","year","term","subject","title","medium","value")}
    payload=json.dumps(clean,ensure_ascii=False,sort_keys=True)
    with queue(db) as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT COUNT(*) FROM submissions WHERE user_id=? AND status='pending'",(uid,)).fetchone()[0]>=5:
            raise ValueError("limit")
        if c.execute("SELECT 1 FROM submissions WHERE user_id=? AND payload=? AND status='pending'",(uid,payload)).fetchone():
            raise ValueError("duplicate")
        return c.execute("INSERT INTO submissions(user_id,payload) VALUES (?,?)",(uid,payload)).lastrowid

def unpack(row):
    return dict(row, data=json.loads(row["payload"])) if row else None

def list_submissions(page=0,uid=None,db=DB):
    with queue(db) as c:
        clause,args=("WHERE status='pending'",[]) if uid is None else ("WHERE user_id=?",[uid])
        return [unpack(x) for x in c.execute("SELECT * FROM submissions "+clause+" ORDER BY id DESC LIMIT 9 OFFSET ?",(*args,page*8))]

def get_submission(sid,db=DB):
    with queue(db) as c:
        return unpack(c.execute("SELECT * FROM submissions WHERE id=?",(sid,)).fetchone())

def review(sid,approve,db=DB):
    with queue(db) as c:
        c.execute("BEGIN IMMEDIATE")
        r=c.execute("SELECT * FROM submissions WHERE id=? AND status='pending'",(sid,)).fetchone()
        if not r: return None
        mid=save_material(json.loads(r["payload"]),conn=c) if approve else None
        c.execute("UPDATE submissions SET status=?,material_id=?,reviewed=CURRENT_TIMESTAMP WHERE id=?",("approved" if approve else "rejected",mid,sid))
        return {"material_id":mid,"user_id":r["user_id"]}

def stats(db=DB):
    with queue(db) as c:
        return [c.execute(q).fetchone()[0] for q in (
            "SELECT COUNT(*) FROM universities","SELECT COUNT(*) FROM subjects",
            "SELECT COUNT(*) FROM materials","SELECT COUNT(*) FROM submissions WHERE status='pending'")]

def classifications(kind,page=0,db=DB):
    with connect(db) as c:
        if kind=="u":
            rows=c.execute("SELECT * FROM universities ORDER BY id LIMIT 9 OFFSET ?",(page*8,))
        elif kind=="s":
            rows=c.execute("SELECT s.*,u.ar AS university FROM subjects s JOIN universities u ON u.id=s.university_id ORDER BY s.id LIMIT 9 OFFSET ?",(page*8,))
        else: raise ValueError("bad kind")
        return [dict(x) for x in rows]

def rename(kind,rid,names,db=DB):
    table={"u":"universities","s":"subjects"}[kind]
    with connect(db) as c:
        return bool(c.execute(f"UPDATE {table} SET ar=?,en=? WHERE id=?",(*names,rid)).rowcount)
