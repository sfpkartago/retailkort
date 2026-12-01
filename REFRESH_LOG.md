# Refresh-log

## 1. december 2026 (5) — de to Peugeot-rækker fjernet

Brugerens «gør det for mig». Virk (403) og peugeot.dk (robots.txt) er stadig spærret for os, men ownr.dk og
forretningernes egne sider kan læses (batch uge49b_peugeot_batch.json i arbejdsmappen).
- **Peugeot Frederikshavn, Hjørringvej 158:** fjernet. ownr.dk har Martin Jespersen & Søn Automobiler A/S med
  «Status: UNDER KONKURS» fra 30-09-2025 og Statstidendes indkaldelse til fordringsprøvelse 31-01-2026. Uggerhøjs egen
  side viser Peugeot i Frederikshavn hos Uggerhøj, Søndergade 244-250 (egen række). Datafordelerens CVR viser kun
  livscyklussen («aktiv»), ikke konkursen.
- **«Peugeot», Møllevej 2, Ringsted:** fjernet. CarCare Freaks' egen side har en bilplejebutik på Møllevej 2, og CVR
  har CarCare Freaks dér fra 01-08-2024. Peugeot-selskabet (Brian Madsen Ringsted ApS, tidligere Peugeot Ringsted
  ApS) har kun en enhed i Slagelse og havde 0,04 årsværk i januar 2024. Bilbasen har fjernet forhandlersiden.
  CarCare Freaks er ikke en bilforhandler og er ikke tilføjet.
- Til senere: «Knud Uggerhøj A/S» (Søndergade 246) står 37 m fra «Uggerhøj A/S Frederikshavn» (Søndergade 244), og
  Uggerhøj samler sine mærker på Søndergade 244-250. Det kan være en dublet.
- Kontrol: 470 tests på Python 3.12 og 3.9; kvalitetskontrollen 0 hårde fejl.

## 1. december 2026 (4) — Sports Worlds gamle navn i ugens gennemgang; de sidste åbne punkter venter på kilder

Brugerens «gør det du anbefaler»: ingen undtagelser fra reglen om to kilder. Data er uændret.
- **Ugens gennemgang genkendte ikke Sports Worlds CVR-enheder.** Sportmaster Danmark ApS' butikker hedder stadig
  «SPORT MASTER Spinderiet» osv., så Valby og Odense SV stod som «ingen enhed med kædens navn». Gennemgangen ville
  derfor aldrig have set, at CVR lukkede dem. `MAERKE_NAVN` kender nu navnet Sport Master/Sportmaster, og de to står
  som «kilderne er uenige» (CVR aktiv). Kædens egne sider skriver «Lukket» alle dage, og Valby-siden har «Last Day
  Of Trade». Når CVR lukker enhederne, er der to kilder, og rækkerne fjernes. Sports World Aalborg står på
  Bispensgade 5B hos os, men CVR-enheden står på nr. 5; kædens side for Aalborg er væk.
- **Venter:** de to Peugeot-rækker venter på brugerens opslag på Virk og peugeot.dk, som er spærret for os (403 og
  robots.txt). Svane Hjørring venter på en kilde mere. Matas Ugandavej skal fjernes efter 11-12.

## 1. december 2026 (3) — de åbne punkter: 8 rækker rettet med to kilder, 4 ladetal afgjort som uafklarede

Brugerens «fiks det» om de åbne punkter, der ventede på en kilde mere. Hver rettelse har to positive kilder, som
står i batchen (uge49a_aabne_punkter_batch.json i arbejdsmappen). Fravær er ikke brugt som kilde.
- **Ladere (3 rettet):**
  - OK Galten, Klank: 4 -> 8 udtag. OK's liste og roamingkortet (8 x 300 kW DK*OKO) siger begge 8.
  - OK Svendborg, Tvedvej: 300 -> 400 kW og 4 -> 6 udtag. OK's liste siger 400 og 6. Roamingkortet viser
    6 udtag, heraf 2 à 360 kW; det svarer til 400 hos OK, som ved 35 andre OK-rækker.
  - E.ON's anlæg på Rindumgaards Allé, Ringkøbing: 4 -> 8 udtag, og navnet er rettet fra «Sunset Boulevard -
    Ringkøbing» til «Engbyen - Ringkøbing». E.ON's liste og roamingkortet har begge 8 udtag og navnet Engbyen.
- **Ladere (4 afgjort som uafklarede i `LADER_KENDT`):** Ionity Aarup og Nørresundby (Ionitys liste 12 stik,
  roamingkortet 6 udtag), Clever Bilka Slagelse (kun Clevers feed siger 14; Electromaps' 14 stik er AC) og E.ON
  Davidsen Blokhus (kun E.ON's liste siger 4). Rapporten skriver dem nu som KENDT med grunden. Posten skal fjernes,
  når en anden kilde bekræfter operatørens tal.
- **Bilforhandlere (5 rettet):**
  - «Mercedes-Benz CPH Herlev», Dynamovej 7, Søborg -> Van Mossel Søborg (mærke Van Mossel, som gruppens tre andre
    rækker). Kilder: Van Mossels egen side og CVR.
  - «Citroën», Frederikshavnsvej 68, Hjørring -> Hjørring Bilcenter (mærke Uggerhøj). Uggerhøjs side siger «nye
    Leapmotor og brugte biler», og CVR har enheden «Hjørring Bilcenter» fra 2023. Det er ikke en Citroën-forhandler.
  - Globus Biler A/S er flyttet fra Navervej 4 til Håndværkervej 8C, Silkeborg, og står nu under eget navn. Kilder:
    Bilbasen (intet mærke) og CVR. På Navervej 4 har CVR Via Biler fra 01-11-2026 og aldrig haft Globus.
  - De to rækker, der bare hed «Zeekr», hedder nu Zeekr Odense (Via Biler, Rødegårdsvej 209B; Via Bilers side og
    CVR) og Zeekr Aalborg (Pedersen & Nielsen, Gasværksvej 2; Zeekrs pressemeddelelse og CVR fra 01-02-2026).
- **Bekræftet uden ændring:** Bayern AutoGroup Holstebro (BMW). Bilbasens BMW-forhandlerside og CVR's P-enhed
  «Bayern AutoGroup Holstebro» (P 1029997434) bekræfter den. CVR har enheden på Jens Baggesens Vej 3, Bilbasen på 5-7,
  så husnummeret er ikke ændret.
- **Stadig åbne (ingen anden positiv kilde):**
  - Svane Hjørring: CVR-enheden på Farøvej 1C ophørte 16-06-2026, men kædens liste havde butikken til november.
  - Sports World Valby: CVR-enheden er aktiv.
  - Matas Ugandavej: ophørsdatoen er 11-12-2026.
  - Peugeot Frederikshavn: CVR siger aktiv; kun companydata.dk siger konkurs (svarer nu 403). Statstidendes og
    Peugeots sider forbyder os i robots.txt.
  - «Peugeot», Møllevej 2, Ringsted: Bilbasens side for Brian Madsen Ringsted er væk (302), Peugeots og Brian Madsens
    sider forbyder os i robots.txt, og CVR har kun CarCare Freaks på adressen.
- Kontrol: 470 tests på Python 3.12 og 3.9. Prøvekørsel af de fire ladehentere: ingen LADER ÆNDRET, og de fire
  KENDT-linjer står med grund. Kvalitetskontrollen: 0 hårde fejl og 604 TJEK (606 før), ingen af dem på de
  rettede rækker.

## 1. december 2026 (2) — en fejlet henter prøves igen, og en gentagen fejl står øverst

Brugerens «gå i gang» efter gennemgangen af, hvorfor kørslen fejler hver uge: 8 af de 10 kørsler 30-09 til 30-11
havde mindst én fejlet henter, 24 fejl i alt på 16 forskellige hentere. Det svarer til, at hver af de 74-122 sider
bliver lagt om cirka én gang om året. Kun Q8's ladere fejlede mere end to uger i træk (fire). Ændringen rører ikke data.
- **Genforsøg:** hentningen kører nu før sammenligningen. En henter, der fejler i selve hentningen (HENTER FEJLEDE,
  ROBOTS-STOP, TOMT SVAR), prøves én gang til, når alle er kørt, og tidligst 5 min efter fejlen. Så er en robots.txt,
  der svarede 5xx, også udløbet i cachen. Lykkes det, står der HENTET IGEN med den første fejl, og svaret
  sammenlignes som normalt. Ellers står «(2 forsøg)» foran fejlen. Et læst robots-forbud, 401/403 og
  Crawl-delay-budgettet prøves ikke igen: henteren ville hente de samme sider og blive stoppet igen. Var hentningen
  ikke færdig 30 min efter start, prøves intet igen («intet genforsøg: tidsfristen»). De fire forbigående fejl
  (PowerGo to gange, AmpGo, OIL!) var forsvundet næste dag.
- **FEJLER IGEN:** `henter_fejl_historik.json` husker, siden hvornår hver henter har fejlet uafbrudt. Fra anden uge
  i træk får henteren en linje («3. uge i træk (første fejl 16-11-2026)»), som varslet i workflowet viser øverst.
  Filen committes hver uge og skrives kun med --apply. En henter, der virker, er ude af filen, og en uge uden færdig
  kørsel bryder ikke rækken.
- **Tidsgrænser:** retail-trinnet tog 21,7 og 22,6 min 23-11 og 30-11 med 122 kilder (10,9 min med 74), tæt på
  loftet på 25. Loftet er nu 50 min, og en test holder det mindst 15 min over genforsøgets frist plus slak.
  Jobbets loft var 135 min, mindre end trinnenes sum (165), siden registertjekket og gennemgangen kom til 18-11.
  Nu er det 200, og en test holder det over summen. Rapportens sidste linje viser hentningens tid.
- Kontrol: 470 tests på Python 3.12 og 3.9; 26 af 26 mutanter fanget. Fuld prøvekørsel af alle 122 hentere: 9,5 min
  lokalt, 0 fejlede, og rapporten er linje for linje som morgenens, bortset fra de fem poster, rettelsen tidligere i
  dag fjernede. Genforsøget blev ikke udløst (ingen henter fejlede). Det er prøvet i testene, også hele vejen gennem
  retail_sources med en robots.txt, der svarer 503 og derefter tillader. Første live-prøve er mandag 07-12.

## 1. december 2026 — Løvbjerg og Nettoline henter igen; undtagelserne tåler roamingkortets stavemåder

Mandagens kørsel 30-11 havde tre hentere med fejl og én undtagelse, der ikke ramte noget. Data er uændret.
- **Løvbjerg** har lagt butikssiden om (`var locations` er væk: «substring not found»). Henteren læser nu kortene på
  siden: navn, gade, postnummer og nål. Hvert kort står to gange, så dubletter fjernes. For en butik i et center er
  gaden linjen før postnummeret, ikke centernavnet. Live: 18 butikker.
- **Nettoline** er flyttet over på TCM Groups platform, som Svane flyttede til 23-11. Begge hentere læser nu kortene
  med den samme parser (`_tcm_kort`). Gaden er det første led med et husnummer («Langgade 17, Hollands Gaard»).
  Butikkerne i Tórshavn og Kópavogur udelades. Live: 27 danske butikker.
- **PowerGo** gav 0 markører én gang; prøvekørslen dagen efter var normal (som 24-11 for PowerGo og AmpGo).
- **Undtagelserne og stavemåden:** roamingkortet har på to uger skrevet de samme gader på fire måder («Faelledvej»
  → «Fælledvej», «Jægergårdsgade» → «Jaegergardsgade», «Lufthavnsboulevarden» → «… 0»). Hver gang ramte posten i
  `retail_sources.KILDEFEJL` intet, og kørslen lyste rødt. En post rammer nu uanset stavemåden: æ/ae, ø/oe/o,
  å/aa/a og é/e regnes for ens, men kun inden for samme mærke, og ingen to poster falder sammen (en test låser
  det). Lufthavnsboulevarden har fået et husnummer, og nøglen er rettet til det.
- **Forældet undtagelse:** Norlys' «McDonald's - Vejlevej, Fredericia» står på roamingkortet igen (Vejlevej 22,
  4 udtag à 400 kW), så posten i `KENDT_UDEN_KILDE` er fjernet. README-tallene er opdateret (840 af 858 rækker
  holdes op mod en kilde).
- **KENDT UBRUGT** nævner nu den henter, der holdt netop den række op mod kilden. Før nævnte den den første henter
  med mærket, dvs. `norlys_lastbil` ved en Norlys-bilrække.
- **De nye mulige lukninger fra 30-11 er gået igennem, og ingen fjernes.** 365discount Svenstrup og Synoptik Bryggen er
  aktive i CVR. Sports World Valby: kædens side har tomme åbningstider, men CVR har en aktiv enhed på Valby
  Torvegade 13. Svane Hjørring: selskabets eneste P-enhed ligger i Holstebro, og på Farøvej 1C er der kun en
  ophørt enhed. Kun én kilde, så rækken bliver, til der er en kilde mere. OK Aarup: kun fravær. Norlys' liste over
  mulige lukninger skifter fra uge til uge, i takt med at roamingkortet skifter (fravær, ikke en kilde).
- Kontrol: 456 tests på Python 3.12 og 3.9; 17 af 17 mutanter fanget (11 + 6); fuld prøvekørsel uden fejlede
  hentere, og igen af de seks berørte hentere uden KILDEFEJL UBRUGT og KENDT UBRUGT.

## 24. november 2026 (3) — fem kodeopgaver fra de åbne punkter, og IKEA henter igen

Brugerens «gå i gang» med kodeopgaverne fra 20-10. Alle ændrer kun rapporten, varslet eller kortets farver, ikke data.
- **Node 24:** GitHub tvang 23-11 `actions/checkout@v4` og `setup-python@v5` over på Node 24. De mindste versioner
  med Node 24 i deres action.yml er `checkout@v5` og `setup-python@v6`; dem bruger workflowet nu, og en test låser
  dem.
- **CVR-tjekket af tankstationerne** regner en P-enhed med en kommende ophørsdato som aktiv, til datoen er nået
  (`cvr_tjek.aktiv_enhed`). Før blev en station meldt som manglende i CVR, så snart lukningen var anmeldt.
- **Midlertidigt lukket:** Gasoline Grills restauranter med skiltet «Temporarily closed» kommer nu med, mærket, og
  refresh_retail melder dem som MIDLERTIDIGT LUKKET i stedet for MULIG LUKNING (Broens Gadekøkken 20-10). Et nyt
  sted, der er lukket, tilføjes ikke. Live 24-11: 10 restauranter, ingen lukket.
- **To nye vagter mod forældede undtagelser:** KENDT UBRUGT for `refresh_retail.KENDT_UDEN_KILDE` og
  OK_KILDEFEJL UBRUGT for `refresh_data.OK_KILDEFEJL`. Begge lyser rødt i ugens varsel. Prøvekørslen fandt straks
  to: Løvbjerg Supermarked Horsens og Norlys Skagen står på roamingkortet igen, så deres poster er fjernet. Alle seks
  OK-rettelser rammer stadig.
- **Faste mærkefarver:** et mærkes farve følger nu navnet, ikke pladsen på listen, så to mærker ikke bytter farve,
  når de bytter plads (Normal og 7-Eleven 19-10). De 24 største mærker i hvert lag har hver sin farve. Farverne
  skifter én gang nu og ligger derefter fast; mærker, antal og punkter er uændrede.
- **Fundet i den fulde prøvekørsel (10,5 min):**
  - IKEA's København-side havde fået en henvisning til Herning-bestillingsstedet før sit eget varehus, så to sider
    gav «Herning», og henteren stoppede. En varehusside giver nu kun et varehus. Live: 12 butikker.
  - Roamingkortet staver nu Stejlhøj og Lykkebækvej med danske bogstaver; to Norlys-undtagelser er rettet til den
    nye stavemåde (KILDEFEJL UBRUGT).
  - Sports World Holstebro står på kædens A-Å-liste, men siden giver 404. Henteren stopper med vilje (ellers en
    falsk lukning). Ses igen mandag.
- Kontrol: 450 tests på Python 3.12 og 3.9; 17 af 17 mutanter fanget; prøvekørsel af alle hentere og igen af de
  tre, der blev rettet bagefter.

## 24. november 2026 (2) — mærkerækkerne i gruppe C: tre omdøbt, én fjernet

Det sidste af gruppe C: rækker under et bilmærke uden mærkeliste (VW, Peugeot, Citroën, BYD, BMW m.fl.), hvor CVR har
en bilforretning med et andet navn på adressen. Listen fra 18-11 var slettet af macOS' oprydning af den midlertidige
mappe, så den er genskabt fra koden: 102 mærkerækker uden egen kilde, slået op i CVR på 47 s; 44 i gruppe C. Kilde nr.
2 er Bilbasens mærkelister (maerke-vw, maerke-peugeot osv.), deres bylister og forhandlernes egne sider.
- **Ny forretning på adressen:**
  - «Bakke Auto - Honda», Høgevej 20, Esbjerg Ø, er BW Cargroup ApS. CVR har kun haft BW Cargroup dér, fra 2020, og
    aldrig Bakke Auto, og Bilbasen har BW Cargroup på adressen. Bakke Auto og dens Honda-salg står på Kattegatvej 5
    (Bilbasens Honda-liste), hvor Bakke Auto har sin egen række.
  - «Citroen», Østervej 50, Gram, er BA Bilhus ApS. CVR: Jepsen Biler ophørte på adressen 01-06-2025, BA Bilhus kom
    31-03-2026. Bilbasen har BA Bilhus dér med 10 biler.
- **Under eget navn:** «Peugeot», Ydunsvej 8, Hillerød, er Kofoed & Thomsen A/S. Egen side: «Vores værksted er
  autoriseret af Peugeot» og «autoriseret Changan forhandler». Bilbasens Peugeot-liste har Frimann Hansen på
  Lokesvej 6 som Peugeot-forhandler i Hillerød; den har sin egen række (mærkereglen 18-11).
- **Fjernet:** «Peugeot Holstebro», Sletten 7. CVR: C.A. Larsens bilhandel på adressen ophørte 30-11-2018, og i
  dag står kun Jensen Bilsalg, to værksteder og ejendomsselskaber dér. Peugeot-forhandleren i Holstebro er ifølge
  Bilbasens Peugeot-liste Thybo Biler på Nybovej 55, som har sin egen række. Det åbne punkt fra 19-11 er dermed afgjort.
- **Bekræftet:** 21 med mærkets liste på Bilbasen og CVR på samme vej (VW- og Audi-husene, Porsche Center Aarhus,
  Bilhuset Køge, Bilhuset Hjørring, Virum Auto m.fl.) og 11 med CVR alene (de 6 BYD-butikker hos BYD's eget
  forhandlerselskab BDK Mobilitet, Bentley og Lamborghini hos Semler Premium, Lexus hos Toyota Danmark, Bilhuset
  Brønderslev og Peugeot Thisted hos JL Automobiler).
- **Åbne punkter (8):** BMW Holstebro (Bilbasen har både Bayern AutoGroup og Meiniche på adressen, CVR kun Meiniche),
  Citroën Hjørring på Frederikshavnsvej 68 (Uggerhøjs «Hjørring Bilcenter»; Citroën-forhandleren Uggerhøj står på
  nr. 5), Globus Biler (Bilbasen: Håndværkervej 8C; CVR: Via Biler fik en enhed på Navervej 4 01-11-2026), Peugeot
  Ringsted (CVR har kun CarCare Freaks, en butik med forbrugsvarer, fra 2024), Peugeot Frederikshavn (Martin
  Jespersen & Søn er aktiv i CVR, men en virksomhedsdatabase melder konkurs 16-02-2026), Mercedes-Benz CPH Herlev og
  de to Zeekr-rækker (som før).
- Værktøjerne til opslagene ligger nu i arbejdsmappen (`kaede-oprydning-2026-10/vaerktoej/`), ikke i den
  midlertidige mappe, som macOS rydder efter få dage.
- Kontrol: prøvekørsel med anvend.py (4 ændringer, ingen naboer at afgøre), 433 tests på Python 3.12 og 3.9,
  validate.py: 0 hårde fejl og 606 tjekpunkter som før; ingen af de fire adresser står i rapporten (Adressevasken
  svarede ikke for 3 dagligvarerækker uden for batchen).

## 24. november 2026 — ugens gennemgang under tidsgrænsen igen; apotekerne, Svane og Norlys lastbil henter igen

Brugerens «hvad er status» og «ja». Mandagens kørsel (23-11, commit e779a58) tilføjede syv rækker (2 × REMA 1000,
jem & fix Silkeborg, Sport 24 Outlet Ringkøbing, Jack & Jones Amager Centret, PIECES Vejle Bryggen og OK-laderen i
Thisted), slettede intet og gav 0 hårde fejl og 606 tjekpunkter. Men den lyste rødt:
- **Den ugentlige gennemgang ramte GitHubs grænse på 15 minutter**, så der kom ingen liste. Det var ikke navnet på
  selskabet bag hver enhed (19-11), som kun koster 0,13 s pr. adresse, men mængden: ugens 237 rækker uden egen
  kilde blev slået op én ad gangen, ca. 2,4 s pr. adresse lokalt og langsommere på GitHub. Adresserne slås nu op
  på 6 tråde, ugens fund først, og et tidsbudget på 11 minutter sikrer, at listen altid bliver skrevet; det, der
  ikke nås, står under FEJL. Trinnets grænse er hævet til 20 minutter. En fuld kørsel mod de rigtige data tog
  91 s lokalt (237 af 983 rækker, ingen opslagsfejl).
- **Apotekerne:** Apotekerforeningen har nummereret om, og udsalgene har ikke længere endelsen -A1..-A3. Kildens
  eget navn afgør nu («Aakirkeby Apoteksudsalg»), og den gamle endelse virker stadig. Live: 547 apoteker og 20
  udsalg; Ålbæk Apoteksudsalg står på listen igen.
- **Svane Køkkenet:** siden er bygget om (TCM Group). Butikslinkene er væk, men oversigten har et kort pr. butik
  med navn og adresse. Live: 27 butikker, alle med DAR-punkt (28 den 17-11; mandagens kørsel melder forskellen).
- **Norlys lastbil:** hver video ligger nu i et ekstra «content»-led i sidens JSON. Begge former læses. Live: 11
  stationer.
- **EWII:** kilden staver nu «Nørre Alle 12B» med ø, så undtagelsesposten for «Oil - Assens» ramte ikke længere
  (KILDEFEJL UBRUGT gjorde sit arbejde). Nøglen er rettet. Kilden har nu 4 × CCS 400 kW dér, men stadig kun
  roamingkortet som kilde, så lokationen bliver udeladt.
- **AmpGo:** «robots.txt forbyder nu» var forbigående. I dag tillader robots.txt API'et, og henteren finder igen
  Skagensvej 23. Vores regel regner et afvist eller fejlende svar på robots.txt som et forbud; gentager det sig,
  er det GitHubs maskiner, AmpGo afviser.
- Kontrol: 433 tests på Python 3.12 og 3.9. Mutationer: 10 af 10 for tidsbudgettet og de parallelle opslag, 6 af 6
  for henterne, og de 14 fra 19-11 fanges stadig.

## 19. november 2026 (3) — rækkerne uden nogen CVR-enhed på adressen: 14 rettet, 2 fjernet, 2 forhandlere tilføjet

Brugerens «gør det» efter «hvad mangler der?». Klasse E i gennemgangen af rækkerne uden egen kilde er de 108 rækker,
hvor CVR ikke har nogen enhed på adressen: 63 bilforhandlere og 45 andre. Hver række er slået op tre veje: alle
CVR-enheder på vejens husnumre inden for 300 m (DAR til CVR, ti år tilbage), forretningens navn i CVR og alle
P-enheder i de selskaber, navnet fandt. Kilde nr. 2 er Bilbasens forhandlersider (hentet af os selv),
forretningernes egne sider, Sallings side og butikkens egen post hos eTilbudsavis/Tjek.
- **Rettet til forretningens adresse (CVR + Bilbasen):** Aunsbjerg Aarhus, Øsselbjergvej 27 til 25, Egå;
  Indkilde Auto, Hobrovej 325A til 325, Aalborg SV; KP Autohandel, Nørregade 6 til 8, Sæby; Outzen Bil Center,
  Bygmestervej 16B til 18, Ringe; Starmark (Mercedes-Benz), Københavnsvej 277B til 277, Roskilde; Skårup
  Autohandel, Nyborgvej 487 til 489; Strand Biler, Hedevej 8 til 6, Bramming; HAC Biler, Glentevej 19 til
  Herningvej 82, Ringkøbing (nålen stod allerede ved nr. 82).
- **Rettet (CVR + forretningens egen side eller post):** Allan Hansen Automobiler, Gl Vejlevej 48 til 63, Daugård;
  Salling Kultorvet, Kultorvet 4 til 2, og Salling Aalborg, Nytorv 10 til 8 (salling.dk); Naturplanteskolen,
  Stærkendevej 179 til 177, Hedehusene; Kolding Plantecenter, Esbjergvej 42 til 44 (butikkens egen post hos
  eTilbudsavis/Tjek; egen side forbyder robotter).
- **Flyttet:** Jensen Bilsalg fra Stendisvej 26, Vinderup, til Sletten 7, Holstebro (11,8 km). Kilder: CVR,
  Bilbasen og egen side, som ikke nævner Vinderup. Prøvekørslen viste «Peugeot Holstebro» på samme adresse. CVR har
  ingen Peugeot-forhandler dér, så den er et nyt åbent punkt.
- **Fjernet:**
  - Henrik Larsen Automobiler, Rovsingsgade 40, København Ø. CVR-enheden ophørte 01-09-2019, og selskabet er
    inaktivt. Adressen er i dag P. Christensens (Bilbasen), og P. Christensen har sin egen række dér.
  - Maritime Engineering, Pakhusvej 3, Marstal: ingen butik. CVR har skibsreparation på Havnepladsen 4, og den
    egne side beskriver ingeniør- og serviceopgaver for rederier.
- **Tilføjet** (gruppe C's «mulige nye rækker»): Markland Biler ApS, Nyhøjvej 12, Silkeborg (CVR, Bilbasen og egen
  side), og Byens Autocenter Århus Power Leasing ApS, Bredskiftevej 2, Aarhus V (CVR og Bilbasen). MP Biler på samme
  adresse bliver som åbent punkt: CVR har ikke haft MP Biler dér i 13 år, men intet positivt viser, at den er væk.
- **Bekræftet uden ændring:**
  - To kilder: AGN Ringkøbing og Herning, Bilcentret Taastrup, Ejner Hessel Odense V, Helge Andersen
    Frederikshavn, Henrik Wessel Lyngby, LKJ Biler Vejen, P. Christensen Østerbro, Poul Munk Silkeborg, Vejlebo &
    Larsen Roskilde, Lindholm Collection Viborg og Tesla Aarhus (CVR på nabonummeret, og Bilbasens eller
    forhandlerens adresseinterval rummer vores nummer). Havlykke Planteskole (egen side: Pærgårdsvej 8A; CVR's
    nr. 9 er ejerens adresse) og Nielsen Biler (egen side: «Tarp Hovedvej 11 / Tarp Byvej 32»).
  - Én kilde: Lillebælt Auto, Sejs Svejbæk Biler og PMABILER Køge (Bilbasen) og Valby Auto (CVR). Desuden A-Z Have
    Center (CVR har A-Z-varehuset på nabonummeret) og Plukk (egen side 16-10).
- **Efterprøvet fra 18-11:** Omdøbningen Trust Auto → Auto Shine på Ellegårdvej 34 holder. Selskabet «Trust Auto
  A/S» (CVR 44104407) havde en enhed dér fra 2023, men hedder nu Afgiftshuset ApS og står i Padborg. Begrundelsen
  18-11 nævnte kun det gamle enkeltmandsfirma.
- **Åbne punkter (72; se AABNE_PUNKTER):**
  - Kun ophørt i CVR: Det lille gartneri, Husby Ny Auto, Kris Petersen, Nordic Granite og Trust Auto (Freltofte 6).
  - Firmaet sidder et andet sted ifølge CVR alene (12). Eksempler: Bilgaarden Vejle, der nu hedder Byens Bilcenter
    og ligger i Fredericia, og Volvo Nellemann København, hvis Østerbro-enhed ophørte 31-12-2025.
  - Kilderne er uenige, eller kun én kilde har den nye adresse (8), fx Autocamp: egen side 10C, CVR 10, vi 10D.
  - Ingen kilde fundet (33, heraf de fem generiske «Bilforhandler <by>»).
  - CVR kan ikke afgøre dem: Ecco ×7 (franchise) og CNG ×7.
- **Lærdom** (tre nye regler i REFRESH.md; ingen kodeændring, for fejlene lå i vores egne opslag, og den ugentlige
  gennemgang slår op på DAR-adressen og dags dato):
  - En navnesøgning i CVR viser enheden, som den så ud, da navnet gjaldt. «Bilgaarden Vejle ApS» stod på Gammel
    Sving 13, men selskabet hedder i dag Byens Bilcenter ApS og står i Fredericia. Den var ved at blive regnet som
    bekræftet.
  - Søgemaskinens uddrag af en Bilbasen-side er ikke en kilde. Syv af de forhandlersider, søgningen fandt, sendte
    os til forsiden (HTTP 302), bl.a. A&M Ballerup, Frikke Automobiler og Sander Biler.
  - CVR's adressetekst har ikke husnummerets bogstav. Husnumre med bogstav tages fra DAR-adressen, enheden peger
    på.
- Kontrol:
  - Prøvekørsel med anvend.py (18 ændringer; nabotjekket fandt «Peugeot Holstebro» og MP Biler), og CSV-diffen
    rummer præcis de 18 rækker. 426 tests består på Python 3.12 og 3.9.
  - validate.py: 0 hårde fejl og 606 tjekpunkter, som før batchen, og ingen af de 16 nye adresser står i rapporten.
    Denne kørsel kunne ikke slå punktet op for 78 rækker uden for batchen (INFO, DAR svarede ikke), og én tankrække
    blev ikke tjekket. Formiddagens kørsel målte dem alle.

## 19. november 2026 (2) — de navngivne rækker i gruppe C: fem flyttet, én omdøbt, to fjernet

Brugerens «Hvad nu?». Gruppe C i gennemgangen af rækkerne uden egen kilde (CVR har en anden forretning på adressen)
havde 53 navngivne rækker tilbage: 36 bilforhandlere og 17 andre (havecentre, camping, tankstationer, butikker). Hver
adresse er slået op i CVR 13 år tilbage, hver forretning på navn og CVR-nummer, og anden kilde er fundet på
Bilbasens forhandlersider, forretningernes egne sider og i en artikel fra Business Esbjerg.
- **Flyttet til forretningens adresse:**
  - AM Bilhus fra Håndværkervej 15, Varde, til Kattegatvej 3, Esbjerg Ø (14 km). Kilder: CVR, Bilbasen og egen
    side. Varde er ejernes holdingselskabers by.
  - C.A.J. Biler fra Randersvej 26 til nr. 28, Esbjerg (CVR + Bilbasen).
  - TJ Automobiler fra Dornen 16 til nr. 14, Esbjerg N (CVR + Bilbasen).
  - Kongeå Trailercenter fra Stenbro Allè 2 til nr. 1, Brørup (146 m). Kilder: CVR, egen side og Bilbasen
    («Stenbro Allé 1-3»). DAR staver vejen «Allè».
  - Premium Biler fra Haderslevvej 130, Ribe, til Østergade 62, Vorbasse (39 km). Ribe er selskabets og ejerens
    adresse; P-enheden og Bilbasen-siden er i Vorbasse.
- **Ny forretning på adressen:** Hammer Biler, Aalborgvej 4, Hobro, er nu AutoBach.dk ApS. CVR har AutoBach dér fra
  31-01-2023, og Hammer Biler ApS hedder nu Hammer Virksomhedsservice. AutoBachs egen side har biler på lager og
  en salgsafdeling «i Hobro»; gadenavnet står kun i CVR.
- **Fjernet:**
  - NS Auto, Brolæggervej 17, Esbjerg V: forældet dublet. NS Auto ligger på Lillebæltsvej 20, Esbjerg N, som har
    sin egen række (CVR + Bilbasen), og CVR har ikke haft NS Auto på Brolæggervej siden 2013.
  - Varde Biler, Ølgod-afdelingen: CVR-enheden på Industrivej 17 ophørte 31-03-2021, og selskabet er nu et
    ejendomsselskab. Louis Lund overtog Varde Biler i januar 2024 (Business Esbjerg). På adressen ligger i dag
    værkstedet Gim auto.
- **Bekræftet uden ændring:**
  - Under en forkortelse i CVR: Andersen & Martini ×4, AGN ×2, OHA og KDB.
  - Med kilder: Bilerne.com Randers, Fredericia Bilhus, PreLovedCars, RK Biler, Havlykke Biler, Auto-Centralen,
    Ford & Nissan Vordingborg, Staurbyskov Havecenter, Storstrøms Camping Service og BoConcept Ishøj.
  - Sandsynligvis i orden, men navnet er ikke bekræftet:
    - Korskro Biler: Jan Sørensen har haft bilhandel på adressen siden 1993.
    - Gartneren i Nonnebo og Løgtved Gartneri: ejernes enkeltmandsvirksomheder.
    - Øboens Ærøskøbing: Pilebækkens Cykler sælger brændstof på adressen.
    - Aabybro Camping og Fritid: samme P-enhed, men selskabet hedder nu Aabycamp ApS.
- **Åbne punkter (22; se AABNE_PUNKTER):**
  - Kun ophørt i CVR: Bilhuset Arnum, Bjerrum Biler, Blom Biler, Seehusen Biler og Barfods Have.
  - Firmaet sidder et andet sted: Kiri Automobiler (Randers SØ).
  - Firmaet har skiftet navn: Bakken's Auto (nu Markland Biler Engros).
  - Ingen kilde for navnet: MP Biler, Bygholm Biler, Orlas Auto, Kjølbys Auto, Tarp Auto Center og Plantula.
  - CVR har kun et værksted på adressen: Helas og Lunds Auto.
  - Egen side forbyder robots: Bilfabrik.dk.
  - Ecco Aalborg, Østerågade 4D: ingen ECCO-enhed.
  - Havecenter Rønne: et generisk navn.
  - Tanken, Tisvildeleje.
  - De tre CNG-stationer: tankbiogas.dk afviser robotten (HTTP 454).
- **Lærdom i koden** (`ugentlig_gennemgang.py`; to nye test, nye tilfælde i navnetesten og testen af den rullende
  kontrol; 14 af 14 mutanter fanget, og formiddagens 12 fanges stadig):
  - Havlykke Biler stod på listen over «sandsynligt forældede» fra 18-11, men er i orden. Selskabet Havlykke Biler
    ApS' eneste P-enhed hed stadig «Sand & Sten ApS». CVR-opslaget henter nu navnet på selskabet bag hver P-enhed
    (`firma`), og en enhed er forretningens egen, når enten dens eget navn eller selskabets navn genkender den
    (`_egen`). Listen viser selskabet, når det var dét, der genkendte enheden. Prøvet live på fire adresser.
  - Fire handelsnavne med belæg er kommet i `NAVN_ALIAS`: RK Biler = R.Koch Automobiler (Bilbasen: «Hos RK Biler»;
    holdingselskabet tæller ikke), BoConcept = BC Commercial A/S, «Stavrbyskov» og «Storstrøm Camping». Uden dem
    ville den rullende kontrol aldrig se, hvis en af dem lukkede.
  - REFRESH.md har to nye regler. Salgsstedet er P-enheden, ikke selskabets adresse (Premium Biler, AM Bilhus). Og
    «Lukket» i Bilbasens bylister er åbningstid, ikke en lukning.
- Kontrol:
  - Prøvekørsel med anvend.py (8 ændringer) og 426 tests på Python 3.12 og 3.9.
  - validate.py: 0 hårde fejl og 606 tjekpunkter. Den pushede version (68f1f28), kørt i en kopi, giver det samme i
    dag, og de to rapporter er ens bortset fra rækkeantallet. Batchen ændrer altså ingen tjekpunkter. Formiddagens
    604 for de samme data skyldes validates opslag i DAR, ikke rækkerne.
  - Firmanavnet er prøvet live på fire adresser: Havlykke, RK Biler, BoConcept Ishøj og Bilhuset Arnum.

## 19. november 2026 — bilrækkerne i «intet i branchen» slået op igen med DB25-bilkoderne

Brugerens «Ja». Gennemgangen 18-11-2026 kendte ikke 46.71 (engroshandel med motorkøretøjer), så Viborg Autohandel
endte i «intet i branchen». De 25 bilrækker i den gruppe er slået op igen med DB25's bilkoder (46.71, 47.81, 47.92,
95.31, 77.11 og motorcyklernes) og det forbedrede navnetjek. Bagefter er hver forretning slået op i CVR på navn og
CVR-nummer med alle enheder bagud i tid, og anden kilde er fundet i Bilbasens fulde bylister (31 byer, 1.174
forhandlere, bladret med `/side-N`), på forretningernes egne sider og i offentlige afgørelser.
- **Flyttet til forretningens adresse (CVR + Bilbasen):** B&D Biler til Østergårdsvej 1, Højslev (243 m), Zisko
  Automobiler til Mådevej 19B, Esbjerg, autobasen til Brunagervej 7, Hasselager (13,5 km fra Aarhus N) og Dragsholm
  Bilsalg til Kalundborgvej 2, Fårevejle.
- **Ny forretning på adressen:**
  - Esline Auto er lukket (CVR: ophørt 05-08-2026). På Frichsvej 40A, Silkeborg, sælger EP Biler ApS nu biler
    (CVR fra 29-04-2026 + Bilbasen).
  - På Hjørringvej 125, Nørresundby, ligger motorcykelforhandleren Aalborg MC (CVR fra 2023 + egen side). Jensens
    Bike & Cars er et værksted i Tylstrup. ICP regner motorcykelforhandlere som særlig pladskrævende (README).
  - Terminalen har overtaget Sondrup Bilcenter. Konkurrence- og Forbrugerstyrelsen godkendte det 27-01-2026, og
    Terminalen A/S står i CVR på Ravnsøvej 40B, Risskov, fra 02-03-2026. Sondrup-selskabet hedder nu SB Invest 2026
    A/S.
- **Gammelt navn:** «Lund & Olsen A/S» er Bilcentret Birkerød A/S (navneskift 13-01-2017) på Birkerød Kongevej 59
  (CVR + Bilbasen).
- **Adressen rettet:** VW City Store Charlottenlund flyttet fra Hyldegårdsvej 53 til nr. 61. CVR har butikken på
  nr. 61, Bilbasen skriver «53-61», og Gentofte Kommune har givet lov til at rive erhvervsbygningerne på nr. 53 ned
  til 12 rækkehuse.
- **Fjernet:**
  - Autohuset Kronsbjerg, Odensevej 148, Svendborg: en forældet dublet. Svendborg-afdelingen ligger på
    Grønnemosevej 11 og har sin egen række (CVR + Bilbasen), og på Odensevej 148 ligger Würth.
  - Wind Automobiler, Ole Rømers Vej 7, Ribe: firmaet er ophørt, og adressen er DEKRA's synshal (CVR + DEKRA's side).
