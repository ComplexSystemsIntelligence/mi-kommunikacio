"""Fogalmi diák natív PowerPoint-alakzatokból: fogalomkártyák, folyamatábra, kulcsgondolat.

A szöveges szakaszokból a félkövér fogalmakat és a hozzájuk tartozó rövid magyarázatot
emeli ki, és ábraként (kártyarács vagy számozott folyamat) rendezi el. A teljes magyarázat
az előadói jegyzetbe kerül, a dián csak a fogalmak és az összefüggések látszanak.
"""
from __future__ import annotations

import re

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from .forras import plain, runs
from .pptxkit import (ALSO, BAL, CIMBETU, FEHER, JOBB, KEK, NARANCS, SOTET, SZURKE, TARTALOM_FENT, TORZS, VILAGOS,
                      ZOLD, _run, panel, rgb, stilus_runok)

LILA = "7A5C99"
KOZEP = "4F7FAD"
SZINEK = [KEK, ZOLD, NARANCS, LILA, KOZEP, SOTET]
HALVANYOK = {KEK: "E9F0F6", ZOLD: "E6F2EC", NARANCS: "FBEDE4", LILA: "EFE9F5", KOZEP: "EAF1F8", SOTET: "E8ECF1"}


def rovid(t: str, n: int = 120) -> str:
    """Magyarázat rövidítése: egész mondat, ha belefér; különben tagmondathatáron vágunk."""
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s*\[[^\]]*\]", "", t)
    if len(t) <= n:
        return t
    # mondathatár
    m = re.match(r"^(.{40,%d}?[.!?])\s" % n, t + " ")
    if m:
        return m.group(1)
    vag = t[:n]
    for jel in (";", ":", " – ", ","):
        i = vag.rfind(jel)
        if i >= 45:
            return vag[:i].rstrip(" ,;:–") + "…"
    return vag.rsplit(" ", 1)[0].rstrip(" ,;:–") + "…"


def _szak(inl, k):
    return stilus_runok(runs(inl, k.refs, k.cites))


def _fogalom_szakaszbol(szk):
    """(fogalom, magyarázat) egy formázott bekezdésből vagy listaelemből, ha félkövér fogalommal indul vagy azt tartalmaz."""
    szoveg = "".join(t for t, _ in szk)
    felk = [t for t, st in szk if st.get("b") and t.strip()]
    if not felk:
        return None
    fog = felk[0].strip().rstrip(".:").strip()
    if not (2 <= len(fog) <= 60):
        return None
    i = szoveg.find(felk[0])
    utana = szoveg[i + len(felk[0]):].lstrip(" .:–")
    elotte = szoveg[:i].strip()
    if elotte and len(elotte) > 3:
        # a fogalom a mondat közepén áll: a mondatot magyarázatként használjuk
        mondat = re.split(r"(?<=[.!?])\s", szoveg[max(0, szoveg.rfind('. ', 0, i) + 1):] + " ")[0]
        magy = mondat
    else:
        magy = utana
    magy = rovid(magy, 118)
    if len(magy) < 12:
        return None
    return fog[0].upper() + fog[1:], magy


def fogalmak(blokkok, k):
    out = []
    for b in blokkok:
        if b.tipus == "para":
            p = _fogalom_szakaszbol(_szak(b.adat["inl"], k))
            if p:
                out.append(p)
        elif b.tipus in ("lista", "szamlista"):
            for it in b.adat["elemek"]:
                for x in it:
                    if x.tipus == "para":
                        p = _fogalom_szakaszbol(_szak(x.adat["inl"], k))
                        if p:
                            out.append(p)
                        break
    # ismétlődő fogalmak kiszűrése
    lat, uj = set(), []
    for f, m in out:
        if f.lower() not in lat:
            lat.add(f.lower()); uj.append((f, m))
    return uj


def lista_fogalmai(b, k):
    """Egy lista elemei (fogalom, magyarázat) párként, ha az elemek nagy része félkövérrel indul."""
    elemek = []
    for it in b.adat["elemek"]:
        szk = None
        for x in it:
            if x.tipus == "para":
                szk = _szak(x.adat["inl"], k); break
        if not szk:
            return None
        p = _fogalom_szakaszbol(szk) if szk and szk[0][1].get("b") else None
        elemek.append(p)
    jo = [e for e in elemek if e]
    if len(jo) >= 3 and len(jo) >= 0.75 * len(elemek):
        return jo
    return None


def _szovegdoboz(s, box, sorok, fuggoleges="t", margo=0.12):
    x, y, w, h = box
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margo)
    tf.margin_top = tf.margin_bottom = Inches(margo * 0.6)
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[fuggoleges]
    for i, (szoveg, pt, szin, betu, felk, igaz) in enumerate(sorok):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"k": PP_ALIGN.CENTER, "b": PP_ALIGN.LEFT}[igaz]
        p.space_before = Pt(0 if i == 0 else 4)
        p.line_spacing = 1.05
        _run(p, szoveg, {}, pt, szin, betu, felk)
    return tb


