"""Persistent library. No academic content is seeded or invented."""
import sqlite3
from contextlib import contextmanager, nullcontext
from urllib.parse import urlsplit
from settings import DB
from ui import YEARS
SECTION = {"library":"l","exams":"e","homework":"h","videos":"v"}
KINDS = {
 "lecture":("l","محاضرة","Lecture"),"book":("l","كتاب / مرجع","Book / reference"),
 "summary":("l","ملخص","Summary"),"exam":("e","سؤال امتحاني","Exam question"),
 "homework":("h","هومورك","Homework"),"solution":("h","حل نموذجي","Solution"),
 "video":("v","فيديو","Video")
}
PAGE_SIZE = 8

@contextmanager
def connect(db=DB):
    db.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(db)
    conn.row_factory=sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS universities (
          id INTEGER PRIMARY KEY, ar TEXT NOT NULL, en TEXT NOT NULL,
          UNIQUE(ar,en));
        CREATE TABLE IF NOT EXISTS subjects (
          id INTEGER PRIMARY KEY, university_id INTEGER NOT NULL REFERENCES universities(id),
          year INTEGER NOT NULL CHECK(year BETWEEN 1 AND 4),
          term INTEGER NOT NULL CHECK(term BETWEEN 1 AND 2),
          ar TEXT NOT NULL, en TEXT NOT NULL, UNIQUE(university_id,year,term,ar,en));
        CREATE TABLE IF NOT EXISTS materials (
          id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER NOT NULL REFERENCES subjects(id),
          kind TEXT NOT NULL, section TEXT NOT NULL,
          ar TEXT NOT NULL,en TEXT NOT NULL,
          medium TEXT NOT NULL CHECK(medium IN ('document','link')),
          value TEXT NOT NULL, UNIQUE(subject_id,kind,ar,en,medium,value));
        CREATE INDEX IF NOT EXISTS material_section_subject ON materials(section,subject_id);
        """)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def pair(text):
    parts=[x.strip() for x in text.split("|")]
    if len(parts)!=2 or not all(1<=len(x)<=100 for x in parts):
        raise ValueError("Use Arabic | English (1–100 characters each)")
    return parts

def valid_link(value):
    try:
        url=urlsplit(value)
        return len(value)<=1800 and not any(c.isspace() for c in value) and url.scheme=="https" and bool(url.hostname) and not url.username and not url.password
    except ValueError:
        return False

def save_material(data,edit_id=None,db=DB,conn=None):
    kind=data["kind"]
    if kind not in KINDS or data["year"] not in (1,2,3,4) or data["term"] not in (1,2):
        raise ValueError("Invalid classification")
    if data["medium"] not in ("link","document") or not data["value"]:
        raise ValueError("Invalid material")
    if data["medium"]=="link" and not valid_link(data["value"]):
        raise ValueError("Invalid link")
    if kind=="video" and data["medium"]!="link":
        raise ValueError("Videos require a link")
    ua,ue=data["university"]; sa,se=data["subject"]; ta,te=data["title"]
    with (nullcontext(conn) if conn is not None else connect(db)) as c:
        c.execute("INSERT OR IGNORE INTO universities(ar,en) VALUES (?,?)",(ua,ue))
        uid=c.execute("SELECT id FROM universities WHERE ar=? AND en=?",(ua,ue)).fetchone()[0]
        c.execute("INSERT OR IGNORE INTO subjects(university_id,year,term,ar,en) VALUES (?,?,?,?,?)",(uid,data["year"],data["term"],sa,se))
        sid=c.execute("SELECT id FROM subjects WHERE university_id=? AND year=? AND term=? AND ar=? AND en=?",(uid,data["year"],data["term"],sa,se)).fetchone()[0]
        values=(sid,kind,KINDS[kind][0],ta,te,data["medium"],data["value"])
        if edit_id is None:
            return c.execute("INSERT INTO materials(subject_id,kind,section,ar,en,medium,value) VALUES (?,?,?,?,?,?,?)",values).lastrowid
        if not c.execute("UPDATE materials SET subject_id=?,kind=?,section=?,ar=?,en=?,medium=?,value=? WHERE id=?",(*values,edit_id)).rowcount:
            raise ValueError("Material not found")
        return edit_id

def get_material(mid, db=DB):
    with connect(db) as c:
        return c.execute("SELECT * FROM materials WHERE id=?",(mid,)).fetchone()

def delete_material(mid, db=DB):
    with connect(db) as c:
        return bool(c.execute("DELETE FROM materials WHERE id=?",(mid,)).rowcount)

def admin_items(page=0,db=DB):
    with connect(db) as c:
        return c.execute("""SELECT m.id,m.ar,m.en,m.kind,s.ar AS subject,u.ar AS university,
         s.year,s.term FROM materials m JOIN subjects s ON s.id=m.subject_id
         JOIN universities u ON u.id=s.university_id ORDER BY m.id DESC LIMIT 10 OFFSET ?""",(page*10,)).fetchall()

def catalog_view(route,lang,db=DB):
    ar=lang=="ar"
    def t(a,e): return a if ar else e
    home=(t("↩ القائمة الرئيسية","↩ Main menu"),"page:home")
    try:
        p=route.split(":")
        if p[0]!="lib" or p[1] not in SECTION.values(): raise ValueError()
        sec,step=p[1:3]
        prefix="lib:"+sec+":"
        back=home
        buttons=[]
        empty=t("لا يوجد محتوى منشور هنا حتى الآن.","No published content here yet.")
        def paged(rows,page,make,base):
            b=[make(r) for r in rows[:PAGE_SIZE]]
            if page>0: b.append((t("◀ السابق","◀ Previous"),base+str(page-1)))
            if len(rows)>PAGE_SIZE: b.append((t("التالي ▶","Next ▶"),base+str(page+1)))
            return b
        def num(i,maximum=10**12):
            n=int(p[i])
            if not 0<=n<=maximum: raise ValueError()
            return n
        def label(r): return r["ar" if ar else "en"]
        with connect(db) as c:
            if step=="u" and len(p)==4:
                page=num(3)
                rows=c.execute("""SELECT DISTINCT u.* FROM universities u JOIN subjects s ON s.university_id=u.id JOIN materials m ON m.subject_id=s.id WHERE m.section=? ORDER BY u.id LIMIT ? OFFSET ?""",(sec,PAGE_SIZE+1,page*PAGE_SIZE)).fetchall()
                title=t("اختر الجامعة","Choose university")
                buttons=paged(rows,page,lambda r:(label(r),prefix+"y:"+str(r["id"])),prefix+"u:")
            elif step=="y" and len(p)==4:
                uid=num(3)
                row=c.execute("SELECT * FROM universities WHERE id=?",(uid,)).fetchone()
                if not row: raise ValueError()
                title=label(row)+"\n"+t("اختر المرحلة","Choose year")
                buttons=[(a if ar else e,prefix+f"t:{uid}:{i}") for i,(_,a,e) in enumerate(YEARS,1)]
                back=(t("↩ الجامعات","↩ Universities"),prefix+"u:0")
            elif step=="t" and len(p)==5:
                uid,y=num(3),num(4,4)
                if y==0: raise ValueError()
                title=t("اختر الفصل الدراسي","Choose semester")
                buttons=[(t("الفصل الأول","Semester 1"),prefix+f"s:{uid}:{y}:1:0"),(t("الفصل الثاني","Semester 2"),prefix+f"s:{uid}:{y}:2:0")]
                back=(t("↩ المراحل","↩ Years"),prefix+f"y:{uid}")
            elif step=="s" and len(p)==7:
                uid,y,term,page=num(3),num(4,4),num(5,2),num(6)
                rows=c.execute("""SELECT DISTINCT s.* FROM subjects s JOIN materials m ON m.subject_id=s.id WHERE s.university_id=? AND s.year=? AND s.term=? AND m.section=? ORDER BY s.id LIMIT ? OFFSET ?""",(uid,y,term,sec,PAGE_SIZE+1,page*PAGE_SIZE)).fetchall()
                title=t("اختر المادة","Choose subject")
                buttons=paged(rows,page,lambda r:(label(r),prefix+f"m:{r['id']}:0"),prefix+f"s:{uid}:{y}:{term}:")
                back=(t("↩ الفصول","↩ Semesters"),prefix+f"t:{uid}:{y}")
            elif step=="m" and len(p)==5:
                sid,page=num(3),num(4)
                subject=c.execute("SELECT * FROM subjects WHERE id=?",(sid,)).fetchone()
                if not subject: raise ValueError()
                title=label(subject)+"\n"+t("اختر المحتوى","Choose material")
                rows=c.execute("SELECT * FROM materials WHERE subject_id=? AND section=? ORDER BY id DESC LIMIT ? OFFSET ?",(sid,sec,PAGE_SIZE+1,page*PAGE_SIZE)).fetchall()
                buttons=paged(rows,page,lambda r:(KINDS[r["kind"]][1 if ar else 2]+": "+label(r),f"get:{r['id']}"),prefix+f"m:{sid}:")
                back=(t("↩ المواد","↩ Subjects"),prefix+f"s:{subject['university_id']}:{subject['year']}:{subject['term']}:0")
            else: raise ValueError()
        if not buttons: title+="\n\n"+empty
        return title,buttons+[back]+([home] if back!=home else [])
    except (ValueError,IndexError,OverflowError):
        return t("القائمة غير متاحة. عد إلى الرئيسية.","Menu unavailable. Return home."),[home]