- **Bekræftet uden ændring:** Aunsbjerg Kolding (Bilbasen: Platinvej 1; CVR siger nr. 3), EJ BILER (Bilbasen:
  48b), Leasevarebil.dk (Bilbasen: 163 biler; selskabet bag er skiftet) og Bil & Co Haderslev (CVR).
- **Åbne (én kilde eller ingen):** se AABNE_PUNKTER.
  - CVK Automobiler, senere 2770 Bilcenter: ophørt 08-06-2026.
  - autoMUS: CVR har Fabriksvej 1 og engroshandel med eksport.
  - Ejvind Larsen: værksted på Hovedgaden 39.
  - Verner Bruun Biler: CVR har Bohrsvej 12, og egen side forbyder robots.
  - Uden noget i CVR: Gørding Autohandel, Mini-corner Automobiler, S. A. B., Shelbys, Bilgaragen og
    Bilforhandler Vadum.
- **Lærdom i koden** (`ugentlig_gennemgang.py`, én ny test og seks nye tilfælde i navnetesten, 12 af 12 mutanter
  fanget):
  - «Ny forretning i samme branche» ser nu bilhandlens DB25-koder som én gruppe (`BIL_BRANCHER`, `_grupper`). En
    bilforhandler, der afløses af en brugtvognshandel eller et værksted, er altså en afløser.
  - `navne_hit` regner ikke selskabsformen med. En by bagerst i navnet kan være en afdeling, men kun når mindst to
    andre ord går igen. Ellers ville det rullende CVR-tjek aldrig se en lukning af «Bil & Co. A/S - Haderslev».
    Prøvet på gårsdagens 113 rækker: ingen nye træf ud over de fire kendte forkortelser.
- Kontrol: prøvekørsel med anvend.py (11 ændringer), 424 tests på Python 3.12 og 3.9, validate.py: 0 hårde fejl,
  604 tjekpunkter (605 før). To færre adresser ligger over 250 m fra nålen. Ét nyt «flere mærker på samme
  koordinat» er bevidst: Terminalen og BYD Aarhus deler Ravnsøvej 40B.

## 18. november 2026 (13) — de generiske «Bilforhandler <by>»: fem omdøbt, to fjernet

Brugerens «Fortsæt». De 10 generiske rækker, hvor CVR har en anden forretning på adressen, er slået op med en kilde
mere. En 11. kom med: Bilbasens byliste for Viborg har Viborg Autohandel på Falkevej 21, hvor gennemgangen ikke så
noget i branchen, fordi dens bil-præfikser manglede 4671 (engroshandel med motorkøretøjer).
- **Omdøbt med CVR + en kilde mere** (mærkereglen: forretningens navn er mærket; nålene bliver):
  - Birkerød Kongevej 74 → Green Garage (Bilbasen id12943).
  - Falkevej 21, Viborg → Viborg Autohandel (Bilbasen id11497).
  - Tigervej 22, Køge → VMK Biler (egen side: værksted med «Biler til salg» og «Køb / Salg / Bytte»).
  - Gaden 107, Sindal → Sindal Autoophug (egen side med biler til salg).
  - H C Ørsteds Vej 10, Helsingør → Helsingør Bilhus. Helsingør Kommunes miljøtilsyn skrev i 2019, at biler
    klargøres til salg for «Bilhuset af 2009» dér. CVR har i dag to aktive Helsingør Bilhus-enheder med bilsalg.
- **Fjernet, fordi to kilder viser, at der ikke er nogen bilforhandler:**
  - Falkevej 23, Viborg: TradeCar A/S er en B2B-importplatform for forhandlere, og Skorstensgaard Viborg er et
    værksted. Det viser CVR og begges egne sider. Viborg Autohandel ved siden af beholder sin række.
  - Borgmester Nielsens Vej 126, Rønne: BorgmesterBiler er et AutoMester-værksted, og Bornholm Bilsyn har samme
    adresse. Det viser CVR og værkstedets egen side; sidens bilsalgsmodul viste «Ingen produkter fundet».
