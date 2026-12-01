#!/usr/bin/env python3
from pathlib import Path
import json, re, shutil, subprocess, sys

src, old, target = map(Path, sys.argv[1:4])
if len(sys.argv) != 4 or not (src / "app.js").is_file() or not (old / "app.js").is_file():
    raise SystemExit("Required dev15/dev17 source files are missing")
if target.exists():
    shutil.rmtree(target)
shutil.copytree(src, target)

def old_line(prefix):
    found = [line for line in (old / "app.js").read_text().splitlines() if line.startswith(prefix)]
    if len(found) != 1:
        raise SystemExit("Expected one previous implementation: " + prefix)
    return found[0]

def replace_once(path, before, after):
    p = target / path
    value = p.read_text()
    if before not in value:
        raise SystemExit("Expected source fragment missing: " + path)
    p.write_text(value.replace(before, after, 1))

s = (target / "app.js").read_text()
source_before = "function render(){const active=activeRabbits();$('totalCount').textContent=active.length;"
source_after = "function render(){const active=activeRabbits();$('youngCount').textContent=active.filter(r=>!!r.litterId).length;$('totalCount').textContent=active.length;"
if source_before not in s: raise SystemExit("Dashboard render anchor missing")
s = s.replace(source_before, source_after, 1)
source_before = "(summaryFilter==='male'&&r.sex==='ذكر'))&&(!q||"
source_after = "(summaryFilter==='male'&&r.sex==='ذكر')||(summaryFilter==='young'&&!!r.litterId))&&(!q||"
if source_before not in s: raise SystemExit("Dashboard filter anchor missing")
s = s.replace(source_before, source_after, 1)
replace_once("app.js", "(summaryFilter==='male'&&r.sex==='ذكر'))&&(!q||",
             "(summaryFilter==='male'&&r.sex==='ذكر')||(summaryFilter==='young'&&!!r.litterId))&&(!q||")

old_app = (old / "app.js").read_text().splitlines()
def old_line(prefix):
    found = [line for line in old_app if line.startswith(prefix)]
    if len(found) != 1:
        raise SystemExit("Expected one previous implementation: " + prefix)
    return found[0]

a = s.index("function renderArchive(){")
b = s.index("\n", a)
archive_line = old_line("function renderArchive(){").replace("r.archiveDate]", "r.archiveDate,...(r.previousIds||[])]")
s = s[:a] + archive_line + s[b:]

delete_button = '<button class="small-btn" type="button" data-litter-edit="${esc(l.id)}">تعديل الولادة</button><button class="small-btn" type="button" data-litter-delete="${esc(l.id)}">حذف سجل الولادة</button>'
if delete_button not in s:
    raise SystemExit("Birth-delete button was not found")
s = s.replace(delete_button, '<button class="small-btn" type="button" data-litter-edit="${esc(l.id)}">تعديل الولادة</button>', 1)

a = s.index("$('litterList').addEventListener('click'")
b = s.index("$('birthDate').value=today();$('financeDate').value=today();", a)
click = old_line("$('litterList').addEventListener('click'")
submit = old_line("$('litterEditForm').onsubmit=")
submit, n = re.subn(r"for\(let i=kits\.length\+1;i<=count;i\+\+\)\{db\.rabbits\.push\(\{id:uid\(\),name:.*?,sex:",
                    "for(let i=kits.length+1;i<=count;i++){const kitId=nextKitId();db.rabbits.push({id:kitId,name:kitId,sex:",
                    submit, count=1)
if n != 1:
    raise SystemExit("Could not preserve B-series IDs in birth correction")
close = old_line("$('closeLitterEdit').onclick=")
s = s[:a] + "\n".join([click, submit, close]) + "\n" + s[b:]

