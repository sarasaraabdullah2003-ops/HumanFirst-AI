# -*- coding: utf-8 -*-
"""HumanFirst AI - Offline prototype. Run: py -3.11 app.py"""
from flask import Flask, request, redirect, url_for, flash, render_template_string, Response
import sqlite3, os, csv, io
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "humanfirst.db")
app = Flask(__name__)
app.secret_key = "humanfirst-offline-prototype"

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS assessments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, company TEXT, job TEXT, task TEXT,
        hours REAL, people INTEGER, skills TEXT, kind TEXT, human TEXT, rate REAL,
        score INTEGER, level TEXT, advice TEXT, human_role TEXT, training TEXT,
        saved_hours REAL, monthly_saving REAL, created TEXT)""")

def analyze(task, skills, kind, human, hours, people, rate):
    # Transparent rule-based heuristic; not a generative AI or ML model.
    score = 20
    score += {"متكرر ومنظم":35, "معالجة بيانات":30, "كتابة وتقارير":25,
              "تواصل وخدمة":15, "إبداعي أو تحليلي":8, "حكم بشري أو تفاوض":-10}.get(kind, 0)
    score += {"منخفض":15, "متوسط":5, "مرتفع":-15}.get(human, 0)
    if any(k in (task + " " + skills) for k in ["تفاوض","تعاطف","شكوى","قرار","إقناع","قيادة","نزاع"]):
        score -= 10
    score = max(0, min(100, score))
    if score >= 65:
        level, ratio = "قابل للأتمتة بدرجة مرتفعة", .35
        advice = "ادرس أتمتة الجزء المتكرر بعد اختبار الدقة. لا تُلغَ الوظيفة تلقائيًا؛ وجّه وقت الموظف للمراجعة والحالات الاستثنائية وتحسين الجودة."
        role = "مراجعة المخرجات، معالجة الاستثناءات، مراقبة الجودة، وخدمة الحالات التي تتطلب فهمًا إنسانيًا."
        training = "استخدام أدوات الأتمتة، التحقق من النتائج، تحليل البيانات، ومراقبة الجودة."
    elif score >= 40:
        level, ratio = "قابل للدعم الجزئي", .20
        advice = "استخدم الذكاء الاصطناعي مساعدًا في أجزاء محددة، مع إبقاء المراجعة والتواصل والحالات المعقدة بيد الموظف."
        role = "مراجعة المحتوى، اتخاذ القرار في الحالات غير المعتادة، التواصل مع العملاء، وحل المشكلات."
        training = "التعاون مع أدوات الذكاء الاصطناعي، التفكير النقدي، والتواصل وحل المشكلات."
    else:
        level, ratio = "الأفضل إبقاؤها بشرية مع دعم محدود", .05
        advice = "لا تُؤتمت المهمة بالكامل. يمكن استخدام أدوات مساعدة للتنظيم والمعلومات، مع بقاء الحكم النهائي والمسؤولية لدى الموظف."
        role = "التواصل الإنساني، الحكم المهني، التفاوض، الإبداع، وتحمل المسؤولية."
        training = "التواصل، التفاوض، حل المشكلات، اتخاذ القرار، والمهارات الرقمية المساندة."
    saved = round(hours * ratio, 2)
    monthly = round(saved * people * rate * 4.33, 2)
    return score, level, advice, role, training, saved, monthly

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f2f5f9;color:#172b4d;font-family:Tahoma,Arial,sans-serif}
header{background:linear-gradient(120deg,#102542,#1d5267);color:white;padding:20px 5%;display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}
.brand{font-size:22px;font-weight:bold;color:#4fe0c1}.brand small{display:block;color:#d8e5ef;font-size:12px;margin-top:5px}
nav{display:flex;gap:8px;flex-wrap:wrap}nav a{color:white;text-decoration:none;padding:9px 12px;border-radius:8px;font-size:14px}nav a:hover{background:#ffffff22}
main{width:min(1160px,92%);margin:28px auto 50px}.hero{background:linear-gradient(120deg,#102542,#1d5267);color:white;border-radius:18px;padding:34px;margin-bottom:20px}
.hero h1{font-size:30px;margin:0 0 12px}.hero p{line-height:1.9;color:#d8e5ef;max-width:800px}.eyebrow{color:#e9b84f;font-size:13px;font-weight:bold}
.card{background:white;border:1px solid #e6ebf1;border-radius:14px;padding:22px;box-shadow:0 5px 20px #1025420a;margin-bottom:17px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}
.metric{font-size:30px;font-weight:bold;color:#22b99e;margin:8px 0}.muted,.small{color:#738196;font-size:13px;line-height:1.8}
.btn{display:inline-block;background:#22b99e;color:#082f32;text-decoration:none;border:0;border-radius:9px;padding:12px 18px;font-weight:bold;cursor:pointer;font-size:14px}
.btn.alt{background:#e7f5f2;color:#126c60}.btn.dark{background:#102542;color:white}.actions{display:flex;gap:9px;flex-wrap:wrap;margin-top:17px}
label{display:block;font-weight:bold;margin:13px 0 7px;font-size:14px}input,select,textarea{width:100%;padding:12px;border:1px solid #d8e0e9;border-radius:9px;font:14px Tahoma}
textarea{min-height:85px}.formgrid{display:grid;grid-template-columns:1fr 1fr;gap:0 18px}.full{grid-column:1/-1}
.notice{background:#fff6df;border-right:4px solid #e9b84f;padding:13px;border-radius:8px;line-height:1.8;margin:14px 0}
.flash{background:#fff0d5;padding:12px;border-radius:8px;margin-bottom:12px}
table{width:100%;border-collapse:collapse;background:white}th,td{text-align:right;padding:12px;border-bottom:1px solid #edf0f4;font-size:13px;vertical-align:top}th{background:#edf4f7}
.badge{display:inline-block;background:#e4f6f1;color:#167763;padding:6px 10px;border-radius:20px;font-size:12px;font-weight:bold}
.score{font-size:34px;color:#22b99e;font-weight:bold}ul{line-height:2}footer{text-align:center;color:#8793a3;font-size:12px;padding:20px}
@media(max-width:760px){.grid,.grid2,.formgrid{grid-template-columns:1fr}.hero h1{font-size:24px}}
@media print{header,nav,.no-print,footer{display:none!important}body{background:white}main{width:100%;margin:0}.card{box-shadow:none}}
"""
SHELL = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}} - HumanFirst AI</title><style>""" + CSS + """</style></head><body>
<header><div class="brand">HUMANFIRST AI<small>الذكاء الاصطناعي بإنسانية</small></div><nav>
<a href="/">الرئيسية</a><a href="/new">تقييم مهمة</a><a href="/list">التقييمات</a><a href="/about">عن النظام</a></nav></header>
<main>{% with ms=get_flashed_messages() %}{% for m in ms %}<div class="flash">{{m}}</div>{% endfor %}{% endwith %}{{body|safe}}</main>
<footer>HumanFirst AI · نموذج أولي محلي لدعم القرار الإداري · البيانات محفوظة على هذا الجهاز</footer></body></html>"""

def render(title, body, **data):
    return render_template_string(SHELL, title=title, body=render_template_string(body, **data))

@app.route("/")
def home():
    with conn() as c:
        total=c.execute("select count(*) from assessments").fetchone()[0]
        high=c.execute("select count(*) from assessments where score>=65").fetchone()[0]
        part=c.execute("select count(*) from assessments where score between 40 and 64").fetchone()[0]
    body="""<section class="hero"><div class="eyebrow">نموذج أولي لدعم القرار الإداري</div>
    <h1>التقنية تتطور… فلنجعل الإنسان يتطور معها.</h1>
    <p>يساعد HumanFirst AI المنشآت على دراسة مهام العمل وتحديد فرص استخدام الذكاء الاصطناعي، مع اقتراح إعادة توجيه وقت الموظفين وتطوير مهاراتهم. الهدف تحسين الإنتاجية دون جعل الاستغناء عن الموظفين الخيار الأول.</p>
    <div class="actions no-print"><a class="btn" href="/new">ابدأ تقييم مهمة</a><a class="btn alt" href="/list">عرض التقييمات</a></div></section>
    <div class="grid"><div class="card"><div class="muted">التقييمات المحفوظة</div><div class="metric">{{total}}</div></div>
    <div class="card"><div class="muted">فرص الأتمتة المرتفعة</div><div class="metric">{{high}}</div></div>
    <div class="card"><div class="muted">فرص الدعم الجزئي</div><div class="metric">{{part}}</div></div></div>
    <div class="grid2"><div class="card"><h3>ماذا يفعل النظام؟</h3><ul><li>تحليل طبيعة المهمة وتكرارها.</li><li>تقدير إمكانية الأتمتة أو الدعم الجزئي.</li><li>اقتراح دور بشري ذي قيمة.</li><li>تحديد مهارات يمكن تطويرها.</li></ul></div>
    <div class="card"><h3>مبدأ HumanFirst</h3><p>النظام لا يصدر قرارات توظيف أو تسريح ولا يقيس قيمة الموظف. يقدم مؤشرات أولية للإدارة، والقرار النهائي يبقى بشريًا.</p><div class="notice">التحليل الحالي قائم على قواعد محلية قابلة للتفسير، وليس نموذج ذكاء اصطناعي توليديًا أو تعلمًا آليًا.</div></div></div>"""
    return render("الرئيسية",body,total=total,high=high,part=part)

@app.route("/new",methods=["GET","POST"])
def new():
    if request.method=="POST":
        try:
            company=request.form["company"].strip(); job=request.form["job"].strip()
            task=request.form["task"].strip(); skills=request.form["skills"].strip()
            hours=float(request.form["hours"]); people=int(request.form["people"])
            rate=float(request.form.get("rate") or 0); kind=request.form["kind"]; human=request.form["human"]
            if not all([company,job,task,skills]) or hours<=0 or hours>168 or people<1 or rate<0: raise ValueError()
            score,level,advice,role,training,saved,monthly=analyze(task,skills,kind,human,hours,people,rate)
            with conn() as c:
                cur=c.execute("""insert into assessments(company,job,task,hours,people,skills,kind,human,rate,score,level,advice,human_role,training,saved_hours,monthly_saving,created)
                values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(company,job,task,hours,people,skills,kind,human,rate,score,level,advice,role,training,saved,monthly,datetime.now().strftime("%Y-%m-%d %H:%M")))
                c.commit(); rid=cur.lastrowid
            return redirect(url_for("detail",rid=rid))
        except Exception:
            flash("تحققي من تعبئة الحقول ومن صحة الساعات وعدد الموظفين والتكلفة.")
    body="""<div class="card"><div class="eyebrow">إدخال البيانات</div><h2>تقييم مهمة وظيفية جديدة</h2>
    <p class="muted">أدخلي بيانات المهمة كما تنفذ حاليًا. استخدمي بيانات تجريبية أو مجهولة الهوية.</p><form method="post"><div class="formgrid">
    <div><label>اسم الشركة / المنشأة *</label><input name="company" required placeholder="مثال: شركة النور"></div>
    <div><label>المسمى الوظيفي *</label><input name="job" required placeholder="مثال: موظف خدمة عملاء"></div>
    <div class="full"><label>المهمة المراد تقييمها *</label><textarea name="task" required placeholder="مثال: الرد على الاستفسارات المتكررة للعملاء"></textarea></div>
    <div><label>الساعات أسبوعيًا لكل موظف *</label><input name="hours" type="number" min=".1" max="168" step=".1" value="20" required></div>
    <div><label>عدد الموظفين *</label><input name="people" type="number" min="1" value="3" required></div>
    <div class="full"><label>المهارات المستخدمة *</label><textarea name="skills" required placeholder="التواصل، حل المشكلات، استخدام الحاسوب"></textarea></div>
    <div><label>طبيعة المهمة *</label><select name="kind"><option>متكرر ومنظم</option><option>معالجة بيانات</option><option>كتابة وتقارير</option><option>تواصل وخدمة</option><option>إبداعي أو تحليلي</option><option>حكم بشري أو تفاوض</option></select></div>
    <div><label>الحاجة للتواصل والحكم البشري</label><select name="human"><option>منخفض</option><option selected>متوسط</option><option>مرتفع</option></select></div>
    <div class="full"><label>تكلفة ساعة العمل (اختياري)</label><input name="rate" type="number" min="0" step=".01" value="5"></div></div>
    <div class="notice">لا تدخلي أسماء الموظفين أو معلوماتهم الشخصية. استخدمي بيانات افتراضية عند العرض.</div>
    <div class="actions"><button class="btn">حلّل المهمة واحفظ التقييم</button><a class="btn alt" href="/">إلغاء</a></div></form></div>"""
    return render("تقييم مهمة",body)

