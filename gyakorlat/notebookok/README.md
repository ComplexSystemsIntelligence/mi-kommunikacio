# Colab-notebookok

Az *MI a kommunikációban – gyakorlati útmutató* adattudományi műhelyének négy Python-notebookja. A „Colab” hivatkozás a Google Colabban nyitja meg a jegyzetfüzetet, ahol telepítés nélkül futtatható; a kód a Colab alapcsomagjait (NumPy, SciPy, pandas, Matplotlib, scikit-learn) használja. A notebookok lefuttatott kimenettel szerepelnek a tárolóban, így futtatás nélkül is olvashatók. Minden adat kitalált, oktatási célú szintetikus adat, rögzített véletlenmaggal.

| Notebook | Megnyitás | Műhelyoldal |
|:--|:--|:--|
| [Szövegelemzés két úton: kontrollált modell és promptolás](02_szovegelemzes.ipynb) | [Colab](https://colab.research.google.com/github/ComplexSystemsIntelligence/mi-kommunikacio/blob/main/gyakorlat/notebookok/02_szovegelemzes.ipynb) | [M2](https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/muhely/02-szovegelemzes-colab.html) |
| [Kampányriport és dashboard platformexportokból](03_riport_dashboard.ipynb) | [Colab](https://colab.research.google.com/github/ComplexSystemsIntelligence/mi-kommunikacio/blob/main/gyakorlat/notebookok/03_riport_dashboard.ipynb) | [M3](https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/muhely/03-riport-dashboard.html) |
| [A/B teszt és jegyeladás-előrejelzés](04_ab_teszt_elorejelzes.ipynb) | [Colab](https://colab.research.google.com/github/ComplexSystemsIntelligence/mi-kommunikacio/blob/main/gyakorlat/notebookok/04_ab_teszt_elorejelzes.ipynb) | [M4](https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/muhely/04-ab-teszt-elorejelzes.html) |
| [Ajánlórendszerek és a visszacsatolási hurok](05_ajanlorendszer.ipynb) | [Colab](https://colab.research.google.com/github/ComplexSystemsIntelligence/mi-kommunikacio/blob/main/gyakorlat/notebookok/05_ajanlorendszer.ipynb) | [M5](https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/muhely/05-ajanlorendszer-colab.html) |

A szövegelemző notebook egy választható cellában a magyar nyelvre finomhangolt huBERT hangulatelemző modellt is betölti (`HUBERT = True`; kb. 450 MB-os letöltés).

## Újragenerálás

A notebookokat a [`_keszit.py`](_keszit.py) állítja elő és futtatja le (`pip install -r requirements.txt`, majd `python gyakorlat/notebookok/_keszit.py` a tároló gyökeréből).
