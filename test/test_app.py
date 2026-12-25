"""Průchod appkou v prohlížeči s náhradními obrázky."""
import json, pathlib, re, shutil, sys, tempfile
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent
t = pathlib.Path(tempfile.mkdtemp())
for f in ["index.html", "figtree.woff2", "figtree-ext.woff2"]: shutil.copy(R / f, t)
d = json.loads((R / "druhy.json").read_text(encoding="utf-8"))
assert len({x["id"] for x in d}) == len(d)
img = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='4' height='3'><rect width='4' height='3' fill='teal'/></svg>"
# Pojistka: jedlost hub je tu napsaná podruhé. Kdo ji změní jen na jednom místě, tomu test neprojde.
JED = {"Boletus edulis": "jedla", "Cantharellus cibarius": "jedla", "Macrolepiota procera": "jedla", "Agaricus campestris": "jedla",
       "Tylopilus felleus": "nejedla", "Hygrophoropsis aurantiaca": "nejedla", "Amanita muscaria": "jedovata", "Amanita phalloides": "smrtelna",
       "Suillus luteus": "jedla", "Leccinum scabrum": "jedla", "Amanita rubescens": "jedla", "Lycoperdon perlatum": "jedla", "Amanita pantherina": "jedovata", "Rubroboletus satanas": "jedovata",
       "Imleria badia": "jedla", "Paxillus involutus": "jedovata", "Entoloma sinuatum": "jedovata", "Armillaria ostoyae": "jedla", "Gyromitra esculenta": "jedovata", "Morchella esculenta": "jedla",
       "Phallus impudicus": "nejedla", "Sparassis crispa": "jedla", "Coprinus comatus": "jedla", "Fomes fomentarius": "nejedla", "Cortinarius orellanus": "smrtelna",
       "Neoboletus luridiformis": "jedla", "Suillellus luridus": "jedla", "Boletus reticulatus": "jedla", "Leccinum versipelle": "jedla", "Lactarius deliciosus": "jedla", "Lactarius torminosus": "nejedla",
       "Russula cyanoxantha": "jedla", "Russula emetica": "jedovata", "Lepista nuda": "jedla", "Calocybe gambosa": "jedla", "Hydnum repandum": "jedla", "Craterellus cornucopioides": "jedla",
       "Pleurotus ostreatus": "jedla", "Suillus grevillei": "jedla", "Marasmius oreades": "jedla", "Hypholoma fasciculare": "jedovata", "Amanita virosa": "smrtelna", "Agaricus xanthodermus": "jedovata",
       "Caloboletus calopus": "nejedla", "Galerina marginata": "smrtelna", "Scleroderma citrinum": "jedovata", "Amanita citrina": "jedovata", "Auricularia auricula-judae": "jedla", "Kuehneromyces mutabilis": "jedla", "Fomitopsis betulina": "nejedla"}
