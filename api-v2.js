/* طبقة اتصال نبض رف مع الخادم v2 (عقد nabd-api-contract-v2).
   لا تعتمد على DOM. تعمل في المتصفح وفي Node للاختبار. */
(function (root) {
  'use strict';

  var KEY_RE = /^(cm|st|r|a|ann|month|master|auth|to)_[A-Za-z0-9_\-]{1,80}$/;
  var MAX_VALUE_BYTES = 1024 * 1024;
  var MAX_RETRIES = 3;

  function ApiError(code, message, status) {
    var e = new Error(message || code);
    e.code = code;
    e.status = status || 0;
    return e;
  }

  function uuid() {
    if (root.crypto && root.crypto.randomUUID) return root.crypto.randomUUID();
    // احتياط للبيئات القديمة
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
      var r = Math.random() * 16 | 0, v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
  }

  function byteLength(str) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(str).length;
    return unescape(encodeURIComponent(str)).length;
  }

  function validateKey(key) {
    if (typeof key !== 'string' || !KEY_RE.test(key) || key.indexOf('..') !== -1) {
      throw ApiError('INVALID_KEY', 'المفتاح غير مسموح');
    }
    return key;
  }

  // يحوّل القيمة إلى نص JSON ويتحقق منه قبل الإرسال، فلا نرسل بيانات تالفة للخادم.
  function serializeValue(payload) {
    var text;
    try { text = JSON.stringify(payload); } catch (e) { throw ApiError('INVALID_VALUE', 'تعذّر تحويل البيانات'); }
    if (typeof text !== 'string') throw ApiError('INVALID_VALUE', 'البيانات غير صالحة');
    if (byteLength(text) >= MAX_VALUE_BYTES) throw ApiError('INVALID_VALUE', 'الحجم يتجاوز 1 ميغابايت');
    return text;
  }

  function buildRequest(opts) {
    var op = opts.op;
    if (op !== 'get' && op !== 'put') throw ApiError('INVALID_OP', 'op يجب أن يكون get أو put');
    var body = { requestId: opts.requestId || uuid(), op: op, key: validateKey(opts.key) };
    if (op === 'put') {
      body.value = serializeValue(opts.payload);
      if (typeof opts.expectedVersion !== 'number' || opts.expectedVersion < 0 || Math.floor(opts.expectedVersion) !== opts.expectedVersion) {
        throw ApiError('INVALID_REQUEST', 'expectedVersion مطلوب في put');
      }
      body.expectedVersion = opts.expectedVersion;
    }
    return {
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + (opts.token || '') },
      body: body
    };
  }

  // يتحقق من شكل الرد. HTTP 200 وحدها لا تكفي.
  function interpret(status, json) {
    if (!json || typeof json !== 'object') throw ApiError('SERVER_ERROR', 'رد غير صالح من الخادم', status);
    if (json.ok === true) {
      if (typeof json.version !== 'number') throw ApiError('SERVER_ERROR', 'الرد لا يحمل رقم الإصدار', status);
      return { ok: true, version: json.version, requestId: json.requestId, data: json.data };
    }
    var err = json.error || {};
    throw ApiError(err.code || 'SERVER_ERROR', err.message || 'فشل الطلب', status);
  }

  function isRetryable(e) {
    // نعيد المحاولة فقط عند انقطاع الشبكة أو خطأ الخادم، وبالمعرّف نفسه لأن الكتابة idempotent.
    return !!e && (e.code === 'NETWORK' || (e.code === 'SERVER_ERROR' && e.status >= 500));
  }

  function send(url, req, fetchImpl) {
    var f = fetchImpl || (root.fetch && root.fetch.bind(root));
    return f(url, { method: 'POST', headers: req.headers, body: JSON.stringify(req.body) })
      .catch(function () { throw ApiError('NETWORK', 'تعذّر الاتصال بالخادم'); })
      .then(function (res) {
        return res.text().then(function (t) {
          var json = null;
          try { json = JSON.parse(t); } catch (e) { /* يُعالج في interpret */ }
          return interpret(res.status, json);
        });
      });
  }

  // دالة عامة: تعيد المحاولة بالمعرّف نفسه عند الأخطاء المؤقتة فقط.
  function call(url, opts, fetchImpl, sleep) {
    var req;
    try { req = buildRequest(opts); } catch (e) { return Promise.reject(e); }
    var wait = sleep || function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
    var attempt = 0;
    function go() {
      attempt++;
      return send(url, req, fetchImpl).catch(function (e) {
        if (attempt < MAX_RETRIES && isRetryable(e)) {
          return wait(300 * attempt).then(go);
        }
        throw e;
      });
    }
    return go();
  }

  var api = {
    KEY_RE: KEY_RE,
    MAX_VALUE_BYTES: MAX_VALUE_BYTES,
    validateKey: validateKey,
    serializeValue: serializeValue,
    buildRequest: buildRequest,
    interpret: interpret,
    isRetryable: isRetryable,
    call: call,
    get: function (url, token, key, fetchImpl) {
      return call(url, { op: 'get', key: key, token: token }, fetchImpl);
    },
    put: function (url, token, key, payload, expectedVersion, fetchImpl, requestId) {
      return call(url, { op: 'put', key: key, payload: payload, expectedVersion: expectedVersion,
                         token: token, requestId: requestId }, fetchImpl);
    }
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.NabdApiV2 = api;
})(typeof window !== 'undefined' ? window : globalThis);
