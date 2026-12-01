"""A small repeatable HTTPS load check for sizing the lab's single Gunicorn worker."""
from concurrent.futures import ThreadPoolExecutor
from json import dumps, load
from math import ceil
from pathlib import Path
import ssl
from time import perf_counter
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]
password = dict(line.split("=", 1) for line in (root / ".env").read_text().splitlines() if "=" in line)["DEMO_PASSWORD"]
tls = ssl.create_default_context(cafile=str(root / "tls/cert.pem"))
login = Request("https://localhost:8443/auth/login",
                data=dumps({"username": "bob", "password": password}).encode(),
                headers={"Content-Type": "application/json"})
with urlopen(login, context=tls, timeout=5) as response:
    token = load(response)["access_token"]


def read_post(_):
    request = Request("https://localhost:8443/posts/42", headers={"Authorization": "Bearer " + token})
    start = perf_counter()
    with urlopen(request, context=tls, timeout=10) as response:
        if load(response)["id"] != 42:
            raise RuntimeError("Unexpected post")
    return perf_counter() - start


start = perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    timings = sorted(pool.map(read_post, range(60)))
elapsed = perf_counter() - start
print(f"GET /posts/42: {len(timings)} x 200, concurrency=4, "
      f"{len(timings)/elapsed:.1f} req/s, end-to-end p95={1000*timings[ceil(.95*len(timings))-1]:.1f} ms")
