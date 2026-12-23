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
       "Imleria badia": "jedla", "Paxillus involutus": "jedovata", "Entoloma sinuatum": "smrtelna", "Armillaria ostoyae": "jedla", "Gyromitra esculenta": "jedovata", "Morchella esculenta": "jedla",
       "Phallus impudicus": "nejedla", "Sparassis crispa": "jedla", "Coprinus comatus": "jedla", "Fomes fomentarius": "nejedla", "Cortinarius orellanus": "smrtelna"}
CESKY = {"Amanita phalloides": "Muchomůrka zelená", "Amanita muscaria": "Muchomůrka červená", "Boletus edulis": "Hřib smrkový", "Tylopilus felleus": "Hřib žlučník (hořčák)",
         "Cantharellus cibarius": "Liška obecná", "Hygrophoropsis aurantiaca": "Lištička pomerančová", "Macrolepiota procera": "Bedla vysoká", "Agaricus campestris": "Pečárka polní (žampion)",
         "Suillus luteus": "Klouzek obecný", "Leccinum scabrum": "Kozák březový", "Amanita rubescens": "Muchomůrka růžovka", "Lycoperdon perlatum": "Pýchavka obecná",
         "Amanita pantherina": "Muchomůrka tygrovaná", "Rubroboletus satanas": "Hřib satan",
         "Imleria badia": "Hřib hnědý", "Paxillus involutus": "Čechratka podvinutá", "Entoloma sinuatum": "Závojenka olovová", "Armillaria ostoyae": "Václavka smrková", "Gyromitra esculenta": "Ucháč obecný", "Morchella esculenta": "Smrž obecný",
         "Phallus impudicus": "Hadovka smrdutá", "Sparassis crispa": "Kotrč kadeřavý", "Coprinus comatus": "Hnojník obecný", "Fomes fomentarius": "Troudnatec kopytovitý", "Cortinarius orellanus": "Pavučinec plyšový"}
houby = [x for x in d if x["sk"] == "houba"]
assert {x["lat"]: x["jed"][0] for x in houby} == JED and {x["lat"]: x["n"] for x in houby} == CESKY
vyb = json.loads((R / "vyber.json").read_text(encoding="utf-8"))
for x in houby:
    assert x["lat"] in vyb[x["id"] + "-celek"], x["n"]
    assert ("jedl" in x["jed"][1].lower() and "nejedl" not in x["jed"][1].lower()) == (JED[x["lat"]] == "jedla") or "Nedoporučuje" in x["jed"][1], x["n"]
ids = {x["id"]: x for x in d}
# Každý druh: známá skupina, tři nápovědy, znak ke každé fotce i hlasu a ručně vybraný soubor. Zvířata mají vysvětlené jméno.
SK = ["strom", "ker", "bylina", "houba", "zvire", "ptak", "hmyz"]
for x in d:
    assert x["sk"] in SK and len(x["h"]) == 3 and set(x["t"]) == set(x["z"]) and "celek" in x["t"], x["n"]
    assert all(f"{x['id']}-{k}" in vyb for k in x["t"]) and (x["sk"] not in ("zvire", "ptak", "hmyz") or x.get("j")) and (x["sk"] == "ptak") == ("hlas" in x["t"]), x["n"]
    assert not any(x["n"].lower().split()[0] in re.findall(r"\w+", n.lower()) for n in x["h"]), (x["n"], x["h"])
for x in json.loads((R / "dvojnici.json").read_text(encoding="utf-8")): assert x["t"] != "hlas" and x["t"] in ids[x["a"]]["t"] and x["t"] in ids[x["b"]]["t"], x
for x in d: x["f"] = {k: {"u": img + f"#{x['id']}-{k}" if k != "hlas" else "ticho.wav", "r": 1.5 if x["sk"] != "houba" else .7, "a": "test", "l": "CC0"} for k in x["t"]}
(t / "fotky.js").write_text("window.DRUHY=" + json.dumps(d) + ";window.DVOJ=" + (R / "dvojnici.json").read_text(encoding="utf-8"), encoding="utf-8")
import wave
with wave.open(str(t / "ticho.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 80000)
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 393, "height": 851}); err = []
    g.on("pageerror", lambda e: err.append(str(e)))
    g.goto((t / "index.html").as_uri()); g.screenshot(path=str(t / "home.png"))
    for sk in SK:  # každá skupina se spustí přímo z úvodu a ptá se jen na své druhy
        g.click(f"[data-a=start][data-v={sk}]"); assert g.evaluate("G.q.length===8&&G.q.every(x=>x.sk===G.sk)"), sk; g.click("[data-a=back]")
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
                g.locator(".cmp .r img").click(); assert g.locator("#zoom").is_visible()
                for _ in range(2): g.mouse.click(200, 400)
                assert g.evaluate("Zm.s") == 3
                assert g.evaluate("pocBack()") and not g.locator("#zoom").is_visible()
            assert g.locator("text=Jak ho poznáš").count() == 1
            if i == 4:
                n = g.evaluate("S.body"); o = g.evaluate("G.opt.find(o=>o!==G.q[G.i]).id"); g.click(f"[data-a=ans][data-v={o}]")
                assert g.locator("#cmp .w").count() == 1 and g.evaluate("S.body") == n
            g.click("[data-a=next]")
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
        g.click("[data-a=duoNext]")
    assert g.locator("h1", has_text="7 z 8").count(); g.click("[data-a=home]")
    g.click("[data-go=enc]"); g.click("[data-a=kam][data-v=bylina]"); g.wait_for_function("Math.abs(document.querySelector('#sk-bylina').getBoundingClientRect().top)<60"); assert g.locator(".jed").count() == len(JED); g.click("[data-v=smrk]"); g.locator(".gal").nth(1).click(); assert g.locator("#zn span").inner_text().endswith("(2/3)")
    g.click("[data-z='1']"); assert g.locator("#zn span").inner_text().endswith("(3/3)"); g.evaluate("pocBack()"); g.evaluate("pocBack()"); g.click("[data-v=zelena]"); assert g.locator(".warn").count() >= 1
    # Aktualizace patří úplně dolů: na úvodní obrazovce i v nastavení, s novou verzí i bez ní.
    for n in (5, 99):
        q = b.new_page(viewport={"width": 393, "height": 780}); q.on("pageerror", lambda e: err.append(str(e)))
        q.route("https://**", lambda r: r.abort())  # test nesmí záviset na skutečném GitHubu
        # stav nastavit před startem: kontrola na pozadí by jinak obrazovku překreslila uprostřed měření
        q.add_init_script(f"window.StromarApp={{version:()=>9,nativeLog:()=>''}};localStorage.setItem('stromar',JSON.stringify({{updAuto:0,upd:{{n:{n},url:'x',t:Date.now()}}}}))")
        q.goto((t / "index.html").as_uri()); q.wait_for_timeout(100)
        dole = "e=>{const b=e.getBoundingClientRect().bottom;return [...document.querySelectorAll('.card,.ver,h2')].every(x=>x.getBoundingClientRect().bottom<=b+1)}"
        assert q.locator("[data-a=upd]").count() == (n > 9)
        if n > 9: assert q.locator(".card:has([data-a=upd])").evaluate(dole)
        q.screenshot(path=str(t / f"dole-{n}.png")); q.click("[data-go=set]"); assert q.locator(".card:has([data-a=upd]),.card:has([data-a=chk])").evaluate(dole)
        q.screenshot(path=str(t / f"dole-set-{n}.png")); q.close()
    b.close()
assert not err, err
print("OK", t)
