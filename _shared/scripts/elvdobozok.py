"""Elv- és dilemmadobozok beillesztése a kézikönyv fejezeteibe (egyszeri szerkesztési segédlet).

Minden fejezetben az összefoglaló doboz elé kerül egy „Elv a gyakorlatban” és egy „Dilemma” doboz.
Ha a fejezetben már van ilyen doboz, a szkript nem illeszt be újra.
"""
import pathlib, sys

R = pathlib.Path(__file__).resolve().parents[2] / "kezikonyv" / "fejezetek"

D = {}

D["01"] = r'''
::: {.elv title="Elv a gyakorlatban: a közönség a hős – és ő dönti el, mi számít emberi gesztusnak"}
A fejezet elején álló részvétlevél azért bukott el, mert a feladó a saját munkáját tette a középpontba: gyorsan, hibátlanul el akarta küldeni. A címzett viszont azt kereste benne, hogy valaki időt szánt rá. Duarte szavaival: a közönség a hős, te pedig a mentor vagy, aki az útjához ad valamit [@duarte2010resonate]. Ha a gép a láncba kerül, mindig kérdezd meg: a címzett szemében mit jelent, hogy ezt gép írta? Ahol a műfaj értéke az emberi figyelem (részvét, köszönet, bocsánatkérés), ott a gép legfeljebb a vázlatban segíthet. Ahol az érték a gyors és pontos információ (nyitvatartás, határidő), ott a gép a hős útját rövidíti le. Ez a negyedik elvhez is kapcsolódik: a bizalom, amelyet egy ilyen levél elveszít, sokkal lassabban épül vissza, mint amennyi idő a levél megírásával megspórolható [@godin1999permission].
:::

::: {.dilemma title="Dilemma: köszönőlevél háromszáz önkéntesnek (B – Fényudvar)"}
A Fényudvar fesztivál után háromszáz önkéntesnek szeretnétek köszönetet mondani. A stáb négy emberből áll, és mindenki kimerült. Az egyik ötlet: a nyelvi modell az önkéntesek beosztásából és a műszaknaplóból mindenkinek személyre szabott levelet ír, amelyben szerepel, melyik színpadnál dolgozott, és mi történt a műszakjában. A másik ötlet: egyetlen rövid, közös levél a fesztiváligazgató saját szavaival, kézzel aláírt fotóval.

Az első változat személyesebbnek *tűnik*, a második személyesebb *gesztus*. Az első jelölés nélkül megtévesztő lehet, jelöléssel viszont furcsán hat. A második kevesebbet mond az egyénről, de nem kell magyarázkodni miatta.

Melyiket választanád, és miért? Van-e harmadik út, például közös levél és egy-egy kézzel írt mondat a csapatvezetőktől? Hogyan kezelnéd, ha egy önkéntes megkérdezi: ezt gép írta?
:::
'''

D["02"] = r'''
::: {.elv title="Elv a gyakorlatban: legyen mesélésre méltó – a szürkeség nem semleges"}
Godin egyik legtöbbet idézett gondolata, hogy a biztonságos, megszokott üzenet valójában a legkockázatosabb, mert senki sem veszi észre. Az ő metaforájával: a mezőn legelésző barna tehenek közül a lila tehenet veszik észre, és arról mesélnek [@godin2003purple]. A nyelvi modell természeténél fogva a barna tehén felé húz: a legvalószínűbb folytatást adja, vagyis azt, amit már sokan leírtak. Jonah Berger kutatásai szerint az emberek azt adják tovább, ami jó színben tünteti fel őket, erős érzelmet kelt, és van benne egy megjegyezhető történet [@berger2013contagious]. Az egységesített hang egyik feltételnek sem felel meg. Ha tehát a gép segít írni, akkor a te dolgod az, ami miatt az üzenetről mesélni fognak: a különös részlet, a saját szó, a váratlan forma.
:::

::: {.dilemma title="Dilemma: több poszt vagy saját hang? (C – Kovászház)"}
A Kovászház egy hónapig gépi posztokkal dolgozott. Az eredmény: naponta jelent meg tartalom, az elérés stabil maradt, a megosztások száma viszont a felére esett, és egy törzsvásárló megírta, hogy „mintha egy lánc lennétek”. A sütőmester hetente legfeljebb két posztot tud saját kezűleg írni, és fotózni is ő fotóz.

Két út áll előttetek. Az egyik: maradjon a napi gépi poszt, de a hanghoz igazított mintakorpusszal és szigorú tiltólistával. A másik: hetente két saját poszt a sütőmestertől, köztük csak rövid, gépi segítséggel írt gyakorlati információk (nyitvatartás, napi kínálat).

Melyik mutatót tartanád döntőnek: az elérést, a megosztást vagy a vásárlók visszajelzését? Mit mondana erről Godin, és mit Byron Sharp, aki szerint a márkának mindenekelőtt könnyen eszébe kell jutnia a vásárlónak [@sharp2010brands]?
:::
'''

