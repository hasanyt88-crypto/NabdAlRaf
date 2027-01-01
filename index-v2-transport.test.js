// يختبر مسار v2 في kvCall داخل index.html ضد المخدم الوهمي (يتطلب mock_v2.py على 8799).
const fs = require('fs'), assert = require('assert');
const src = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const a = src.indexOf('const _kvVer=new Map();');
const b = src.indexOf('async function kvCall(token,body){', a);
const endMarker = '  return t;\n}\n';
const c = src.indexOf(endMarker, b) + endMarker.length;
const chunk = src.slice(a, c);
const URL_V2 = 'http://127.0.0.1:8799/v2';
const ctx = { SVC: () => URL_V2, navigator: { onLine: true }, crypto: globalThis.crypto, fetch: globalThis.fetch,
  localStorage: { getItem: () => '1' }, AbortController, setTimeout, clearTimeout, console };
const names = ['_kvVer','v2On','kvCallV2','v2ErrMsg','kvCall'];
const factory = new Function(...Object.keys(ctx), chunk + '\nreturn {kvCall,kvCallV2,_kvVer};');
const api = factory(...Object.values(ctx));
const { kvCall } = api;
const REP1 = 'rep1-token-demo', REP2 = 'rep2-token-demo', SUP = 'sup-token-demo';
const k = 'cm_2028-01_R001_' + Date.now().toString(36).slice(-5);

(async () => {
  // حفظ جديد (بدون قراءة مسبقة)
  let r = await kvCall(REP1, { op: 'put', key: k, value: JSON.stringify({ s: 1 }) });
  assert.ok(JSON.parse(r).ok); console.log('PASS حفظ جديد بدون قراءة مسبقة');
  // قراءة ترجع النص بالشكل المتوقع
  let g = await kvCall(REP1, { op: 'get', key: k });
  assert.deepStrictEqual(JSON.parse(g), { s: 1 }); console.log('PASS قراءة ترجع البيانات كنص JSON');
  // كتابة بعد القراءة تستخدم الإصدار المعروف
  await kvCall(REP1, { op: 'put', key: k, value: JSON.stringify({ s: 2 }) });
  console.log('PASS تحديث بعد القراءة');
  // تعارض: جهاز آخر يكتب (المشرف يقرأ ثم يكتب) ثم نكتب بإصدار قديم
  api._kvVer.set(REP1 + '|' + k, 1);  // نحاكي إصداراً قديماً محفوظاً
  await assert.rejects(kvCall(REP1, { op: 'put', key: k, value: JSON.stringify({ s: 9 }) }),
    /جهاز آخر/); console.log('PASS تعارض يُعرض برسالة عربية واضحة');
  // مندوب آخر لا يقرأ
  await assert.rejects(kvCall(REP2, { op: 'get', key: k }), /لا تملك صلاحية/);
  console.log('PASS صلاحية المندوب الآخر مرفوضة برسالة واضحة');
  // مفتاح غير موجود يعيد نصاً فارغاً (تتوقعه kvGet)
  assert.strictEqual(await kvCall(REP1, { op: 'get', key: 'cm_2099-01_R001' }), '');
  console.log('PASS مفتاح غير موجود يعيد فارغاً');
  // رمز خاطئ
  await assert.rejects(kvCall('wrong', { op: 'get', key: k }), /الرمز غير صحيح/);
  console.log('PASS الرمز الخاطئ برسالة واضحة');
  console.log('\nindex-v2-transport OK');
})().catch(e => { console.error('FAIL', e.message); process.exit(1); });
