#!/usr/bin/env python3
"""Stáhne k druhům z druhy.json fotky a hlasy z Wikimedia Commons (jen volné licence)
a zapíše fotky.js (data + autoři). Běží při sestavení APK na GitHubu."""
import array, html, io, json, pathlib, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from PIL import Image, ImageCms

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

def query(sirka=800, **p):
    p.update(action="query", format="json", prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=sirka)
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

CATS = {"list": ["{} (leaves)", "{} (leaf)", "{} leaves", "Leaves of {}", "{} (foliage)"],
        "kura": ["{} (bark)", "{} bark", "Bark of {}", "{} (trunk)", "{} (trunks)"],
        "hlas": ["{} (audio)", "Sounds of {}", "Audio files of {}", "{} sounds", "{} (sounds)"]}
WORD = {"list": ["leaf", "leaves", "Blatt", "feuille"], "kura": ["bark", "Rinde", "trunk"], "hlas": [""]}
SPATNE = re.compile(r"bud|bladknop|knop|gall|print|autumn|herbst|stack|\d+x|disease|fung|insect|larv|mildew|seedling|flower|fruit|bonsai|section|obj|cv\.|cultivar|'", re.I)
VYBER = json.loads((ROOT / "vyber.json").read_text(encoding="utf-8"))

def candidates(lat, kind):
    if kind == "celek":
        yield from lead(lat)
        yield from query(generator="search", gsrsearch=f'intitle:"{lat}" filetype:bitmap', gsrnamespace=6, gsrlimit=20)
        return
    for c in CATS[kind]:
        yield from query(generator="categorymembers", gcmtitle="Category:" + c.format(lat), gcmtype="file", gcmlimit=30)
    typ = "audio" if kind == "hlas" else "bitmap"
    for w in WORD[kind]:
        yield from query(generator="search", gsrsearch=f'intitle:"{lat}" {w} filetype:{typ}', gsrnamespace=6, gsrlimit=20)

def pick(id_, lat, kind):
    audio = kind == "hlas"
    pin = VYBER.get(f"{id_}-{kind}")
    dobre, nouzove, videno = [], [], set()
    for pg in query(1280 if kind in ("list", "kura", "spodek", "plod") else 800, titles=pin) if pin else candidates(lat, kind):
        t = pg["title"]
        if t in videno:
            continue
        videno.add(t)
        i = (pg.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata", {})
        lic = text(m.get("LicenseShortName", {}).get("value"))
        url = i.get("url") if audio else i.get("thumburl")
        proc = ("licence " + lic if not FREE.match(lic) else "bez url" if not url else
                "typ " + i.get("mime", "") if audio != bool(re.search("audio|ogg", i.get("mime", ""))) else
                f"velikost {i.get('size')}" if audio and i.get("size", 0) > (30_000_000 if pin else 6_000_000) else
                "název" if not pin and BAD.search(t) else "")
        if proc:
            print("   -", proc, "|", t); continue
        hit = url, {"a": text(m.get("Artist", {}).get("value")) or "neuveden", "l": lic, "s": t}
        (nouzove if not pin and kind != "celek" and SPATNE.search(t) else dobre).append(hit)
        if len(dobre) >= (1 if kind == "celek" else 8):
            break
    for h in dobre[:8]:
        print("   +", h[1]["s"])
    return (dobre + nouzove or [None])[0]

def fotka(data):
    """AVIF s delší stranou nejvýš 1280 px: okem stejný jako WebP, ale zhruba o třetinu menší. Vrací data a poměr stran."""
    im = Image.open(io.BytesIO(data))
    if im.info.get("icc_profile") and im.mode == "RGB":
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(im.info["icc_profile"])), ImageCms.createProfile("sRGB"))
    im = im.convert("RGBA")
    pod = Image.new("RGBA", im.size, "#eef1ea")  # vyříznuté listy dostanou světlý podklad
    pod.alpha_composite(im)
    im = pod.convert("RGB")
    im.thumbnail((1280, 1280), Image.LANCZOS)
    o = io.BytesIO()
    im.save(o, "AVIF", quality=50, speed=6)
    return o.getvalue(), round(im.width / im.height, 3)