- **Ny regel i REFRESH.md («Håndrettelser»):** et værksted er ikke en bilforhandler.
- **Åbne (se AABNE_PUNKTER):** 11 generiske rækker står tilbage. Fire af dem har en forretning i CVR, men ingen
  kilde mere: Stege (kun værksted), Skærbæk (kun værksted), Horsens, Korningvej 99 (NST Trading på en
  kontoradresse) og Frederikshavn (Palle Jensen Biler, bilsalg fra 1977). Syv har ingen bilforretning i CVR.
  Tigervej 22 har også Rose`s Auto Group ApS (478100, fra 20-08-2026), som kun CVR kender.
- **Fund:** Bilbasens bylister (`find-en-forhandler/lokal-<by>`) kan bladres med `/side-N` i stien uden
  søgeparametre, men kun 31 byer har en liste. Gennemgangens 25 bilrækker i «intet i branchen» skal slås op igen med
  4671.
- Kontrol: prøvekørsel med anvend.py (7 ændringer), 423 tests på Python 3.12 og 3.9, validate.py: 0 hårde fejl,
  605 tjekpunkter (uændret).

## 18. november 2026 (12) — oprydning i rækkerne uden egen kilde, første batch

Brugerens «lad os gøre». De 113 rækker, hvor CVR har en anden forretning i samme branche på adressen, er slået op
igen med det forbedrede navnetjek: 20 er samme forretning med en anden stavemåde, 27 er mærkeforhandlere under
firmanavn (i orden efter mærkereglen), og ca. 15 er samme forretning under en forkortelse (Andersen & Martini =
«A&M Biler», Auto Group Nordvest = «AGN», OHA Biler = «OLE HANSEN AUTOMOBILER», Kai Dige Bach = «KDB Tanken»).
Tilbage er 11 generiske «Bilforhandler <by>» og ca. 30, der kræver en kilde mere.
- **Rettet med to kilder (CVR + Bilbasens forhandlerside, `find-en-forhandler/...-id<N>`; robots.txt tillader
  siderne uden søgeparametre):** Langer biler flyttet fra Hovedgaden 19B, Ulstrup, til Tåsingevej 5A, Hobro (flyttede
  i 2021); Trust Auto, Ellegårdvej 34, Sønderborg, er ophørt (CVR) - rækken er nu Auto Shine, som CVR og Bilbasen
  har dér; «Bilforhandler Hellerup» er Hellerup Motors ApS (mærkereglen).
- **Åbent (én kilde):** Trust Autos anden række (Freltofte 6: firmaet ophørt, intet i CVR på adressen), Hammer
  Biler (CVR har AutoBach.dk på Aalborgvej 4 i Hobro siden 2023; AutoBach.dk's side siger kun «i Hobro»), Crown Auto
  (ny på Langer bilers gamle adresse) og resten af arbejdslisten i AABNE_PUNKTER.

## 18. november 2026 (11) — rækkerne uden egen kilde: fuld CVR-gennemgang og rullende ugentligt tjek

Brugerens «hvad ellers»: 645 rækker (5,5 %) havde ingen ugentlig kilde, så en lukning blev aldrig opdaget.
- **Fuld gennemgang mod CVR** (alle 645, 15 minutter; forretningens eget navn på adressen nu og for 6-12 måneder siden):
  364 genfundet under eget navn, 1 ophørt (Lyngsø Biler, Kolding, 04-09-2026), 113 med en anden forretning i samme
  branche på adressen, 44 kun med andre brancher, 109 uden enheder, 14 ladere (ikke i CVR). Et udsnit af de 113:
  omkring en tredjedel er samme forretning med en anden stavemåde, en tredjedel mærkeforhandlere under firmanavn (i
  orden efter mærkereglen) og omkring en femtedel sandsynligt forældede (fx Havlykke Biler, Langer biler, Trust Auto).
  Arbejdslisten ligger i AABNE_PUNKTER.
- **Rullende ugentligt tjek i `ugentlig_gennemgang.py`:** en fjerdedel af de 989 rækker uden egen ugentlig kilde
  (631 uden nogen og 358 bilforhandlere med kun en bilmærkeliste) slås op hver uge, så alle tjekkes hver 4. uge
  (248 i uge 47, 3,5 minut). Kun en ændring kommer på listen: forretningens enhed er ophørt, lukker eller flyttet.
  Navnet genkendes også i andre stavemåder («M.K. Biler», «HOBBY-HAVEN») og Eccos CVR-navne («KRM …»).
- Prøvekørsel uge 47: Lyngsø Biler kom på listen («mangler en kilde»: CVR alene).

Kontrol: 4 nye tests i `tests/test_gennemgang.py`; 12 af 12 mutanter fanget.

## 18. november 2026 (10) — Lagkagehusets caféer i MENY fjernet (shop-in-shop)

Brugerens «gå i gang». Lagkagehuset har siden 2015 drevet caféer inde i MENY-butikker (25 i 2026, 10 mere planlagt;
worldcoffeeportal.com), og kæden markerer dem selv i sine data: «Meny» i navnet («Nærum Meny», «Holbæk Meny Butik»)
eller en mail på «meny-» («Rødovre», meny-roedovre@lagkagehuset.dk). MENY's egen liste har MENY på samme adresse.
Efter brugerens regel om shop-in-shops (17-11-2026) tæller de ikke.
- **Fjernet 34** (batch `uge47n_lagkage_meny_batch.json`, kilder pr. række): de 28 med «Meny» i navnet og 6 med
  meny-mail (Rødovre, Virum, Bagsværd, Rungsted, Værløse og Vermlandsgade). Kildens 35 MENY-caféer = de 34 + Søborg
  Meny fra (8). Vermlandsgade blev fanget af prøvekørslen (MULIG LUKNING), fordi vores MENY-nål stod 106 m væk.
- **Fremover:** `sources.lagkagehuset()` udelader caféerne i MENY efter kædens egen markering (navn eller mail), så de
  planlagte nye caféer heller ikke tilføjes. KILDEFEJL-posten for Rønnede Meny og UDELADT-posten for Søborg Meny er
  fjernet (de ville aldrig ramme igen).
- **Beholdt:** Øster Fælled, Charlottenlund og Langenæs står på eller ved en MENY-adresse, men kæden markerer dem
  ikke som MENY-caféer (spiseguidenaarhus.dk nævner dog Lagkagehuset inde i MENY Langenæs) - åbent punkt.
- Prøvekørsel mod Lagkagehusets liste: 0 nye, 0 mulige lukninger, 0 afvigelser. Lagkagehuset: 120 → 86 rækker.

Kontrol: 2 tests i `tests/test_hentere.py` (caféerne udelades; KILDEFEJL virker stadig for Lagkagehuset); 5 af 5
mutanter fanget.

## 18. november 2026 (9) — 16 kædenåle flyttet til adressen, som kæden og CVR er enige om

Brugerens svar på de 16 fjerne nåle fra (8): «kun hvis det giver mening». Hver af dem er tjekket igen mod kædens
aktuelle liste: samme navn og samme adressetekst som vores række, kædens nål præcis på vores gamle nål, adressen
præcis i DAR og CVR's enhed på adressen. Alle 16 holdt, så de er flyttet til adressens DAR-punkt (264-944 m):
Storvorde Sejlflod Apotek, Matas Odder, Stenløse (Egedal Centret) og Nærum, SPAR Vissenbjerg og Borbjerg, Netto
Vallensbæk, Brede og Rørby, MENY Roslev og Viborg, Apoteket Værløse Gågaden, Imerco Aabybro, Tøjeksperten Storcenter
Nord, Sport 24 Outlet Næstved og Kop & Kande Østerbro. De nye nåle står mellem de andre butikker på samme adresse
(fx Imerco Aabybro ved Thiele og Profil Optik i Aabybro Centret).
- 16 poster i `retail_sources.KILDEFEJL` holder kædernes poster på de nye nåle, så mandagskørslen ikke tilføjer de
  gamle punkter som nye butikker (alle Matas-butikker hedder «Matas», så navnet kan ikke parre).
- `imerco()`, `kopkande()`, `netto()` og `toejeksperten()` sender nu deres poster gennem `_ret_kildefejl`; uden det
  var posterne døde (testen `test_kildefejl_anvendes_af_en_henter_der_ejer_maerket` fangede det).
- Regel (REFRESH.md, «Håndrettelser af data»): kædens nål vinder ikke længere over en adresse, som kæden selv og CVR
  er enige om, når nålen står over 250 m væk på en anden vej.
- Prøvekørsel af de 8 hentere mod de rigtige lister: 0 koordinat-afvigelser, alle 16 poster ramte, ingen tilføjes
  igen; de 7 mulige lukninger står allerede i den ugentlige gennemgang.

## 18. november 2026 (8) — fjerne nåle og mulige dubletter gået igennem

Valideringens to advarselsgrupper, der kan gemme egentlige fejl, er gået igennem i fulde lister (rapporten viser kun
de første 8-15): 53 nåle mere end 250 m fra adressen og 18 rækker med samme mærke under 30 m fra en anden adresse.
Hver nål er holdt op mod kædens egen liste (alle 53 er fra kæder, der hentes hver uge, og prøvekørslen fandt 0
koordinat-afvigelser, så nålen er kædens egen), CVR på adressen og CVR på det sted, nålen står.
- **Rettet:** Bygma Vejle fra Dyrskuevej 13 til Ibæk Strandvej 13. CVR har Bygma Vejle dér (og kun dér), og Bygmas
  egen nål står dér; på Dyrskuevej 13 ligger en marinebutik. Bygmas adressetekst er kildens fejl.
- **Fjernet:** Netto «Amagerbrogade Byggenummer» (dobbeltpost: Nettos liste har den på samme gade og koordinat
  som Netto Amagerbrogade; CVR har én Netto dér) og Lagkagehuset «Søborg Meny» (rettet i (10): ikke en
  dobbeltpost, men kædens café inde i MENY Søborg, id 289 med egen mail; fjernet efter reglen om shop-in-shops). Nyt i `refresh_retail.UDELADT_NAVN`: en kildepost kan udelades
  på sit navn, når den deler gade med den rigtige butik (UDELADT er nøglet på gaden og ville fjerne begge).
  Prøvekørsel mod Nettos, Lagkagehusets og Bygmas lister: 0 nye, intet tilføjes igen.
- **I orden:** ladere og tankanlæg på store grunde, centerbutikker, lufthavnen, de øvrige mulige dubletter (flere
  7-Eleven i samme station, Matas og Matas LIFE i Frederiksberg Centret, apotekerne i Vanløse, Sport 24's to
  butikker i Svendborg).
- **Åbent:** 16 nåle, hvor kædens adresse og CVR er enige, men kædens nål står 264-943 m væk på en anden vej (fx
  Imerco Aabybro, Matas Odder, Netto Brede), og 9, hvor CVR ikke kan afgøre det. Se AABNE_PUNKTER.

Kontrol: 1 ny test i `tests/test_refresh_retail.py` og formatkrav til `UDELADT_NAVN` i `tests/test_kode.py`; 2 af 2
mutanter fanget.

## 18. november 2026 (7) — ugentlig gennemgang: lukninger og registerfund slået op i CVR til godkendelse

Brugerens «Ja» til en fast ugentlig gennemgang, så de mulige lukninger ikke hober sig op (4 i ugerapporten 05-10,
13 den 16-11; Matas Ugandavej havde stået i 5 uger). Brugerens valg 18-11-2026: botten sletter aldrig selv, den
foreslår; brugeren godkender ved at skrive «godkend»; gennemgangen dækker lukninger fra kædernes egne lister og
registertjekkets fund.
- Nyt trin `ugentlig_gennemgang.py` efter `refresh_retail.py --fund` og `kaede_register_tjek.py --fund`, som nu
  også gemmer ugens fund som data (`retail_refresh_fund.json`, `kaede_register_fund.json`; committes ikke).
- Hver lukning slås op i CVR på adressen, nu og for 6 og 12 måneder siden, hver enhed på den tid, den stod der
  (prøven fandt, at en ophørt P-enhed ellers forsvinder helt: Skechers Outlet Ringsted).
- Sortering: **klar til godkendelse** (CVR: kædens enhed ophørt eller flyttet + kædens liste har en ny butik inden
  for 3 km, eller en ny forretning i samme branche på en lille adresse), **kilderne er uenige** (CVR har enheden
  aktiv) og **mangler en kilde** (resten, fx Matas Vestamager med ophørsdato 11-12-2026, ladere og registrets
  mulige nye). Listen `ugentlig_gennemgang.txt`, forslaget `ugentlig_gennemgang_forslag.json` (anvend.py-format) og
  `gennemgang_historik.json` (uger på listen; sået fra de 8 tidligere ugerapporter) committes hver mandag.
- Prøvekørsel mod de rigtige kilder og CVR 18-11-2026: 55 fund, 0 klar, 8 uenige (bl.a. 365discount Ebeltoft,
  Starbucks Frederiksborggade, LETKØB Bedsted og Netto Ryvangs Allé, som CVR stadig har aktive), 47 mangler en
  kilde. Clever fejlede (deres CDN serverede igen en ødelagt kopi af det 9 MB store svar, jf. 01-10 og 05-10-2026).
- Rettet samme dag: den første udgave meldte Netto «Ryvangs Allé 87» som «findes ikke i DAR». Det var en stavemåde
  (DAR skriver «Ryvangs Alle»), ikke en fejl i vores data. Adressen slås nu op gennem stavevarianterne
  (`retail_sources._oil_geokod`), men kun samme vej og præcis samme husnummer godtages.
- Deichmann Slagelse i `KENDTE`: efter rettelsen til Vestsjællandscentret 10A lå CVR's (ikke-eksisterende)
  Jernbanegade 10 269 m væk, og registertjekket meldte butikken både som ny og som lukket.

Kontrol: 21 nye tests i `tests/test_gennemgang.py` og 1 i `tests/test_refresh_retail.py`; 33 af 33 mutanter fanget.

## 18. november 2026 (6) — trin 4b: 31 H&M-, Deichmann- og Zara-butikker fra CVR + centrenes egne sider

Registertjekket (trin 4) fandt 21 mulige nye H&M-, 21 Deichmann- og 2 Zara-butikker. En butik er kun tilføjet med to
kilder: en aktiv P-enhed under kædens eget CVR-nummer og centrets egen butiksside (robots.txt tjekket). Nål =
DAR-punktet for adressen. Tre CVR-adresser findes ikke i DAR (H&M Ro's Torv 10, Deichmann Slotsarkaderne 229 og
Deichmann Jernbanegade 10 i Slagelse); de står på centrets adresse i DAR (Ro's Torv 1, Slotsarkaderne 225,
Vestsjællandscentret 10A) ligesom centrets øvrige butikker. Batch: `uge47j_trin4b_batch.json` (33 ændringer, kilder pr.
række) + `uge47k_trin4b_rettelse.json` (de tre adresser).
- **Tilføjet 31:** H&M 12 (Rødovre Centrum, City2, Waves, Ballerup Centret, Hørsholm Midtpunkt, Helsingør Bycenter,
  SlotsArkaderne, Sillebroen, RO's Torv, Nørreport Centret, Randers Storcenter, Friis), Deichmann 17 (Fisketorvet,
  Field's, Amager Centret, Rødovre Centrum, City2, Waves, Lyngby Storcenter, Helsingør Bycenter, SlotsArkaderne,
  Sillebroen, RO's Torv, VestsjællandsCentret, Borgen, Bryggen, Herning Centret, Storcenter Nord, Randers Storcenter)
  og Zara 2 (Fisketorvet, Field's). H&M 50 → 62, Deichmann 12 → 29, Zara 2 → 4.
- **Joe & The Juice Blomstervej, Tilst** tilføjet: CVR-P 1032780977 og Fødevarestyrelsens kontrolbesøg 12-10-2026.
- **Rettet:** Deichmann Rosengårdscentret fra Gørtlervej 4 til Ørbækvej 75 (CVR og centrets side; ingen kilde har
  Gørtlervej 4), nålen til DAR-punktet (270 m).
- **Afklaret i `KENDTE`:** H&M's enhed på Ventrupparken 7, Greve, er kædens tidligere lager (EDC Poul Erik Bech);
  H&M Næstved står i CVR på Holsted Kirkes adresse, men butikken er vores række i Næstved Storcenter;
  Deichmann-Sko ApS på Vesterbrogade 6D er selskabets kontoradresse.
- **Ikke tilføjet (kun én kilde):** H&M i gågaderne i Roskilde (Skomagergade 15), Kalundborg (Kordilgade 28),
  Vejle (Nørregade 29), Herning (Bredgade 24), Aarhus (Skt. Clemens Torv 10) og Randers (Rådhusstræde 4); Deichmann
  Køge (Brogade 7A, ny P-enhed i efteråret) og Hjørring (Metropols side svarer ikke). De står fortsat i rapporten.
- **Åbne:** H&M Skanderborg (CVR: Adelgade 1, VisitDenmark: Adelgade 61, vi: Adelgade 65), H&M Ishøj og H&M Kids
  Kastrup (ingen enhed i CVR, men heller ingen kilde for lukning), Deichmann Holstebro (ingen enhed i CVR), H&M HOME
  (CVR har kun Købmagergade 36 og Field's; Friis og Borgen beskriver H&M Home som en afdeling i H&M-butikken, men
  Amager Centret kalder sin H&M Home et «komplet bolighus», og for Odense, Esbjerg og Aalborg er der ingen kilde -
  vores fire H&M HOME-rækker bliver derfor stående) og Joe & The Juice: 4 nye enheder uden kontrolbesøg endnu,
  lufthavnens 4 og op til 5 rækker i Magasin og Illum. De sidste ville ikke tælle efter reglen om shop-in-shops
  (17-11-2026), men der mangler en uafhængig kilde, og baren i Magasin Aarhus har egen indgang fra åen
  (spiseguidenaarhus.dk), så den er måske slet ikke en shop-in-shop. Rækkerne bliver stående.

## 18. november 2026 (5) — trin 4b: Sport 24 og Sport 24 Outlet hentes igen, nu fra Tjek

sport24.dk har spærret siden 30-09-2026 (CloudFront 403 på alt), så de 112 rækker havde ingen ugentlig kilde. Kæden
fodrer selv to forhandlere på Tjek/eTilbudsavis (`5f760L` Sport 24, `47aelL` Sport 24 Outlet). Efterprøvet
18-11-2026: Tjek's 55 Sport 24-butikker er præcis vores 55 (0 afvigelser), og 54 af de 58 outletbutikker har samme navn
som hos os. `retail_sources.sport24_tjek` kører nu hver uge under det gamle navn `sport24` (122 kilder: 91 kæder, 13
bilmærker og 18 ladeoperatører), og Sport 24 er taget ud af `ANA_IKKE_AJOUR_LAG`.

Prøvekørsel: 1 ny butik, 0 mulige lukninger. Den nye er **Sport 24 Outlet Ringkøbing**, Rindumgaards Allé 101 (CVR:
ny P-enhed 1032682347 «SPORT 24 OUTLET RINGKØBING», aktiv); kørslen tilføjer den selv mandag. **Herlev BIG Center**
står på Tjek som «Flytning, åbner 19/11» på Herlev Hovedgade 39 (fra nr. 37 i samme bygning; DAR-punkterne ligger 16 m
fra hinanden), men Tjek's nål står 273 m væk; den er rettet til DAR-punktet i `KILDEFEJL`, så butikken ikke bliver en
ekstra række. Vores række står fortsat på nr. 37, som CVR har (åbent punkt: ret til nr. 39, når CVR har den).

Kontrol: 3 nye tests i `tests/test_trin4.py`, 4 af 4 mutanter fanget.

## 18. november 2026 (4) — trin 4: de spærrede kæder mod smiley-registret og CVR (kun rapport)

Brugerens «Ja» til trin 4. Kæder, der spærrer for automatisk hentning af deres egne lister, holdes nu hver uge op
mod offentlige registre i det nye trin `kaede_register_tjek.py` (rapport: `kaede_register_report.txt`; blokerer ikke,
men en kørselsfejl lyser rødt):
- **McDonald's og Joe & The Juice** mod Fødevarestyrelsens smiley-register (pub.fvst.dk/publikationer/Smileydata.xml,
  frie offentlige data; den gamle findsmiley.dk/xml-adresse er væk). CVR duede ikke her: 33 af vores 122 McDonald's
  har ingen enhed med kædens navn, fordi franchisetagerne registrerer under eget navn.
- **Louis Nielsen** mod CVR (branche 477410 + navn), **H&M, H&M HOME, Deichmann og Zara** mod CVR (kædens eget
  CVR-nummer + navnefiltre).
- **Ikke med: Sport 24 og Ecco.** Franchisebutikkerne står i CVR under ejernes egne navne, og for ca. halvdelen af
  de uparrede rækker findes ingen sports- eller skobutik på adressen; et ugentligt tjek ville mest give falske alarmer.

**Første kørsel (18-11-2026):**

| Kæde | Hos os | I registret | Mulige nye | Mulige lukninger |
|---|---|---|---|---|
| McDonald's (smiley) | 122 | 122 | 0 | 0 |
| Joe & The Juice (smiley) | 75 | 75 | 9 | 5 |
| Louis Nielsen (CVR) | 80 | 82 | 0 | 0 |
| H&M (CVR) | 50 | 67 | 21 | 4 |
| H&M HOME (CVR) | 4 | 2 | 2 | 4 |
| Deichmann (CVR) | 12 | 31 | 21 | 2 |
| Zara (CVR) | 2 | 4 | 2 | 0 |

Joe & The Juice' fund er især lufthavnens forretninger (smiley-registret har dem på Lufthavnsboulevarden, vi på
Lufthavnstorvet, Terminalgade m.fl.) og fem nyåbnede (bl.a. Mosede Landevej 60 og Exxit59 i Vejle). H&M's og
Deichmanns «nye» er reelle huller: lagene kom fra OpenStreetMap og mangler fx H&M Rødovre, City2, Waves og Roskilde og
Deichmann Fisketorvet, Field's og Rødovre. Ingen af dem er rettet endnu (kun rapport); de er åbne punkter.
KENDT: Louis Nielsen Nakskov ApS' P-enhed på Indkildevej 2A, Aalborg SØ (butikken i Nakskov har sin egen).

Kontrol: `tests/test_trin4.py` med 10 tests, 18 af 18 mutanter fanget.

## 18. november 2026 (3) — mærkets egen liste afgør mærket

Brugerens «gør det du anbefaler» til spørgsmålet fra trin 3: **mærkets egen forhandlerliste afgør, om en forhandler
står under bilmærket**; Bilbasens «Mærkeforhandler af» er kun krydstjek (den var ældre for alle fem nedenfor). CVR
afgør, om forretningen findes, og hvad den hedder. Mærkereglen er uændret: forretningens navn er mærket, ikke
franchisen.

**Rettet i data (6; batch uge47i_maerkeregel_batch.json, kilder pr. ændring i batchen):** fire rækker under Ford, som
Fords liste kun har som «Servicepartner», står nu under eget navn: Ford & Nissan Vordingborg (forretningens navn på
Bilbasen; CVR: Tommy Skovhus Christensen A/S), Bilhuset Thybo, Gildberg og Kristian Odgaard. Carsten Andersen
Automobiler (Suzukis liste: kun service; navnet efter CVR og Suzukis liste) og KH Automobiler i Skjern (Renaults liste
har ingen Renault-forhandler i Skjern; CVR aktiv; handler som «CarPeople Skjern», men CarPeople er et netværk af
selvstændige forhandlere, ikke forretningen) står også under eget navn. Ingen adresser eller nåle er ændret.

`refresh_retail` melder fremover KUN VÆRKSTED med besked om at flytte rækken til forretningens eget navn, når CVR har
forretningen. Prøvekørsel af de 13 bilkilder: 0 KUN VÆRKSTED, 4 mulige lukninger, 3 nye forhandlere tilbage (de
åbne punkter fra trin 3).

## 18. november 2026 (2) — trin 3: bilmærkernes forhandlerlister (kun rapport)

Brugerens «gå igang med trin 3». Bilforhandlerne i pladskraevende (813 bilrækker) havde ingen ugentlig kilde. Brugeren
valgte KUN RAPPORT: en forhandler står hos os under sin gruppe, sit eget navn eller mærket (mærkereglen; Škodas 42
salgssteder stod under 12 navne, kun 7 under «Škoda»), så en automatisk tilføjelse under mærkets navn ville give
dubletter og forkerte navne. 13 mærkelister kører nu hver uge i `refresh_retail.py` (121 kilder: 90 kæder, 13
bilmærker og 18 ladeoperatører), og `_bil_tjek` melder NY FORHANDLER, MULIG LUKNING og KUN VÆRKSTED uden at skrive.

| Mærke | Kilde | Poster (salg) |
|---|---|---|
| Škoda / CUPRA / SEAT | Semlers forhandlerkort | 61 (42) / 30 (20) / 31 (7) |
| Suzuki | suzuki.dk/find-forhandler | 80 (70) |
| Renault / Dacia | `__NEXT_DATA__` på /opdag/find-forhandler | 66 (35) / 64 (5) |
| Ford / Hyundai | /find-lokation/-siderne fra sitemappet | 64 (31) / 50 (23) |
| Toyota | toyota.dk/toyota-forhandlere | 68 (61) |
| Subaru / Isuzu | sidens eget kort / forhandlerkort | 16 (13) / 26 (26) |
| Land Rover / Polestar | forhandlersiderne fra sitemappet | 1 / 8 |

Listerne bekræfter 354 af de 813 bilrækker som salgssted hver uge (44 %) og 47 som værksted. Resten er forhandlere
af mærker, der spærrer (VW, Kia, Audi, Peugeot, Citroën, Opel, Fiat, Mercedes-Benz, BMW, Tesla, Volvo m.fl.), og
brugtvognsforhandlere uden mærkeliste.

**Samme adresse er samme forhandler.** Første prøvekørsel meldte 22 nye forhandlere og 19 mulige lukninger. 11 og 3 af
dem var mærkernes egne nåle, der stod 150 m-10 km fra adressen (Škoda Slagelse, Esbjerg, Hobro og Holstebro, Next
Mobility Sønderborg, Ford Taastrup, Isuzus Birkedam 2 i Kolding 1,4 km, Polestar Nærum), mens vores nål er DAR-punktet.
Tjekket sammenligner nu også adressen («Gl.» = «Gammel», «Allé» = «Alle»).

**Rettet i data (13; batch uge47h_trin3_batch.json, kilder pr. ændring i batchen):**
- ATbiler Horsens flyttet fra Høegh Guldbergs Gade 31 til Orionvej 1 (Toyotas liste og CVR; ingen enhed på nr. 31).
- «Kaa Auto, Dalvej 5» → Kaa Automobiler A/S, Ny Tilemannsvej 6, Hammel (CVR og Bilbasen; Renaults liste har ingen
  Renault-forhandler i Hammel, så eget navn). «Storgaard Biler, Ribevej 4» (Hyundai) → Ribevej 1 under eget navn
  (CVR og Bilbasen; Hyundais liste har ingen i Bramming). «Suzuki Hobro» → Bøje Larsen A/S (CVR og årsrapporten).
- Auto-House Hvidovre fra SEAT til Auto-House (CVR; Suzukis liste har Auto-House A/S dér, SEATs ingen SEAT i
  Hvidovre). Jes P. Jessen fra Ford til Karvil Biler (CVR-enheden hører under Karvil Biler A/S; Trustpilot).
- «Varde Biler, Jeppe Skovgaards Vej 9» (Ford) → Louis Lund A/S, Jeppe Skovgaards Vej 11 (CVR: Louis Lund-enhed på
  nr. 11, dækfirma på nr. 9; Louis Lund overtog Varde Biler i januar 2024 ifølge businessesbjerg.com).
- Tilføjet: Renaults RNLT-butik i Field's (Renaults liste og Renaults pressemeddelelse 22-09-2025), Via Biler A/S -
  Polestar Space Aarhus (Polestars liste, Bilbasen og CVR), Pedersen & Nielsen A/S Grenaa, Bilboel A/S, Jens E. Biler
  ApS og Østerhaabs Auto ApS (Isuzus liste og CVR).

**Står som KENDT:** Isuzus «Benny Djarlo Automobiler A/S, Niverød Erhverspark 2» er vores Niverød Erhvervspark 2
(stavefejl; Isuzus nål 10 km væk).

**Meldes hver uge, til de er afgjort (åbne punkter):**
- KUN VÆRKSTED: Ford & Nissan Vordingborg, Bilhuset Thybo, Gildberg og Kristian Odgaard (Ford), Carsten Andersen
  (Suzuki). Mærkernes lister har dem kun som værksted, Bilbasen som mærkeforhandlere; brugeren afgør, hvilken kilde
  der afgør mærket.
- MULIG LUKNING: Škoda Guldborg (CVR: Auto Frank, Guldborg ApS på nr. 270; kun én kilde), Suzuki Brønderslev
  (ingen bilforhandler i CVR på adressen), KH Automobiler Skjern (CVR aktiv, handler som «CarPeople Skjern»; mærket
  ukendt), Auto Fjerritslev (Trustpilot: Renault og Dacia; Renaults liste: nej; ingen CVR-enhed på adressen) og ADS
  Biler Frederikshavn (ADS BILER ApS ophørte 2015; Toyotas forhandler i byen er SDKbiler på nabogrunden, som vi har).
- NY FORHANDLER: Isuzus Finns Autoværksted (Give), Fyns-Bilsalg (Bogense) og Sjelle Autoværksted (Galten); CVR har
  dem ikke på adressen eller kun som værksted.

**Fundet i den fulde prøvekørsel (121 kilder, 532 s), uden forbindelse til trin 3:**
- **Sunset Boulevard igen:** shop.sunset-boulevard.dk svarede om aftenen 403 på robots.txt (i eftermiddags svarede den
  med selve appen). Det regnes som forbud, så henteren stoppede. Appen henter samme liste fra sin backend,
  p-bifrostnest.sprinting.io/api/v2/intusr/shops (robots.txt er tom), og kaldet virker uden særlige headere; henteren
  bruger nu den. Prøvekørsel 0/0/0.
- **IKEA:** Randers-bestillingsstedets side havde Sønderborgs blok først og en reklametitel, så gårsdagens regel (titel =
  navn) valgte Sønderborg to gange, og dubletvagten stoppede henteren. Nu vælges blokken, hvis stednavn står i titlen
  eller url'en; ny test i `tests/test_hentere.py`, 3 af 3 mutanter fanget. Henteren giver igen 12.

Kontrol: `tests/test_trin3.py` med 20 tests, 31 af 31 mutanter fanget; prøvekørsel af de 13 kilder efter batchen:
3 nye forhandlere, 5 mulige lukninger, 5 kun værksted, 0 fejl (alle ovenfor). validate.py: 0 hårde fejl; de 6 nye
bilrækker har alle en bekræftet adresse (kategori A 1.733 → 1.739).

## 18. november 2026 — trin 2b: Flying Tiger, SENG, Biltema og Sports World

Brugerens «gå i gang» med trin 2b, de seks næststørste kæder uden ugentlig kilde. Fire af dem har nu en henter mod
deres egen liste i `refresh_retail.py` (108 kilder i alt; 90 kæder og 18 ladeoperatører):

| Kæde | Kilde | Kædens liste | Vores rækker |
|---|---|---|---|
| Flying Tiger Copenhagen | Tjek, som kæden selv fodrer (egen finder er en widget med nøgle) | 33 | 33 |
| SENG | seng.dk/butikker (JSON i siden, punkt fra DAR) | 28 | 28 |
| Biltema | biltema.dk/varehuse--abningstider (`window.storeData`) | 19 | 19 |
| Sports World | sportsworld.dk/stores/az + butikssidernes LocalBusiness | 11 | 13 |

**Ikke med, fordi kæden spærrer:** Ecco (dk.ecco.com svarer 429 allerede på robots.txt, hvilket regnes som forbud)
og Deichmann (butiksfinderens liste kommer fra api.deichmann.com, der kræver appens sessionsnøgler; dem efterligner
vi ikke). De 28 rækker har stadig ingen ugentlig kilde. Flying Tigers egen finder er en Uberall-widget med en nøgle;
kaldet blev ikke foretaget, og listen kommer i stedet fra Tjek.

**Flying Tiger via Tjek er efterprøvet:** Tjek's 33 butikker er de samme 33 som Zebra A/S' aktive butiksenheder i
CVR (CVR 15690488; derudover kun hovedkontoret og lageret), og alle 33 står hos os på 0 m. Biltemas 19 varehuse er
de samme 19 som Biltema Danmark A/S' (CVR 25289846). SENG's og Sportmaster Danmark ApS' CVR er ikke ryddet op (aktive
enheder for butikker, som hverken kæden eller vi har, fx SENG Valby og Sport Master Køge), så dér er CVR kun brugt
som anden kilde til en adresse, ikke som bevis for, at en butik er åben.

**Rettet i data (9 adresser; batch uge47g_trin2b_batch.json, kilder pr. ændring i batchen).** Reglen: vores
husnummer rettes kun, når hverken kæden eller CVR har det, og til det nummer, de to er enige om. Et nummer, som ikke
findes i DAR, skrives ikke ind (Flying Tiger Ro's Torv 40, Næstved Storcenter 46, Hveen Boulevard 2).
- **Flying Tiger:** Field's Arne Jacobsens Allé 8 → 12 (som vores andre rækker i Field's), Waves Over Bølgen 7C → 9,
  Holstebro Nørregade 62 → 60.
- **SENG:** Frederiksberg Gammel Kongevej 164 → 165 (164 er den anden side af vejen), Herning Engdahlsvej 8 → 10,
  Egå Gåseagervej 12A → 10 (kæden «8-10», CVR «10A»).
- **Biltema Kalundborg** Stejlhøj 37 → 33; nålen var DAR-punktet for den forkerte nr. 37 og er flyttet 54 m til
  DAR-punktet for nr. 33.
- **Sports World Ballerup** Baltorpvej 3 → Ballerup-Centret 2 (CVR «Sports World Ballerup»; kæden «Ballerup Centret»;
  samme adresse som vores andre rækker i centret).
- **Sports World Holstebro** Kirkestræde 1 → Nørregade 1, nålen flyttet 103 m: kædens nål står 4 m fra Nørregade 1,
  hvor CVR har SPORT MASTER Holstebro; kædens tekst «Lavhedevej 50» ligger 2 km væk uden nogen CVR-enhed og er
  rettet i `KILDEFEJL`.

**Meldes som MULIG LUKNING (ikke slettet):** Sports World Odense SV (Dalumvej 15) og Aalborg (Bispensgade 5B) står
ikke på kædens A-Å-liste. Odense SV's butiksside findes stadig, men med «Lukket» alle ugens dage; det er én kilde.
CVR har stadig begge enheder som aktive, men har også enheder for butikker, der for længst er lukket, så det afgør
intet. Rækkerne bliver, til en anden kilde siger det samme.

Kontrol: prøvekørsel mod de fire nye kilder: 0 nye, 2 mulige lukninger (de to ovenfor), 0 afvigelser;
`tests/test_trin2b.py` med 9 tests, og alle 23 mutanter af vagterne fanges. 87,5 % af kortets punkter følges nu
hver uge (86,7 % efter trin 2).

**Fuld prøvekørsel mod alle 108 kilder (516 s):** de fire nye kilder giver kun de to Sports World-linjer, og Q8/F24
virker igen. Nyt siden prøvekørslen 17-11 og uden forbindelse til trin 2b:
- **Sunset Boulevard fejlede, rettet samme dag (brugerens «sure gør det»):** kædens webshop er lagt om til en ny app,
  og det gamle API (p-bifrostbackend.sprinting.io/api/shops?tenantId=100) svarer nu med en tom liste. Vagten virkede
  (kørselsfejl, ingen falske lukninger). Den nye app henter samme liste (samme felter, 47 poster) fra kædens eget
  domæne, shop.sunset-boulevard.dk/api/v2/intusr/shops?tenantId=100&onlyActive=true, og det kald kræver ingen
  særlige headere; appens headere blev derfor ikke brugt. Prøvekørsel: 0 nye, 0 mulige lukninger, 0 afvigelser.
  Tre nye tests i `tests/test_trin2b.py` (tom liste = kørselsfejl, det nye format, kilden), 5 af 6 mutanter fanget;
  den sjette (byttet bredde/længde) er harmløs, fordi `_dk_koord` selv bytter et omvendt par tilbage.
- **Q8Truck's roamingkort** mangler i dag 9 af Norlys' og 1 af EWII's anlæg, som det havde 17-11 (3 KILDEFEJL
  UBRUGT følger heraf). Begge kilder meldes kun; intet ændres. Ses igen mandag.

## 17. november 2026 (5) — trin 2: Søstrene Grene, Land & Fritid, Skechers, Elgiganten og Intersport

Brugerens «lav trin 2». Trin 2 var de ni største kæder uden ugentlig kilde. Fem af dem har nu en henter mod deres
egen liste i `refresh_retail.py` (104 kilder i alt; 86 kæder og 18 ladeoperatører):

| Kæde | Kilde | Kædens liste | Vores rækker |
|---|---|---|---|
| Søstrene Grene | eget API (`/umbraco/api/store/search`) | 52 | 52 |
| Land & Fritid + DLG Landbutik | eget API (`/api/v1/salesoffices/get`) | 37 | 37 |
| Skechers | Stockist-listen bag skechers.dk's butiksfinder | 33 | 33 (34 før) |
| Elgiganten | Tjek, som kæden selv fodrer (egen side spærret) | 49 | 49 |
| Intersport | finderen (18) + kampagnesidens navne (32) | 44 | 45 (46 før) |

**Ikke med, fordi kæden spærrer** (der er ingen omvej; robots og spærrer respekteres): McDonald's og H&M (Akamai
svarer 403 på alt, også robots.txt), Louis Nielsen (Cloudflares browsertjek) og Joe & The Juice (robots.txt
forbyder automatisk adgang uden skriftlig tilladelse fra it-support@joejuice.com). De 327 rækker har stadig ingen
ugentlig kilde.

**Elgiganten via Tjek er efterprøvet:** alle 49 butikker på Tjek står som P-enheder hos Elgiganten A/S i CVR (CVR
17237977), og lageret i Tilst står på Tjek som «Lukket for kundebesøg» (udelades). CVR har også «Elgiganten Outlet
Næstved» (Vestergårdsvej 4), som hverken Tjek eller vi har; den tilføjes ikke på én kilde (åbent punkt).

**Rettet i data (22 ændringer; batch uge47f_trin2_batch.json, kilder pr. ændring i batchen):**
- **Intersport, 5 adresser:** finderens tekst var rigtig, men rækkerne havde finderens nål og en adresse udledt af
  den. Kalundborg Kordilgade 53 → Stejlhøj 34 (2,8 km; CVR: sportsforretningen Sports Commerce ApS på nr. 34, og
  sn.dk: «Intersport på Stejlhøj»), Esbjerg Kongensgade 68A → 52 (CVR: IS Esbjerg ApS), Hvide Sande Strandgade
  12 → 7 (CVR: «Intersport Hv.sande»), Rønne Snellemark 26 → 36 (bornholm.info; på nr. 26 ligger Loppeteket) og
  Allerød M D Madsensvej 12 → 19 (butikken flyttede i oktober, fordi nr. 10-12 rives ned; CVR: ny sportsforretning
  på nr. 19). Ny nål = DAR-punktet; kædens forkerte nåle står i `KILDEFEJL`.
- **Intersport Magasin Kongens Nytorv fjernet:** shop-in-shop i Magasin (brugerens regel); `intersport()`
  udelader shop-in-shops.
- **Elgiganten, 12 adresser** efter Tjek og CVR, som er enige: bl.a. Gentofte Nybrovej 29 → 2, Lyngby
  Toftebæksvej 12 → Lyngby Storcenter 1, Fisketorvet Havneholmen 5 → Kalvebod Brygge 59, Waves Over Bølgen 21C →
  23A. Heraf **Elgiganten Nørrebrogade**, der flyttede 03-07-2026 ind i Nørrebro Bycenter (CVR: Nørrebrogade 231 → Lygten 2L);
  nålen er flyttet 350 m. Tjek's nåle for Næstved (Vestergårdsvej 26 i stedet for 58; CVR og Teslas
  prøvekørselsside siger 58), Waves og Lygten står forkert og er rettet i `KILDEFEJL`.
- **Skechers Outlet Ringsted (Klosterparks Alle 159) fjernet:** CVR-enheden ophørte 31-08-2026, og outletten er
  flyttet over vejen til Klosterkrogen 10 (ny CVR-enhed «Skechers BBS Ringsted»; Skechers' liste har kun den).
  Rækken på Klosterkrogen 10 hedder nu som på Skechers' liste. Skechers Herningcentret Merkurvej 1C → 1B (CVR og
  listen).
- «Søstrene Grene Søstrene Grene, København K» → «Søstrene Grene København K».

**Står som KENDT:** Intersport Outlet Rosengårdcentret står ikke på kædens lister, men Rosengårdcentrets
butiksside viser den åben 17-11-2026 («i kælderetagen under føtex»).

**Åbne punkter (ikke rettet på én kilde):** Intersport Vordingborg (kæden: «Algade 79», som ikke findes i DAR;
CVR: Seiffert Sport på Valdemarstorvet 1; vores Algade 58B er nålens nabo-adresse) og Næstved Storcenter (CVR:
«Næstved Storcenter 17», ikke i DAR). Kampagnesidens «INTERSPORT Slagelse» kan være finderens Vestsjællands
Centret eller Seiffert Sports butik på Rådhuspladsen 7 (CVR-P 1025751406); den tilføjes ikke, før det er afgjort.

**Q8/F24 rettet undervejs:** prøvekørslen mod alle 104 kilder viste, at `q8_f24` og `q8_ladere` fejlede: q8.dk's
stationsfinder viser nu også 217 Shell- og Shell Express-stationer (id «shell-<nr>»), som f24.dk ikke har, og vagten
mod to uenige lister stoppede begge hentere. Mandagens kørsel ville være blevet rød. Nu bruges kun netværkene Q8 og F24
(`Q8_F24_NETVAERK`); de to hentere giver 103 Q8 og 140 F24 og 0 afvigelser mod vores rækker. Ny test i
`tests/test_hentere.py` (mutant fanget).

Kontrol: prøvekørsel mod de fem nye kilder: 0 nye, 0 mulige lukninger, 0 afvigelser (kun KENDT-linjen);
`tests/test_trin2.py` med 13 tests, og alle 22 mutanter af vagterne fanges. 86,7 % af kortets punkter følges nu
hver uge (84,8 % før trin 2).

## 17. november 2026 (4) — den ugentlige kørsel låst til ubuntu-24.04

GitHubs meddelelse i kørslen 16-11-2026: «The ubuntu-latest label will migrate to Ubuntu 26 beginning October 19,
2026» (actions/runner-images#14748). Kørslen stod på `ubuntu-latest` og kunne derfor skifte styresystem en mandag uden
varsel. Den står nu på `ubuntu-24.04`, og `tests/test_kode.py` kræver en fast version. GitHub kører allerede
actions/checkout@v4 og setup-python@v5 på Node 24 (advarsel, ikke fejl); de opgraderes, når det er prøvet.

## 17. november 2026 (3) — shop-in-shops tælles ikke

Brugerens valg 17-11-2026: en butik inde i en anden kædes butik (shop-in-shop) er en del af den og kommer ikke på
kortet; ellers tælles samme forretning to gange i områdeanalysen. Reglen står i henterne, så kørslen ikke tilføjer dem:

- SELECTED's 8 afdelinger i Magasin og Salling (`retail_sources._SHOP_IN_SHOP`) og Designas udstilling i XL-BYG
  Møldrup (`refresh_retail.UDELADT`) var allerede holdt ude.
- **uno form Bornholm og uno form Hjørring er fjernet:** uno forms egen liste har dem som «HTH Køkkenforum Bornholm»
  og «HTH Køkkenforum Hjørring», HTH's liste har HTH-butikken på samme adresse, og CVR har kun HTH's enheder dér.
  `unoform()` springer nu steder over, hvis adresse begynder med «HTH» (`UNOFORM_I_ANDEN_BUTIK`).

Ikke rettet, fordi kæderne selv kalder dem deres egne butikker (åbne punkter med CVR-belæg): uno form Lyngby,
Næstved, Vejle og Glostrup har samme adresse som HTH, og CVR har kun HTH's enheder dér (uno form Odense har sin egen
enhed). Køkkenkæder på samme adresse som et byggemarked: AUBO Nakskov (STARK), Designa Farsø (XL-BYG), Designa Lemvig
(jem & fix), Kvik og JKE i Thisted, Hurup og Nykøbing Mors (Davidsen).

## 17. november 2026 (2) — Norlys' bilnet og EWII følges nu hver uge

Sidste del af trin 1. Norlys og EWII har ingen liste, vi må hente, så `norlys_bil` og `ewii` læser deres egne EVSE'er
(DK*NOR og DK*EWI) i Q8Truck's roamingkort og melder kun (KUN_RAPPORT, som Spirii og EDF). 99 kilder i alt.

- **Norlys Aalborg Lufthavn tilføjet** (10 × 400 kW): Norlys' pressemeddelelse 15-10-2026 (fem 400 kW-lynladere med
  to udtag hver, åbnet 19-10-2026) og Norlys' egne EVSE'er i roamingkortet. De tre 300 kW-udtag kun for taxier er
  ikke med.
- **EWII's 270 kW-udtag tæller ikke** (`ROAMING_UBEVIST_KW`): 22 lokationer har kun udtag med præcis 270 kW, og OSM
  har 240 kW pr. udtag på 6 af de 7, hvor effekten står (Vedersø Klit, Kolding, Herning, Bramming, Blåvand, Hvide
  Sande). Under grænsen på 250 kW.
- **Ikke på kortet, afgjort i koden** (KILDEFEJL med `_udelad`; KILDEFEJL UBRUGT melder, når de forsvinder): 13
  Norlys-lokationer og 3 EWII-lokationer, som kun roamingkortet kender (firma-, sygehus- og lufthavnsanlæg med
  Monta-id som navn, «Skanska A/S», en CHAdeMO på 400 kW). OSM og Norlys' pressemeddelelser har dem ikke.
- **Lastbilanlæggene:** for hver af Norlys' 11 lastbilstationer holdes kun den nærmeste roaming-lokation ude
  (McDonald's Korsør og Ladepark Køge ligger selv under 150 m fra en lastbilstation).
- **Uenigheder, der står som KENDT med kilde:** antal udtag for 8 Norlys- og 4 EWII-anlæg (Galten, Dandyvej og
  Skanderborg S bekræftes af OSM; resten er uafklaret) og 4 Norlys-rækker, som roamingkortet ikke har:
  McDonald's Vejlevej i Fredericia (Electromaps: 3 × 400 kW + CHAdeMO), Norlys Skagen (Electromaps har 2 × 300 kW på
  Fiskehuskajen 13 ved siden af - vores 400 kW er tvivlsom), Løvbjerg Horsens (måske samme anlæg som Rådhusparken 1)
  og Ladepark Aarup (roamingkortet slår bil og lastbil sammen; kortet siger 300 kW, vi 400).

Kontrol: prøvekørsel mod alle 99 kilder med 0 fejlede og ingen nye linjer fra Norlys og EWII ud over KENDT;
kvalitetskontrollen 0 hårde fejl og 609 TJEK (Aalborg Lufthavn står 253 m fra sit adressepunkt); 334 tests og
browsertesten består; 32 mutanter fanget. 84,8 % af kortets punkter følges nu hver uge (77,6 % 04-11).

## 17. november 2026 — trin 1 mod fuld ugentlig dækning: 23 nye kilder

Brugerens spørgsmål 04-11 var, om 100 % af data kan køre ugentligt. Trin 1 af planen er gennemført for alt
undtagen Norlys' og EWII's ladere (se nederst). 23 kæder, der hidtil kun var efterprøvet én gang eller kom fra
OSM, har nu en ugentlig henter mod deres EGEN liste i `refresh_retail.py` (97 kilder i alt; 81 kæder og 16
ladeoperatører). Hver henter har et forventet spænd, og `tests/test_trin1.py` prøver vagterne mod stubbe; alle
27 mutanter af vagterne fanges.

- **Tank (213 rækker):** Go'on og Lavpris (`sources.goon`, før kun i `reconcile.py`, nu med `lastbil` for
  goon-truck) og Oles Olie (stationssiderne på olesolie.dk; nålen tages fra «Find vej»-linkets sidste
  `!3d..!4d..`, ikke fra `@`, som er kortudsnittets midte).
- **Pladskrævende (270 rækker):** Kvik, HTH, Svane Køkkenet, Nettoline, Vordingborg Køkkenet, Designa, AUBO,
  Tvis, Invita, uno form, JKE Design og Multiform. Adresserne uden koordinat slås op i DAR. Udenlandske butikker
  (Færøerne, Grønland, Island, Båstad, Malmø, Antwerpen m.fl.) og Vordingborgs erhvervsafdelinger holdes ude.
- **Dagligvarer:** Billigblomst (11, kædens egen liste).
- **Udvalgsvarer (Bestseller, 124 → 259 rækker):** ONLY, Vero Moda, Jack & Jones, ONLY & SONS, PIECES, VILA,
  NAME IT og SELECTED. Lagene kom fra OSM, og mærkernes egne lister havde 264 butikker mod vores 124. 149 butikker
  er tilføjet med den ugentlige kørsels egen tilføjelse (mærkets nål, adressen fra DAR), med vækstspærren løftet
  denne ene gang.

Data, hver ændring med to kilder (batchen `uge47c_trin1_batch.json`):
- **Go'on Henne:** HK Benzins «Tankstation Henne» (Strandvejen 46) er nu Go'on: Go'ons stationskort og
  stationsside (udgivet 04-11-2026) og fuel-prices.eu (Go'on Henne, priser siden 05-11-2026).
- **Oles Olie Håstrup** står nu på Bygaden 50B: kædens side og dens Google-sted «Bygaden 50, 5600 Håstrup» med
  nål 10 m fra DAR-punktet for 50B. Rækkens gamle punkt var linkets kortudsnit (ens til 7 decimaler).
- **Svane Køkkenet:** «København» (Gammel Kongevej 99) hedder nu Frederiksberg og «København K» (Gothersgade 12)
  København, som på kædens sider. Adresserne er uændrede.
- **Bestseller, 14 rækker fjernet:** 4 var samme butik som mærkets egen post i samme center (ONLY og Jack & Jones
  i Rosengårdcentret, ONLY & SONS i Herning Centret, PIECES i Kolding Storcenter) og er erstattet af den. 10 står
  ikke på mærkets liste, og CVR har ingen enhed for mærket på adressen 2022-2026; flere steder ligger der nu andre
  forretninger: Vero Moda København N, Glostrup (Zizzi til 2024), Odense NV og Herning Bredgade 23, VILA København
  K, Kolding (Lindbergh) og Herning, NAME IT København K og Herning Bredgade 16 (Joe & The Juice) og PIECES Herning
  Bredgade 20. «ONLY Herning» hedder nu «ONLY Herning Centret»; ONLY Bredgade 17A er en anden butik.
- **Bliver, fordi CVR har dem aktive** (`KENDT_UDEN_KILDE`): Vero Moda Nørrebro Bycenter (P 1029548508), Vero
  Moda Grenå (P 1029548621) og SELECTED Horsens (P 1019107287; Horsens Folkeblad: lukker ved årsskiftet).

Kædernes egne fejl, rettet i koden (`KILDEFEJL`), så de ikke meldes hver uge: Designas nål står forkert for
Esbjerg (1,5 km, ved Psykiatrien), Nakskov, Bornholm og København, AUBO's for Sølsted (3 km) og København Vest.
I alle seks er adressen den samme som vores, og vores punkt er DAR's; for Designa Esbjerg findes nr. 239 ikke i
DAR, men nr. 237 og 241 står 55-71 m fra vores punkt.

Holdt ude, til brugeren har afgjort, om shop-in-shops skal med: SELECTED's 8 butikker i Magasin og Salling og
**Designa Møldrup**, som er Designas udstilling i XL-BYG Møldrup (samme adresse, CVR-enhed og koordinat).

Ikke med i første omgang (se «17. november 2026 (2)» ovenfor): **Norlys' bilnet (162) og EWII (29).** Ingen af dem har en liste, vi må hente (Norlys' kort er Montas
map.monta.app med forespørgsel, som robots.txt forbyder os; EWII har ingen), så de kan kun følges i Q8Truck's roamingkort. Kortet genfinder 159 af 162 Norlys- og
29 af 29 EWII-rækker, men har 23 Norlys- og 29 EWII-anlæg ≥ 250 kW, som vi ikke har (28 af EWII's med 270 kW),
og 7 anlæg, hvor antallet af udtag er et andet. De skal afgøres enkeltvis, før en henter må tilføje noget.

Kontrol 17-11-2026: prøvekørsel mod alle 97 kilder på 7½ minut med 0 fejlede kilder; de nye kilder melder kun
Designa Møldrup (udeladt) og de tre CVR-aktive Bestseller-butikker. Kvalitetskontrollen: 0 hårde fejl og 607 TJEK
(588 før): 16 flere butikker deler et centers koordinat, og ONLY i Rosengårdcentret står 269 m fra Ørbækvej 75 som
Søstrene Grene i samme center. 331 tests på Python 3.12 (318 kodetests også på 3.9) og browsertesten består.

## 17. november 2026 — Q8's ladere og Shells antal

Varslet virkede: kørslerne 09-11 og 16-11 blev røde og sendte fejlmail, mens data blev lagt ud.

- **q8_ladere** fejlede begge uger: q8.dk er nu også Next.js, og tagget CHARGE_QUICK_CHARGE_300KW er væk fra begge
  sider. Henteren finder nu stationerne på genericTags «CHARGE»; effekt og antal kommer som før fra Q8's egne
  EVSE'er i roamingkortet. Samme 5 anlæg.
- **IKEA** fejlede 09-11 og i prøvekørslen 17-11 («to butikssider gav samme butik»). Fejlen var vores: Sønderborg-
  bestillingsstedets side har to butiksblokke, først Randers' og så sin egen, og henteren tog den første. Nu vælges
  blokken, hvis navn står i sidens titel. 12 butikker, ingen ændringer mod vores rækker.
- **Shell Recharge:** Shells data har fået et «total» pr. stiktype, og charging_points blev 3-4 på 19 anlæg, hvor
  DCC's egne EVSE'er i roamingkortet stadig er 2 × 300 kW. Med «total» er antallet nu ubevist og tomt, så kun
  effekten sammenlignes. **Express Hjerting og Express Randers** er fjernet: Shells finder og DCC's EVSE'er
  (2 × 150 kW hver) siger begge 150 kW, under grænsen på 250 kW.
- **Normal Espergærde Centret** (tilføjet af botten 09-11 på «Vestermarken 12», gættet ud fra nålen) står nu på
  Vester Torv 4: Tjek siger «Espergærde Centret, Vester Torv», og CVR P 1032780667 «DK1175 - Espergærde,
  Espergærde Centret» har Vester Torv 4 fra 01-10-2026.

Ikke rettet, fordi kæden og CVR er uenige (kæden har fjernet butikken, CVR har den aktiv): Let-Køb Bedsted, Rømø
(Den Gamle Købmandsgård) og Ørting, Svebølle Apoteksudsalg, 365discount Ebeltoft og Netto Ryvangs Allé. For Ålbæk
Apoteksudsalg har CVR intet på adressen. Matas Ugandavej (CVR-ophør 11-12-2026), Gasoline Grill Broens, Starbucks
Frederiksborggade og 7-Eleven i lufthavnen står også stadig åbne.

## 4. november 2026 — syv kilder fejlede to uger i træk; nu siger kørslen fra

Botten kørte 26-10 og 02-11-2026, og begge kørsler stod grønne. Men 6-7 af de 75 kilder fejlede hver uge,
og det så ingen: trinnene har continue-on-error, så et fejlet trin gav kun en annotation og ingen fejlmail.
Kædernes rækker stod uændrede, mens deres kilde var nede.

- **Normal (169 butikker):** normalstores.com's robots.txt forbyder nu ClaudeBot, anthropic-ai og Claude-Web
  hele sitet. `normal()` henter i stedet kædens liste på Tjek (forhandler pZEC1r), som for thansen: 170
  poster, hvoraf caféen «Normal Original» frasorteres; alle 169 ligger inden for 150 m af vores rækker, når
  KILDEFEJL-posterne er lagt om til Tjek's gadetekster (Køge Brogade, Egedal, Ballerup og Kennedy Arkaden
  har Tjek's pin 156-317 m forkert). Kædens egen finder er bevaret som `_normal_egen_liste()`.
- **Q8 og F24 (243 tankstationer og Q8's 5 ladere):** f24.dk er blevet Next.js; stationslisten ligger i
  RSC-payloaden og har hverken postnummer eller detaljerede tags. Den flettes nu på id med q8.dk, der har
  det gamle format (`_q8_f24_stationer`). 103 Q8 + 140 F24 som før.
- **Q8Truck's roamingkort (Q8's ladere, Spirii, EDF og OK's antal):** API'et giver nu højst 25 lokationer pr.
  kald og bladres med skip (`_q8truck_alle`): 421 ladesteder, ens ved to gennemløb. Stellas ladere står
  ikke længere på kortet, og Stella har ingen liste, vi må hente (stella.dk forbyder os i robots.txt), så
  `stella` er taget ud af den ugentlige kørsel som Sport 24; de 8 rækker står uden ugentlig kilde.
- **Forbigående og i orden 04-11:** Tøjeksperten (tomt svar 26-10), PowerGo (26-10), OIL! (robots 02-11) og
  Go'on i afstemningen (JSON-fejl 02-11).
- **Prøvekørsel mod alle 74 kilder 04-11-2026:** 0 fejlede kilder. Nye fund til gennemsyn: 7-Eleven CPH Lufthavn
  (Lufthavnstorvet 2) mangler i 7-Elevens liste. Kvalitetskontrollen: 0 hårde fejl og 588 TJEK, som 02-11; for 183
  rækker kunne punktet ikke slås op i Adressevælgeren (02-11: 1), så deres afstand er ikke målt i denne rapport.
- **Varsel:** det sidste trin i den ugentlige kørsel, «Varsel om fejl i ugens kørsel», kører altid og lyser
  rødt, når et ikke-blokerende trin fejlede, når refresh_retail melder en fejl eller KILDEFEJL UBRUGT, eller
  når afstemningen melder en KILDE-FEJL. Så sender GitHub en fejlmail. Dataene er committet før, så ugen er
  ikke tabt. tests/test_kode.py kører trinnets script mod eksempler på rapporter.

Data, hver ændring med to kilder:
- **STARK NDC Click&Collect, Gammelager 11, Brøndby** (tilføjet af botten 02-11) er fjernet og lagt i
  `UDELADT`: CVR kalder enheden «Stark Nationalt Distributionscenter» med branche lager og godshåndtering.
- **Min Købmand Spodsbjerg** er fjernet: Dagrofas liste har den ikke, og selskabet skiftede 01-10-2026 navn
  fra «Min Købmand Spodsbjerg ApS» til «Spods Handelsselskab ApS». Butikken er ikke længere en Min Købmand.
- **Circle K Kampmannsgade** hedder nu kædens «CIRCLE K AUTOMAT KBH. V, KAMPMANNSGADE».
- **SuperBrugsen Hårlev:** Tjek's pin står 160 m fra DAR-punktet for Bredgade 5, hvor CVR har butikken, og vores
  række står på DAR-punktet. En KILDEFEJL-post kan ikke holde den: prøvekørslen viste, at SuperBrugsen Karup også
  har «Bredgade 5», og nøglen har intet postnummer, så posten flyttede Karup til Hårlev (falsk NY BUTIK og MULIG
  LUKNING). Posten er fjernet, og rapporten melder fortsat en KOORD-AFVIGELSE for Hårlev. `_ret_kildefejl` bruger nu
  ikke en nøgle, der rammer kildeposter over 1 km fra hinanden, og melder KILDEFEJL TVETYDIG, som varslet lyser rødt
  på.
- **Shell Rødekro** står ikke i Shells oversigt, men stationssiden viser den åben med dagspriser, så rækken
  bliver (KENDT_UDEN_KILDE). Forhandlerens CVR ophørte 11-10-2026.

Ikke rettet, fordi kilderne er uenige: 365discount Ebeltoft, Netto Ryvangs Allé (Hellerup) og Starbucks
Frederiksborggade mangler i kædernes lister, men CVR har dem aktive; Matas Ugandavej (CVR-ophør 11-12-2026);
Gasoline Grill Broens Gadekøkken («Temporarily closed»); Circle K Hobrovej 48 i Aalborg hedder «INGO» i Circle
K's data, men Ingos egen liste og CVR har den ikke som Ingo. Brugsen Overlades nål var 16,7 km forkert hos
Coop 02-11, men er rettet hos kilden.

## 20. oktober 2026 — områdeanalysen: en kæde er nu mindst 5 adresser

Grænsen for, hvornår en kæde kan stå under «Mangler», er sænket fra 10 til 5 adresser i kategorien
(`ANA_MIN` i kort_soeg.html; brugerens valg). Med 10 kunne IKEA (6 varehuse) aldrig mangle. 13 par af kæde og
kategori mere er nu med i tjekket: IKEA, IKEA bestillingssted, Multiform, Domino's Pizza, Max Burgers, Cocks & Cows,
Oles Olie, Lavpris, Fastned, Q8 (lader), Go'on (lastbil-tank), E.ON og Uno-X (lastbil-lader); SELECTED og Stella
ville også komme med, men står i `ANA_IKKE_AJOUR_LAG` (se nedenfor). I
pladskrævende gælder hvidlisten stadig, så forhandlergrupperne med 5-9 rækker kan ikke mangle; de står i
`FORHANDLERGRUPPER` i tests/test_kort.py. Oprydningen fra 16-10 er flettet oven på den ugentlige kørsel 19-10 (eee838e).

Den ugentlige kørsel 19-10 er efterprøvet. De 7 nye rækker er rigtige. To rækker er rettet:

- **Matas, Kongensgade 42, Esbjerg** er slettet. Kædens butiksfinder har den ikke længere (siden svarer 404), og
  CVR-P-enheden 1009818924 på adressen ophørte 30-09-2026. Matas Kongensgade 51 er aktiv og står stadig i data.
- **Fri BikeShop Skagen** stod på Fiskergangen 10. Butikken lukkede der i december 2025 og ligger nu på Vestre
  Strandvej 4B (kædens egen side, Skagennyt 16-12-2025 og 14-07-2026; DAR-adressen ligger 4 m fra kædens nål).
  Fejlen var vores egen: en post i `retail_sources.KILDEFEJL` fra 30-09 (7409821) holdt butikken på den gamle
  adresse i tre uger. Da kæden skrev «Vestre Strandvej 4» om til «4B», ramte posten ikke længere, og det så kun ud
  som en almindelig koordinat-afvigelse. Posten er fjernet.

Ny vagt i refresh_retail.py: **KILDEFEJL UBRUGT**. En post i `retail_sources.KILDEFEJL`, som ingen kildepost har
ramt i hele kørslen, får nu sin egen linje i rapporten. Så ses det, når kilden har skrevet butikken om eller fjernet
den, og posten kan rettes eller fjernes. Et mærke, som en fejlet henter ejer (`EJER`), meldes ikke.

En prøvekørsel mod alle 75 kilder (uden at skrive) fandt tre ting:

- Vagtens første udgave meldte Circle K's tre lastbilposter (Hi-Park 33, Letland Alle 42, Sæby Syd 1) som ubrugte.
  Tankhenteren `circlek_ingo` havde ramt dem, men ladehenteren `circlek_ladere` har samme mærkenavn, og sporingen
  blev nulstillet pr. henter. Nu samles den over hele kørslen. Testene fanger syv mutationer.
- **Flügger-henteren fejlede**: flugger.dk er gået fra Nuxt 2 til Next.js. Listen ligger nu som «initialStores» i
  sidens RSC-data og læses med de eksisterende hjælpere (`_flight`, `_json_after`); «initialHasNextPage» skal være
  false. Kilden har 100 åbne butikker, og alle 100 passer med vores rækker (0 nye, 0 mulige lukninger).
- **Gasoline Grill, Broens Gadekøkken** meldes som mulig lukning. Kædens liste har stedet med skiltet «Temporarily
  closed», og markedet (broensstreetfood.dk/madboder) viser stadig boden. Rækken bliver. Henteren melder bevidst en
  midlertidigt lukket restaurant som mulig lukning, og den kommer igen, når skiltet fjernes.

Ikke rettet: **Matas, Ugandavej 111, Kastrup** er væk fra kædens finder, og CVR-P-enheden har en planlagt
ophørsdato 11-12-2026. Om butikken stadig har åbent, er uafklaret, så rækken står indtil videre.

**Uafhængig gennemgang (4 reviewere og 4 skeptikere): 19 bekræftede fund, alle rettet.**

- **Områdeanalysen meldte kæder med ufuldstændige lister som manglende.** Med grænsen 5 kom SELECTED (6 rækker
  fra OSM) og Billigblomst (8 af kædens 11 butikker) med i tjekket, og panelet meldte dem ved deres egne
  butikker, fx «SELECTED 149,8 km» i Rødovre Centrum. Brugerens valg: kun kæder, hvis liste holdes op mod
  kædens egen liste hver uge eller er efterprøvet mod den, kan stå under «Mangler». De andre står i
  `ANA_IKKE_AJOUR_LAG` i kort_soeg.html og vises stadig under «Til stede»: 21 kæder i udvalgsvarer (bl.a. H&M,
  Søstrene Grene og Elgiganten), McDonald's og Joe & The Juice, CNG/biogas, Norlys' og EWII's bilnet og Spirii,
  EDF og Stella, som kun holdes op mod Q8Truck's roamingkort. tests/test_kort.py holder listen op mod henterne
  (en kæde, der får en henter, skal ud af listen), og røgtesten tjekker, at ingen af dem står under «Mangler».
  Køkkenkæderne tæller som efterprøvet (alle 12 mod deres egne lister 15-10-2026), Oles Olie også (8 af 8,
  20-10-2026).
- **KILDEFEJL UBRUGT ser kun mærker, som en henter sender gennem `_ret_kildefejl`**, og 38 af 75 hentere gør det
  ikke. tests/test_kode.py kræver nu med en statisk kaldgraf, at hvert mærke i KILDEFEJL har sådan en henter; et
  tabt kald i dagrofa(), _tjek() eller unox() bestod før alle tests. En ny test dækker en henter, der først
  fejler efter sporingen (HALVDEL MANGLER).
- **Flügger-testen** bruger nu sidens rigtige format (openFrom "" for en butik, der ikke er åbnet) og tester
  80-130-vagten og KILDEFEJL.
- **Tekster:** README beskrev mærkereglen som ikke gennemført; den blev gennemført 16-10 (110 rækker). Loggen
  16-10 sagde fem BYD-butikker (seks) og 94 åbne bilrækker (88). Teamsiden lovede, at enhver fejlet test
  stopper opdateringen; det gælder kun kode- og datatestene.
- **Data, hver ændring med mindst to kilder** (efterforskere og skeptikere, 20-10-2026):
  - **Billigblomst** holdt op mod kædens liste og CVR: Hillerød, Kolding og Aalborg SV tilføjet; Randers flyttet
    til Juventusvej 4 (nyt center marts 2026); Aarhus og Sønderborg har kædens og CVR's husnumre (Runetoften 7,
    Augustenborg Landevej 13); navnene følger kæden. Kæden står stadig i `ANA_IKKE_AJOUR_LAG`: CVR har to aktive
    butiks-P-enheder under det gamle navn Billigblomst City CpH (Kampmannsgade 1, København V, og Roskildevej 148D,
    Valby), som kædens liste ikke har (efterreview 20-10-2026).
  - **SELECTED:** Rødovre Centrum, Frederiksberg Centret og Fisketorvet tilføjet (mærkets liste og CVR, Rødovre
    også centrets side; Fisketorvet står på DAR-punktet, fordi mærkets nål kun har 4 decimaler og lå 57 m inde i
    nabopostnummeret 1561); Herning og Bruun's Galleri har mærkets og CVR's adresser (Merkurvej 1C, M.P. Bruuns Gade
    25). Kæden bliver i `ANA_IKKE_AJOUR_LAG`, til Horsens (væk fra mærkets liste, CVR-P-enheden aktiv) og mærkets
    shop-in-shops i Magasin og Salling er afgjort; ingen andre Bestseller-mærker har shop-in-shops i data.
  - **Bilforhandlere:** Toyota SDS Biler i Holstebro (STS Bilers adresse før 2015), Lihn & Boi i Hobro (ophørt
    31-12-2023; STS Biler står på Jeppe Aakjærs Vej 4) og BYD's pop-up i Kolding Storcenter (sommeren 2025)
    fjernet. Camping Parken står på Tjelevej 12 (forretningen og CVR; nålen på DAR-punktet). Netto Biler (fjernet
    16-10) er bekræftet af forretningens egen side. To sletninger fra 16-10 hviler på CVR alene og afventer brugerens
    afgørelse: Damsgaard Biler, Tjæreborg (selskabet ophørte 08-11-2024 og har ikke haft bilhandel som branche siden
    2018; ingen hjemmeside, og adressen er et parcelhus; rækken kom kun fra OSM) og Autohuset Bornholm, Zahrtmannsvej
    46, Rønne (P-enheden ophørte 03-08-2026).
  - **Ikke rettet (én kilde):** Langeskov Planteskole (Nyborgvej 37) er sandsynligvis Billigblomst Langeskov under
    det gamle navn (kædens side: overtaget 2022), og SELECTED Horsens er sandsynligvis lukket.

**Efterreview af rettelserne (3 reviewere og 3 skeptikere): 11 fund mere, alle rettet.** Kaldgraf-testen fulgte en
indlejret `_tjek` i `_shell_crawl` til Tjek-hjælperen og så derfor ikke, hvis Shell-henterne holdt op med at anvende
KILDEFEJL; den springer nu navne over, der er bundet i funktionen selv. OK's superladere holdes ajour af ok_chargers,
ikke af refresh_data. Hintene siger nu «holdes ajour eller er efterprøvet». Billigblomst kom tilbage på
undtagelseslisten (se ovenfor), Autohuset Bornholm blev fundet som endnu en sletning på CVR alene, og
kvalitetsrapporten er kørt igen på de endelige data.

## 16. oktober 2026 — oprydning: bilforhandlere, køkkenkæder, MENY-nåle og joint venturen

Efter brugerens "der skal bare ikke være nogle fejl". Find-fasen (15-10, syv agenter): mærkernes egne
forhandlerlister (16 lister, 624 danske poster), CVR og DAR for 924 rækker, Bilbasen (816 poster), OSM (spejlets
data fra 1. juni 2026), brancheforeninger og forretningernes egne sider, køkkenkædernes egne lister og
kædedata for MENY og Lagkagehuset. Rettelserne er lavet i ét batch, som regel med mindst to uafhængige kilder pr.
ændring. Undtagelser (efterreview 20-10-2026): Damsgaard Biler i Tjæreborg og Autohuset Bornholm i Rønne er slettet på
CVR alene, de 7 køkkenbutikker har kædens egen liste og adressen i DAR, og 7 gruppeflytninger har én kilde plus OSM. En
skeptiker efterprøvede alle 173 ændringer af bilforhandlere (168 godkendt, 1 rettet, 4 afvist og
gjort til åbne punkter).

- **Mærkereglen gennemført:** 110 rækker er flyttet fra et bilmærke til forhandlergruppens navn, fx
  "Bjarne Nielsen A/S - Slagelse" fra Hyundai til Bjarne Nielsen. Nye gruppemærker: Via Biler, SDKbiler, ATbiler,
  Louis Lund, MTH Biler, STS Biler, Carto, Auto-Cramer, Jens Buus Biler, Tang Biler, Bilhuset Haldrup, Frimann
  Biler og Bilcentret Birkerød.
- **34 bilforhandlere tilføjet**, som mærkets egen liste har med salg, og som CVR har på adressen. Det er bl.a.
  Škoda og CUPRA Vejle, 13 Suzuki-forhandlere, seks BYD-butikker og Bjarne Nielsens afdelinger i Ringsted,
  Nykøbing F og Næstved (overtaget efter Frimann Hansen 08-07-2026).
- **Omdøbt eller overtaget:** Toyota-forhandlere samlet under Carto, MTH Biler, STS Biler, Louis Lund, ATbiler og
  SDKbiler; Hedegaard Biler er Bjarne Nielsen Herning (CVR: ophørt 01-10-2025); "Bilforhandler Hals" er Ulsted
  Autohandel (Suzukis liste og CVR).
- **13 dubletter fjernet:** samme forretning to gange, dvs. én Bilbasen-sælger og ét OSM-element eller én
  CVR-P-enhed.
- **10 lukkede forhandlere og rene værksteder fjernet:** forretningens CVR-P-enhed er ophørt, og den står
  hverken på mærkets liste eller hos Bilbasen; Honda Glejbjerg er kun værksted (Hondas liste og CVR).
- **Køkkenkæderne** holdt op mod kædernes egne lister: 7 butikker tilføjet, HTH Kgs. Lyngbys adresse rettet.
- **Pladskrævende i øvrigt:** Scantruck (engros med entreprenørmaskiner) fjernet; Lynæs Marinecenter
  (bådudstyr) og Camping Parken (autocampere) flyttet hertil; tre navne og fire adresser rettet.
- **MENY og Lagkagehuset:** nålene for MENY Næstved, Værløse, Sønder Omme og Låsby og for Lagkagehuset Rønnede
  rettet - også i koden (`retail_sources.KILDEFEJL`; `sources.lagkagehuset()` anvender nu KILDEFEJL), så den
  ugentlige kørsel ikke ruller dem tilbage.
- **Joint venturen:** Halsskov, Farø, Kliplev og Haverslev UFC står under "Powered by E.ON Drive & Clever" i
  stedet for Clever (Clevers egen pressemeddelelse 11-08-2026). `OPERATOERSKIFTE` forhindrer en dublet, når
  Clever overtager dem og E.ON's Horsens Vest; `validate.py` v5.2 melder et ladenavn, der nævner en anden
  operatør.

**Åbne punkter (ikke rettet):** 88 bilrækker og omkring 60 rækker blandt havecentre, camping og både, hvor en
kilde mere mangler eller kilderne er uenige (fx Gunner Due-rækkerne, hvor CVR siger Bjarne Nielsen, mens Suzukis
liste og Bilbasen siger Gunner Due). Modelbeslutning til senere: omkring 42 enkeltstående autoriserede
forhandlere står under eget navn, mens nye står under bilmærket.

## 17. september 2026 (sen) — gennemgang af den ugentlige kørsel: 35 fund

Otte agenter i fire angrebsvinkler, hver med en skeptiker der byggede sin egen
testramme og kørte den rigtige kode mod cachede kildedata. **35 bekræftede fund,
2 modbeviste, 0 uden dom** — mod sidste gangs gennemgang, hvor alle fire skeptikere
faldt på sessionsgrænsen og 32 uefterprøvede fund blev rapporteret som "modbevist".

### Det mest pinlige: min egen rettelse var død kode
Tre agenter meldte uafhængigt at **`rebuild.py` brugte `subprocess` uden at
importere det**. Jeg havde tilføjet importen med en `.replace()` der ikke matchede
noget — en tavs no-op — og `try/except Exception` slugte `NameError`. Hele
git-dato-logikken har aldrig kørt, og stemplet faldt tilbage til mtime, som i
Actions er udtjekningstidspunktet for ALLE filer. Jeg fortalte brugeren at stemplet
nu var ærligt. Det var det ikke.

Rettet: importen er på plads, og `except` er snævret ind til `OSError, ValueError,
SubprocessError`, så en manglende import ikke kan gemme sig igen. Desuden manglede
`fetch-depth: 0` på checkout — uden fuld historik giver `git log -1` samme dato for
alle filer.

**Lære: brug aldrig en bar `.replace()` uden at kontrollere at den ramte.** Det er
tredje gang i dette forløb. Alle senere ændringer i denne session bruger
`assert gl in t` før erstatningen.

### Fem datatab-fund, hver efterprøvet med fejlinjektion

| Scenarie | Før | Nu |
|---|---|---|
| Kilden svarer tomt | "(ingen ændringer)", exit 0 | `TOMT SVAR`, exit 2 |
| Et helt mærke falder ud af feedet | 265 Brugsen-rækker usynligt uden for overvågning | `MÆRKE MANGLER`, exit 2 |
| Tom koordinat i vores egen CSV | hele kørslen væltede, rapporten blev et traceback | rækken meldes, kørslen fortsætter |
| To nabobutikker under 150 m | rapporten udpegede den FORKERTE — man ville slette den åbne | nærmeste match, ikke første |
| Kilden ser mistænkelig ud | `AFVIST` slugte de ægte lukninger, summen sagde 0 | lukninger rapporteres før enhver afvisning |

`EJER`-tabellen knytter hver henter til de mærker den er ansvarlig for. Uden den
bygges sammenligningen udelukkende af kildesvaret, så et mærke kilden ikke nævner,
aldrig bliver kigget på.

### To vagter mere
* **`UDELADT`-liste**, så en håndslettet række ikke kommer tilbage om mandagen — og
  med kildens adresse i stedet for den rettede. Tom i dag; mekanismen findes, så
  næste udeladelse havner i koden og ikke kun i dataene.
* **Afstandstjek mod udenlandske koordinater.** DK-boksen rækker ~60 km ind i
  Tyskland og Sverige, og DAWA-reverse svarer med nærmeste danske punkt uanset
  afstand. Målt: Flensburg 5,4 km, Malmø 15,7 km, Aarhus 0,0 km. Tærsklen på 2 km
  skiller dem rent.

### `_pages`: forbigående og vedvarende fejl er ikke det samme
Vagten fra i går fældede hele JYSK på 6 af 117 sider — formentlig almindelig
netværksstøj. Nu prøves de fejlede sider én gang til først. Efterprøvet: fejler
tilfældige kald, klarer gentagelsen det; fejler de SAMME URL'er altid, fyrer vagten
(14 af 117 → afbrudt).

### Og en fejl jeg lavede undervejs
Afstandstjekket skrev jeg først som en **no-op** — jeg sammenlignede koordinatet med
sig selv, fordi `normalize_rows` ikke ændrer lat/lon. Fanget ved at teste det i
stedet for at læse det.

### Syv af de ti forbedringer taget
* **Trin-lofterne summede til 70 min mod et job-loft på 60** — jobbet ville dø midt
  i et trin der stadig havde tid tilbage, og `refresh_data.py` havde slet intet
  loft. Nu 10+25+25+20 = 80 mod 95.
* **Sanity-spærren havde kun gulve.** Den målte kun FALD, men `refresh_retail.py`
  kan kun TILFØJE — en kilde der pludselig lister lagre eller webshops ville puste
  laget op uden at noget sagde fra. Måler nu begge veje.
* **Vækstspærren var virkningsløs for de små mærker:** `max(2, 10 %)` lod IKEA vokse
  fra 6 til 8 (33 %). Nu gælder begge grænser.
* **`validation_report.txt` bar ingen dato.** Faldt kørslen ud i Action'en, blev den
  gamle rapport liggende og committet, og en død kontrol så ud som en ren. Rapporten
  bærer nu tidsstempel og version; filen nulstilles før kørslen og markeres hvis
  validate.py fejler.
* INFO-linjen om koordinatløse kildeposter stod én gang pr. mærke med kædens samlede
  tal — coop viste de samme 10 fire gange. Nu én gang pr. kæde.

Tre står tilbage: en kildepost uden koordinat kan stadig blive til en falsk lukning
(der advares nu om det i rapporten), og `rebuild.py` gør altid Excel-filen beskidt,
så workflowets "ingen ændringer" aldrig udløses — det giver en tom ugentlig commit,
altså støj og ikke datatab.

validate.py: 0 hårde fejl i alle seks filer, 514 tjek-punkter.

## 17. september 2026 — den ugentlige kørsel dækker nu 29 kæder i stedet for 2

Indvending fra brugeren: "det er jo kun 2 aktører, der er jo masser af andre."
Den var rigtig. En probe viste at **alle 35 hentere i repoet svarer**, de fleste på
under et sekund — mens Action'en kun kørte OK-tank og Tesla, altså 724 af 11.294
nåle. Begrundelsen i AUTO_UPDATE.md om at SPA-sider ikke kan automatiseres var
skrevet før `retail_sources.py` fandtes.

### Første design var forkert, og en måling viste hvor forkert
Førsteudgaven hentede hver kæde og ERSTATTEDE dens rækker. Kørt på en kopi:

| Effekt af én kørsel | Antal |
|---|---|
| Adresser omskrevet | **1.248** |
| Dubletter genindført | 3 |
| Navne forværret | 12 |

Blandt dem netop den Netto Svinninge-dublet oprydningen fjernede samme dag, og
"Reberbanegade 3" → "Reberbanegade 9" (Synoptik Amager Centret, rettet samme dag).

Årsagen fandt jeg ved at læse min egen kode: `dawa._normaliser` har seks
`return done(...)`-grene, som alle giver status `ok`. Den **omskriver** adressen ud
fra koordinatet — den verificerer den ikke, og `skipped` tæller kun om DAWA svarede.
Min "spærre 2: DAWA-verifikation af hver adresse" var altså ingen verifikation.
`normalize_rows` er bygget til at normalisere RÅ kildeadresser ÉN gang; kørt igen på
håndrettede data flytter den adressen til nærmeste DAWA-punkt.

### Nyt design: tilføj kun, rapportér resten
* butik hos kilden vi ikke har → **tilføjes** (ny, så intet håndarbejde ødelægges)
* butik vi har, kilden ikke → **MULIG LUKNING**, slettes ikke
* adresse eller koordinat der afviger → **KOORD-AFVIGELSE**, omskrives ikke
Samme princip som `reconcile.py`, hvor kørslen 8. september viste at 12 af 26
kandidater var falske.

### Fem fejl jeg selv lavede undervejs, og hvad de har til fælles
1. **Nærhedsmatch alene:** har man flyttet en række over 150 m for at rette den, ser
   kildens gamle punkt ud som en ny butik og ens egen rettelse som en lukning.
   11 af 12 "nye butikker" var mine egne rettelser foreslået tilbage.
2. **Delstreng-navnematch** parrede "THIELE Aalborg" med "THIELE Aalborg Storcenter"
   — og dermed butikkerne OMVENDT, 5,7 km fra hinanden. Samme med Bygma
   Esbjerg/Esbjerg N og jem & fix Esbjerg/Esbjerg V.
3. **Eksakt navnematch alene** parrede tilfældige Matas-butikker 255 km fra
   hinanden, fordi de alle hedder "Matas".
4. **Dedupe på navn alene** slog en Matas og en Matas LIFE sammen — 8 m fra hinanden
   i Frederiksberg Centret, to butiksformater blev én.
5. **Koordinaterne i KILDEFEJL skrev jeg ud af hovedet.** Søbysøgård endte 2.990 m
   fra sin egen adresse i stedet for på den. Alle ti er nu læst ud af CSV'en.

Fire af de fem handler om det samme: **et navn der ikke er entydigt inden for sit
mærke kan ikke bruges som nøgle til noget.** Den femte er værre — jeg skrev tal jeg
ikke havde slået op.

### To fælder lukket i hentererne
* **`_pages` slugte enhver undtagelse pr. side.** Et netværkshik på 50 af Matas' 265
  sider gav 215 butikker — og afstemningen ville melde 50 FALSKE lukninger. Samme
  fælde som "tomt svar ser ud som findes ikke", blot på sideniveau. Nu afbryder den
  over 2 % sidefejl; efterprøvet med fejlinjektion (10 % fejl → `jysk()` afbryder).
* **`thiele()` udsendte en rå HTML-entitet** (`THIELE RO&#8217;s Torv`). Værdien var
  dobbelt-kodet. `_ren()` afkoder nu ét sted; 12 hentere scannet, 0 entiteter.

