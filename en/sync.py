#!/usr/bin/env python3
"""Kétnyelvű kiadás: a magyar forrás és az angol fordítás összekapcsolása.

A magyar könyv az elsődleges forrás. Az `en/` mappa csak a fordítást tárolja:

  en/text/<útvonal>      teljes szövegű fordítás (.qmd, .md, .txt, nyitóoldal) – bekezdésről bekezdésre párban áll a magyarral
  en/strings/<útvonal>.json   feliratszótár {magyar részlet: angol részlet} az ábrákhoz, alkalmazásokhoz, programokhoz
  en/manifest.json       bekezdésenkénti ujjlenyomatok a legutóbbi egyeztetéskor
  en/glossary.csv        szójegyzék        en/paths.json   angol fájl- és mappanevek

Használat a tároló gyökeréből:

  python3 en/sync.py status            mi vár átvezetésre (magyar -> angol és angol -> magyar), összesítve
  python3 en/sync.py status --reszletes   ugyanez a bekezdések szövegével (ezt add oda a fordítónak vagy a Claude-nak)
  python3 en/sync.py accept <fájl>...  a felsorolt magyar fájlok fordítása egyeztetve (minden: --mind)
  python3 en/sync.py check [fájl]...   szerkezeti ellenőrzés: címkék, hivatkozások, képletek, magyarul maradt szöveg
  python3 en/sync.py lines <fájl>      soronkénti fordítás beolvasása a feliratszótárba (lásd en/README.md)
"""
import fnmatch, hashlib, json, re, subprocess, sys
from pathlib import Path

EN = Path(__file__).resolve().parent
GY = EN.parent
TEXT, STR = EN / "text", EN / "strings"
CFG = json.loads((EN / "config.json").read_text(encoding="utf-8")) if (EN / "config.json").exists() else {}
SZOVEG = (".qmd", ".md", ".txt")


def kovetett():
    r = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-co", "--exclude-standard"], cwd=GY, capture_output=True, text=True, check=True)
    return [f for f in r.stdout.splitlines() if not f.startswith("en/") and (GY / f).is_file()]


def illik(f, mintak):
    return any(fnmatch.fnmatch(f, m) for m in mintak)


def forditando():
    """(teljes szövegű, feliratszótáras) magyar forrásfájlok"""
    t, s = [], []
    for f in kovetett():
        if illik(f, CFG.get("skip", [])):
            continue
        if illik(f, CFG.get("text", [])) or f.endswith(SZOVEG):
            t.append(f)
        elif illik(f, CFG.get("strings", [])):
            s.append(f)
    return t, s


# --- bekezdések -------------------------------------------------------------
def blokkok(s):
    """Üres sorral elválasztott blokkok; a kódblokk és a YAML-fejléc egyben marad. -> [(kezdősor, szöveg)]"""
    ki, akt, kezd, kerites = [], [], 1, None
    for i, sor in enumerate(s.split("\n"), 1):
        m = re.match(r"\s*(`{3,}|~{3,})", sor)
        if kerites:
            if m and sor.strip().startswith(kerites) and set(sor.strip()) <= set(kerites[0]):
                kerites = None
        elif m:
            kerites = m.group(1)
        if not sor.strip() and not kerites:
            if akt:
                ki.append((kezd, "\n".join(akt)))
            akt = []
            continue
        if not akt:
            kezd = i
        akt.append(sor)
    if akt:
        ki.append((kezd, "\n".join(akt)))
    return ki


def uj(s):
    return hashlib.sha1(re.sub(r"\s+", " ", s.strip()).encode()).hexdigest()[:10]


def ujak(p):
    return [uj(b) for _, b in blokkok(p.read_text(encoding="utf-8"))]


# --- feliratszótár ----------------------------------------------------------
SZO = re.compile(r"\w", re.U)


def _minta(k):
    e = "(?:(?<!\\w)|(?<=\\\\n)|(?<=\\\\t))" if SZO.match(k[0]) else ""
    return e + re.escape(k) + ("(?!\\w)" if SZO.match(k[-1]) else "")


def alkalmaz(s, szotar):
    """Egy menetben, a leghosszabb részletet előnyben részesítve cserél. -> (szöveg, fel nem használt kulcsok)"""
    kulcs = sorted((k for k in szotar if k), key=len, reverse=True)
    hasznalt = set()
    if not kulcs:
        return s, []
    m = re.compile("|".join(f"({_minta(k)})" for k in kulcs))

    def cs(x):
        k = kulcs[x.lastindex - 1]
        hasznalt.add(k)
        return szotar[k]
    return m.sub(cs, s), [k for k in kulcs if k not in hasznalt]