@app.route("/detail/<int:rid>")
def detail(rid):
    with conn() as c: r=c.execute("select * from assessments where id=?",(rid,)).fetchone()
    if not r: return redirect("/list")
    body="""<div class="card"><div class="eyebrow">نتيجة التقييم رقم {{r.id}}</div><h2>{{r.job}} — {{r.task}}</h2><p class="muted">{{r.company}} · {{r.created}}</p>
    <div class="grid"><div class="card"><div class="muted">مؤشر قابلية الأتمتة</div><div class="score">{{r.score}}/100</div><b class="badge">{{r.level}}</b></div>
    <div class="card"><div class="muted">وقت محتمل توفيره أسبوعيًا لكل موظف</div><div class="metric">{{r.saved_hours}} ساعة</div></div>
    <div class="card"><div class="muted">توفير شهري تقديري</div><div class="metric">{{"%.2f"|format(r.monthly_saving)}}</div><div class="small">بوحدة العملة المدخلة</div></div></div>
    <div class="grid2"><div class="card"><h3>التوصية الإدارية</h3><p>{{r.advice}}</p></div><div class="card"><h3>القيمة البشرية المقترحة</h3><p>{{r.human_role}}</p></div><div class="card"><h3>التدريب المقترح</h3><p>{{r.training}}</p></div><div class="card"><h3>بيانات المهمة</h3><p>النوع: {{r.kind}}<br>الحاجة البشرية: {{r.human}}<br>عدد الموظفين: {{r.people}}<br>الساعات: {{r.hours}}</p></div></div>
    <div class="notice"><b>تنبيه:</b> المؤشر والتوفير تقديرات مبسطة ناتجة عن قواعد ثابتة، وليسا نتائج ميدانية أو تنبؤات مؤكدة. يجب اختبار الأدوات فعليًا والتحقق من الجودة والتكلفة ومناقشة التوصيات مع الموظفين والإدارة. لا يعتمد قرار توظيف أو تسريح على هذا التقرير.</div>
    <div class="actions no-print"><button class="btn" onclick="window.print()">طباعة / حفظ PDF</button><a class="btn alt" href="/new">تقييم جديد</a><a class="btn dark" href="/list">كل التقييمات</a></div></div>"""
    return render("نتيجة التقييم",body,r=r)

