#!/usr/bin/env python3
"""A gyakorlati útmutató Colab-notebookjainak előállítása és ellenőrző futtatása.
Futtatás: python3 _keszit.py  (nbformat, nbclient szükséges). A notebookok kimenettel együtt kerülnek a tárolóba."""
import nbformat as nbf
from nbclient import NotebookClient
from pathlib import Path
import sys

REPO = "ComplexSystemsIntelligence/mi-kommunikacio"
HERE = Path(__file__).parent

LOGO = ('<a href="https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/"><img src="https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/assets/logo/pe-cimer-nevjel-fekvo-kek.png" '
        'alt="Pannon Egyetem – University of Pannonia" height="56"></a>\n\n')

def colab(nev):
    return LOGO + (f"[Megnyitás a Google Colabban](https://colab.research.google.com/github/{REPO}/blob/main/gyakorlat/notebookok/{nev}) · "
            "[A kurzus főoldala](https://complexsystemsintelligence.github.io/mi-kommunikacio/) · [Gyakorlati útmutató](https://complexsystemsintelligence.github.io/mi-kommunikacio/gyakorlat/) · *MI a kommunikációban* · © 2026 Abonyi János, Pannon Egyetem · kód: MIT, szöveg: CC BY-NC-SA 4.0")

STILUS = '''import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
import pandas as pd
PE = {"kek": "#285780", "sotet": "#1B3A57", "kiemel": "#E07B39", "zold": "#3E8E63", "piros": "#B83A3A", "lila": "#7A5C99", "szurke": "#6B7280"}
plt.rcParams.update({"figure.figsize": (7.5, 4.2), "axes.grid": True, "grid.color": "#e6e9ee", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.prop_cycle": plt.cycler(color=list(PE.values())), "axes.formatter.use_locale": False})
def hu(x, sig=3):
    """Szám magyar formátumban (tizedesvessző, normálalak)."""
    if x == 0: return "0"
    e = int(np.floor(np.log10(abs(x))))
    if -2 <= e < 5: return f"{x:.{max(0, sig-1-e)}f}".replace(".", ",")
    return f"{x/10**e:.{sig-1}f}".replace(".", ",") + f"·10^{e}"
'''

NB = {}