D["03"] = r'''
::: {.elv title="Elv a gyakorlatban: könnyen eszébe jutni – most már a gépnek is"}
Byron Sharp két fogalommal írja le, mitől nő egy márka. A *mentális elérhetőség* azt jelenti, hogy vásárláskor könnyen eszébe jutsz az embernek, a *fizikai elérhetőség* pedig azt, hogy könnyű megtalálni és megvenni, amit kínálsz [@sharp2010brands]. A generatív keresők korában mindkettő kap egy új jelentést. Ha egy felvételiző azt kérdezi egy asszisztenstől, hol tanulhat környezetmérnöknek a Dunántúlon, akkor a gép „emlékezetében” kell ott lenned, és a gép által ajánlott úton kell könnyen elérhetőnek lenned. A gépbarát tartalom tehát nem technikai trükk, hanem a régi elv új formája. Közben az első elvet sem szabad elfelejteni: a gépi olvasó csak közvetítő, a hős továbbra is az az ember, aki kérdezett.
:::

::: {.dilemma title="Dilemma: a gépnek vagy az embernek írjunk? (A – Pannon Egyetem)"}
Az egyetem felvételi oldalai két változatban készülhetnének. Az egyik rövid, kérdés–válasz szerkezetű, minden ténynél évszámmal, egyértelmű állításokkal, és a generatív keresők láthatóan jobban szeretik. A másik egy hallgató történetével indul, fotókkal, hangulatos szöveggel, és a felvételizők a felmérésekben ezt tartják vonzóbbnak, de a gépi összefoglalók rosszabbul idézik.

Ha mindkettőt megcsinálod, kétszer annyi munka, és kétféle szöveget kell karban tartanod. Ha csak az egyiket, valamelyik közönséget elveszíted.

Hogyan döntenél? Elképzelhető-e olyan oldalszerkezet, amelyben a történet és a tények egyszerre szolgálják a gépet és az embert? Mit mutat erről a fejezet láthatósági naplója?
:::
'''

D["04"] = r'''
::: {.elv title="Elv a gyakorlatban: ismerd a világképét – a kérdés mögött ember áll"}
Az információigény-térkép könnyen technikai táblázattá válik, pedig minden sora egy emberről szól, aki dönteni akar valamiről. Clayton Christensen és szerzőtársai ezt a „elvégzendő feladat” (*jobs to be done*) fogalmával írják le: az emberek nem terméket vagy információt keresnek, hanem egy feladatot akarnak elvégezni az életükben, és ehhez „felbérelnek” valamit [@christensen2016jobs]. A felvételizőnek nem pontszámítási táblázat kell, hanem az, hogy merjen dönteni. Ha az információigényt így fogalmazod meg, már a kérdés megmutatja, milyen adat kell, és melyik mutató lesz félrevezető. Ez a második elv lényege: előbb értsd meg, mit akar elérni a másik, csak utána keress hozzá adatot és eszközt.
:::

::: {.dilemma title="Dilemma: azt mérjük, ami könnyű, vagy azt, ami számít? (A – Pannon Egyetem)"}
Tegyük fel, hogy a kommunikációs csapat két kérdés közül választhat a következő félévre. Az első: melyik kampánycsatorna hozza a legtöbb kattintást a felvételi oldalra? Erre az adat azonnal megvan, és egy dashboard két nap alatt elkészül. A második: miért választják az egyetemet azok, akik végül ide jelentkeznek, és miért nem azok, akik csak érdeklődtek? Ehhez interjúk, kérdőív és szövegelemzés kell, és az eredmény csak hónapok múlva lesz meg.

Az első kérdés gyors sikert hoz, de lehet, hogy rossz irányba optimalizál. A második drága, de valódi döntést alapoz meg.

Melyiket választanád, ha csak az egyikre van kapacitás? Hogyan érvelnél a vezetés előtt? Melyik kérdés áll közelebb ahhoz a feladathoz, amelyet a felvételiző el akar végezni?
:::
'''