CESKY = {"Amanita phalloides": "Muchomůrka zelená", "Amanita muscaria": "Muchomůrka červená", "Boletus edulis": "Hřib smrkový", "Tylopilus felleus": "Hřib žlučník (hořčák)",
         "Cantharellus cibarius": "Liška obecná", "Hygrophoropsis aurantiaca": "Lištička pomerančová", "Macrolepiota procera": "Bedla vysoká", "Agaricus campestris": "Pečárka polní (žampion)",
         "Suillus luteus": "Klouzek obecný", "Leccinum scabrum": "Kozák březový", "Amanita rubescens": "Muchomůrka růžovka", "Lycoperdon perlatum": "Pýchavka obecná",
         "Amanita pantherina": "Muchomůrka tygrovaná", "Rubroboletus satanas": "Hřib satan",
         "Imleria badia": "Hřib hnědý", "Paxillus involutus": "Čechratka podvinutá", "Entoloma sinuatum": "Závojenka olovová", "Armillaria ostoyae": "Václavka smrková", "Gyromitra esculenta": "Ucháč obecný", "Morchella esculenta": "Smrž obecný",
         "Phallus impudicus": "Hadovka smrdutá", "Sparassis crispa": "Kotrč kadeřavý", "Coprinus comatus": "Hnojník obecný", "Fomes fomentarius": "Troudnatec kopytovitý", "Cortinarius orellanus": "Pavučinec plyšový",
         "Neoboletus luridiformis": "Hřib kovář", "Suillellus luridus": "Hřib koloděj", "Boletus reticulatus": "Hřib dubový", "Leccinum versipelle": "Křemenáč březový", "Lactarius deliciosus": "Ryzec pravý", "Lactarius torminosus": "Ryzec kravský",
         "Russula cyanoxantha": "Holubinka namodralá", "Russula emetica": "Holubinka vrhavka", "Lepista nuda": "Čirůvka fialová", "Calocybe gambosa": "Čirůvka májovka", "Hydnum repandum": "Lišák zprohýbaný", "Craterellus cornucopioides": "Stroček trubkovitý",
         "Pleurotus ostreatus": "Hlíva ústřičná", "Suillus grevillei": "Klouzek sličný", "Marasmius oreades": "Špička obecná", "Hypholoma fasciculare": "Třepenitka svazčitá", "Amanita virosa": "Muchomůrka jízlivá", "Agaricus xanthodermus": "Pečárka zápašná",
         "Caloboletus calopus": "Hřib kříšť", "Galerina marginata": "Čepičatka jehličnanová", "Scleroderma citrinum": "Pestřec obecný", "Amanita citrina": "Muchomůrka citronová", "Auricularia auricula-judae": "Boltcovitka ucho Jidášovo", "Kuehneromyces mutabilis": "Opeňka měnlivá", "Fomitopsis betulina": "Březovník obecný"}
houby = [x for x in d if x["sk"] == "houba"]
assert {x["lat"]: x["jed"][0] for x in houby} == JED and {x["lat"]: x["n"] for x in houby} == CESKY
vyb = json.loads((R / "vyber.json").read_text(encoding="utf-8"))
for x in houby:
    assert x["lat"] in vyb[x["id"] + "-celek"], x["n"]
    assert x["zd"] and {"atlas České mykologické společnosti", "česká Wikipedie", "arecenze.cz"} & set(x["zd"]), "houba bez ověřeného zdroje: " + x["n"]
    if "spodek" in x["t"]:
        assert any(n.replace("-", " ") in vyb[x["id"] + "-spodek"].replace("-", " ") for n in [x["lat"], *x.get("syn", [])]), x["n"]
    assert not (any("397/2021" in s for s in x["zd"]) and x["jed"][0] != "jedla"), x["n"]
    assert not (any("475/2002" in s for s in x["zd"]) and x["jed"][0] == "jedla"), x["n"]
    assert ("jedl" in x["jed"][1].lower() and "nejedl" not in x["jed"][1].lower()) == (JED[x["lat"]] == "jedla") or "Nedoporučuje" in x["jed"][1], x["n"]
# Jedovaté rostliny mají ověřený zdroj. NEOVER je dluh: komu se zdroj doplní, ten odsud musí zmizet.
NEOVER = {"resetlak", "orsej", "vratic", "dristal"}
ros = [x for x in d if x["sk"] in ("strom", "ker", "bylina") and x["id"] not in ("medvedi", "brslice")]
assert {x["id"] for x in ros if "jedovat" in x.get("v", "").lower() and not x.get("zd")} == NEOVER
assert all(x.get("v") for x in d if x.get("zd") and x["sk"] != "houba")
assert all(x.get("uz") and not set("–—") & set(x["uz"]) for x in d if x["sk"] in ("strom", "ker", "bylina")), "chybí Užití"
# Úřední seznamy opsané z vyhlášek: druh z jedovatých nesmí být v appce jedlý a „vyhláška“ u houby musí sedět na seznam.
TRZNI = {"Macrolepiota procera", "Lepista nuda", "Calocybe gambosa", "Pleurotus ostreatus", "Boletus reticulatus", "Imleria badia", "Suillellus luridus", "Neoboletus luridiformis", "Boletus edulis", "Suillus luteus", "Suillus grevillei",
         "Sparassis crispa", "Leccinum scabrum", "Leccinum versipelle", "Hydnum repandum", "Cantharellus cibarius", "Lactarius deliciosus", "Morchella esculenta", "Craterellus cornucopioides", "Marasmius oreades", "Armillaria ostoyae", "Russula cyanoxantha"}
