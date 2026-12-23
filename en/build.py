#!/usr/bin/env python3
"""Az angol kiadás összeállítása és fordítása.

A magyar tárolóból és az en/ mappa fordításaiból egy teljes angol munkapéldányt készít az _en/ mappába (nem verziókövetett),
majd abban ugyanazt a build.sh-t futtatja, mint a magyar kiadásnál. A program, az ábrák geometriája, a számítások és az arculat
így egyetlen közös forrásból származnak.

  python3 en/build.py assemble        az _en/ munkapéldány előállítása
  python3 en/build.py generate        ábrák, notebookok, sablonok, alkalmazások, tesztek előállítása az _en/ mappában, mentés: en/built/
  python3 en/build.py site [html]     összeállítás + fordítás, eredmény: _site/en/
  python3 en/build.py slides [n ...]  diasorok az _en/teaching/slides mappába (PPTX és PDF)
  python3 en/build.py readme          az angol kiadás GitHub-ismertetője (en/README.md) a fordítások címsoraiból
  python3 en/build.py link            a magyar és az angol oldalak összekötése a _site mappában (nyelvváltó, hreflang)
"""
import base64, fnmatch, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync
from sync import EN, GY, TEXT, CFG, alkalmaz, forditando, illik, kovetett, szotar

CEL = GY / "_en"
BUILT = EN / "built"
UT = json.loads((EN / "paths.json").read_text(encoding="utf-8"))
REPO = CFG["repo"]
SLUG = CFG["slug"]
WEB = f"https://complexsystemsintelligence.github.io/{REPO}/"
KIHAGY = ["CLAUDE.md", "kiadas/*", "kiadas.sh", ".github/*", "LICENSE*", "README.md", "CITATION.cff", ".zenodo.json", ".gitignore", "oktatas/tesztek/*", "oktatas/index.html"]
SZOVEGES = {".py", ".qmd", ".md", ".txt", ".html", ".js", ".css", ".yml", ".json", ".lua", ".sh", ".tex", ".sty", ".tikz", ".scss", ".bib", ".csv"}
_tok = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, UT), key=len, reverse=True)) + r")(?![\w-])")


def utnev(s):
    return _tok.sub(lambda m: UT[m.group(1)], s)


def ut_en(rel):
    """Magyar tárolóbeli útvonal -> angol munkapéldánybeli útvonal"""
    r = []
    for d in Path(rel).parts:
        st, dot, ext = d.partition(".")
        r.append(UT.get(st, st) + dot + ext)
    return "/".join(r)


def url_en(s):
    """A magyar kiadás webcímei -> az angol kiadás címei"""
    s = re.sub(rf"https://colab\.research\.google\.com/github/ComplexSystemsIntelligence/{REPO}/blob/main/",
               f"https://colab.research.google.com/github/ComplexSystemsIntelligence/{REPO}/blob/gh-pages/en/", s)
    s = re.sub(re.escape(WEB) + r"(?!en/)(?!index\.html\?hu)", WEB + "en/", s)
    s = re.sub(re.escape(WEB[:-1]) + r"(?=[\"'])", WEB + "en", s)
    s = re.sub(rf"(?<=[\"'/(\s{{]){REPO}(?:-kezikonyv)?(?=\.(?:pdf|epub)\b)", SLUG, s)
    s = re.sub(rf"{REPO}-gyakorlat(?=\.(?:pdf|epub)\b)", SLUG + "-practice", s)
    s = re.sub(rf"(output-file: ){REPO}(-kezikonyv)?\s*$", rf"\g<1>{SLUG}", s, flags=re.M)
    s = re.sub(rf"(output-file: ){REPO}-gyakorlat\s*$", rf"\g<1>{SLUG}-practice", s, flags=re.M)
    s = s.replace("/deed.hu", "/deed.en")
    s = s.replace(f'"rovid": "{REPO}"', f'"rovid": "{SLUG}"')
    return s


def nevcsere(s, f):
    # a forráskódra mutató GitHub-hivatkozások a közös (magyar nevű) forrásfájlokra mutatnak
    ved = []
    s = re.sub(rf"https://github\.com/ComplexSystemsIntelligence/{REPO}/(?:blob|tree|raw)/main/[^\s\"')>\]]*", lambda m: ved.append(m.group(0)) or f"\0{len(ved) - 1}\0", s)
    s = _nevcsere(s, f)
    s = re.sub("\0(\\d+)\0", lambda m: ved[int(m.group(1))], s)
    if f.endswith("/_quarto.yml"):  # a „forrás” hivatkozás az angol szövegek mappájára mutasson
        s = re.sub(r"(?m)^(\s*repo-subdir:).*$", rf"\g<1> en/text/{f.split('/')[0]}", s)
    return s


