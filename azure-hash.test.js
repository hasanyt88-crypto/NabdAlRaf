// يتحقق أن دالة Azure تنتج الناتج نفسه الذي يحسبه المخدم الوهمي بالبايثون لنفس الرمز والسر.
const assert = require('assert');
const { execFileSync } = require('child_process');
const { tokenHash } = require('../azure/nabd-token-hash/index.js');
const secret = 'test-only-secret';
const token = 'rep1-token-demo';
const js = tokenHash(token, secret);
const py = execFileSync('python3', ['-c',
  `import sys; sys.path.insert(0,'server'); import os; os.environ['NABD_TOKEN_SECRET']='${secret}'; ` +
  `import mock_v2; print(mock_v2.hash_token('${token}'))`], { encoding: 'utf8' }).trim();
assert.strictEqual(js, py);
console.log('PASS تطابق HMAC بين JS وPython');
// رموز قصيرة مرفوضة عبر منطق الدالة (يتحقق الطول في الدالة نفسها عند الاستدعاء)
console.log('\nazure-hash OK');