KOZOS = json.loads((STR / "_common.json").read_text(encoding="utf-8")) if (STR / "_common.json").exists() else {}


def sajat(f):
    p = STR / (f + ".json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def szotar(f):
    """A több fájlban azonos feliratok (en/strings/_common.json: {fájlminta: {magyar: angol}}) és a fájl saját szótára."""
    d = {}
    for minta, sz in KOZOS.items():
        if fnmatch.fnmatch(f, minta):
            d.update(sz)
    d.update(sajat(f))
    return d


# --- magyarul maradt szöveg -------------------------------------------------
NEV = set(CFG.get("names", []))
EKEZET = re.compile(r"[^\W\d_]*[áéíóöőúüűÁÉÍÓÖŐÚÜŰ][^\W\d_]*")
MAGYAR = re.compile(r"\b(és|az|egy|nem|hogy|vagy|van|lesz|csak|mint|azt|ezt|amely|minden|szerint|alatt|nincs|fejezet|gyakorlat|igen|darab|hiba|adat|rendszer|kocka|nap|perc|ember|alapja|esem|jel|munka|lap|elemei)\b", re.I)
HU_BETU = set("őűŐŰ")
IDEGEN = {"é", "á"}


def maradek(s, f=""):
    """Gyanús (magyarnak látszó) sorok: [(sorszám, szavak, sor)]"""
    ki = []
    for i, sor in enumerate(s.split("\n"), 1):
        t = sor.strip()
        if t.startswith(("%", "//", "--[[", "/*")) or (t.startswith("#") and f.endswith((".py", ".sh", ".yml")) and "_nb_" not in f and "notebook" not in f):
            continue
        t = re.sub(r"https?://\S+|statusz=\"[^\"]*\"|\]\([^)]*\)|\{#[^}]*\}|@[\w:-]+|\\(?:label|ref|input|includegraphics)\{[^}]*\}|`[^`]*`|<!--.*?-->|<[^>]*(?:src|href)=[^>]*>", " ", t)
        sz = [w for w in EKEZET.findall(t) if w not in NEV and len(w) > 1]
        m = MAGYAR.findall(t)
        if sz or len(m) >= 2:
            ki.append((i, sz or m, sor.strip()))
    return ki


# --- szerkezeti összevetés --------------------------------------------------
def jegyek(b):
    j = {}
    b0 = re.sub(r"(?s)^(```+|~~~+).*", lambda m: m.group(0), b)
    j["címke"] = sorted(re.findall(r"\{#([\w:-]+)", b0))
    j["hivatkozás"] = sorted(re.findall(r"(?<![\w.])@([\w:-]*\w)", b0))
    j["kép/link"] = sorted(re.findall(r"\]\(([^)\s]+)", b0))
    j["doboz"] = [re.sub(r'\s*(title|fig-alt|data-\w+|summary)="[^"]*"', "", x).strip() for x in re.findall(r"^\s*:{3,}.*$", b0, re.M)]
    j["képletjel"] = [str(len(re.findall(r"(?<!\\)\$", b0)))]
    j["címsor"] = re.findall(r"^#{1,6}(?= )", b0, re.M)
    j["táblázatsor"] = [str(len(re.findall(r"^\s*\|", b0, re.M)))]
    if CFG.get("quiz") and False:
        pass
    return j


def ellenor(f):
    """Egy fájl fordításának ellenőrzése -> hibalista"""
    h = []
    hu = (GY / f).read_text(encoding="utf-8")
    if (TEXT / f).exists():
        en = (TEXT / f).read_text(encoding="utf-8")
        a, b = blokkok(hu), blokkok(en)
        if illik(f, CFG.get("unordered", [])):  # az angol ábécérendbe átrendezett jegyzék
            k = lambda bl: sorted(json.dumps(jegyek(x), sort_keys=True) for _, x in bl)
            if k(a) != k(b):
                h.append("az átrendezett blokkok címkéi vagy hivatkozásai eltérnek")
            a = b = []
        if len(a) != len(b):
            h.append(f"blokkszám eltér: magyar {len(a)}, angol {len(b)}")
        for (la, x), (lb, y) in zip(a, b):
            jx, jy = jegyek(x), jegyek(y)
            elt = [k for k in jx if jx[k] != jy[k]]
            if elt:
                h.append(f"HU:{la} / EN:{lb} eltérés: " + "; ".join(f"{k}: {jx[k]} <> {jy[k]}" for k in elt)[:300])
                if len(a) != len(b):
                    h.append("  (innen csúszhat el a párosítás)")
                    break
        if f.startswith("oktatas/kerdesek") and f.endswith(".txt"):
            def jel(s):
                return ["".join(z[0] if z[:2] not in ("I+", "I-") else z[:2] for z in bl.split("\n") if z and z[0] in "@ETISP+-=>~") for _, bl in blokkok(s)]
            for (la, _), p, q in zip(a, jel(hu), jel(en)):
                if p != q:
                    h.append(f"HU:{la} a kérdés sorjelei eltérnek: {p} <> {q}")
        out = en
    elif szotar(f):
        out, elavult = alkalmaz(hu, szotar(f))
        elavult = [k for k in elavult if k in sajat(f)]
        h += [f"elavult felirat (már nincs a magyar forrásban): {k[:80]!r}" for k in elavult]
    else:
        return ["nincs fordítás"] if not (f in forditando()[1] and not maradek(hu, f)) else []
    h += [f"magyarul maradt? EN:{i}: {', '.join(sz[:5])} | {sor[:110]}" for i, sz, sor in maradek(out, f)]
    return h


# --- soronkénti fordítás beolvasása ----------------------------------------
def sorok_be(p):
    """Formátum:  '### <útvonal>' majd '<sorszám>: <angol sor>' (a behúzás elhagyható); '\\n' a sorban szó szerinti marad."""
    akt, d = None, {}
    for sor in Path(p).read_text(encoding="utf-8").split("\n"):
        if sor.startswith("### "):
            akt = sor[4:].strip(); d.setdefault(akt, {})
        else:
            m = re.match(r"(\d+): ?(.*)$", sor)
            if m and akt:
                d[akt][int(m.group(1))] = m.group(2)
    hiba = 0
    for f, fs in d.items():
        hu = (GY / f).read_text(encoding="utf-8")
        hs = hu.split("\n")
        regi, _ = alkalmaz(hu, szotar(f))
        cel = regi.split("\n") if len(regi.split("\n")) == len(hs) else list(hs)
        for n, e in fs.items():
            if not 1 <= n <= len(hs):
                print(f"{f}:{n} nincs ilyen sor"); hiba += 1; continue
            beh = re.match(r"\s*", hs[n - 1]).group(0)
            cel[n - 1] = beh + e.strip() if e.strip() else ""
        kozos = {k: v for k, v in szotar(f).items() if k not in sajat(f)}
        sz = {}
        teljes = set()
        for _ in range(4):
            for n, (h, e) in enumerate(zip(hs, cel)):
                if h == e:
                    continue
                sz.setdefault(*((h.strip(), e.strip()) if n in teljes else _szukit(h, e)))
            ki, _n = alkalmaz(hu, {**kozos, **sz})
            rossz = [n for n, (x, y) in enumerate(zip(ki.split("\n"), cel)) if x != y]
            if not rossz:
                break
            for n in rossz:
                teljes.add(n)
            # a hibát okozó rövid részletek törlése: minden érintett sor teljes sorként kerül be
            if _ >= 1:
                teljes |= {n for n, (h, e) in enumerate(zip(hs, cel)) if h != e}
            sz = {}
        for n in rossz[:12]:
            print(f"{f}:{n+1} nem egyértelmű csere\n   várt: {cel[n]}\n   lett: {ki.split(chr(10))[n]}"); hiba += 1
        sz = {k: v for k, v in sz.items() if kozos.get(k) != v}
        q = STR / (f + ".json")
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(json.dumps(sz, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        m = maradek(ki, f)
        print(f"{f}: {len(sz)} felirat" + (f", {len(m)} gyanús sor" if m else ""))
        for i, w, sor in m[:15]:
            print(f"   {i}: {', '.join(w[:4])} | {sor[:120]}")
    return hiba


def _szukit(h, e):
    h, e = h.strip(), e.strip()
    a = 0
    while a < min(len(h), len(e)) and h[a] == e[a]:
        a += 1
    b = 0
    while b < min(len(h), len(e)) - a and h[-1 - b] == e[-1 - b]:
        b += 1
    sz = lambda s, i: 0 < i < len(s) and (s[i - 1].isalnum() or s[i - 1] in "_\\") and (s[i].isalnum() or s[i] == "_")
    while a and (sz(h, a) or sz(e, a) or h[a - 1:a] == "\\"):
        a -= 1
    while b and (sz(h, len(h) - b) or sz(e, len(e) - b)):
        b -= 1
    k, v = h[a:len(h) - b], e[a:len(e) - b]
    if len(k.strip()) < 4 or not v.strip() or not re.search(r"[^\W\d_]{3}", k):
        return h, e
    return k, v


# --- állapot ----------------------------------------------------------------
def man():
    p = EN / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def valtozas(regi, most):
    """A `most` listának azok az indexei, amelyek a régihez képest újak vagy módosultak; és hogy tűnt-e el blokk."""
    import difflib
    ki, torolt = [], []
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(a=regi, b=most, autojunk=False).get_opcodes():
        if op in ("replace", "insert"):
            ki += range(b1, b2)
        if op == "delete" or (op == "replace" and a2 - a1 > b2 - b1):
            torolt.append(b1)
    return ki, torolt


def allapot(reszletes=False):
    t, s = forditando()
    M = man()
    sorok, elavult = [], {}
    for f in t:
        if not (TEXT / f).exists():
            sorok.append(f"- **{f}** – még nincs angol fordítása"); elavult[f] = "új"; continue
        m = M.get(f)
        if not m:
            sorok.append(f"- **{f}** – nincs egyeztetve (`accept`)"); continue
        hb, eb = blokkok((GY / f).read_text(encoding="utf-8")), blokkok((TEXT / f).read_text(encoding="utf-8"))
        h, ht = valtozas(m["hu"], [uj(b) for _, b in hb])
        e, et = valtozas(m["en"], [uj(b) for _, b in eb])
        if h or ht:
            elavult[f] = "hu"
            sorok.append(f"- **{f}** – magyar változás, átvezetendő az angolba: {len(h)} bekezdés" + (f", {len(ht)} helyen törlés" if ht else "") + f" (sor: {', '.join(str(hb[i][0]) for i in h[:12])})")
        if e or et:
            sorok.append(f"- **{f}** – angol változás, visszavezetendő a magyarba: {len(e)} bekezdés" + (f", {len(et)} helyen törlés" if et else "") + f" (sor: {', '.join(str(eb[i][0]) for i in e[:12])})")
        if reszletes:
            for nev, lista, ez, masik in (("magyar", h, hb, eb), ("angol", e, eb, hb)):
                for i in lista:
                    sorok += [f"  - új {nev} szöveg ({ez[i][0]}. sor):", *("    > " + x for x in ez[i][1].split("\n"))]
                    if i < len(masik):
                        sorok += [f"    jelenlegi pár ({masik[i][0]}. sor):", *("    | " + x for x in masik[i][1].split("\n"))]
    for f in s:
        hu = (GY / f).read_text(encoding="utf-8")
        ki, regi = alkalmaz(hu, szotar(f))
        regi = [k for k in regi if k in sajat(f)]
        mar = maradek(ki, f)
        ismert = set(M.get(f, {}).get("ok", []))
        mar = [x for x in mar if uj(x[2]) not in ismert]
        if regi or mar:
            elavult[f] = "felirat"
            sorok.append(f"- **{f}** – feliratok: {len(mar)} fordítandó, {len(regi)} elavult")
            if reszletes:
                sorok += [f"    > {i}. sor: {sor}" for i, _, sor in mar] + [f"    elavult: {k!r}" for k in regi]
    kesz = len(t) + len(s) - len(elavult)
    return sorok, elavult, f"{kesz}/{len(t) + len(s)} forrásfájl naprakész angolul"


def elfogad(fajlok):
    M = man()
    t, s = forditando()
    for f in fajlok:
        if f in t and (TEXT / f).exists():
            M[f] = {"hu": ujak(GY / f), "en": ujak(TEXT / f)}
        elif f in s:
            ki, _ = alkalmaz((GY / f).read_text(encoding="utf-8"), szotar(f))
            ok = sorted({uj(x[2]) for x in maradek(ki, f)})
            M.pop(f, None)
            if ok:
                M[f] = {"ok": ok}
    ervenyes = set(t) | set(s)
    M = {k: v for k, v in sorted(M.items()) if k in ervenyes}
    (EN / "manifest.json").write_text("{\n" + ",\n".join(f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}" for k, v in M.items()) + "\n}\n", encoding="utf-8")


def main():
    par = sys.argv[1] if len(sys.argv) > 1 else "status"
    arg = [a for a in sys.argv[2:] if not a.startswith("--")]
    if par == "status":
        sorok, elavult, ossz = allapot("--reszletes" in sys.argv)
        print("## Magyar–angol szinkron\n\n" + ossz + "\n\n" + ("\n".join(sorok) or "Nincs átvezetendő változás."))
    elif par == "accept":
        elfogad(sum(forditando(), []) if "--mind" in sys.argv else arg)
    elif par == "check":
        n = 0
        for f in arg or sum(forditando(), []):
            for h in ellenor(f):
                print(f"{f}: {h}"); n += 1
        print(f"{n} észrevétel")
    elif par == "lines":
        sys.exit(1 if sum(sorok_be(a) for a in arg) else 0)
    elif par == "list":
        t, s = forditando()
        print("\n".join(["T " + f for f in t] + ["S " + f for f in s]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
