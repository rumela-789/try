"""Finds public-domain films on Internet Archive.
Run: python movie_bot.py                 (fetch new films, export approved ones)
     python movie_bot.py approve ID      (approve after checking the licence)"""
import json, re, sqlite3, sys, urllib.parse, urllib.request

db = sqlite3.connect("movies.db")
db.execute("CREATE TABLE IF NOT EXISTS m(key TEXT PRIMARY KEY, id TEXT, title TEXT, year TEXT, lang TEXT, approved INT DEFAULT 0)")

def one(v):
    return str(v[0] if isinstance(v, list) else v or "")

def fetch():
    params = [("q", "collection:feature_films AND licenseurl:*publicdomain*"),
              ("rows", "100"), ("sort[]", "publicdate desc"), ("output", "json")]
    params += [("fl[]", f) for f in ("identifier", "title", "year", "language")]
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        for d in json.load(r)["response"]["docs"]:
            title, year = one(d.get("title")), one(d.get("year"))
            key = re.sub(r"\W+", "", title.lower()) + year  # blocks duplicates
            db.execute("INSERT OR IGNORE INTO m(key,id,title,year,lang) VALUES(?,?,?,?,?)",
                       (key, d["identifier"], title, year, one(d.get("language"))))

if sys.argv[1:2] == ["approve"]:
    db.execute("UPDATE m SET approved=1 WHERE id=?", (sys.argv[2],))
else:
    fetch()
# Phone-friendly approval: one Internet Archive ID per line in approved.txt
try:
    with open("approved.txt") as f:
        db.execute("UPDATE m SET approved=0")  # removing an ID from the file removes the film
        db.executemany("UPDATE m SET approved=1 WHERE id=?", [(x.strip(),) for x in f])
except FileNotFoundError:
    pass
db.commit()

rows = db.execute("SELECT id,title,year,lang FROM m WHERE approved=1")
out = [dict(id=i, title=t, year=y, language=l, watch=f"https://archive.org/embed/{i}") for i, t, y, l in rows]
with open("movies.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
for i, t in db.execute("SELECT id,title FROM m WHERE approved=0 LIMIT 20"):
    print("Waiting for review:", i, "|", t)
