# دليل بناء تدفق Power Automate الإصدار v2

الحالة: مسودة للتنفيذ اليدوي. التدفق الحالي (v1) لا يُمس.
ينشأ التدفق v2 كتدفق جديد بجانب v1، ولا يُعدَّل الأصل.

## 0. التجزئة (تم الاختيار: دالة Azure)

Power Automate لا يحسب HMAC أو SHA-256 في التعبيرات، لذلك يستدعي التدفق دالة Azure `nabd-token-hash` (انظر CONTRACT_AMENDMENT_2_1.md) عبر إجراء HTTP، ثم يقارن الناتج مع `TokenHash`.

## 1. المشغّل
- الإجراء: **When a HTTP request is received** (الإبقاء على الرابط الحالي للمشغل في v1، وإنشاء مشغل جديد لـ v2).
- Method: POST. الجسم: مخطط JSON غير مطلوب، لأن الحقول تُقرأ بـ `triggerBody()`.

## 2. استخراج الرمز والطلب
- **Compose `tokenRaw`:**
  `replace(coalesce(triggerOutputs()?['headers']?['Authorization'], ''), 'Bearer ', '')`
- **Compose `reqId`:** `coalesce(triggerBody()?['requestId'], '')`
- **Compose `op`:** `triggerBody()?['op']`
- **Compose `key`:** `triggerBody()?['key']`

## 3. التحقق من الرمز (الترتيب مهم)
1. إن كان `tokenRaw` فارغاً: Response 401 `UNAUTHORIZED`.
2. HTTP POST إلى `nabd-token-hash` بـ `{"token": tokenRaw}`، ثم مقارنة `hash` مع `TokenHash` في `NabdUsers`.
3. لا يوجد مستخدم: Response 401.
4. `active` = false: Response 403 `ACCOUNT_DISABLED`.

## 4. فحص الطلب
- `op` ليس `get` ولا `put`: 422 `INVALID_OP`.
- `key` لا يطابق النمط: 422 `INVALID_KEY`. التعبير:
  `match` غير متاح مباشرة، لذا يُستخدم `if` بثلاثة فحوص: `contains(key,'..')`، `contains(key,'/')`، و`startsWith` لكل بادئة مسموحة. (إن فشل الفحص: 422.)
- `reqId` فارغ: 422 `INVALID_REQUEST`.

## 5. فحص الصلاحية
- `role` و`code` و`team` من سجل المستخدم (لا من الطلب).
- القواعد تطابق الجدول في القسم 5 من العقد.
- الفشل: 403 `FORBIDDEN`.

## 6. منع التكرار
- قائمة `NabdRequests` بالحقول: `requestId` (مفتاح فريد)، `userId`، `responseJson`، `createdAt`.
- إن وُجد `reqId` للمستخدم نفسه: أعد `responseJson` المحفوظ.
- بعد الرد الناجح: أضف سجلاً بالنتيجة.

## 7. مسار get
- **Get file content using path** للمسار المبني من المفتاح (المجلد الشهري لـ `cm_`).
- ملف غير موجود: 404 `NOT_FOUND`.
- Parse JSON بالمخطط `version` و`payload`.
- Response 200: `{ "ok": true, "version": <version>, "requestId": reqId, "data": <payload> }`.

## 8. مسار put
1. Parse JSON على `value` قبل أي كتابة. فشل: 422 `INVALID_VALUE`. (هذا هو الترتيب المصحح عن v1.)
2. طول `value` أقل من 1,048,576 بايت: `length(string(value))` تقريبي، وإن تجاوزه: 422.
3. `expectedVersion` مطلوب: إن غاب: 422 `INVALID_REQUEST`.
4. قراءة الملف الحالي. إن غاب يُعتبر الإصدار 0.
5. إن لم يطابق الإصدار: 409 `VERSION_CONFLICT` مع الرسالة `الإصدار الحالي X والمُرسل Y`.
6. **Create file** بالمسار نفسه، المحتوى: `{"version": expected+1, "updatedAt": utcNow(), "updatedBy": userId, "payload": <value>}`.
7. Response 200: `{ "ok": true, "version": expected+1, ... }`.

ملاحظة: Create file يستبدل الملف، والفحص والكتابة خطوتان منفصلتان. هذا مقبول بقرار مؤقت (انظر القسم 8 من العقد).

## 9. معالجة الأخطاء
- كل فرع فشل يعيد رداً صريحاً بالشكل نفسه، وليس فرعاً فارغاً.
- فرع عام **Scope** مع **Configure run after: has failed**، يعيد 500 `SERVER_ERROR` ويسجل الخطأ في قائمة `NabdErrors`.

## 10. قائمة SharePoint الجديدة: NabdUsers
| العمود | النوع | ملاحظة |
|---|---|---|
| Title | Single line | معرّف المستخدم (user-id) |
| Role | Choice | admin / supervisor / rep / view |
| Code | Single line | رمز المندوب أو المشرف، مثل R001 |
| Team | Multiple lines | أكواد المندوبين التابعين (للمشرف) |
| TokenHash | Single line | HMAC-SHA256 للرمز، لا الرمز نفسه |
| Active | Yes/No | |
| الصلاحيات | الإدارة فقط | تقييد القائمة بالإدارة |

## 11. قائمة NabdRequests
| العمود | النوع |
|---|---|
| Title | requestId |
| UserId | Single line |
| ResponseJson | Multiple lines |
| CreatedAt | Date and time |

## 12. الاختبار قبل الإنتاج
- أرسل كل حالة من `server/tests/test_contract_v2.py` إلى التدفق الجديد وتحقق من الرد.
- الحالات الحرجة: رمز خاطئ، مفتاح بـ `..`، إصدار قديم، إعادة إرسال نفس `requestId`.