D["05"] = r'''
::: {.elv title="Elv a gyakorlatban: hovatartozás – a belső közönség is közönség"}
Az MI bevezetése a szervezeten belül is kommunikációs feladat, és ugyanazok az elvek érvényesek rá, mint a külső kampányokra. Godin *This Is Strategy* című könyvében külön foglalkozik azzal, hogy a stratégiát nem lehet ráerőltetni az emberekre: akkor működik, ha önként csatlakoznak hozzá, mert látják, mit nyernek vele, és kikkel tartoznak együvé általa [@godin2024strategy]. Az árnyék-MI éppen azt mutatja, hogy a munkatársak már csatlakoztak, csak a szervezet nélkül. Egy jó érettségi felmérés ezért nem ellenőrzés, hanem meghívás: megmutatja, kik dolgoznak már ügyesen az eszközökkel, és teret ad nekik, hogy a többieknek is megmutassák. A „hozzánk hasonlók ilyet tesznek” érzése egy belső jó gyakorlatgyűjteményből erősebb, mint bármilyen szabályzatból [@godin2018marketing].
:::

::: {.dilemma title="Dilemma: szabályzat vagy önkéntes kör? (B – Fényudvar)"}
A Fényudvar stábjában kiderül, hogy az önkéntesek egy része saját fiókból használ nyelvi modelleket, és ezekbe bemásolták a fellépők szerződésrészleteit is. Az igazgató azonnal kötelező szabályzatot akar: csak a jóváhagyott eszköz, csak a jóváhagyott feladatokra. A kommunikációs vezető inkább egy önkéntes „MI-kört” indítana, ahol a legügyesebb önkéntesek megmutatják a jó gyakorlatokat, és közösen írják meg a szabályokat.

A szabályzat gyors és egyértelmű, de könnyen ellenállást vagy rejtett használatot szül. Az önkéntes kör lassabb, és addig a kockázat fennáll.

Mit tennél először, és mit később? Melyik adatbiztonsági lépést nem lehet a közös gondolkodásra bízni? Hogyan mérnéd fél év múlva, hogy melyik út vált be?
:::
'''