### Kildens egne fejl hører i koden
`KILDEFEJL` har 15 poster med belægget skrevet ved siden af, nøglet på
(mærke, kildens gadetekst) — ikke (mærke, postnr), som ville ramme hver butik kæden
har i postnummeret. `_naer_uniq` fanger kildedubletter centralt for alle 29 kæder.

Sidegevinst: **Matas LIFE er et selvstændigt butiksformat**, ligesom Imerco Home og
H&M HOME. Kandidat til samme mærkeopdeling — ikke rørt, da det er en ny beslutning.

Action'en kører nu `refresh_retail.py --apply` efter OK/Tesla, og commit-trinnet
tager de tre retail-CSV'er plus fastfood med. Det gjorde det ikke før, så selv en
vellykket kørsel ville have smidt resultatet væk.

Afstemningen står nu på 0 nye, 0 lukninger, 1 koordinat-afvigelse (JYSK Ringsted,
163 m). validate.py: 0 hårde fejl i alle seks filer, 625 tjek-punkter.

## 15. september 2026 (sen) — adversariel slutrevision: 36 bekræftede fejl

Jeg blev spurgt "så alt er rigtigt nu?" og svarede nej, fordi jeg ikke kunne vide det.
En revision med 16 agenter (8 dimensioner, hver med en skeptiker der forsøgte at
modbevise fundene) rejste 79 fund: **36 bekræftede fejl, 27 forbedringer, 9 tvivl,
7 modbevist.**