a = s.index("$('financeList').addEventListener('click'")
b = s.index("$('financeForm').onsubmit=e=>", a)
click = old_line("$('financeList').addEventListener('click'")
click = click.replace("لا يمكن حذف عملية بيع مرتبطة بأرانب مؤرشفة؛ حتى لا تتعارض الحسابات مع الأرشيف. صحّح العملية من سجلاتها أولاً.", "لا يمكن حذف حركة مرتبطة بسجل أرنب حتى لا ينفصل المال عن الأرشيف أو القطيع. صحّح السجل المرتبط أولاً.")
click = click.replace("if(i>=0&&list[i].rabbitIds?.length)", "if(i>=0&&(list[i].rabbitIds?.length||list[i].rabbitId))")
submit = old_line("$('financeEditForm').onsubmit=")
submit = submit.replace("if(kind==='sale'&&Array.isArray(item.rabbitIds))",
    "if(item.kind==='purchase'){const rabbit=db.rabbits.find(r=>r.id===item.rabbitId);if(rabbit)rabbit.purchaseDate=date;}if(kind==='sale'&&Array.isArray(item.rabbitIds))")
close = old_line("$('closeFinanceEdit').onclick=")
s = s[:a] + "\n".join([click, submit, close]) + "\n" + s[b:]

pattern = r"if\(/\(\?:الصغار\|الخلفه\|الارانب الصغيره\)/\.test\(t\)\)"
s, n = re.subn(pattern, "if(/(?:الصغار|الخلفه|الخلفة|الخلفه الصغيره|الخلفة الصغيرة|الارانب الصغيره|الارانب الصغار|كم صغير|كم عدد الصغار|قديش صغار)/.test(t))", s, count=1)
if n != 1:
    raise SystemExit("Voice young-count intent was not found")
(target / "app.js").write_text(s)

hpath = target / "index.html"
h = hpath.read_text()
male = '      <article class="summary summary-card summary-male" role="button" tabindex="0" data-summary="male" aria-label="عرض الذكور"><span>الذكور</span><strong id="maleCount">0</strong></article>'
if male not in h:
    raise SystemExit("Male summary card missing")
h = h.replace(male, male + '\n      <article class="summary summary-card summary-young" role="button" tabindex="0" data-summary="young" aria-label="عرض الخلفة الصغيرة"><span>الخلفة الصغيرة</span><strong id="youngCount">0</strong></article>', 1)
old_html = (old / "index.html").read_text()
dialogs = []
for dialog_id in ("litterEditDialog", "financeEditDialog"):
    match = re.search(r'  <dialog id="' + dialog_id + r'">.*?</dialog>', old_html, re.S)
    if not match:
        raise SystemExit("Missing edit dialog: " + dialog_id)
    dialogs.append(match.group(0))
anchor = '  <input type="file" id="restoreInput" accept="application/json" hidden>'
if anchor not in h:
    raise SystemExit("Restore input anchor missing")
h = h.replace(anchor, "\n".join(dialogs) + "\n" + anchor, 1)
h = h.replace("0.8.32-dev.15", "0.8.32-dev.17")
hpath.write_text(h)

css = target / "styles.css"
css.write_text(css.read_text() + '\n.summary-young{background:linear-gradient(135deg,#087f72,#22a699)}\n.summary-grid[aria-label="ملخص المزرعة"] .summary-young{background:#087f72!important;background-image:linear-gradient(135deg,#087f72,#22a699)!important}\n')
pkg = target / "package.json"
p = json.loads(pkg.read_text()); p["version"] = "0.8.32-dev.17"
pkg.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n")
tick = chr(96)
cache_pattern = "CACHE_NAME = " + re.escape(tick) + r"\$\{CACHE_PREFIX\}v\d+" + re.escape(tick)
sw = target / "sw.js"
sw_text, n = re.subn(cache_pattern, "CACHE_NAME = " + tick + "${CACHE_PREFIX}v59" + tick, sw.read_text(), count=1)
if n != 1:
    raise SystemExit("Could not advance offline cache namespace")
sw.write_text(sw_text)

for name in ("dev16-regressions.test.cjs", "dev17-display.test.cjs"):
    shutil.copy(old / "tests" / name, target / "tests" / name)
