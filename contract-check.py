# فحص عقد الربط بين التطبيق وتدفق Power Automate / SharePoint
# أي مفتاح مفقود هنا يعني أن التدفق سيتوقف عن القراءة أو الكتابة الصحيحة.
import sys, re
src = open(sys.argv[1] if len(sys.argv) > 1 else 'index.html', encoding='utf-8').read()
CONTRACT = {
    'مفاتيح التخزين': ["'r_'", "'a_'", "'cm_'", "'st_UP_'", "'ann'", "'month'"],
    'حقول التقرير': ['branch', 'repName', 'dept', 'spec', 'sup', 'region', 'visits', 'collection',
                     'visitTarget', 'collectionTarget', 'debtCarried', 'netSalesMonth', 'key'],
    'حقول الصنف': ['icode', 'name', 'category', 'c', 'r', 'salesTons', 'salesValue', 'returnValue',
                   'returnTons', 'targetQty', 'targetTons', 'targetValue'],
    'حقول الجرد': ['opening', 'issued', 'closing', 'approvedSales', 'diff', 'debt', 'sentAt', 'rows'],
}
missing = []
for group, keys in CONTRACT.items():
    for k in keys:
        if src.find(k) < 0:
            missing.append((group, k))
for g, k in missing:
    print('MISSING', g, k)
print('CONTRACT OK' if not missing else f'CONTRACT FAILED: {len(missing)} missing')
sys.exit(1 if missing else 0)
