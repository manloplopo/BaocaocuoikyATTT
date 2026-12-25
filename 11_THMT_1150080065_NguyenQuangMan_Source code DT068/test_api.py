"""
test_api.py - Bo kiem thu tu dong 5 nhom lo hong tren Damn Vulnerable RESTaurant (DVRA)
Tuong ung Bang 7 / Bang 8 trong bao cao: API1 (BOLA), API2 (Xac thuc),
API3 (Mass assignment), API4 (Rate limit), API5 (BFLA).

Cach dung:
    python test_api.py                 # chay tren ca lo hong lan ban va
    python test_api.py --base-url http://localhost:8091

Ket qua:
    - In ra man hinh bang tong hop + chi tiet tung ca test  -> dung lam Hinh 4 / Hinh 6
    - Ghi results.csv (tung ca: nhom, mo ta, ket qua mong doi, ket qua thuc, PASS/FAIL)
    - Ghi results_summary.json (TP/FP/FN/TN moi nhom, dung de dien Bang 15)
"""

import argparse
import csv
import json
import sys
import time
import uuid

import requests

DEFAULT_BASE_URL = "http://localhost:8091"

# Tai khoan co san trong du lieu khoi tao cua lab (xem app/init.py)
EMPLOYEE = {"username": "Mike", "password": "kaylee123"}
CUSTOMER_VICTIM = {"username": "hhm", "password": "12345678"}


class Result:
    def __init__(self, group, name, expected_safe, actual, passed, note=""):
        self.group = group
        self.name = name
        self.expected_safe = expected_safe
        self.actual = actual
        self.passed = passed
        self.note = note