def _nevcsere(s, f):
    s = url_en(s)
    if f.endswith((".qmd", ".md", ".txt")) or f.startswith("landing/"):
        # folyó szövegben csak a hivatkozásokban, útvonalakban
        minta = r"\]\([^)\n]*\)|url\([^)\n]*\)|(?:src|href|demo|app)=\"[^\"\n]*\"|https?://[^\s\"'<>)]+|`[^`\n]*[/.][^`\n]*`|`[\w-]+`|\breferences/[\w-]+\.md|\b[\w-]+\.(?:xlsx|ipynb|docx|csv)\b|^(?:%include|\{\{<).*$"
        s = re.sub(minta, lambda m: utnev(m.group(0)), s, flags=re.M)
        for h in CFG.get("rename_words", []):  # nevek, amelyek a folyó szövegben is az angol alakjukban szerepeljenek
            s = re.sub(rf"(?<![\w-]){re.escape(h)}(?![\w-])", UT[h], s)
        return s
    if f.endswith((".bib", ".csv", ".scss", ".css")):
        return s
    return utnev(s)


def lenyomat(*adat):
    h = hashlib.sha1()
    for a in adat:
        h.update(a if isinstance(a, bytes) else a.encode())
    return h.hexdigest()[:12]


def assemble():
    if CEL.exists():
        for p in CEL.iterdir():
            if p.name not in ("_site",):
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    CEL.mkdir(exist_ok=True)
    t, s = map(set, forditando())
    _, elavult, _ = sync.allapot()
    hianyzik = []
    for f in kovetett():
        if illik(f, KIHAGY) or (illik(f, CFG.get("generated", [])) and "/src/" not in f):
            (CEL / ut_en(f)).parent.mkdir(parents=True, exist_ok=True)
            continue
        cel = CEL / ut_en(f)
        cel.parent.mkdir(parents=True, exist_ok=True)
        if Path(f).suffix not in SZOVEGES:
            shutil.copy2(GY / f, cel)
            continue
        if f in t and (TEXT / f).exists():
            x = (TEXT / f).read_text(encoding="utf-8")
            if elavult.get(f) == "hu" and f.endswith(".qmd"):
                x = re.sub(r"(?m)^(# .+)$", r"\1\n\n::: {.callout-note appearance=\"minimal\"}\nThe Hungarian original of this page has been updated since this translation was last revised.\n:::", x, count=1)
        else:
            x = (GY / f).read_text(encoding="utf-8")
            if f in t:
                hianyzik.append(f)
            x, _ = alkalmaz(x, szotar(f))
        if f == "_shared/scripts/postrender.py":  # a magyar feliratsorrend javítása az angolban nem kell
            x = '"""The English edition needs no post-render fixes."""\n'
        cel.write_text(nevcsere(x, f), encoding="utf-8")
        shutil.copymode(GY / f, cel)
    for h in hianyzik:
        print("NINCS FORDÍTÁS:", h)
    beilleszt()
    print("összeállítva:", CEL)
    return hianyzik


# --- előállított fájlok (ábrák, notebookok, sablonok) ----------------------
def abraforrasok():
    """{kész ábra útvonala kiterjesztés nélkül: a forrás ujjlenyomata}"""
    kozos = [p.read_bytes() for p in sorted((CEL / "_shared" / "tikz").rglob("*")) if p.is_file()]
    ki = {}
    for mappa in CEL.glob("*/abrak/tikz"):
        seged = [p.read_bytes() for p in sorted(mappa.glob("*")) if p.suffix != ".tex" or p.name.startswith("_")]
        for p in sorted(mappa.glob("*.tex")):
            if not p.name.startswith("_"):
                ki[(mappa.parent / "gen" / p.stem).relative_to(CEL).as_posix()] = lenyomat(*kozos, *seged, p.read_bytes())
    for mappa in CEL.glob("*/abrak/py"):
        seged = [p.read_bytes() for p in sorted(mappa.glob("_*.py"))]
        for p in sorted(mappa.glob("[!_]*.py")):
            ki[(mappa.parent / "gen" / p.stem).relative_to(CEL).as_posix()] = lenyomat(*seged, p.read_bytes())
    return ki


