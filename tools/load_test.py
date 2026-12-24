#!/usr/bin/env python3
"""
Thử tải Apps Script: bắn N lượt nộp bài CÙNG LÚC, mỗi lượt tự gửi lại theo đúng
thuật toán của trang quiz (backoff 3s, 6s, 12s... tối đa 60s, nhân ngẫu nhiên 0.5–1.5).

Dữ liệu thử có cờ test=true nên Apps Script ghi vào sheet "LoadTest",
KHÔNG đụng vào sheet "KetQua" thật. Chạy xong có thể xoá cả sheet LoadTest.

Cách dùng (chỉ cần Python 3 chuẩn, không cài thêm gì):
  python3 tools/load_test.py --url https://script.google.com/macros/s/XXX/exec -n 500

Tham số:
  -n            số lượt nộp đồng thời (mặc định 500)
  --dup-rate    tỉ lệ lượt gửi lặp lại sau khi đã thành công, để kiểm tra chống trùng (mặc định 0.05)
  --max-wait    thời gian tối đa mỗi lượt được phép thử lại, giây (mặc định 600)
"""
import argparse
import json
import random
import ssl
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime

SECTIONS = ["Bắt vít", "Cắm HNS/FFC", "Checker", "Bôi mỡ", "Đóng gói"]
TIMEOUT = 45          # giống SEND_TIMEOUT_MS của trang
CTX = ssl.create_default_context()


def http(url, data=None, timeout=TIMEOUT):
    """POST (data != None) hoặc GET. urllib tự theo redirect 302 của Apps Script (POST -> GET)."""
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if data is not None:
        req.add_header("Content-Type", "text/plain;charset=utf-8")
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.status, r.read().decode("utf-8", "replace")


def classify(exc_or_body):
    if isinstance(exc_or_body, urllib.error.HTTPError):
        return f"HTTP {exc_or_body.code}"
    if isinstance(exc_or_body, (TimeoutError, ) ) or "timed out" in str(exc_or_body):
        return "timeout"
    if isinstance(exc_or_body, Exception):
        return type(exc_or_body).__name__
    return exc_or_body


class Worker:
    def __init__(self, i, run_id, url, barrier, max_wait, dup):
        self.i, self.url, self.barrier, self.max_wait, self.dup = i, url, barrier, max_wait, dup
        self.payload = {
            "test": True,
            "sessionId": f"{run_id}-{i:04d}",
            "employeeId": f"LT{i:04d}",
            "cell": "LOADTEST",
            "sectionName": SECTIONS[i % len(SECTIONS)],
            "totalQuestions": 10,
            "retries": random.randint(0, 3),
            "firstRoundWrong": random.randint(0, 5),
            "wrongQuestions": "Câu 1, Câu 3",
            "durationSec": random.randint(60, 600),
        }
        self.attempts = []      # (latency_s, kết quả)
        self.ok_at = None       # giây kể từ lúc bắt đầu chung
        self.dup_result = None

    def send(self):
        t0 = time.monotonic()
        try:
            _, body = http(self.url, json.dumps(self.payload).encode())
            try:
                j = json.loads(body)
            except ValueError:
                return time.monotonic() - t0, "HTML/không phải JSON (Google quá tải)", None
            if j.get("ok"):
                return time.monotonic() - t0, "ok-duplicate" if j.get("duplicate") else "ok", j
            return time.monotonic() - t0, "api:" + str(j.get("error"))[:40], j
        except Exception as e:  # noqa: BLE001
            return time.monotonic() - t0, classify(e), None

    def run(self, start_ref):
        self.barrier.wait()           # tất cả cùng xuất phát
        start = start_ref[0]
        attempt = 0
        while True:
            lat, res, _ = self.send()
            self.attempts.append((lat, res))
            if res.startswith("ok"):
                self.ok_at = time.monotonic() - start
                break
            if time.monotonic() - start > self.max_wait:
                break
            base = min(60.0, 3.0 * 2 ** attempt)
            attempt += 1
            time.sleep(base * (0.5 + random.random()))
        if self.ok_at is not None and self.dup:
            # mô phỏng trường hợp client gửi lại một kết quả đã ghi rồi
            _, self.dup_result, _ = self.send()


