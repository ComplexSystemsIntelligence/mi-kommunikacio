# Munkarend a tárolóban

Kétnyelvű könyv: a magyar forrás az elsődleges, az angol fordítás az `en/` mappában él (leírás: `en/README.md`, stílus: `en/GUIDE.md`, szójegyzék: `en/glossary.csv`).

- Minden magyar módosítás után futtasd: `python3 en/sync.py status --reszletes`, vezesd át a változást az angolba (`en/text/…`, illetve `en/strings/…`), majd `python3 en/sync.py check <fájl>` és `python3 en/sync.py accept <fájl>`. Egy feltöltésben menjen a kettő.
- Ha az angolt módosítod érdemben, vezesd vissza a magyarba is; pusztán nyelvi javításnál elég az `accept`.
- Az ábráknak, alkalmazásoknak, notebookoknak, sablonoknak és a diasor-generátornak nincs angol másolata: csak a magyar forrás és a feliratszótár módosítható.
- Ábra vagy notebook változása után: `python3 en/build.py assemble && python3 en/build.py generate`, és az `en/built/` is kerüljön a feltöltésbe.
- Az `_en/` és a `_site/` előállított mappa, kézzel ne szerkeszd.