D["06"] = r'''
::: {.elv title="Elv a gyakorlatban: a világkép nem átlag"}
Godin szerint a marketing azzal kezdődik, hogy megérted, hogyan látja most a világot az, akit meg akarsz szólítani: mit hisz, mitől fél, kinek a véleményére ad [@godin2018marketing]. A szintetikus perszóna éppen ebben gyenge. Átlagokat és valószínű válaszokat ad, a világkép viszont gyakran a szélekben, a különös félelmekben és a ki nem mondott vágyakban rejlik. Christensen „elvégzendő feladat” fogalma jó kérdést ad a perszóna-kártyához: milyen helyzetben, milyen haladást szeretne elérni ez az ember, és mi tartja vissza [@christensen2016jobs]? Ha a kártyán ez a sor üres vagy csak gépi feltételezés áll benne, akkor a perszóna dísz, nem munkaeszköz.
:::

::: {.dilemma title="Dilemma: gépi előteszt most, vagy fókuszcsoport két hét múlva? (A – Pannon Egyetem)"}
Tegyük fel, hogy a felvételi kampány három szlogenváltozatát pénteken kell leadni a nyomdának. A szintetikus perszónákkal délutánra kiderülne, melyik változat „tetszik” jobban a gépi szülő- és diákperszónáknak. Valódi fókuszcsoportot két hét múlva lehet szervezni, addigra viszont lecsúsztok a nyomdai határidőről, és a kampány egy hetet késik.

A gépi előteszt gyors, de lehet, hogy csak azt méri, melyik szöveg hasonlít jobban arra, amit a modell amúgy is valószínűnek tart. A fókuszcsoport megbízhatóbb, de drága és lassú.

Mit tennél? Van-e olyan kombináció, amely a határidőt és a megbízhatóságot is szolgálja, például gépi előszűrés két változatra, majd gyors, néhány valódi diákkal végzett próba? Mit írnál a kampányterv kockázati részébe?
:::
'''

D["07"] = r'''
::: {.elv title="Elv a gyakorlatban: a kép érzelmet visz – vigyázz, mit ígér"}
Egy jó fotó egy pillanat alatt átadja azt, amit egy bekezdés csak körülír: az örömöt, a feszültséget, az összetartozást. Ezért erős a kép, és ezért veszélyes is. A Heath fivérek szerint az üzenet akkor marad meg, ha érzelmet kelt és konkrét [@heath2007stick]. A gépi kép mindkettőben verhetetlenül olcsó. A negyedik elv viszont azt mondja, hogy a figyelem ígéret: aki egy plakát hangulata miatt jön el, az azt a hangulatot várja a helyszínen is [@godin1999permission]. A fejezet elején álló csokoládégyár-történet erről szól. A kérdés tehát nem az, hogy szép-e a kép, hanem hogy be tudod-e tartani, amit érzelmileg ígér.
:::

::: {.dilemma title="Dilemma: látványos gépi kép vagy tavalyi valódi fotó? (B – Fényudvar)"}
A Fényudvar idei plakátjához két terv készült. Az egyik gépi kép: fényekbe öltözött tömeg egy mesés kisvárosi udvaron, olyan hangulattal, amilyet a valódi fesztiválon még senki sem fotózott le. A másik a tavalyi fesztivál egyik fotója: kisebb tömeg, kevésbé tökéletes fények, de valódi arcok, akik közül néhányan magukra ismernek majd.

A gépi kép a tesztekben több kattintást hozott. A valódi fotó a törzsközönség körében több megosztást.

Melyiket választanád a fő plakátra, és melyiket a közösségi médiába? Hogyan jelölnéd a gépi képet úgy, hogy ne rontsa el a hatását? Mi történik a bizalommal, ha a látogatók a helyszínen mást látnak, mint a plakáton?
:::
'''

D["08"] = r'''
::: {.dilemma title="Dilemma: adatok vagy egy hallgató története? (A – Pannon Egyetem)"}
Tegyük fel, hogy az egyetem felvételi tájékoztató videójához két forgatókönyvvázat készítesz a nyelvi modellel. Az első végigveszi a legfontosabb tényeket: szakok, ösztöndíjak, elhelyezkedési adatok, kollégium. Pontos, és a gépi ellenőrzésen hibátlanul átment. A második egyetlen hallgató egy napját követi a reggeli vonattól az esti laborig, és a tények csak a végén, feliratban jelennek meg. Az első vázban nincs nagy gondolat, a másodikban van, de a hallgatónak vállalnia kell az arcát és a történetét.

Melyiket választanád? Hogyan fogalmaznád meg a második változat nagy gondolatát egy mondatban, a tétjével együtt? Mire figyelnél, hogy a gép által csiszolt történet ne veszítse el a hallgató saját hangját, és mit kell tisztázni vele, mielőtt a videó elkészül?
:::
'''

