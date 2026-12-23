## Hogyan él együtt a magyar és az angol kiadás?

A magyar könyv az elsődleges forrás; az angol kiadás ugyanebben a tárolóban, az `en/` mappában él, és minden közös, ami nem nyelvfüggő: az ábrák geometriája, a számítások, az alkalmazások és a generátorok programja, az arculat.

| Mi | Hol | Hogyan kapcsolódik a magyarhoz |
|:--|:--|:--|
| Szövegek (fejezetek, gyakorlatok, kérdésbankok, nyitóoldal) | `en/text/<magyar útvonal>` | bekezdésenként párban; az ujjlenyomatokat az `en/manifest.json` őrzi |
| Ábrák, alkalmazások, notebookok, sablonok, diasor-generátor | nincs külön angol forrás | a magyar forrásból készülnek, a feliratszótár: `en/strings/<magyar útvonal>.json`, a közös címkéké: `en/strings/_common.json` |
| Szakkifejezések, stílus | `en/glossary.csv`, `en/GUIDE.md` | minden fordításra kötelezők |
| Angol fájl- és webcímek | `en/paths.json` | magyar név → angol név |
| Kész angol ábrák, notebookok, sablonok | `en/built/` | a forrás ujjlenyomatával; elavuláskor újrakészülnek |

### Ha a magyar szöveg változik

1. `python3 en/sync.py status --reszletes` megmutatja az új vagy módosult magyar bekezdéseket és mellettük a jelenlegi angol párjukat.
2. Írd át az angol párt az `en/text/` azonos útvonalú fájljában (a bekezdések száma és sorrendje egyezzen meg a magyaréval). Ábrafeliratnál az `en/strings/` megfelelő szótárát egészítsd ki; a leggyorsabb a soronkénti fordítás: `python3 en/sync.py lines <fájl>` (formátuma az `en/GUIDE.md`-ben).
3. `python3 en/sync.py check <fájl>` ellenőrzi a szerkezetet: címkék, hivatkozások, képletek, táblázatsorok, magyarul maradt szöveg.
4. `python3 en/sync.py accept <fájl>` rögzíti, hogy a két változat ismét egyezik.

Amíg ez nem történik meg, az angol oldal tetején automatikusan megjelenik, hogy a magyar eredeti azóta frissült.

### Ha az angol szöveg változik

Ugyanez fordítva: a `status` „angol változás, visszavezetendő a magyarba” sorokban jelzi. Ha csak nyelvi javítás történt, elég az `accept`.

### Fordítás és közzététel

`python3 en/build.py generate` elkészíti az elavult angol ábrákat, notebookokat és sablonokat; `./build.sh && python3 en/build.py site && python3 en/build.py link` a teljes kétnyelvű webhelyet. A main ágra feltöltött változásokból ezt a GitHub Actions is elvégzi, és a futás összefoglalójában kiírja a szinkron állapotát. Az angol diasorok (`python3 en/build.py slides`) a `teaching-slides` ágra kerülnek.