# ---------------------------------------------------------------------------
NB["02_szovegelemzes.ipynb"] = [
("md", r"""# Szövegelemzés két úton: kontrollált modell és promptolás

A notebook a kézikönyv 15. fejezetének (*Szövegek mint adatok*) módszereit próbálja ki a **Fényudvar Fesztivál** (kitalált eset) közösségimédia-hozzászólásain. Ugyanazt a feladatot – a hozzászólások hangulatának besorolását – három módon oldjuk meg:

1. **szótáralapú** módszerrel (átlátható, de merev),
2. **kontrollált, betanított modellel** (TF-IDF-jellemzők + logisztikus regresszió),
3. **promptolással** egy nagy nyelvi modellben, néhány mintapéldával (*few-shot*).

Egy választható cella a magyar nyelvre finomhangolt **huBERT** hangulatelemző modellt is bemutatja.

**Tanulási eredmények.** A notebook végére képes leszel (a) szövegkorpuszt jellemzőkké alakítani, (b) osztályozót betanítani és keresztvalidációval értékelni, (c) a hibákat tartalmilag értelmezni, (d) nyelvi modellnek ellenőrizhető besorolási feladatot adni, és a kapott címkéket Cohen-féle kappával összevetni a kézi kódolással.

> **Az adatokról.** A hozzászólások **kitalált, oktatási célú szintetikus adatok**: mondatsablonokból, rögzített véletlenmaggal készülnek, hogy az eredmények megismételhetők legyenek. Valódi adaton a pontosság jellemzően alacsonyabb, a hibák változatosabbak."""),
("code", None),  # STILUS
("md", r"""## 1. A korpusz előállítása

A hozzászólások egy vagy két tagmondatból állnak. A hangulatcímke (*pozitív*, *negatív*, *semleges*) a tagmondatok címkéjéből adódik, de – a valódi kézi kódoláshoz hasonlóan – a címkék kis része (4%) hibás; „…, de …” szerkezetnél – a magyar beszélt nyelv szokása szerint – a második tagmondat dönt. Néhány nehéz eset is bekerül: tagadás („nem volt rossz”) és irónia („szuper, másfél órát álltunk sorba”)."""),
("code", r'''rng = np.random.default_rng(2026)
POZ = ["csodálatos volt a fényfestés", "nagyon jól szervezett esemény volt", "imádtuk a gyerekprogramokat",
       "kedves és segítőkész volt a személyzet", "bőven megérte az árát", "gyönyörű volt esténként a belváros",
       "jövőre is biztosan jövünk", "hangulatos volt a vásár", "remek volt a koncert", "egyáltalán nem bántuk meg",
       "nem volt rossz, sőt", "a kivetítés fantasztikus lett"]
NEG = ["hosszú volt a sor a bejáratnál", "túl drága volt a jegy", "sehol nem lehetett parkolni",
       "koszosak voltak a mosdók", "fél órát késett a koncert", "zavaros volt a tájékoztatás",
       "nem működött az online jegyvásárlás", "nem volt jó a hangosítás", "kevés volt a pad és az árnyék",
       "szuper, másfél órát álltunk sorba", "csalódás volt az egész este", "rossz volt a szervezés"]
SEM = ["mikor kezdődik a szombati program", "lesz idén is különbusz", "hol lehet jegyet venni",
       "a térkép fent van a honlapon", "péntektől vasárnapig tart a fesztivál", "melyik kapun lehet bemenni",
       "kutyát be lehet vinni", "van ruhatár a helyszínen", "a program este hatkor indul"]
NYITO = ["", "", "Szerintem ", "Őszintén: ", "Tegnap ott voltunk, ", "Hát, "]

def hozzaszolas():
    r = rng.random()
    if r < 0.30:   cimke, t = "pozitív", rng.choice(POZ)
    elif r < 0.60: cimke, t = "negatív", rng.choice(NEG)
    elif r < 0.80: cimke, t = "semleges", rng.choice(SEM)
    else:  # kevert: „…, de …” – a második tagmondat dönt
        a, b = (POZ, NEG) if rng.random() < 0.5 else (NEG, POZ)
        cimke = "negatív" if b is NEG else "pozitív"
        t = f"{rng.choice(a)}, de {rng.choice(b)}"
    szoveg = (rng.choice(NYITO) + t).strip()
    kerdes = t.split()[0] in {"mikor", "lesz", "hol", "melyik", "kutyát", "van"}
    szoveg = szoveg[0].upper() + szoveg[1:] + ("?" if kerdes else rng.choice([".", "!", ""]))
    return szoveg, cimke

df = pd.DataFrame([hozzaszolas() for _ in range(800)], columns=["szoveg", "cimke"])
# a kézi kódolás sem tökéletes: a címkék 4%-a véletlenszerűen hibás (ahogy a valóságban is)
hiba = rng.random(len(df)) < 0.04
df.loc[hiba, "cimke"] = [rng.choice([c for c in ["pozitív", "negatív", "semleges"] if c != x]) for x in df.cimke[hiba]]
print(df.cimke.value_counts().to_string())
df.sample(8, random_state=1)'''),
("md", r"""## 2. Első út: szótáralapú besorolás

A szótáralapú módszer pozitív és negatív kifejezéseket számol, a „nem” szót követő szó előjelét megfordítja. Előnye, hogy minden döntése visszakövethető; hátránya, hogy nem tanul, és az iróniát nem érti."""),
("code", r'''import re
POZ_SZAVAK = {"csodálatos", "jól", "imádtuk", "kedves", "segítőkész", "megérte", "gyönyörű", "biztosan",
              "hangulatos", "remek", "fantasztikus", "szuper", "jó", "bántuk"}
NEG_SZAVAK = {"hosszú", "drága", "nem lehetett", "koszosak", "késett", "zavaros", "rossz", "kevés", "csalódás",
              "sorba", "működött"}
def szotar(szoveg):
    szavak = re.findall(r"\w+", szoveg.lower())
    pont = 0
    for i, s in enumerate(szavak):
        elojel = -1 if i > 0 and szavak[i-1] == "nem" else 1
        if s in POZ_SZAVAK: pont += elojel
        if s in NEG_SZAVAK: pont -= elojel
    return "pozitív" if pont > 0 else "negatív" if pont < 0 else "semleges"

df["szotar"] = df.szoveg.map(szotar)
print(f"Szótáralapú pontosság: {(df.szotar == df.cimke).mean():.1%}".replace(".", ","))
pd.crosstab(df.cimke, df.szotar, rownames=["valódi"], colnames=["szótár"])'''),
("md", r"""**1. feladat.** Keress három hozzászólást, amelyet a szótár rosszul sorol be! Melyik a gyakoribb hibaforrás: a hiányzó szó, a tagadás vagy a „de” szerkezet? Bővítsd a szótárt, és figyeld, hogyan változik a pontosság – és hogy közben nem rontasz-e el más eseteket."""),
("md", r"""## 3. Második út: kontrollált, betanított modell

A **TF-IDF** a szavakat és szópárokat (bigramokat) súlyozza: egy kifejezés annál fontosabb, minél gyakoribb az adott szövegben és minél ritkább a korpusz egészében. A **logisztikus regresszió** ezekből a jellemzőkből tanulja meg a címkét. A teljesítményt **ötszörös keresztvalidációval** mérjük: a modell mindig olyan szövegeken vizsgázik, amelyeket a tanuláskor nem látott."""),
("code", r'''from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix, cohen_kappa_score

modell = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                       LogisticRegression(max_iter=2000, C=5))
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
df["tfidf"] = cross_val_predict(modell, df.szoveg, df.cimke, cv=cv)
print(classification_report(df.cimke, df.tfidf, digits=3))
cimkek = ["negatív", "semleges", "pozitív"]
cm = confusion_matrix(df.cimke, df.tfidf, labels=cimkek)
fig, ax = plt.subplots(figsize=(4.6, 4))
ax.imshow(cm, cmap="Blues"); ax.grid(False)
ax.set_xticks(range(3), cimkek); ax.set_yticks(range(3), cimkek)
for i in range(3):
    for j in range(3):
        ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max()/2 else "black")
ax.set_xlabel("előrejelzett"); ax.set_ylabel("valódi"); ax.set_title("TF-IDF + logisztikus regresszió")
plt.show()'''),
("md", r"""A kontrollált modell egyik nagy előnye, hogy **belenézhetünk**: megmutatja, mely kifejezések húzzák a döntést az egyes osztályok felé. Ez a súlylista a szakmai ellenőrzés alapja – ha furcsa szavak kerülnek az élre, az adatgyűjtés vagy a címkézés hibájára gyanakodhatunk."""),
("code", r'''modell.fit(df.szoveg, df.cimke)
vek, lr = modell.named_steps["tfidfvectorizer"], modell.named_steps["logisticregression"]
nevek = np.array(vek.get_feature_names_out())
for k, osztaly in enumerate(lr.classes_):
    top = nevek[np.argsort(lr.coef_[k])[-8:][::-1]]
    print(f"{osztaly:9s}: " + ", ".join(top))
hibas = df[df.tfidf != df.cimke][["szoveg", "cimke", "tfidf"]]
print(f"\nHibás besorolások száma: {len(hibas)} / {len(df)}")
hibas.head(10)'''),
("md", r"""**2. feladat.** Nézd végig a hibás besorolásokat! Hány esetben a *címke* a hibás, nem a modell? (A szintetikus korpuszban ezt tudjuk; valódi adatnál két független kódoló kell hozzá.) Nézd meg az osztályok legerősebb kifejezéseit: miért szerepelnek köztük olyan szópárok, mint a „de rossz” vagy a „jegy de”? Mit tanult meg a modell a „de” szerkezetből – és mit nem? Valódi projektben ez a pillanat, amikor a kódolási útmutatót pontosítani kell.

**3. feladat.** Futtasd újra a modellt csak egyszavas jellemzőkkel (`ngram_range=(1, 1)`)! Miért romlik a „nem volt rossz” típusú mondatok besorolása?"""),
("md", r"""## 4. Harmadik út: promptolás mintapéldákkal

Ugyanezt a feladatot egy nagy nyelvi modell is elvégezheti betanítás nélkül, ha világos utasítást és néhány címkézett mintát kap. Az alábbi cella elkészíti a promptot 30 tesztmondattal. **Másold be** egy tetszőleges csevegőfelületre (Claude, ChatGPT, Gemini stb.), a választ pedig illeszd be a következő cella `llm_valasz` változójába.

Két szabály a megbízható eredményért: a modell **pontosan a megadott formátumban** válaszoljon (sorszám és címke), és **ne magyarázzon** – a magyarázatot külön kérjük, ha kell."""),
("code", r'''minta = pd.concat([df[df.cimke == c].sample(2, random_state=3) for c in ["pozitív", "negatív", "semleges"]])
teszt = df.drop(minta.index).sample(30, random_state=4).reset_index(drop=True)
prompt = ("Feladat: sorold be az alábbi fesztiváli hozzászólásokat hangulatuk szerint. "
          "Lehetséges címkék: pozitív, negatív, semleges. Ha a mondatban „de” után ellentétes vélemény áll, "
          "az utóbbi döntsön. Az ironikus dicséret negatív.\n\nMinták:\n")
prompt += "\n".join(f"- „{r.szoveg}” → {r.cimke}" for r in minta.itertuples())
prompt += "\n\nBesorolandó hozzászólások:\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(teszt.szoveg))
prompt += "\n\nVálaszformátum: soronként „sorszám. címke”, semmi más. Ha bizonytalan vagy, írd a címke után: (?)"
print(prompt)'''),
("code", r'''llm_valasz = """
"""  # ide illeszd be a modell válaszát

sorok = re.findall(r"(\d+)\.\s*(pozitív|negatív|semleges)", llm_valasz.lower())
if len(sorok) == len(teszt):
    teszt["llm"] = [c for _, c in sorted(sorok, key=lambda x: int(x[0]))]
    print(f"Egyezés a kézi címkével: {(teszt.llm == teszt.cimke).mean():.0%}")
    print(f"Cohen-féle kappa: {cohen_kappa_score(teszt.cimke, teszt.llm):.2f}".replace(".", ","))
    print(teszt[teszt.llm != teszt.cimke][["szoveg", "cimke", "llm"]].to_string())
else:
    print(f"Még nincs (teljes) válasz: {len(sorok)} címkét találtam a {len(teszt)}-ből. "
          "Másold be a modell válaszát, és futtasd újra a cellát.")'''),
("md", r"""**Mit érdemes megfigyelni?** Mintapéldákkal egy mai nyelvi modell az ilyen egyszerű feladaton többnyire a kontrollált modellhez hasonló egyezést ér el – betanítás nélkül. Ugyanakkor:

- a promptolt modell **nem determinisztikus**: ismételt futtatáskor eltérhet a válasz, ezért a besorolást dokumentálni (prompt, modellverzió, dátum) és mintán ellenőrizni kell;
- a betanított modell **olcsó, gyors, megismételhető és belenézhető**, adatvédelmi szempontból is egyszerűbb, mert helyben fut;
- nagy mennyiségnél, ismétlődő méréseknél (például havi sajtóvisszhang) a kontrollált modell, feltáró munkánál és kis mintánál a promptolás a kézenfekvőbb.

A kappa értelmezéséhez: 0,6 fölött jellemzően „jelentős”, 0,8 fölött „majdnem tökéletes” egyezésről beszélnek (Landis–Koch-féle hüvelykujjszabály); tartalomelemzésben Krippendorff 0,8-at tart megbízhatónak, 0,667-et a tentatív következtetések alsó határának.

**4. feladat.** Futtasd le a promptot kétszer, két különböző napon vagy két modellel! Mennyire egyezik a két futás egymással (kappa)? Mit jelent ez a kutatási jelentésben?"""),
("md", r"""## 5. Kitekintés: finomhangolt magyar nyelvmodell (huBERT)

A **huBERT** a magyar nyelvre előtanított BERT-típusú modell (Nemeskey, 2021). A Nyelvtudományi Kutatóközpont magyar tweeteken finomhangolt hangulatelemző változata (`NYTK/sentiment-hts5-hubert-hungarian`, Laki és Yang, 2023) ötfokú skálán ad címkét. A cella alapértelmezésben **nem fut** (kb. 450 MB-os letöltés); Colabban állítsd `HUBERT = True` értékre."""),
("code", r'''HUBERT = False
if HUBERT:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers", "torch"], check=True)
    from transformers import pipeline
    hb = pipeline("text-classification", model="NYTK/sentiment-hts5-hubert-hungarian", truncation=True)
    otbol = {"LABEL_0": "negatív", "LABEL_1": "negatív", "LABEL_2": "semleges", "LABEL_3": "pozitív", "LABEL_4": "pozitív"}
    teszt["hubert"] = [otbol.get(r["label"], r["label"]) for r in hb(list(teszt.szoveg))]
    print(f"huBERT egyezése a kézi címkével: {(teszt.hubert == teszt.cimke).mean():.0%}")
    print(f"Cohen-féle kappa: {cohen_kappa_score(teszt.cimke, teszt.hubert):.2f}")
else:
    print("A huBERT-cella kihagyva (HUBERT = False).")'''),
("md", r"""**5. feladat.** Ha lefuttattad a huBERT-cellát: a tweeteken tanított modell hogyan boldogul a fesztiváli hozzászólásokkal? Mely mondattípusoknál téved? Mit mond ez a **tartományváltásról** (*domain shift*)?

## Mintapromptok

- *„Az alábbi táblázatban 40 hozzászólás áll két kódoló címkéjével. Számold ki a Cohen-féle kappát, sorold fel az eltérő eseteket, és javasolj pontosítást a kódolási útmutatóhoz! A számítás lépéseit mutasd meg, hogy ellenőrizni tudjam.”*
- *„Írj Python-kódot, amely egy CSV-fájl `szoveg` oszlopát TF-IDF-fel és logisztikus regresszióval sorolja be, ötszörös keresztvalidációval értékel, és kiírja az osztályonként legerősebb kifejezéseket! Csak scikit-learnt és pandast használj, és kommentezd magyarul.”*
- *„Ellenőrizd ezt a besorolást: [hozzászólás és címke]. Ha nem értesz egyet, indokold egy mondatban; ha a mondat kétértelmű, jelöld (?)-lel, ne dönts helyettem.”*

## Ellenőrző szempontok

- A teljesítményt olyan szövegeken mérted, amelyeket a modell nem látott tanuláskor?
- A hibákat tartalmilag is megvizsgáltad, nem csak a pontosságot közölted?
- A promptolt besorolásnál rögzítetted a promptot, a modellt és a dátumot, és mintán ellenőrizted?
- Világosan jelezted, hogy az adatok szintetikusak (vagy valódi adatnál: honnan származnak, hogyan kezelted a személyes adatokat)?"""),
]