D["09"] = r'''
::: {.elv title="Elv a gyakorlatban: a bizalom lassan épül, és egy délután alatt elfogyhat"}
A deepfake-válság azért veszélyes, mert a bizalom aszimmetrikus: hosszú évek alatt gyűlik, és egyetlen hamis videó is megrendítheti. Godin engedélyalapú kommunikációról szóló könyve ezt úgy fogalmazza meg, hogy az engedély a kapcsolat tőkéje, és minden csalódás visszavisz az elejére [@godin1999permission]. Válságban ezért az a szervezet áll a legjobban, amelyiknek már előtte volt saját, megbízható csatornája, amelyre a közönsége ösztönösen ránéz, ha bizonytalan. A válságterv első lépése így nem a cáfolat megírása, hanem ennek a csatornának a gondozása békeidőben. A hetedik elv is itt dolgozik: a törzsközönség tagjai a leggyorsabb és leghitelesebb tanúk, ha tudják, hol találják az igazságot.
:::

::: {.dilemma title="Dilemma: gyors cáfolat vagy biztos cáfolat? (B – Fényudvar)"}
Két nappal a nyitás előtt egy videó terjed, amelyben a fesztiváligazgató állítólag bejelenti, hogy a fesztivál elmarad. A videó hamisnak tűnik, de a technikai ellenőrzés még tart, és a fellépők egyikének menedzsere is felhívott, hogy mi igaz belőle. Egy órán belül kiadhattok egy rövid közleményt: „A fesztivál megrendezésre kerül, a videó nem tőlünk származik.” Ha viszont kiderülne, hogy a videó egy valódi, de félreértett belső felvétel, a cáfolat hazugság lenne.

Mit írnál az első órában, ami biztosan igaz? Mit tennél a következő három órában? Kinek a hangján szólnál: az igazgatóén, akit a hamis videó utánoz, vagy egy másik, ismert arcén?
:::
'''

D["10"] = r'''
::: {.elv title="Elv a gyakorlatban: a chatbot mentor, nem főszereplő"}
Duarte modelljében a mentor nem magáról beszél, hanem eszközt ad a hősnek, hogy továbbjusson [@duarte2010resonate]. Egy chatbot akkor jó, ha pontosan ezt teszi: gyorsan elvezeti a kérdezőt oda, ahová el akar jutni, és tudja, mikor kell átadnia egy embernek. A rossz chatbot viszont a szervezet szempontjait helyezi előtérbe: terel, promóciót illeszt a válaszba, vagy szellemeskedik, amikor a kérdező bajban van. A fejezet elején álló csomagküldő chatbot története arról szól, mi történik, ha a mentor szerepéből kiesik a gép, és saját hangon kezd beszélni. A párbeszédtervezés minden lépésénél kérdezd meg: ez a válasz a kérdező útját szolgálja, vagy a miénket?
:::

::: {.dilemma title="Dilemma: legyen-e neve és személyisége a chatbotnak? (A – Pannon Egyetem)"}
Képzeld el, hogy az egyetem felvételi chatbotjához két hangnemterv készül. Az egyikben a chatbotnak saját neve és kissé játékos stílusa van, néhány hallgatói szófordulattal. A teszteken a felvételizők szívesebben beszélgettek vele, és többször tértek vissza. A másikban semleges asszisztens válaszol, egyértelműen jelezve, hogy gép, és udvarias, de személytelen hangon.

A személyiség növeli a bevonódást, de erősíti azt a hatást is, hogy a felhasználó emberként kezeli a gépet, és jobban megbízik benne, mint amennyire kellene. A semleges változat átláthatóbb, de kevesebben használják.

Melyiket választanád? Hogyan jelölnéd, hogy gép beszél, ha van neve? Milyen kérdéstípusoknál váltanál át mindenképpen semleges hangra, például egy panasznál vagy egy lelki krízisre utaló üzenetnél?
:::
'''