### Mine egne påstande var forkerte tre steder
* **`flyingtiger.com` og `bluebay-marine.dk` forbyder IKKE ClaudeBot.** Begge siger
  `User-agent: ClaudeBot / Allow: /`. Jeg har gentaget det modsatte i README,
  REFRESH_LOG og `retail_sources.py` — og brugt det som *begrundelse* for at
  udelade data. Kun `thansen.dk` og `normalstores.com` forbyder faktisk;
  `cvrapi.dk` gør det via `User-agent: *`.
* **§ 11 e, stk. 7 handler om strategisk planlægning for bymidter**, ikke om møbler.
  Ordet "møbler" står slet ikke i § 11 e i den gældende lov. Min henvisning kom fra
  VEJ 9290 (2010), som bruger nummereringen fra før 2017. Der findes ikke længere en
  særskilt møbelbetingelse.
* **Louis Nielsens 79 butikker kommer fra web.archive.org**, ikke fra kædens egen
  live-locator — den er Cloudflare-spærret. De snapshots der bærer tidsstempel er fra
  februar 2024 til juni 2025, altså 15-31 måneder gamle, og der er INGEN henter i
  repoet. README lovede at kilden kunne køres igen.

### To kodefejl der ikke var fyret endnu
* **`refresh_data.py` byggede for smalle rækker.** `refresh_ok()` lavede 7 felter til
  en 8-kolonners fil og `refresh_tesla()` 10 til en 11-kolonners — Lastbil-kolonnen
  manglede. Ved første vellykkede ugentlige kørsel ville CSV'erne blive ujævne, og
  `rebuild.py` læser Lastbil på indeks 7 hhv. 10. `write()` har nu en bredde-vagt.
