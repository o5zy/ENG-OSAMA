"""Curated educational civil engineering glossary. Alternatives depend on context."""
from library_search import normalize

FIELDS={
 "struct":("الإنشاءات والخرسانة والستيل","Structures, concrete & steel"),
 "soil":("التربة والأساسات","Soil & foundations"),
 "roads":("الطرق والمرور","Highways & traffic"),
 "survey":("المساحة","Surveying"),
 "water":("الموائع والمياه","Hydraulics & water"),
 "lab":("الفحوصات والمواد","Materials & laboratory"),
 "qty":("التخمين وإدارة المشاريع","Quantity surveying & management"),
}
# English | Arabic | alternate spellings/synonyms separated by semicolons.
RAW={
"struct":"""Beam|عارضة / جسر إنشائي|كمرة;عتب
Column|عمود|
Slab|بلاطة / سقف خرساني|سقف
Shear force|قوة القص|قوى القص
Bending moment|عزم الانحناء|عزم العطف;عزوم
Axial force|القوة المحورية|
Torsion|اللي / الالتواء|عزم اللي
Deflection|الانحراف / الإزاحة|الترخيم
Support reaction|رد فعل المسند|ردود الأفعال
Dead load|الحمل الميت|الأحمال الميتة
Live load|الحمل الحي|الأحمال الحية
Reinforced concrete|الخرسانة المسلحة|كونكريت مسلح
Reinforcement|التسليح|حديد التسليح;rebar
Yield strength|إجهاد الخضوع|مقاومة الخضوع
Compressive strength|مقاومة الانضغاط|مقاومة الضغط
Tensile strength|مقاومة الشد|
Buckling|الانبعاج|
Slenderness ratio|نسبة النحافة|
Modulus of elasticity|معامل المرونة|young modulus;Young's modulus
Moment of inertia|عزم القصور الذاتي|عزم العطالة
Section modulus|معامل المقطع|
Ultimate limit state|حالة الحد الأقصى|ULS
Serviceability limit state|حالة حد الخدمة|SLS
Weld|لحام|
Bolted connection|وصلة بالبراغي|ربط بالمسامير
Clear cover|الغطاء الخرساني الصافي|concrete cover
Factored load|الحمل المُعامل|الحمل المصعد
Load combination|تركيبة الأحمال|تجميع الأحمال
Steel design|تصميم المنشآت الفولاذية|تصميم الستيل;تصميم المنشآت الحديدية
Concrete design|تصميم المنشآت الخرسانية|تصميم الخرسانة
Cantilever|عارضة كابولية|كابولي;ظفر
Development length|طول التثبيت|طول التطوير""",
"soil":"""Soil mechanics|ميكانيك التربة|
Bearing capacity|قدرة تحمل التربة|قابلية التحمل
Settlement|الهبوط|
Consolidation|الانضمام / التصلد|انضمام التربة
Compaction|الدمك|حدل التربة
Void ratio|نسبة الفراغات|
Porosity|المسامية|
Moisture content|المحتوى المائي|نسبة الرطوبة;water content
Specific gravity|الكثافة النسبية / الثقل النوعي|
Unit weight|الوزن الحجمي|
Effective stress|الإجهاد الفعال|
Pore water pressure|ضغط ماء المسام|
Shear strength|مقاومة القص|
Cohesion|التماسك|
Angle of internal friction|زاوية الاحتكاك الداخلي|friction angle
Permeability|النفاذية|
Liquid limit|حد السيولة|
Plastic limit|حد اللدونة|
Plasticity index|دليل اللدونة|مؤشر اللدونة;PI
Shallow foundation|أساس سطحي|
Deep foundation|أساس عميق|
Pile foundation|أساس بالركائز|خوازيق
Raft foundation|أساس حصيري|رفت;لبشة
Standard penetration test|اختبار الاختراق القياسي|SPT
California bearing ratio|نسبة تحمل كاليفورنيا|CBR
Hydrometer analysis|التحليل بالهيدروميتر|التحليل بالترسيب""",
"roads":"""Pavement|رصف الطريق|تبليط
Flexible pavement|الرصف المرن|
Rigid pavement|الرصف الصلب|
Subgrade|تربة التأسيس|
Subbase course|طبقة ما تحت الأساس|subbase
Base course|طبقة الأساس|
Wearing course|الطبقة السطحية|سطح التآكل
Asphalt|الأسفلت|اسفلت
Bitumen|القير / البيتومين|
Horizontal curve|المنحنى الأفقي|
Vertical curve|المنحنى الرأسي|المنحنى العمودي
Superelevation|التعلية الجانبية|الميل العرضي في المنحنى
Sight distance|مسافة الرؤية|
Design speed|السرعة التصميمية|
Traffic volume|حجم المرور|
Shoulder|كتف الطريق|
Cross slope|الميل العرضي|
Marshall stability|ثبات مارشال|
Marshall flow|انسياب مارشال|
Rut depth|عمق التخدد|
Flash point|نقطة الوميض|
Fire point|نقطة الاشتعال المستمر|
Ductility|المطيلية|الاستطالة
Penetration test|اختبار الاختراق|
Softening point|درجة التلين|""",
"survey":"""Surveying|المساحة الهندسية|مساحة
Leveling|التسوية|تسوية;levelling;ميزانية
Benchmark|نقطة مرجعية معلومة المنسوب|بنش مارك;BM
Reduced level|المنسوب|RL
Backsight|القراءة الخلفية|BS
Foresight|القراءة الأمامية|FS
Intermediate sight|القراءة الوسطية|IS
Height of instrument|ارتفاع خط النظر|HI
Total station|المحطة المتكاملة|توتال ستيشن
Traverse|المضلع المساحي|ترافرس
Easting|الإحداثي الشرقي|Easting coordinate
Northing|الإحداثي الشمالي|Northing coordinate
Azimuth|السمت|
Bearing|الاتجاه الربعي|
Contour line|خط الكنتور|خط تساوي المناسيب
Longitudinal profile|المقطع الطولي|
Cross section|المقطع العرضي|
Centerline|خط المحور|سنتر لاين;centreline
Chainage|المسافة التراكمية على المحور|المحطة;stationing
Cut and fill|الحفر والردم|
Point of intersection|نقطة التقاطع|PI
Tangent length|طول المماس|
Radius|نصف القطر|
Arc length|طول القوس|""",
"water":"""Fluid mechanics|ميكانيك الموائع|
Discharge|التصريف|التدفق;flow rate
Velocity|السرعة|
Pressure head|ارتفاع الضغط|رأس الضغط
Velocity head|ارتفاع السرعة|
Total head|الارتفاع الكلي|الرأس الكلي
Head loss|فقدان الارتفاع الهيدروليكي|فقدان الطاقة
Hydraulic gradient|الميل الهيدروليكي|
Hydraulic radius|نصف القطر الهيدروليكي|
Continuity equation|معادلة الاستمرارية|
Bernoulli equation|معادلة برنولي|
Reynolds number|عدد رينولدز|
Laminar flow|الجريان الصفحي|الجريان الطباقي
Turbulent flow|الجريان المضطرب|
Open channel|قناة مفتوحة|
Pipe flow|الجريان في الأنابيب|
Pump|مضخة|
Water hammer|المطرقة المائية|
Cavitation|التكهف|
Reservoir|خزان|
Water supply network|شبكة تجهيز المياه|
Sewerage network|شبكة الصرف الصحي|
Stormwater drainage|تصريف مياه الأمطار|
Valve|صمام|محبس
Piezometer|بيزومتر|مقياس الضغط البيزومتري""",
"lab":"""Aggregate|الركام|
Fine aggregate|الركام الناعم|رمل
Coarse aggregate|الركام الخشن|حصى
Sieve analysis|التحليل المنخلي|
Particle size distribution|التوزيع الحجمي للحبيبات|تدرج الحبيبات
Fineness modulus|معامل النعومة|
Water absorption|امتصاص الماء|
Bulk density|الكثافة الحجمية|
Slump test|اختبار الهطول|فحص السلمب
Cement|السمنت / الإسمنت|الأسمنت
Water cement ratio|نسبة الماء إلى السمنت|water-cement ratio
Mix design|تصميم الخلطة|
Curing|المعالجة|إنضاج الخرسانة
Concrete cube|مكعب خرساني|
Test specimen|عينة الاختبار|نموذج الفحص
Calibration|المعايرة|
Standard deviation|الانحراف المعياري|
Mean|المتوسط الحسابي|المعدل
Coefficient of variation|معامل الاختلاف|COV
Repeatability|قابلية التكرار|
Accuracy|الصحة / مدى القرب من القيمة المرجعية|
Precision|الإحكام / تقارب القياسات|
Sample preparation|تحضير العينة|
Test report|تقرير الفحص|
Setting time|زمن الشك|""",
"qty":"""Quantity takeoff|حصر الكميات|تخمين الكميات
Bill of quantities|جدول الكميات|BOQ
Unit rate|سعر الوحدة|
Estimate|تخمين الكلفة|التقدير
Direct cost|الكلفة المباشرة|
Indirect cost|الكلفة غير المباشرة|
Contingency|احتياطي المخاطر|
Contract|عقد|
Tender|مناقصة|
Specification|مواصفة|
Shop drawing|مخطط تنفيذي|
As-built drawing|مخطط حسب التنفيذ|مخطط كما نفذ
Schedule|جدول زمني|
Critical path|المسار الحرج|CPM
Work breakdown structure|هيكل تجزئة العمل|WBS
Progress payment|دفعة مرحلية|مستخلص
Variation order|أمر تغييري|
Excavation|الحفر|
Backfill|الردم|
Formwork|القوالب|قالب الصب;شدة
Scaffolding|السقالات|
Reinforcement schedule|جدول التسليح|bar bending schedule;BBS
Quality control|ضبط الجودة|QC
Quality assurance|ضمان الجودة|QA
Safety factor|معامل الأمان|factor of safety"""
}
ENTRIES=[]
for f,rows in RAW.items():
    for line in rows.strip().splitlines():
        en,ar,aliases=line.split("|")
        ENTRIES.append(dict(field=f,en=en,ar=ar,aliases=[a.strip() for a in aliases.split(";") if a.strip()]))

def variants(e):
    return [e["en"],e["ar"],*[x.strip() for x in e["ar"].split("/")],*e["aliases"]]

def lookup(query,field=None):
    q=normalize(query)
    if not q: return []
    matches=[]
    for e in ENTRIES:
        if field and e["field"]!=field: continue
        v=[normalize(x) for x in variants(e)]
        if q in v: rank=0
        elif any(all(w in item for w in q.split()) for item in v): rank=1
        else: continue
        matches.append((rank,e["en"],e))
    return [x[2] for x in sorted(matches,key=lambda r:r[:2])]

def exact(query):
    q=normalize(query)
    return [e for e in lookup(query) if q in [normalize(v) for v in variants(e)]]

def hints(text,limit=8):
    q=" "+normalize(text)+" "
    found=[]
    for e in ENTRIES:
        terms=[normalize(x) for x in variants(e)]
        matched=[v for v in terms if len(v)>=4 and (" "+v+" " in q or (" ال"+v+" " in q and any("\u0600"<=c<="\u06ff" for c in v)))]
        if matched: found.append((max(map(len,matched)),e))
    found.sort(key=lambda r:r[0],reverse=True)
    return [e for _,e in found[:limit]]
