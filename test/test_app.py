"""Průchod appkou v prohlížeči s náhradními obrázky."""
import json, pathlib, shutil, sys, tempfile
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent
t = pathlib.Path(tempfile.mkdtemp())
for f in ["index.html", "figtree.woff2", "figtree-ext.woff2"]: shutil.copy(R / f, t)
d = json.loads((R / "druhy.json").read_text(encoding="utf-8"))
assert len({x["id"] for x in d}) == len(d)
img = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='4' height='3'><rect width='4' height='3' fill='teal'/></svg>"
for x in d: x["f"] = {k: {"u": img, "a": "test", "l": "CC0"} for k in x["t"]}
(t / "fotky.js").write_text("window.DRUHY=" + json.dumps(d), encoding="utf-8")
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
            good = g.evaluate("G.q[G.i].id"); g.click(f"[data-a=ans][data-v={good}]"); g.click("[data-a=next]")
        g.click("[data-a=home]")
    g.click("[data-go=enc]"); g.click("[data-v=zelena]"); assert g.locator(".warn").count() >= 1
    b.close()
assert not err, err
print("OK", t)