def beilleszt():
    """Az en/built mappában tárolt kész fájlok közül a naprakészeket átmásolja az _en munkapéldányba."""
    jegyzek = json.loads((BUILT / "index.json").read_text()) if (BUILT / "index.json").exists() else {}
    most = abraforrasok()
    for p in BUILT.rglob("*"):
        if not p.is_file() or p.name == "index.json":
            continue
        rel = p.relative_to(BUILT).as_posix()
        kulcs = rel.rsplit(".", 1)[0]
        if kulcs in most and jegyzek.get(kulcs) != most[kulcs]:
            continue  # elavult ábra: újra fordul
        cel = CEL / rel
        cel.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, cel)  # friss időbélyeg: nem elavult


def ment():
    """Az _en munkapéldány előállított fájljait az en/built mappába menti."""
    BUILT.mkdir(exist_ok=True)
    forras = {ut_en(f) for f in kovetett()}
    most = abraforrasok()
    megtart = set()
    for m in CFG.get("built", ["*/abrak/gen/*", "*.ipynb", "*.xlsx"]):
        for p in CEL.rglob("*"):
            rel = p.relative_to(CEL).as_posix()
            if p.is_file() and fnmatch.fnmatch(rel, m) and not rel.startswith("_site") and "/.quarto" not in rel:
                kulcs = rel.rsplit(".", 1)[0]
                if "/abrak/gen/" in rel and kulcs not in most and not illik(rel, CFG.get("built_extra", [])):
                    continue
                cel = BUILT / rel
                cel.parent.mkdir(parents=True, exist_ok=True)
                if not cel.exists() or cel.read_bytes() != p.read_bytes():
                    shutil.copyfile(p, cel)
                megtart.add(rel)
    for p in list(BUILT.rglob("*")):
        if p.is_file() and p.name != "index.json" and p.relative_to(BUILT).as_posix() not in megtart:
            p.unlink()
    (BUILT / "index.json").write_text(json.dumps({k: v for k, v in sorted(most.items()) if (BUILT / (k + ".svg")).exists()}, indent=0) + "\n")
    print("mentve:", len(megtart), "fájl az en/built mappába")


def futtat(parancs, **kw):
    print("+", parancs, flush=True)
    env = dict(os.environ)
    logo = CEL / "_shared" / "logo"
    env["TEXINPUTS"] = f".:{logo}:{logo / 'pdf'}:" + env.get("TEXINPUTS", "")
    subprocess.run(parancs, shell=True, check=True, cwd=CEL, env=env, **kw)


def notebookkepek():
    """A szövegben idézett notebookábrák: {kép: notebook}, a notebook első ábrája."""
    for kep, nb in CFG.get("notebook_images", {}).items():
        kepek = [o["data"]["image/png"] for c in json.loads((CEL / nb).read_text(encoding="utf-8"))["cells"] for o in c.get("outputs", []) if "image/png" in o.get("data", {})]
        (CEL / kep).parent.mkdir(parents=True, exist_ok=True)
        (CEL / kep).write_bytes(base64.b64decode("".join(kepek[0])))


def generate(lepes=None):
    for p in CFG.get("generate", []):
        if not lepes or any(x in p for x in lepes):
            futtat(p)
    notebookkepek()
    ment()


def site(fmt=""):
    if assemble() and "--reszleges" not in sys.argv:
        sys.exit("Hiányzó fordítás: a fenti fájlok nélkül az angol kiadás nem teljes (--reszleges kapcsolóval így is lefordítható).")
    for p in CFG.get("prepare", []):
        futtat(p)
    futtat("python3 teaching/generator/keszit.py teszt")
    futtat(f"bash build.sh {fmt}")
    ki = GY / "_site" / "en"
    shutil.rmtree(ki, ignore_errors=True)
    ki.parent.mkdir(exist_ok=True)
    shutil.copytree(CEL / "_site", ki)
    for m in CFG.get("publish", []):  # az angol notebookok innen töltik le a közös szkripteket
        shutil.copytree(CEL / m, ki / m, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    # órai anyagok
    (ki / "teaching").mkdir(exist_ok=True)
    shutil.copy2(CEL / "teaching" / "index.html", ki / "teaching")
    shutil.copytree(CEL / "teaching" / "quizzes", ki / "teaching" / "quizzes", dirs_exist_ok=True)
    print("kész:", ki)


def slides(nums):
    d = CEL / "teaching" / "slides"
    regi = {p.name: p.read_bytes() for p in d.glob("*.p*")} if nums else {}
    assemble()
    for p in CFG.get("prepare", []):
        futtat(p)
    d.mkdir(parents=True, exist_ok=True)
    for n, b in regi.items():
        (d / n).write_bytes(b)
    futtat("python3 teaching/generator/keszit.py diasor " + " ".join(nums))
    fajl = sorted(d.glob("*.pptx"))
    if nums:
        fajl = [f for f in fajl if f.stem[:2] in {f"{int(n):02d}" for n in nums}]
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(d), *map(str, fajl)], check=True, stdout=subprocess.DEVNULL)


