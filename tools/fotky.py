#!/usr/bin/env python3
"""Stáhne k druhům z druhy.json fotky a hlasy z Wikimedia Commons (jen volné licence)
a zapíše fotky.js (data + autoři). Běží při sestavení APK na GitHubu."""
import html, json, pathlib, re, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1])
(OUT / "fotky").mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Stromar/1.0 (https://github.com/Darkwest21/stromar)"}
API = "https://commons.wikimedia.org/w/api.php?"
FREE = re.compile(r"^(cc0|public domain|cc by(-sa)? [\d.]+)", re.I)
BAD = re.compile(r"map|range|distribution|illustrat|drawing|herbari|stamp|koehler|thom[eé]|\.svg|\.pdf|\.tif|egg|skull|micro|spore", re.I)

def get(url):
    for pokus in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            print("  znovu:", e); time.sleep(5 * (pokus + 1))
    return None

def query(**p):
    p.update(action="query", format="json", prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=800)
    raw = get(API + urllib.parse.urlencode(p))
    pages = json.loads(raw).get("query", {}).get("pages", {}) if raw else {}
    return sorted(pages.values(), key=lambda x: x.get("index", 0))

def text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s or "")).split())[:80]

def lead(lat):
    """Hlavní obrázek článku na Wikipedii: vybrali ho lidé, takže bývá nejlepší."""
    raw = get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(
        action="query", format="json", prop="pageimages", piprop="name", redirects=1, titles=lat)))
    pages = json.loads(raw).get("query", {}).get("pages", {}) if raw else {}
    names = [x["pageimage"] for x in pages.values() if x.get("pageimage")]
    return query(titles="File:" + names[0]) if names else []

def pick(lat, kind):
    audio = kind == "hlas"
    word = {"list": "leaf", "kura": "bark", "celek": "", "hlas": ""}[kind]
    q = f'"{lat}" {word} filetype:{"audio" if audio else "bitmap"}'
    pages = lead(lat) if kind == "celek" else []
    for pg in pages + query(generator="search", gsrsearch=q, gsrnamespace=6, gsrlimit=20):
        i = (pg.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata", {})
        lic = text(m.get("LicenseShortName", {}).get("value"))
        if BAD.search(pg["title"]) or not FREE.match(lic):
            continue
        url = i.get("url") if audio else i.get("thumburl")
        if not url or (audio and i.get("size", 0) > 3_000_000):
            continue
        return url, {"a": text(m.get("Artist", {}).get("value")) or "neuveden", "l": lic, "s": pg["title"]}
    return None

druhy = json.loads((ROOT / "druhy.json").read_text(encoding="utf-8"))
chybi = []
for d in druhy:
    d["f"] = {}
    for kind in d["t"]:
        got = pick(d["lat"], kind)
        data = got and get(got[0])
        if not data:
            chybi.append(f'{d["n"]}: {kind}'); continue
        ext = urllib.parse.urlparse(got[0]).path.rsplit(".", 1)[-1].lower()
        ext = "ogg" if ext == "oga" else ext
        name = f'fotky/{d["id"]}-{kind}.{ext}'
        (OUT / name).write_bytes(data)
        d["f"][kind] = {"u": name, **got[1]}
        print(d["n"], kind, "<-", got[1]["s"])
        time.sleep(1)
dvoj = json.loads((ROOT / "dvojnici.json").read_text(encoding="utf-8"))
(OUT / "fotky.js").write_text("window.DRUHY=" + json.dumps(druhy, ensure_ascii=False) + ";window.DVOJ=" + json.dumps(dvoj, ensure_ascii=False) + ";", encoding="utf-8")
print("Chybí:", chybi or "nic")
celkem = sum(len(d["t"]) for d in druhy)
if len(chybi) > celkem // 5:
    sys.exit(f"Chybí moc souborů ({len(chybi)}/{celkem}), APK nesestavuji.")