# ---------------------------------------------------------------------------
NB["03_riport_dashboard.ipynb"] = [
("md", r"""# Kampányriport és dashboard platformexportokból

A notebook a kézikönyv 16. fejezetének (*Mérés, hatás és kampányoptimalizálás*) mutatóit számolja ki a **Fényudvar Fesztivál** (kitalált eset) húszhetes kampányának platformexportjaiból, majd egyetlen, önállóan megnyitható **HTML-dashboardot** készít belőlük.

**Tanulási eredmények.** A notebook végére képes leszel (a) különböző platformok exportjait közös táblába rendezni, (b) arányszámokat helyesen képezni (összegek hányadosa, nem hányadosok átlaga), (c) szokatlan heteket kiszűrni, (d) a számokat érthető ábrákba és riportba szervezni, és (e) egy nyelvi modell által generált riportot a saját számításaiddal ellenőrizni.

> **Az adatokról.** A számok **kitalált, oktatási célú szintetikus adatok**, rögzített véletlenmaggal. A szerkezetük a valódi platformexportokat követi (elérés, megjelenés, interakció, kattintás, költés)."""),
("code", None),
("md", r"""## 1. Exportok beolvasása és egységesítése

A valóságban minden platform más oszlopnevekkel és formátumban exportál. Itt négy „exportot” állítunk elő, majd közös szerkezetre hozzuk őket. A 9. héten egy fizetett kampány indul, a 14. héten egy rosszul sikerült bejegyzés miatt kiugróan sok negatív interakció érkezik."""),
("code", r'''rng = np.random.default_rng(7)
hetek = np.arange(1, 21)
def export(csatorna, alap, novekedes, er, ctr, cpm=None):
    elérés = alap * np.exp(novekedes * hetek) * rng.lognormal(0, 0.12, hetek.size)
    if cpm: elérés[8:] *= 1.8                         # fizetett kampány a 9. héttől
    megj = elérés * rng.uniform(1.6, 2.2, hetek.size)
    inter = elérés * er * rng.lognormal(0, 0.15, hetek.size)
    katt = megj * ctr * rng.lognormal(0, 0.15, hetek.size)
    kolt = np.where(hetek >= 9, megj / 1000 * cpm, 0) if cpm else np.zeros(hetek.size)
    return pd.DataFrame({"het": hetek, "csatorna": csatorna, "eleres": elérés.round(), "megjelenes": megj.round(),
                         "interakcio": inter.round(), "kattintas": katt.round(), "koltes_ft": kolt.round(-2)})
adat = pd.concat([export("Facebook", 9000, 0.04, 0.035, 0.009, cpm=900),
                  export("Instagram", 7000, 0.06, 0.055, 0.004, cpm=1100),
                  export("TikTok", 3000, 0.11, 0.080, 0.002),
                  export("Hírlevél", 4200, 0.02, 0.020, 0.060)], ignore_index=True)
adat.loc[(adat.het == 14) & (adat.csatorna == "Instagram"), "interakcio"] = (adat.loc[(adat.het == 14) & (adat.csatorna == "Instagram"), "interakcio"] * 3.2).round()   # a „kínos” bejegyzés
adat.head()'''),
("md", r"""## 2. Mutatók – és egy gyakori hiba

Az **interakciós arány** (ER) itt interakció/elérés, az **átkattintási arány** (CTR) kattintás/megjelenés, a **kattintásonkénti költség** (CPC) költés/kattintás. Csatornaszintű összesítésnél az arányt **az összegek hányadosaként** kell képezni: a heti arányok egyszerű átlaga a kis elérésű heteket ugyanakkora súllyal veszi figyelembe, mint a nagyokat."""),
("code", r'''osszeg = adat.groupby("csatorna")[["eleres", "megjelenes", "interakcio", "kattintas", "koltes_ft"]].sum()
osszeg["ER_%"] = 100 * osszeg.interakcio / osszeg.eleres
osszeg["CTR_%"] = 100 * osszeg.kattintas / osszeg.megjelenes
osszeg["CPC_ft"] = np.where(osszeg.koltes_ft > 0, osszeg.koltes_ft / osszeg.kattintas, np.nan)
heti = adat.assign(er=adat.interakcio / adat.eleres)
osszeg["ER_heti_átlag_%"] = 100 * heti.groupby("csatorna").er.mean()
osszeg.round(2)'''),
("md", r"""**1. feladat.** Hol tér el leginkább az összegekből számolt és a heti átlagból számolt ER? Miért éppen ott?"""),
("md", r"""## 3. Szokatlan hetek kiszűrése

Egyszerű, robusztus szabály: egy hét gyanús, ha az ER-je a csatorna mediánjától több mint 3,5 **mediános abszolút eltérésnyire** (MAD) tér el. A medián és a MAD – szemben az átlaggal és a szórással – maga is ellenáll a kiugró értékeknek."""),
("code", r'''def robusztus_z(x):
    med = np.median(x); mad = np.median(np.abs(x - med)) * 1.4826
    return (x - med) / mad
heti["rz"] = heti.groupby("csatorna").er.transform(robusztus_z)
heti[heti.rz.abs() > 3.5][["het", "csatorna", "eleres", "interakcio", "er", "rz"]].round(3)'''),
("md", r"""A szűrő megtalálja a 14. heti Instagram-bejegyzést. **A szám azonban nem mondja meg, hogy jó vagy rossz hírről van szó** – ehhez a hozzászólásokat is el kell olvasni (vagy a 2. notebook módszerével be kell sorolni). Egy dashboardon ezért a kiugró értékek mellé mindig kell egy rövid szöveges értelmezés."""),
("md", r"""## 4. Ábrák"""),
("code", r'''fig, axs = plt.subplots(1, 2, figsize=(11, 4))
for cs, g in adat.groupby("csatorna"):
    axs[0].plot(g.het, g.eleres / 1000, marker="o", ms=3, label=cs)
axs[0].axvline(8.5, color=PE["szurke"], ls="--", lw=1); axs[0].text(8.7, axs[0].get_ylim()[1]*0.92, "fizetett kampány", fontsize=8, color=PE["szurke"])
axs[0].set_xlabel("hét"); axs[0].set_ylabel("elérés (ezer fő)"); axs[0].set_title("Heti elérés csatornánként"); axs[0].legend(fontsize=8)
o = osszeg.sort_values("ER_%")
axs[1].barh(o.index, o["ER_%"], color=PE["kek"])
for i, v in enumerate(o["ER_%"]): axs[1].text(v + 0.1, i, f"{v:.1f} %".replace(".", ","), va="center", fontsize=9)
axs[1].set_xlabel("interakciós arány (%)"); axs[1].set_title("Interakciós arány a teljes kampányra")
plt.tight_layout(); plt.savefig("abra_dashboard.png", dpi=130); plt.show()'''),
("md", r"""## 5. Önálló HTML-dashboard

A dashboard egyetlen fájl: a mutatók kártyákon, az ábra beágyazva, alatta rövid értelmezés. Colabban a bal oldali fájllistából letölthető, e-mailben továbbküldhető."""),
("code", r'''import base64, html
from IPython.display import HTML, display
kep = base64.b64encode(open("abra_dashboard.png", "rb").read()).decode()
def ft(x): return f"{x:,.0f}".replace(",", " ")
ossz_eleres = adat.eleres.sum(); ossz_katt = adat.kattintas.sum(); ossz_kolt = adat.koltes_ft.sum()
kartyak = [("Összes elérés", ft(ossz_eleres)), ("Összes kattintás", ft(ossz_katt)),
           ("Fizetett költés", ft(ossz_kolt) + " Ft"), ("Átlagos CPC (fizetett)", ft(ossz_kolt / osszeg.kattintas[osszeg.koltes_ft > 0].sum()) + " Ft")]
legjobb = osszeg["ER_%"].idxmax()
ertelmezes = (f"A legmagasabb interakciós arányt a(z) {legjobb} érte el ({osszeg.loc[legjobb, 'ER_%']:.1f} %). "
              "A 14. heti Instagram-kiugrást egy vitát kiváltó bejegyzés okozta: a magas szám itt nem siker, "
              "hanem kezelendő esemény. A fizetett kampány a 9. héttől közel kétszeresére emelte a Facebook és az Instagram elérését.").replace(".", ",", 1)
oldal = f"""<!DOCTYPE html><html lang="hu"><head><meta charset="utf-8"><title>Fényudvar – kampányriport</title>
<style>body{{font-family:'IBM Plex Sans',Arial,sans-serif;max-width:980px;margin:24px auto;color:#1f2937}}
h1{{color:#285780;font-family:Raleway,Arial;margin-bottom:4px}} .k{{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}}
.kartya{{flex:1;min-width:180px;border:1px solid #d6dde6;border-top:4px solid #285780;border-radius:6px;padding:12px}}
.kartya b{{display:block;font-size:24px;color:#1B3A57}} .megj{{color:#6B7280;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{border-bottom:1px solid #e5e7eb;padding:6px;text-align:right}}
th:first-child,td:first-child{{text-align:left}}</style></head><body>
<h1>Fényudvar Fesztivál – kampányriport</h1><div class="megj">1–20. hét · kitalált oktatási adatok · készült Pythonnal</div>
<div class="k">{''.join(f'<div class="kartya">{html.escape(c)}<b>{html.escape(v)}</b></div>' for c, v in kartyak)}</div>
<img src="data:image/png;base64,{kep}" style="width:100%">
<h2>Csatornák</h2>{osszeg[["eleres","kattintas","ER_%","CTR_%","CPC_ft"]].round(2).to_html(na_rep="–")}
<h2>Értelmezés</h2><p>{html.escape(ertelmezes)}</p></body></html>"""
open("fenyudvar_dashboard.html", "w", encoding="utf-8").write(oldal)
print("Elkészült: fenyudvar_dashboard.html")
display(HTML(f'<div style="border:1px solid #ccc;padding:8px">{oldal.split("<body>")[1].split("</body>")[0]}</div>'))'''),
("md", r"""## 6. Ugyanez promptolással – és az ellenőrzés

Egy nyelvi modell (például a Claude elemző funkciója, a ChatGPT adatelemzője vagy a Gemini a Google Táblázatokban) a CSV-ből néhány perc alatt hasonló riportot készít. Az alábbi cella kiírja a CSV-t és egy kipróbált promptot."""),
("code", r'''adat.to_csv("fenyudvar_export.csv", index=False)
print("""Csatoltam egy CSV-t (fenyudvar_export.csv): egy fesztivál húszhetes kampányának heti adatai csatornánként
(eleres, megjelenes, interakcio, kattintas, koltes_ft).
1. Számold ki csatornánként az interakciós arányt (interakció/elérés), az átkattintási arányt (kattintás/megjelenés)
   és a kattintásonkénti költséget – mindig az összegek hányadosaként, ne a heti arányok átlagaként.
2. Jelöld a szokatlan heteket (robusztus z > 3,5 a csatorna mediánjához képest), és írd le, mi lehet az oka.
3. Készíts egyoldalas HTML-dashboardot: mutatókártyák, heti elérés vonaldiagramon, interakciós arány oszlopdiagramon,
   csatornatábla, hárommondatos értelmezés.
4. A végén sorold fel az összes kiszámolt számot egy táblában, hogy ellenőrizni tudjam. Ne találj ki adatot,
   ami nincs a fájlban; ha valamit nem lehet kiszámolni, írd meg.""")'''),
("md", r"""**2. feladat.** Futtasd le a promptot egy általad választott eszközben! Vesd össze a kapott számokat a fenti `osszeg` táblával. Egyezik minden? Ha nem, mi az eltérés oka (például heti átlag az összegek hányadosa helyett)?

**3. feladat.** Kérd meg a modellt, hogy a dashboardot a **Pannon Egyetem arculati színeivel** (#285780, #E07B39) és akadálymentesen (WCAG 2.2: kontraszt, alternatív szöveg) készítse el! Ellenőrizd az eredményt egy kontrasztmérővel.

## Ellenőrző szempontok

- Az arányokat az összegek hányadosaként képezted?
- A kiugró értékek mellé tartalmi magyarázat került?
- A promptolt riport minden számát visszaellenőrizted a saját számításoddal?
- A dashboard érthető annak is, aki nem látta az adatokat (cím, időszak, forrás, mértékegységek)?"""),
]

