// تكامل: طبقة العميل ضد المخدم الوهمي الحي. يتطلب تشغيل mock_v2.py على المنفذ 8799.
const assert = require('assert');
const api = require('../api-v2.js');
const URL_V2 = 'http://127.0.0.1:8799/v2';
const REP1 = 'rep1-token-demo', REP2 = 'rep2-token-demo', SUP = 'sup-token-demo';
const key = 'cm_2027-12_R001';

(async () => {
  // مفتاح جديد لكل تشغيل لتجنب التعارض مع تشغيلات سابقة
  const k = key + '_' + Date.now().toString(36).slice(-4);
  const k2 = 'cm_2027-12_R002_' + Date.now().toString(36).slice(-4);
  let r = await api.put(URL_V2, REP1, k, { sales: 10 }, 0);
  assert.strictEqual(r.version, 1); console.log('PASS حفظ جديد يرجع الإصدار 1');
  r = await api.get(URL_V2, REP1, k);
  assert.deepStrictEqual(r.data, { sales: 10 }); console.log('PASS قراءة المندوب لبياناته');
  await assert.rejects(api.get(URL_V2, REP2, k), { code: 'FORBIDDEN' }); console.log('PASS مندوب آخر لا يقرأ');
  await assert.rejects(api.put(URL_V2, REP1, k, { sales: 99 }, 0), { code: 'VERSION_CONFLICT' });
  console.log('PASS تعارض الإصدار يُرفض');
  r = await api.put(URL_V2, REP1, k, { sales: 11 }, 1);
  assert.strictEqual(r.version, 2); console.log('PASS تحديث بالإصدار الصحيح');
  r = await api.get(URL_V2, SUP, k);
  assert.strictEqual(r.version, 2); console.log('PASS المشرف يقرأ فريقه');
  await assert.rejects(api.put(URL_V2, REP1, 'ann_x', { a: 1 }, 0), { code: 'FORBIDDEN' });
  console.log('PASS مندوب لا يكتب المفاتيح العامة');
  await assert.rejects(api.get(URL_V2, REP1, 'bad/../x'), { code: 'INVALID_KEY' });
  console.log('PASS المفتاح الخطأ يُرفض قبل الإرسال');
  r = await api.put(URL_V2, REP2, k2, { ok: true }, 0);
  assert.strictEqual(r.version, 1); console.log('PASS مندوب آخر يحفظ بياناته');
  console.log('\nintegration OK');
})().catch(e => { console.error('FAIL', e.code || '', e.message); process.exit(1); });
