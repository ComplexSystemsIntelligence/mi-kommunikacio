"""Fotók beillesztése a kézikönyv és az útmutató fejezeteibe, forrás- és licencmegjelöléssel.
Egyszer futtatandó; ha a fotó már szerepel a fájlban, nem illeszti be újra."""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[2]
M = json.load(open(R / "_shared/fotok.json", encoding="utf-8"))

def licnev(l):
    return "közkincs (CC0)" if l.upper().startswith("CC0") else l

def kredit(k):
    m = M[k]
    return f"Fotó: [{m['artist']}]({m['page']}), Wikimedia Commons, [{licnev(m['license'])}]({m['licenseUrl']})."

# (fájl, fotó, horgony, felirat)  horgony: "tortenet" = az első történetdoboz után; "elott:<szöveg>" = a szöveg elé
T = [
 ("kezikonyv/index.qmd", "01-kozosseg", "elott:## Kinek szól a könyv?", "Hallgatók egy egyetemi kampuszon két óra között. A hírek, amelyeket olvasnak, ma már sokszor gépek közvetítésével jutnak el hozzájuk."),
 ("kezikonyv/index.qmd", "c-kenyer", "elott:## Válogatott útvonalak", "Kovászos kenyér. A Kovászház kitalált pékség, de a kérdései valódiak: hogyan maradhat meg egy kis műhely saját hangja, ha a gép is beszél helyette?"),
 ("kezikonyv/fejezetek/01-mi-kozvetitett-kommunikacio.qmd", "01-level", "tortenet", "Tinta, toll, kézzel írt levél. Egy részvétnyilvánítás értéke a ráfordított figyelem, és ezt a figyelmet a címzett a gépi szövegben is keresi."),
 ("kezikonyv/fejezetek/02-egyediseg.qmd", "02-tehen", "elott:::: {.elv", "Tehenek a legelőn. Senki sem áll meg, hogy lefényképezze őket. Godin szerint a lila tehenet veszik észre, a megszokottat nem."),
 ("kezikonyv/fejezetek/02-egyediseg.qmd", "02-pek", "elott:::: {.dilemma", "Kenyértészta formázása. Ami egy pékségben kézzel készül, annak a hangja is a sajátja: ezt a gép csak utánozni tudja."),
 ("kezikonyv/fejezetek/03-uzenetek-gepen-at.qmd", "03-telefon", "tortenet", "Reggeli kávé, telefon a kézben. A válasz egyre gyakrabban egy gépi összefoglalóban érkezik, és sokan tovább sem kattintanak az eredeti forrásra."),
 ("kezikonyv/fejezetek/04-informacioigeny.qmd", "04-cetli", "tortenet", "Kérdések öntapadós cetliken egy műhelymunkán. Az információigény feltárása ilyen egyszerű eszközökkel kezdődik: előbb a kérdés, aztán az eszköz."),
 ("kezikonyv/fejezetek/05-mi-erettseg.qmd", "05-muhely", "tortenet", "Közösségi műhely egy bangladesi faluban. Egy szervezet akkor tudja meg, hol tart, ha az érintettek együtt gondolják végig, és mindenki hangja számít."),
 ("kezikonyv/fejezetek/06-perszonak.qmd", "06-tomeg", "tortenet", "Délutáni forgatag egy sétálóutcán. Minden arc mögött más világkép áll, a perszóna ebből a sokféleségből csak egy szeletet ragad meg."),
 ("kezikonyv/fejezetek/07-vizualis.qmd", "07-fenyek", "tortenet", "Telefonnal fotózó közönség egy éjszakai rendezvényen. A kép érzelmet visz, és ma a közönség maga is képet készít és továbbad."),
 ("kezikonyv/fejezetek/08-szovegiras.qmd", "08-eloadas", "elott:::: {.fogalom title=\"Nagy gondolat\"}", "Hallgatóság egy szakmai rendezvényen. Ők a hősök: ha a szöveg nem az ő útjukról szól, a figyelmük perceken belül elfogy."),
 ("kezikonyv/fejezetek/09-generativ-media.qmd", "09-hirszoba", "tortenet", "Egy hírszerkesztőség munka közben. A hamisított tartalmak ellenőrzése ma a szerkesztőségek mindennapi feladata, és jóval több idő, mint amennyi a terjedésükhöz kell."),
 ("kezikonyv/fejezetek/11-szemelyre-szabas.qmd", "11-piac", "tortenet", "Árus és vásárlók egy São Pauló-i utcai piacon. A jó árus ismeri a törzsvevőit: a személyre szabás régebbi, mint az algoritmus, és a bizalmon múlik."),
 ("kezikonyv/fejezetek/12-bevonas.qmd", "12-koncert", "tortenet", "Közönség egy koncerten. A részvétel öröme abból fakad, hogy a közönség nemcsak néz, hanem maga is alakítja a pillanatot."),
 ("kezikonyv/fejezetek/12-bevonas.qmd", "12-onkentes", "elott:A harmadik a **hovatartozás**.", "Önkéntesek egy városi maratonon. A közös cél és a közös élmény köti össze őket: ettől lesz egy csoportból törzs."),
 ("kezikonyv/fejezetek/13-agensek.qmd", "13-automat", "tortenet", "Ipari robotok egy autógyárban az 1980-as évekből. Az automatizálás kérdése nem új: mindig az a döntés, mit adunk át a gépnek, és mi marad emberi kézben."),
 ("kezikonyv/fejezetek/15-szovegelemzes.qmd", "15-ujsag", "tortenet", "Egy napilap egymásra rakott évfolyamai. A szövegelemzés abban segít, hogy ebből a tömegből rendszerezett tudás legyen."),
 ("kezikonyv/fejezetek/17-jovo.qmd", "17-bank", "tortenet", "Ügyfélpult egy hivatalban (archív felvétel). A pult mögötti munka nem tűnt el a gépekkel, hanem átalakult: kevesebb lett benne a rutin, több a beszélgetés."),
 ("kezikonyv/fejezetek/17-jovo.qmd", "17-ut", "elott:## Jövőképek helyett forgatókönyvek", "Ködös út hajnalban. A jövő nem látszik tisztán, de az irányt választhatod."),
 ("gyakorlat/claude/d4-film.qmd", "d-forgatas", "elott:## A forgatókönyv dönt", "Kis stáb forgatás közben. Egy jó rövid film saját felvétellel, kevés eszközzel is elkészül, ha van forgatókönyv."),
]

for fajl, k, horgony, felirat in T:
    p = R / fajl; s = p.read_text(encoding="utf-8")
    if f"/{k}.jpg" in s:
        continue
    rel = "fotok" if fajl.count("/") == 1 else "../fotok"
    if fajl.startswith("gyakorlat/claude"): rel = "../fotok"
    blokk = f"![{felirat} {kredit(k)}]({rel}/{k}.jpg){{#fig-foto-{k} width=100%}}\n\n"
    if horgony == "tortenet":
        i = s.index("{.tortenet"); j = s.index("\n:::\n", i) + 5
        s = s[:j] + "\n" + blokk + s[j:].lstrip("\n")
    else:
        h = horgony[6:]; i = s.index(h)
        s = s[:i] + blokk + s[i:]
    p.write_text(s, encoding="utf-8"); print("ok", fajl, k)
