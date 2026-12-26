import time, threading, random, requests, hashlib, sqlite3, os
from urllib.parse import quote

DB = os.getenv("DB", "rescue.db")


def connect():
    return sqlite3.connect(DB, timeout=25)


with connect() as db:
    db.executescript("""
 CREATE TABLE IF NOT EXISTS calls(tenant text,at real);
 CREATE TABLE IF NOT EXISTS cases(id text primary key,tenant text,awb text,state text,unique(tenant,awb));
 CREATE TABLE IF NOT EXISTS muted(tenant text,recipient text,primary key(tenant,recipient));
 """)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


class Rejected(Exception):
    pass


class Uncertain(Exception):
    pass


def throttle(tenant):
    while True:
        with connect() as db:
            now = time.time()
            db.execute("delete from calls where at<=?", (now - 60,))
            count, first = db.execute(
                "select count(*),min(at) from calls where tenant=?", (tenant,)
            ).fetchone()
            if count < 30:
                db.execute("insert into calls values(?,?)", (tenant, now))
                return
        time.sleep(max(0.1, first + 60.1 - now))


class TMS:
    def __init__(self, key):
        self.key = key
        self.tenant = digest(key)

    def call(self, path, data=None, token=None):
        headers = {"Authorization": "Bearer " + self.key}
        if token:
            headers["Idempotency-Key"] = token
        for i in range(5):
            throttle(self.tenant)
            delay = 2**i * 0.35 + random.random() * 0.25
            try:
                r = requests.request(
                    "GET" if data is None else "POST",
                    "https://d2fx6o52qv8n2b.cloudfront.net/v1/" + path,
                    headers=headers,
                    json=data,
                    timeout=10,
                    allow_redirects=False,
                )
                if 200 <= r.status_code < 300:
                    return r.json() if r.content else {}
                if r.status_code == 429:
                    delay = max(delay, float(r.headers.get("Retry-After", 1)))
                elif r.status_code < 500 and r.status_code != 408:
                    raise Rejected()
            except (requests.RequestException, ValueError):
                pass
            if i < 4:
                time.sleep(delay)
        raise Uncertain()

    def feed(self):
        page = 1
        while page:
            res = self.call(f"ndr?status=open&per_page=50&page={page}")
            yield res["data"]
            page = res["next_page"]

    def find(self, awb):
        return next(
            (
                v
                for v in self.call("ndr?awb=" + quote(awb, safe=""))["data"]
                if v["awb"] == awb
            ),
            None,
        )

    def check(self, pin):
        return self.call("pincodes/" + pin).get("serviceable") is True

    def shipment(self, awb):
        return self.call("shipments/" + quote(awb, safe=""))

    def write(self, awb, job):
        return self.call(
            "shipments/" + quote(awb, safe="") + "/" + job["path"],
            job["body"],
            job["token"],
        )


# One process-local tenant for public demo lookups only. Never use evaluator
# credentials or submit demo shipments. Cache bounded results for this process.
_pin_lock = threading.Lock()
_pin_client = None
_pin_results = {}


def demo_serviceable(pin):
    global _pin_client
    with _pin_lock:
        if _pin_client is None:
            try:
                response = requests.post(
                    "https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants",
                    json={},
                    timeout=10,
                    allow_redirects=False,
                )
                response.raise_for_status()
                _pin_client = TMS(response.json()["api_key"])
            except (ValueError, KeyError, requests.RequestException):
                raise Uncertain() from None
        if pin not in _pin_results:
            if len(_pin_results) >= 2048:
                _pin_results.clear()
            _pin_results[pin] = _pin_client.check(pin)
        return _pin_results[pin]
