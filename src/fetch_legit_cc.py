"""Collect REAL legitimate URLs *with paths* (free, no account) from public web-archive indexes.
Sources: Common Crawl index (primary) -> Internet Archive CDX (automatic fallback).
Usage:  python src/fetch_legit_cc.py [--domains 3000] [--per-domain 5] [--source auto|cc|wayback]
Output: data/raw/legit_cc.csv  (saved as it goes; Ctrl+C is safe, re-run to resume)
Retries with waiting, so slow/overloaded servers do not kill the run."""
import argparse, csv, io, json, os, random, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "raw", "legit_cc.csv")
DONE = os.path.join(ROOT, "data", "raw", "legit_cc_done.txt")
UA = {"User-Agent": "student-research-phishing-detector (academic project)"}
BAD_EXT = (".jpg", ".png", ".gif", ".css", ".js", ".xml", ".pdf", ".ico", ".txt", ".svg", ".zip", ".mp4")
WAYBACK = "https://web.archive.org/cdx/search/cdx"
STATS = {"errors": 0}


def get(url, tries=3, timeout=30, **kw):
    for k in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=timeout, **kw)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (k + 1))
    STATS["errors"] += 1
    return None


def tranco_domains(n):
    r = get("https://tranco-list.eu/top-1m.csv.zip", tries=4, timeout=120)
    if r is None:
        raise SystemExit("Could not download the Tranco list. Check your internet and retry.")
    top = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read("top-1m.csv")),
                      header=None, names=["rank", "domain"]).head(50000)
    return top.domain.sample(n, random_state=42).tolist()


def pick_source(source):
    if source in ("auto", "cc"):
        r = get("https://index.commoncrawl.org/collinfo.json", tries=4, timeout=30)
        if r is not None:
            return "cc", r.json()[0]["cdx-api"]
        if source == "cc":
            raise SystemExit("Common Crawl unreachable. Retry later or use --source wayback")
        print("Common Crawl unreachable -> falling back to the Internet Archive index")
    return "wayback", WAYBACK


def clean(urls, per_domain, seed):
    out = []
    for u in urls:
        p = urlparse(u)
        if p.scheme in ("http", "https") and not p.path.lower().endswith(BAD_EXT) and len(u) < 300:
            out.append(u)
    random.Random(seed).shuffle(out)
    deep = [u for u in out if len(urlparse(u).path) > 1]
    roots = [u for u in out if len(urlparse(u).path) <= 1]
    return (deep + roots[:1])[:per_domain]


def pages_for(kind, api, domain, per_domain):
    time.sleep(0.7)
    if kind == "cc":
        r = get(api, tries=2, params={"url": f"{domain}/*", "output": "json", "limit": 40,
                                      "filter": ["status:200", "mime:text/html"]})
        if r is None:
            return None
        urls = []
        for line in r.text.splitlines():
            try:
                urls.append(json.loads(line)["url"])
            except Exception:
                pass
    else:
        r = get(api, tries=2, params={"url": f"{domain}/*", "output": "json", "limit": 60, "fl": "original",
                                      "filter": ["statuscode:200", "mimetype:text/html"], "collapse": "urlkey"})
        if r is None:
            return None
        try:
            urls = [row[0] for row in r.json()[1:]]
        except Exception:
            urls = []
    return clean(urls, per_domain, domain)


def diagnose():
    """Show exactly what each server returns for 3 well-known domains (no retries)."""
    print("DIAGNOSIS (one request per server per domain, 30 s timeout)\n")
    for label, url, extra in [
        ("collinfo", "https://index.commoncrawl.org/collinfo.json", {}),
    ]:
        t = time.time()
        try:
            r = requests.get(url, headers=UA, timeout=30)
            print(f"[{label}] HTTP {r.status_code} in {time.time()-t:.1f}s")
            api = r.json()[0]["cdx-api"] if r.status_code == 200 else None
        except Exception as e:
            print(f"[{label}] FAILED after {time.time()-t:.1f}s: {type(e).__name__}")
            api = None
    for d in ("wikipedia.org", "bbc.co.uk", "github.com"):
        for kind, a_ in (("cc", api), ("wayback", WAYBACK)):
            if a_ is None:
                continue
            t = time.time()
            try:
                if kind == "cc":
                    r = requests.get(a_, headers=UA, timeout=30, params={"url": f"{d}/*", "output": "json", "limit": 20,
                                     "filter": ["status:200", "mime:text/html"]})
                    n = len([l for l in r.text.splitlines() if l.strip()])
                    sample = [json.loads(l)["url"] for l in r.text.splitlines()[:2] if l.strip().startswith("{")]
                else:
                    r = requests.get(a_, headers=UA, timeout=30, params={"url": f"{d}/*", "output": "json", "limit": 20,
                                     "fl": "original", "filter": ["statuscode:200", "mimetype:text/html"], "collapse": "urlkey"})
                    rows = r.json()[1:] if r.status_code == 200 else []
                    n, sample = len(rows), [x[0] for x in rows[:2]]
                print(f"[{kind:<7}] {d:<14} HTTP {r.status_code} | {n} rows | {time.time()-t:.1f}s | {sample}")
            except Exception as e:
                print(f"[{kind:<7}] {d:<14} FAILED after {time.time()-t:.1f}s: {type(e).__name__}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", type=int, default=3000)
    ap.add_argument("--per-domain", type=int, default=5)
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--source", default="auto", choices=["auto", "cc", "wayback"])
    a = ap.parse_args()
    if a.diagnose:
        diagnose()
        raise SystemExit
    done = set()
    if os.path.exists(DONE):
        done = set(open(DONE).read().split())
        print(f"resuming: {len(done)} domains already done")
    todo = [d for d in tranco_domains(a.domains) if d not in done]
    kind, api = pick_source(a.source)
    print(f"Source: {kind} ({api}) | domains to query: {len(todo)}", flush=True)
    new_file = not os.path.exists(OUT)
    total = failed = 0
    with open(OUT, "a", newline="", encoding="utf-8") as f, open(DONE, "a") as fd, ThreadPoolExecutor(3) as ex:
        w = csv.writer(f)
        if new_file:
            w.writerow(["url", "domain"])
        for i, (d, urls) in enumerate(zip(todo, ex.map(lambda d: pages_for(kind, api, d, a.per_domain), todo)), 1):
            if urls is None:          # request failed: do NOT mark done, so a re-run retries it
                failed += 1
                urls = []
            else:
                for u in urls:
                    w.writerow([u, d])
                fd.write(d + chr(10))
                total += len(urls)
            if i % 10 == 0:
                f.flush(); fd.flush()
                print(f"  {i}/{len(todo)} domains | {total} URLs | failed requests: {failed}", flush=True)
            if i >= 40 and failed / i > 0.8:
                print("Most requests are failing (server busy or blocked). Stop with Ctrl+C and retry later.")
                break
    df = pd.read_csv(OUT).drop_duplicates("url")
    print(f"\nlegit_cc.csv: {len(df)} URLs | with path: {(df.url.map(lambda u: len(urlparse(u).path) > 1)).mean():.0%}")
    print("Next: python src/fetch_real_data.py  ->  prepare_data.py  ->  audit_data.py")
