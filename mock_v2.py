"""
مخدم وهمي يطابق عقد nabd-api-contract-v2 بالكامل.
يُستخدم للاختبار المحلي فقط، ولا يحوي أي بيانات حقيقية.
"""
import hashlib, hmac, json, os, re, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY_RE = re.compile(r"^(cm|st|r|a|ann|month|master|auth|to)_[A-Za-z0-9_\-]{1,80}$")
MAX_VALUE_BYTES = 1024 * 1024
# سر الخادم لحساب HMAC. في الإنتاج يُقرأ من Key Vault عبر دالة Azure، ولا يُكتب في الكود.
TOKEN_HMAC_SECRET = os.environ.get("NABD_TOKEN_SECRET", "test-only-secret").encode()
PUBLIC_READ = {"ann", "master", "a", "month"}   # مفاتيح عامة للقراءة

def hash_token(token, salt=None):
    """HMAC-SHA256 للرمز بسر الخادم. الـ salt غير مطلوب هنا لأن الرموز عالية الإنتاجية."""
    return hmac.new(TOKEN_HMAC_SECRET, token.encode(), hashlib.sha256).hexdigest()

def key_prefix(key):
    return key.split("_", 1)[0]

def key_owner(key):
    """لمفاتيح cm_ و st_: المندوب هو الجزء الأخير بعد الشهر. مثال: cm_2027-01_R001"""
    parts = key.split("_")
    if key_prefix(key) in ("cm", "st") and len(parts) >= 3:
        return parts[2]
    return None

def key_path(key):
    """مسار الملف داخل المجلدات. cm تُفصل حسب الشهر لتجاوز حد 5000 عنصر."""
    parts = key.split("_")
    if key_prefix(key) == "cm" and len(parts) >= 3:
        return f"NabdKV/cm/{parts[1]}/{key}.json"
    return f"NabdKV/{key_prefix(key)}/{key}.json"

class Store:
    def __init__(self, users):
        self.lock = threading.Lock()
        self.users = users          # token_hash -> user
        self.files = {}             # key -> envelope
        self.responses = {}         # (user_id, requestId) -> response

    def authenticate(self, token):
        if not token:
            return None, "UNAUTHORIZED", 401
        for uid, u in self.users.items():
            if hmac.compare_digest(hash_token(token), u["token_hash"]):
                if not u.get("active", True):
                    return None, "ACCOUNT_DISABLED", 403
                return u, None, None
        return None, "UNAUTHORIZED", 401

    def allowed(self, user, op, key):
        role = user["role"]
        prefix = key_prefix(key)
        if role == "admin":
            return True
        if op == "get":
            if prefix in PUBLIC_READ:
                return True
            if role == "view":
                return False
            owner = key_owner(key)
            if role == "rep":
                return owner == user["code"]
            if role == "supervisor":
                return owner is not None and owner in user.get("team", [])
            return False
        # put
        if role in ("view",):
            return False
        if role == "rep":
            return prefix == "cm" and key_owner(key) == user["code"]
        if role == "supervisor":
            return prefix == "cm" and key_owner(key) in user.get("team", [])
        return False

def make_handler(store):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, status, body):
            raw = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _err(self, status, code, message, rid=None):
            return self._send(status, {"ok": False, "error": {"code": code, "message": message}, "requestId": rid})

        def do_POST(self):
            if self.path.rstrip("/") != "/v2":
                return self._err(404, "NOT_FOUND", "المسار غير موجود")
            auth = self.headers.get("Authorization", "")
            token = auth[7:] if auth.startswith("Bearer ") else ""
            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            except Exception:
                return self._err(422, "INVALID_REQUEST", "الجسم ليس JSON صالحاً")
            if not isinstance(body, dict):
                return self._err(422, "INVALID_REQUEST", "الجسم يجب أن يكون كائناً")

            rid = body.get("requestId")
            if not isinstance(rid, str) or not rid:
                return self._err(422, "INVALID_REQUEST", "requestId مطلوب")

            with store.lock:
                user, code, status = store.authenticate(token)
                if code:
                    return self._err(status, code, "فشل التحقق", rid)

                cache_key = (user["id"], rid)
                if cache_key in store.responses:
                    return self._send(200, store.responses[cache_key])

                op = body.get("op")
                key = body.get("key")
                if op not in ("get", "put"):
                    return self._err(422, "INVALID_OP", "op يجب أن يكون get أو put", rid)
                if not isinstance(key, str) or not KEY_RE.match(key) or ".." in key:
                    return self._err(422, "INVALID_KEY", "المفتاح غير مسموح", rid)

                if not store.allowed(user, op, key):
                    return self._err(403, "FORBIDDEN", "لا تملك صلاحية هذه العملية", rid)

                if op == "get":
                    env = store.files.get(key)
                    if env is None:
                        return self._err(404, "NOT_FOUND", "الملف غير موجود", rid)
                    resp = {"ok": True, "version": env["version"], "requestId": rid, "data": env["payload"]}
                    return self._send(200, resp)

                # put
                value = body.get("value")
                if not isinstance(value, str):
                    return self._err(422, "INVALID_VALUE", "value يجب أن يكون نصاً JSON", rid)
                if len(value.encode("utf-8")) >= MAX_VALUE_BYTES:
                    return self._err(422, "INVALID_VALUE", "الحجم يتجاوز 1 ميغابايت", rid)
                try:
                    payload = json.loads(value)
                except Exception:
                    return self._err(422, "INVALID_VALUE", "value ليس JSON صالحاً", rid)

                expected = body.get("expectedVersion")
                if not isinstance(expected, int) or isinstance(expected, bool) or expected < 0:
                    return self._err(422, "INVALID_REQUEST", "expectedVersion مطلوب في put", rid)

                current = store.files.get(key, {}).get("version", 0)
                if expected != current:
                    return self._err(409, "VERSION_CONFLICT",
                                     f"الإصدار الحالي {current} والمُرسل {expected}", rid)

                new_version = current + 1
                store.files[key] = {
                    "version": new_version,
                    "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "updatedBy": user["id"],
                    "payload": payload,
                    "path": key_path(key),
                }
                resp = {"ok": True, "version": new_version, "requestId": rid, "data": {"key": key}}
                store.responses[cache_key] = resp
                return self._send(200, resp)
    return H

def build_server(users, port=0):
    store = Store(users)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store))
    return srv, store

def make_user(uid, role, token, code=None, team=None, active=True):
    return {"id": uid, "role": role, "code": code, "team": team or [],
            "active": active, "token_hash": hash_token(token)}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    demo = {
        "admin-1": make_user("admin-1", "admin", "admin-token-demo"),
        "sup-1": make_user("sup-1", "supervisor", "sup-token-demo", code="S1", team=["R001"]),
        "rep-1": make_user("rep-1", "rep", "rep1-token-demo", code="R001"),
        "rep-2": make_user("rep-2", "rep", "rep2-token-demo", code="R002"),
    }
    srv, _ = build_server(demo, port)
    print(f"mock v2 listening on {srv.server_address}", flush=True)
    srv.serve_forever()
