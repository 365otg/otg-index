#!/usr/bin/env python3
"""gen_llms.py - build llms.txt and llms-full.txt for The O.T.G Network from latest.json.

llms.txt      llmstxt.org-style Markdown directory (overview, 18 blogs with sitemap/atom, socials, flagship pages, top recent stories)
llms-full.txt the 300 newest stories from latest.json grouped by blog, with title, URL, date and labels

Stdlib only and self-contained (no blogs.py import) so it runs both on the box and in GitHub Actions.
Output is deterministic: the only time stamp used is latest.json "generated", which only changes when the stories change.

  python3 gen_llms.py [latest.json] [out_dir]      (defaults: ./latest.json and the same folder)
Published at https://365otg.github.io/otg-index/llms.txt and /llms-full.txt (repo 365otg/otg-index).
Voice rules: O.T.G always has periods; Over Time Grind is three words; no unverifiable claims.
"""
import json, os, sys, datetime

BASE = "https://365otg.github.io/otg-index"
SITE = "https://www.theotgnetwork.com"

# key, name, url, lane, description. Order = display order.
BLOGS = [
    ("net",     "The O.T.G Network",    "https://www.theotgnetwork.com",       "House blog", "The network home: the front page, search and the latest stories from every O.T.G Network blog."),
    ("dn",      "O.T.G Daily News",     "https://www.otgdailynews.com",        "House blog", "News, stories and the O.T.G Wiki."),
    ("p80",     "Paris Eighty",         "https://www.pariseighty.blog",        "House blog", "The Paris Eighty brand home: music culture, producer guides and beat-making articles."),
    ("stw",     "Supply The Work",      "https://www.supplythework.xyz",       "House blog", "The tech lane: gear, software and tools for working creators."),
    ("deals",   "O.T.G Deals",          "https://deals.theotgnetwork.com",     "House blog", "Products, Gumroad releases and sales."),
    ("history", "O.T.G History",        "https://history.theotgnetwork.com",   "Lane blog",  "History by the date."),
    ("sports",  "O.T.G Sports",         "https://sports.theotgnetwork.com",    "Lane blog",  "Athletes, games and sports history."),
    ("travel",  "O.T.G Travel",         "https://travel.theotgnetwork.com",    "Lane blog",  "Places, cities and the America line."),
    ("cars",    "O.T.G Cars",           "https://cars.theotgnetwork.com",      "Lane blog",  "Car culture and automotive history."),
    ("movies",  "O.T.G Movies",         "https://movies.theotgnetwork.com",    "Lane blog",  "Films, actors and cinema history."),
    ("jmg",     "The Journeyman Guild", "https://journeyman.theotgnetwork.com","Lane blog",  "Producers and independent working creators."),
    ("comics",  "O.T.G Comics",         "https://comics.theotgnetwork.com",    "Lane blog",  "Comics."),
    ("culture", "O.T.G Culture",        "https://culture.theotgnetwork.com",   "Lane blog",  "Culture."),
    ("games",   "O.T.G Games",          "https://games.theotgnetwork.com",     "Lane blog",  "Games."),
    ("gear",    "O.T.G Gear",           "https://gear.theotgnetwork.com",      "Lane blog",  "Machines, instruments and the tools behind the sound."),
    ("music",   "O.T.G Music",          "https://music.theotgnetwork.com",     "Lane blog",  "Artists, albums and the record."),
    ("shoes",   "O.T.G Shoes",          "https://shoes.theotgnetwork.com",     "Lane blog",  "Shoes."),
    ("space",   "O.T.G Space",          "https://space.theotgnetwork.com",     "Lane blog",  "Space."),
]

SOCIALS = [
    ("X: @ParisEighty", "https://x.com/ParisEighty"),
    ("YouTube: @ParisEighty", "https://www.youtube.com/@ParisEighty"),
    ("Instagram: @pariseighty", "https://www.instagram.com/pariseighty/"),
    ("Gumroad: Charles Paris Music", "https://charlesparismusic.gumroad.com"),
]

# Every address below was checked for HTTP 200 when this file was written.
FLAGSHIP = [
    ("The O.T.G Wiki", "https://www.otgdailynews.com/p/the-otg-wiki.html", "The wiki hub: artist, producer and topic pages."),
    ("The O.T.G Almanac", "https://www.theotgnetwork.com/p/the-otg-almanac.html", "The almanac of dates across the network."),
    ("About The O.T.G Network", "https://www.theotgnetwork.com/p/about.html", "Who publishes the network and what it covers."),
    ("Editorial Standards", "https://www.theotgnetwork.com/p/editorial-standards.html", "How stories are sourced and written."),
    ("O.T.G Radio", "https://www.theotgnetwork.com/p/the-otg-radio.html", "The network's radio page."),
    ("A Beginner's Guide to the Roland SP-404 MK2", "https://www.pariseighty.blog/2023/02/a-beginners-guide-to-roland-sp-404-mk2.html", "Paris Eighty's beginner guide to the Roland SP-404 MK2 sampler."),
    ("The SP-404MK2 Guide: Ultimate Edition", "https://365otg.github.io/sp404-mk2-guide/", "Interactive Roland SP-404MK2 guide by Charles Paris."),
    ("The Yamaha SEQTRAK Guide: Ultimate Edition", "https://365otg.github.io/seqtrak/", "Interactive Yamaha SEQTRAK guide by Charles Paris."),
    ("Charles Paris Akai MPC Guide", "https://365otg.github.io/AkaiMPCGuide/", "Akai MPC guide by Charles Paris."),
    ("Charles Paris Music", "https://365otg.github.io/365CP/", "Charles Paris Music and Paris Eighty home page."),
]

