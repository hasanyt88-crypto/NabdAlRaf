# لقطات للمراجعة البصرية: البداية، الدخول، والشاشات الرئيسية بعد إنشاء الإدارة.
# الاستخدام: python3 tests/shots.py <prefix>
import sys, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
prefix = sys.argv[1] if len(sys.argv) > 1 else 'cur'
OUT = ROOT / 'shots'; OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
    ctx.route('https://svc.test/**', lambda r, q: r.fulfill(status=200, body=''))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.on('dialog', lambda d: d.dismiss())
    pg.goto('file://' + str(ROOT / 'index.html')); pg.wait_for_timeout(4200)
    pg.screenshot(path=str(OUT / f'{prefix}-1-start.png'))
    for _ in range(5): pg.click('#brand', force=True); pg.wait_for_timeout(80)
    pg.fill('#sKey', 'NABD2026'); pg.fill('#sName', 'حسن الهتاري'); pg.fill('#sPass', '1234')
    pg.click('#sSetup button.btn.blue'); pg.wait_for_timeout(500)
    for i, pid in enumerate(['pgHome', 'pgDaily', 'pgReports', 'pgSettings']):
        pg.evaluate("(x)=>goPg(x)", pid); pg.wait_for_timeout(350)
        pg.screenshot(path=str(OUT / f'{prefix}-{i+2}-{pid}.png'))
    print('pageerrors:', errs)
    br.close()
