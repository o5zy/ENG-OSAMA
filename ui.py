"""Bilingual menus, independent of Telegram."""
MENUS = {
    "home": ("🎓 أهلاً بك في ENG OSAMA\nالمنصة العراقية لطلاب الهندسة المدنية. اختر القسم:", "🎓 Welcome to ENG OSAMA\nIraqi Civil Engineering Student Hub. Choose a section:"),
    "library": ("📚 المكتبة الهندسية — اختر المرحلة:", "📚 Engineering library — choose your year:"),
    "exams": ("📝 الأسئلة الامتحانية — اختر المرحلة:", "📝 Exam questions — choose your year:"),
    "homework": ("📋 الهوموركات والحلول — اختر المرحلة:", "📋 Homework and solutions — choose your year:"),
    "videos": ("🎬 الفيديوهات التعليمية — اختر المرحلة:", "🎬 Educational videos — choose your year:"),
    "ai": ("🤖 اختر اختصاص الوكيل الهندسي:", "🤖 Choose an engineering AI specialist:"),
    "translate": ("🌐 اختر اتجاه الترجمة:", "🌐 Choose translation direction:"),
    "convert": ("📁 اختر نوع التحويل:", "📁 Choose a file conversion:"),
    "search": ("🔍 البحث الشامل قيد التطوير.", "🔍 Global search is under development."),
    "calc": ("🧮 الحاسبات الهندسية قيد التطوير.", "🧮 Engineering calculators are under development."),
    "contribute": ("📤 نظام المساهمات والمراجعة قيد التطوير.", "📤 Contributions and review are under development."),
    "language": ("🌐 اختر اللغة / Choose language", "🌐 اختر اللغة / Choose language"),
}
HOME = [
    ("library","📚 المكتبة الهندسية","📚 Engineering library"),
    ("exams","📝 الأسئلة الامتحانية","📝 Exam questions"),
    ("homework","📋 الهوموركات والحلول","📋 Homework & solutions"),
    ("videos","🎬 المحاضرات والفيديوهات","🎬 Lectures & videos"),
    ("ai","🤖 المساعد الهندسي الذكي","🤖 Engineering AI"),
    ("translate","🌐 ترجمة النصوص","🌐 Translate text"),
    ("convert","📁 تحويل الملفات","📁 File conversion"),
    ("calc","🧮 الحاسبات الهندسية","🧮 Engineering calculators"),
    ("search","🔍 البحث الشامل","🔍 Global search"),
    ("contribute","📤 المساهمة بالمحتوى","📤 Contribute content"),
    ("language","🌐 English / العربية","🌐 العربية / English"),
]
YEARS = [("y"+str(i),a,e) for i,a,e in [
    (1,"المرحلة الأولى","Year 1"),(2,"المرحلة الثانية","Year 2"),
    (3,"المرحلة الثالثة","Year 3"),(4,"المرحلة الرابعة","Year 4")]]
OPTIONS = {
    "ai": [("struct","الإنشاءات","Structural"),("geo","التربة والأساسات","Geotechnical"),("roads","الطرق","Highways"),("survey","المساحة","Surveying"),("water","المياه","Hydraulics"),("lab","المختبرات","Laboratories"),("qty","حساب الكميات","Quantity surveying"),("software","البرامج الهندسية","Engineering software")],
    "translate":[("ar_en","عربي ← إنكليزي","Arabic to English"),("en_ar","إنكليزي ← عربي","English to Arabic")],
    "convert":[("word","Word إلى PDF","Word to PDF"),("images","الصور إلى PDF","Images to PDF"),("merge","دمج PDF","Merge PDF"),("ocr","استخراج النص من الصور","Image OCR")],
}
for section in ("library","exams","homework","videos"):
    OPTIONS[section] = YEARS

def view(page, lang):
    i = 0 if lang == "ar" else 1
    back = ("↩ القائمة الرئيسية","↩ Main menu")[i]
    if page == "home":
        return MENUS[page][i], [(r[i+1], "page:"+r[0]) for r in HOME]
    if page == "language":
        return MENUS[page][i], [("العربية","lang:ar"),("English","lang:en"),(back,"page:home")]
    if page in MENUS:
        return MENUS[page][i], [(r[i+1],"item:"+page+":"+r[0]) for r in OPTIONS.get(page,[])] + [(back,"page:home")]
    if page.startswith("item:"):
        parts = page.split(":")
        if len(parts)==3:
            _, parent, item = parts
            for key, ar, en in OPTIONS.get(parent,[]):
                if key == item:
                    return (ar if i==0 else en)+"\n\n"+("🚧 هذا القسم قيد التجهيز، ولم تُفعّل خدمته بعد." if i==0 else "🚧 This section is not active yet."), [("↩ رجوع" if i==0 else "↩ Back","page:"+parent),(back,"page:home")]
    return view("home",lang)