p = target / "tests/agreed-five-fixes.test.cjs"
t = p.read_text().replace("assert.match(app, /if\\(edit\\)\\{const l=db\\.litters\\.find/);", "assert.match(app, /\\$\\('litterEditForm'\\)\\.onsubmit/);")
t = t.replace("assert.match(app, /Object\\.assign\\(item,\\{item:name\\.trim\\(\\),amount:n,date:d,notes:notes\\.trim\\(\\)\\}\\);if\\(item\\.kind==='purchase'\\)/);",
              "assert.match(app, /Object\\.assign\\(item,\\{item:name,amount,date,notes\\}\\)/);")
p.write_text(t)
for name in ("gender-ui.test.cjs", "voice-assistant.test.cjs"):
    p = target / "tests" / name
    p.write_text(p.read_text().replace("v58", "v59").replace("0.8.32-dev.15", "0.8.32-dev.17"))
p = target / "tests/gender-ui.test.cjs"
p.write_text(p.read_text().replace(r"dev\.15", r"dev\.17").replace("assert.equal((html.match(/data-summary=/g)||[]).length, 4);", "assert.equal((html.match(/data-summary=/g)||[]).length, 5);"))
p = target / "tests/workflow-safety.test.cjs"
p.write_text(p.read_text().replace("dev15", "dev17").replace(r"dev\.15", r"dev\.17").replace("0.8.32-dev.15", "0.8.32-dev.17").replace("v58", "v59"))
p.write_text(t)

workflow = target / ".github/workflows/android-apk.yml"
w = workflow.read_text().replace("dev15", "dev17").replace("0.8.32-dev.15", "0.8.32-dev.17").replace("branches: [main]", "branches: [dev17-corrected]")
workflow.write_text(w)

(target / "RELEASE_NOTES_0.8.32_DEV17_AR.md").write_text("""# تحديث dev.17 المصحح — أساس dev14 مع إصلاحات dev15 المنتقاة

- أساس المصدر: أرشيف dev14 الأصلي، عبر حزمة dev15 التي بُنيت عليه واجتازت 87 اختباراً.
- الحفاظ على معرّفات M### وF### وB### وتحويل B إلى M/F مع حفظ المعرّف السابق وروابطه.
- إضافة بطاقة مستقلة للخلفة الصغيرة والبحث الصوتي بعبارات فلسطينية مثل «قديش صغار».
- منع الحذف النهائي لسجل الولادة، وتعديل تاريخ/عدد الولادة مع منع تقليل العدد دون حذف سجلات الصغار، وإنشاء معرّفات B جديدة عند زيادة العدد.
- إضافة تعديل مالي واضح مع تحديث تواريخ الأرشفة/الشراء المرتبطة.
- تحسين البحث في الأرشيف ليشمل المعرّف الحالي والسابق والتاريخ والقفص وسبب الأرشفة.
- لم يُبنَ APK ولم يُختبر على هاتف في هذه المرحلة.
""")
(target / "BUILD_STATUS_AR.md").write_text("""# حالة المشروع — 0.8.32-dev.17 (إعادة تأسيس)

- أساس العمل: dev14؛ تم اعتماد dev15 لأنه مبني على dev14 واجتاز 87/87 اختباراً.
- لم تُستخدم ملفات dev16/dev17 القديمة كأساس.
- أُعيد تطبيق إصلاحات الأرشيف وتعديل الولادات والمال، مع الحفاظ على دورة معرّفات الأرانب والخلفة في dev15.
- تمت إضافة بطاقة الخلفة الصغيرة وعبارات فلسطينية لطلب عدد الصغار.
- الاختبارات والبناء النهائي قيد التحقق؛ لا توجد نسخة APK معتمدة أو مختبرة على الهاتف حتى الآن.
""")
subprocess.run(["node", "scripts/sync-www.cjs"], cwd=target, check=True)
print("Corrected dev17 source prepared")