def hlas(data, sekund=25):
    """Úsporný Opus. Z dlouhé nahrávky zůstane nejhlasitějších 25 vteřin. Vrací data a jestli se zkracovalo."""
    ff = ["ffmpeg", "-v", "error"]
    with tempfile.TemporaryDirectory() as t:
        a, b = pathlib.Path(t, "a"), pathlib.Path(t, "b.ogg")
        a.write_bytes(data)
        pcm = array.array("h", subprocess.run(ff + ["-i", a, "-af", "highpass=f=400", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout)
        e = [sum(x * x for x in pcm[i:i + 8000]) for i in range(0, len(pcm), 8000)]
        rez = []
        if len(e) > sekund + 5:
            od = max(range(len(e) - sekund + 1), key=lambda i: sum(e[i:i + sekund]))
            rez = ["-ss", str(od), "-t", str(sekund)]
            print(f"   zkráceno z {len(e)} s, od {od}. vteřiny")
        fade = ["-af", f"afade=t=in:d=0.3,afade=t=out:st={sekund - 1}:d=1"] if rez else []
        subprocess.run(ff + rez + ["-i", a, "-vn", "-map_metadata", "-1", *fade, "-ac", "1", "-c:a", "libopus", "-b:a", "48k", b], check=True)
        return b.read_bytes(), bool(rez)

# Pojistka u hub: fotka musí být ručně vybraná a v názvu mít přesné latinské jméno druhu.
for h in json.loads((ROOT / "druhy.json").read_text(encoding="utf-8")):
    if h["sk"] == "houba" and any(all(n.replace("-", " ") not in VYBER.get(f'{h["id"]}-{k}', "").replace("-", " ") for n in [h["lat"], *h.get("syn", [])]) for k in h["t"]):
        sys.exit(f'Houba {h["n"]}: fotka není ručně ověřená.')

druhy = json.loads((ROOT / "druhy.json").read_text(encoding="utf-8"))
chybi = []
for d in druhy:
    d["f"] = {}
    for kind in d["t"]:
        got = pick(d["id"], d["lat"], kind)
        data = got and get(got[0])
        if not data:
            chybi.append(f'{d["n"]}: {kind}'); continue
        if kind == "hlas":
            data, kratsi = hlas(data)
            if kratsi:
                got[1]["l"] += ", zkráceno"
        else:
            data, got[1]["r"] = fotka(data)
        name = f'fotky/{d["id"]}-{kind}.{"ogg" if kind == "hlas" else "avif"}'
        (OUT / name).write_bytes(data)
        d["f"][kind] = {"u": name, **got[1]}
        print("==", d["id"], kind, "<-", got[1]["s"])
        time.sleep(1)
# Dvojníci, kteří se nehádají: jen jedna fotka k porovnání. I tady musí být vybraná ručně.
podob = json.loads((ROOT / "podobne.json").read_text(encoding="utf-8"))
for d in podob:
    got = pick(d["id"], d["lat"], "celek") if VYBER.get(d["id"] + "-celek") else None
    data = got and get(got[0])
    if not data:
        chybi.append(f'{d["n"]}: dvojník'); continue
    data, got[1]["r"] = fotka(data)
    (OUT / f'fotky/{d["id"]}.avif').write_bytes(data)
    d["f"] = {"celek": {"u": f'fotky/{d["id"]}.avif', **got[1]}}
    time.sleep(1)
dvoj = json.loads((ROOT / "dvojnici.json").read_text(encoding="utf-8"))
(OUT / "fotky.js").write_text("window.DRUHY=" + json.dumps(druhy, ensure_ascii=False) + ";window.DVOJ=" + json.dumps(dvoj, ensure_ascii=False) + ";window.PODOB=" + json.dumps(podob, ensure_ascii=False) + ";", encoding="utf-8")
print("Chybí:", chybi or "nic")
print(f"Fotky a hlasy: {sum(f.stat().st_size for f in (OUT / 'fotky').iterdir()) / 1e6:.1f} MB")
# Všechny soubory jsou vybrané ručně, takže chybějící znamená chybu a appka se nevydá.
if chybi:
    sys.exit("Chybí fotka nebo hlas, APK nesestavuji.")
