# يختبر خانة البرنامج الشهري: العرض للإدارة فقط، الفترة، وسحب البرنامج من الخادم المزيف.
import json, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
served = {'master': json.dumps({'items': [], 'reps': [], 'targets': [],
                                 'prog': {'2027-02': {'A1': 5}, '2027-03': {'A1': 4, 'B2': 3}}})}
res = []
def check(n, ok): res.append((n, bool(ok)))
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    def handler(route, req):
        b = json.loads(req.post_data or '{}')
        if b.get('op') == 'get': return route.fulfill(status=200, body=served.get(b.get('key'), ''))
        return route.fulfill(status=200, body='{"ok":true}')
    ctx.route('https://svc.test/**', handler)
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.dismiss())
    pg.goto('file://' + str(ROOT / 'index.html')); pg.wait_for_timeout(3800)
    for _ in range(5): pg.click('#brand', force=True); pg.wait_for_timeout(80)
    pg.fill('#sKey', 'NABD2026'); pg.fill('#sName', 'حسن'); pg.fill('#sPass', '1234')
    pg.click('#sSetup button.btn.blue'); pg.wait_for_timeout(400)
    pg.evaluate("()=>{ const d=db(); d.adminKey='ADMINTOKEN'; d.url='https://svc.test/flow'; dbSave(d) }")
    pg.evaluate("()=>goPg('pgSettings')"); pg.wait_for_timeout(300)
    check('الخانة تظهر للإدارة', pg.is_visible('#progBox'))
    pg.evaluate("()=>{ const d=db(); d.master=Object.assign({},d.master||{},{prog:{'2027-01':{A1:5}}}); dbSave(d); renderProgBox(); }")
    pg.wait_for_timeout(200)
    check('القائمة تعرض الشهر المحفوظ', pg.evaluate("()=>document.querySelectorAll('#progMonSel option').length")==1)
    period = pg.evaluate("()=>{ const s=document.getElementById('progMonSel'); s.value='2027-01'; renderProgPeriod(); return document.getElementById('progPeriod').textContent }")
    check('الفترة من أول الشهر إلى آخره', '2027-01-01' in period and '2027-01-31' in period)
    pg.evaluate("()=>pullProgSafe()"); pg.wait_for_timeout(600)
    months = pg.evaluate("()=>Object.keys(db().master.prog).sort()")
    check('السحب يحدّث البرنامج من الخادم', months == ['2027-02', '2027-03'])
    check('القائمة تُحدَّث بعد السحب', pg.evaluate("()=>document.querySelectorAll('#progMonSel option').length")==2)
    pg.evaluate("()=>{ logout() }"); pg.wait_for_timeout(300)
    br.close()
for n, ok in res: print('PASS' if ok else 'FAIL', n)
print('ALL PASS' if all(ok for _, ok in res) else 'SOME FAILED')