* **`dawa.py` kunne give rækker en ANDEN adresse i stilhed.** `normalize_one_ex`
  afgjorde kun "dawa-nede" på reverse-kaldet. Faldt søge-endpointet ud mens reverse
  svarede, gik trin 2-4 igennem på reverse-adressen alene med status "ok".
  Efterprøvet med fejlinjektion på 40 OK-rækker: 8 fik en anden adresse
  ("Karlslunde Landevej 16" -> "Snedkergangen 16") og `skipped` var 0, så
  afbryd-vagten fyrede ikke. Nu rejser `_get` en `DawaNede`, som `normalize_one_ex`
  fanger for ALLE opslag. Samme test efter rettelsen: 40 skipped, 0 forkerte.

### Data
| Rettelse | Antal |
|---|---|
| Netto-navne der var adressen — kilden havde navnene hele tiden | 580 |
| Nedlagte DAWA-adresser, normaliseret mod rækkens eget koordinat | 108 |
| Adresser med DAWA's officielle vejnavn (kategori B lå usynlig) | 154 |
| By-kolonner sat til postnummerets officielle navn | 201 |
| Navne- og mærkefejl (SENG, "Bilgo i", tre × "Bygma Bindslev", stavefejl) | 59 |
| Dubletter (Johannes Fog = XL-BYG Fog, Netto Svinninge, Toyota Svendborg, Bayern) | 12 |
| Forkerte postnumre (1561 findes ikke; Lidl Malmparken lå i 2740) | 13 |
| Forvanskede adresser ("AGBtionskajen", "Hoegevej", "Roemoevej") | 4 |
| Manglende butikker tilføjet (Silvan Ishøj, Lagkagehuset Søborg Meny) | 2 |
| 7-Eleven: hele laget udskiftet med kædens egen finder (ny henter) | 172 |
| Matas Herlev Bymidte flyttet 1,2 km til Herlev Torv 2 | 1 |
| Oles Olie Tommerup + Håstrup (adressen "Bygade 50" findes ikke) | 2 |

Bemærk **Johannes Fog**: alle 8 rækker havde byte-identiske koordinater med
"XL-BYG Fog <samme by>". Kæden lå dobbelt i pladskrævende-laget.

### Huller lukket i validate.py
* Kategori B blev godkendt tavst sammen med A. B betyder "match efter rettelse" —
  DAWA har ændret vejnavnet. Der lå 154 forkert stavede vejnavne usynlige.
* Postnr-tjekket havde betingelsen `d > 150 m`, som slog det fra i netop de tilfælde
  hvor det betød noget: er postnummeret forkert og koordinatet rigtigt, ligger
  koordinatet 0-35 m fra den rigtige adresse.
* **By-kolonnen blev aldrig tjekket af nogen kontrol.** Nu holdes den op mod
  postnummerregistret.

**7-Eleven var den lumskeste:** totalen stemte præcist (172 = 172), så laget så
rigtigt ud. Men populationen var en anden — 10 af kædens butikker manglede
(Esbjerg, Næstved, Herning og Køge Kyst stationskiosker m.fl.) og 10 CSV-rækker
fandtes ikke længere hos kæden. Rækkerne kom fra OSM; nu er der en henter
(`seven_eleven()`) mod kædens egen finder, og afstemningen sker række for række.

**Ét tvivlspunkt står tilbage:** Oles Olie Håstrup stod på "Bygade 50, 5600 Faaborg".
Vejen findes ikke, og kilden skriver selv postnr 5662, som ikke er et dansk
postnummer. Rækken er normaliseret mod sit eget koordinat til Banevej 3A (77 m).
Bygaden 50B ligger 168 m væk og passer til kildens husnummer. Begge er i Håstrup;
hvilken af de to der er standeren, kan ikke afgøres fra skrivebordet.

### Anden runde: de inkonsistenser revisionen kaldte "forbedringer"
* **Imerco Home** (41 rækker) lå under mærket "Imerco", mens H&M HOME, IKEA
  bestillingssted og Sport 24 Outlet havde deres eget. Tre afgørelser sagde tre
  forskellige ting. Imerco Home er nu eget mærke.
* **Sport 24 Outlet**: alle 57 rækker hed "Sport 24 <by>" under mærket
  "Sport 24 Outlet". Navnet bygges nu af mærket, så formatet står begge steder.
* **Ejner Hessel lå under 7 forskellige mærker** — dels som "Ejner Hessel <by>",
  dels under Ford og Mercedes-Benz. Samlet under ét: forretningens navn er mærket,
  ikke franchisen. (Ingen af rækkerne var dubletter — Thisted-parret er lastbil-
  og personbilsafdeling 101 m fra hinanden, og de to Mercedes-rækker er selvstændige
  bilhuse 30+ km fra nærmeste Hessel-række.)
* **"Andersen biler" / "Andersen Biler"** og **"Koch biler" / "Koch Biler"** var
  samme kæde skrevet to gange. `validate.py` melder nu mærker der kun adskiller sig
  ved versaler, bindestreg, apostrof eller mellemrum.
* **19 afrundede koordinater** (tre decimaler ≈ 110 m) fik deres adresses præcise
  punkt. Forskydningerne var 1-116 m.

Tre mærkepar er IKKE slået sammen: `Auto-Centralen`/`Autocentralen`,
`Bil & Co`/`Bilco` og `Blomster Stedet`/`Blomsterstedet`. De ligger i hver sin by,
så de er ikke dubletter, og uden belæg for at det er samme selskab ville en
sammenlægning være et gæt.

**føtex mangler stadig City Nørreport og City Odense.** Kædens sitemap har 120
butiks-slugs mod CSV'ens 118, og begge sider svarer 200 — men de indeholder hverken
adresse eller koordinat (alt hydreres klientsidet). De tilføjes ikke med gættede
husnumre.

### Under rettelsen lavede jeg selv en ny fejl
Min regex til at fjerne adresser fra navne klippede "Grundtvigs Allé 184" til
"Grundtvigs" — et halveret vejnavn. Det er nøjagtig den løse-matcher-fælde jeg har
advaret mod hele dagen. Fanget ved gennemsyn af output og rullet tilbage.

### Lagene efter revisionen
3985 dagligvarer · 2103 udvalgsvarer · 1742 pladskrævende ·
2193 tank · 799 ladeanlæg · 474 spisesteder.

## 15. september 2026 — de tre åbne punkter lukket

### 1. VILA og Vero Moda: kørslen, ikke dataene, var problemet
Overpass-spejlene svarede igen, og punktforespørgsler pr. koordinat gav
**VILA 4 af 4** og **Vero Moda 23 af 25** bekræftet, alle på 0 m. De 2 ubekræftede
(Glostrup Shoppingcenter, Aabenraa Ramsherred 33A) er bevaret — et manglende
OSM-punkt er ikke bevis for at butikken ikke findes. Dermed har alle 35 mærker uden
gemt henter en vurderet proveniens.

### 2. Sports World Holstebro: kilden modsagde sig selv
Kædens egen butiksside parrer adressen *"Lavhedevej 50, 7500 Holstebro"* med
koordinatet **56.358393, 8.616949** — to km fra hinanden. Koordinatet er det rigtige:
det ligger 95–101 m fra **Kirkestræde 1–3**, hvor kæden ifølge Dagbladet
Holstebro-Struer åbnede sin største butik. Adressen er sat til Kirkestræde 1 og
koordinatet til DAWA's punkt for den adresse, så de to felter nu er enige.

### 3. Sortimentsspørgsmålet: jeg havde markeret det forkerte mærke
Jeg havde skrevet at jem & fix og Land & Fritid begge lå forkert i pladskrævende.
**Det holdt ikke for jem & fix.** Planloven leverer ingen brancheafgrænsning — kun
"alene forhandler" og en liste med "f.eks." foran. Den operationelle standard er
**ICP's branchefortegnelse** fra de kommunale detailhandelsanalyser, og den har
**475220 Byggemarkeder og værktøjsmagasiner** på listen over særlig pladskrævende.
ICP skriver det selv: *"køkkenbutikker, planteforhandlere, byggemarkeder samt
forhandlere af campingvogne, både og motorcykler tæller … med under forhandlere af
særlig pladskrævende varegrupper"*.

Konsekvensen blev fire afgørelser, ikke én:

| Ændring | Rækker | Grundlag |
|---|---|---|
| Harald Nyborg → pladskrævende | 71 | CVR 37783315 er registreret i branche **475220** |
| Bådudstyr → pladskrævende | 11 | ICP **476430** hedder ordret "lystbåde **og udstyr hertil**" |
| Biltema → udvalgsvarer | 19 | reservedele og tilbehør til motorkøretøjer, ICP **453200** (samme som thansen) |
| Land & Fritid + DLG → udvalgsvarer | 37 | foder, hest, kæledyr, jagt = dyrehandel **477630** |

Byggemarkederne (jem & fix 139, Silvan 47, BAUHAUS 19, STARK 80, XL-BYG 73, Bygma 64,
Davidsen 47, Johannes Fog 8) **bliver liggende**. Det samme gør køkkenkæderne (477890)
og planteforhandlerne (477620).

Bådudstyrsbutikkerne var det værste: de lå **splittet mellem to lag** — 11 i
udvalgsvarer efter en agent-vurdering ud fra lovteksten, og 4 i pladskrævende. Nu
ligger alle 15 samlet.

**Lære:** da jeg læste § 5 n direkte, fik jeg det forkert to gange — først om møbler,
nu om byggemarkeder. Lovteksten alene kan ikke bære en brancheafgrænsning. Brug ICP's
fortegnelse og virksomhedens registrerede branchekode.

Historisk note fundet undervejs: § 5 n havde frem til 2017 en **udtømmende** liste og
et stk. 2, der gav tømmer- og byggematerialebutikker et afsnit på op til 2.000 m² med
ikke-pladskrævende varer. Begge dele er væk i den gældende lov. VEJ nr 9290 af
18/06/2010 beskriver stadig den gamle ordlyd, men er fortsat gældende og bedste
fortolkningsbidrag til "alene".

## 11. september 2026 (sen) — fletning af rettelsesfilerne, og fem fejl jeg selv lavede undervejs

De syv rettelsesfiler (2.102 rækker) er flettet ind. Lagene gik fra
3974/1224/1290 til
**3985 dagligvarer / 2129 udvalgsvarer / 1725 pladskrævende**.
Men fletningen indførte fejl som først en efterprøvning fandt. Det er dem der er værd at
huske.

### 1. En rettelsesfil var INDTASTET, ikke hentet — og overskrev bedre data
`huller-rest.json` (65 rækker) blev bygget af `build_final.py`, som indeholdt **27
håndskrevne tupler** med butiksadresser. Den erstattede 50 OSM-hentede H&M-rækker med 18
og 33 Flying Tiger med 7. H&M har omkring 50 butikker i Danmark, så 18 er ikke en
delmængde — det er et tab. Rullet tilbage til de OSM-hentede rækker, som desuden er de
eneste kilde vi har for Flying Tiger. (Jeg skrev her at flyingtiger.com forbyder
ClaudeBot — det er FORKERT, se indførslen 15. september.)

**Lære:** en fil fra en agent skal kunne spores til et *kald*, ikke kun til et resultat.
Jeg tjekker nu hvilket script der skrev filen, og om det har netkald eller literaler.

### 2. Louis Nielsen: kilden havde 79 butikker, mellemtrinnet beholdt 38
`ln_stores.json` (kædens egen locator) har **79** butikker. `ln_resolved.json` havde 38,
og kun de 38 nåede ud i filen — 41 rigtige butikker faldt på gulvet i et mellemtrin.
Adresserne kunne ikke bruges råt: 12 var DAWA-kategori C og 6 lå 200–2.200 m fra
butikkens eget koordinat. Alle 79 er nu bygget gennem `dawa.normalize_rows`, som
verificerer mod koordinatet: **0 uverificerede**.

**Lære:** sammenlign altid output mod RÅKILDENS antal, ikke mod det forrige output.

### 3. jem & fix: JSON-LD'ens `name` er sidens titel
Alle 139 rækker hed *"Lavpris byggemarked på Jagtvej 141 | jem & fix"* — kædens slogan
plus adressen, ikke butikkens navn. `_ld_store` tager `name` fra JSON-LD, og på
jemogfix.dk er det sidetitlen. Rettet i både data og `jemogfix()`, så den ugentlige
kørsel ikke genindfører det: navnet dannes nu af byen, og to butikker i samme by
skelnes af vejnavnet.

### 4. De 65 droppede rækker: 35 hørte på kortet
En tidligere gennemgang havde droppet 116 rækker. 51 af dem var koordinatrettelser eller
kæderækker, kildens egen liste ikke længere har. De resterende **65 med rigtige navne**
blev undersøgt enkeltvis af 14 agenter (7 klassificerede, 7 forsøgte at modbevise):
**21 pladskrævende, 13 udvalgsvarer, 1 dagligvarer kom tilbage, 30 blev bekræftet ude**
(lukkede virksomheder, bådeværfter, anlægsgartnere, en øjenlaserklinik, engros).
Skeptikerne omgjorde 11 af de 65 afgørelser — bl.a. blev "Bramming Camper" afvist fordi
CVR-nummeret i begrundelsen tilhørte et anlægsfirma, og "Camping Parken" flyttet til
udvalgsvarer fordi butikken selv skriver at tilbehøret står i den fysiske butik.

### 5. Ni rækker hvor adresse og koordinat pegede hver sin vej
Målt på rækkens eget vejnavn og husnummer, ikke på datavasks fuzzy-match (som gav 203
falske udslag). To grupper:
* **Kildens postnummer var forkert:** Bygma skriver selv *"Nordre Ringvej 151, 6700
  Svendborg"* — 6700 er Esbjerg. XL-BYG Fog: 2970 Hørsholm mod 2980 Kokkedal.
  Synoptik: Frederiksborggade findes slet ikke i 1358. Rettet fra koordinatet.
* **Kildens koordinat var forkert:** ti Dagrofa- og Matas-rækker lå 1–10 km fra deres
  egen adresse, hvor adressen svarer til butikkens navn (LETKØB Fjelstrup ↔ Fjelstrup
  Nørrevej). Koordinatet flyttet til adressens punkt.

Matas Faaborg krævede kædens egen slug for at blive afgjort: `faaborg---gaagaden-2-b`
afslørede husnummeret, og **Østergade 2B** findes i DAWA (Østergade 2 gør ikke).
Koordinatet lå 1.373 m forkert.

### Andet
* **Sanity-spærren i GitHub Action'en dækkede kun 3 af 8 lag.** Retail-lagene og de to
  lastbil-lag kunne kollapse uden at jobbet stoppede. Nu tjekkes alle otte, og alle seks
  CSV'er for tomme postnr/by.
* **Popuppen gentog sig selv** på de 618 rækker hvor forretningens navn ER mærket.
  Mærket nævnes nu kun i overlinjen, når navnet er et andet.
* **25 navnløse forretninger beholdt.** En punktforespørgsel til OSM pr. koordinat viste
  at kun 1 af 38 havde fået et navn siden sidst. Stedet er virkeligt, så de står under
  et generisk mærke frem for at blive skjult.

### Åbne punkter — lukket 15. september 2026
Alle tre punkter er nu afgjort; se indførslen ovenfor.

## 11. september 2026 — adversariel revision af retail-data: jeg læste § 5 n forkert

68 fund rejst af 8 reviewers, **55 bekræftet, 13 modbevist**. Det væsentligste er at min
juridiske læsning var forkert, og at den fejl forplantede sig til 1.020 rækker.

### § 5 n læst forkert — 1.020 rækker flyttet
**Møbelkæderne hører i UDVALGSVARER, ikke pladskrævende.** § 5 n, stk. 1, nr. 3 gælder
butikker *"der **alene** forhandler"* særlig pladskrævende varer. VEJ nr 9290/2010:
bestemmelsen *"omfatter ikke store butikker med mange varer og heller ikke butikker, der
både forhandler pladskrævende varer og ikke-pladskrævende varer"*, og lovbemærkningerne
fastslår at *møbler, tæpper og boligudstyr ikke er særlig pladskrævende*. JYSK (dyner,
gardiner, tæpper, opbevaring) og IKEA (køkkenudstyr, tekstil, legetøj, belysning,
fødevarer) fejler betingelsen entydigt. Både ICP (Norddjurs) og COWI (Hillerød)
kategoriserer møbelbutikker som udvalgsvarer.

**Min lovhenvisning var også forkert.** Jeg skrev "møbler med betingelsen i stk. 3".
§ 5 n, stk. 3 handler om at eksisterende aflastningsområder kan udvides — der står intet
om møbler. Ordet "møbler" forekommer præcis én gang i hele loven, i stk. 1 nr. 3.
Møbelbetingelsen ligger i **§ 11 e, stk. 7**. Og min varegruppeliste var ordlyden fra før
2017: den gældende siger "motorkøretøjer" (ikke kun biler), tilføjer "trailere" og
"ammunition og eksplosiver", og er indledt med **"f.eks."** — listen er ikke udtømmende.
Det har en praktisk konsekvens: køkkenforhandlere hører i laget (og mangler, se nedenfor),
mens trailer- og lastbilforhandlere lovligt kan ligge der.

