"""Fejezetenkénti órai diasor (PPTX) a tankönyv Quarto-forrásából.

Használat (a tároló gyökeréből):
    python3 oktatas/generator/diasor.py                # minden fejezet
    python3 oktatas/generator/diasor.py 7 19           # csak a megadott fejezetek

A diák a Pannon Egyetem ferdevonalas sablonjának mesterére épülnek; minden elem szerkeszthető.
Az előadói jegyzet a tankönyv megfelelő szövegrészét és tanítási javaslatokat tartalmaz; az
önellenőrző kérdések megoldása csak a jegyzetben szerepel.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from . import omml
from . import abrazol
from .forras import Blokk, Konyv, blokk_szoveg, plain, runs, sentences
from . import pptxkit as _pk
from .pptxkit import (ALSO, BAL, CIMBETU, CIMBETU_FEKETE, FEHER, HALVANY, JOBB, KEK, MONO, NARANCS, NARANCS_VIL,
                      SOTET, SZURKE, TARTALOM_FENT, TORZS, VILAGOS, ZOLD, ZOLD_VIL, Bemutato, becsult_magassag,
                      cim, cimke, illeszt, jegyzet, kep, panel, panel_szoveggel, stilus_runok, szovegdoboz,
                      szetoszt, tablazat, vonal)

GYENGE_KEZDET = re.compile(r"^(Ez |Ezt |Ezek |Ezért |Itt |Ebben |Ennek |Erre |Erről |Az alábbi|A következő|Lássuk|Nézzük|"
                           r"Mint |Ahogy |Hasonlóan|Ugyanez|Most |Végül |Először |Másodszor |Harmadszor |A fenti|"
                           r"Az előző|Ehhez |Emellett |Ráadásul |Persze |Természetesen |Tegyük fel|Képzeljük)")
DOBOZNEV = {"fogalom": "Fogalom", "pelda": "Példa", "eset": "Eset", "hiba": "Gyakori buktató", "kitekintes": "Kitekintés",
            "baleset": "Baleset", "idezet": "Idézet", "megjegyzes": "Megjegyzés", "prompt": "Mintaprompt",
            "eszkoz": "Eszköz", "projekt": "Projektlépés", "elv": "Elv a gyakorlatban", "dilemma": "Dilemma"}


# ------------------------------------------------------------------ segéd

def foto_dia(bemutato, ut, cimszoveg, kredit_szoveg):
    """Teljes szélességű fotódia: a kép kitölti a dia felső részét (vágással, nem torzít),
    a bal alsó sarokban áttetsző sötét sávon a gondolat, alatta kicsiben a forrás."""
    from PIL import Image
    from pptx.util import Inches, Pt
    from pptx.oxml.ns import qn
    s = bemutato.uj()
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx == 0:
            ph._element.getparent().remove(ph._element)
    W = bemutato.prs.slide_width / 914400
    H = 6.05
    with Image.open(ut) as im:
        iw, ih = im.size
    pic = s.shapes.add_picture(str(ut), 0, 0, Inches(W), Inches(H))
    cel = W / H; arany = iw / ih
    if arany > cel:
        v = (1 - cel / arany) / 2; pic.crop_left = v; pic.crop_right = v
    else:
        v = (1 - arany / cel) / 2; pic.crop_top = v * 0.6; pic.crop_bottom = v * 1.4
    # áttetsző sáv
    sav = s.shapes.add_shape(1, Inches(0), Inches(H - 1.55), Inches(min(W, 9.6)), Inches(1.55))
    sav.fill.solid(); sav.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor.from_string(SOTET)
    sf = sav.fill._xPr.find(qn("a:solidFill"))[0]
    a = sf.makeelement(qn("a:alpha"), {"val": "78000"}); sf.append(a)
    sav.line.fill.background(); sav.shadow.inherit = False
    csik = s.shapes.add_shape(1, Inches(0), Inches(H - 1.55), Inches(0.14), Inches(1.55))
    csik.fill.solid(); csik.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor.from_string(NARANCS)
    csik.line.fill.background(); csik.shadow.inherit = False
    tb = s.shapes.add_textbox(Inches(0.45), Inches(H - 1.45), Inches(min(W, 9.6) - 0.7), Inches(1.0))
    tf = tb.text_frame; tf.word_wrap = True
    r = tf.paragraphs[0].add_run(); r.text = cimszoveg
    r.font.size = Pt(24 if len(cimszoveg) < 90 else 20); r.font.bold = True; r.font.name = CIMBETU
    r.font.color.rgb = __import__("pptx").dml.color.RGBColor.from_string(FEHER)
    tk = s.shapes.add_textbox(Inches(0.45), Inches(H - 0.42), Inches(min(W, 9.6) - 0.7), Inches(0.35))
    r2 = tk.text_frame.paragraphs[0].add_run(); r2.text = kredit_szoveg
    r2.font.size = Pt(10); r2.font.color.rgb = __import__("pptx").dml.color.RGBColor.from_string("D9E3EC")
    return s


def szak(inl, k: Konyv):
    return stilus_runok(runs(inl, k.refs, k.cites))


def par(szoveg_vagy_szak, **kw):
    sz = szoveg_vagy_szak if isinstance(szoveg_vagy_szak, list) else [(szoveg_vagy_szak, {})]
    return {"szak": sz, **kw}


def mondatokra(szk):
    """Formázott szakaszok mondatokra bontása (a stílusok megőrzésével)."""
    szoveg = "".join(t for t, _ in szk)
    ms = sentences(szoveg)
    out = []
    pos = 0
    # a mondatok határait a lapos szövegben keressük meg
    hatarok = []
    for m in ms:
        i = szoveg.find(m[:20], pos)
        if i < 0:
            i = pos
        hatarok.append(i)
        pos = i + max(1, len(m) - 5)
    hatarok.append(len(szoveg))
    for a, b in zip(hatarok, hatarok[1:]):
        darab = []
        p = 0
        for t, st in szk:
            s0, s1 = p, p + len(t)
            lo, hi = max(a, s0), min(b, s1)
            if lo < hi:
                darab.append((t[lo - s0:hi - s0], st))
            p = s1
        if darab:
            darab[0] = (darab[0][0].lstrip(), darab[0][1])
            darab[-1] = (darab[-1][0].rstrip(), darab[-1][1])
            out.append([d for d in darab if d[0]])
    out = [o for o in out if o]
    # a nagyon rövid „mondatokat” (félkövér címke, sorszám) a következőhöz fűzzük
    egyesitett = []
    i = 0
    while i < len(out):
        o = out[i]
        while len("".join(t for t, _ in o)) < 40 and i + 1 < len(out):
            i += 1
            o = o + [(" ", {})] + out[i]
        egyesitett.append(o)
        i += 1
    return egyesitett


def lapos(szk):
    return "".join(t for t, _ in szk)


def rovidit(szoveg, n):
    szoveg = re.sub(r"\s+", " ", szoveg).strip()
    if len(szoveg) <= n:
        return szoveg
    cut = szoveg[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",;:–-") + "…"


def kulcsmondatok(blokkok, k: Konyv, max_db=5):
    """Kulcsmondatok egy bekezdés-/listacsoportból felsorolásnak."""
    jeloltek = []
    for bi, b in enumerate(blokkok):
        if b.tipus == "para":
            ms = mondatokra(szak(b.adat["inl"], k))
            for mi, m in enumerate(ms):
                t = lapos(m)
                pont = 0
                if "⟨számított érték⟩" in t:
                    continue
                if any(st.get("b") for _, st in m):
                    pont += 3
                if mi == 0:
                    pont += 2
                if GYENGE_KEZDET.match(t):
                    pont -= 3
                if len(t) < 30:
                    pont -= 4
                if len(t) > 280:
                    pont -= 2
                if t.endswith(":"):
                    pont -= 3
                if re.search(r"\(\d+\.\d+\)|ábr[áa]n|táblázat", t) and mi == 0:
                    pont -= 1
                jeloltek.append((bi, mi, pont, m, 0))
        elif b.tipus in ("lista", "szamlista"):
            for ei, it in enumerate(b.adat["elemek"]):
                szk = []
                for bb in it:
                    if bb.tipus == "para":
                        szk = szak(bb.adat["inl"], k); break
                if szk:
                    ms = mondatokra(szk)
                    m0 = ms[0] if ms else szk
                    if ms and len(lapos(m0)) < 45 and len(ms) > 1:
                        m0 = m0 + [(" ", {})] + ms[1]
                    if "⟨számított érték⟩" in lapos(m0):
                        continue
                    jeloltek.append((bi, ei, 4, m0, 1))
    # bekezdésenként legfeljebb egy (félkövér fogalmat tartalmazóból kettő) mondat
    valaszt = []
    per = {}
    for bi, mi, pont, m, lst in sorted(jeloltek, key=lambda x: -x[2]):
        if pont < 0:
            continue
        lim = 6 if lst else (2 if any(st.get("b") for _, st in m) else 1)
        if per.get(bi, 0) >= lim:
            continue
        per[bi] = per.get(bi, 0) + 1
        valaszt.append((bi, mi, m, lst))
        if len(valaszt) >= max_db:
            break
    valaszt.sort(key=lambda x: (x[0], x[1]))
    return [(m, lst) for _, _, m, lst in valaszt]


def abra_kep(b: Blokk, k: Konyv, fej_fajl: Path, cache: Path):
    a = b.adat
    if a.get("kodabra"):
        lab = a["azon"]
        stem = fej_fajl.stem
        cands = sorted((k.gyoker / "_freeze").glob(f"**/{stem}/figure-html/{lab}-output-*.png"))
        return cands[0] if cands else None
    ut = a.get("kep")
    if not ut:
        return None
    src = (fej_fajl.parent / ut).resolve()
    pdf = src.with_suffix(".pdf")
    cache.mkdir(parents=True, exist_ok=True)
    if pdf.exists():
        h = hashlib.sha1((str(pdf) + str(pdf.stat().st_mtime_ns)).encode()).hexdigest()[:10]
        cel = cache / f"{pdf.stem}-{h}.png"
        if not cel.exists():
            subprocess.run(["pdftoppm", "-r", "220", "-png", "-singlefile", str(pdf), str(cel.with_suffix(""))], check=True)
        return cel
    if src.suffix.lower() in (".png", ".jpg", ".jpeg") and src.exists():
        return src
    if src.suffix.lower() == ".svg" and src.exists():
        h = hashlib.sha1((str(src) + str(src.stat().st_mtime_ns)).encode()).hexdigest()[:10]
        cel = cache / f"{src.stem}-{h}.png"
        if not cel.exists():
            subprocess.run(["rsvg-convert", "-z", "3", "-o", str(cel), str(src)], check=True)
        return cel
    return None


def qr(url: str, cache: Path) -> Path:
    import segno
    cache.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(url.encode()).hexdigest()[:12]
    p = cache / f"qr-{h}.png"
    if not p.exists():
        segno.make(url, error="m").save(str(p), scale=12, border=2, dark="#1E3F5E", light="#FFFFFF")
    return p


# ------------------------------------------------------------------ diasor


def _oszlopszelessegek(fej, sorok, w):
    nosz = max(len(r) for r in ([fej] if fej else []) + sorok)
    hossz = [6.0] * nosz
    for r in ([fej] if fej else []) + sorok:
        for j, c in enumerate(r):
            hossz[j] = max(hossz[j], min(60, sum(len(t) for t, _ in c)))
    for r in ([fej] if fej else []) + sorok:
        for j, c in enumerate(r):
            leghosszabb_szo = max((len(x) for x in "".join(t for t, _ in c).split()), default=4)
            hossz[j] = max(hossz[j], min(26, leghosszabb_szo) * 1.3)
    ossz = sum(hossz)
    return [w * h / ossz for h in hossz]


def tabla_magassag(fej, sorok, w, pt):
    """A táblázat becsült magassága hüvelykben (a pptxkit.tablazat oszlopszélességeivel)."""
    import math
    sz = _oszlopszelessegek(fej, sorok, w)
    ossz = 0.0
    for r in ([fej] if fej else []) + sorok:
        sorok_sz = 1
        for j, c in enumerate(r):
            n = sum(len(t) for t, _ in c)
            cpl = max(3.0, (sz[j] - 0.12) * 72 / (pt * 0.50))
            sorok_sz = max(sorok_sz, math.ceil(n * 1.08 / cpl) if n else 1)
        ossz += sorok_sz * pt * 1.22 / 72 + 0.08
    return ossz


def tabla_darabol(fej, sorok, w, h):
    """[(sorok, pt)]: a lehető legnagyobb betűvel egy diára, különben 14 pt-os darabokra bontva."""
    for pt in (18, 16, 14, 13):
        if len(sorok) <= 8 and tabla_magassag(fej, sorok, w, pt) <= h:
            return [(sorok, pt)]
    darabok, akt = [], []
    for r in sorok:
        if akt and (len(akt) >= 8 or tabla_magassag(fej, akt + [r], w, 14) > h):
            darabok.append(akt); akt = []
        akt.append(r)
    if akt:
        darabok.append(akt)
    out = []
    for d in darabok:
        pt = 14
        while pt > 11 and tabla_magassag(fej, d, w, pt) > h:
            pt -= 1
        out.append((d, pt))
    return out

class Diasor:
    def __init__(self, k: Konyv, sablon: Path, gyoker: Path, kerdesbank: dict | None = None):
        self.k = k
        self.cfg = k.cfg
        self.gyoker = gyoker
        self.sablon = sablon
        self.bank = kerdesbank or {}
        self.cache = gyoker / "oktatas" / ".cache"
        self.nezettippek = self._nezettippek()
        self.kartyakerdes = {}
        kj = gyoker / (self.cfg.get("alkalmazas_src") or "x") / "kartyak.json"
        if kj.exists():
            kd = json.loads(kj.read_text(encoding="utf-8"))
            for c in (kd.values() if isinstance(kd, dict) else kd):
                if c.get("demo"):
                    self.kartyakerdes.setdefault(c["demo"], c.get("kerdes", ""))

    def _nezettippek(self):
        """Az interaktív nézetek „Előbb tippelj” kérdései az alkalmazások forrásából."""
        out = {}
        src = self.cfg.get("alkalmazas_src")
        if not src:
            return out
        for f in sorted((self.gyoker / src).glob("h*.js")):
            s = f.read_text(encoding="utf-8")
            for m in re.finditer(r"\n\s+([A-Z]\d+[a-z]?)\s*:\s*\{\s*cim\s*:\s*'([^']*)'", s):
                vid, vcim = m.group(1), m.group(2)
                rest = s[m.end():m.end() + 4000]
                tm = re.search(r"tipp\s*:\s*\{\s*kerdes\s*:\s*'((?:[^'\\]|\\.)*)'", rest)
                nm = re.search(r"\n\s+[A-Z]\d+[a-z]?\s*:\s*\{\s*cim\s*:", rest)
                if tm and (not nm or tm.start() < nm.start()):
                    out[(f.stem, vid)] = (vcim, tm.group(1).replace("\\'", "'"))
                else:
                    out[(f.stem, vid)] = (vcim, "")
        return out

    # -------------------------------------------------------------- fő
    def keszit(self, i: int, cel: Path):
        k = self.k
        f = k.fejezet(i)
        self.f = f
        nn = f"{int(f.szam):02d}"
        self.nn = nn
        self.b = Bemutato(self.sablon, f"{self.cfg['konyvcim']} · {f.szam}. fejezet")
        self.kepletek = []          # (dia, latex, box, név)
        self.utolso = None
        eredeti_uj = self.b.uj
        def uj(*a, **kw):
            d = eredeti_uj(*a, **kw); self.utolso = d
            self.szak_vizualis = getattr(self, "szak_vizualis", 0) + 1
            return d
        self.b.uj = uj
        self.dia_cim(f)
        self.dia_nyito(f)
        self.dia_celok(f)
        self.dia_menet(f)
        elozo = None
        n_sz = len(f.szakaszok)
        felezo = (n_sz + 1) // 2 if n_sz >= 2 else None
        for si, sz in enumerate(f.szakaszok):
            if felezo is not None and si == felezo:
                self.dia_szunet(f, felezo)
            self.dia_szakasznyito(sz, si, elozo)
            self.szakasz_tartalom(sz)
            self.dia_ellenorzes(sz)
            elozo = sz
        self.dia_vita(f)
        self.dia_osszefoglalo(f)
        self.dia_onell(f)
        self.dia_gyakorlat(f)
        self.dia_forras(f)
        self.dia_zaro(f, i)
        self._kepletek_be()
        self.b.ment(cel)
        return len(self.b.prs.slides)

    # -------------------------------------------------------------- nyitó diák
    def dia_cim(self, f):
        s = self.b.uj("1_Címdia")
        t = s.shapes.title
        t.text_frame.text = f"{f.szam}. {f.cim}"
        for p in t.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(40 if len(f.cim) < 40 else 34)
        alc = [ph for ph in s.placeholders if ph.placeholder_format.idx == 1]
        if alc:
            tf = alc[0].text_frame
            tf.text = self.cfg["konyvcim"]
            p = tf.add_paragraph(); p.text = f.resz
            p = tf.add_paragraph(); p.text = f"{self.cfg['szerzo']} · Pannon Egyetem"
            for j, p in enumerate(tf.paragraphs):
                for r in p.runs:
                    r.font.size = Pt(22 if j == 0 else 16)
                    r.font.italic = j != 0
        jegyzet(s, f"Óra: {f.szam}. fejezet – {f.cim}\n\nA diasor a {self.cfg['konyvcim']} című nyílt tankönyv "
                   f"{f.szam}. fejezetére épül: {f.url}\n\nAz előadói jegyzetek a tankönyv megfelelő szövegrészeit, "
                   f"tanítási javaslatokat és az önellenőrző kérdések megoldását tartalmazzák. "
                   f"A fejezethez tartozó gyakorlat, interaktív alkalmazások és önellenőrző teszt a dia végén lévő "
                   f"QR-kódokkal érhető el.")

    def dia_nyito(self, f):
        k = self.k
        tort = next((b for b in f.bevezeto if b.tipus == "doboz" and b.adat["fajta"] == "tortenet"), None)
        if tort:
            self.dia_tortenet(tort, nyito=True)
            for fb in [b for b in f.bevezeto if b.tipus == "abra" and "fotok/" in str(b.adat.get("kep", ""))]:
                self.dia_abra(None, fb)
            return
        kartya = next((b for b in f.bevezeto if b.tipus == "kartya"), None)
        if kartya:
            self._kartya_dia(kartya, nyito=True)
            return
        vt = next((b for b in f.bevezeto if b.tipus == "vterkep"), None)
        if vt and vt.adat.get("kep"):
            ut = abra_kep(Blokk("abra", {"kep": vt.adat["kep"]}), k, f.fajl, self.cache / "abrak")
            if ut:
                s = self.b.uj()
                cim(s, "Hol tartunk a V-modellben?")
                kep(s, ut, (BAL, TARTALOM_FENT, JOBB - BAL, ALSO - TARTALOM_FENT))
                jegyzet(s, "V-TÉRKÉP\n\n" + blokk_szoveg(vt.adat["blokkok"], k) + "\n\nA fejezet helye a V-modellben; "
                        "érdemes minden óra elején megmutatni, hogy a hallgatók lássák a folyamat egészét.")
        # nyitó történet helyett a fejezet bevezetője és kérdései
        paras = [b for b in f.bevezeto if b.tipus == "para"]
        lista = next((b for b in f.bevezeto if b.tipus in ("lista", "szamlista")), None)
        roadmap = next((b for b in f.bevezeto if b.tipus == "doboz" and b.adat["fajta"] in ("roadmap",)), None)
        if roadmap and not paras:
            paras = [b for b in roadmap.adat["blokkok"] if b.tipus == "para"][:1]
        baleset = next((b for b in f.bevezeto if b.tipus == "doboz" and b.adat["fajta"] == "baleset"), None)
        if not paras and not lista and not baleset:
            return
        s = self.b.uj()
        cim(s, "Miről szól ez az óra?")
        if baleset:
            self._doboz_tartalom(s, baleset, (BAL, TARTALOM_FENT + 0.05, 6.6, ALSO - TARTALOM_FENT - 0.1), NARANCS_VIL, "Baleset")
        elif paras:
            ms = mondatokra(szak(paras[0].adat["inl"], k))
            szoveg = []
            for m in ms[:3]:
                szoveg += m + [(" ", {})]
            panel_szoveggel(s, (BAL, TARTALOM_FENT + 0.05, 6.6, ALSO - TARTALOM_FENT - 0.1),
                            [par(szoveg, elotte=0)], kitoltes=VILAGOS, max_pt=22, min_pt=15)
        kerdesek = []
        if lista:
            for it in lista.adat["elemek"][:5]:
                for bb in it:
                    if bb.tipus == "para":
                        kerdesek.append(par(szak(bb.adat["inl"], k), jel="•", jelszin=FEHER, elotte=8)); break
        x2 = BAL + 6.85
        if kerdesek:
            sh, pt = panel_szoveggel(s, (x2, TARTALOM_FENT + 0.05, JOBB - x2, ALSO - TARTALOM_FENT - 0.1),
                                     [par("A fejezet kérdései", meret=20, betu=CIMBETU, felkover=True, szin=FEHER, elotte=0)] + kerdesek,
                                     kitoltes=KEK, szin=FEHER, max_pt=20, min_pt=14)
        else:
            cel = next((b for b in f.bevezeto if b.tipus == "doboz" and b.adat["fajta"] == "vterkep"), None)
        jegyzet(s, "BEVEZETÉS\n\n" + blokk_szoveg([b for b in f.bevezeto if b.tipus in ("para", "lista", "szamlista")], k, mely=False))

    def dia_tortenet(self, b, nyito=False):
        """Történet-dia: nagy, olvasható elbeszélés, a tanulság külön dián, kérdéssel a teremnek."""
        k = self.k
        a = b.adat
        paras = [x for x in a["blokkok"] if x.tipus == "para"]
        if not paras:
            return
        tanulsag = paras[-1] if len(paras) >= 3 else None
        torzs = paras[:-1] if tanulsag is not None else paras
        # a történet diái: mondatonként töltjük, hogy a betű legalább 19 pontos maradjon
        y0 = TARTALOM_FENT + 0.5
        w, h = JOBB - BAL - 0.35, ALSO - y0
        egysegek = []      # (bekezdés-index, mondat)
        for pi, x in enumerate(torzs):
            for m in mondatokra(szak(x.adat["inl"], k)):
                egysegek.append((pi, m))
        diak = []
        aktualis = []
        def parokka(lst):
            ps, utolso = [], None
            for pi, m in lst:
                if pi != utolso:
                    ps.append(par(list(m), elotte=10 if ps else 0)); utolso = pi
                else:
                    ps[-1]["szak"] = ps[-1]["szak"] + [(" ", {})] + list(m)
            return ps
        for e in egysegek:
            probalt = aktualis + [e]
            if aktualis and illeszt(parokka(probalt), w - 0.2, h, 24, 19) is None:
                diak.append(aktualis); aktualis = [e]
            else:
                aktualis = probalt
        if aktualis:
            diak.append(aktualis)
        for di, lst in enumerate(diak):
            s = self.b.uj()
            cim(s, a["cim"] or "Történet")
            felirat = ("Nyitótörténet" if nyito else "Történet") + (f" · {di + 1}/{len(diak)}" if len(diak) > 1 else "")
            cimke(s, BAL, TARTALOM_FENT - 0.02, felirat, kitoltes=NARANCS)
            panel(s, (BAL, y0, 0.09, h), NARANCS, sarok=0.0)
            szovegdoboz(s, (BAL + 0.3, y0, w, h), parokka(lst), max_pt=24, min_pt=17, szin=SOTET)
            jegyzet(s, "TÖRTÉNET: " + (a["cim"] or "") + "\n\n" + blokk_szoveg(a["blokkok"], k) +
                    "\n\nTanítási javaslat: meséld el a történetet a saját szavaiddal, a dián lévő szöveg csak támasz. "
                    "Mielőtt továbblépsz, kérdezd meg a teremtől: mi romlott el, és ki mit tett volna másképp?")
        if tanulsag is None:
            return
        # 2. dia: a tanulság, kérdéssel
        s = self.b.uj()
        cim(s, "Mit tanulunk a történetből?")
        ms = mondatokra(szak(tanulsag.adat["inl"], k))
        kerdes = [m for m in ms if "".join(t for t, _ in m).rstrip().endswith("?")]
        tobbi = [m for m in ms if m not in kerdes]
        x2 = BAL + 4.3
        kerd_par = [par("Kérdés a teremnek", meret=18, betu=CIMBETU, felkover=True, szin=FEHER, elotte=0)]
        for m in (kerdes or ms[:1]):
            kerd_par.append(par(m, szin=FEHER, elotte=10))
        panel_szoveggel(s, (BAL, TARTALOM_FENT + 0.05, 4.05, ALSO - TARTALOM_FENT - 0.1), kerd_par, kitoltes=NARANCS, szin=FEHER,
                        max_pt=24, min_pt=16, fuggoleges="m")
        tp = [par(m, jel="•", elotte=12) for m in (tobbi if kerdes else ms[1:])][:5]
        if tp:
            panel_szoveggel(s, (x2, TARTALOM_FENT + 0.05, JOBB - x2, ALSO - TARTALOM_FENT - 0.1), tp, kitoltes=VILAGOS,
                            max_pt=22, min_pt=15, fuggoleges="m")
        jegyzet(s, "A TÖRTÉNET TANULSÁGA\n\n" + blokk_szoveg([tanulsag], k) +
                "\n\nTanítási javaslat: hagyj két-három percet a válaszokra, mielőtt felfeded a jobb oldali gondolatokat.")

    def dia_jogyakorlat(self, sz, b):
        k = self.k
        a = b.adat
        s = self.b.uj()
        cim(s, a["cim"] or "Nemzetközi jó gyakorlat")
        cimke(s, BAL, TARTALOM_FENT - 0.02, "Nemzetközi jó gyakorlat", kitoltes=ZOLD)
        y0 = TARTALOM_FENT + 0.5
        paras = [x for x in a["blokkok"] if x.tipus == "para"]
        ms = []
        for x in paras:
            ms += mondatokra(szak(x.adat["inl"], k))
        # bal: a gyakorlat lényege; jobb: a tanulság (utolsó mondat) kiemelve
        tanulsag = ms[-1] if ms else []
        lenyeg = ms[:-1]
        lp = [par(m, jel="•", elotte=10) for m in lenyeg]
        while lp and illeszt(lp, 7.2 - 0.44, ALSO - y0 - 0.3, 20, 14) is None and len(lp) > 2:
            lp = lp[:-1]
        if lp:
            panel_szoveggel(s, (BAL, y0, 7.4, ALSO - y0), lp, kitoltes=ZOLD_VIL, max_pt=20, min_pt=14)
        x2 = BAL + 7.65
        panel_szoveggel(s, (x2, y0, JOBB - x2, ALSO - y0),
                        [par("A tanulság", meret=18, betu=CIMBETU, felkover=True, szin=FEHER, elotte=0), par(tanulsag, szin=FEHER, elotte=10)],
                        kitoltes=ZOLD, szin=FEHER, max_pt=22, min_pt=14, fuggoleges="m")
        jegyzet(s, "NEMZETKÖZI JÓ GYAKORLAT: " + (a["cim"] or "") + "\n\n" + blokk_szoveg(a["blokkok"], k) +
                "\n\nTanítási javaslat: kérdezd meg, átvehető-e ez a gyakorlat a hallgatók saját szervezetében, és mit kellene hozzá megváltoztatni."
                + f"\n\nTankönyv: {k.urls.get(sz.azon, self.f.url)}")

    def _kartya_dia(self, kartya, nyito=False):
        k = self.k
        a = kartya.adat
        bl = a["blokkok"]
        helyzet, lenyeg, kerdes = [], [], []
        for b in bl:
            if b.tipus != "para":
                continue
            t = plain(b.adat["inl"], k.refs, k.cites)
            if t.startswith("A lényeg"):
                lenyeg = szak(b.adat["inl"], k)
            elif t.startswith("Kérdés"):
                kerdes = szak(b.adat["inl"], k)
            else:
                helyzet += szak(b.adat["inl"], k) + [(" ", {})]
        def lecsupaszit(z, elotag):
            if z and z[0][0].startswith(elotag):
                z = [(z[0][0][len(elotag):].lstrip(" .:"), z[0][1])] + z[1:]
            z = [(t, {kk: v for kk, v in st.items() if kk != "b"}) for t, st in z if t]
            if z:
                z[0] = (z[0][0].lstrip(" .:"), z[0][1])
            return [x for x in z if x[0]]
        kerdes = lecsupaszit(kerdes, "Kérdés")
        lenyeg = lecsupaszit(lenyeg, "A lényeg")
        s = self.b.uj()
        cim(s, a["cim"] or "Nyitóhelyzet")
        cimke(s, BAL, TARTALOM_FENT - 0.02, "Nyitóhelyzet" if nyito else f"Modellkártya · {a['azon']}",
              kitoltes=NARANCS if nyito else KEK)
        y0 = TARTALOM_FENT + 0.5
        panel_szoveggel(s, (BAL, y0, 7.0, ALSO - y0), [par(helyzet, elotte=0)], kitoltes=HALVANY, max_pt=22, min_pt=15)
        x2 = BAL + 7.25
        panel_szoveggel(s, (x2, y0, JOBB - x2, ALSO - y0),
                        [par("Kérdés", meret=22, betu=CIMBETU, felkover=True, szin=FEHER, elotte=0), par(kerdes, elotte=10)],
                        kitoltes=KEK, szin=FEHER, max_pt=22, min_pt=15, fuggoleges="m")
        jn = ["NYITÓHELYZET" if nyito else f"MODELLKÁRTYA ({a['azon']})",
              "Olvastasd fel vagy meséld el a helyzetet, majd kérj a hallgatóktól egyperces, egyéni választ a kérdésre, "
              "mielőtt bármit elárulnál a modellről. A válaszokat érdemes a tábla szélére felírni, és az óra végén visszatérni hozzájuk.",
              "Helyzet: " + lapos(helyzet),
              "Kérdés: " + lapos(kerdes)]
        if lenyeg:
            jn.append("A lényeg (feloldás, csak a megbeszélés után): " + lapos(lenyeg))
        if a.get("demo"):
            app, _, nez = a["demo"].partition("#")
            url = self.cfg.get("alkalmazas_web", "") + app + ".html" + (("#" + nez) if nez else "")
            jn.append("Interaktív kísérlet ehhez a kártyához: " + url)
        jegyzet(s, "\n\n".join(jn))

    def dia_celok(self, f):
        k = self.k
        cel = next((b for b in f.bevezeto if b.tipus == "doboz" and b.adat["fajta"] in ("cel", "roadmap")), None)
        if not cel:
            return
        elemek = []
        bev = ""
        for b in cel.adat["blokkok"]:
            if b.tipus in ("lista", "szamlista"):
                for it in b.adat["elemek"]:
                    for bb in it:
                        if bb.tipus == "para":
                            elemek.append(szak(bb.adat["inl"], k)); break
            elif b.tipus == "para":
                t = plain(b.adat["inl"], k.refs, k.cites)
                m = re.search(r"(képes lesz|képes leszel)\s*(.*)$", t)
                if m and not elemek and ";" in m.group(2):
                    for d in re.split(r";\s*(?:és\s+)?", m.group(2).rstrip(".")):
                        elemek.append([(d.strip(), {})])
                elif not bev:
                    bev = t
        if not elemek:
            return
        s = self.b.uj()
        cim(s, "Mit tanulunk ebben az órában?")
        parok = [par(e, jel="szam", elotte=8) for e in elemek]
        szovegdoboz(s, (BAL, TARTALOM_FENT + 0.1, JOBB - BAL, ALSO - TARTALOM_FENT - 0.1), parok, max_pt=22, min_pt=14)
        jegyzet(s, "TANULÁSI EREDMÉNYEK\n\n" + "\n".join(f"{i}. {lapos(e)}" for i, e in enumerate(elemek, 1)) +
                ("\n\n" + bev if bev else "") +
                "\n\nTanítási javaslat: az óra elején kérd meg a hallgatókat, hogy jelöljék meg, melyik eredményt tartják "
                "a saját munkájukban a leghasznosabbnak; az óra végén ugyanerre visszatérhetsz.")

    def dia_menet(self, f):
        sz = f.szakaszok
        if not sz:
            return
        s = self.b.uj()
        cim(s, "Az óra menete")
        n = len(sz)
        oszlop = 1 if n <= 5 else 2
        per = (n + oszlop - 1) // oszlop
        y0 = TARTALOM_FENT + 0.1
        mag = min(0.78, (ALSO - y0) / per - 0.1)
        szel = (JOBB - BAL - 0.3 * (oszlop - 1)) / oszlop
        pt = 20 if mag >= 0.7 and oszlop == 1 else 17 if mag >= 0.6 else 15
        for i, x in enumerate(sz):
            o, r = divmod(i, per)
            xx = BAL + o * (szel + 0.3)
            yy = y0 + r * (mag + 0.1)
            panel(s, (xx, yy, 1.05, mag), KEK, sarok=0.12)
            szovegdoboz(s, (xx, yy, 1.05, mag), [par(x.szam, betu=CIMBETU_FEKETE, szin=FEHER, igazit="k", elotte=0)],
                        pt=pt + 2, fuggoleges="m", szin=FEHER)
            panel(s, (xx + 1.12, yy, szel - 1.12, mag), VILAGOS, sarok=0.12)
            szovegdoboz(s, (xx + 1.25, yy, szel - 1.35, mag), [par(x.cim, elotte=0)], max_pt=pt, min_pt=12, fuggoleges="m")
        jegyzet(s, "AZ ÓRA MENETE\n\n" + "\n".join(f"{x.szam} {x.cim}" for x in sz) +
                "\n\nA szakaszok sorrendje a tankönyv fejezetét követi. Rövidebb órán a kitekintések és a Python-demók "
                "kihagyhatók; a nyitóhelyzetre és az önellenőrző kérdésekre szánt idő a legjobb befektetés.")

    # -------------------------------------------------------------- szünet (2 × 45 perc)
    def dia_szunet(self, f, felezo):
        s = self.b.uj("Csak cím")
        cim(s, "Szünet", meret=40, fent=1.7, mag=1.2)
        elso = f.szakaszok[:felezo]; masodik = f.szakaszok[felezo:]
        parok = [par([("Az első 45 perc: ", {"b": True}), ("; ".join(f"{x.szam} {x.cim}" for x in elso), {})], elotte=0),
                 par([("A második 45 perc: ", {"b": True}), ("; ".join(f"{x.szam} {x.cim}" for x in masodik), {})], elotte=14),
                 par("Gondolkodnivaló a szünetre: mi volt eddig a legmeglepőbb állítás, és hol használnád a saját munkádban?", szin=SZURKE, elotte=14)]
        szovegdoboz(s, (BAL, 3.0, JOBB - BAL, 2.6), parok, max_pt=20, min_pt=13)
        jegyzet(s, "SZÜNET – AZ ÓRA KÉT 45 PERCES RÉSZBŐL ÁLL\n\n"
                   "Az első rész a fejezet első felének szakaszait dolgozza fel, a második a többit, majd a vitakérdések, "
                   "az összefoglalás, az önellenőrzés és a gyakorlati feladat következik. Javasolt időbeosztás részenként: "
                   "5 perc felvezetés, 30 perc tartalom a beépített kérdésekkel, 10 perc közös feldolgozás. "
                   "A szünet után röviden idézd fel az első rész kulcsfogalmait.")

    # -------------------------------------------------------------- vitakérdések
    def dia_vita(self, f):
        k = self.k
        def kerdesek(kulcs):
            out = []
            for b in self._zaro_blokkok(kulcs):
                if b.tipus in ("szamlista", "lista"):
                    for it in b.adat["elemek"]:
                        for x in it:
                            if x.tipus == "para":
                                out.append(x); break
            return out
        vita = kerdesek("vita"); kut = kerdesek("kutatas")
        if not vita and not kut:
            return
        s = self.b.uj()
        cim(s, "Gondoljuk tovább!")
        cimke(s, BAL, TARTALOM_FENT, "Elgondolkodtató kérdések – csoportos megbeszélésre", kitoltes=HALVANY, szin=SZURKE, pt=12)
        parok = [par(szak(x.adat["inl"], k), jel="szam", elotte=8) for x in (vita or kut)[:5]]
        szovegdoboz(s, (BAL, TARTALOM_FENT + 0.5, JOBB - BAL, ALSO - TARTALOM_FENT - 0.5), parok, max_pt=20, min_pt=13)
        jn = "ELGONDOLKODTATÓ KÉRDÉSEK\n\nJavasolt menet (10–15 perc): kiscsoportok kapnak egy-egy kérdést, 5 perc után "
        jn += "egy-egy mondatban beszámolnak; a különböző álláspontokat a tankönyv kutatási eredményeivel vesd össze."
        if kut:
            jn += "\n\nKUTATÁSI KÉRDÉSEK (szakdolgozati, TDK-, projektötletnek):\n" + "\n".join(
                f"– {blokk_szoveg([x], k)}" for x in kut)
        jegyzet(s, jn)

    # -------------------------------------------------------------- szakasznyitó
    def dia_szakasznyito(self, sz, si, elozo):
        k = self.k
        fokusz = ""
        for b in sz.blokkok:
            if b.tipus == "para":
                ms = sentences(plain(b.adat["inl"], k.refs, k.cites))
                if ms:
                    fokusz = ms[0]
                break
        kulcs = []
        for b in sz.blokkok:
            if b.tipus == "para":
                for t, st in szak(b.adat["inl"], k):
                    t = t.strip(" ,.;:()")
                    if st.get("b") and 2 < len(t) <= 28 and t.lower() not in [x.lower() for x in kulcs]:
                        kulcs.append(t)
            if b.tipus == "doboz" and b.adat["fajta"] == "fogalom" and b.adat["cim"] and len(b.adat["cim"]) <= 28:
                if b.adat["cim"].lower() not in [x.lower() for x in kulcs]:
                    kulcs.append(b.adat["cim"])
        kulcs = kulcs[:3]
        s = self.b.uj("Csak cím")
        stilus = si % 2
        if stilus == 0:
            # A: navigációs dia – nagy szakaszszám, cím, fókuszmondat, kulcsfogalmak
            cim(s, sz.cim, meret=32 if len(sz.cim) < 55 else 28, fent=2.05, mag=1.45, bal=BAL + 2.6, szel=JOBB - BAL - 2.6)
            szovegdoboz(s, (BAL, 1.85, 2.45, 1.7), [par(sz.szam, betu=CIMBETU_FEKETE, szin=KEK, elotte=0)], pt=66, fuggoleges="b")
            vonal(s, BAL, 3.65, JOBB, 3.65, KEK, 2.5)
            szovegdoboz(s, (BAL + 2.6, 3.8, JOBB - BAL - 2.6, 1.25),
                        [par([(rovidit(fokusz, 230), {"i": True})], elotte=0)], max_pt=21, min_pt=15, szin=SZURKE)
        else:
            # C: átvezető dia – honnan jövünk, mi a következő kérdés
            if elozo:
                szovegdoboz(s, (BAL, 1.0, JOBB - BAL, 0.5),
                            [par([("Eddig: ", {"b": True}), (f"{elozo.szam} {elozo.cim}", {})], elotte=0)], max_pt=17, min_pt=13, szin=SZURKE)
            nyil = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(BAL), Inches(2.0), Inches(1.0), Inches(0.75))
            nyil.fill.solid(); nyil.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor.from_string(NARANCS)
            nyil.line.fill.background()
            szovegdoboz(s, (BAL + 1.2, 1.7, 1.9, 1.3), [par(sz.szam, betu=CIMBETU_FEKETE, szin=KEK, elotte=0)], pt=48, fuggoleges="m")
            cim(s, sz.cim, meret=32 if len(sz.cim) < 55 else 28, fent=1.6, mag=1.5, bal=BAL + 3.2, szel=JOBB - BAL - 3.2)
            panel_szoveggel(s, (BAL + 3.2, 3.35, JOBB - BAL - 3.2, 1.55), [par([(rovidit(fokusz, 230), {"i": True})], elotte=0)],
                            kitoltes=HALVANY, szin=SOTET, max_pt=20, min_pt=14, fuggoleges="m")
        x = BAL + (2.6 if stilus == 0 else 3.2)
        if kulcs:
            szovegdoboz(s, (x, 5.15, 2.2, 0.4), [par("Kulcsfogalmak:", betu=CIMBETU, felkover=True, szin=KEK, elotte=0)], pt=14)
            xx = x + 2.05
            for kk in kulcs:
                w = 0.35 + len(kk) * 14 * 0.6 / 72
                if xx + w > JOBB:
                    break
                cimke(s, xx, 5.17, kk, kitoltes=VILAGOS, szin=SOTET, pt=14, szel=w)
                xx += w + 0.15
        jegyzet(s, f"{sz.szam} {sz.cim}\n\nFókusz: {fokusz}\n\n" +
                (f"Kulcsfogalmak: {', '.join(kulcs)}\n\n" if kulcs else "") +
                f"Tankönyv: {k.urls.get(sz.azon, self.f.url)}")

    # -------------------------------------------------------------- szakasz tartalma
    def szakasz_tartalom(self, sz):
        self.fuggo = {"m": [], "jegyzet": [], "cim": None, "bl": []}
        self.szak_vizualis = 0
        self.abra_jegyzet = []
        kod_volt = False
        csoport = []
        alcim = None
        def kiurit():
            nonlocal csoport
            if csoport:
                self._gyujt(sz, alcim, csoport)
            csoport = []
        i = 0
        bl = sz.blokkok
        while i < len(bl):
            b = bl[i]
            t = b.tipus
            if t == "alcim":
                kiurit(); self._kibocsat(sz, min_db=2); alcim = b.adat["cim"]
            elif t in ("lista", "szamlista") and abrazol.lista_fogalmai(b, self.k):
                kiurit(); self._kibocsat(sz, min_db=2)
                self.dia_listaabra(sz, alcim, b, csoport_elotte=None)
            elif t in ("para", "lista", "szamlista"):
                csoport.append(b)
                if sum(len(blokk_szoveg([x], self.k)) for x in csoport) > 1800:
                    kiurit()
            elif t == "keplet":
                kepl = [b]
                j = i + 1
                while j < len(bl) and bl[j].tipus == "keplet" and len(kepl) < 3:
                    kepl.append(bl[j]); j += 1
                elotte = csoport[-1] if csoport and csoport[-1].tipus == "para" else None
                if elotte is not None:
                    csoport = csoport[:-1]
                kiurit(); self._kibocsat(sz, min_db=2)
                utana = bl[j] if j < len(bl) and bl[j].tipus == "para" else None
                self.dia_keplet(sz, alcim, kepl, elotte, utana)
                i = j
                if utana is not None:
                    i += 1
                continue
            else:
                kiurit(); self._kibocsat(sz, min_db=2, abra_elott=(t == "abra"))
                if t == "abra":
                    self.dia_abra(sz, b)
                elif t == "tablazat":
                    self.dia_tablazat(sz, b)
                elif t == "doboz":
                    self.dia_doboz(sz, b)
                elif t == "demo":
                    self.dia_demo(sz, b)
                elif t == "pydemo":
                    self.dia_pydemo(sz, b)
                elif t == "kartya":
                    self._kartya_dia(b)
                elif t == "kod" and self.cfg.get("kod_diak") and b.adat.get("nyelv") == "python":
                    sor = [l for l in b.adat["kod"].rstrip().splitlines() if l.strip() and not l.startswith("#|")]
                    if 5 <= len(sor) <= 20 and max(len(l) for l in sor) <= 92 and (kod_volt is False or len(sor) > kod_volt[0]):
                        kod_volt = (len(sor), b)
            i += 1
        kiurit()
        self._kibocsat(sz, min_db=2, vege=True)
        if kod_volt:
            self.dia_kod(sz, kod_volt[1])

    def _gyujt(self, sz, alcim, csoport):
        if self.fuggo["cim"] is None:
            self.fuggo["cim"] = alcim or sz.cim
        self.fuggo["bl"].extend(csoport)
        self.fuggo["jegyzet"].append(blokk_szoveg(csoport, self.k))

    def _jegyzethez(self, szoveg, cimsz):
        """A szöveg az előző dia jegyzetébe kerül (a dián nem ismételjük meg)."""
        if self.utolso is None or not szoveg.strip():
            return
        tf = self.utolso.notes_slide.notes_text_frame
        tf.text = tf.text + f"\n\nMAGYARÁZAT ({cimsz}):\n" + szoveg

    def _kibocsat(self, sz, min_db=2, vege=False, abra_elott=False):
        """Szöveges csoport: fogalomkártyák, ha van legalább két félkövér fogalom; különben kulcsgondolat
        (szakaszonként legfeljebb egy), vagy a magyarázat a jegyzetbe kerül."""
        fg = self.fuggo
        if not fg["bl"] and not fg["jegyzet"]:
            return
        cimsz = fg["cim"] or sz.cim
        szoveg = "\n\n".join(fg["jegyzet"])
        fog = abrazol.fogalmak(fg["bl"], self.k)
        if len(fog) >= 2:
            for d in range(0, len(fog), 6):
                resz = fog[d:d + 6]
                if len(resz) == 1 and d:
                    break
                self.dia_kartyak(sz, cimsz, resz, szoveg if d == 0 else "(Folytatás.)")
        elif abra_elott:
            self.abra_jegyzet.append(f"{cimsz}:\n{szoveg}")
        elif self.szak_vizualis == 0 and len(szoveg) > 250:
            km = kulcsmondatok(fg["bl"], self.k, max_db=1)
            if km:
                self.dia_kulcsgondolat(sz, cimsz, lapos(km[0][0]), szoveg)
            else:
                self._jegyzethez(szoveg, cimsz)
        else:
            self._jegyzethez(szoveg, cimsz)
        fg["m"], fg["jegyzet"], fg["cim"], fg["bl"] = [], [], None, []

    def dia_kartyak(self, sz, cimsz, elemek, jegyzetszoveg):
        s = self.b.uj()
        cim(s, cimsz)
        abrazol.kartyak(s, elemek)
        self.szak_vizualis += 1
        jegyzet(s, f"{sz.szam} {cimsz}\n\nA dián a kulcsfogalmak láthatók; a magyarázat:\n\n" + jegyzetszoveg +
                "\n\nTanítási javaslat: mielőtt egy-egy kártyát elmagyaráznál, kérd meg a hallgatókat, hogy mondjanak rá "
                "egy példát a saját tapasztalatukból." + f"\n\nTankönyv: {self.k.urls.get(sz.azon, self.f.url)}")

    def dia_kulcsgondolat(self, sz, cimsz, mondat, jegyzetszoveg):
        s = self.b.uj()
        cim(s, cimsz)
        abrazol.kulcsgondolat(s, abrazol.rovid(mondat, 200))
        self.szak_vizualis += 1
        jegyzet(s, f"{sz.szam} {cimsz}\n\nKulcsgondolat a dián; a részletes magyarázat:\n\n" + jegyzetszoveg +
                f"\n\nTankönyv: {self.k.urls.get(sz.azon, self.f.url)}")

    def dia_listaabra(self, sz, alcim, b, csoport_elotte=None):
        elemek = abrazol.lista_fogalmai(b, self.k)
        s = self.b.uj()
        cimsz = alcim or sz.cim
        cim(s, cimsz)
        if b.tipus == "szamlista" and len(elemek) <= 8:
            abrazol.folyamat(s, elemek)
        else:
            abrazol.kartyak(s, elemek[:6])
        self.szak_vizualis += 1
        jegyzet(s, f"{sz.szam} {cimsz}\n\n" + blokk_szoveg([b], self.k) +
                f"\n\nTankönyv: {self.k.urls.get(sz.azon, self.f.url)}")

    def dia_szoveg(self, sz, cimsz, km, jegyzetszoveg):
        k = self.k
        s = self.b.uj()
        cim(s, cimsz or sz.cim)
        parok = [par(m, jel="•" if not lst else "–", elotte=12) for m, lst in km]
        box = (BAL, TARTALOM_FENT + 0.1, JOBB - BAL, ALSO - TARTALOM_FENT - 0.1)
        pt = illeszt(parok, box[2] - 0.12, box[3], 26, 16)
        while (pt is None or pt < 18) and len(parok) > 3:
            parok = parok[:-1]
            pt = illeszt(parok, box[2] - 0.12, box[3], 26, 16)
        szovegdoboz(s, box, parok, pt=pt or 16)
        jegyzet(s, f"{sz.szam} {cimsz or sz.cim}\n\n" + jegyzetszoveg + f"\n\nTankönyv: {k.urls.get(sz.azon, self.f.url)}")

    def dia_abra(self, sz, b):
        k = self.k
        a = b.adat
        ut = abra_kep(b, k, self.f.fajl, self.cache / "abrak")
        if ut is None:
            return
        felirat = plain(a["felirat"], k.refs, k.cites).strip()
        if "fotok/" in str(a.get("kep", "")):
            fo, _, kr = felirat.partition("Fotó:")
            ms0 = sentences(fo.strip())
            gondolat = " ".join(ms0[:2]) if ms0 else fo.strip()
            if len(gondolat) > 150:
                gondolat = ms0[0] if ms0 else rovidit(gondolat, 140)
            s = foto_dia(self.b, ut, gondolat, ("Fotó: " + kr.strip()) if kr else "")
            jegyzet(s, f"{a['szam']}. ábra. {felirat}\n\nA fotó hangulatot és érzelmet visz a témába: hagyj egy pillanatot, "
                       f"és kérdezd meg, mit éreznek, mit látnak rajta, mielőtt továbblépsz.\n\nTankönyv: {k.urls.get(a['azon'], self.f.url)}")
            self.szak_vizualis = getattr(self, "szak_vizualis", 0) + 1
            return
        ms = sentences(felirat)
        cimszoveg = ms[0].rstrip(".") if ms else sz.cim
        if len(cimszoveg) > 105:
            cimszoveg = rovidit(cimszoveg, 100)
        maradek = " ".join(ms[1:]) if len(ms) > 1 else ""
        s = self.b.uj()
        cim(s, cimszoveg, fent=0.25, mag=1.05)
        y0 = 1.42
        also = ALSO + 0.05
        if maradek and len(maradek) <= 210:
            tb, pt = szovegdoboz(s, (BAL, also - 0.62, JOBB - BAL - 1.4, 0.62), [par(maradek, elotte=0)], max_pt=15, min_pt=12, szin=SZURKE)
            also -= 0.7
        kep(s, ut, (BAL, y0, JOBB - BAL, also - y0))
        cimke(s, JOBB - 1.35, ALSO - 0.36, f"{a['szam']}. ábra", kitoltes=HALVANY, szin=SZURKE, pt=11, szel=1.35, mag=0.3)
        self.szak_vizualis = getattr(self, "szak_vizualis", 0) + 1
        magy = "\n\n".join(getattr(self, "abra_jegyzet", []))
        self.abra_jegyzet = []
        jegyzet(s, f"{a['szam']}. ábra. {felirat}" + (f"\n\nAZ ÁBRÁHOZ TARTOZÓ MAGYARÁZAT\n{magy}" if magy else "") + f"\n\nÁbraolvasat: vezesd végig a hallgatókat az ábrán (tengelyek, jelölések, "
                   f"fő üzenet), és kérdezd meg, mit látnak benne, mielőtt elmondod a következtetést.\n\n"
                   f"Tankönyv: {k.urls.get(a['azon'], self.f.url)}")

    def dia_keplet(self, sz, alcim, kepl, elotte, utana):
        k = self.k
        s = self.b.uj()
        cimsz = alcim or sz.cim
        bev = []
        if elotte is not None:
            ms = mondatokra(szak(elotte.adat["inl"], k))
            if ms:
                bev = ms[-1]
                if len(lapos(bev)) > 230:
                    bev = [(rovidit(lapos(bev), 220), {})]
        cim(s, cimsz)
        y = TARTALOM_FENT + 0.1
        if bev:
            tb, pt = szovegdoboz(s, (BAL, y, JOBB - BAL, 0.85), [par(bev, elotte=0)], max_pt=20, min_pt=15)
            y += 0.95
        hely = 3.3 if not utana else 2.2
        egy = min(1.15, hely / len(kepl))
        panel(s, (BAL, y, JOBB - BAL, egy * len(kepl) + 0.2), HALVANY)
        for j, e in enumerate(kepl):
            box = (BAL + 0.3, y + 0.1 + j * egy, JOBB - BAL - 1.9, egy)
            self.kepletek.append((s, e.adat["tex"], box, e.adat.get("azon") or f"k{len(self.kepletek)+1}"))
            if e.adat.get("szam"):
                szovegdoboz(s, (JOBB - 1.45, y + 0.1 + j * egy, 1.3, egy), [par(f"({e.adat['szam']})", igazit="j", elotte=0)],
                            pt=16, fuggoleges="m", szin=SZURKE)
        y += egy * len(kepl) + 0.35
        if utana is not None and y < ALSO - 0.4:
            ms = mondatokra(szak(utana.adat["inl"], k))
            z = []
            for m in ms[:2]:
                z += m + [(" ", {})]
            if z:
                szovegdoboz(s, (BAL, y, JOBB - BAL, ALSO - y), [par(z, elotte=0)], max_pt=19, min_pt=14)
        jn = [f"{sz.szam} {cimsz} – képlet"]
        if elotte is not None:
            jn.append(plain(elotte.adat["inl"], k.refs, k.cites))
        for e in kepl:
            jn.append("Képlet (LaTeX): " + e.adat["tex"])
        if utana is not None:
            jn.append(plain(utana.adat["inl"], k.refs, k.cites))
        jn.append("Tanítási javaslat: mondasd ki a hallgatókkal szóban a képlet jelentését, és kérdezd meg, mi történik, "
                  "ha az egyik mennyiség kétszeresére nő.")
        jegyzet(s, "\n\n".join(jn))

    def dia_tablazat(self, sz, b):
        k = self.k
        a = b.adat
        fej = [szak(c, k) for c in a["fej"][0]] if a["fej"] else None
        sorok = [[szak(c, k) for c in r] for r in a["sorok"]]
        felirat = plain(a["felirat"], k.refs, k.cites).strip()
        ms = sentences(felirat)
        cimszoveg = rovidit(ms[0].rstrip("."), 100) if ms else sz.cim
        nosz = max([len(r) for r in sorok] + [len(fej or [])])
        if nosz > 7 or not sorok:
            return
        W, H = JOBB - BAL, ALSO - TARTALOM_FENT - 0.25
        darabok = tabla_darabol(fej, sorok, W, H)
        for di, (d, pt) in enumerate(darabok):
            s = self.b.uj()
            cim(s, cimszoveg + (" (folyt.)" if di else ""))
            tablazat(s, (BAL, TARTALOM_FENT + 0.05, W, H), fej, d, pt=pt)
            jegyzet(s, f"{a['szam']}. táblázat. {felirat}\n\n" + "\n".join(
                " | ".join(lapos(c) for c in r) for r in ([fej] if fej else []) + d) +
                f"\n\nTankönyv: {k.urls.get(a['azon'], self.f.url)}")

    def _doboz_tartalom(self, s, b, box, kitoltes, cimke_szoveg, szin_cimke=None):
        k = self.k
        a = b.adat
        parok = []
        for bb in a["blokkok"]:
            if bb.tipus == "para":
                parok.append(par(szak(bb.adat["inl"], k), elotte=8))
            elif bb.tipus in ("lista", "szamlista"):
                for it in bb.adat["elemek"]:
                    for x in it:
                        if x.tipus == "para":
                            parok.append(par(szak(x.adat["inl"], k), jel="szam" if bb.tipus == "szamlista" else "•", elotte=5)); break
            elif bb.tipus == "keplet":
                from . import matek
                parok.append(par([(matek.egyszeru(bb.adat["tex"]), {"i": False})], igazit="k", elotte=6))
        x, y, w, h = box
        cimke(s, x, y, cimke_szoveg, kitoltes=szin_cimke or KEK, pt=13)
        y2 = y + 0.48
        return panel_szoveggel(s, (x, y2, w, h - 0.48), parok, kitoltes=kitoltes, max_pt=22, min_pt=14), parok

    def dia_doboz(self, sz, b):
        k = self.k
        a = b.adat
        fajta = a["fajta"]
        if fajta in ("cel", "roadmap", "vterkep", "megoldas"):
            return
        if fajta == "tortenet":
            self.dia_tortenet(b)
            return
        if fajta == "jogyakorlat":
            self.dia_jogyakorlat(sz, b)
            return
        nev = DOBOZNEV.get(fajta, "")
        if fajta == "eset" and a.get("eset"):
            nev = {"A": "A eset", "B": "B eset", "C": "C eset", "uzleti": "Üzleti eset", "mernoki": "Mérnöki eset"}.get(a["eset"], f"Eset ({a['eset']})")
        szin, kit = {"hiba": (NARANCS, NARANCS_VIL), "baleset": (NARANCS, NARANCS_VIL), "fogalom": (KEK, VILAGOS),
                     "pelda": (ZOLD, ZOLD_VIL), "eset": (ZOLD, ZOLD_VIL), "kitekintes": (SZURKE, HALVANY),
                     "elv": (NARANCS, NARANCS_VIL), "dilemma": (SOTET, NARANCS_VIL)}.get(fajta, (KEK, HALVANY))
        cimsz = a["cim"] or (sz.cim if fajta != "fogalom" else "Fogalom")
        teljes = blokk_szoveg(a["blokkok"], k)
        # hosszú doboz: a vetítésre a doboz eleje kerül, a teljes szöveg a jegyzetbe
        s = self.b.uj()
        cim(s, cimsz)
        box = (BAL, TARTALOM_FENT, JOBB - BAL, ALSO - TARTALOM_FENT)
        parok_all = []
        for bb in a["blokkok"]:
            if bb.tipus == "para":
                parok_all.append(par(szak(bb.adat["inl"], k), elotte=8))
            elif bb.tipus in ("lista", "szamlista"):
                for it in bb.adat["elemek"]:
                    for x in it:
                        if x.tipus == "para":
                            parok_all.append(par(szak(x.adat["inl"], k), jel="szam" if bb.tipus == "szamlista" else "•", elotte=5)); break
            elif bb.tipus == "keplet":
                from . import matek
                parok_all.append(par([(matek.egyszeru(bb.adat["tex"]), {})], igazit="k", elotte=6))
        w = box[2] - 0.44; h = box[3] - 0.48 - 0.36 - 0.1
        parok = list(parok_all)
        rovid = False
        minpt = 15 if fajta in ("fogalom", "prompt") else 18
        while parok and illeszt(parok, w, h, 24, minpt) is None:
            if len(parok) > 1:
                parok = parok[:-1]; rovid = True
            else:
                # egyetlen hosszú bekezdés: mondatonként rövidítjük
                ms = mondatokra(parok[0]["szak"])
                if len(ms) <= 1:
                    break
                z = []
                for m in ms[:-1]:
                    z += m + [(" ", {})]
                parok = [par(z, elotte=0)]; rovid = True
        if rovid and parok:
            parok.append(par([("(A teljes szöveg az előadói jegyzetben és a tankönyvben.)", {"i": True})], meret=13, szin=SZURKE, elotte=8))
        cimke(s, BAL, TARTALOM_FENT, nev or "Megjegyzés", kitoltes=szin, pt=13)
        panel_szoveggel(s, (BAL, TARTALOM_FENT + 0.48, JOBB - BAL, ALSO - TARTALOM_FENT - 0.48), parok, kitoltes=kit,
                        max_pt=24, min_pt=minpt, illesztett=True, min_mag=1.6)
        tipp = {"hiba": "Kérdezd meg a csoportot, találkoztak-e már ezzel a hibával a saját munkájukban, és mi lett a következménye.",
                "pelda": "Számoltasd végig a példát párban, mielőtt a megoldást megmutatod.",
                "eset": "Kérd meg a hallgatókat, hogy azonosítsák az esetben a döntéshozót, az alternatívákat és a kulcsadatot.",
                "fogalom": "Kérd meg a hallgatókat, hogy a saját szavaikkal, egy példával fogalmazzák meg a fogalmat.",
                "baleset": "Kérdezd meg: mely ponton lehetett volna megszakítani az eseményláncot?",
                "dilemma": "Kérd meg a hallgatókat, hogy előbb egyénileg döntsenek, és írják le egy mondatban az indoklásukat; utána a két álláspont képviselői vitassák meg, mit nyer és mit veszít a közönség az egyes döntésekkel.",
                "elv": "Kérdezd meg, hol láttak már olyan kommunikációt, amely megsértette ezt az elvet, és mi lett a következménye."}.get(fajta, "")
        jegyzet(s, f"{nev}: {cimsz}\n\n{teljes}" + (f"\n\nTanítási javaslat: {tipp}" if tipp else "") +
                f"\n\nTankönyv: {k.urls.get(sz.azon, self.f.url)}")

    def dia_demo(self, sz, b):
        a = b.adat
        app, nez = a["app"], a["nezet"]
        url = self.cfg.get("alkalmazas_web", "") + app + ".html" + (("#" + nez) if nez else "")
        vcim, tipp = self.nezettippek.get((app, nez), ("", ""))
        s = self.b.uj()
        cs = re.sub(r"^Próbáld ki:\s*", "", a["cim"]) or vcim or "Interaktív kísérlet"
        cim(s, cs[:1].upper() + cs[1:])
        if not tipp:
            tipp = self.kartyakerdes.get(f"{app}#{nez}", "")
        cimke(s, BAL, TARTALOM_FENT, "Próbáld ki!", kitoltes=ZOLD, pt=14)
        y0 = TARTALOM_FENT + 0.6
        kep(s, qr(url, self.cache / "qr"), (BAL, y0, 3.3, 3.3))
        szovegdoboz(s, (BAL, y0 + 3.35, 3.3, 0.5), [par([(url.split("/")[-1], {"link": url})], elotte=0, igazit="k")], pt=12, szin=KEK)
        x2 = BAL + 3.7
        parok = [par("Előbb tippelj!", betu=CIMBETU, felkover=True, szin=ZOLD, meret=22, elotte=0)]
        if tipp:
            parok.append(par(tipp, elotte=10))
        parok.append(par([("Mozgasd a csúszkákat, és figyeld, melyik feltevésen múlik az eredmény. "
                           "A nézet a böngészőben, telepítés nélkül fut.", {"i": True})], szin=SZURKE, elotte=14, meret=17))
        panel_szoveggel(s, (x2, y0, JOBB - x2, ALSO - y0), parok, kitoltes=ZOLD_VIL, max_pt=22, min_pt=15)
        jegyzet(s, f"INTERAKTÍV KÍSÉRLET: {a['cim']}\n\nWebcím: {url}\n\n" +
                (f"Előrejelző kérdés: {tipp}\n\n" if tipp else "") +
                "Javasolt menet (5–8 perc): 1) mindenki írja le a tippjét; 2) a QR-kóddal nyissák meg a nézetet telefonon "
                "vagy laptopon; 3) párban vizsgálják meg, mi változik a fő paraméterek hatására; 4) két-három pár mondja el, "
                "mi lepte meg őket. Ha nincs hálózat, vetítsd ki a nézetet a saját gépedről.")

    def dia_pydemo(self, sz, b):
        k = self.k
        a = b.adat
        kod = next((x.adat["kod"] for x in a["blokkok"] if x.tipus == "kod"), "")
        bev = next((x for x in a["blokkok"] if x.tipus == "para"), None)
        sorok = kod.rstrip().splitlines()
        mutat = sorok[:15]
        if len(sorok) > 15:
            mutat.append("# … (a teljes kód a jegyzetben és a notebookban)")
        s = self.b.uj()
        cim(s, "Python-demó: " + a["cim"])
        y0 = TARTALOM_FENT + 0.05
        panel(s, (BAL, y0, 7.7, ALSO - y0), "F3F5F7")
        szovegdoboz(s, (BAL + 0.15, y0 + 0.1, 7.45, ALSO - y0 - 0.2),
                    [par([(l if l else " ", {"code": True})], elotte=0) for l in mutat], max_pt=14, min_pt=10, szin=SOTET)
        x2 = BAL + 7.95
        nb = self._notebook()
        nb_van = bool(nb)
        parok = []
        if bev:
            ms = mondatokra(szak(bev.adat["inl"], k))
            z = []
            for m in ms[:2]:
                z += m + [(" ", {})]
            parok.append(par(z, elotte=0))
        szovegdoboz(s, (x2, y0, JOBB - x2, 2.4), parok, max_pt=17, min_pt=13)
        if nb_van:
            kep(s, qr(nb, self.cache / "qr"), (x2 + 0.6, y0 + 2.5, 1.9, 1.9))
            szovegdoboz(s, (x2, y0 + 4.42, JOBB - x2, 0.4), [par("Futtatás a Colabban", igazit="k", elotte=0)], pt=13, szin=KEK)
        jegyzet(s, f"PYTHON-DEMÓ: {a['cim']}\n\n" + (plain(bev.adat['inl'], k.refs, k.cites) + "\n\n" if bev else "") +
                "A teljes kód:\n\n" + kod + ("\n\nColab: " + nb if nb_van else "") +
                "\n\nTanítási javaslat: futtasd egyszer változtatás nélkül, majd kérj a csoporttól tippet arra, hogyan változik "
                "az eredmény, ha egyetlen paramétert módosítunk (a tankönyv B. függelékének menete szerint).")

    def dia_kod(self, sz, b):
        kod = b.adat["kod"]
        sorok = [l for l in kod.rstrip().splitlines() if not l.startswith("#|")]
        if not sorok:
            return False
        s = self.b.uj()
        cim(s, "Pythonban: " + sz.cim)
        y0 = TARTALOM_FENT + 0.05
        panel(s, (BAL, y0, JOBB - BAL, ALSO - y0), "F3F5F7")
        szovegdoboz(s, (BAL + 0.2, y0 + 0.12, JOBB - BAL - 0.4, ALSO - y0 - 0.24),
                    [par([(l if l else " ", {"code": True})], elotte=0) for l in sorok], max_pt=16, min_pt=10, szin=SOTET)
        nb = self._notebook()
        jegyzet(s, f"KÓD – {sz.szam} {sz.cim}\n\n" + kod + (f"\n\nA teljes, futtatható változat: {nb}" if nb else "") +
                "\n\nTanítási javaslat: futtasd élőben, és kérdezd meg, mi lesz az eredmény, mielőtt megjelenik.")
        return True

    def _notebook(self):
        minta = self.cfg.get("notebook_minta")
        if not minta:
            return None
        stem = self.f.fajl.stem
        url = minta.format(nn=self.nn, stem=stem)
        if self.cfg.get("notebook_mappa") and not (self.gyoker / self.cfg["notebook_mappa"] / f"N{self.nn}.ipynb").exists():
            return None
        if self.cfg.get("notebook_mappa_stem") and not (self.gyoker / self.cfg["notebook_mappa_stem"] / f"{stem}.ipynb").exists():
            return None
        return url

    # -------------------------------------------------------------- önellenőrzés
    def dia_ellenorzes(self, sz):
        kerd = [q for q in self.bank.get("kerdesek", []) if q.get("szakasz") == sz.azon and q["tipus"] in ("egy", "igaz", "szam")]
        if not kerd:
            return
        kerd = kerd[:2]
        s = self.b.uj()
        cim(s, f"Ellenőrizd magad – {sz.szam}")
        cimke(s, BAL, TARTALOM_FENT, "Gondold végig!", kitoltes=NARANCS, pt=14)
        y = TARTALOM_FENT + 0.55
        osszes = ALSO - y
        blokkok = []
        jn = [f"ÖNELLENŐRZÉS – {sz.szam} {sz.cim}", "Adj 1–2 percet egyéni gondolkodásra, majd szavaztass (kézfelemeléssel vagy online). "
              "A megoldást csak ezután mutasd meg."]
        for qi, q in enumerate(kerd):
            parok = [par([(f"{qi + 1}. ", {"b": True}), (q.get("kerdes") or q.get("allitas"), {})], elotte=0, meret=None)]
            if q["tipus"] == "egy":
                for vi, v in enumerate(q["valaszok"]):
                    parok.append(par([(f"{'ABCDEF'[vi]})  ", {"b": True, "szin": KEK}), (v, {})], elotte=4))
                hj = "ABCDEF"[q["helyes"]]
                jn.append(f"{qi + 1}. kérdés: {q['kerdes']}\nHelyes válasz: {hj}) {q['valaszok'][q['helyes']]}\nMagyarázat: {q['magyarazat']}")
            elif q["tipus"] == "igaz":
                parok.append(par([("Igaz vagy hamis?", {"i": True})], elotte=4, szin=SZURKE))
                jn.append(f"{qi + 1}. állítás: {q['allitas']}\nMegoldás: {'igaz' if q['helyes'] else 'hamis'}\nMagyarázat: {q['magyarazat']}")
            else:
                parok.append(par([("Számold ki! ", {"i": True}), (f"({q.get('egyseg', '')})" if q.get("egyseg") else "", {"i": True})], elotte=4, szin=SZURKE))
                jn.append(f"{qi + 1}. feladat: {q['kerdes']}\nMegoldás: {q['valasz']} {q.get('egyseg', '')}\nMagyarázat: {q['magyarazat']}")
            blokkok.append(parok)
        # közös betűméret: a kérdések együtt férjenek el, mindegyik a szükséges magasságot kapja
        from .pptxkit import becsult_magassag
        szel = JOBB - BAL - 0.12
        pt = 13
        for p_ in range(20, 12, -1):
            if sum(becsult_magassag(b, szel, p_) + 0.15 for b in blokkok) <= osszes:
                pt = p_
                break
        for parok in blokkok:
            m = min(osszes, becsult_magassag(parok, szel, pt) + 0.05)
            szovegdoboz(s, (BAL, y, JOBB - BAL, m), parok, pt=pt)
            y += m + 0.1
        jegyzet(s, "\n\n".join(jn))

    # -------------------------------------------------------------- záró diák
    def _zaro_blokkok(self, kulcs):
        out = []
        for b in self.f.zaro.get(kulcs, []):
            if b.tipus == "doboz":
                out.extend(b.adat["blokkok"])
            else:
                out.append(b)
        return out

    def dia_osszefoglalo(self, f):
        k = self.k
        bl = self._zaro_blokkok("osszefoglalo")
        if not bl:
            return
        parok = []
        for b in bl:
            if b.tipus in ("lista", "szamlista"):
                for it in b.adat["elemek"]:
                    for x in it:
                        if x.tipus == "para":
                            parok.append(par(szak(x.adat["inl"], k), jel="•", elotte=8)); break
            elif b.tipus == "para":
                for m in mondatokra(szak(b.adat["inl"], k)):
                    parok.append(par(m, jel="•", elotte=8))
        darabok = szetoszt(parok, JOBB - BAL - 0.12, ALSO - TARTALOM_FENT - 0.1, 24, 15, cel_pt=18)
        for di, d in enumerate(darabok):
            s = self.b.uj()
            cim(s, "Összefoglalás" + (f" ({di + 1}/{len(darabok)})" if len(darabok) > 1 else ""))
            szovegdoboz(s, (BAL, TARTALOM_FENT + 0.05, JOBB - BAL, ALSO - TARTALOM_FENT - 0.05), d, max_pt=22, min_pt=15)
            jegyzet(s, "ÖSSZEFOGLALÁS\n\n" + blokk_szoveg(bl, k) +
                    "\n\nTanítási javaslat: kérd meg a hallgatókat, hogy egy mondatban foglalják össze, mit vinnének haza az óráról; "
                    "térj vissza a nyitóhelyzet kérdésére.")

    def dia_onell(self, f):
        k = self.k
        bl = self._zaro_blokkok("onell") or self._zaro_blokkok("ellenorzo")
        if not bl:
            return
        kerd = []
        megold = []
        for b in bl:
            if b.tipus in ("szamlista", "lista"):
                for it in b.adat["elemek"]:
                    kerd.append(it)
            elif b.tipus == "doboz" and b.adat["fajta"] == "megoldas":
                for bb in b.adat["blokkok"]:
                    if bb.tipus in ("szamlista", "lista"):
                        megold += bb.adat["elemek"]
        for b in self._zaro_blokkok("megoldas"):
            if b.tipus in ("szamlista", "lista"):
                megold += b.adat["elemek"]
        if not kerd:
            return
        parok = []
        for it in kerd:
            for x in it:
                if x.tipus == "para":
                    parok.append(par(szak(x.adat["inl"], k), jel="szam", elotte=8)); break
        darabok = szetoszt(parok, JOBB - BAL - 0.12, ALSO - TARTALOM_FENT - 0.55, 22, 15, cel_pt=17)
        kezd = 1
        for di, d in enumerate(darabok):
            s = self.b.uj()
            cim(s, "Önellenőrző kérdések" + (f" ({di + 1}/{len(darabok)})" if len(darabok) > 1 else ""))
            cimke(s, BAL, TARTALOM_FENT, "A megoldások az előadói jegyzetben", kitoltes=HALVANY, szin=SZURKE, pt=12)
            tb, pt = szovegdoboz(s, (BAL, TARTALOM_FENT + 0.5, JOBB - BAL, ALSO - TARTALOM_FENT - 0.5), d, max_pt=21, min_pt=15)
            # a számozás folytatása
            if kezd > 1:
                for p in tb.text_frame.paragraphs:
                    an = p._p.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}buAutoNum")
                    if an is not None:
                        an.set("startAt", str(kezd))
            jn = []
            for j in range(kezd - 1, kezd - 1 + len(d)):
                q = blokk_szoveg(kerd[j], k)
                m = blokk_szoveg(megold[j], k) if j < len(megold) else "(A tankönyvben nincs kidolgozott megoldás; a fejezet szövege alapján beszéljétek meg.)"
                jn.append(f"{j + 1}. {q}\nMegoldás: {m}")
            jegyzet(s, "ÖNELLENŐRZŐ KÉRDÉSEK ÉS MEGOLDÁSOK\n\n" + "\n\n".join(jn))
            kezd += len(d)

    def dia_gyakorlat(self, f):
        k = self.k
        bl = self._zaro_blokkok("labor") + self._zaro_blokkok("projekt") + self._zaro_blokkok("feladatok")
        teszt_url = self.cfg.get("oktatas_web", "") + f"tesztek/{self.nn}.html"
        gy = self.cfg.get("gyakorlat_web")
        muh = (gy + self.cfg["muhely_minta"].format(nn=self.nn)) if gy and self.cfg.get("muhely_minta") else gy
        if gy and self.cfg.get("gyakorlat_oldalak", {}).get(self.nn):
            muh = gy + self.cfg["gyakorlat_oldalak"][self.nn]
        muh_cim = "Gyakorlat" if self.cfg.get("muhely_minta") else self.cfg.get("gyakorlat_cim", "Gyakorlat")
        if not muh and self._notebook():
            muh, muh_cim = self._notebook(), "Colab-jegyzetfüzet"
        s = self.b.uj()
        cim(s, "Gyakorlás és önellenőrzés")
        parok = []
        for b in bl[:6]:
            if b.tipus == "para":
                parok.append(par(szak(b.adat["inl"], k), elotte=8))
            elif b.tipus in ("lista", "szamlista"):
                for it in b.adat["elemek"][:5]:
                    for x in it:
                        if x.tipus == "para":
                            parok.append(par(szak(x.adat["inl"], k), jel="•", elotte=6)); break
        y0 = TARTALOM_FENT + 0.05
        szel_bal = JOBB - BAL - 5.1
        if parok:
            ps = list(parok)
            while ps and illeszt(ps, szel_bal - 0.5, (ALSO - y0 - 0.45) * 0.96, 20, 14) is None and len(ps) > 1:
                ps = ps[:-1]
            panel_szoveggel(s, (BAL, y0, szel_bal, ALSO - y0), ps, kitoltes=HALVANY, max_pt=20, min_pt=14)
        x = BAL + szel_bal + 0.3
        ws = 2.3
        if muh:
            kep(s, qr(muh, self.cache / "qr"), (x, y0 + 0.1, ws, ws))
            szovegdoboz(s, (x - 0.1, y0 + ws + 0.15, ws + 0.2, 0.75), [par(muh_cim, betu=CIMBETU, felkover=True, igazit="k", elotte=0),
                        par([(muh.rstrip("/").split("/")[-1], {"link": muh})], igazit="k", meret=11, elotte=2)], pt=15, szin=KEK)
        kep(s, qr(teszt_url, self.cache / "qr"), (x + ws + 0.2, y0 + 0.1, ws, ws))
        szovegdoboz(s, (x + ws + 0.1, y0 + ws + 0.15, ws + 0.2, 0.75), [par("Önellenőrző teszt", betu=CIMBETU, felkover=True, igazit="k", elotte=0),
                    par([(f"tesztek/{self.nn}.html", {"link": teszt_url})], igazit="k", meret=11, elotte=2)], pt=15, szin=KEK)
        jegyzet(s, "GYAKORLÁS\n\n" + blokk_szoveg(bl, k) + (f"\n\nGyakorlati oldal: {muh}" if muh else "") +
                f"\n\nÖnellenőrző teszt (a kérdésbankból minden indításkor 20–30 kérdést sorsol, azonnali magyarázattal): {teszt_url}")

    def dia_forras(self, f):
        k = self.k
        bl = self._zaro_blokkok("forras") + self._zaro_blokkok("olvasmany")
        if not bl:
            return
        parok = []
        for b in bl:
            if b.tipus == "para":
                parok.append(par(szak(b.adat["inl"], k), elotte=8))
            elif b.tipus in ("lista", "szamlista"):
                for it in b.adat["elemek"]:
                    for x in it:
                        if x.tipus == "para":
                            parok.append(par(szak(x.adat["inl"], k), jel="•", elotte=5)); break
        s = self.b.uj()
        cim(s, "Források és továbbolvasás")
        ps = list(parok)
        while ps and illeszt(ps, JOBB - BAL - 0.12, ALSO - TARTALOM_FENT - 0.6, 18, 13) is None and len(ps) > 1:
            ps = ps[:-1]
        szovegdoboz(s, (BAL, TARTALOM_FENT + 0.05, JOBB - BAL, ALSO - TARTALOM_FENT - 0.6), ps, max_pt=18, min_pt=13)
        szovegdoboz(s, (BAL, ALSO - 0.5, JOBB - BAL, 0.45), [par([("A teljes irodalomjegyzék: ", {}), (k.cfg["web"], {"link": k.cfg["web"]})], elotte=0)],
                    pt=13, szin=SZURKE)
        jegyzet(s, "FORRÁSOK\n\n" + blokk_szoveg(bl, k))

    def dia_zaro(self, f, i):
        s = self.b.uj("Csak cím")
        cim(s, "Köszönöm a figyelmet!", meret=40, fent=1.7, mag=1.2)
        kov = None
        if i + 1 < len(self.k.fejezetfajlok):
            try:
                kov = self.k.fejezet(i + 1)
            except Exception:
                kov = None
        parok = [par("Kérdések, észrevételek?", betu=CIMBETU, felkover=True, szin=KEK, meret=24, elotte=0)]
        if kov:
            parok.append(par([("Következő óra: ", {"b": True}), (f"{kov.szam}. {kov.cim}", {})], elotte=18))
        parok.append(par([("Tankönyv: ", {"b": True}), (f.url, {"link": f.url})], meret=15, elotte=18))
        szovegdoboz(s, (BAL, 3.0, JOBB - BAL, 2.6), parok, max_pt=22, min_pt=14)
        jegyzet(s, "ZÁRÁS\n\nIdézd fel a nyitóhelyzetet, és kérdezd meg, változott-e a hallgatók válasza. "
                   "Hívd fel a figyelmet az önellenőrző tesztre és a gyakorlati feladatokra." +
                   (f"\n\nKövetkező óra: {kov.szam}. {kov.cim} ({kov.url})" if kov else ""))

    # -------------------------------------------------------------- képletek
    def _kepletek_be(self):
        if not self.kepletek:
            return
        texek = [t for _, t, _, _ in self.kepletek]
        try:
            elemek = omml.omml_elemek(texek)
        except Exception as e:
            print("  OMML-hiba:", e, file=sys.stderr)
            elemek = [None] * len(texek)
        kepek = omml.tartalek_kepek(texek, self.cache / "kepletek")
        for (s, t, box, nev), el, kp in zip(self.kepletek, elemek, kepek):
            if el is None and kp is None:
                from . import matek
                szovegdoboz(s, box, [par([(matek.egyszeru(t), {})], igazit="k", elotte=0)], pt=24, fuggoleges="m")
                continue
            omml.beilleszt(s, el, kp, box, 26, nev)


# ------------------------------------------------------------------ parancssor

def fo(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Órai diasorok a tankönyv fejezeteiből")
    ap.add_argument("fejezetek", nargs="*", type=int)
    ap.add_argument("--gyoker", default=".")
    ap.add_argument("--ki", default="oktatas/diasorok")
    a = ap.parse_args(argv)
    gy = Path(a.gyoker).resolve()
    cfg = json.loads((gy / "oktatas" / "konyv.json").read_text(encoding="utf-8"))
    sablon = gy / "oktatas" / "sablon" / "Pannon_template_ferdevonal.pptx"
    k = Konyv(cfg, gy)
    nums = a.fejezetek or list(range(1, len(k.fejezetfajlok) + 1))
    for n in nums:
        bank = {}
        bp = gy / "oktatas" / "kerdesek" / f"{n:02d}.txt"
        if bp.exists():
            from .kerdesek import beolvas
            bank = beolvas(bp, f"{n:02d}")
        d = Diasor(k, sablon, gy, bank)
        stem = Path(k.fejezetfajlok[n - 1][0]).stem
        cel = gy / a.ki / f"{stem}.pptx"
        db = d.keszit(n - 1, cel)
        print(f"{n:2d}. fejezet: {db} dia -> {cel}")


if __name__ == "__main__":
    fo()
