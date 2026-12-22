# Stromář

Hra na poznávání české přírody pro Android (demo).

- `index.html` – appka, `druhy.json` – druhy, nápovědy a texty, `dvojnici.json` – podobné druhy a rozdíly
- `tools/fotky.py` – fotky a hlasy z Wikimedia Commons (stahují se při sestavení)
- `vyber.json` – ručně vybrané soubory z Commons (`"id-druh": "File:…"`)
- `android/` – obal a aktualizace (stejné jako v Počasáři)
- APK staví GitHub Actions, podpis je v secretu `STROMARKLIC` (`heslo:base64 klíče`)