D["11"] = r'''
::: {.elv title="Elv a gyakorlatban: várt, személyes, releváns – és nem több"}
Godin az engedélyalapú kommunikációt három szóval írja le: az üzenet legyen várt, személyes és releváns [@godin1999permission]. Ez a mérce a személyre szabásnál nagyon jól működik, mert mindhárom szó a címzett nézőpontjából van megfogalmazva. *Várt*: tudja-e, hogy ilyet fog kapni tőled? *Személyes*: tényleg róla szól, vagy csak a nevét írtuk bele? *Releváns*: most, ebben a helyzetben segít neki? Ami ezen felül van, az már nem kiszolgálás, hanem megfigyelés. Duarte a *Resonate* zárófejezetében figyelmeztet, hogy a meggyőzés eszköztára rossz célra is használható, és a hatásos előadás felelősséggel jár [@duarte2010resonate]. A gépi meggyőzés kísérletei azt mutatják, hogy ez a figyelmeztetés ma sokkal élesebb, mint 2010-ben volt.
:::

::: {.dilemma title="Dilemma: „neked szóló” ajánlat vagy „honnan tudják?” érzés (C – Kovászház)"}
A Kovászház webáruházának hűségprogramja tudja, ki mit vesz, és mikor. A nyelvi modell ebből olyan levelet tudna írni, amely így kezdődik: „Úgy látjuk, mostanában ritkábban jössz a rozskenyérért – ugye minden rendben?” A tesztelők egy része kedves figyelmességnek tartotta, más része ijesztőnek.

Ugyanebből az adatból készülhetne egy egyszerűbb, „várt” üzenet is: a hűségprogram tagjai havonta egyszer levelet kapnak az új pékárukról, és maguk állíthatják be, mi érdekli őket.

Hol húznád meg a határt? Melyik adatot használnád fel, és melyiket nem, akkor sem, ha jogilag lehetne? Hogyan kérdeznéd meg magukat a vásárlókat, mit tartanak még kedvesnek?
:::
'''

D["12"] = r'''
::: {.dilemma title="Dilemma: nyitott szavazás vagy előre szűrt lista? (B – Fényudvar)"}
A Fényudvar idén közönségszavazással szeretné kiválasztani a zárókoncert fellépőjét. Az egyik terv teljesen nyitott: bárki javasolhat bárkit, és a gép csak összesíti a javaslatokat. A másik terv szerint a stáb előre kiválaszt öt fellépőt, akiket meg is tudnak fizetni, és a közönség csak közülük választhat.

A nyitott szavazás erősebb részvételt és több megosztást hozna, de fennáll a Boaty McBoatface-kockázat, és könnyen olyan név nyer, akit a fesztivál nem tud meghívni. Az előre szűrt lista biztonságos, de a bevonás létrájának alacsonyabb fokára kerül.

Melyiket választanád? Hogyan ígérnél úgy, hogy be is tudd tartani? Melyik változat illik jobban a Fényudvar „törzséhez”, és mit mondana erről Arnstein létrája?
:::
'''

D["13"] = r'''
::: {.elv title="Elv a gyakorlatban: hosszú táv – amit az ágens megspórol, azt a bizalom fizeti?"}
Az ágensek gyorsabbá teszik a munkát, és ez rövid távon jól mérhető. A nyolcadik elv azonban arra figyelmeztet, hogy a kommunikáció értéke hosszú távon dől el, olyan mutatókban, amelyek lassan változnak: hírnév, bizalom, közösség [@binet2013long]. Godin ezt a végtelen játék képével írja le: nem egy kört kell megnyerni, hanem játékban maradni [@godin2024strategy; @carse1986games]. Egy ágens, amely éjszaka is válaszol a panaszokra, megnyerheti a reggeli válaszidő-mutatót, de elveszítheti azt a pillanatot, amikor egy ember személyesen kér bocsánatot. Az átadási térképen ezért ne csak a kockázatot és a szabályozottságot nézd, hanem azt is, hol épül vagy fogy a kapcsolat.
:::

::: {.dilemma title="Dilemma: éjszakai gépi válasz vagy reggeli emberi válasz? (C – Kovászház)"}
A Kovászház online értékeléseire eddig a tulajdonos válaszolt, általában másnap délelőtt. Egy ágens éjjel-nappal figyelhetné az értékeléseket, és tíz percen belül válaszolhatna a tulajdonos hangján, a hangkorpusz alapján. A pozitív értékeléseknél ez kockázatmentesnek tűnik. A negatívaknál a vásárlók egy része éppen azt értékelné, hogy azonnal választ kap, más része viszont dühösebb lenne, ha kiderülne, hogy gép válaszolt.

Melyik értékeléstípust adnád át, és melyiket nem? Kell-e jelezni, hogy a válasz gépi? Hogyan nézne ki az a jóváhagyási lépés, amely nem öli meg a gyorsaság előnyét?
:::
'''

