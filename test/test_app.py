"""Průchod appkou v prohlížeči s náhradními obrázky."""
import json, pathlib, shutil, sys, tempfile
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent
t = pathlib.Path(tempfile.mkdtemp())
for f in ["index.html", "figtree.woff2", "figtree-ext.woff2"]: shutil.copy(R / f, t)
d = json.loads((R / "druhy.json").read_text(encoding="utf-8"))
assert len({x["id"] for x in d}) == len(d)
img = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='4' height='3'><rect width='4' height='3' fill='teal'/></svg>"
ids = {x["id"]: x for x in d}
for x in json.loads((R / "dvojnici.json").read_text(encoding="utf-8")): assert x["t"] in ids[x["a"]]["t"] and x["t"] in ids[x["b"]]["t"], x
for x in d: x["f"] = {k: {"u": img, "a": "test", "l": "CC0"} for k in x["t"]}
(t / "fotky.js").write_text("window.DRUHY=" + json.dumps(d) + ";window.DVOJ=" + (R / "dvojnici.json").read_text(encoding="utf-8"), encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 393, "height": 851}); err = []
    g.on("pageerror", lambda e: err.append(str(e)))
    g.goto((t / "index.html").as_uri()); g.screenshot(path=str(t / "home.png"))
    for m in ["odkryj", "list", "kura", "hlas"]:
        g.click(f"[data-v={m}]")
        if m == "odkryj": g.click('[data-a=start][data-v=""]')
        for i in range(8):
            if g.locator("h1", has_text="Výsledek").count(): break
            g.click("[data-a=hint]")
            if m == "odkryj" and i == 0: g.screenshot(path=str(t / "game.png"))
            if i == 1:
                bad = g.evaluate("G.opt.find(o=>o!==G.q[G.i]).id"); g.click(f"[data-a=ans][data-v={bad}]")
                assert g.locator(".cmp .one").count() == 1 and g.locator(".cmp .r").count() == 0
                g.evaluate("scrollTo(0,0)"); g.screenshot(path=str(t / f"bad-{m}.png"))
            if i == 2: assert g.locator(".cmp").count() == 0
            good = g.evaluate("G.q[G.i].id"); g.click(f"[data-a=ans][data-v={good}]")
            if i == 1:
                assert g.locator(".cmp .r").count() == 1 and g.locator(".cmp .w").count() == 1
                g.screenshot(path=str(t / f"done-{m}.png"), full_page=True)
                g.locator(".cmp .r img").click(); assert g.locator("#zoom").is_visible()
                for _ in range(2): g.mouse.click(200, 400)
                assert g.evaluate("Zm.s") == 3
                assert g.evaluate("pocBack()") and not g.locator("#zoom").is_visible()
            g.click("[data-a=next]")
        g.click("[data-a=home]")
    g.click("[data-a=duo]")
    for i in range(8):
        ask = g.evaluate("W.ask"); g.locator(f"[data-a=duoPick]:{'not(' if i == 0 else 'is('}[data-v={ask}])").click()
        if i == 0: g.screenshot(path=str(t / "duo.png"))
        g.click("[data-a=duoNext]")
    assert g.locator("h1", has_text="7 z 8").count(); g.click("[data-a=home]")
    g.click("[data-go=enc]"); g.click("[data-v=zelena]"); assert g.locator(".warn").count() >= 1
    b.close()
assert not err, err
print("OK", t)