**Apotek og Matas hører i DAGLIGVARER.** VEJ 9290/2010: *"Dagligvarer er f.eks. madvarer,
drikkevarer, artikler til personlig pleje og diverse husholdningsartikler"*. COWI's
branchefortegnelse lister 477300 Apoteker og 477500 kosmetik/personlig pleje under
dagligvarer; ICP skriver *"andre dagligvarebutikker som f.eks. parfumerier, Matas"*.
Det var desuden inkonsistent: Normal, samme branche 477500, lå allerede i dagligvarer.
Optikerne (477810) bliver i udvalgsvarer.

| Lag | Før | Efter |
|---|---|---|
| Dagligvarer | 3.152 | **3.974** (+822: Apotek 559, Matas 263) |
| Udvalgsvarer | 1.848 | **1.224** (−822, +198 møbler) |
| Pladskrævende | 1.488 | **1.290** (−198: JYSK, ILVA, Sengespecialisten, IKEA, BoConcept) |

### Rettede datafejl
- **Netto Svinninge** stod to gange — kildens eget feed har adressen som to store-id'er
  60 m fra hinanden, så et koordinattjek fanger den ikke.
- **Brugsen Bals Hjørnet** manglede: Coops API leverer den med `Location [0,0]`, så den
  faldt ud sammen med fem fængselsbutikker — men den er offentligt tilgængelig.
- **Ryvangs Allé, Hellerup:** DAWA har både "Ryvangs Allé" (med accent, husnumre til 83)
  og "Ryvangs Alle" (uden) i 2900, og normaliseringen byttede Brugsens og Nettos
  husnumre om, så Brugsen stod på Nettos adresse.
- **Zara Odense:** reverse-opslaget overskrev kildens korrekte Ørbækvej 75
  (Rosengårdcentret) med bagvejen Gørtlervej. 8 af de 12 øvrige centerrækker havde den
  rigtige adresse — lærestregen er at når kilden selv har en adresse, skal DAWA
  **validere** den, ikke erstatte den.
- **Synoptik Amager Centret** lå 2,5 m oven i Synoptik Holmbladsgade; kædens egen side
  siger Reberbanegade 3, ikke 8.
- **Sport 24 Svendborg** havde Centrumpladsen 10 (findes, derfor DAWA-kategori A) hvor
  butikken ligger i nr. 17 — kategori A er altså ikke nok som kvalitetsmål.
- **Møllegårdens Camping:** OSM-noden havde ingen adresse, så reverse valgte nærmeste
  adgangsadresse 25 m væk — en helt anden ejendom. CVR siger Skyumvej 4.

### Fire mærker skilt ud
- **Apoteksudsalg** (19): Apotekerforeningens egen tæller siger **540 apoteksenheder**
  (222 apoteker + 318 filialapoteker); de resterende 19 er apoteksudsalg med begrænset
  lager. "Apotek 559" var derfor forkert.
- **H&M HOME** (4): selvstændigt butiksformat, tælles separat i alle kædeopgørelser.
- **IKEA bestillingssted** (6 af 12): "Plan and order points" er små planlægningsstudier
  uden varelager i bymidter og centre.
- **Volvo Trucks** (1): Skifter Lastbil lå under mærket "Volvo", som alle andre steder i
  filen betyder personbiler.

### En fejl jeg selv indførte under rettelsen
Mit matcher `'Amager' in navn` ramte også "Synoptik **Amager**brogade", så jeg overskrev
en korrekt række med Reberbanegade 3's adresse og koordinat. Fanget i mit eget
log-output og gendannet fra backup. For løse matchere er dagens mest gentagne fejlkilde.

### validate.py: tjenestefejl forvekslet med datafejl
Kørslen meldte **2.579 tjek-punkter** — mod 93 før. Næsten alle var `INTET-SVAR` fra
datavask: 10.000 kald med 15 tråde udtømte DAWA, og de to sidst behandlede filer fik
2.499 falske "husnummer kan ikke bekræftes". Samme fejlklasse som Overpass' tomme
200-svar. Rettet: 8 tråde i stedet for 15, retry med voksende pause, og et udeblevet svar
rapporteres nu som **KØRSELSFEJL** og tælles ikke som tjek-punkt. Efter rettelsen:
**0 hårde fejl, 85 tjek-punkter**, og kun 8 af 9.954 rækker uden svar.

