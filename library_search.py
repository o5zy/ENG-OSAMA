"""Bilingual metadata search over the published library only."""
import unicodedata
from catalog import connect,KINDS
from settings import DB
from ui import YEARS

PAGE_SIZE=5
TRANSLATE=str.maketrans("أإآٱىة٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹","اااايه01234567890123456789")
ALIASES={
 "lecture":"محاضرة محاضرات lecture lectures notes",
 "book":"كتاب كتب مرجع مراجع book books reference references",
 "summary":"ملخص ملخصات summary summaries",
 "exam":"سؤال اسئلة امتحان امتحانات exam exams question questions",
 "homework":"هومورك واجب واجبات homework assignment assignments",
 "solution":"حل حلول solution solutions solved",
 "video":"فيديو فيديوهات video videos youtube يوتيوب",
}

def normalize(value):
    s=unicodedata.normalize("NFKC",str(value or "")).casefold().translate(TRANSLATE)
    s="".join(ch for ch in s if unicodedata.category(ch) not in ("Mn","Me","Cf") and ch!="ـ")
    return " ".join("".join(ch if ch.isalnum() else " " for ch in s).split())

def query_terms(query):
    if not isinstance(query,str) or len(query)>120: raise ValueError("Query too long")
    q=normalize(query)
    words=list(dict.fromkeys(q.split()))
    if len(words)>12: raise ValueError("Too many words")
    if query.strip() and not words: raise ValueError("No searchable text")
    return q,words

def year_text(year):
    i=int(year)
    return f"{YEARS[i-1][1]} {YEARS[i-1][2]} stage {i} المرحلة {i}" if 1<=i<=4 else ""

def term_text(term):
    i=int(term)
    return f"الفصل {'الأول' if i==1 else 'الثاني'} الفصل {i} semester {i} term {i}"

def search_library(query="",kind=None,university=None,year=None,term=None,page=0,db=DB):
    q,words=query_terms(query)
    if kind is not None and kind not in KINDS: raise ValueError("Bad kind")
    if year is not None and year not in (1,2,3,4): raise ValueError("Bad year")
    if term is not None and term not in (1,2): raise ValueError("Bad semester")
    if university is not None and (not isinstance(university,int) or not 0<university<2**63): raise ValueError("Bad university")
    if not isinstance(page,int) or not 0<=page<=100000: raise ValueError("Bad page")
    conditions=[]; params=[]
    for col,val in (("m.kind",kind),("u.id",university),("s.year",year),("s.term",term)):
        if val is not None:
            conditions.append(col+"=?");params.append(val)
    where=" WHERE "+" AND ".join(conditions) if conditions else ""
    terms=" AND ".join("instr(search_text,?)>0" for _ in words) or "1"
    cte="""WITH source AS (
        SELECT m.id,m.ar,m.en,m.kind,m.medium,s.year,s.term,u.id AS university_id,
         u.ar AS university_ar,u.en AS university_en,s.ar AS subject_ar,s.en AS subject_en,
         norm(m.ar) AS ta,norm(m.en) AS te,norm(s.ar) AS sa,norm(s.en) AS se,
         norm(m.ar||' '||m.en||' '||s.ar||' '||s.en||' '||u.ar||' '||u.en||' '||aliases(m.kind)||' '||year_text(s.year)||' '||term_text(s.term)) AS search_text
        FROM materials m JOIN subjects s ON s.id=m.subject_id JOIN universities u ON u.id=s.university_id"""+where+""")"""
    with connect(db) as c:
        c.create_function("norm",1,normalize,deterministic=True)
        c.create_function("aliases",1,lambda k: ALIASES.get(k,k),deterministic=True)
        c.create_function("year_text",1,year_text,deterministic=True)
        c.create_function("term_text",1,term_text,deterministic=True)
        total=c.execute(cte+" SELECT COUNT(*) FROM source WHERE "+terms,(*params,*words)).fetchone()[0]
        if q:
            order="""CASE WHEN ta=? OR te=? THEN 0
                      WHEN sa=? OR se=? THEN 1
                      WHEN instr(ta,?)>0 OR instr(te,?)>0 THEN 2
                      WHEN instr(sa,?)>0 OR instr(se,?)>0 THEN 3
                      WHEN instr(search_text,?)>0 THEN 4 ELSE 5 END, id DESC"""
            rank=(q,)*9
        else: order="id DESC";rank=()
        rows=c.execute(cte+" SELECT id,ar,en,kind,medium,year,term,university_id,university_ar,university_en,subject_ar,subject_en FROM source WHERE "+terms+" ORDER BY "+order+" LIMIT ? OFFSET ?",(*params,*words,*rank,PAGE_SIZE,page*PAGE_SIZE)).fetchall()
        return total,[dict(r) for r in rows]

def published_universities(page=0,db=DB):
    if not isinstance(page,int) or not 0<=page<=100000: raise ValueError("Bad page")
    with connect(db) as c:
        return [dict(r) for r in c.execute("""SELECT DISTINCT u.id,u.ar,u.en FROM universities u JOIN subjects s ON s.university_id=u.id JOIN materials m ON m.subject_id=s.id ORDER BY u.id LIMIT 9 OFFSET ?""",(page*8,))]

def university_name(uid,lang,db=DB):
    if uid is None: return None
    with connect(db) as c:
        row=c.execute("SELECT ar,en FROM universities WHERE id=?",(uid,)).fetchone()
        return row[lang] if row else str(uid)
