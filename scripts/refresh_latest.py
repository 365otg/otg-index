#!/usr/bin/env python3
"""Build latest.json = newest stories across all 18 O.T.G Network blogs.
Runs in GitHub Actions (.github/workflows/refresh-latest.yml) every 15 minutes; stdlib only, self-contained.
Writes latest.json in the repo root. The workflow commits only when the file changed.
Format: {"v":1,"generated":ISO,"count":N,"items":[{"t","l","d","th","s","k","tags"}]}
Exit: 0 ok (written or unchanged) | 2 fetch/parse failed (latest.json left as is)
"""
import datetime, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, urlunparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "latest.json")
PER, KEEP, MIN_OK, MIN_ITEMS = 50, 300, 12, 24

# (key, display name, url) - mirrors /workspace/6ggs-work/network/blogs.py
BLOGS = [
    ('dn', 'O.T.G Daily News', 'https://www.otgdailynews.com'),
    ('p80', 'PARIS EIGHTY', 'https://www.pariseighty.blog'),
    ('stw', 'Supply The Work', 'https://www.supplythework.xyz'),
    ('deals', 'O.T.G Deals', 'https://deals.theotgnetwork.com'),
    ('net', 'The O.T.G Network', 'https://www.theotgnetwork.com'),
    ('history', 'O.T.G History', 'https://history.theotgnetwork.com'),
    ('sports', 'O.T.G Sports', 'https://sports.theotgnetwork.com'),
    ('travel', 'O.T.G Travel', 'https://travel.theotgnetwork.com'),
    ('cars', 'O.T.G Cars', 'https://cars.theotgnetwork.com'),
    ('movies', 'O.T.G Movies', 'https://movies.theotgnetwork.com'),
    ('jmg', 'The Journeyman Guild', 'https://journeyman.theotgnetwork.com'),
    ('comics', 'O.T.G Comics', 'https://comics.theotgnetwork.com'),
    ('culture', 'O.T.G Culture', 'https://culture.theotgnetwork.com'),
    ('games', 'O.T.G Games', 'https://games.theotgnetwork.com'),
    ('gear', 'O.T.G Gear', 'https://gear.theotgnetwork.com'),
    ('music', 'O.T.G Music', 'https://music.theotgnetwork.com'),
    ('shoes', 'O.T.G Shoes', 'https://shoes.theotgnetwork.com'),
    ('space', 'O.T.G Space', 'https://space.theotgnetwork.com')
]
HOST_REMAP = {
    "theotgnetwork.blogspot.com": "www.theotgnetwork.com",
    "1otgdeals.blogspot.com": "deals.theotgnetwork.com",
    "otgculture.blogspot.com": "culture.theotgnetwork.com",
    "otg-space.blogspot.com": "space.theotgnetwork.com",
    "otgmusic.blogspot.com": "music.theotgnetwork.com",
    "otggear.blogspot.com": "gear.theotgnetwork.com",
    "otgcomics.blogspot.com": "comics.theotgnetwork.com",
    "otgshoes.blogspot.com": "shoes.theotgnetwork.com",
    "otg-games.blogspot.com": "games.theotgnetwork.com",
    "otghistory.blogspot.com": "history.theotgnetwork.com",
    "otg-sports.blogspot.com": "sports.theotgnetwork.com",
    "otg-travel.blogspot.com": "travel.theotgnetwork.com",
    "otgcars.blogspot.com": "cars.theotgnetwork.com",
    "otg-movies.blogspot.com": "movies.theotgnetwork.com",
    "thejourneymanguild.blogspot.com": "journeyman.theotgnetwork.com"
}

def log(m): print(datetime.datetime.now(datetime.timezone.utc).strftime("%FT%TZ"), m, flush=True)

def remap(url):
    if not url: return url
    p = urlparse(url); h = (p.hostname or "").lower()
    if h in HOST_REMAP: return urlunparse(("https", HOST_REMAP[h], p.path, p.params, p.query, p.fragment))
    return url

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 OTG-latest-refresh"})
    return json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace"))

def iso_utc(s):
    d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None: d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def thumb(x):
    t = (x.get("media$thumbnail") or {}).get("url", "")
    if not t:
        m = re.search(r"<img[^>]+src=[\"']([^\"']+)", (x.get("content") or x.get("summary") or {}).get("$t", ""), re.I)
        t = m.group(1) if m else ""
    return re.sub(r"/s\d+(-c)?/", "/w600-h315-c/", t, count=1) if "googleusercontent" in t or "blogspot" in t else t

def fetch_blog(b):
    url = b[2] + "/feeds/posts/summary?alt=json&max-results=%d" % PER
    last = None
    for _ in range(3):
        try: return b, get(url).get("feed", {}).get("entry", [])
        except Exception as e: last = e
    log("feed failed %s: %s" % (b[0], last)); return b, None

def build():
    with ThreadPoolExecutor(6) as ex: res = list(ex.map(fetch_blog, BLOGS))
    ok = sum(1 for _, e in res if e is not None)
    if ok < MIN_OK: raise ValueError("only %d of %d feeds answered" % (ok, len(BLOGS)))
    seen, items = set(), []
    for b, es in res:
        for x in es or []:
            l = remap(next((k["href"] for k in x.get("link", []) if k.get("rel") == "alternate"), ""))
            if not l or l in seen: continue
            seen.add(l)
            t = re.sub(r"\s+", " ", x.get("title", {}).get("$t", "")).strip()
            if not t: continue
            items.append({"t": t, "l": l, "d": iso_utc(x["published"]["$t"]), "th": thumb(x),
                          "s": b[1], "k": b[0],
                          "tags": [c["term"] for c in x.get("category", []) if c.get("term")]})
    items.sort(key=lambda q: q["d"], reverse=True)
    log("blogs answered %d/%d, merged %d unique stories" % (ok, len(BLOGS), len(items)))
    return items[:KEEP]

def main():
    try: items = build()
    except Exception as e:
        log("FETCH/PARSE FAILED: %s - latest.json left as is" % e); return 2
    if len(items) < MIN_ITEMS:
        log("FETCH/PARSE FAILED: only %d stories - latest.json left as is" % len(items)); return 2
    old = {}
    try:
        with open(OUT, encoding="utf-8") as f: old = json.load(f)
    except Exception: pass
    # keep the old timestamp when nothing changed, so the workflow sees no diff and skips the commit
    gen = old.get("generated", "") if old.get("items") == items else datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    txt = json.dumps({"v": 1, "generated": gen, "count": len(items), "items": items}, ensure_ascii=False, separators=(",", ":")) + "\n"
    with open(OUT + ".tmp", "w", encoding="utf-8") as f: f.write(txt)
    os.replace(OUT + ".tmp", OUT)
    log("latest.json %s: %d items, %d bytes, newest %s" % ("unchanged" if gen == old.get("generated") else "updated", len(items), len(txt.encode()), items[0]["d"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())
