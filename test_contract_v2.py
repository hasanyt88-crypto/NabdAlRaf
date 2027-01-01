"""اختبارات عقد v2 على المخدم الوهمي. تغطي كل فحص في القسم 3 من العقد."""
import json, sys, os, threading, unittest, urllib.request, uuid, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "server"))
from mock_v2 import build_server, make_user

TOK = {"admin": "admin-token-demo", "sup": "sup-token-demo",
       "rep1": "rep1-token-demo", "rep2": "rep2-token-demo"}

def users():
    return {
        "admin-1": make_user("admin-1", "admin", TOK["admin"]),
        "sup-1": make_user("sup-1", "supervisor", TOK["sup"], code="S1", team=["R001"]),
        "rep-1": make_user("rep-1", "rep", TOK["rep1"], code="R001"),
        "rep-2": make_user("rep-2", "rep", TOK["rep2"], code="R002"),
        "off-1": make_user("off-1", "rep", "off-token", code="R009", active=False),
    }

class V2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv, cls.store = build_server(users(), 0)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/v2"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, token, body, headers=None):
        h = {"Content-Type": "application/json"}
        if token is not None:
            h["Authorization"] = f"Bearer {token}"
        h.update(headers or {})
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        req = urllib.request.Request(self.url, data=data, headers=h, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def rid(self):
        return str(uuid.uuid4())

    def put(self, token, key, payload, ver):
        return self.call(token, {"requestId": self.rid(), "op": "put", "key": key,
                                 "value": json.dumps(payload), "expectedVersion": ver})

    def get(self, token, key):
        return self.call(token, {"requestId": self.rid(), "op": "get", "key": key})

    # --- الفحوص بالترتيب (القسم 3) ---
    def test_01_missing_token_is_401(self):
        s, b = self.call(None, {"requestId": self.rid(), "op": "get", "key": "ann_1"})
        self.assertEqual((s, b["error"]["code"]), (401, "UNAUTHORIZED"))

    def test_02_wrong_token_is_401(self):
        s, b = self.call("nope", {"requestId": self.rid(), "op": "get", "key": "ann_1"})
        self.assertEqual((s, b["error"]["code"]), (401, "UNAUTHORIZED"))

    def test_03_disabled_account_is_403(self):
        s, b = self.call("off-token", {"requestId": self.rid(), "op": "get", "key": "ann_1"})
        self.assertEqual((s, b["error"]["code"]), (403, "ACCOUNT_DISABLED"))

    def test_04_invalid_op_is_422(self):
        s, b = self.call(TOK["admin"], {"requestId": self.rid(), "op": "delete", "key": "ann_1"})
        self.assertEqual((s, b["error"]["code"]), (422, "INVALID_OP"))

    def test_05_invalid_keys_are_rejected(self):
        for bad in ["../x_1", "cm_2027-01/../../x", "a b", "zzz_1", "cm_", "cm_" + "x" * 90, "ann_..", "ann_a\\b"]:
            s, b = self.call(TOK["admin"], {"requestId": self.rid(), "op": "get", "key": bad})
            self.assertEqual((s, b["error"]["code"]), (422, "INVALID_KEY"), bad)

    def test_06_rep_cannot_read_other_rep(self):
        self.put(TOK["rep2"], "cm_2027-01_R002", {"sales": 5}, 0)
        s, b = self.get(TOK["rep1"], "cm_2027-01_R002")
        self.assertEqual((s, b["error"]["code"]), (403, "FORBIDDEN"))

    def test_07_rep_cannot_write_other_rep(self):
        s, b = self.put(TOK["rep1"], "cm_2027-01_R002", {"sales": 1}, 0)
        self.assertEqual((s, b["error"]["code"]), (403, "FORBIDDEN"))

    def test_08_rep_cannot_write_public_keys(self):
        s, b = self.put(TOK["rep1"], "ann_1", {"x": 1}, 0)
        self.assertEqual((s, b["error"]["code"]), (403, "FORBIDDEN"))

    def test_09_view_role_cannot_put(self):
        # الحساب الاطلاع غير موجود في البذرة؛ يُختبر بإضافة مستخدم
        self.store.users["view-1"] = make_user("view-1", "view", "view-token")
        s, b = self.put("view-token", "cm_2027-01_R001", {"x": 1}, 0)
        self.assertEqual((s, b["error"]["code"]), (403, "FORBIDDEN"))

    def test_10_supervisor_reads_team_only(self):
        self.put(TOK["rep1"], "cm_2027-02_R001", {"sales": 7}, 0)
        s, b = self.get(TOK["sup"], "cm_2027-02_R001")
        self.assertEqual(s, 200)
        self.put(TOK["rep2"], "cm_2027-02_R002", {"sales": 9}, 0)
        s, b = self.get(TOK["sup"], "cm_2027-02_R002")
        self.assertEqual((s, b["error"]["code"]), (403, "FORBIDDEN"))

    def test_11_invalid_value_json_does_not_touch_existing(self):
        key = "cm_2027-03_R001"
        self.put(TOK["rep1"], key, {"ok": 1}, 0)
        s, b = self.call(TOK["rep1"], {"requestId": self.rid(), "op": "put", "key": key,
                                       "value": "{not json", "expectedVersion": 1})
        self.assertEqual((s, b["error"]["code"]), (422, "INVALID_VALUE"))
        s, b = self.get(TOK["rep1"], key)
        self.assertEqual(b["data"], {"ok": 1})
        self.assertEqual(b["version"], 1)

    def test_12_oversized_value_rejected(self):
        big = json.dumps({"x": "a" * (1024 * 1024)})
        s, b = self.call(TOK["rep1"], {"requestId": self.rid(), "op": "put", "key": "cm_2027-03_R001",
                                       "value": big, "expectedVersion": 0})
        self.assertEqual((s, b["error"]["code"]), (422, "INVALID_VALUE"))

    def test_13_version_conflict_is_409_and_no_write(self):
        key = "cm_2027-04_R001"
        self.put(TOK["rep1"], key, {"v": 1}, 0)            # الإصدار 1
        s, b = self.put(TOK["rep1"], key, {"v": 2}, 0)     # أرسل 0 بدل 1
        self.assertEqual((s, b["error"]["code"]), (409, "VERSION_CONFLICT"))
        self.assertEqual(self.get(TOK["rep1"], key)[1]["data"], {"v": 1})

    def test_14_put_success_increments_version(self):
        key = "cm_2027-05_R001"
        s, b = self.put(TOK["rep1"], key, {"v": 1}, 0)
        self.assertEqual((s, b["ok"], b["version"]), (200, True, 1))
        s, b = self.put(TOK["rep1"], key, {"v": 2}, 1)
        self.assertEqual(b["version"], 2)

    def test_15_idempotent_retry_does_not_double_write(self):
        key = "cm_2027-06_R001"
        rid = self.rid()
        body = {"requestId": rid, "op": "put", "key": key, "value": json.dumps({"v": 1}), "expectedVersion": 0}
        s1, b1 = self.call(TOK["rep1"], body)
        s2, b2 = self.call(TOK["rep1"], body)   # إعادة الإرسال بالمعرّف نفسه
        self.assertEqual(b1, b2)
        self.assertEqual(self.store.files[key]["version"], 1)

    def test_16_get_missing_is_404(self):
        s, b = self.get(TOK["rep1"], "cm_2099-01_R001")
        self.assertEqual((s, b["error"]["code"]), (404, "NOT_FOUND"))

    def test_17_missing_request_id_rejected(self):
        s, b = self.call(TOK["rep1"], {"op": "get", "key": "cm_2027-01_R001"})
        self.assertEqual((s, b["error"]["code"]), (422, "INVALID_REQUEST"))

    def test_18_put_requires_expected_version(self):
        s, b = self.call(TOK["rep1"], {"requestId": self.rid(), "op": "put",
                                       "key": "cm_2027-07_R001", "value": "{}"})
        self.assertEqual((s, b["error"]["code"]), (422, "INVALID_REQUEST"))

    def test_19_monthly_path_is_split_by_month(self):
        self.put(TOK["rep1"], "cm_2027-08_R001", {"v": 1}, 0)
        self.assertEqual(self.store.files["cm_2027-08_R001"]["path"], "NabdKV/cm/2027-08/cm_2027-08_R001.json")

    def test_20_admin_reads_everything(self):
        self.put(TOK["rep2"], "cm_2027-09_R002", {"v": 3}, 0)
        s, b = self.get(TOK["admin"], "cm_2027-09_R002")
        self.assertEqual((s, b["ok"]), (200, True))

if __name__ == "__main__":
    unittest.main(verbosity=2)
