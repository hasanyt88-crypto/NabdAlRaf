from playwright.sync_api import sync_playwright
import os,json,datetime
path='file://'+os.path.abspath('index.html')
today=datetime.date.today(); ds=today.isoformat(); mon=ds[:7]
store={}
def valid(tok,key):
    if tok=='ADMINTOKEN': return True
    auth=json.loads(store.get('auth','{}') or '{}'); code=tok.split('.')[0]
    if auth.get(code)!=tok: return False
    if key.startswith('to_'): return key=='to_'+code
    if key.startswith('r_'):
        rep=key.split('_')[1]
        if rep==code: return True
        return rep in [r['code'] for r in json.loads(store.get('to_'+code,'{}') or '{}').get('reps',[])]
    if key in ('master','ann') or key.startswith('a_') or key.startswith('st_'): return True
    return False
def handler(route,req):
    b=json.loads(req.post_data or '{}'); tok=b.get('token',''); op=b.get('op'); key=b.get('key','')
    if not valid(tok,key): return route.fulfill(status=403,body='{}')
    if op=='put': store[key]=b.get('value',''); return route.fulfill(status=200,body='{"ok":true}')
    return route.fulfill(status=200,body=store.get(key,''))
results=[]
def check(name,ok): results.append((name,bool(ok)))
with sync_playwright() as p:
    br=p.chromium.launch(args=['--no-sandbox'])
    ctx=br.new_context(viewport={'width':360,'height':760}); ctx.route('https://svc.test/**',handler)
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
    pg.on('dialog',lambda d:d.dismiss())
    pg.goto(path); pg.wait_for_timeout(3800)
    check('شاشة الترحيب تنتهي وتظهر الدخول', pg.is_visible('#sLogin') and not pg.is_visible('#splash'))
    # إنشاء الإدارة من النقرات الخمس
    for _ in range(5): pg.click('#brand',force=True); pg.wait_for_timeout(80)
    check('خمس نقرات تفتح إنشاء الإدارة', pg.is_visible('#sSetup'))
    pg.fill('#sKey','NABD2026'); pg.fill('#sName','حسن الهتاري'); pg.fill('#sPass','1234'); pg.click('#sSetup button.btn.blue'); pg.wait_for_timeout(400)
    check('الإدارة تدخل التطبيق', pg.is_visible('#app'))
    pg.evaluate("()=>goPg('pgSettings')"); pg.wait_for_timeout(200)
    pg.fill('#urlIn','https://svc.test/flow'); pg.fill('#admKeyIn','ADMINTOKEN'); pg.evaluate("()=>saveUrl()"); pg.wait_for_timeout(200)
    check('حفظ الرابط ورمز الإدارة', pg.evaluate("()=>db().url==='https://svc.test/flow'"))
    # بيانات تجريبية: مشرف ومندوب وأصناف وهدف
    pg.evaluate("""()=>{const m={items:[{code:'A1',name:'بسكويت',cat:'ب',dept:'صناعة',weight:0.5,pn:100,ps:200}],areas:[{name:'صنعاء'}],supNames:[{name:'فهد',area:'صنعاء'}],reps:[{code:'170000788',name:'محمد',branch:'صنعاء',spec:'تجزئة',region:'شمال',sup:'فهد',bc:'',sc:'',ac:'',tc:''}],targets:[{rep:'170000788',icode:'A1',month:'%s',qty:30}]}; saveMaster(m,true);}""" % mon)
    pg.evaluate("()=>publishAll()"); pg.wait_for_timeout(500)
    check('النشر يكتب الصلاحيات والبيانات', 'auth' in store and 'master' in store)
    auth=json.loads(store['auth']); sup_code=[k for k in auth if k.startswith('S-')][0]; sup_tok=auth[sup_code]
    # تقرير مندوب ثم اعتماد من المشرف
    pg.evaluate("()=>logout()"); pg.wait_for_timeout(200)
    pg.fill('#uName',sup_code); pg.fill('#uPass',sup_tok.split('.',1)[1]); pg.click('#sLogin button.btn.green'); pg.wait_for_timeout(700)
    check('دخول المشرف', pg.is_visible('#app'))
    pages=['pgHome','pgDaily','pgStock','pgItems','pgReports','pgSettings']
    for pgid in pages:
        pg.evaluate("(x)=>goPg(x)",pgid); pg.wait_for_timeout(350)
        vis=pg.is_visible('#'+pgid)
        check('صفحة '+pgid+' تفتح للمشرف', vis)
    pg.evaluate("(x)=>goPg(x)",'pgInvites'); pg.wait_for_timeout(300)
    check('الدعوات تفتح للمشرف (فريقه فقط)', pg.is_visible('#pgInvites'))
    pg.evaluate("()=>goPg('pgDaily')"); pg.wait_for_timeout(300)
    pg.evaluate("()=>{ document.getElementById('dRep').value='170000788'; loadDaily(); }"); pg.wait_for_timeout(300)
    pg.click('#ddBtn'); pg.wait_for_timeout(200)
    pg.fill('#dItems input[data-di="A1"][data-f="c"]','10'); pg.fill('#dItems input[data-di="A1"][data-f="r"]','2')
    pg.evaluate("()=>saveDaily()"); pg.wait_for_timeout(500)
    check('حفظ التقرير اليومي يعتمد ويكتب نسخة الإدارة', store.get('a_'+ds+'_170000788'))
    pg.evaluate("()=>goPg('pgReports')"); pg.wait_for_timeout(300)
    pg.evaluate("(ds)=>{ document.getElementById('dayRep').value=ds; }",ds)
    pg.evaluate("()=>dailyReportShow()"); pg.wait_for_timeout(700)
    check('التقرير اليومي يعرض المندوب بالأرقام الصحيحة', pg.evaluate("()=>document.querySelector('#dayOut tbody tr')?.cells[4]?.textContent")=='10')
    pg.evaluate("()=>goPg('pgHome')"); pg.wait_for_timeout(900)
    check('الداشبورد يعرض 14 مؤشراً', pg.evaluate("()=>document.querySelectorAll('#dCards .kc').length")==14)
    check('الشريط السفلي يحوي الأقسام الثلاثة', pg.is_visible('.bBrand') and pg.is_visible('.bTabs') and pg.is_visible('.bPulseBox'))
    pg.evaluate("()=>logout()"); pg.wait_for_timeout(200)
    # حساب المندوب
    rep_tok=None
    for k,v in auth.items():
        if not k.startswith('S-'): rep_tok=(k,v)
    pg.fill('#uName',rep_tok[0]); pg.fill('#uPass',rep_tok[1].split('.',1)[1]); pg.click('#sLogin button.btn.green'); pg.wait_for_timeout(700)
    check('دخول المندوب يعرض شاشة التقرير', pg.is_visible('#sRep'))
    pg.evaluate("()=>logout()"); pg.wait_for_timeout(200)
    # كلمة سر خاطئة
    pg.fill('#uName',sup_code); pg.fill('#uPass','wrong'); pg.click('#sLogin button.btn.green'); pg.wait_for_timeout(500)
    check('كلمة السر الخاطئة مرفوضة', pg.is_visible('#sLogin'))
    check('لا توجد أخطاء في الصفحة', not errs)
    if errs: print('ERRORS:',errs)
    br.close()
ok=sum(1 for _,v in results if v)
for n,v in results: print(('PASS' if v else 'FAIL'),n)
print(f'\n{ok}/{len(results)} passed')