D["14"] = r'''
::: {.elv title="Elv a gyakorlatban: a közönség a hős – akkor is, ha nem ő a célcsoport"}
Az etikai elvek gyakran elvontnak tűnnek, amíg nem kérdezed meg, kinek a szemével nézed a helyzetet. Az első elv szerint a közönség a hős, de a célzott hirdetések és az ajánlórendszerek korában mindig van egy másik közönség is: azok, akik *nem* kapják meg az üzenetet. Anja Lambrecht és Catherine Tucker kísérletében egy semlegesen célzott, műszaki pályákat népszerűsítő hirdetést a hirdetési algoritmus kevesebb nőnek mutatott meg, mint férfinak, mert a fiatal nők elérése drágább volt [@lambrecht2019stem]. Senki sem akart diszkriminálni, mégis ez lett az eredmény. Duarte figyelmeztetése a meggyőzés eszköztárának felelősségéről [@duarte2010resonate] így kiegészül: az is felelősség, kihez nem jut el a hangod.
:::

::: {.dilemma title="Dilemma: hatékony célzás vagy egyenlő elérés? (A – Pannon Egyetem)"}
Tegyük fel, hogy az egyetem egy mérnöki szak felvételi hirdetését futtatja közösségi médiában. Az első hét adatai szerint a hirdetési algoritmus a megjelenítések 78 százalékát fiúknak mutatta meg, és a kattintásonkénti költség így a legalacsonyabb. Ha a kommunikációs csapat beállítja, hogy a hirdetés egyenlő arányban jusson el lányokhoz és fiúkhoz, a költség a harmadával nő, és ugyanabból a keretből kevesebb jelentkező érhető el.

Mit tennél? Kinek az érdeke számít itt: a jelentkezői számé, a szakmáé, amelynek több női mérnök kellene, vagy annak a lánynak, aki soha nem látja a hirdetést? Hogyan dokumentálnád a döntést, és hogyan mutatnád be a vezetés előtt?
:::
'''

D["15"] = r'''
::: {.elv title="Elv a gyakorlatban: a hallgatás is kommunikáció"}
James Grunig kiváló kommunikációról szóló kutatásainak egyik legfontosabb tanulsága, hogy a legjobb szervezetek kétirányúan kommunikálnak: rendszeresen meghallgatják a közönségüket, és a hallottak alapján maguk is változnak [@grunig1984managing]. A szövegelemzés ennek a meghallgatásnak az eszköze, de csak akkor, ha az eredmény valakinek a döntésébe bekerül. A második elv, a világkép megismerése, itt mérhetővé válik: kiderül, milyen szavakkal, milyen keretekben, milyen érzelmekkel beszélnek rólad. A buktató az, ha a hangulatgörbe a riport díszévé válik, és senki sem kérdezi meg, miért fordult meg egy hét alatt.
:::

::: {.dilemma title="Dilemma: belső jelzés vagy nyilvános válasz? (A – Pannon Egyetem)"}
Tegyük fel, hogy a heti médiafigyelés és a közösségi kommentek elemzése azt mutatja, hogy két hete egyre több negatív hozzászólás érkezik a kollégiumi körülményekről. A téma még nem jelent meg a sajtóban, és a hozzászólások egy része pontatlan. A kommunikációs csapat két dolgot tehet: belső jelzést küld az illetékes szervezeti egységnek, és vár, vagy nyilvánosan megszólal, elismeri a problémát, és elmondja, mi történik.

A nyilvános válasz felerősítheti a témát, a hallgatás viszont azt üzenheti, hogy a szervezet nem figyel. És a kérdés mögött egy harmadik is ott van: mennyire bízol a hangulatelemzés eredményében, amíg nem nézted meg kézzel a mintát?

Mit tennél először? Milyen validálási lépést végeznél el, mielőtt bármit mondasz? Kinek a hangján szólalnál meg, ha megszólalsz?
:::
'''

