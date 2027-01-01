// دالة Azure: تحسب HMAC-SHA256 لرمز المستخدم بسر من Key Vault (انظر CONTRACT_AMENDMENT_2_1).
// لا تسجّل الرموز في أي سجل. تعيد الناتج فقط.
const crypto = require('crypto');

function tokenHash(token, secret) {
  return crypto.createHmac('sha256', secret).update(token, 'utf8').digest('hex');
}

module.exports = async function (context, req) {
  const secret = process.env.TOKEN_HMAC_SECRET;
  if (!secret) {
    context.res = { status: 500, body: { error: { code: 'SERVER_ERROR', message: 'السر غير مُعد' } } };
    return;
  }
  const token = req.body && req.body.token;
  if (typeof token !== 'string' || token.length < 32 || token.length > 256) {
    context.res = { status: 422, body: { error: { code: 'INVALID_REQUEST', message: 'الرمز غير صالح' } } };
    return;
  }
  context.res = { status: 200, headers: { 'Content-Type': 'application/json' }, body: { hash: tokenHash(token, secret) } };
};

module.exports.tokenHash = tokenHash;
