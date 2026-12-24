# إعداد Power Automate (مرة واحدة، ~20 دقيقة)

الفكرة: Flow واحد يعمل كمخزن آمن. المشرف يكتب ملفه فقط (`from_<id>`) ويقرأ ملفه فقط (`to_<id>`)، والإدارة تقرأ وتكتب كل شيء.

## 0) التجهيز في SharePoint
- في موقع SharePoint أنشئ مجلدًا: `Shared Documents/StockIQ`
- أنشئ داخله ملفًا نصيًا اسمه **auth.txt** محتواه حرفيًا: `{}`

## 1) إنشاء الـ Flow
Instant cloud flow ← المشغّل **When an HTTP request is received**
- Who can trigger: **Anyone** (الحماية بالرمز، وليس بالرابط)
- Method: POST — Request Body JSON Schema:
```
{"type":"object","properties":{"token":{"type":"string"},"op":{"type":"string"},"key":{"type":"string"},"value":{"type":"string"}}}
```

## 2) الخطوات (بالترتيب)
1. **Compose** باسم `ADMIN`: اكتب رمزًا سريًا طويلًا من اختيارك (هو نفسه «رمز الإدارة» في التطبيق).
2. **Get file content using path** باسم `GetAuth`: المسار `/Shared Documents/StockIQ/auth.txt`
3. **Parse JSON** باسم `Auth`: Content = body من GetAuth، Schema = `{}`
4. **Compose** باسم `sid`: `first(split(coalesce(triggerBody()?['token'],''),'.'))`
5. **Compose** باسم `allowed`:
```
or(
  equals(triggerBody()?['token'], outputs('ADMIN')),
  and(
    not(empty(triggerBody()?['token'])),
    equals(body('Auth')?[outputs('sid')], triggerBody()?['token']),
    or(
      and(equals(triggerBody()?['op'],'put'), equals(triggerBody()?['key'], concat('from_',outputs('sid')))),
      and(equals(triggerBody()?['op'],'get'), equals(triggerBody()?['key'], concat('to_',outputs('sid'))))
    )
  )
)
```
6. **Condition**: `outputs('allowed')` is equal to `true`
   - **No**: Response — Status 403 — Body `{"ok":false}`
   - **Yes**: Condition ثانٍ: `triggerBody()?['op']` equals `put`
     - **Yes (حفظ)**: SharePoint **Create file** — Folder `/Shared Documents/StockIQ` — File Name `@{triggerBody()?['key']}.txt` — Content `@{triggerBody()?['value']}`
       ثم Response — 200 — Header `Content-Type: application/json` — Body `{"ok":true}`
       (إن ظهر خطأ أن الملف موجود، ضع قبله **Delete file** للمسار نفسه.)
     - **No (قراءة)**: **Get file content using path** `/Shared Documents/StockIQ/@{triggerBody()?['key']}.txt`
       ثم Response — 200 — Header `Content-Type: application/json` — Body = محتوى الملف (body من الخطوة السابقة)
       وأضف Response ثانيًا بحالة **404** وBody فارغ، وفي Configure run after له اختر **has failed** على خطوة قراءة الملف (لحالة عدم وجود الملف بعد).
7. احفظ، وانسخ **HTTP POST URL** من المشغّل.

## 3) في تطبيق رئيس القسم
الإعدادات: الصق الرابط في «عنوان API»، والرمز في «رمز API»، (اختياري) رابط صفحة الدعوة، ثم احفظ.
أنشئ مشرفًا ← زر **دعوة** ← يُنشر ثم يُفتح واتساب برسالة الدعوة.

## ملاحظات
- حذف مشرف ثم «نشر» يلغي رمزه فورًا (يفقد صلاحية الإرسال والسحب).
- صفحة الدعوة `docs/join.html` اختيارية؛ فعّل GitHub Pages لمجلد docs إن أردتها. الكود اليدوي يعمل دائمًا.
- المرحلة التالية: Flow مجدول يقرأ ملفات `from_*.txt` المعتمدة ويكتبها صفوفًا في Dataverse/Excel كقاعدتك النهائية.