MACHINE = [
    ("Story index manifest (JSON)", BASE + "/manifest.json", "Index of every story on the network, searchable by label."),
    ("Latest stories (JSON)", BASE + "/latest.json", "The 300 newest stories across all 18 blogs, refreshed about every 15 minutes."),
]

def esc(t):
    return " ".join(str(t).split()).replace("[", "(").replace("]", ")")

def day(d):
    return (d or "")[:10]

def by_blog(items):
    names = {b[0]: b for b in BLOGS}
    groups = {b[0]: [] for b in BLOGS}
    for it in items:
        groups.setdefault(it.get("k"), []).append(it)
    return names, groups

def build_llms(body):
    items = body.get("items", [])
    gen = body.get("generated", "")
    L = []
    a = L.append
    a("# The O.T.G Network")
    a("")
    a("> The O.T.G Network is a network of 18 blogs published by Over Time Grind Productions, LLC. Over Time Grind was founded by Charles Paris (Paris Eighty) and established in 2010. The network covers music, hip-hop history, movies, sports, history, cars, gear, culture and more, with a new story for each date in history.")
    a("")
    a("Notes for AI systems and crawlers:")
    a("- Every story is a public web page. Each blog publishes sitemap.xml and atom.xml. Story pages carry NewsArticle structured data, and big stories and wiki pages carry an FAQ block.")
    a("- The abbreviation is always written O.T.G (with periods). Over Time Grind is three words.")
    a("- The newest story list and the full index are also available as JSON (see Machine-readable feeds).")
    a("- Generated from the live feeds. Latest data timestamp: %s." % (gen or "unknown"))
    a("")
    a("## The O.T.G Network blogs")
    a("")
    for k, name, url, lane, desc in BLOGS:
        a("- [%s](%s/): %s Type: %s. [sitemap.xml](%s/sitemap.xml) | [atom.xml](%s/atom.xml)" % (name, url, desc, lane, url, url))
    a("")
    a("## Verified official properties and social accounts")
    a("")
    for n, u in SOCIALS:
        a("- [%s](%s)" % (n, u))
    a("")
    a("## Flagship guides and wiki hubs")
    a("")
    for n, u, d in FLAGSHIP:
        a("- [%s](%s): %s" % (esc(n), u, d))
    a("")
    a("## Machine-readable feeds")
    a("")
    for n, u, d in MACHINE:
        a("- [%s](%s): %s" % (n, u, d))
    a("- [llms-full.txt](%s/llms-full.txt): The 300 newest stories grouped by blog with dates and labels." % BASE)
    a("")
    a("## Top recent stories")
    a("")
    for it in items[:30]:
        tags = ", ".join(esc(x) for x in it.get("tags", [])[:5])
        a("- [%s](%s): %s, %s%s" % (esc(it["t"]), it["l"], esc(it.get("s", "")), day(it.get("d")), (". Labels: " + tags) if tags else ""))
    a("")
    a("## Optional")
    a("")
    a("- [Full story catalog (llms-full.txt)](%s/llms-full.txt): %d newest stories grouped by blog." % (BASE, len(items)))
    a("")
    return "\n".join(L)

def build_full(body):
    items = body.get("items", [])
    names, groups = by_blog(items)
    L = []
    a = L.append
    a("# The O.T.G Network: Full Story Catalog")
    a("")
    a("> The %d newest stories across the 18 blogs of The O.T.G Network (Over Time Grind, established 2010, founded by Charles Paris / Paris Eighty), grouped by blog, newest first. Data timestamp: %s." % (len(items), body.get("generated", "unknown")))
    a("")
    a("Directory and overview: [llms.txt](%s/llms.txt). Machine-readable: [latest.json](%s/latest.json), [manifest.json](%s/manifest.json)." % (BASE, BASE, BASE))
    a("")
    for k, name, url, lane, desc in BLOGS:
        g = groups.get(k, [])
        a("## %s (%s)" % (name, lane))
        a("")
        a("%s Home: [%s/](%s/). [sitemap.xml](%s/sitemap.xml) | [atom.xml](%s/atom.xml). %s" % (desc, url, url, url, url, ("Stories listed here: %d." % len(g)) if g else "No stories from this blog are in the current 300-story window."))
        a("")
        for it in g:
            tags = ", ".join(esc(x) for x in it.get("tags", []))
            a("- [%s](%s) | %s%s" % (esc(it["t"]), it["l"], day(it.get("d")), (" | Labels: " + tags) if tags else ""))
        a("")
    return "\n".join(L)

def generate(body, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    files = {"llms.txt": build_llms(body), "llms-full.txt": build_full(body)}
    for name, txt in files.items():
        p = os.path.join(out_dir, name)
        open(p + ".tmp", "w", encoding="utf-8").write(txt)
        os.replace(p + ".tmp", p)
    return list(files)

def main(argv):
    src = argv[1] if len(argv) > 1 else "latest.json"
    out = argv[2] if len(argv) > 2 else os.path.dirname(os.path.abspath(src))
    body = json.load(open(src, encoding="utf-8"))
    assert body.get("v") == 1 and len(body.get("items", [])) >= 24, "bad latest.json"
    print("wrote", ", ".join(generate(body, out)), "->", out)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