D["16"] = r'''
::: {.dilemma title="Dilemma: akciós poszt vagy márkatörténet? (C – Kovászház)"}
A Kovászház negyedéves marketingkerete egy lehetőséget enged. Az egyik terv akciós posztsorozat a webáruház kuponkódjával: az eredmény két héten belül mérhető lesz a forgalomban. A másik egy rövid videósorozat a kovász történetéről és a sütőmester hajnali munkájáról. Ennek hatása lassan és nehezen mérhető, de a törzsvásárlók évek óta ilyesmit kérnek.

A kuponos sorozat gyors sikert hoz, és jól mutat a negyedéves riportban. A videósorozat a márka emlékezetességét és a hovatartozás érzését építheti, de lehet, hogy semmi sem látszik belőle a következő riportban.

Hogyan osztanád el a keretet? Milyen mutatót választanál a videósorozathoz, amely nem egyszerűen a megtekintések száma? Hogyan mutatnád be a döntést úgy, hogy a lassú hatást is komolyan vegyék?
:::
'''

D["17"] = r'''
::: {.elv title="Elv a gyakorlatban: végtelen játék"}
James Carse megkülönböztetése szerint a véges játékot azért játsszuk, hogy megnyerjük, a végtelen játékot azért, hogy a játék folytatódhasson [@carse1986games]. Godin a *This Is Strategy*-ben ezt a stratégiai gondolkodás egyik alapjává teszi [@godin2024strategy]. A kommunikáció végtelen játék: nincs utolsó kampány, csak a következő, és minden kör a korábbiak bizalmára épül. Az MI-korszak legnagyobb kísértése a véges játék: több tartalom, gyorsabban, olcsóbban, kattintásra optimalizálva. A könyv nyolc elve végső soron ugyanazt kéri: döntsd el, hogy olyan kommunikátor akarsz-e lenni, aki egy-egy kört megnyer, vagy olyan, akire a közönsége évek múlva is számít.
:::

::: {.dilemma title="Dilemma: mi maradjon a te kezedben?"}
Képzeld el, hogy öt év múlva egy olyan szervezetnél dolgozol, ahol az ágensek megírják a közlemények első változatát, figyelik a médiát, válaszolnak a gyakori kérdésekre, és javaslatot tesznek a kampányokra. A vezetés azt kérdezi tőled: miért van szükség még a kommunikációs csapatra ebben a létszámban?

Írd le három mondatban, mit nem tudna elvégezni helyetted egyetlen ágens sem, és miért. Melyik a három futó eset közül az a helyzet, amelyben a legnagyobb kár lett volna abból, ha nincs ott ember? És melyik az, ahol nyugodtan átadnád a gépnek a munkát?
:::
'''

def main():
    for fajl in sorted(R.glob("[0-9][0-9]-*.qmd")):
        k = fajl.name[:2]
        if k not in D:
            continue
        s = fajl.read_text(encoding="utf-8")
        if "{.dilemma" in s:
            print("már van:", fajl.name); continue
        jel = "::: {.osszefoglalo}"
        assert s.count(jel) == 1, fajl.name
        s = s.replace(jel, D[k].strip() + "\n\n" + jel)
        fajl.write_text(s, encoding="utf-8")
        print("ok", fajl.name)

if __name__ == "__main__":
    main()