@app.route("/list")
def listing():
    with conn() as c: rows=c.execute("select * from assessments order by id desc").fetchall()
    body="""<div class="card"><div class="eyebrow">سجل النظام</div><h2>التقييمات المحفوظة</h2><div class="actions no-print"><a class="btn" href="/new">إضافة تقييم</a><a class="btn alt" href="/export.csv">تصدير CSV لبرنامج Excel</a></div>
    {% if rows %}<div style="overflow-x:auto"><table><tr><th>#</th><th>المنشأة / الوظيفة</th><th>المهمة</th><th>المؤشر</th><th>التصنيف</th><th>التاريخ</th><th>التفاصيل</th></tr>
    {% for r in rows %}<tr><td>{{r.id}}</td><td>{{r.company}}<br><b>{{r.job}}</b></td><td>{{r.task[:65]}}</td><td>{{r.score}}/100</td><td>{{r.level}}</td><td>{{r.created}}</td><td><a class="btn alt" href="/detail/{{r.id}}">عرض</a></td></tr>{% endfor %}</table></div>{% else %}<p class="muted">لا توجد تقييمات بعد.</p>{% endif %}</div>"""
    return render("التقييمات",body,rows=rows)

@app.route("/about")
def about():
    body="""<div class="card"><div class="eyebrow">عن المشروع</div><h2>HumanFirst AI — الذكاء الاصطناعي بإنسانية</h2>
    <p style="line-height:2">نموذج أولي لنظام معلومات إداري يساعد المنشآت على دراسة مهام العمل وتحديد فرص استخدام الذكاء الاصطناعي مع الحفاظ على القيمة الإنسانية وتنمية المهارات.</p>
    <h3>حدود النسخة الحالية</h3><ul><li>التحليل قائم على قواعد ثابتة قابلة للتفسير، وليس نموذج تعلم آلي أو نموذجًا لغويًا.</li><li>النتائج تقديرية وتعتمد على صحة البيانات المدخلة.</li><li>تقدير الوقت والتكلفة افتراضي ويحتاج إلى قياس فعلي.</li><li>لا يصدر النظام قرارات توظيف أو تسريح.</li><li>البيانات محفوظة محليًا في قاعدة SQLite.</li></ul>
    <div class="notice">للعرض في الهاكاثون، قدّميه بوصفه نموذج إثبات مفهوم بمحرك قواعد محلي، واذكري أن اختبارًا ميدانيًا وتوسيع المعايير من خطوات التطوير القادمة.</div></div>"""
    return render("عن النظام",body)

@app.route("/export.csv")
def export():
    with conn() as c: rows=c.execute("select * from assessments order by id desc").fetchall()
    out=io.StringIO(); w=csv.writer(out)
    w.writerow(["ID","Company","Job","Task","Weekly hours","Employees","Skills","Task type","Human need","Hourly cost","Score","Level","Recommendation","Human role","Training","Potential hours saved","Estimated monthly saving","Date"])
    for r in rows: w.writerow(list(r))
    return Response("\\ufeff"+out.getvalue(),mimetype="text/csv; charset=utf-8",headers={"Content-Disposition":"attachment; filename=humanfirst_assessments.csv"})

if __name__=="__main__":
    init_db()
    print("\\nHumanFirst AI يعمل محليًا. افتحي: http://127.0.0.1:5000")
    app.run(host="127.0.0.1",port=5000,debug=False)