JEDOVATE = {"Paxillus involutus", "Russula emetica", "Caloboletus calopus", "Rubroboletus satanas", "Tylopilus felleus", "Amanita muscaria", "Amanita virosa", "Amanita pantherina", "Amanita phalloides", "Agaricus xanthodermus", "Hypholoma fasciculare",
            "Gyromitra esculenta", "Entoloma sinuatum"}
assert {x["lat"] for x in houby if any("397/2021" in s for s in x["zd"])} == TRZNI and {x["lat"] for x in houby if any("475/2002" in s for s in x["zd"])} == JEDOVATE
assert all(x["pod"] in ("hrib", "lupen", "liska", "drevo", "jina") for x in houby) and len(houby) == 50
# Texty: žádná dlouhá pomlčka a popis neopakuje větu z „jak poznat“
for x in d:
    assert not re.search("[–—]", " ".join([x["p"], x.get("v", ""), x.get("j", ""), *x["z"].values(), *x["h"]])), x["n"]
    assert x["p"] not in x["z"].values(), x["n"]
ids = {x["id"]: x for x in d}
# Každý druh: známá skupina, tři nápovědy, znak ke každé fotce i hlasu a ručně vybraný soubor. Zvířata mají vysvětlené jméno.
SK = ["strom", "ker", "bylina", "houba", "zvire", "ptak", "hmyz"]
for x in d:
    assert x["sk"] in SK and len(x["h"]) == 3 and set(x["t"]) == set(x["z"]) and "celek" in x["t"], x["n"]
    assert all(f"{x['id']}-{k}" in vyb for k in x["t"]) and (x["sk"] not in ("zvire", "ptak", "hmyz") or x.get("j")) and (x["sk"] != "ptak" or "hlas" in x["t"]), x["n"]
    assert not any(x["n"].lower().split()[0] in re.findall(r"\w+", n.lower()) for n in x["h"]), (x["n"], x["h"])
for x in json.loads((R / "dvojnici.json").read_text(encoding="utf-8")): assert x["t"] != "hlas" and x["t"] in ids[x["a"]]["t"] and x["t"] in ids[x["b"]]["t"], x
for x in d: x["f"] = {k: {"u": img + f"#{x['id']}-{k}" if k != "hlas" else "ticho.wav", "r": 1.5 if x["sk"] != "houba" else .7, "a": "test", "l": "CC0"} for k in x["t"]}
pod = json.loads((R / "podobne.json").read_text(encoding="utf-8"))
znam = {x["id"] for x in d} | {x["id"] for x in pod}
for x in pod:
    assert x["id"] not in ids and x["jed"][0] in ("nejedla", "jedovata", "smrtelna") and x["zd"] and vyb.get(x["id"] + "-celek"), x["id"]
    x["f"] = {"celek": {"u": img, "a": "a", "l": "CC0", "s": "s", "r": 1.3}}
for x in d:
    assert set(x.get("dv", [])) <= znam and x["id"] not in x.get("dv", []), x["id"]
    # úrovně: každá jedlá houba nějakou má, amatér se s ničím jedovatým neplete a smrtelná záměna je vždy profík
    zle = {y["id"]: y["jed"][0] for y in d + pod if y.get("jed")}
    if x["sk"] == "houba":
        assert (x.get("ur") in (1, 2, 3)) == (x["jed"][0] == "jedla"), x["id"]
        if x.get("ur") == 1: assert not {zle[i] for i in x.get("dv", [])} & {"jedovata", "smrtelna"}, x["id"]
        if x.get("ur") and "smrtelna" in [zle[i] for i in x.get("dv", [])]: assert x["ur"] == 3, x["id"]
    # kde varování mluví o záměně, musí být i fotka
    if x["sk"] == "houba" and re.search("splést|splete|[Pp]lete se|Nespleť|dvojník", x.get("v", "") + x.get("p", "")): assert x.get("dv"), x["id"]