def _becsult_sor(t, w_in, pt):
    kar = max(8, int(w_in * 72 / (pt * 0.5)))
    return max(1, -(-len(t) // kar))


def kartyak(s, elemek, y0=None):
    """Fogalomkártyák rácsa: színes fejléc a fogalommal, alatta rövid magyarázat."""
    n = len(elemek)
    y0 = y0 or TARTALOM_FENT + 0.1
    osz = n if n <= 3 else (2 if n == 4 else 3)
    sor = -(-n // osz)
    rés = 0.25
    w = (JOBB - BAL - rés * (osz - 1)) / osz
    h = (ALSO - y0 - rés * (sor - 1)) / sor
    fejm = 0.62 if w < 3.2 else 0.58
    # egységes betűméret
    pt = 22
    while pt > 13:
        if all(_becsult_sor(m, w - 0.3, pt) * pt * 1.3 / 72 <= h - fejm - 0.3 for _, m in elemek):
            break
        pt -= 1
    kell = max(_becsult_sor(m, w - 0.3, pt) * pt * 1.3 / 72 for _, m in elemek) + fejm + 0.45
    h = max(1.7, min(h, kell))
    fpt = 17 if w >= 3.2 else 15
    for i, (fog, magy) in enumerate(elemek):
        o, r = i % osz, i // osz
        x = BAL + o * (w + rés)
        y = y0 + r * (h + rés)
        szin = SZINEK[i % len(SZINEK)]
        panel(s, (x, y, w, h), HALVANYOK[szin], sarok=0.05)
        panel(s, (x, y, w, fejm), szin, sarok=0.12)
        _szovegdoboz(s, (x, y, w, fejm), [(fog, fpt, FEHER, CIMBETU, True, "b")], fuggoleges="m", margo=0.16)
        _szovegdoboz(s, (x, y + fejm + 0.05, w, h - fejm - 0.1), [(magy, pt, SOTET, TORZS, False, "b")], margo=0.16)


def folyamat(s, lepesek, y0=None):
    """Számozott folyamatábra: egy vagy két sor, a lépések között nyilakkal."""
    n = len(lepesek)
    y0 = y0 or TARTALOM_FENT + 0.15
    egy_sor = n <= 4
    per = n if egy_sor else -(-n // 2)
    sorok = 1 if egy_sor else 2
    nyil = 0.42
    w = (JOBB - BAL - nyil * (per - 1)) / per
    h = (ALSO - y0 - (0.35 if sorok == 2 else 0)) / sorok
    pt = 16
    while pt > 12:
        if all(_becsult_sor(m, w - 0.3, pt) * pt * 1.25 / 72 + 0.75 <= h - 0.2 for _, m in lepesek):
            break
        pt -= 1
    for i, (fog, magy) in enumerate(lepesek):
        r, o = divmod(i, per)
        if r == 1:
            o = per - 1 - o if False else o
        x = BAL + o * (w + nyil)
        y = y0 + r * (h + 0.35)
        szin = SZINEK[i % len(SZINEK)]
        panel(s, (x, y, w, h), HALVANYOK[szin], vonal=szin, sarok=0.06)
        kor = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.14), Inches(y + 0.14), Inches(0.5), Inches(0.5))
        kor.fill.solid(); kor.fill.fore_color.rgb = rgb(szin); kor.line.fill.background(); kor.shadow.inherit = False
        tf = kor.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        _run(p, str(i + 1), {}, 16, FEHER, CIMBETU, True)
        _szovegdoboz(s, (x + 0.7, y + 0.08, w - 0.78, 0.66), [(fog, 15 if w < 2.6 else 16, szin, CIMBETU, True, "b")],
                     fuggoleges="m", margo=0.04)
        _szovegdoboz(s, (x + 0.06, y + 0.78, w - 0.12, h - 0.85), [(magy, pt, SOTET, TORZS, False, "b")], margo=0.1)
        if o < per - 1 and i < n - 1:
            ny = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + w + 0.06), Inches(y + h / 2 - 0.16),
                                    Inches(nyil - 0.12), Inches(0.32))
            ny.fill.solid(); ny.fill.fore_color.rgb = rgb("A9C4DE"); ny.line.fill.background(); ny.shadow.inherit = False
    if sorok == 2:
        # a két sort összekötő visszatérő nyíl
        x1 = BAL + (per - 1) * (w + nyil) + w / 2
        ny = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x1 - 0.16), Inches(y0 + h + 0.02), Inches(0.32), Inches(0.31))
        ny.fill.solid(); ny.fill.fore_color.rgb = rgb("A9C4DE"); ny.line.fill.background(); ny.shadow.inherit = False


def kulcsgondolat(s, szoveg, forras=None):
    """Egyetlen, nagy betűs kulcsgondolat narancs sávval."""
    y0 = TARTALOM_FENT + 0.35
    h = ALSO - y0 - 0.25
    panel(s, (BAL, y0, 0.12, h), NARANCS, sarok=0.0)
    pt = 30 if len(szoveg) < 110 else 26 if len(szoveg) < 170 else 22
    sorok = [(szoveg, pt, SOTET, TORZS, False, "b")]
    if forras:
        sorok.append((forras, 14, SZURKE, TORZS, False, "b"))
    _szovegdoboz(s, (BAL + 0.4, y0, JOBB - BAL - 0.6, h), sorok, fuggoleges="m", margo=0.1)
