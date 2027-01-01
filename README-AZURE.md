# دالة nabd-token-hash

- الكود: azure/nabd-token-hash/index.js (Node.js، Azure Functions HTTP trigger).
- الإعداد: App Setting باسم TOKEN_HMAC_SECRET، مرتبط بسر في Key Vault عبر Key Vault reference.
- الإدخال: POST `{"token": "..."}`، والرمز بين 32 و256 حرفاً.
- الإخراج: `{"hash": "<hex>"}`.
- الحماية: مستوى المصادقة `function`، والوصول من تدفق Power Automate فقط.

## إصدار الرموز
    TOKEN_HMAC_SECRET=<السر> node tools/issue-token.js <userId>

يعرض الرمز مرة واحدة، ويُسلَّم للمستخدم بقناة آمنة. تُضاف قيمة tokenHash فقط إلى قائمة NabdUsers.

## الاختبار
    node tests/azure-hash.test.js

يتحقق من تطابق الناتج مع المخدم الوهمي بالبايثون.