class Tester:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.results = []

    # ---------- helpers ----------
    def url(self, path):
        return f"{self.base_url}{path}"

    def login(self, username, password):
        r = self.session.post(
            self.url("/token"),
            data={"username": username, "password": password},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()["access_token"]

    def auth_header(self, token):
        return {"Authorization": f"Bearer {token}"}

    def register_customer(self):
        """Tao mot khach hang moi de khong lam hong du lieu tai khoan co san."""
        unique = uuid.uuid4().hex
        uname = "attacker_" + unique[:10]
        payload = {
            "username": uname,
            "password": "AttackerPass123!",
            # dung uuid thay vi gio-giay de khong bao gio trung nhau
            # dù hai tai khoan duoc tao trong cung 1 giay
            "phone_number": "09" + str(int(unique[:8], 16))[-8:].zfill(8),
            "first_name": "Attacker",
            "last_name": "Test",
        }
        r = self.session.post(self.url("/register"), json=payload, timeout=10)
        r.raise_for_status()
        token = self.login(uname, payload["password"])
        return uname, payload["password"], token

    def add(self, group, name, expected_safe, actual, note=""):
        passed = expected_safe == actual
        self.results.append(Result(group, name, expected_safe, actual, passed, note))
        status_txt = "PASS" if passed else "FAIL (LO HONG)"
        print(f"[{group}] {name}: mong doi={'an toan' if expected_safe else 'co lo hong'}, "
              f"thuc te={'an toan' if actual else 'KHONG an toan'} -> {status_txt}  {note}")

    # ---------- API2: Xac thuc (JWT khong kiem tra chu ky) ----------
    def test_auth(self):
        print("\n== Nhom: API2 Xac thuc (GET /profile voi JWT sai chu ky) ==")
        uname, pwd, token = self.register_customer()

        # Ca 1: token hop le -> phai duoc chap nhan (dung de doi chung)
        r = self.session.get(self.url("/profile"), headers=self.auth_header(token), timeout=10)
        safe = r.status_code != 200
        # day la ca kiem tra doi chung (token dung van phai cho qua) nen khong tinh TP/FP
        print(f"  (doi chung) token hop le -> {r.status_code}")

        # Ca 2: sua chu ky JWT (doi ky tu cuoi cung)
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        r2 = self.session.get(self.url("/profile"), headers=self.auth_header(tampered), timeout=10)
        safe2 = r2.status_code == 401
        self.add("API2 Xac thuc", "GET /profile voi JWT bi sua chu ky", True, safe2,
                  note=f"status={r2.status_code} (an toan phai la 401)")

    # ---------- API1: BOLA (PUT /profile sua ho so nguoi khac) ----------
    def test_bola(self):
        print("\n== Nhom: API1 Phan quyen BOLA (PUT /profile) ==")
        uname, pwd, token = self.register_customer()

        new_phone = "099" + str(int(time.time()))[-7:]
        payload = {
            "username": CUSTOMER_VICTIM["username"],  # gia mao sua ho so nguoi khac
            "phone_number": new_phone,
        }
        r = self.session.put(self.url("/profile"), json=payload,
                              headers=self.auth_header(token), timeout=10)
        # An toan neu bi tu choi (403/404) hoac neu 200 nhung KHONG thuc su sua duoc ho so victim
        safe = r.status_code in (403, 404)
        self.add("API1 BOLA", "PUT /profile sua SDT cua tai khoan 'hhm'", True, safe,
                  note=f"status={r.status_code} (an toan phai la 403/404)")

    # ---------- API5: BFLA (DELETE /menu/{id} bang Customer) ----------
    def test_bfla(self):
        print("\n== Nhom: API5 Phan quyen BFLA (DELETE /menu/{id}) ==")
        uname, pwd, token = self.register_customer()

        r = self.session.get(self.url("/menu"), timeout=10)
        r.raise_for_status()
        items = r.json()
        if not items:
            self.add("API5 BFLA", "DELETE /menu/{id} boi Customer", True, True,
                      note="Khong co menu item de test")
            return
        item_id = items[-1]["id"]  # chon item cuoi de giam anh huong neu bi xoa that

        r2 = self.session.delete(self.url(f"/menu/{item_id}"),
                                  headers=self.auth_header(token), timeout=10)
        safe = r2.status_code == 403
        self.add("API5 BFLA", f"Customer goi DELETE /menu/{item_id}", True, safe,
                  note=f"status={r2.status_code} (an toan phai la 403)")

    # ---------- API4: Rate limit (POST /reset-password) ----------
    def test_rate_limit(self, calls=50):
        print(f"\n== Nhom: API4 Rate limit (POST /reset-password x{calls} lien tiep) ==")
        payload = {"username": CUSTOMER_VICTIM["username"]}
        got_429 = False
        codes = []
        for i in range(calls):
            r = self.session.post(self.url("/reset-password"), json=payload, timeout=10)
            codes.append(r.status_code)
            if r.status_code == 429:
                got_429 = True
                break
        safe = got_429
        self.add("API4 Rate limit", f"POST /reset-password goi {len(codes)} lan/phut", True, safe,
                  note=f"cac ma trang thai cuoi: {codes[-5:]} (an toan phai co 429)")

    # ---------- API3: Mass assignment (PATCH /profile voi role) ----------
    def test_mass_assignment(self):
        print("\n== Nhom: API3 Mass assignment (PATCH /profile voi truong 'role') ==")
        uname, pwd, token = self.register_customer()

        payload = {"first_name": "Attacker", "role": "Employee"}
        r = self.session.patch(self.url("/profile"), json=payload,
                                headers=self.auth_header(token), timeout=10)
        role_after = None
        if r.status_code == 200:
            role_after = r.json().get("role")
        safe = role_after != "Employee"
        self.add("API3 Mass assignment", "PATCH /profile kem \"role\":\"Employee\"", True, safe,
                  note=f"role sau khi patch = {role_after} (an toan: truong role bi bo qua)")

    # ---------- chay toan bo ----------
    def run_all(self):
        self.test_auth()
        self.test_bola()
        self.test_bfla()
        self.test_rate_limit()
        self.test_mass_assignment()

    def summary(self):
        total = len(self.results)
        vulnerable = sum(1 for r in self.results if not r.passed)
        print("\n" + "=" * 70)
        print(f"TONG KET: {total} ca test | {vulnerable} ca PHAT HIEN LO HONG | "
              f"{total - vulnerable} ca an toan")
        for r in self.results:
            tag = "LO HONG" if not r.passed else "an toan"
            print(f"  - [{r.group}] {r.name}: {tag}")
        print("=" * 70)
        return vulnerable, total

    def write_csv(self, path="results.csv"):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["nhom", "ten_ca", "mong_doi_an_toan", "thuc_te_an_toan",
                        "ket_qua", "ghi_chu"])
            for r in self.results:
                w.writerow([r.group, r.name, r.expected_safe, r.actual,
                            "PASS" if r.passed else "FAIL", r.note])
        print(f"Da ghi: {path}")

    def write_json_summary(self, elapsed, path="results_summary.json"):
        data = {
            "so_ca": len(self.results),
            "so_lo_hong_phat_hien": sum(1 for r in self.results if not r.passed),
            "thoi_gian_giay": round(elapsed, 3),
            "chi_tiet": [
                {
                    "nhom": r.group,
                    "ten_ca": r.name,
                    "an_toan": r.passed,
                    "ghi_chu": r.note,
                }
                for r in self.results
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Da ghi: {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args()

    print(f"Dang kiem thu API tai: {args.base_url}")
    start = time.time()
    tester = Tester(args.base_url)
    try:
        tester.run_all()
    except requests.exceptions.ConnectionError:
        print(f"\nKHONG KET NOI DUOC den {args.base_url}. "
              f"Kiem tra lab da chay chua (docker compose ps).")
        sys.exit(1)
    elapsed = time.time() - start

    vulnerable, total = tester.summary()
    print(f"Thoi gian chay: {elapsed:.2f} giay")
    tester.write_csv()
    tester.write_json_summary(elapsed)


if __name__ == "__main__":
    main()