# ---------------------------------------------------------------------------
NB["04_ab_teszt_elorejelzes.ipynb"] = [
("md", r"""# A/B teszt és jegyeladás-előrejelzés

A notebook a kézikönyv 16. fejezetének két kvantitatív eszközét dolgozza fel két kitalált eset adatain: kiértékeli a **Kovászház** hírlevél-tárgysorainak **A/B-tesztjét**, és bizonytalansági sávval **előrejelzi a Fényudvar Fesztivál jegyeladását**.

**Tanulási eredmények.** A notebook végére képes leszel (a) két arány különbségére konfidenciaintervallumot és próbát számolni, (b) a szükséges mintaméretet a teszt *előtt* meghatározni, (c) megmutatni, miért torzít a folyamatos „belekukucskálás”, és (d) egyszerű előrejelzést készíteni, amely a bizonytalanságot is közli.

> **Az adatokról.** Kitalált, oktatási célú adatok, rögzített véletlenmaggal."""),
("code", None),
("md", r"""## 1. Az A/B teszt kiértékelése

A Kovászház (C eset) hírlevelének két tárgysorát – a kézikönyv 16. fejezetének példája szerint – 2000–2000 véletlenszerűen kiválasztott címzett kapta. Az „A” változatot 440-en (22%), a „B”-t 520-an (26%) nyitották meg. A különbség 4 százalékpont – de mennyire biztos ez?"""),
("code", r'''nA, xA, nB, xB = 2000, 440, 2000, 520
pA, pB = xA / nA, xB / nB
d = pB - pA
se = np.sqrt(pA*(1-pA)/nA + pB*(1-pB)/nB)                 # a különbség standard hibája
ci = (d - 1.96*se, d + 1.96*se)
p_pool = (xA + xB) / (nA + nB)
z = d / np.sqrt(p_pool*(1-p_pool)*(1/nA + 1/nB))           # kétmintás z-próba
p = 2 * (1 - stats.norm.cdf(abs(z)))
print(f"A: {pA:.1%}   B: {pB:.1%}   különbség: {100*d:.1f} százalékpont".replace(".", ","))
print(f"95%-os konfidenciaintervallum: {100*ci[0]:.1f} – {100*ci[1]:.1f} százalékpont".replace(".", ","))
print(f"z = {z:.2f},  p = {p:.4f}".replace(".", ","))
print(f"Relatív javulás: {100*d/pA:.0f}%")'''),
("md", r"""**Értelmezés.** Az intervallum nem tartalmazza a nullát, és $p<0{,}01$: a „B” tárgysor nagy valószínűséggel valóban jobb. A **gyakorlati** jelentőséghez az intervallum alsó végét érdemes nézni: legrosszabb esetben is nagyjából 1,4 százalékpontos javulásra számíthatunk.

**1. feladat.** Mi lenne az eredmény, ha mindkét csoportban csak 400 címzett lett volna, ugyanezekkel az arányokkal? Számold ki!"""),
("md", r"""## 2. Mintaméret – a teszt előtt

Hány címzett kell csoportonként, ha 22%-ról 24%-ra szeretnénk egy javulást 80%-os valószínűséggel (*statisztikai erő*) kimutatni, 5%-os szignifikanciaszinten?"""),
("code", r'''def mintameret(p1, p2, alfa=0.05, ero=0.8):
    za, zb = stats.norm.ppf(1 - alfa/2), stats.norm.ppf(ero)
    pm = (p1 + p2) / 2
    return int(np.ceil((za*np.sqrt(2*pm*(1-pm)) + zb*np.sqrt(p1*(1-p1) + p2*(1-p2)))**2 / (p2 - p1)**2))
for p2 in [0.24, 0.25, 0.26, 0.28]:
    print(f"22% → {p2:.0%}: csoportonként {mintameret(0.22, p2):6d} címzett".replace(".", ","))'''),
("md", r"""A kis különbségek kimutatásához meglepően nagy minta kell. Egy 6000 fős hírlevéllistán a 2 százalékpontos javulás megbízhatóan nem mérhető – ezt jobb a teszt előtt tudni, mint utólag „nem szignifikáns” eredményt magyarázni."""),
("md", r"""## 3. Miért ne kukucskáljunk bele naponta?

Szimuláljunk 2000 olyan tesztet, ahol a két változat **valójában egyforma** (mindkettő 22%). Ha a tesztet csak a végén értékeljük, az esetek kb. 5%-ában kapunk tévesen „szignifikáns” eredményt – ez a vállalt kockázat. Ha viszont tíz közbülső ponton is megnézzük, és az első „szignifikáns” eredménynél leállunk, a téves riasztások aránya sokszorosára nő."""),
("code", r'''rng = np.random.default_rng(11)
N, lepes, ismetles = 2000, 200, 2000
vegso = korai = 0
for _ in range(ismetles):
    a = rng.random(N) < 0.22; b = rng.random(N) < 0.22
    talalt = False
    for n in range(lepes, N + 1, lepes):
        pa, pb = a[:n].mean(), b[:n].mean(); pp = (pa + pb) / 2
        zz = (pb - pa) / np.sqrt(pp*(1-pp)*2/n) if 0 < pp < 1 else 0
        if abs(zz) > 1.96: talalt = True
        if n == N and abs(zz) > 1.96: vegso += 1
    korai += talalt
print(f"Téves riasztás, csak a végén értékelve:  {vegso/ismetles:.1%}".replace(".", ","))
print(f"Téves riasztás, tízszer belenézve:       {korai/ismetles:.1%}".replace(".", ","))'''),
("md", r"""**2. feladat.** Fogalmazd meg két mondatban egy marketingvezetőnek, miért kell a teszt hosszát előre rögzíteni! (Ha valóban folyamatosan figyelni kell az eredményt, erre szekvenciális tesztelési módszerek valók – lásd Kohavi és mtsai, 2020.)"""),
("md", r"""## 4. Jegyeladás-előrejelzés bizonytalansági sávval

A fesztiválig 70 nap van hátra; az első 50 nap napi eladásai ismertek. Egyszerű modellt illesztünk: a napi eladás logaritmusa lineárisan nő az idővel, és hétvégén magasabb. A bizonytalanságot a maradékok **bootstrap** újramintavételezésével becsüljük: sokszor újrajátsszuk a jövőt a múltbeli hibák véletlen sorrendjével."""),
("code", r'''rng = np.random.default_rng(5)
napok = np.arange(70)
hetvege = ((napok % 7) >= 5).astype(float)
valodi = np.exp(3.0 + 0.035*napok + 0.35*hetvege)
eladas = rng.poisson(valodi * rng.lognormal(0, 0.18, napok.size))
ismert = 50
X = np.column_stack([np.ones(napok.size), napok, hetvege])
beta, *_ = np.linalg.lstsq(X[:ismert], np.log(eladas[:ismert] + 1), rcond=None)
maradek = np.log(eladas[:ismert] + 1) - X[:ismert] @ beta
jovo = X[ismert:] @ beta
szim = np.array([np.exp(jovo + rng.choice(maradek, jovo.size)) - 1 for _ in range(3000)])
ossz_szim = eladas[:ismert].sum() + szim.sum(axis=1)
also, kozep, felso = np.percentile(ossz_szim, [5, 50, 95])
print(f"Eddig eladott jegy: {eladas[:ismert].sum():,}".replace(",", " "))
print(f"Várható összesen:   {kozep:,.0f}  (90%-os sáv: {also:,.0f} – {felso:,.0f})".replace(",", " "))
fig, ax = plt.subplots()
ax.bar(napok[:ismert], eladas[:ismert], color=PE["kek"], label="tényleges napi eladás")
ax.plot(napok[ismert:], np.median(szim, axis=0), color=PE["kiemel"], lw=2, label="előrejelzés (medián)")
ax.fill_between(napok[ismert:], *np.percentile(szim, [5, 95], axis=0), color=PE["kiemel"], alpha=0.25, label="90%-os sáv")
ax.set_xlabel("nap a jegyértékesítés kezdete óta"); ax.set_ylabel("eladott jegy / nap"); ax.legend(fontsize=8)
plt.show()'''),
("md", r"""**3. feladat.** A szervezők 6000 jeggyel számolnak. Mekkora a valószínűsége, hogy ezt elérik? (Segítség: `(ossz_szim >= 6000).mean()`.) Hogyan fogalmaznád meg ezt egy sajtóközleményben – és egy belső vezetői összefoglalóban?

**4. feladat.** A modell nem tud a 60. napra tervezett influenszerkampányról. Hogyan építenéd be? Milyen adat kellene hozzá?

## Mintapromptok

- *„A/B tesztet futtattam: A változat 2000-ből 440, B változat 2000-ből 520 megnyitás. Számold ki a különbség 95%-os konfidenciaintervallumát és a kétmintás z-próba p-értékét, mutasd meg a képleteket, és írd le két mondatban, mit jelent ez egy nem statisztikus vezetőnek!”*
- *„Írj Python-függvényt, amely két arány összehasonlításához kiszámolja a szükséges mintaméretet adott szignifikanciaszint és statisztikai erő mellett! Ellenőrizd egy ismert példán.”*
- *„Itt az elmúlt 50 nap jegyeladása (CSV). Készíts egyszerű, megmagyarázható előrejelzést a hátralévő 20 napra bizonytalansági sávval, és sorold fel a modell feltevéseit! Ne használj olyan módszert, amelyet nem tudsz két mondatban elmagyarázni.”*

## Ellenőrző szempontok

- A mintaméretet a teszt előtt rögzítetted?
- Az eredményt konfidenciaintervallummal, nem csak p-értékkel közölted?
- Az előrejelzés mellett ott van a bizonytalansági sáv és a feltevések listája?
- Az üzleti következtetés arányban áll a statisztikai bizonyossággal?"""),
]

