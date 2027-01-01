# نبض رف V6 - مسار العمل (Phase 1)

الحالة: الإصدار الحالي في index.html لم يُعدّل بعد. العمل الجديد في:
- api-v2.js : طبقة الاتصال بالعقد v2.
- server/mock_v2.py : مخدم وهمي يطابق العقد.
- server/FLOW_V2_BUILD_GUIDE.md : دليل بناء التدفق.
- tests/ : اختبارات الطبقة والعقد والتكامل.

## التشغيل
- الاختبارات: node tests/api-v2.test.js
- العقد: python3 tests/test_contract_v2.py
- التكامل: PORT=8799 python3 server/mock_v2.py & ثم node tests/integration-v2.test.js
- الاختبارات القديمة (v1): python3 e2e-check.py ، python3 contract-check.py

## القرارات
- التجزئة: HMAC-SHA256 عبر دالة Azure (تعديل العقد 2.1).

## الحالة الحالية
- 16 اختبار للطبقة، 20 للعقد، اختبار تكامل واحد: كلها ناجحة.
- الاختبارات القديمة: 20/20 و CONTRACT OK.