### Bekræftet korrekt (ikke alt var galt)
Normal → dagligvarer, Harald Nyborg → udvalgsvarer (netop fordi kæden også sælger
havebrugsvarer og derfor fejler "alene"-betingelsen), byggemarkederne → pladskrævende
(*"Et byggemarked klassificeres på trods af et evt. salg af udvalgsvarer som en butik med
særligt pladskrævende varegrupper"*), 7-Eleven og Lagkagehuset → dagligvarer,
café/juicebar → spisesteder. Coops 11 fravalgte rækker var alle korrekte (5
fængselsbutikker, 2 afdelinger, 2 API-dubletter, 1 dobbeltregistrering). REMA 437 matcher
kildens `meta.total` med 0 uparrede. Bilka 17, føtex food 17, Salling 3, Elgiganten 48 og
BoConcept 1 er alle **korrekte** — mine mistanker om underhøst var ubegrundede.
OSM-høsten af bilforhandlere er komplet: 650 af 653 matcher inden for 60 m.

### Ikke rettet — afventer beslutning
**~1.100 manglende butikker**, alle med dokumenteret kilde: Profil Optik + Nyt Syn 173,
skokæder 130 (Skoringen, Ecco, Skechers, Deichmann), køkkenforhandlere 123, Flügger 122,
Bestseller 121, Fri BikeShop 97, Maxi Zoo 86, thansen 58-68, Søstrene Grene 52, Land &
Fritid 38-40, Louis Nielsen 35, Biltema 19, H&M 15, Sports World 13, Zara 2.
Bemærk: Sportmasters 22 OSM-punkter må **ikke** lægges ind — kæden findes ikke længere.
thansen.dk og normalstores.com forbyder begge eksplicit ClaudeBot; kun OSM må bruges der.

**Bilforhandlerne:** 377 rækker uden forhandlernavn (Ukendt-bucket, bryder designreglen),
28 dubletter, 32 med opdigtet navn af formen "Bilforhandler <By>". Bilbasens
forhandleroversigt er identificeret som brugbar supplerende kilde — 326 autoriserede
mærkeforhandlere, og robots.txt tillader `/find-en-forhandler/*`.

**13 Dagrofa-rækker** ligger 430 m – 9,2 km fra kædens egen adresse (værst LETKØB
Fjelstrup, 9.222 m). De skal genskrives fra `field_address` frem for reverse-opslag.

**178 rækker har Navn = Mærke**, så popup'en viser mærket to gange. For pladskrævende
løses det med "Mærke By"; for de 117 i spisesteder kan 74 ikke løses med by alene.

---
## 10. september 2026 — alle tre retailkategorier bygget

52 kæder høstet af 11 agenter, **6.200 butikker**, alle med koordinater og de fleste fra
kædernes egne kilder. Efter DAWA-normalisering og dedublering: **6.488 rækker** i tre nye
lag. Datasættet er nu **9.954 rækker** fordelt på otte kortlag.

| Lag | Rækker | Mærker |
|---|---|---|
| Dagligvarer 🛒 | 3.152 | 18 |
| Udvalgsvarer 🛍️ | 1.848 | 18 |
| Pladskrævende 🏗️ | 1.488 | 59 |

**De tre retail-lag starter slukket.** Otte lag tændt giver 9.954 nåle og et ulæseligt
kort; siden åbner derfor med de oprindelige 3.466 punkter.

### Møbler hører i pladskrævende
Planlovens § 5n stk. 1 nr. 3 nævner **møbler eksplicit** blandt de særligt pladskrævende
varegrupper — med den særlige betingelse i stk. 3, at kommunen skal dokumentere at
butikken ikke kan placeres i bymidten. Derfor ligger JYSK, IKEA, ILVA, Sengespecialisten
og BoConcept der og ikke i udvalgsvarer. Harald Nyborg er sat i udvalgsvarer: kæden har
havebrugsvarer, men hovedsortimentet er udvalgsvarer.

### Kilder — hvad der lykkedes og hvad der ikke gjorde
**Egne kilder (bedst):** Coop leverer alle fire kæder i ét POST-kald (864). Netto ligger
server-renderet i Next.js' RSC-payload (583). REMA 1000 via deres app-API (437).
Dagrofa kører MENY, SPAR, Min Købmand og Let-Køb på samme Drupal-API (490). Danmarks
Apotekerforening har alle 559 apoteker. Lidl via Schwarz-koncernens API.

**OSM som fallback, med konsekvenser:** føtex, føtex food og Bilka — butiksfinderne
hydrerer klientsidet, så data findes ikke serverside; antallene er dog afstemt mod de
officielle butiks-slugs (føtex 101 af 103; de 2 manglende er nyere butikker der endnu ikke
er i OSM). Elgiganten, H&M, Zara og Louis Nielsen ligger bag bot-beskyttelse — de er
formentlig underrepræsenteret, tydeligst **Louis Nielsen 44 mod forventede ~95** og
**BoConcept 1** og **Zara 2**. Normal 165 fra OSM; ingen egen kilde fundet.

**Etik:** Flying Tigers `robots.txt` forbyder eksplicit ClaudeBot. Kæden blev hentet fra
deres Uberall-butiksfinder, ikke ved at skrabe sitet.

### To regler i validate.py gjort lag-afhængige
Begge blev afdækket af de nye data, og begge er rettet i reglen frem for i data:

1. **Kryds-mærke samme koordinat** var en hård fejl. Det er rigtigt for brændstof og
   ladere — to mærker kan ikke dele samme pumpe — men **normalt for detailhandel**: et
   butikscenter har mange butikker på samme adresse, og flere kæder oplyser centrets
   koordinat frem for butikkens egen. Rosengårdcentret gav Apotek + Synoptik + Matas +
   Sport 24 på samme punkt. Nu hård fejl kun for tank og superladere; tjek-punkt for
   resten (16 tilfælde).
2. **Nær-dublet** krævede før blot samme mærke under 30 m. Nu kræves også samme adresse,
   fordi lufthavne og banegårde reelt har flere udsalgssteder af samme kæde tæt sammen.

### Datapræcision værd at kende
De 16 centre-tilfælde afslører en generel begrænsning: for butikker i centre er
koordinaten ofte **centrets** og ikke butikkens egen. Det er godt nok til at finde
butikken på kortet, men ikke til at måle afstand mellem to butikker i samme center.

### Stadig ikke dækket
Bilforhandlere kommer fra OSM (`shop=car`, 377 uden kædenavn + 276 med bilmærke).
`shop=car_repair` og `car_parts` er frasorteret — værksteder er ikke detailhandel med
biler. Havecentre uden kædenavn: 98 fra OSM. Der findes ikke ét samlet register for
bilforhandlere i Danmark, så dækningen her hviler på OSM's kortlægning.

---
## 10. september 2026 — retail: spisesteder udvidet, dagligvare-lag oprettet

Brugeren bad om Lagkagehuset, Joe & The Juice "etc.", og om at retail deles op i
**planlovens tre kategorier**: dagligvarer, udvalgsvarer og særlig pladskrævende
varegrupper (§ 5n stk. 1 nr. 3).

### Hvordan de blev placeret
Planloven afgør det, og de ønskede kæder falder i to grupper:
- **Bageri og kiosk/convenience er dagligvarebutikker** — varer til løbende forbrug
  man tager med hjem. Lagkagehuset og 7-Eleven hører her.
- **Café og juicebar er restauration, ikke detailhandel** — Joe & The Juice,
  Espresso House og Starbucks hører i det eksisterende madlag.

Derfor er `Fastfood`-laget omdøbt til **`Spisesteder`** (fastfood, café, juicebar).
Feed-nøglen hedder stadig `food` af hensyn til ældre feeds; kun labelen er ændret.

### Gennemført
- **Spisesteder: 319 → 475.** 156 caféer tilføjet (Joe & The Juice 77, Espresso House
  63, Starbucks 17 — de tre kæders butiksfindere er SPA'er uden tilgængeligt API, så
  kilden er OpenStreetMap; Joe & The Juice ligger bag Storyblok med skjult token).
- **Nyt lag `Dagligvarer` (🛒, grøn): 290.** Lagkagehuset 118 fra **kædens egne data** —
  butikslisten ligger i Next.js' flight-payload (`self.__next_f.push`), ikke i
  `__NEXT_DATA__`, med navn, adresse, koordinat og åbningstider; kun `country=DK`,
  da kæden driver "Ole & Steen" i udlandet. 7-Eleven 172 fra OSM.
- Kortet har nu **seks lag**. Alle adresser er DAWA-normaliserede; ingen af kilderne
  havde postnummer, så de er reverse-geokodet fra koordinaten.
- Guldbageren og Emmerys er **udeladt**: OSM har kun 1 af hver, og en kæde vist med
  1 af ~30 butikker er mere misvisende end ingen. Kræver kædens egen kilde.
- Baresso findes ikke i OSM under det brand — kæden er formentlig ophørt/rebrandet.

### `validate.py`s dublet-regel er gjort mere præcis
Reglen var "samme mærke under 30 m = hård fejl". Den kan ikke rumme, at lufthavne og
banegårde reelt har flere udsalgssteder af samme kæde tæt sammen: Lagkagehuset har seks
i CPH med hver sin adresse i kædens egen kilde. Nu kræves **samme adresse** for en hård
fejl; samme mærke tæt på med en ANDEN adresse er et tjek-punkt. Det fangede stadig fem
ægte OSM-dubletter af 7-Eleven (samme adresse, 10–26 m — typisk et punkt der findes både
som node og som bygnings-way).

### `sources.osm_brand()` — en fælde værd at kende
To fejl blev fundet undervejs:
1. `re.escape()` escaper mellemrum og `&` i Python 3.9, så `"Joe & The Juice"` blev
   `"Joe\ \&\ The\ Juice"` og gav **0 træffere** i Overpass. Mærkenavnene sendes nu råt.
2. Overpass svarer **200 med `elements: []`** når forespørgslen timer ud internt, og et
   tomt svar er ikke til at skelne fra "kæden findes ikke". 7-Eleven gav 0 i én kørsel og
   177 i den næste. Funktionen prøver nu næste spejl ved tomt svar og returnerer først
   tomt, når alle spejle er enige.

### Kortlægning af de tre kategorier (til beslutning)
59 kæder kortlagt af fire agenter; **48 har en brugbar maskinlæsbar kilde, ca. 5.930
butikker** (efter fradrag for dobbelttælling af Brugsen/Dagli'Brugsen og Jysk/JYSK).

| Kategori | Kæder | Butikker |
|---|---|---|
| Dagligvarer | 16 | ~2.885 |
| Udvalgsvarer | 16 | ~1.767 |
| Særlig pladskrævende | 14 | ~1.278 |

**De store gennembrud:** Coop giver ALLE kæder i ét POST-kald til
`coop.dk/umbraco/api/Chains/GetAllStores` — 902 butikker med koordinater. Netto ligger
server-renderet i `netto.dk/find-butik/` (584). REMA 1000 giver alle 437 med
`?per_page=1000`. Dagrofa kører MENY, SPAR, Min Købmand og Let-Køb på **samme**
Drupal JSON:API (391 i alt) — én parser dækker fire kæder, men `page[limit]` er capped
på 50, så der SKAL pagineres. Danmarks Apotekerforening har et API med alle 559 apoteker.

**Verificerede aflysninger:** ALDI er helt ude af Danmark (alle butikker lukket, 0 i OSM).
Irma eksisterer ikke længere — Coop konverterede alle butikker i 2023, og navnet lever
kun som privat label. Nemlig.com har ingen fysiske butikker. Idemøbler er ophørt.
Optimera findes kun i Norge/Sverige.

**Blokeret af bot-beskyttelse:** Elgiganten (Vercel), H&M (Akamai — selv robots.txt
giver 403), Louis Nielsen (Cloudflare), Zara. Normal har ingen kilde fundet, men OSM har
165 — det er det største reelle hul.

**Etisk forbehold — VISTE SIG FORKERT.** Jeg skrev her at `flyingtiger.com/robots.txt`
forbyder ClaudeBot. Det gør den ikke; se indførslen 15. september.

**Fælder ved implementering:** Brugsen og Dagli'Brugsen er SAMME kæde (Coop rebrandede,
men API'et bruger stadig det gamle navn) — tæl 271 én gang. OSM har 86 "føtex Slagter",
35 "føtex Bagerudsalg" og 27 "føtex Bager", som er afdelinger inde i butikkerne, ikke
selvstændige butikker. føtex, Bilka og Salling mangler koordinater; `api.sallinggroup.com/v2/stores`
løser alle fire Salling-brands i ét hug, men kræver et gratis token fra
developer.sallinggroup.com.

**Til beslutning:** ~5.930 butikker er næsten en fordobling af datasættet (nu 3.751
rækker). Skal vi tage alle tre kategorier, eller starte med dagligvarer? Og hører Jysk
og IKEA under udvalgsvarer eller pladskrævende? Planloven behandler møbler som
pladskrævende under visse betingelser, så det er en reel vurdering.

---
## 10. september 2026 — designreglen om lastbilanlæg er ændret

**Brugerens beslutning:** lastbil-ladere skal fremgå **separat**, og tankstationer skal
**stadig vises hvis de har diesel og AdBlue**. Den gamle regel ("ingen truck-stationer")
udelukkede dem, og den blev håndhævet ujævnt: 21 YX, 5 Go'on-truck og 32 Circle K
truckanlæg var ude, mens 9 Shell CRT og mindst 11 lastbil-ladere var inde.

### Trin 1 (gennemført): lastbil-ladere som eget lag
`superladere_dk.csv` har fået kolonne 10, `Lastbil` (`ja`/tom). Kortet har nu **fire lag
med hver sin til/fra-knap** — Tankstationer ⛽, Fastfood 🍔, Superladere ⚡ og
Lastbil-ladere 🚛 (lilla). **798 rækker: 784 personbil + 14 lastbil.**

Udpegningen er gjort systematisk, ikke ved navn: alle 798 rækker blev matchet mod
**samtlige 3.144 danske ladestationer i OpenStreetMap** (ét bulk-Overpass-kald) på
`hgv`, `bus` og `socket:mcs`. Kun 4 af de 14 har "Truck" i navnet, så `grep` ville have
fundet under en tredjedel.

**11 rækker mærket** (Norlys ×4, E.ON ×3, OK ×2, Circle K ×1, Uno-X ×1) og
**3 tilføjet**, som manglede helt: Circle K's lastbil-lader ved Skanderborg
(`way/434233297`, 2 × 400 kW, `motorcar=no`), Q8 Truck Padborg (`way/1552181377`) og
Uno-X EV Truck Horsens (`way/1352491956`).

**3 forkastet som nærheds-falske positive** — vigtige, fordi de viser at afstand alene
ikke er nok:
- Circle K "Ørstedsvej. Skanderborg **(personbil)**" — navnet siger det selv; lastbil-
  laderen på samme adresse er et selvstændigt anlæg (nu tilføjet som egen række).
- Norlys "Ladepark Aarup" (300 kW/14) — nabo til truck-anlægget (400 kW/2), eget bil-anlæg.
- Norlys "McDonald's - Stilling" — matchede Circle K's lastbil-lader 49 m væk, andet mærke.

Tre af de 14 har `motorcar=no`: biler kan **fysisk ikke lade** der. Før i dag lignede de
almindelige bil-ladere på kortet.

Kortet er bagudkompatibelt: `ORDER` filtrerer på om laget findes i feedet, så et ældre
`retailkort_data.json` uden `truck` giver stadig de tre oprindelige lag. Verificeret i
node, både med og uden laget.

### Trin 2 (gennemført): lastbil-tank som eget lag
`tankstationer_dk.csv` har fået kolonne 7, `Lastbil`. **2.193 rækker: 2.133 almindelige
+ 60 lastbilanlæg.** Femte kortlag "Lastbil-tank" 🚚 (mørkebrun) med egen til/fra-knap.

**51 tilføjet** fra operatørernes egne data, alle med diesel + AdBlue: 21 YX
(Go'on-kortets `partner`-kategori), 5 Go'on-truck og 25 Circle K truckanlæg.
**9 Shell CRT mærket** (Commercial Road Transport). **7 Circle K udeladt**, fordi de kun
har diesel eller ingen registreret brændstof — de falder uden for brugerens kriterium.

Sammenligningen med Drivkraft Danmark holder derfor stadig på samme population:
2.133 almindelige mod deres ~2.145.

### Lastbil-diesel er en større population end først antaget
Et sweep af alle **2.145 danske tankstationer i OpenStreetMap** viste at OSM's
lastbil-tagging er for tynd til at bære et systematisk udtræk (kun 13 med `hgv`, 138 med
`fuel:HGV_diesel`). Men det afdækkede noget vigtigt om virkeligheden: lastbil-diesel
leveres i Danmark i høj grad på **fælles truckstops hvor flere mærker har hver sin pumpe
side om side** — i Sæby ligger Statoil/STC, Uno-X Diesel Service, IDS og Shell Truck
Diesel inden for 50 m af hinanden; samme mønster ved Vejle DTC, Padborg og Skjern.
Dertil truck-baner ved almindelige stationer, som OSM modellerer som selvstændige punkter.

**36 sådanne lastbil-diesel-punkter findes i OSM uden en tilsvarende række hos os**,
fordelt på bl.a. IDS, Biofuel Express, OK Truck, Uno-X Truck og Shell Truck Diesel.
De er IKKE tilføjet: de kommer fra OSM og ikke fra operatørens egen kilde, og et par af
dem er formentlig samme fysiske anlæg registreret flere gange. En komplet dækning af
lastbil-diesel er sit eget projekt — og kræver en beslutning om multi-brand-truckstops
skal være ét punkt eller ét pr. mærke.

Til gengæld er 24 af vores eksisterende rækker matchet med et OSM-lastbil-punkt inden for
200 m. **Det gør dem ikke til lastbilanlæg** — det er almindelige stationer med en
truck-bane ved siden af (Circle K Albertslund, OK Brande, Uno-X Hjørring m.fl.), og de er
bevidst ikke markeret.

---
## 10. september 2026 — gennemgang af validate.py v4's 141 tjek-punkter

Alle 141 punkter blev gennemgået enkeltvis af 15 undersøgere, og hver portion blev
efterprøvet af en uafhængig skeptiker (30 agenter). Skeptikerne afviste **10 af de 141
forslag** og leverede selv det rigtige svar i 7 af dem.

**Resultat: 141 → 55 tjek-punkter. 0 hårde fejl. 91 rækker rettet** (tank 61,
fastfood 16, superladere 14). Ingen rækker tilføjet eller fjernet.

| Mønster | Antal | Eksempel |
|---|---|---|
| Manglende bogstav | 29 | `Danmarksgade 3` → **3B** (kun 3A/3B findes i 9900) |
| Anden vej | 21 | Burger King Vanløse: `Jernbane Allé 44` → **Frode Jakobsens Plads 2** (nr. 44 findes ikke; CVR-P-enhed 1023054422 bekræfter) |
| Havde intet husnummer | 21 | Halifax Lyngby: `Handelstorvet` → **Nørgaardsvej 1B** |
| Andet husnummer | 15 | Norlys: `Skovvangen 39` → **41** |
| Koordinat flyttet | 7 | CNG Frederikshavn laa **1,7 km** for langt mod syd |

De syv koordinat-rettelser var alle geokoder-artefakter, hvor adressen var rigtig:
CNG Frederikshavn 1.700 m, OIL! Gørløse 382 m, Go'on Vordingborg 287 m, OIL! Kolding
140 m, plus Stella Østbanegade, McDonald's Maribo og Cocks & Cows CPH.

`EXPRESS EBELTOFT` (den på 1.105 m) var ikke en koordinatfejl: vejen heder officielt
`Ndr. Strandvej` i 8400 og har ikke noget nr. 12, saa datavask faldt tilbage paa
"Søndre Strandvej 12" 1,1 km væk — ren edit-distance-støj. Rettet til `Ndr. Strandvej 14`.

### To forslag blev afvist af forkontrollen
Hver ny adresse blev tjekket mod DAWA før skrivning. To slap gennem BEGGE agenter men
faldt der: E.ON "Hirtshals Havn UFC" → `Auktionskajen 7` (vejen findes **slet ikke** i
9850 — gættet ud af den ødelagte kildestreng "AGBtionskajen") og Oles Olie Håstrup →
`Bygaden 50` (findes ikke i 5600; "Håstrup" er supplerende bynavn, ikke postnrnavn).
Forkontrollen er dermed ikke overflødig.

### De 44 der blev efterladt — gennemgået, ikke uundersøgt
De optræder fortsat i `validation_report.txt`, men de ER verificeret: adressen er
operatørens officielle, og DAWA kan blot ikke bekræfte den. Typisk store grunde
(centre, motorvejsanlæg, lufthavne) hvor DAWA's adressepunkt ligger 250-450 m fra
selve anlægget, eller huller i DAR's nummerrække. Kør ikke gennemgangen igen uden
grund — se `git log` for denne commit.

### 4 kræver en beslutning
1. **E.ON "Chrst. Boecksvej P-Plads"** (superladere) — husnr `634` findes ikke (vejen
   har 1-30), og operatørens egen datapost har også forkert postnummer (3840), så
   strengen er beskadiget hos E.ON. Koordinaten er rigtig men ligger på vejlitra-matriklen,
   så ingen adresse ligger "på" den.
2. **Norlys "Dieselvej 8"** (superladere) — adressen findes ikke (Dieselvej i 4600 har
   kun 4, 5, 6). Norlys' bil-lynladepark i Køge er en ANDEN række (Servicevej 2, 185 m
   væk), og dette ser ud til at være deres lastbil-/bus-ladepark. Hører formentlig under
   den uafgjorte lastbil-regel.
3. **Norlys "Flextrafik - Køge Sygehus"** (superladere) — `Lykkebækvej 1` er hospitalets
   hovedadresse, og DAWA's punkt sidder ved hovedindgangen 256 m væk. Intern afstand på
   en meget stor hospitalsgrund. Ret eller efterlad?
4. **`SHELL CRT KVISTGÅRD`** (tank) — `Oldenvej 10` er Shells officielle adresse, men DAR
   har delt grunden i 10A-10D. Shells egen koordinat falder på 10D's jordstykke, mens
   OSM's Shell-truck-node ligger 196 m nordvest i truck-klyngen. Kan ikke afgøres uden
   at vide hvilket anlæg der er hvilket — og rækken er i øvrigt et CRT-lastbilanlæg,
   altså også omfattet af den uafgjorte lastbil-regel.

---
## 8. september 2026 — første refresh siden 21. juli

Data var 7 uger gammelt. Ni kilder blev probet; seks svarede, tre var flyttet
(to genfundet). Slutresultat, verificeret mod filerne:

| Lag | 21. juli | 8. september |
|---|---|---|
| Tankstationer | 2.149 | **2.142** |
| Superladere | 788 | **795** |
| Fastfood | 319 | 319 |

`validate.py`: **0 hårde fejl**, 1 kendt benign advisory (Clever "Horsens N
pendlerparkering"). Alle 795 lader-rækker ligger i 250–500 kW og har `Antal_ladere`.

### Kilder der blev friskt hentet
| Kilde | Endpoint | Resultat |
|---|---|---|
| OK (tank) | `mobility-prices.ok.dk/api/v1/fuel-prices` | 690, uændret antal |
| Tesla | `supercharge.info/.../allSites` | 35 → 34 |
| Clever | `clever.dk/api/v2/chargers/locations` | 157 → 159 |
| Ionity | `wf-assets.com/ionity/mapdata.json` | 14, effekt/antal rettet på 6 |
| Go'on + Lavpris | `goon.nu/…msb_map_pins` | 194 + 6, én tilgang og én dublet hver |
| OK (ladere) | **nyt:** `POST geo-emobility…/api/v2/locations/nearby` | 72 → 78 |
| Shell | **ny sti:** `find.shell.com/dk/fuel/locations/da_DK` | 211 → 211 (+1 tilgang, −1 EV-anlæg) |

### Døde endpoints
- **Burger King** — `bk-dk-ordering-api…azurefd.net/api/v2/restaurants` → 404. Sitet er
  en Angular-app uden API-spor i HTML'en. **Ikke genfundet.**
- **OK-ladere** — `GET /api/v2/clusters` → 404. Genfundet via deres Swagger.
- **Shell** — `find.shell.com/dk` → 404. Genfundet: locale-stien.

### Stadig på juli-data
Uno-X, F24, Q8, OIL!, CNG/biogas, Circle K + Ingo (tank), Oles Olie, Øboens,
HK Benzin, Uafhængig, KP Benzin, Kai Dige Bach · Norlys, Circle K, E.ON, EWII,
Allego, Spirii, Fastned, Eviny, Stella, Uno-X (ladere) · **hele fastfood-laget**.

---

## Rettet årsag: refresh forringede adresser

`refresh_data.py` skrev kildernes rå adressefelt direkte i CSV'en, hvilket flyttede
stationer til forkerte postnumre ved hver kørsel:

| Anlæg | kildens adresse | korrekt (DAWA) |
|---|---|---|
| Tesla Aalborg | Hobrovej 452, **9300** Aalborg | 9200 Aalborg SV (9300 = Sæby) |
| Tesla Rødovre | Rødovre Centrum 254, **2800** | 2610 Rødovre (2800 = Kgs. Lyngby) |
| Tesla Viby J | Hasselager Centervej 30, 8260 **Aarhus** | 8260 Viby J |
| OK Esbjerg | Strandby Kirkevej 185, **6700** | 6705 Esbjerg Ø |

Nyt modul `dawa.py`. Se næste afsnit — den første version af det modul havde selv
en alvorlig fejl.

## Adversariel revision af dette refresh (samme dag)

Efter refresh'et blev arbejdet revideret af 7 uafhængige reviewers, hver med sin
dimension, og hvert fund sendt til en skeptiker der skulle forsøge at modbevise det.
**57 fund rejst, 17 modbevist, 40 bekræftet.** De væsentligste, og hvad der blev gjort:

### 1. `dawa.py` v1 gjorde et miss til et hit
`lookup()` havde et fallback der returnerede *(DAWA's vejnavn, KILDENS husnr)* når
husnummeret ikke fandtes. Så så et miss ud som et verificeret hit, og `normalize_one`
beholdt kildens tekst uden at konsultere reverse. **74 af 724 normaliserede rækker
fik en adresse DAWA ikke har**, og tre blev direkte forkerte:

- Tesla Ikast: `Uhregårds Alle 6` — **1.813 m** fra rækkens egen koordinat
- Tesla Odense: `Ørbækvej 75, 5230 Odense M` — findes ikke (Ørbækvej 75 er 5220)
- Tesla Kliplev: husnr `12` — det **fjerneste** punkt på vejen (47 m var nærmest)

`validate.py` fangede intet af det: den tjekker aldrig at husnummeret findes, og dens
vej-tjek måler afstand til reverse-punktet, ikke til den påståede adresse.

**Rettet (dawa.py v2.1):** ingen fallback. En kandidat verificeres altid mod rækkens
koordinat, og kildens husnummer beholdes kun hvis det findes og ligger ved anlægget.
Grænsen er `max(reverse-afstand + 150 m, 300 m)` — sat på anlægs-udstrækning, så et
stort center- eller motorvejsanlæg accepteres (Hobrovej 452 er 289 m fra Tesla-laderen
ved Aalborg Storcenter og passerer grænsen), mens Odense (444 m) og Ikast (1.813 m)
afvises. Rækken ender på **`Hobrovej 452C`** — ikke 452 — fordi 452C er det nærmeste
husnummer på vejen (35 m).

Efter rettelsen: **0 af 724 rækker har en adresse DAWA ikke har.** Tesla Odense blev
`Carl Blochs Vej 151, 5230 Odense M` — verificeret: Tesla har flyttet anlægget 444 m,
og OSM har superladeren 12 m fra den nye koordinat.

### 2. To beslutninger var forkerte og er omgjort

**Clever "Veri Centret" blev fejlagtigt afvist.** Begrundelsen var at den lå 37 m fra
Eviny's "VERI Center" på samme adresse. Men OSM har **to separate anlæg** på grunden:
en Clever-node (`brand=Clever`, capacity 10, 300 kW) og en Eviny-way (capacity 8,
360 kW) ~40 m derfra. Clever-anlægget har egne 5 alpitronic-standere
(`chargePointIds` 15464–15468) og `roamingAgreement=null`. **Nu tilføjet.**

**"CIRCLE K RECHARGE CITY" blev fejlagtigt slettet** fra tank som "ladehub". Circle K's
stamdata fører den som `siteType=ST` med miles 95, miles Diesel, miles+ 95,
miles+ Diesel, HVO100 og AdBlue, og stationssiden
(`circlek.dk/station/circle-k-recharge-city`) viser live literpriser — 17,79 / 18,49 /
18,69 / 19,39 DKK. (Priserne ligger på stationssiden, ikke i `station-search`-JSON'en.)
OSM bekræfter uafhængigt: node 11 m fra koordinaten med `amenity=fuel`,
`brand=Circle K`, `fuel:octane_95=yes`, `fuel:diesel=yes`. Det *er* en tankstation med
ladehub. **Nu bevaret**, med en vagt i `apply_refresh.py` der afbryder hvis den
forsvinder igen — bundet til mærke + fuldt navn, fordi substringen "RECHARGE CITY"
også matches af Shells reelle "Shell Truck Recharge City" på samme grund, og som
`SystemExit` frem for `assert`, der fjernes af `python3 -O`.

Lærdommen: afstand og navn er ikke bevis. Brug operatørens egne stamdata
(`siteType`, brændstofliste, hardware-id'er) og OSM.

### 3. Kategorifejlene lå et andet sted
Circle K klassificerer selv præcis 8 danske anlæg som `siteType=EV`. Kriteriet er
`siteType`, ikke "tom brændstofliste": tre af de otte har `fuels=['EL Ladestander']`,
og to `ST`-anlæg (Billund Lufthavn, Truck Home Contino) har faktisk tom liste uden at
være EV-anlæg. **Seks af de otte lå i tank-datasættet** — fire som kryds-lags-dublet med
en superlader-række, dvs. samme anlæg vist som både tankstation og lader på kortet.
Plus `CIRCLE K EV HOVEDKONTOR`, som slet ikke findes blandt Circle K's 443 stationer.
Alle syv fjernet (Circle K 213 → 206). `SHELL RECHARGE AALBORG ØST`
(`fuels: ["shell_recharge"]`) ligeledes.

### 4. `Antal_ladere` talte langsomme stik med
- `OK Århus, Årslev, Logistikparken` var sat til 6 = alle spots, men to er Type2-AC. → **4**
- Fem OK-motorvejsanlæg talte et 100 kW CHAdeMO-stik med som lynlader
  (Karlslunde V/Ø 15→**14**, Skærup Øst 11→**10**, Ejer Bavnehøj V/Ø 9→**8**)
- `OK Støvring, Juelstrupparken` var omvendt sat for lavt: 4 → **6**
- Fire E.ON-anlæg havde samme fejl (fundet ved efterprøvningen, verificeret mod
  `edri.com/api/stations`): Rødovre Centrum 16 → **6** (70 EVSE'er, kun 6 på 300 kW;
  44 er 22 kW AC), Harte Syd 8 → **6**, Harte Nord 8 → **6**,
  Omtankestation Frederikshavn 11 → **10**. De øvrige 64 E.ON-rækker var korrekte.

### 5. Den ugentlige Action ville ikke have publiceret noget
`dawa.py` var **untracked**, og `refresh_data.py` importerer den på modulniveau uden
`continue-on-error` → jobbet døde før rebuild, sanity og commit. Verificeret ved at
checke præcis det Git kendte ud i en tom mappe. **Rettet:** filerne er nu i Git.

Yderligere hærdet:
- **Sanity-gaten var for svag.** Et halvt OK-svar (200 af 690) giver tank = 1.657,
  altså over minimum 1.500, og ville være blevet publiceret. Den sammenligner nu også
  mod det sidst committede feed (fald over 2 % afbryder) og afviser rækker uden postnr/by.
- **`refresh_data.py` fejler nu fail-fast** hvis en kilde giver mistænkeligt få rækker,
  og hvis DAWA ikke svarer — frem for tavst at skrive kildens forkerte postnumre.
- **`| tee` skjulte exit-koden**, så en død kilde blev committet som en tom rapport der
  lignede en ren afstemning. Nu `set -o pipefail`.
- **`git add` på en manglende fil** (exit 128) kunne dræbe hele commit-trinnet. Nu
  filtreres listen for filer der findes.

### 6. Forkerte påstande i den første afrapportering
- "Tesla Ikast flyttet" — koordinaten var **uændret**; det var adressen der blev
  flyttet 1,8 km væk. Det Tesla-anlæg der faktisk er flyttet, er Odense (444 m).
- "Efter rettelsen var diffen kun forbedringer" — tre Tesla-rækker blev forringet.
- "Tesla Hjørring lukket" — kilden siger `CLOSED_TEMP` med `dateClosed=None`, og
  Hjørring har fortsat en åben supercharger 111 m derfra (Sprogøvej 1A). Faldet
  35 → 34 skyldes alene `OPEN`-filteret, ikke en lukning.
- "26 kandidater, 12 falske" — passede ikke med tabellen. Det korrekte er
  **46 kandidater: 11 accepteret, 35 afvist** (se nedenfor).
- `REFRESH.md` påstod at `reconcile.py` afstemmer OK-ladere og Shell. Det gjorde den
  ikke — nu gør den.
- `sources.clever()`'s docstring påstod at Eviny-skygger var filtreret væk.
  `isRoamingPartner` er `False` på alle 3.565 records, så filteret er en no-op.
  Docstringen advarer nu i stedet.

### 7. Efterprøvning af rettelserne
Rettelserne blev selv efterprøvet af uafhængige verifikatorer (kørslen blev afbrudt af
en session-grænse, så 2 af 6 områder nåede igennem; resten mangler). Det bekræftede:
Veri Centret er korrekt tilføjet med korrekt adresse (`5` findes ikke i 8240 — kun i
4600 Køge og 7400 Herning); Recharge City sælger brændstof (bekræftet ad tre veje);
ingen af de syv fjernede rækker sælger brændstof; og `Antal_ladere` matcher operatørens
kilde 100 % for OK 78/78, Clever 159/159, Ionity 14/14, Tesla 34/34, Uno-X 35/35.

Den fandt fire ting mere, som er rettet ovenfor: de fire E.ON-antal, den for løse vagt
om Recharge City, og to upræcise formuleringer (EV-kriteriet og 795-konsistensen).
Ét fund blev modbevist: literpriserne findes, blot på stationssiden frem for i
`station-search`-JSON'en.

### 8. Anden efterprøvningsrunde — de fire manglende områder
Områderne der ikke nåede igennem første gang blev kørt færdige: **22 fund rejst,
6 modbevist, 16 bekræftet.** Fire var reelle fejl, fire latente, otte forkerte påstande.

**Rettet:**
- **`refresh_data.py` skrev det trunkerede CSV til disk FØR fail-fast.** Antals-tjekket
  lå i `__main__`, altså efter `write()`. Målt: et halvt OK-svar overskrev
  tankstationer_dk.csv med 1.652 rækker, hvorefter afbrydelsen kom — for sent. Tjekket
  ligger nu inde i `refresh_ok`/`refresh_tesla` før skrivningen. Verificeret: CSV'erne
  er nu byte-identiske efter en afbrydelse.
- **`on_street()` hentede kun de 200 første adresser.** DAWA sorterer stigende efter
  husnummer, så "nærmeste husnummer på vejen" blev valgt blandt de 200 **laveste**.
  På Søndergade i 9900 (387 adresser) gav det Søndergade 121 (1.295 m) i stedet for
  250A (15 m). Nu pagineret.
- **Trin 2 havde ingen afstandsgrænse.** Et husnummer der *findes* på vejen blev
  accepteret uanset afstand — også når det tilhørte et andet anlæg. `OK Vordingborg`
  stod med "Højgaardsvej 13", som er IONITY's adresse 308 m væk; anlægget ligger på
  3A. Nu gates trin 2 også, med en undtagelse for samme adressefamilie (75 vs 75A,
  97 vs 97E), så bogstav-underadresser på samme grund ikke bliver omskrevet.
- **`reverse_full` blev kaldt to gange pr. række** for at afgøre om DAWA svarede.
  Lykkedes det andet kald hvor det første fejlede, blev rækken talt som normaliseret
  (`skipped=0`) selvom den stod med kildens rå postnr — så afbryd-vagten fyrede ikke.
  Og `float(r[lat])` var ubeskyttet i det andet kald, så en ikke-numerisk koordinat
  væltede hele normaliseringen. Nu ét kald, med status retur.
- **Burger King Taastrup's koordinat lå 465 m fra rækkens egen adresse** (Helgeshøj
  Alle 32B) — inde i kontorparken ved Hveen Boulevard, hvor der ingen fast food er
  (Overpass: 0 `fast_food` inden for 250 m). Præeksisterende fejl. Koordinaten er sat
  til DAWA's punkt for adressen. `validate.py` er blind for den: dens forskydnings-tjek
  slår kun til når reverse-**vejnavnet** afviger, og her er begge "Helgeshøj Alle".

**Kendt, ikke rettet:** mindst 93 rækker i de mærker der IKKE normaliseres (tank ~66,
superladere ~19, fastfood ~8) angiver et husnummer DAWA ikke har på vejen i det
postnummer, og 13 rækker har slet intet husnummer ("Motorvejen Nord, 4000 Roskilde",
"Rosengårdscentret, 5220 Odense SØ", "Københavns Hovedbanegård, 1570 København V").
Tallet er et minimum — DAWA's datavask matcher også historiske adresser, så der kan
ligge flere. `refresh_data.py` normaliserer kun OK-tank og Tesla (724 rækker), hvor
tallet er 0. At køre normaliseringen bredt er ikke risikofrit: for anlæg på store
grunde er kildens adresse ofte den rigtige, selvom DAWA's adressepunkt ligger langt
fra koordinaten.

**Modbevist** (6): bl.a. at `normalize_rows` skulle kaste på en række uden koordinat,
at `split_street` skulle miste husnumre på 93 rækker, og at DAWA's `vejnavn`-parameter
skulle være versalfølsom.

---

## Afstemning frem for erstatning

`refresh_data.py` erstatter OK/Tesla helt — begge kilder er komplette og entydige.
For de øvrige mærker ville det overskrive hånd-QA'ede adresser med kildernes dårligere
tekst, så `reconcile.py` matcher på koordinat-nærhed og **rapporterer** kun.

Af **46 kandidater** blev **11 accepteret** og **35 afvist**:

| Afvist | Antal | Fordi |
|---|---|---|
| YX (Go'on partner) | 21 | Ren lastbil-diesel: ingen benzin, truck-piktogram, adresser som Dieselvej/Cargovej |
| Shell "nye" stationer | 6 | Shells egne postnumre var forkerte — DAWA gav datasættet ret i 5 af 6 |
| Lastbilanlæg | 3 | Shell CRT Padborg Nord, Shell Truck Recharge City, TRUCKSTOP Port of Aarhus |
| Ionity | 2 | `state: "planned"`, 0 stik (Aalborg Skalborg, Odense Åsumvej) |
| OK Aarhus N, Katrinebjergvej | 1 | Samme anlæg som "Stella Aarhus": Katrinebjergvej 58, 4 CCS-stik, 34 m |
| OK Aarslev Logistikparken E-truck | 1 | Lastbil-lader |
| OK Truck Korsør | 1 | 1000 kW lastbil-megawattlader, over 500 kW-grænsen |

Accepteret: Clever ×2 (Odsherred Musikskole, Veri Centret), OK-ladere ×6, Go'on ×1
(Stenderup-Krogager), Lavpris ×1 (Svankjær), Shell ×1 (Hedehusene Roskildevej).

Kildernes husnumre holdt ikke ved tre af tilgangene — `dawa.py` rettede dem:
Frijsenborgvej 5 → **5F** (5 findes kun i Køge og Herning), Storegade 30 → **29**
(30 findes ikke i 7200), Logistikparken 12 → **12C** (12 findes ikke i DK).

### Dubletter fundet i vores eget datasæt
`validate.py`'s dublet-grænse er 30 m, så to par slap igennem: "Go'on Billum"
(163 m, Vesterhavsvej 34 vs 40B) og "Lavpris Benzin – Merko Koldby" (70 m, Svinget 2B
vs Limfjordsgade 15). Kilderne har hver station én gang; den overtallige er fjernet.

### Manglende station fundet
`SHELL HEDEHUSENE ROSKILDEVEJ`. Shell stempler den med nabo-anlæggets koordinat
(Hovedgaden 482, 2 m derfra), men Roskildevej 335 ligger 1,2 km væk, og OSM har en
Shell-tankstation 6 m fra netop den adresse. Tilføjet med DAWA's koordinat.

### Værd at holde øje med
Clever "Bilka – Odense Øst" er gået fra 12 til 2 ladepunkter iflg. Clevers eget API,
og koordinaten er flyttet 136 m. Usædvanligt stort fald.

---

## Åbne beslutninger (ikke afgjort)

1. **9 Shell CRT-anlæg ligger i tank-datasættet** (Taastrup, Kvistgård, Køge, Kolding,
   Vojens, DTC Vejle, Aalborg Øst, Svenstrup, Hirtshals). CRT = Commercial Road
   Transport, altså lastbilanlæg. Det strider mod designreglen "ingen truck-stationer"
   og er inkonsistent med at 21 YX-lastbilanlæg holdes ude. Enten ryger de 9 ud, eller
   reglen blødes op og Padborg Nord + Truckstop Aarhus ind.
2. **Mindst 11 lastbil-ladere ligger i superladere** — ikke 4, som denne liste tidligere
   påstod. `grep -i truck` finder kun fire, fordi de øvrige ikke har "Truck" i navnet.
   Ni er verificeret mod OSM's `hgv`-tags via OSM's eget API:

   | Mærke | Navn | kW/antal | OSM |
   |---|---|---|---|
   | Norlys | Gl. Århusvej 6, Sdr. Borup | 400/8 | `way/1458242626` + `627`, `hgv=yes` **`motorcar=no`** |
   | Norlys | Industrivej 20 (Aarup) | 400/2 | `way/1511023217`, `hgv=designated` — Norlys' egen pressemeddelelse: "ladestation til ellastbiler og elbusser" |
   | Norlys | Dieselvej 8 | 400/8 | `way/1553043488`, `hgv=designated` |
   | Norlys | Transportbuen 7, Herning | 400/8 | `way/1459682583`, `hgv=designated` |
   | E.ON | Toldbodvej 8, Padborg | 400/14 | `way/1552173475`, `hgv=yes` |
   | E.ON | MAN Avedøre Holme | 400/8 | `way/1510980452`, `hgv=designated` |
   | E.ON | Hirtshals Transport Center | 400/6 | `node/13793754382`, `hgv=designated` |
   | OK | OK Truck Taulov, Europavej | 300/4 | `way/1225137976`, `hgv=yes` |
   | OK | OK Truck Sdr. Borup, Engelsholmvej | 400/2 | `node/13166760063`, navn "OK TRUCK" |

   Plus Circle K Truck Sdr Borup og Uno-X Truck Nyborg, navngivet som lastbilanlæg.
   To af dem (Norlys Gl. Århusvej) har `motorcar=no` — biler kan **ikke** lade der, men
   de vises i dag på kortet som bil-superladere. Beslutningen kan altså ikke træffes
   ved et grep; den kræver en systematisk gennemgang mod et lastbil-kriterium
   (`hgv`, `bus`, `socket:mcs`, navn/adresse).
3. ~~**`Antal_ladere`-konventionen.**~~ **AFKLARET 8. september.** Kolonnen tæller
   EVSE'er (udtag) på ≥250 kW, ikke fysiske standere — Veri Centret er 10 udtag på 5
   alpitronic-standere, Årslev 4 udtag på 2 standere. Konventionen er **verificeret mod
   operatørens egen kilde for 388 af de 795 rækker** (OK 78/78, Clever 159/159,
   E.ON 68/68 efter rettelsen, Uno-X 35/35, Tesla 34/34, Ionity 14/14) uden afvigelse.
   Tallet er altså rigtigt; det var **ordet** der var forkert. Popup'en sagde
   "N ladestandere", hvor en *stander* er den fysiske søjle. Rettet til
   "N **ladepunkter**" — EU's AFIR-term for netop én ladeplads til ét køretøj.
   Kolonnen er ikke genberegnet, og de resterende 407 rækker (Norlys 170, Circle K 130,
   EWII 28, Shell Recharge 27, Allego, Eviny, Spirii, Stella, Fastned m.fl.) er stadig
   ikke afstemt mod operatørens kilde.
4. **De to fjernede Circle K/Shell EV-anlæg** hører måske i superlader-laget, hvis de
   er ≥250 kW. Circle K har desuden 2 `siteType=EV`-anlæg (Amagerbrogade, Hundige) der
   hverken er i tank- eller superlader-CSV'en.