def pct(values, p):
    if not values:
        return float("nan")
    values = sorted(values)
    k = max(0, min(len(values) - 1, int(round(p / 100 * (len(values) - 1)))))
    return values[k]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("-n", type=int, default=500)
    ap.add_argument("--dup-rate", type=float, default=0.05)
    ap.add_argument("--max-wait", type=int, default=600)
    a = ap.parse_args()

    run_id = "LT-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + "%04x" % random.getrandbits(16)

    # 1) Kiểm tra an toàn: Apps Script phải là bản mới (có ?check=) thì dữ liệu thử mới vào sheet LoadTest
    try:
        _, body = http(a.url + "?" + urllib.parse.urlencode({"check": run_id}), timeout=60)
        probe = json.loads(body)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Không gọi được Apps Script: {e}")
    if "count" not in probe:
        sys.exit("DỪNG: Apps Script đang chạy bản cũ (chưa hỗ trợ sheet LoadTest).\n"
                 "Hãy dán Code.gs mới -> Deploy -> Manage deployments -> ✏️ -> Version: New version -> Deploy, rồi chạy lại.\n"
                 "(Dừng để 500 dòng thử không bị ghi vào sheet KetQua thật.)")

    print(f"Run ID: {run_id}\nBắn {a.n} lượt nộp đồng thời vào sheet LoadTest…\n")
    barrier = threading.Barrier(a.n + 1)
    start_ref = [0.0]
    workers = [Worker(i, run_id, a.url, barrier, a.max_wait, random.random() < a.dup_rate) for i in range(a.n)]
    threads = [threading.Thread(target=w.run, args=(start_ref,), daemon=True) for w in workers]
    for t in threads:
        t.start()
    start_ref[0] = time.monotonic()
    barrier.wait()

    # in tiến độ mỗi 5 giây
    while any(t.is_alive() for t in threads):
        time.sleep(5)
        done = sum(w.ok_at is not None for w in workers)
        print(f"  {time.monotonic() - start_ref[0]:6.1f}s  đã ghi thành công {done}/{a.n}")
    total_time = time.monotonic() - start_ref[0]

    # 2) Tổng kết
    ok = [w for w in workers if w.ok_at is not None]
    first_try = sum(1 for w in ok if len(w.attempts) == 1)
    tries = Counter(len(w.attempts) for w in ok)
    errors = Counter(res for w in workers for _, res in w.attempts if not res.startswith("ok"))
    lat_ok = [lat for w in workers for lat, res in w.attempts if res.startswith("ok")]
    done_at = [w.ok_at for w in ok]

    print("\n================ KẾT QUẢ ================")
    print(f"Thành công:                {len(ok)}/{a.n}" + ("" if len(ok) == a.n else f"   ❌ {a.n - len(ok)} lượt bỏ cuộc sau {a.max_wait}s"))
    print(f"Thành công ngay lần đầu:   {first_try}  ({first_try / a.n:.0%})")
    print("Số lần gửi đến khi được:   " + ", ".join(f"{k} lần: {v}" for k, v in sorted(tries.items())))
    print(f"Thời gian xong toàn bộ:    {total_time:.1f}s")
    if done_at:
        print(f"Thời điểm ghi xong:        trung vị {statistics.median(done_at):.1f}s · p95 {pct(done_at, 95):.1f}s · chậm nhất {max(done_at):.1f}s")
    if lat_ok:
        print(f"Độ trễ 1 request thành công: trung vị {statistics.median(lat_ok):.2f}s · p95 {pct(lat_ok, 95):.2f}s")
    if errors:
        print("Lỗi gặp phải (trước khi tự gửi lại thành công):")
        for k, v in errors.most_common():
            print(f"   {v:5d} × {k}")
    dups = [w.dup_result for w in workers if w.dup_result]
    if dups:
        print(f"Gửi lặp để thử chống trùng: {len(dups)} lượt -> {dict(Counter(dups))}")

    # 3) Đối chiếu với Sheet: đúng N dòng, không mất, không trùng
    time.sleep(3)
    try:
        _, body = http(a.url + "?" + urllib.parse.urlencode({"check": run_id}), timeout=120)
        chk = json.loads(body)
        verdict = "✅ KHỚP" if chk.get("count") == len(ok) == chk.get("distinct") else "❌ LỆCH"
        print(f"\nĐối chiếu sheet LoadTest:  {chk.get('count')} dòng, {chk.get('distinct')} khác nhau  -> {verdict} "
              f"(kỳ vọng {len(ok)})")
    except Exception as e:  # noqa: BLE001
        print(f"\nKhông đối chiếu được với sheet: {e}")
    print("\nThử xong có thể xoá sheet LoadTest trong Google Sheet.")


if __name__ == "__main__":
    main()
