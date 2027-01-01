// اختبارات الطبقة. تعمل بـ: node tests/api-v2.test.js
const assert = require('assert');
const api = require('../api-v2.js');

let passed = 0;
function t(name, fn) {
  return Promise.resolve().then(fn).then(() => { passed++; console.log('PASS', name); })
    .catch(e => { console.error('FAIL', name, e.message); process.exitCode = 1; });
}
function fakeRes(status, text) { return { status, text: () => Promise.resolve(text) }; }

(async () => {
  await t('يرفض مفتاحاً فيه ..', () => assert.throws(() => api.validateKey('cm_..x'), { code: 'INVALID_KEY' }));
  await t('يرفض مفتاحاً بمسار', () => assert.throws(() => api.validateKey('cm_2027/x'), { code: 'INVALID_KEY' }));
  await t('يقبل مفتاح cm_ صحيح', () => assert.strictEqual(api.validateKey('cm_2027-01_R001'), 'cm_2027-01_R001'));
  await t('يرفض JSON غير قابل للتحويل', () => {
    const c = {}; c.self = c;
    assert.throws(() => api.serializeValue(c), { code: 'INVALID_VALUE' });
  });
  await t('يرفض قيمة تتجاوز 1 ميغابايت', () => assert.throws(
    () => api.serializeValue({ x: 'a'.repeat(1024 * 1024) }), { code: 'INVALID_VALUE' }));
  await t('put يتطلب expectedVersion', () => assert.throws(
    () => api.buildRequest({ op: 'put', key: 'cm_2027-01_R001', payload: {}, token: 't' }), { code: 'INVALID_REQUEST' }));
  await t('op غير معروف مرفوض', () => assert.throws(
    () => api.buildRequest({ op: 'delete', key: 'ann_1', token: 't' }), { code: 'INVALID_OP' }));
  await t('الترويسة تحمل الرمز', () => {
    const r = api.buildRequest({ op: 'get', key: 'ann_1', token: 'abc' });
    assert.strictEqual(r.headers.Authorization, 'Bearer abc');
    assert.ok(r.body.requestId && r.body.requestId.length > 10);
    assert.strictEqual(r.body.token, undefined);
  });
  await t('HTTP 200 بدون ok:true تُعد فشلاً', () => assert.throws(
    () => api.interpret(200, { data: 1 }), { code: 'SERVER_ERROR' }));
  await t('رد ok مع رقم إصدار ينجح', () => {
    const r = api.interpret(200, { ok: true, version: 3, requestId: 'x', data: {} });
    assert.strictEqual(r.version, 3);
  });
  await t('409 يُترجم إلى VERSION_CONFLICT', () => assert.throws(
    () => api.interpret(409, { ok: false, error: { code: 'VERSION_CONFLICT', message: 'm' } }), { code: 'VERSION_CONFLICT' }));
  await t('الرد غير JSON يصبح SERVER_ERROR', () => assert.throws(
    () => api.interpret(502, null), { code: 'SERVER_ERROR' }));

  await t('إعادة المحاولة عند الشبكة بالمعرّف نفسه', async () => {
    let calls = []; let n = 0;
    const f = (u, o) => { n++; calls.push(JSON.parse(o.body).requestId);
      if (n < 2) return Promise.reject(new Error('net'));
      return Promise.resolve(fakeRes(200, JSON.stringify({ ok: true, version: 1, requestId: calls[0], data: {} }))); };
    const r = await api.put('http://x', 't', 'cm_2027-01_R001', { a: 1 }, 0, f, 'fixed-id');
    assert.strictEqual(r.version, 1);
    assert.deepStrictEqual(calls, ['fixed-id', 'fixed-id']);
  });
  await t('لا إعادة محاولة عند 409', async () => {
    let n = 0;
    const f = () => { n++; return Promise.resolve(fakeRes(409, JSON.stringify({ ok: false, error: { code: 'VERSION_CONFLICT', message: 'm' } }))); };
    await assert.rejects(api.put('http://x', 't', 'cm_2027-01_R001', {}, 0, f), { code: 'VERSION_CONFLICT' });
    assert.strictEqual(n, 1);
  });
  await t('لا إعادة محاولة عند 403', async () => {
    let n = 0;
    const f = () => { n++; return Promise.resolve(fakeRes(403, JSON.stringify({ ok: false, error: { code: 'FORBIDDEN', message: 'm' } }))); };
    await assert.rejects(api.get('http://x', 't', 'cm_2027-01_R001', f), { code: 'FORBIDDEN' });
    assert.strictEqual(n, 1);
  });
  await t('ينتهي بعد 3 محاولات عند انقطاع دائم', async () => {
    let n = 0;
    const f = () => { n++; return Promise.reject(new Error('down')); };
    await assert.rejects(api.get('http://x', 't', 'ann_1', f), { code: 'NETWORK' });
    assert.strictEqual(n, 3);
  });

  console.log(`\n${passed} passed`);
})();