# ---------------------------------------------------------------------------
NB["05_ajanlorendszer.ipynb"] = [
("md", r"""# Ajánlórendszerek és a visszacsatolási hurok

A notebook a kézikönyv 11. fejezetének (*Személyre szabás és ajánlórendszerek*) két alapmódszerét építi fel a **Fényudvar Fesztivál** (kitalált eset) 30 programjára, majd szimulációval megmutatja, hogyan szűkítheti egy ajánlórendszer saját magát – és hogyan lehet ezt ellensúlyozni.

**Tanulási eredmények.** A notebook végére képes leszel (a) tartalomalapú és együttműködésen alapuló szűrést megvalósítani, (b) ajánlórendszert visszatartott adaton értékelni, (c) a katalóguslefedettséget és a kitettség egyenlőtlenségét mérni, és (d) érvelni a sokszínűséget megőrző ajánlás mellett.

> **Az adatokról.** A programok és a felhasználói viselkedés kitalált, oktatási célú szintetikus adat."""),
("code", None),
("md", r"""## 1. A katalógus és a felhasználók

Minden program néhány címkét kap (zene, gyerek, fényfestés, gasztro, kiállítás, mozgás, éjszakai, ingyenes). A 400 szintetikus felhasználónak rejtett ízlésprofilja van; a múltbeli részvételeik ebből és a programok népszerűségéből adódnak."""),
("code", r'''rng = np.random.default_rng(3)
CIMKEK = ["zene", "gyerek", "fényfestés", "gasztro", "kiállítás", "mozgás", "éjszakai", "ingyenes"]
nI, nU = 30, 400
I = (rng.random((nI, len(CIMKEK))) < 0.28).astype(float)
I[I.sum(1) == 0, rng.integers(0, len(CIMKEK))] = 1
programok = [f"P{i+1:02d} " + "/".join(np.array(CIMKEK)[I[i] > 0][:2]) for i in range(nI)]
nepszeru = rng.lognormal(0, 0.6, nI)
izles = rng.dirichlet(np.ones(len(CIMKEK)) * 0.6, nU)
vonzas = (izles @ I.T) * nepszeru
reszvetel = (rng.random((nU, nI)) < 1 - np.exp(-1.4 * vonzas)).astype(int)
print(f"Átlagos részvétel: {reszvetel.sum(1).mean():.1f} program / fő".replace(".", ","))
pd.DataFrame(I, index=programok, columns=CIMKEK).astype(int).head(8)'''),
("md", r"""## 2. Ajánlás három módon

- **Népszerűség:** mindenkinek a legtöbbek által látogatott programokat ajánljuk.
- **Tartalomalapú szűrés:** a felhasználó eddigi programjainak címkéiből profilt képzünk, és a hozzá **koszinusz-hasonlóság** szerint legközelebb álló programokat ajánljuk.
- **Együttműködésen alapuló szűrés** (elem–elem): két program hasonló, ha nagyjából ugyanazok látogatják őket; azt ajánljuk, ami a felhasználó programjaihoz így hasonló.

Az értékeléshez minden felhasználótól elveszünk egy programot, és megnézzük, szerepel-e a top-5 ajánlásban (*hit rate@5*)."""),
("code", r'''def koszinusz(A, B):
    A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9); B = B / (np.linalg.norm(B, axis=1, keepdims=True) + 1e-9)
    return A @ B.T
teszt_elem = np.array([rng.choice(np.flatnonzero(r)) if r.sum() > 1 else -1 for r in reszvetel])
tanito = reszvetel.copy()
for u, i in enumerate(teszt_elem):
    if i >= 0: tanito[u, i] = 0

def ajanl_nepszeru(R):  return np.tile(R.sum(0).astype(float), (R.shape[0], 1))
def ajanl_tartalom(R):  return koszinusz(R @ I, I)
def ajanl_egyutt(R):
    S = koszinusz(R.T.astype(float), R.T.astype(float)); np.fill_diagonal(S, 0)
    return R @ S

def hit_rate(pont, R, k=5):
    pont = pont.astype(float).copy(); pont[R > 0] = -np.inf
    top = np.argsort(-pont, axis=1)[:, :k]
    ervenyes = teszt_elem >= 0
    return np.mean([teszt_elem[u] in top[u] for u in np.flatnonzero(ervenyes)])
for nev, f in [("népszerűség", ajanl_nepszeru), ("tartalomalapú", ajanl_tartalom), ("együttműködésen alapuló", ajanl_egyutt)]:
    print(f"{nev:25s} hit rate@5 = {hit_rate(f(tanito), tanito):.2f}".replace(".", ","))'''),
("md", r"""**1. feladat.** Melyik módszer működik egy **új programra**, amelyre még senki nem jelentkezett (hidegindítás)? És egy új felhasználóra, akiről semmit sem tudunk? Indokold a kódból!"""),
("md", r"""## 3. A visszacsatolási hurok szimulációja

A valóságban az ajánlórendszer a saját ajánlásaira adott reakciókból tanul: amit nem mutat, arra nem is kattintanak, így annak „népszerűsége” sem nő. Húsz körön át szimuláljuk ezt két változatban:

- **mohó** ajánló: mindig a legmagasabb pontszámú öt programot mutatja;
- **sokszínűségre figyelő** ajánló: négy helyet a pontszám szerint tölt ki, egyet véletlenszerűen a kevéssé mutatott programokból (felfedezés).

Két mutatót követünk: hány program jut el legalább a felhasználók 1%-ához (**katalóguslefedettség**), és mennyire egyenlőtlen a kitettség (**Gini-együttható**: 0 = mindenki egyformán, 1 = egyetlen program kap mindent)."""),
("code", r'''def gini(x):
    x = np.sort(np.asarray(x, float)); n = x.size
    return (2 * np.arange(1, n+1) - n - 1) @ x / (n * x.sum())

def szimulacio(felfedezes, korok=20, seed=0):
    r = np.random.default_rng(seed)
    kattok = tanito.sum(0).astype(float) + 1
    lefed, gin = [], []
    for _ in range(korok):
        pont = np.tile(kattok, (nU, 1)) * (1 + 0.3 * koszinusz(tanito @ I, I))
        mutat = np.zeros(nI)
        for u in range(nU):
            top = list(np.argsort(-pont[u])[:5 - felfedezes])
            if felfedezes:
                ritka = np.argsort(mutat + r.random(nI) * 0.1)
                top += [i for i in ritka if i not in top][:felfedezes]
            for i in top:
                mutat[i] += 1
                if r.random() < 1 - np.exp(-1.4 * vonzas[u, i]): kattok[i] += 1
        lefed.append((mutat >= 0.01 * nU).mean()); gin.append(gini(mutat))
    return np.array(lefed), np.array(gin)

mL, mG = szimulacio(0); fL, fG = szimulacio(1)
fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
axs[0].plot(100*mL, label="mohó", color=PE["piros"]); axs[0].plot(100*fL, label="sokszínűségre figyelő", color=PE["zold"])
axs[0].set_ylabel("katalóguslefedettség (%)"); axs[0].set_xlabel("kör"); axs[0].legend(fontsize=8); axs[0].set_ylim(0, 105)
axs[1].plot(mG, color=PE["piros"]); axs[1].plot(fG, color=PE["zold"]); axs[1].set_ylabel("a kitettség Gini-együtthatója"); axs[1].set_xlabel("kör")
plt.tight_layout(); plt.show()
print(f"Utolsó kör – mohó: lefedettség {100*mL[-1]:.0f}%, Gini {mG[-1]:.2f};  sokszínű: lefedettség {100*fL[-1]:.0f}%, Gini {fG[-1]:.2f}".replace("0.", "0,"))'''),
("md", r"""**Értelmezés.** A mohó ajánló a katalógus nagy részét soha nem mutatja meg, a kitettség egy szűk körre koncentrálódik – miközben a rejtett ízlésprofilok szerint sokan érdeklődnének a háttérbe szorult programok iránt is. Egyetlen felfedező hely jelentősen bővíti a lefedettséget. Ez a jelenség a szűrőbuborék-vita (Pariser, 2011) és a népszerűségi torzítás irodalmának egyszerű, de tanulságos modellje; a valós platformokon a hatás nagysága vitatott (vö. Bakshy és mtsai, 2015).

**2. feladat.** Növeld a felfedező helyek számát kettőre, és vesd össze a felhasználók összes kattintását a két változatban! Van-e ára a sokszínűségnek? Hogyan érvelnél egy kulturális intézmény (vagy egyetem) esetében a sokszínűség mellett?

**3. feladat.** Az AI Act és a digitális szolgáltatásokról szóló rendelet (DSA) átláthatósági elvárásai szerint az ajánlórendszer fő szempontjait a felhasználónak is meg kell tudni érteni. Írj háromsoros, közérthető tájékoztatót a Fényudvar honlapjára arról, miért éppen ezeket a programokat látja a látogató!

## Mintapromptok

- *„Magyarázd el egy kommunikációs szakembernek a tartalomalapú és az együttműködésen alapuló ajánlás különbségét egy fesztiválprogram példáján, képletek nélkül, majd sorold fel mindkettő két-két tipikus hibáját!”*
- *„Ez a Python-kód egy ajánlórendszer visszacsatolási hurkát szimulálja: [kód]. Ellenőrizd, hogy a Gini-együttható számítása helyes-e, és javasolj egy harmadik mutatót a sokszínűség mérésére! Csak olyan mutatót javasolj, amelynek forrását meg tudod nevezni.”*

## Ellenőrző szempontok

- Az ajánlót olyan adaton értékelted, amelyet tanuláskor nem használt?
- A pontosság mellett a lefedettséget és a kitettség egyenlőtlenségét is mérted?
- Meg tudod fogalmazni közérthetően, miért látja a felhasználó az adott ajánlást?"""),
]
def keszit(nev, cellak, futtat=True):
    nb = nbf.v4.new_notebook()
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}}
    cells = [nbf.v4.new_markdown_cell(colab(nev))]
    for tip, src in cellak:
        cells.append(nbf.v4.new_markdown_cell(src) if tip == "md" else nbf.v4.new_code_cell(src or STILUS))
    nb.cells = cells
    if futtat:
        NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(nb, HERE / nev)
    print("notebook:", nev)

if __name__ == "__main__":
    csak = sys.argv[1:]
    for nev, cellak in NB.items():
        if not csak or any(c in nev for c in csak):
            keszit(nev, cellak)
