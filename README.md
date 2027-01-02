# إنجاز - مشروع Android (WebView)

## هيكل المشروع
- `app/src/main/assets/` صفحات الواجهة:
  - `enjaz-splash.html` شاشة الترحيب (تنتقل تلقائياً إلى `home.html`)
  - `home.html` الرئيسية (لوحة المتابعة)
  - `stock.html` المخزون
  - `team.html` الفريق
  - `reports.html` التحليلات والمستهدفات
  - `invites.html` الدعوات
- `app/src/main/java/com/enjaz/app/MainActivity.java` يعرض الواجهة داخل WebView.

## التشغيل
1. افتح المجلد في Android Studio (Ladybug أو أحدث).
2. اضغط Run على جهاز أو محاكي (Android 7.0 أو أحدث).

## بناء APK
Build > Build Bundle(s) / APK(s) > Build APK(s)
أو من الطرفية: `./gradlew assembleDebug`
الملف الناتج: `app/build/outputs/apk/debug/app-debug.apk`

## ملاحظات
- الأزرار "مزامنة" و"متصل" واجهة فقط، تحتاج ربطاً بمنطق المزامنة.
- الخط Tajawal غير مضمّن، فيُستخدم الخط الافتراضي للجهاز.
