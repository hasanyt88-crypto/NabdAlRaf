// يولّد رمزاً شخصياً لمستخدم ويعيد TokenHash للإدراج في NabdUsers.
// الرمز يُعرض مرة واحدة فقط ويُسلَّم للمستخدم، ولا يُحفظ في أي ملف.
// الاستخدام: TOKEN_HMAC_SECRET=... node tools/issue-token.js <userId>
const crypto = require('crypto');
const { tokenHash } = require('../azure/nabd-token-hash/index.js');

const secret = process.env.TOKEN_HMAC_SECRET;
const userId = process.argv[2];
if (!secret) { console.error('TOKEN_HMAC_SECRET مطلوب'); process.exit(1); }
if (!userId) { console.error('الاستخدام: node tools/issue-token.js <userId>'); process.exit(1); }

const token = crypto.randomBytes(32).toString('base64url');
console.log(JSON.stringify({ userId, token, tokenHash: tokenHash(token, secret) }, null, 2));
console.error('\nاحفظ الرمز للمستخدم الآن. لن يُعرض مرة أخرى. ضع tokenHash فقط في NabdUsers.');
