# Stromář

Hra na poznávání české přírody pro Android (demo).

- `index.html` – appka, `druhy.json` – druhy, nápovědy a texty, `dvojnici.json` – podobné druhy a rozdíly
- `tools/fotky.py` – fotky a hlasy z Wikimedia Commons (stahují se při sestavení)
- `vyber.json` – ručně vybrané soubory z Commons (`"id-druh": "File:…"`)
- `android/` – obal a aktualizace (stejné jako v Počasáři)
- APK staví GitHub Actions, podpis je v secretu `STROMARKLIC` (`heslo:base64 klíče`)

## Verze
Jedno celé číslo všude: v appce, v „Co je nového“, v názvu vydání na GitHubu i v Androidu. Nikdy 0.14, 1.12 ani 1.0.22.
Číslo se píše jen jednou, jako první položka `CHLOG` v `index.html`. Každé vydání = o 1 víc než poslední, jinak `tools/verze.py` sestavení zastaví.
Vydání se jmenuje „Název číslo“ (třeba „Stromář 22“), značka je `apk-číslo`.
