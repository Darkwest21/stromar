# Stromář

Hra na poznávání české přírody pro Android (demo).

- `index.html` – appka, `druhy.json` – druhy, nápovědy a texty
- `tools/fotky.py` – fotky a hlasy z Wikimedia Commons (stahují se při sestavení)
- `android/` – obal a aktualizace (stejné jako v Počasáři)
- APK staví GitHub Actions, podpis je v secretu `KLIC` (`heslo:base64 klíče`)