(t / "fotky.js").write_text("window.DRUHY=" + json.dumps(d) + ";window.DVOJ=" + (R / "dvojnici.json").read_text(encoding="utf-8") + ";window.PODOB=" + json.dumps(pod), encoding="utf-8")
import wave
with wave.open(str(t / "ticho.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 80000)
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 393, "height": 851}); err = []
    g.on("pageerror", lambda e: err.append(str(e)))
    g.goto((t / "index.html").as_uri()); g.screenshot(path=str(t / "home.png"))
    # u zvířat jsou špatné možnosti stejného typu (šelma k šelmě, ryba k rybě)
    assert g.evaluate("D.filter(x=>x.sk==='zvire').every(d=>{start('odkryj','zvire');G.q[G.i]=d;next();return G.opt.every(o=>o.pod===d.pod)})")
    g.evaluate("scr='home';draw()")
    for sk in SK:  # každá skupina se spustí přímo z úvodu a ptá se jen na své druhy
        g.click("[data-go=houby]" if sk == "houba" else f"[data-a=start][data-v={sk}]"); sk == "houba" and g.click("[data-a=hrib][data-v='0']"); assert g.evaluate("G.q.length===8&&G.q.every(x=>x.sk===G.sk)"), sk; g.click("[data-a=back]"); sk == "houba" and g.click("[data-a=back]")
    for m in ["odkryj", "list", "kura", "hlas"]:
        g.click('[data-a=start][data-v=""]' if m == "odkryj" else f"[data-v={m}]")
        if m == "hlas":
            hraje = lambda: g.evaluate("!AU.paused")
            g.click(".play [data-a=snd]"); g.wait_for_function("AU.currentTime>.2"); assert hraje() and g.locator(".play button").inner_text() == "⏸"
            g.evaluate("pocPause()"); g.wait_for_timeout(50); kde = g.evaluate("AU.currentTime"); assert not hraje() and kde > 0
            g.click(".play [data-a=snd]"); g.wait_for_timeout(100); assert hraje() and g.evaluate("AU.currentTime") >= kde
        for i in range(8):
            if g.locator("h1", has_text="Výsledek").count(): break
            g.click("[data-a=hint]")
            if m == "odkryj" and i == 0: g.screenshot(path=str(t / "game.png"))
            if i == 1:
                bad = g.evaluate("G.opt.find(o=>o!==G.q[G.i]).id"); g.click(f"[data-a=ans][data-v={bad}]")
                assert g.locator(".cmp .one").count() == 1 and g.locator(".cmp .r").count() == 0
                g.evaluate("scrollTo(0,0)"); g.screenshot(path=str(t / f"bad-{m}.png"))
            if m == "odkryj" and i == 3:
                assert g.evaluate("G.k!=='celek'||G.q[G.i].sk!=='strom'")
                b0 = g.locator(".pic .tiles button.off").first.bounding_box(); g.mouse.click(b0["x"] + b0["width"] / 2, b0["y"] + b0["height"] / 2); assert g.locator("#zoom .tiles span").count() == g.evaluate("G.n**2") and g.locator("#zoom .tiles span.off").count() == g.evaluate("G.open.length")
                g.evaluate("pocBack()")
            if i == 2: assert g.locator(".cmp").count() == 0
            good = g.evaluate("G.q[G.i].id"); g.click(f"[data-a=ans][data-v={good}]")
            if i == 1:
                assert g.locator(".cmp .r").count() == 1 and g.locator(".cmp .w").count() == 1
                g.screenshot(path=str(t / f"done-{m}.png"), full_page=True)
                g.locator(".cmp .r img").first.click(); assert g.locator("#zoom").is_visible()
                for _ in range(2): g.mouse.click(200, 400)
                assert g.evaluate("Zm.s") == 3
                assert g.evaluate("pocBack()") and not g.locator("#zoom").is_visible()
            assert g.locator("text=Jak ho poznáš").count() == 1
            if i == 4:
                n = g.evaluate("S.body"); o = g.evaluate("G.opt.find(o=>o!==G.q[G.i]).id"); g.click(f"[data-a=ans][data-v={o}]")
                assert g.locator("#cmp .w").count() == 1 and g.evaluate("S.body") == n
            g.click(".dal")
        g.click("[data-a=home]")
    g.click("[data-a=duo]")
    for i in range(8):
        if i == 0:
            g.locator(".lupa").first.click(); assert g.locator("#zoom").is_visible() and not g.evaluate("W.pick")
            cap = lambda: g.locator("#zn span").inner_text()
            assert cap() == "Obrázek 1 (1/2)"  # před odpovědí žádné jméno
            g.click("[data-z='1']"); assert cap() == "Obrázek 2 (2/2)"
            g.mouse.move(100, 400); g.mouse.down(); g.mouse.move(260, 405, steps=5); g.mouse.up(); assert cap() == "Obrázek 1 (1/2)"
            g.evaluate("pocBack()"); assert not g.locator("#zoom").is_visible()
        assert g.evaluate("[...document.querySelectorAll('.duo img')].every((e,i)=>{const b=e.getBoundingClientRect();return Math.abs(b.width/b.height-by(W.o[i]).f[W.q[W.i].t].r)<.03&&b.right<=innerWidth&&b.bottom<=innerHeight})")
        ask = g.evaluate("W.ask"); g.locator(f"[data-a=duoPick]:{'not(' if i == 0 else 'is('}[data-v={ask}])").click()
        if i == 0: g.screenshot(path=str(t / "duo.png"))
        g.click(".dal")
    assert g.locator("h1", has_text="7 z 8").count(); g.click("[data-a=home]")
    g.click("[data-go=enc]"); g.click("[data-a=kam][data-v=bylina]"); g.wait_for_function("Math.abs(document.querySelector('#sk-bylina').getBoundingClientRect().top)<60"); assert g.locator(".jed").count() == len(JED); g.click("[data-v=smrk]"); g.locator(".gal").nth(1).click(); assert g.locator("#zn span").inner_text().endswith("(2/3)")
    g.click("[data-z='1']"); assert g.locator("#zn span").inner_text().endswith("(3/3)"); g.evaluate("pocBack()"); g.evaluate("pocBack()"); g.click("[data-v=zelena]"); assert g.locator(".warn").count() >= 1
    # Projít vše, těžší režim, odkrýt vše, Další nahoře
    o = b.new_page(viewport={"width": 393, "height": 851}); o.on("pageerror", lambda e: err.append(str(e))); o.goto((t / "index.html").as_uri())
    o.click("[data-a=vse][data-v='1']"); o.click("[data-go=houby]"); o.click("[data-a=hrib][data-v='0']"); assert o.evaluate("G.q.length===50&&new Set(G.q).size===50")
    o.screenshot(path=str(t / "hra14.png")); assert o.locator(".dal").count() == 0
    o.click("[data-a=vsechna]"); assert o.locator(".pic .tiles button:not(.off)").count() == 0 and o.locator("[data-a=vsechna]").count() == 0 and o.evaluate("worth()") <= 6
    def dobre():
        o.click(f"[data-a=ans][data-v={o.evaluate('G.q[G.i].id')}]")
        o.evaluate("scrollTo(0,99999)"); assert o.locator(".dal").is_visible() and o.locator(".dal").bounding_box()["y"] < 60, "Další musí být nahoře i po odrolování"
    dobre(); o.screenshot(path=str(t / "hotovo14.png")); videl = [o.evaluate("G.q[G.i].id")]
    o.reload(); assert "1 z 50" in o.locator("[data-go=houby]").inner_text()  # zavření appky hned po odpovědi
    o.click("[data-go=houby]"); o.click("[data-a=hrib][data-v='0']"); assert o.evaluate("G.q.length") == 49 and o.locator("h1").inner_text().startswith("2/50")
    for i in range(49):
        videl.append(o.evaluate("G.q[G.i].id")); dobre(); o.click(".dal")
    assert len(set(videl)) == 50 and "Napoprvé správně 50 z 50" in o.locator("main").inner_text() and o.evaluate("Object.keys(S.roz).length") == 0
    o.click("[data-a=again]"); assert o.evaluate("G.q.length") == 50; dobre(); o.click(".dal"); o.click("[data-a=znovu]"); assert o.evaluate("[G.q.length,G.od,G.i,G.score]") == [50, 0, 0, 0]
    o.click("[data-a=back]"); o.click("[data-a=back]"); o.click("[data-a=vse][data-v='']"); o.click("[data-go=houby]"); o.click("[data-a=hrib][data-v='0']"); assert o.evaluate("G.q.length") == 8; o.click("[data-a=back]")
    for b0 in (0, 200, 600):  # nikdy víc než čtyři možnosti
        o.evaluate(f"S.body={b0};S.tez=0;start('odkryj','')"); assert o.evaluate("G.opt.length") == (3 if b0 == 0 else 4)
    o.evaluate("hist=[];scr='home';draw()"); o.click("[data-a=tez][data-v='1']"); o.screenshot(path=str(t / "domu14.png"), full_page=True)
    for sk in SK + [""]:
        o.evaluate(f"start('odkryj','{sk}')")
        for i in range(8):
            assert o.evaluate("G.opt.length===4&&G.n===5&&G.open.length===1&&new Set(G.opt.map(x=>x.n)).size===4&&G.opt.includes(G.q[G.i])") and o.locator("[data-a=hint]").count() == 0
            assert o.evaluate("(d=>{const v=X.filter(x=>x.a===d.id||x.b===d.id).map(x=>x.a===d.id?x.b:x.a);return !v.length||G.opt.some(x=>v.includes(x.id))})(G.q[G.i])"), "těžší režim musí nabídnout dvojníka"
            dobre(); o.click(".dal")
    o.close()
    # Opakování chyb: spletený druh přijde zítra, pak po 3, 7 a 16 dnech a zmizí. Čas se posouvá jen v datech.
    o = b.new_page(viewport={"width": 393, "height": 851}); o.on("pageerror", lambda e: err.append(str(e))); o.goto((t / "index.html").as_uri())
    radek = o.locator("[data-a=opak]"); posun = "n=>{for(const x of Object.values(S.opak))x.d-=n*864e5;hist=[];scr='home';draw()}"
    assert radek.is_disabled()
    def kolo(dobre, m="kos"):  # odpoví na otázku; vrátí hlášku na kartě
        spravne = o.evaluate("G.q[G.i].id")
        if not dobre: o.click(f"[data-a=ans][data-v={o.evaluate('G.opt.find(x=>x!==G.q[G.i]).id')}]")
        o.click(f"[data-a=ans][data-v={spravne}]"); return o.locator(".hint").last.inner_text()
    for m, k in (("kura", "kura"), ("hlas", "hlas"), ("list", "list"), ("odkryj", None)):
        o.evaluate("S.opak={};save();hist=[];scr='home';draw()"); o.evaluate(f"start('{m}','')")
        x, kk = o.evaluate("[G.q[G.i].id,G.k]"); assert (k is None or kk == k) and "Zítra" in kolo(False)
        assert o.evaluate("[Object.keys(S.opak),S.opak[Object.keys(S.opak)[0]].k,dnes().length]") == [[x], kk, 0]
        o.reload(); assert radek.is_disabled() and o.evaluate("ceka()") == [x], "opakování musí přežít zavření appky"
        for i, dalsi in enumerate(["za 3 dny", "za 7 dnů", "za 16 dnů", "hotový"]):
            o.evaluate(posun, [1, 3, 7, 16][i]); assert radek.is_enabled(); radek.click()
            assert o.evaluate("[G.q.length,G.q[0].id,G.k]") == [1, x, kk] and o.evaluate("G.opt.length>=3"), (m, i)
            if m == "odkryj" and i == 0: o.screenshot(path=str(t / "opak.png"))
            assert dalsi in kolo(True), (m, i, dalsi); o.click(".dal"); assert o.locator("[data-a=again]").count() == 0; o.click("[data-a=home]")
        assert o.evaluate("ceka()") == [] and radek.is_disabled()
    # chyba při opakování vrátí druh na začátek, nápověda krok neposune, do běžné hry se zítřejší druh nepřimíchá přednostně jako dnešní
    o.evaluate("S.opak={buk:{d:den(0),s:2,k:'kura'}};save();opak()"); o.click("[data-a=hint]"); assert "za 7 dnů" in kolo(True) and o.evaluate("S.opak.buk.s") == 2
    o.evaluate("S.opak.buk.d=den(0);hist=[];scr='home';opak()"); kolo(False); assert o.evaluate("[S.opak.buk.s,S.opak.buk.d===den(1)]") == [0, True]
    for _ in range(20):
        o.evaluate("S.opak={buk:{d:den(0),s:0,k:'kura'},kos:{d:den(0),s:0,k:'hlas'},smrk:{d:den(1),s:0,k:'kura'}};start('kura','')")
        assert o.evaluate("G.q.length===8&&new Set(G.q).size===8&&G.q.some(d=>d.id==='buk')&&!G.q.some(d=>d.id==='kos')")
    assert o.evaluate("X.every(x=>x.t!=='celek'||by(x.a).sk!=='strom')")
    o.evaluate("S.opak={neni:{d:0,s:0,k:'kura'},kos:{d:0,s:0,k:'kura'}};hist=[];scr='home';draw()"); assert radek.is_disabled()  # zrušený druh nebo fotka nevadí
    o.evaluate("S.opak=Object.fromEntries(D.slice(0,12).map(d=>[d.id,{d:0,s:0,k:d.t[0]}]));hist=[];scr='home';draw()"); o.screenshot(path=str(t / "opak-domu.png")); radek.click()
    for i in range(8): kolo(True); o.click(".dal")
    assert o.evaluate("dnes().length") == 4; o.click("[data-a=again]"); assert o.evaluate("G.q.length") == 4; o.evaluate("S.opak={};save()"); o.close()
    # Aktualizace patří úplně dolů: na úvodní obrazovce i v nastavení, s novou verzí i bez ní.
    for n in (5, 99):
        q = b.new_page(viewport={"width": 393, "height": 780}); q.on("pageerror", lambda e: err.append(str(e)))
        q.route(re.compile("^https://"), lambda r: r.abort())  # test nesmí záviset na skutečném GitHubu
        # stav nastavit před startem: kontrola na pozadí by jinak obrazovku překreslila uprostřed měření
        q.add_init_script(f"window.StromarApp={{version:()=>9,nativeLog:()=>''}};localStorage.setItem('stromar',JSON.stringify({{updAuto:0,upd:{{n:{n},url:'x',t:Date.now()}}}}))")
        q.goto((t / "index.html").as_uri()); q.wait_for_timeout(100)
        dole = "e=>{const b=e.getBoundingClientRect().bottom;return [...document.querySelectorAll('.card,.ver,h2')].every(x=>x.getBoundingClientRect().bottom<=b+1)}"
        assert q.locator("[data-a=upd]").count() == (n > 9)
        if n > 9: assert q.locator(".card:has([data-a=upd])").evaluate(dole)
        q.screenshot(path=str(t / f"dole-{n}.png")); q.click("[data-go=set]"); assert q.locator(".card:has([data-a=upd]),.card:has([data-a=chk])").evaluate(dole)
        q.screenshot(path=str(t / f"dole-set-{n}.png")); q.close()
    # Uložená nabídka 21 je stará a mezitím vyšla 23: ruční kontrola jde i s nabídkou a Aktualizovat stáhne rovnou 23.
    for rucne in (True, False):
        q = b.new_page(viewport={"width": 393, "height": 780}); q.on("pageerror", lambda e: err.append(str(e))); dotazy = []
        q.route(re.compile("^https://"), lambda r: (dotazy.append(r.request.url), r.fulfill(json={"tag_name": "apk-23", "assets": [{"name": "stromar.apk", "browser_download_url": "https://x/apk-23/stromar.apk"}]}, headers={"Access-Control-Allow-Origin": "*"})))
        q.add_init_script("window.C=[];window.StromarApp={version:()=>19,nativeLog:()=>'',webUpdate:n=>C.push(n),installUpdate:u=>C.push(u)};localStorage.setItem('stromar',JSON.stringify({updAuto:0,upd:{n:21,url:'x',t:Date.now()-3600000}}))")
        q.goto((t / "index.html").as_uri()); q.click("[data-go=set]"); assert "nová verze 21" in q.locator("main").inner_text()
        if rucne:
            q.click("[data-a=chk]"); q.wait_for_selector("text=nová verze 23"); assert "Novější verze než 23 není" in q.locator("main").inner_text() and q.locator("[data-a=chk]").is_enabled()
            q.screenshot(path=str(t / "aktualizace.png"))
        q.click("[data-a=upd]"); q.wait_for_function("C.length"); assert q.evaluate("C") == [23] and len(dotazy) == 1 and q.locator("[data-a=chk]").is_disabled()
        q.close()
    # Dvojníci s fotkou: v detailu i po odpovědi, klepnutím se zvětší a jde mezi nimi přepínat.
    q = b.new_page(viewport={"width": 393, "height": 851}); q.on("pageerror", lambda e: err.append(str(e))); q.route(re.compile("^https://"), lambda r: r.abort())
    q.goto((t / "index.html").as_uri()); q.evaluate("det='bedla';go('det')")
    assert q.locator(".dvj img").count() == 4 and "Bedla kaštanová" in q.locator(".dvj").inner_text() and "Smrtelně jedovatá" in q.locator(".dvj").inner_text()
    q.locator(".dvj").screenshot(path=str(t / "dvojnici.png")); q.locator(".dvj img").first.click()
    assert q.locator("#zn").is_visible() and "Bedla kaštanová" in q.locator("#zn").inner_text()
    q.close()
    # Amatér ukáže jen bezpečnější houby a jejich dvojníky, ostatní skupiny nechá být.
    q = b.new_page(viewport={"width": 393, "height": 851}); q.on("pageerror", lambda e: err.append(str(e))); q.route(re.compile("^https://"), lambda r: r.abort())
    q.goto((t / "index.html").as_uri()); vsech = q.evaluate("[pool('odkryj','houba').length,pool('odkryj','strom').length]")
    q.click("[data-go=houby]"); q.screenshot(path=str(t / "urovne.png"), full_page=True); q.click("[data-a=hrib][data-v='1']"); ama = q.evaluate("pool('odkryj','houba').map(d=>d.id)")
    assert "hrib" in ama and "horcak" in ama and "bedla" not in ama and "zelena" not in ama and len(ama) < vsech[0] and q.evaluate("pool('odkryj','strom').length") == vsech[1], ama
    assert q.evaluate("G.q.concat(G.opt).every(d=>pool('odkryj','houba').includes(d))")
    q.click("[data-a=back]"); q.click("[data-a=back]"); assert q.evaluate("S.ur") == 0 and q.evaluate("pool('odkryj','houba').length") == vsech[0]  # na úvodu se úroveň hub ruší
    q.close()
    b.close()
assert not err, err
print("OK", t)