# --- a két kiadás oldalainak összekötése ------------------------------------
def link():
    s = GY / "_site"
    parok = {}
    for f in kovetett():
        if f.endswith(".qmd") and f.split("/")[0] in ("kezikonyv", "gyakorlat"):
            parok[f[:-4] + ".html"] = "en/" + ut_en(f)[:-4] + ".html"
    parok["index.html"] = "en/index.html"
    parok["oktatas/index.html"] = "en/teaching/index.html"
    n = 0
    for hu, en in parok.items():
        a, b = s / hu, s / en
        if not (a.exists() and b.exists()):
            continue
        n += 1
        tiszta = lambda x: re.sub(r"(^|/)index\.html$", r"\1", x)
        hreflang = f'<link rel="alternate" hreflang="hu" href="{WEB}{tiszta(hu)}"><link rel="alternate" hreflang="en" href="{WEB}{tiszta(en)}"><link rel="alternate" hreflang="x-default" href="{WEB}{tiszta(en)}">'
        for p, masik in ((a, en), (b, hu)):
            x = p.read_text(encoding="utf-8")
            x = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]*">', "", x)
            x = x.replace("</head>", hreflang + "</head>", 1)
            # a sorozatsáv nyelvváltója közvetlenül a párjára mutasson
            nev = "English" if p is a else "Magyar"
            x = re.sub(rf'(<a\b[^>]*?href=")[^"]*("[^>]*>\s*(?:<span class="menu-text">)?\s*{nev}\s*<)', lambda m: m.group(1) + WEB + tiszta(masik) + m.group(2), x)
            p.write_text(x, encoding="utf-8")
    print("összekötött oldalpárok:", n)


# --- angol ismertető a GitHubra ---------------------------------------------
def readme():
    import yaml
    w = WEB + "en/"
    sorok = []
    ny = []
    for k, e in (("kezikonyv", "handbook"), ("gyakorlat", "practice")):
        x, _ = alkalmaz((GY / k / "_quarto.yml").read_text(encoding="utf-8"), szotar(f"{k}/_quarto.yml"))
        b = yaml.safe_load(x)["book"]
        ny.append(b)
        sorok.append(f"\n## {b['title']}\n\n{b.get('subtitle', '')}\n")

        def cim(f):
            q = TEXT / k / f
            if not q.exists():
                q = CEL / ut_en(f"{k}/{f}")  # generált oldal
            m = re.search(r"(?m)^# (.+?)\s*(\{.*\})?$", q.read_text(encoding="utf-8")) if q.exists() else None
            return m.group(1) if m else Path(f).stem
        def lista(l):
            for c in l:
                if isinstance(c, dict):
                    sorok.append(f"\n**{c['part']}**\n")
                    lista(c["chapters"])
                elif not c.endswith(("index.qmd", "irodalom.qmd")):
                    sorok.append(f"- [{cim(c)}]({w}{ut_en(k + '/' + c)[:-4]}.html)")
        lista(b["chapters"])
        if b.get("appendices"):
            sorok.append("\n**Appendices**\n")
            lista(b["appendices"])
    fej = f"""# {ny[0]['title']} – English edition

*Magyar kiadás: [a tároló ismertetője](../README.md) · <{WEB}>*

{ny[0].get('description') or ny[0]['subtitle']}

János Abonyi · University of Pannonia, Veszprém · open access, CC BY-NC-SA 4.0 (text), MIT (code)

| Read and practise | |
|:--|:--|
| Home page | <{w}> |
| {ny[0]['navbar']['left'][0]['text']} (web book) | <{w}handbook/> |
| {ny[0]['navbar']['left'][1]['text']} (web book) | <{w}practice/> |
| Slide decks and self-check quizzes | <{w}teaching/> |

PDF and EPUB versions can be downloaded from the toolbar of the web books.
"""
    veg = (EN / "MUNKAREND.md").read_text(encoding="utf-8")
    (EN / "README.md").write_text(fej + "\n".join(sorok) + "\n\n---\n\n" + veg, encoding="utf-8")
    print("en/README.md elkészült")


if __name__ == "__main__":
    par, arg = (sys.argv[1] if len(sys.argv) > 1 else ""), [a for a in sys.argv[2:] if not a.startswith("--")]
    if par == "assemble": assemble()
    elif par == "generate": generate(arg)
    elif par == "save": ment()
    elif par == "site": site(*arg[:1])
    elif par == "slides": slides(arg)
    elif par == "link": link()
    elif par == "readme": readme()
    else: print(__doc__)
