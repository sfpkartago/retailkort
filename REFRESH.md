# Sådan holdes data friskt (kilder + refresh)

Datasættet er et øjebliksbillede. Sådan hentes friske data fra de officielle kilder.

## Automatisk (rene API'er)
    python3 refresh_data.py     # erstatter OK-tank + Tesla-rækker helt
    python3 reconcile.py        # RAPPORT: kategori-renhed (Go'on, Lavpris, ladeoperatørerne og Shell: refresh_retail.py)

## DAWA er lukket (1. oktober 2026) - adresser slås nu op i DAR og Adressevælgeren
DAWA lukkede "i sin helhed" 1. oktober 2026 kl. 10. `dawa.py` hedder det samme, men
går nu mod:
- **DAR via Datafordelerens GraphQL** (`graphql.datafordeler.dk/DAR/v2`) til
  adresseopslag og omvendt geokodning. Kræver en API-nøgle til frie data fra
  Datafordeler Administration (IT-systemet "Retail Kort"): miljøvariablen
  `DATAFORDELER_API_KEY` eller filen `~/.datafordeler-key`. I Actionen ligger den som
  repository-secret `DATAFORDELER_API_KEY`. Nøglen er gyldig i 2 år.
- **Klimadatastyrelsens Adressevask og Adressevælger** (`adressevaelger.dk`) til
  adresse-eksistens i `validate.py` og til kortets søgefelt. Token er obligatorisk,
  men endnu uden brugerstyring; KDS anbefaler selv `adressevaelger123`. Brugerstyring
  ventes ultimo 2026/primo 2027 - så skal tokenet skiftes (miljøvariabel
  `ADRESSEVAELGER_TOKEN` + konstanten `AVT` i `kort_soeg.html`).
Kontrolleret mod DAWA, mens den stadig svarede (29-09-2026): 798 normaliseringer og
300 omvendte geokodninger identiske; `refresh_data.py` gav byte-identiske CSV'er.
Omvendt geokodning finder kun adresser inden for 3,3 km (DAWA fandt altid én, også
68 km ude i havet); længere væk giver status `ingen-adresse`.

**v3.1 (30-09-2026): kildens eget nummer før nabonummeret, og BBR for tankstationer.**
Til og med v3.0 (og i DAWA-udgaven) lod normaliseringen alle numre på kildens vej
konkurrere på afstand. Nabonummeret vandt derfor over kildens eget, og fandtes kildens
nummer slet ikke, vandt et hvilket som helst nummer inden for 300 m. Da OK's API
30-09-2026 skrev 'Læhegnet 35' og 'Hyrdehøj Bygade 30', der ingen af dem findes, fik
rækkerne Læhegnet 71 og Hyrdehøj Bygade 248B, 281 og 282 m fra stationerne. Rækkefølgen
er nu: kildens egen adresse, hvis den findes inden for grænsen; derefter (kun OK,
`bygning='325'`) tankstationsbygningen i **BBR** (`graphql.datafordeler.dk/BBR/v2`,
samme nøgle) inden for 30 m af koordinaten; så et bogstavnummer i kildens familie tæt
på; ellers adressen ved koordinaten. Kontrolleret mod BBR: på de 53 OK/Tesla-rækker der
fik ny adresse, havde den gamle regel tankstationsbygningens adresse i 0 tilfælde, den
nye i 34, og 12 af dem kunne kun BBR afgøre. Af resten har 16 ingen tankstationsbygning;
ved OK Spentrup og OK Brande findes OK's egen adresse 36-71 m væk på samme grund, mens
bygningen har hjørneadressen. Et BBR-udfald giver `dawa-nede`, ikke en gættet adresse.

**Rettelser af OK og Tesla skal ligge i koden, aldrig kun i dataene.** `refresh_data.py`
erstatter alle OK- og Tesla-rækker hver uge. De to OK-adresser ovenfor blev håndrettet i
CSV'en 10-09-2026 (commit f350ea4) uden en rettelse i koden, og den første ugentlige
kørsel, der nåede at committe (30-09-2026), skrev de forkerte tilbage. OK's egne fejl
ligger nu i `refresh_data.OK_KILDEFEJL`, med OK's egen CVR-P-enhed som belæg. P-enhederne
under OK a.m.b.a. (CVR 39170418) hedder '<OK's stations-id> - <sted>' og har stationens
registrerede adresse; det er den bedste kilde, når OK's API skriver en adresse, der ikke
findes.

**robots.txt (gennemgået 30-09-2026 for alle henteres URL'er).** Coops butiks-API lå
under `/umbraco/`, som robots.txt på coop.dk og alle fire kædedomæner forbyder for alle
bots. `retail_sources.coop()` henter nu Coops fire kæder fra eTilbudsavis/Tjek, som Coop
selv fodrer. Efterprøvet: alle 864 Coop-rækker blev genfundet inden for 150 m, og en
tørkørsel gav 0 nye, 0 lukninger og 0 afvigelser. Kædernes sitemaps er tilladte, men de
giver kun listen; adresserne hentes fra `/umbraco/`. Sport 24 blev taget ud af den ugentlige
kørsel 30-09-2026, fordi sport24.dk's CloudFront svarer 403 på alt, også robots.txt, ligesom
thansen.dk; fra 18-11-2026 hentes kæden igen, nu fra Tjek, som kæden selv fodrer (`sport24_tjek`,
forhandlerne `5f760L` og `47aelL`; 55 = vores 55 Sport 24-butikker). De øvrige fund var enten falske alarmer eller ikke overtrædelser. goon.nu:
Pythons robotparser ignorerer `Allow` med længste match. Overpass: `Disallow: /api/`
gælder crawlere, og brugspolitikken tillader API-kald. Tjek selv, før en ny henter
kommer ind: `urllib.robotparser` på værtens robots.txt.

**CVR er godt til adresser, ikke til åbent/lukket.** CVR halter begge veje: 30-09-2026
stod Brugsen Virklund stadig som aktiv en uge efter lukningen, og SuperBrugsen Virklund
havde været aktiv siden april, fem måneder før åbningen. Brug kædens egen liste til
"findes butikken", og CVR til "hvilken adresse har den".

**`cvr_tjek.py` (ugentligt, rapport, blokerer ikke)** holder tanklaget op mod CVR's
produktionsenheder: alle aktive P-enheder med branche 473000 (motorbrændstof) plus OK
a.m.b.a.'s egne (de står under engros, 468100), slået op i DAR. En række sammenlignes kun
med P-enheder fra samme kæde inden for 80 m. Mærket afgøres af P-enhedens navn, for
Circle K ejer også Ingo og Q8 også F24, og ellers af ejeren. Vaskehaller springes over.
Stavevarianter (Gl./Gammel, Allé/Alle) og intervaller (81-83) godtages, og CVR har
intet husbogstav. Afgjorte tilfælde, hvor rækken er rigtig og CVR ikke, står i
`cvr_tjek.KENDTE` med belæg. Første kørsel (30-09-2026) dækkede 806 af 2.194 rækker og
fandt to fejl i vores data: Ingo Seggelund stod på "Hovedvej 55", som ikke findes
(Seggelund Hovedvej 55), og F24 Løgten på "Grenåvej  740f". De stationer, forhandlere og
brugsforeninger driver (fx OK Harlev J under Brugsforeningen TRYG), står ofte under
forhandlerens egen branche og fanges ikke. Rapporten ligger i `cvr_report.txt`.

**`kaede_register_tjek.py` (trin 4, fra 18-11-2026; ugentligt, rapport, blokerer ikke)** holder de kæder, der
spærrer for automatisk hentning, op mod to offentlige registre: McDonald's og Joe & The Juice mod Fødevarestyrelsens
smiley-register (pub.fvst.dk/publikationer/Smileydata.xml; frie data efter vilkårene for videreanvendelse af
offentlige data; kun detailforretninger med servering), Louis Nielsen (branche 477410 + navn), H&M, H&M HOME,
Deichmann og Zara (kædens eget CVR-nummer + navnefiltre: H&M's CVR har også Weekday, Monki, Arket og & Other Stories,
Zaras er Inditex med Pull & Bear, Bershka og Massimo Dutti) mod CVR. Forretningerne slås op i DAR; samme sted = inden
for 250 m eller samme adresse (CVR skriver ofte centerets fælles adresse og intet husbogstav). Rapporten
(`kaede_register_report.txt`) melder MULIG NY BUTIK og MULIG LUKNING som kandidater; intet rettes automatisk, og
afgjorte står i `kaede_register_tjek.KENDTE`. Et antal uden for det forventede er en kørselsfejl (exit 2).
Første kørsel 18-11-2026: McDonald's 122 = vores 122 (0 fund). Sport 24 hentes i stedet fra Tjek hver uge
(`sport24_tjek`, 18-11-2026). Ikke med: Ecco og (i registertjekket) Sport 24 - deres franchisebutikker
står i CVR under ejernes egne navne («KH Sport ApS», «Jens E 4690 ApS»), og for ca. halvdelen af de uparrede rækker
findes ingen sports- eller skobutik på adressen i CVR.

**`ugentlig_gennemgang.py` (fra 18-11-2026; ugentligt efter de to trin ovenfor; foreslår, sletter aldrig)** samler
ugens mulige lukninger fra kædernes egne lister (`refresh_retail.py --fund`) og registertjekkets fund
(`kaede_register_tjek.py --fund`) og slår hver lukning op i CVR på adressen, nu og for 6 og 12 måneder siden
(DAR-husnummer -> alle adresser i bygningen -> CVR-enhederne, hver slået op på den tid, den stod der). Fundene
sorteres efter reglen om to positive kilder:
- **Klar til godkendelse:** CVR viser kædens P-enhed som ophørt (eller flyttet væk), OG kædens egen liste har en ny
  butik inden for 3 km i samme kørsel (en flytning), eller en anden forretning i samme branche er registreret på
  adressen efter ophøret (kun på adresser med højst 3 aktive enheder; i et center siger en ny lejer intet).
  «Samme branche» er DB25-afdelingen (to cifre); bilhandlens koder (`BIL_BRANCHER`: 46.71 engros med biler, 47.81,
  47.92 agentsalg, 95.31 værksted, 77.11 leasing og motorcyklernes) er desuden én gruppe (19-11-2026).
- **Kilderne er uenige:** CVR har kædens enhed aktiv på adressen.
- **Mangler en kilde:** alt andet, fx en P-enhed med en kommende ophørsdato (Matas Vestamager: 11-12-2026), kun
  et ophør i CVR, intet i CVR, en adresse uden for DAR, en lader (står ikke i CVR) og registrets mulige nye butikker
  (registret er den ene kilde; den anden, fx centrets side, findes i hånden).
**Rækker uden egen kilde** (fra 18-11-2026; 989 rækker: 631 uden nogen ugentlig kilde, mest bilforhandlere uden
mærkeliste og havecentre, og 358 bilforhandlere, som kun et bilmærkes liste melder om) slås op i CVR på skift: en fjerdedel hver uge (`uge_udvalg`), så alle tjekkes hver 4. uge. Kun en ændring kommer på
listen: forretningens enhed (genkendt på sit eget navn, `navne_hit`; selskabsformen tæller ikke, og en by bagerst
kan være en afdeling: «Bil & Co. A/S - Haderslev» = «BIL & CO. A/S») er ophørt, lukker eller er flyttet. Enheden
genkendes også på navnet på selskabet bag den (`firma`, 19-11-2026): Havlykke Biler ApS' eneste P-enhed hed stadig
«Sand & Sten ApS». Handelsnavne, som CVR ikke kender, står med belæg i `NAVN_ALIAS` (RK Biler = R.Koch Automobiler
ApS, BoConcept Ishøj = BC Commercial A/S, CVR's «Stavrbyskov» og «Storstrøm» uden genitiv-s m.fl.). En aktiv
enhed er i orden, og intet med navnet på adressen kan CVR ikke afgøre (den fulde gennemgang af de 645 uden nogen kilde
18-11-2026: 364 genfundet under eget navn, 113 med en anden forretning i branchen på adressen, 44 kun med andre brancher, 109 uden enheder,
1 ophørt - de usikre er en oprydning for sig).
Hvert fund står med antal uger på listen (`gennemgang_historik.json`). Listen (`ugentlig_gennemgang.txt`) og et
færdigt rettelsesforslag for de klare (`ugentlig_gennemgang_forslag.json`, i anvend.py's format) committes. Brugeren
skriver «godkend» (eller «godkend 1, 3»), og forslaget anvendes i hånden med de sædvanlige kontroller (brugerens
valg 18-11-2026: botten sletter aldrig selv). Mangler en fundfil, eller fejler et CVR-opslag, står det i listen,
og trinnet lyser rødt.
**Tidsbudget (24-11-2026):** 23-11 ramte trinnet GitHubs grænse på 15 minutter, og listen blev aldrig skrevet: ugens
237 rækker uden egen kilde blev slået op én ad gangen (ca. 2,4 s pr. adresse). Adresserne slås nu op på 6 tråde
(`TRAADE`), ugens fund før de rullende rækker, og når `TIDSBUDGET_S` (11 min) er brugt, startes ingen nye opslag:
listen skrives altid, og det, der ikke blev nået, står under FEJL. En fuld kørsel tog 91 s lokalt 24-11-2026.
Trinnets `timeout-minutes` skal ligge mindst 5 minutter over budgettet; en test holder dem i takt.

**Etape 2 (30-09-2026): ugentlige hentere for de største uovervågede kæder.** Normal,
Harald Nyborg, føtex og føtex food, Bilka, Profil Optik, Nyt Syn, Flügger, Fri BikeShop,
Maxi Zoo og Skoringen hentes nu fra kædernes egne lister (39 hentere i alt). Hver er bygget
af en efterforsker og kørt igen uafhængigt af en skeptiker, der kontrollerede robots.txt,
filtrering af ikke-butikker og ikke-åbnede butikker og stikprøver af uoverensstemmelserne.
Første kørsel fandt tre butikker, der manglede eller var flyttet: Normal Aalborg Kennedy
Arkaden (åbnet 30-09-2026), Normal Haderslev (flyttede 29-04-2026 fra Gravene til Bispegade
15) og Nyt Syn Brande. Den fandt også fire fejl i vores egne rækker: en Normal-dublet i
Silkeborg, føtex Herlev fejlnavngivet som "føtex Big", Fri BikeShop Skagen på ejernes
sæsonudlejning og Maxi Zoo Kolding N på et nummer uden for kædens interval. Louis Nielsen
er afvist, fordi siden har en Cloudflare-udfordring og Tjek er forældet; laget kan kun
overvåges via CVR. Dagligvarer overvåges nu ugentligt 100 %, udvalgsvarer 69 %;
tank (uden for OK), lade (uden for Tesla) og spisesteder mangler stadig.

**Etape 3a (01-10-2026): tankkæderne.** Uno-X (bil og lastbil), Circle K og Ingo, OIL! og Shell hentes nu fra kædernes egne lister og er koblet på `refresh_retail.py`, som nu også skriver `tankstationer_dk.csv`: Lastbil-kolonnen udfyldes, og bil- og lastbilanlæg af samme mærke matches hver for sig (nøglen 'mærke|lastbil'). Shell er `KUN_RAPPORT`: Shells egne pins var forkerte for 6 af de 24 anlæg, Shell tilføjede i 2025-26, så nye Shell-anlæg meldes, men tilføjes ikke. Første kørsel fandt 60 Uno-X Truck-anlæg, der manglede (lastbillaget gik fra 62 til 123), og skeptikerne fandt 36 rækkefejl: 19 Ingo-adresser, der ikke findes i DAR, Shell-pins 127-141 m vest for stationen (Råsted, Ryomgård, Tørring, Vorup), Shell Kildebjerg Nord på den forkerte side af E20, OIL!-pins 110-138 m forkert, Q8 Kildebjerg Nord (blev Shell 01-01-2026) og OIL! Randers NØ (kun for firmakort-kunder, nu i `UDELADT`). `validate.py` v5.1 skelner bil og lastbil i reglen om samme mærke inden for 30 m, for et lastbilspor ved en bilstation af samme mærke er to anlæg. Q8 og F24 kom med samme dag (`q8_f24()`). Begge værter, q8.dk og f24.dk, hentes og flettes, fordi q8.dk mangler F24 Thisted. Kun anlæg med rigtigt brændstof tæller, så F24's to vaskehaller (Frejasvej 23D, Vintapperbuen 1A) er slettet sammen med Q8 Frøslev Vest og F24 Frøslev Øst (begge Circle K fra 01-01-2026 ifølge CVR) og "Q8 Vestervig" (hverken i Q8's liste i juni eller nu, ingen Q8-enhed i CVR). Q8Truck's 19 rene lastbilanlæg er ikke med, for flere ligger på andre kæders eller vognmænds grunde, og mærket skal afgøres først; `q8truck()` er skrevet, men ikke koblet på. Ladere og spisesteder følger.

**Ladere fundet via afstemningen (01-10-2026).** `reconcile.py` havde i op til tre uger meldt 11 ladeanlæg, som operatørerne lister, men som manglede på kortet, og ingen handlede på det. Rapporten var fuld af kendt støj: alle fem Go'on-lastbilanlæg stod som "VÆK", fordi `sources.goon()` stadig frasorterede `goon-truck` fra før lastbillaget, og Go'on Vordingborg stod som både NY og VÆK, fordi Go'ons pin ligger 240 m forkert. 10 anlæg er tilføjet: Clever Lynladestation BR (Rødovre, 16 × 600 kW alpitronic) og Hørsholm Midtpunkt, IONITY Odense Åsumvej (var "planned" 8/9, nu aktiv) og 7 OK-anlæg, deraf Aarslev E-truck som lastbillader (afvist 8/9 som "lastbil-lader", før lastbillaget kom 10/9). Antal ladepunkter er OK's CCS-udtag fra `clusters/search` og Clevers/Ionitys udtag på ≥250 kW. `validate.py` tillader nu 250–600 kW for personbiler (600 kW er grænsen for ét CCS-udtag) og op til 1.200 kW for lastbilladere med MCS. OK Truck Korsørs 1000 kW blev først fejlagtigt kaldt et kabinettal og holdt ude; OK's pressemeddelelse 26-08-2026 viser ét MCS-udtag på 1.000 kW plus tre CCS-udtag på 400-600 kW, og anlægget er tilføjet 02-10-2026, og bil- og lastbilanlæg af samme mærke skelnes også i ladefilen. Støjen er fjernet i koden: `goon()` tager `goon-truck` med, `GOON_KILDEFEJL` retter Vordingborg-pinnen, og `reconcile.AFGJORT` viser afgjorte kandidater (OK Katrinebjergvej = Stella Aarhus) som "= AFGJORT" i stedet for NY. Efter rettelserne melder afstemningen 0 tilgang og 0 afgang for Clever, Ionity, OK og Go'on.

**Etape 3b (01-10-2026): spisestederne.** 14 hentere er bygget af efterforskere, genkørt og rettet af skeptikere og koblet på `refresh_retail.py`, som nu også skriver `fastfood_kaeder_dk.csv`: Burger King, Espresso House, Sunset Boulevard, Jagger, Carl's Jr., Subway, Gasoline Grill, Halifax, Domino's, Max og Five Guys tilføjes automatisk; Starbucks, KFC og Cocks & Cows er `KUN_RAPPORT`. Skeptikerne tilføjede pin-vagter mod DAR, for kædernes egne pins står forkert netop for nye restauranter (Burger King 4 af 61 med 465-3.111 m, Sunset 5 af 46, den nyeste Hammelev 7,2 km, Carl's Jr. Kolding 1,9 km), samt filtre for "åbner snart", lukkede og rene leveringskøkkener. Espresso House' API lister stadig en café, der lukkede 30-04-2025 (Østerbrogade); den frasorteres. Første kørsel fandt 7 manglende restauranter og 6 rækker, der ikke hørte til; fem Jagger-rækker havde forkert adresse, heraf to på søsterkæden Ottos husnumre (Købmagergade 43 og Strandlodsvej 15D). `refresh_retail.KENDT_UDEN_KILDE` viser rækker, vi beholder med belæg, selv om kilden udelader dem (to Espresso House på Lalandia), som "KENDT" i stedet for "MULIG LUKNING". McDonald's og Joe & The Juice har ingen tilladt kilde; en CVR-baseret overvågning er afprøvet, men giver for meget støj (17 "nye" og 11 "lukninger" hver uge for Joe) til at køre uden en afgjort-liste.

**Etape 3c (13-10-2026): ladeoperatørerne.** 12 nye ladehentere er bygget af efterforskere, genkørt og rettet af skeptikere og koblet på `refresh_retail.py` (`LADE_KAEDER`), så den ugentlige kørsel nu dækker 75 kilder (58 kæder + 17 ladeoperatører). Tilføjes automatisk: E.ON (`/api/stations`), Uno-X (finderen + `UNOX_LADER`, hvor effekten står pr. stationsnummer med belæg), Allego, Eviny, Fastned, AmpGo og Q8 (Q8's egne EVSE'er i Q8Truck's stationsfinder), foruden Clever, Ionity og OK (OK's antal udsendes kun, når alle CCS-spots er bevist >= 250 kW i OK's egne EVSE'er i roamingkortet). Kun til rapport (`KUN_RAPPORT`): Circle K (stamdataene har ingen kW; kort-API'et er spærret af robots.txt), Norlys' lastbilstationer (adresse og antal aflæst af Norlys' egne videoer på norlys.dk; et nyt video-id stopper henteren), Shell Recharge (Shells pins), PowerGo (antallet er et loft: CHAdeMO tælles med under CCS), og Spirii, EDF og Stella (kun via roamingkortet, der ikke er komplet og kapper 400 kW til 360). `refresh_retail` tilføjer desuden kun en lader med 250-600 kW (bil) eller 250-1.200 kW (lastbil), og en post, der ligger ved vores række i den anden halvdel (bil/lastbil), meldes som BIL/LASTBIL i stedet for at blive en dublet. Shell Recharge og Shell-tank deler ét gennemløb af find.shell.com (`_shell_crawl`). Norlys' bilnet og EWII har ingen tilladt kilde (Monta-kortet kræver et gæste-token) og overvåges ikke ugentligt.

Gennemgangen ændrede 61 rækker, tilføjede 48 og slettede 8 i ladefilen (812 → 852 mod HEAD 2c934b2): Norlys' juli-import havde talt 200 kW-udtagene med (Aarup, Vordingborg, Fremtidsparken, Brønderslev, Fuglebjerg, Køge, Ikast - efter Norlys' egne åbningsmeddelelser), fem Norlys-lastbilstationer stod som bilrækker (Norlys' egne videoer), Allego, Eviny og Uno-X havde forkerte antal (Uno-X' finder har pladsholdere og forældede tal; Hjørring, Svendborg, Fredericia og Vejle Syd er rettet efter Uno-X' egne nyheder), Clever-effekterne følger Clevers egen tekst ('max-effekt på 300 kW'), og Shells første fire XCharge-anlæg samt Randers og Hjerting har ét 300 kW-udtag og ét på 150 kW. Nye anlæg: bl.a. Norlys Ladepark Vejle (16 × 400 kW), Norlys' lastbilstationer i Korsør og Odense, Burger King Hjørring, McDonald's Måbjerg og Meny Herning (Norlys), 9 Uno-X (heraf 5 lastbil, bl.a. Purhus 8 × 300 kW), 4 Q8, 4 Spirii på Langeland, 9 EDF (Korsør, Frederiksberg, Kokkedal og seks sygehuse i Region Syddanmark, offentlige ifølge regionen), Circle K Næsby og Trafikcenter Slagelse (lastbil), PowerGo Nørre Nebel og Blåvand, Shell Express Niels B og Shell Knudshoved, EWII ved OIL! Hammelev, fire af joint venturen 'Powered by E.ON Drive & Clever's seks anlæg (DK*UFC; Haverslev, Kliplev, Halsskov, Farø - Clever overtager dem omkring årsskiftet; 15-10-2026 flyttet fra Clever til joint venturen selv som operatør, med en post i `OPERATOERSKIFTE`, så Clevers post ikke bliver lagt oven i dem ved skiftet) og TotalEnergies' ladepark ved Kjelstrup rasteplads (nyt mærke). Fjernet som ikke-offentlige eller under 250 kW: E.ON's taxa-hub på Bådehavnsgade, Norlys' tre Flextrafik-ladere ved sygehusene (forbeholdt Flextrafik, Movia 14-07-2026), Allego Frederikshavn (kun 150 kW), Spirii Spodsbjergvej (150 kW), Nerve Smart Systems (ophørt 09-03-2026) og Circle K Hjallese (ingen lader i Circle K's stamdata; forveksling med Hjallesevej). Krydstjek: Q8Truck's stationsfinder (`/api/poi/locations`) har operatørernes EVSE'er med præfiks (DK*NOR, DK*EWI, DK*UNO, DK*DCC ...) og maxPower og er det bedste krydstjek på tværs af operatører - men kun et hint: den kapper 400 kW til 360, mangler anlæg, og EVSE-modelleringen varierer (Norlys Hillerød: 2 EVSE'er, 4 baase i Norlys' video). Uafklarede punkter står i `refresh_retail.KENDT_UDEN_KILDE` og `LADER_KENDT` med belæg, så rapporten kun viser nyt. Åbne punkter 13-10-2026 (venter på data, ikke gættet): Circle K Ribe (kW) og Gammelby Ringvej (antal lastbiludtag), Shell Tuelsø (ingen ladedata hos Shell), Shell Hedehusene og Norlys' anlæg, der kun findes i roamingkortet (Jenagade, Viborgvej 155A, KDB Tanken, Ingerslevs Boulevard, Jægergårdsgade, Burger King Nørre Alslev), Knudshoved og Fredericia hos joint venturen, Ejner Hessel/Hessel Power, Norlys Fredericia (Vejlevej 121: roaming og Electromaps 25 kW, OSM 400 kW) og flere Norlys-antal (roamingkortet viser færre udtag end juli-importen).

**Tjek-sidevisning (13-10-2026).** Tjek's `/v2/stores` er ikke stabil på tværs af offset-sider: tre kald i træk gav 314, 308 og 314 forskellige af Coop 365discounts 320 butikker, og en fuld prøvekørsel meldte 12 falske MULIG LUKNING. `_tjek` gennemløber nu listen, til to gennemløb i træk ikke finder nye butikker (samlet på Tjek's id); 5 af 5 prøver gav derefter alle 320.

**To slags refresh, med vilje forskellige:**
- `refresh_data.py` **erstatter** alle OK-tank- og Tesla-rækker. Det er forsvarligt,
  fordi begge kilder er komplette og entydige. Adresserne normaliseres mod DAR
  (`dawa.py`) — kildernes egne postnr/by-felter er upålidelige, se nedenfor.
- `reconcile.py` **rapporterer kun**. Den matcher kilden mod datasættet på
  koordinat-nærhed og lister til-/afgang, så hånd-QA'ede adresser ikke overskrives.
  Kandidaterne SKAL vurderes enkeltvis — kørslen 2026-09-08 viste hvorfor:
  planlagte anlæg, lastbilanlæg og dubletter i kildernes egne data.
  Men vurdér på KILDEDATA, ikke på afstand: Clever "Veri Centret" blev først
  fejlagtigt afvist som en Eviny-dublet fordi den lå 37 m fra Eviny's anlæg — det er
  et selvstændigt Clever-anlæg med eget hardware. Brug operatørens stamdata
  (`siteType`, brændstofliste, `chargePointIds`/`vendorName`) og OSM som dommer.
  `reconcile.py` FLAGGER naboer på tværs af mærker; den afviser dem ikke.

## Kildernes adressefelter er upålidelige — koordinaten er ikke
Normalisér ALTID nye rækker gennem `dawa.normalize_one()`. Postnr/by tages fra
koordinaten, vejnavnet får DAR's kanoniske stavemåde. Målte eksempler:
- supercharge.info: "Hobrovej 452, **9300** Aalborg" (anlægget ligger i 9200 Aalborg SV),
  "Rødovre Centrum 254, **2800** Rødovre" (Rødovre er 2610), "8260 **Aarhus**" (= Viby J).
- find.shell.com: DAWA gav datasættet ret i **5 af 6** postnummer-uenigheder med Shell.
- Shell gav to forskellige stationer i Hedehusene **samme** koordinat (2 m fra hinanden),
  selvom adresserne ligger 1,2 km fra hinanden.

## Alle datakilder (endpoints)
### Tankstationer
- OK: https://mobility-prices.ok.dk/api/v1/fuel-prices  (JSON, ingen nøgle)
- Circle K + Ingo: https://www.circlek.dk/stations  (HTML-liste → /station/<slug>; ingo-* = Ingo)
- Shell: **https://find.shell.com/dk (uden locale) er død (404).** Ny sti:
  https://find.shell.com/dk/fuel/locations/da_DK — `data-page="app"`-JSON findes stadig.
  Landesiden har 170 by-sider i `props.geographicListProps.locations`; hver by-side har
  stationerne i `props.stationListProps.locations` (id, navn, adresse, `logo_url`).
  `logo_url` skiller anlægstyperne: conventional-fuel-site / -with-ev / destination-charging-ev.
- Uno-X: https://unoxmobility.dk/privat/find-station  (Next.js station-feed)
- F24: https://www.f24.dk/find-station/  (station/<by>/<adresse>-slugs). Fra senest 02-11-2026 Next.js:
  listen ligger i RSC-payloaden og har hverken postnummer eller detaljerede tags; den flettes på id med
  www.q8.dk/find-station/, der stadig har det gamle format (`_q8_f24_stationer`).
- Go'on: https://goon.nu/wp-admin/admin-ajax.php?action=msb_map_pins  (`var data = [...]`; ugentligt i refresh_retail fra 17-11-2026)
  Kategorier: `goon` + `goon, kombi` = Go'on (194) · `lavpris` = Lavpris · `goon-truck` (5)
  og `partner` (21 × YX) UDELADES — alle 21 er ren lastbil-diesel (ingen benzin,
  truck-piktogram, adresser som Dieselvej/Cargovej). YX Truck blev Uno-X Truck i april 2023
  (CVR 33807910 skiftede navn 27-03-2023), så de 21 står i datasættet som Uno-X, Lastbil=ja,
  med Uno-X' egne stationsnavne; Go'ons partnerpins var forkerte for Taastrup, Aarhus og Odense.
- Q8: https://www.q8.dk/find-station/
- OIL!: https://www.oil-tankstationer.dk/tankstationer-find-din-station/
- CNG/biogas: https://tankbiogas.dk/find-gastankstationerne/
- Oles Olie: https://olesolie.dk/tankstationer.aspx → stationssiderne; nålen er den SIDSTE `!3d..!4d..` i
  «Find vej»-linket (ikke `@`, kortudsnittets midte). Ugentligt fra 17-11-2026 (`oles_olie`).
- Lokale (Øboens, HK Benzin m.fl.): egne sider

### Trin 1 (17-11-2026): kædernes egne lister, ugentligt i refresh_retail
- Kvik: kvik.dk/find-butik (Next.js `props.pageProps.stores`) · HTH: hth.dk/api/stores/closest?language=da
- Svane Køkkenet: svanekoekkenet.dk/butikker/<landsdel>/<by> (adresse under «Adresse» eller «Kontakt»; DAR)
- Nettoline: nettoline.dk/koekkenforhandlere → /nettoline-<by>/ (adresse under «ADRESSE»; udkommenterede
  forhandlere tæller ikke; DAR)
- Vordingborg Køkkenet: vordingborg.com/find-butik → /butik/<by> (schema.org-adresse + data-lat/lng;
  erhvervsafdelinger, webshop, Malmø og Tórshavn udelades)
- Designa: designa.dk/butikker/ (`window.shopData`) · AUBO: aubo.dk/find-forhandler/ (markører + forhandlerside)
- Tvis Køkken: tvis.com/find-butik (Nuxt 3 `__NUXT_DATA__`, `_nuxt3`)
- Invita og uno form: <domæne>/stores/getcloseststores (samme platform)
- JKE Design: jke-design.com/da/sitemap.xml → /da/butikker/<slug> (schema.org LocalBusiness)
- Multiform: multiform.dk/butikker/ → /forhandler/<by>/ (kun «DK-<postnr>»; DAR)
- Billigblomst: billigblomst.dk/find-os-her (`__CONTENT_CACHE` page.stores)
- Bestseller: <mærke>/api/stores/da-dk?allStores=true (ONLY, Vero Moda, Jack & Jones, ONLY & SONS),
  data-locations på /da-dk/stores (PIECES, VILA, NAME IT; Crawl-delay ca. 10 s) og Next.js-«stores» på
  selected.com/da-dk/stores (shop-in-shops i Magasin og Salling udelades, til brugeren har afgjort det)

### Trin 2 (17-11-2026): udvalgsvarekæder, ugentligt i refresh_retail
- Søstrene Grene: sostrenegrene.com/umbraco/api/store/search?latitude=..&longitude=.. (alle markedets butikker,
  uanset position) · Land & Fritid (og DLG Landbutik Vaarst): landogfritid.dk/api/v1/salesoffices/get
- Skechers: Stockist-widgetten på skechers.dk/pages/find-forhandler → stockist.co/api/v1/u14017/locations/all
- Elgiganten: elgiganten.dk har Vercels browsertjek → Tjek (forhandler `c35es`), efterprøvet mod Elgiganten A/S'
  P-enheder i CVR (CVR 17237977). Lageret i Tilst («Lukket for kundebesøg») udelades.
- Intersport: intersport.dk/pages/butikker (`<script id="map-data">`, koordinater med komma) plus navnene på
  /pages/udvalgte-intersport-butikker; kampagnebutikkernes adresse står i `INTERSPORT_KAMPAGNE`. Shop-in-shops i
  Magasin udelades.
- Spærret (ingen henter): McDonald's og H&M (Akamai 403 også på robots.txt), Louis Nielsen (Cloudflare-tjek),
  Joe & The Juice (robots.txt forbyder automatisk adgang uden tilladelse).
- CVR som anden kilde: kædens P-enheder pr. CVR-nummer (Elgiganten A/S 17237977, Skechers Retail Danmark ApS
  37306649, I-Sport Retail ApS 45607879, Seiffert Sport ApS 87544028).

### Trin 2b (18-11-2026): fire kæder mere, ugentligt i refresh_retail
- Flying Tiger Copenhagen: kædens finder (flyingtiger.com/da-dk/pages/store-locator) er en Uberall-widget med en
  nøgle → Tjek (forhandler `jH70PJ`), efterprøvet mod Zebra A/S (CVR 15690488): 33 butikker begge steder.
- SENG: seng.dk/butikker har listen som JSON (`"stores":[...]`) uden koordinater; punktet slås op i DAR.
- Biltema: biltema.dk/varehuse--abningstider/ (`window.storeData`, med koordinat og `openDate`; et varehus med en
  fremtidig åbningsdato udelades).
- Sports World (tidligere Sportmaster, Frasers Group): sportsworld.dk/stores/az er listen over åbne butikker, hver
  butiksside har en schema.org LocalBusiness. /api/ og /pages/ er forbudt i robots.txt og bruges ikke. En side uden
  åbningstider er en lukket butik (Odense SV, 18-11-2026). Kæden skriver ofte uden æøå ('Over Bolgen', 'Horsholm');
  bynavnet tages fra DAR's postnummerliste, men gadeteksten til en NY butik er kædens og skal læses igennem.
- Spærret (ingen henter): Ecco (dk.ecco.com svarer 429 på robots.txt), Deichmann (api.deichmann.com kræver appens
  sessionsnøgler; butikssiderne står ikke i sitemappet).
- CVR som anden kilde: Zebra A/S 15690488, SENG A/S 29526516, Biltema Danmark A/S 25289846, Sportmaster Danmark ApS
  34479526. SENG's og Sportmasters CVR er ikke ryddet op (aktive enheder for butikker, som hverken kæden eller vi
  har, fx SENG Valby og Hørsholm, Sport Master Køge og Vejle), så CVR kan ikke alene vise, at en butik er åben.

### Trin 3 (18-11-2026): bilmærkernes forhandlerlister - KUN RAPPORT
Brugerens valg 18-11-2026: listerne tilføjer intet. En forhandler står hos os under sin gruppe, sit eget navn eller
mærket (mærkereglen; Škodas 42 salgssteder stod under 12 navne, kun 7 under «Škoda»), så en automatisk tilføjelse
under mærkets navn ville give dubletter og forkerte navne. `refresh_retail.BIL_KAEDER` og `_bil_tjek` holder hver
liste op mod ALLE bilrækker i pladskraevende (havecentre, både, camping og kæderne med egen henter tæller ikke):
- **NY FORHANDLER:** et salgssted uden bilrække inden for 150 m eller på samme adresse.
- **MULIG LUKNING:** en række under mærkets EGET navn (fx «Ford») uden mærkets salgssted.
- **KUN VÆRKSTED:** en række under mærkets navn, hvor mærkets liste kun har et værksted. Forretningen findes, men er ikke
  mærkeforhandler: flyt rækken til forretningens eget navn, når CVR har forretningen. Tælles ikke som lukning.
- Samme adresse er samme forhandler, uanset nålene: mærkernes egne nåle stod 150 m-10 km forkert (Isuzu, Škoda, Polestar).
Kilder (alle med robots.txt-tjek, ingen nøgler):
- Škoda, CUPRA, SEAT (Semler): `<dealer-map :dealers>` på ww4.skoda.dk/find-forhandler/ (UDEN query), cupra.dk/
  forhandlere/kort/, seat.dk/forhandlere/kort/; afdelingstypen «Salgsafdeling» = salg.
- Suzuki: suzuki.dk/find-forhandler (`dealer-map`, `saleAndService`).
- Renault og Dacia: `__NEXT_DATA__` → `basicDealers` (markerType sales/service). Dacia markerer kun 5 af 64 som salg.
- Ford og Hyundai: /find-lokation/<slug> fra sitemappet; ld+json AutoDealer = forhandler, AutoRepair = værksted.
- Toyota: toyota.dk/toyota-forhandlere («(Kun værksted)» foran navnet; postnr i `data-gt-dealerzipcode`; punkt fra DAR).
- Subaru: /api/dealers/subaru/da (sidens eget kort; `hasShowroom`; Nuuk og Tórshavn udelades).
- Isuzu: isuzu.dk/find-forhandler/ (dealer-card med data-lat/lng). Land Rover: /forhandlere/<slug> (AutoDealer).
  Polestar: polestar.com/buying-support/sitemap.xml → /dk/locations/<by>/ (AutomotiveBusiness).
- Spærret eller ikke fundet: VW (app på dcc.feature-app.io med nøgle), Kia (bearer-nøgle), Audi, Peugeot, Citroën,
  Opel, Fiat, Mercedes-Benz, BMW, Tesla, Maxus, Porsche (robots.txt), Volvo (403), Mitsubishi (454), Mazda
  (anti-forgery). MG, Honda og Nissan bygger adressen i browseren; BYD, Zeekr, Xpeng og KGM har ingen fundet liste
  (kgm.dk er et andet website); Lexus kræver Toyota Europes API.
- Bilbasens «Mærkeforhandler af» er ældre end mærkernes egne lister (Bilhuset Thybo, Kristian Odgaard og Gildberg står
  der som Ford-forhandlere, men Fords liste har dem kun som værksted 18-11-2026). **Mærkets egen liste afgør mærket**
  (brugerens valg 18-11-2026); Bilbasen er kun krydstjek. CVR afgør, om forretningen findes, og hvad den hedder.

### Superladere (≥250 kW)
- Clever: https://clever.dk/api/v2/chargers/locations  (JSON; filtrér maxPowerKw≥250, countryCode=DK, state=Active)
  ⚠ `isRoamingPartner` er nu **False på alle 3.565 records** og kan IKKE længere bruges til
  at sortere roaming-skygger fra. Tjek nye Clever-anlæg mod ANDRE mærker inden for 150 m
  (2026-09-08: "Veri Centret" var Eviny's "VERI Center" 37 m væk, samme adresse).
- Norlys: bilnettet findes kun på Montas kort (maps.monta.app med query-streng er forbudt i robots.txt, og
  api.monta.app kræver et gæste-token) - INGEN tilladt kilde. Fra 17-11-2026 følges det (og EWII) i Q8Truck's
  roamingkort (`norlys_bil`, `ewii`; KUN_RAPPORT). Lastbilstationerne: norlys.dk/erhverv/opladning/
  transportvirksomheder/se-ladestationer-til-tung-trafik/ (én Wistia-video pr. station med adresse og
  'N x ladeudtag' på skilte) -> `retail_sources.norlys_lastbil()`. Parkliste: norlys.dk/opladning/paa-farten/
  lynladestander/. Pressemeddelelser på via.ritzau.dk (publisherId=13559467) har antal pr. effekt.
- Circle K: https://www.circlek.dk/station-search (stamdata: HVILKE stationer har ladere, ingen kW) ->
  `circlek_ladere()`. Kortet på /opladning/opladningskort henter fra map-prod-public.evmaps-prod.alpaque.net,
  hvis robots.txt svarer 403 - ikke tilladt.
- E.ON: https://www.edri.com/api/stations (hele listen, pr. EVSE) -> `eon()`
- OK: **GET /api/v2/clusters er død (404).** Brug i stedet:
  POST https://geo-emobility.okcloud.dk/api/v2/locations/nearby  — har et `power`-felt;
  ét kald med {latitude:56.1, longitude:10.15, distanceM:300000, maxLocations:5000,
  filters:{locationSources:["OK"]}} henter alle ~1.450 lokationer med effekt.
  POST /api/v2/clusters/search giver `spots` pr. lokation, men ingen effekt; kræver
  lille bbox for at returnere locations frem for clusters.
  ⚠ `len(spots)` er IKKE antal ladepunkter — tæl kun `connectorTypes == 'Ccs'`.
  Årslev Logistikparken har 4 Ccs + 2 langsomme Type2-AC, og fem OK-motorvejsanlæg
  har et 100 kW CHAdeMO-stik med i spot-listen. Begge blev fejlagtigt talt med.
  Swagger: https://geo-emobility.okcloud.dk/swagger/v1/swagger.json
- Shell Recharge: https://find.shell.com/dk/fuel/locations/da_DK (se Shell under tank)
- Ionity: https://wf-assets.com/ionity/mapdata.json → `LocationDetails`
  ⚠ filtrér `state=="active"` — planlagte anlæg har 0 stik (2026-09-08 ville Aalborg
  Skalborg og Odense Åsumvej ellers ryge ind som spøgelser). `country=="denmark"`.
  Effekten skal REGNES ud af `connectors{600,500,400,350}kw` — det er IKKE altid 350 kW
  (Aarup, Ringsted, Struer, Nørresundby og Korsør er 400 kW).
- Tesla: https://supercharge.info/service/supercharge/allSites  (filtrér Denmark, OPEN, ≥250)
- Allego: www.allego.eu/wp-content/cache/1-stations.geojson + admin-ajax station_info -> `allego()`
- Eviny: www.eviny.dk/api/map/chargingStations -> `eviny()`
- Fastned: www.fastnedcharging.com/en/locations (data-locations; svarer ind imellem tomt/halvt) -> `fastned()`
- PowerGo: www.powergo.dk/lokationer-og-priser/ -> `powergo()`; AmpGo: ampgo.dk/wp-json/ampgo/v1/monta-public-sites
- Uno-X: unoxmobility.dk/privat/find-station (ingen effekt; `UNOX_LADER` har den med belæg) -> `unox_lader()`
- Q8, Spirii, EDF: Q8Truck's stationsfinder www.q8truck.com/api/poi/locations (EVSE-præfiks DK*Q8E,
  DK*SPI, DK*EDF; minimalPower er eksklusiv; fra oktober 2026 25 lokationer pr. kald, bladret med skip -
  `_q8truck_alle`) -> `q8_ladere()`, `spirii()`, `edf()`. Stella (DK*STE) er væk fra kortet og taget ud
  af den ugentlige kørsel 04-11-2026; `stella()` er bevaret.
- EWII og Better Energy: ingen tilladt kilde (EWII's kort er Montas)

### Fastfood
De ugentlige hentere står i `retail_sources.py` under "ETAPE 3B: SPISESTEDER" med kilde,
faelder og forventet antal i hver docstring. Kort:
- McDonald's: **www.mcdonalds.com svarer Akamai 403 på alt, også robots.txt (01-10-2026)**,
  og der er ingen anden officiel liste. Ingen ugentlig henter; nye restauranter må findes
  via CVR (P-enheder i branche 5611xx) og smiley.
- Burger King: kædens bestillings-API, `bk-dk-ordering-api-…azurefd.net/api/v2/restaurants`,
  virker igen (01-10-2026): uden parametre giver den alle 61. Med kun lat/lon er svaret tomt.
- Joe & The Juice: www.joejuice.com svarer med en Vercel-udfordring (HTTP 429), også på
  robots.txt. Ingen ugentlig henter.
- Øvrige kæder: deres egne store-locators/API'er (se docstrings).

## Fuld genopfriskning (SPA-kilder via workflows)
De kilder der er JS-apps hentes lettest ved at gen-køre de gemte Claude Code-workflows
(re-fetcher alt live). Scripts ligger i:
  ~/.claude/projects/<projekt>/workflows/scripts/
    fetch-official-fuel-stations-*.js      (Circle K, Ingo, Shell, Uno-X, F24, Go'on, Q8, OIL!, HK)
    fetch-official-superchargers-*.js       (Clever, Norlys, Circle K, E.ON, OK, Shell, Ionity)
    dk-fastfood-chains-*.js                 (fastfood-kæderne)
Adresser uden koordinater geokodes via Adressevælgeren (https://adressevaelger.dk/husnumre/soeg,
se `dawa.py`); DAWA er lukket.

## Genopbyg kort + Excel efter refresh
    python3 rebuild.py
Genopbygger kort_soeg.html + kaede_adresser.xlsx + feedet ud fra de seks CSV'er og opdaterer
datostemplet. Tallene i README.md, der afhænger af data, står mellem `<!--n:nøgle-->` og
`<!--/n-->` og skrives samtidig af `readme_tal.py`; ret dem aldrig i hånden (testen
`tests.test_data` fejler, hvis README ikke passer til data).

## Selvtest
    python3 -m unittest discover -s tests

Uden net og på få sekunder. Den ugentlige Action kører koden-testene (alt undtagen
`test_data.py`) før hentningen og `tests.test_data` efter genopbygningen, før commit - en README
eller et feed, der er bagud, retter jobbets egen rebuild.py, og må ikke stoppe ugen. Reglerne kommer fra fejl, vi har lavet (13.-14.10.2026):
- **robots.txt i hjælperne:** `retail_sources._raw`, `sources._raw`/`_post`/`osm_brand`,
  `refresh_data.get` og `dawa._get` spørger robots.txt først (`_tjek_robots`; cachet pr.
  vært pr. kørsel, ét genforsøg ved 5xx/timeout). 38 af 75 hentere tjekkede det ikke selv.
  Eneste undtagelse er Datafordelerens GraphQL (vores nøgle; værten svarer 401 på alle
  stier uden nøglen, også /robots.txt). `tests/test_kode.py` afviser et nyt `urlopen`
  uden for de hjælpere.
- **Ingen forbudte værter, Referer/Origin-headers eller e-mailadresser** i koden.
- **Registrene** (`KAEDER`, `EJER`, `LADE_KAEDER`, `KUN_RAPPORT`, `EN_HALVDEL`,
  `KENDT_UDEN_KILDE`, `LADER_KENDT`, `UDELADT`, `KILDEFEJL`, `OPERATOERSKIFTE`) hænger sammen og
  peger på rækker, der findes; KENDT-grunde har en dato.
- **Crawl-delay** overholdes i samme hjælper (`_vent_crawl_delay`): den forsinkelse, der gælder os
  ('*'-gruppen, Claude-grupper og linjer uden gruppe), mellem to kald til samme vært, robots.txt
  medregnet, uden loft. 14-10-2026 hentede `loevbjerg()` lovbjerg.dk's side straks efter robots.txt,
  skønt `User-agent: *` beder om 10 s. Bliver ventetiden over `CRAWL_BUDGET` (300 s pr. vært pr.
  kørsel), stoppes henteren i stedet for hele trinnet.
- **Omdirigeringer** følges kun efter et robots-tjek af det nye mål (`_RobotsOmdirigering`, global
  opener i `retail_sources`); en url uden http(s) og vært afvises straks (den gav en selv-lås).
- **ROBOTS-STOP:** stopper robots.txt eller budgettet et kald, mens en henter kører, bruges dens
  svar ikke (`retail_sources.ROBOTS_STOP`) - også når henteren selv slugte fejlen; ellers blev de
  manglende sider til falske lukninger.
- **DUBLET:** en ny række med samme mærke, navn og adresse (og halvdel) som en, vi har, tilføjes
  ikke; ellers stoppede den blokerende data-test hele ugens udgivelse, hver uge.
- **KILDEFEJL UBRUGT:** en post i `retail_sources.KILDEFEJL`, som ingen kildepost har ramt i hele
  kørslen, meldes med sin egen linje; et mærke, som en fejlet henter ejer (`EJER`), springes over.
  19-10-2026 skrev Fri BikeShop «Vestre Strandvej 4» om til «4B»; posten fra 30-09 havde holdt
  butikken på den gamle adresse i tre uger, og rapporten viste kun en almindelig
  koordinat-afvigelse. Sporingen samles over hele kørslen, fordi flere hentere deler mærker
  (`circlek_ingo` og `circlek_ladere` er begge «Circle K») (20-10-2026).
- **404/410 på en butiksside** (to gange; den prøves igen efter 2 s) betyder, at siden er væk
  (butikken kan stå som MULIG LUKNING), ikke at henteren fejlede - men er flere end 2 % af siderne
  (mindst to) væk på én gang, er siden lagt om, og henteren stopper. En side, der omdirigerer til en
  sti, robots.txt forbyder, er også væk (linjen OMDIRIGERING; målet hentes ikke). Relative `<loc>`
  i et sitemap gøres absolutte.
- **robots.txt, der ikke kunne læses** (5xx/timeout to gange), prøves igen efter 5 minutter i stedet
  for at gælde som forbud hele kørslen; et stop for Adressevælgeren tæller ikke mod henteren, og
  validate.py's adressevask venter så ikke 15 s pr. række, men melder det i rapporten.
- **Én kildes robots-stop stopper ikke ugen:** refresh_data beholder sidste uges OK- eller
  Tesla-rækker, skriver det i `refresh_data_report.txt` (committes), og et trin efter commit lyser
  rødt, så stoppet ikke kan stå grønt uge efter uge; et eksisterende Tesla-anlæg over 600 kW beholder
  sin række. En fejl i README's markører stopper heller ikke ugen: rebuild.py springer README over.
- **Ugens fejl ses (04-11-2026):** de ikke-blokerende trin har continue-on-error, så et fejlet trin
  gav kun en annotation, jobbet stod grønt, og GitHub sendte ingen fejlmail. 26-10 og 02-11-2026
  fejlede syv kilder begge uger, uden at nogen så det. Det sidste trin, «Varsel om fejl i ugens
  kørsel», kører altid og lyser rødt, når et ikke-blokerende trin fejlede, når refresh_retail melder
  en fejl (HENTER FEJLEDE, ROBOTS-STOP, TOMT SVAR, MÆRKE MANGLER, HALVDEL MANGLER, FORKERT HALVDEL)
  eller KILDEFEJL UBRUGT, eller når reconcile melder en KILDE-FEJL. Dataene er committet før, så ugen
  er ikke tabt. tests/test_kode.py kører trinnets script mod eksempler på rapporter.
- **En fejlet henter prøves igen, og en gentagen fejl står øverst (01-12-2026):** 8 af de 10 kørsler 30-09 til
  30-11-2026 havde en fejlet henter, 24 fejl i alt på 16 hentere, og 4 var forbigående. Hentningen kører nu før
  sammenligningen: en henter med HENTER FEJLEDE, ROBOTS-STOP eller TOMT SVAR prøves én gang til, når alle er kørt,
  og tidligst 5 min efter fejlen (`refresh_retail.GENFORSOEG_*`). Lykkes det, står der HENTET IGEN, og svaret
  sammenlignes som normalt; ellers står «(2 forsøg)» i fejllinjen. Et læst robots-forbud, 401/403 og
  Crawl-delay-budgettet prøves ikke igen (`retail_sources.robots_forbigaaende`), og efter en fast frist starter intet
  genforsøg. `henter_fejl_historik.json` (committes hver uge, skrives kun med --apply) husker, siden hvornår en
  henter har fejlet uafbrudt; fra anden uge får den en FEJLER IGEN-linje, som varslet viser først (Q8's ladere
  fejlede fire uger i træk 26-10 til 16-11). Den sidste linje i rapporten viser, hvor lang tid hentningen tog.
  Retail-trinnets loft er 50 min (det tog 22,6 min 30-11), og jobbets loft rummer summen af trinnenes (testet).
- **Ladegrænserne ét sted** (`refresh_retail.LADE_KW`, `LADE_MAX_ANTAL`): refresh_retail og
  refresh_data (Tesla) skriver kun rækker, data-testen godtager, så én kildeværdi ikke kan stoppe ugen.
- **Én DAR-tung kørsel ad gangen** (`dawa.tag_dar_laas`): validate.py, refresh_data.py,
  refresh_retail.py og cvr_tjek.py venter på hinanden (13-10-2026 gav to samtidige kørsler 96 %
  udfald i validate.py og syv falske henterfejl).
- **Adfærd med stubbe:** add-only, `KUN_RAPPORT`, vækstspærren (højst 10 % nye, ét nyt altid
  tilladt: 17-09-2026 skulle den stoppe IKEA 6 -> 8, men gjorde det først 14-10-2026; for
  `KUN_RAPPORT`-kæder meldes de nye med navn i stedet for én navnløs AFVIST-linje),
  BIL/LASTBIL-vagten og `EN_HALVDEL` (en post fra den anden halvdel er `FORKERT HALVDEL`),
  `HALVDEL MANGLER` (en henter, der pludselig kun leverer bil- eller lastbilanlæg), kW-loftet
  (før vækstspærren), `_tjek`'s gennemløb (en liste, der ikke falder til ro, bruges ikke),
  IKEA-dubletvagten og sider uden butiksdata, `_pages`' tolerance (ingen fejlede sider under 50),
  Fastned- og Clever-genforsøgene, Shells antalsregel (præcis to CCS-stik; et anlæg, hvor alle
  CCS-stik mangler effekten, meldes som UDEN LADEDATA ved siden af en evt. MULIG LUKNING, så
  lukningen kan forklares), OK's beviste antal
  (også når roamingkortet mangler OK eller effekt, en lokation ikke findes, eller stiktypen er
  omdøbt), DAR's genforsøg og robots.txt efter RFC 9309 (procent-kodning, sammenlagte grupper,
  Crawl-delay kun med gyldige tal).
- **Data:** format, sortering, dubletter, ladernes intervaller, feed og README. Kort-motoren (Leaflet) er indlejret i kort_soeg.html og bevares mellem
builds — kun DATA-blokken udskiftes, så kortet forbliver selvstændigt/offline-robust.

## Håndrettelser af data

Reglerne kommer fra fejl, som reviews har fundet i vores egne rettelser (16.-20.10.2026):
- **To uafhængige, positive kilder pr. ændring:** kædens eller mærkets egen liste, forretningens egen side,
  en CVR-P-enhed eller centrets egen side. OSM er kun støtte. At en forretning mangler på en liste, er ikke
  en kilde: Bilbasen og mærkelisterne viser kun autoriserede forhandlere, så fraværet siger intet om en
  uafhængig (Damsgaard Biler blev slettet på CVR alene 16-10-2026).
- **Adressen tages fra forretningen eller CVR og holdes op mod DAR,** aldrig fra en omvendt geokodning af
  nålen: Camping Parken fik nabonummeret (Tjelevej 8 i stedet for 12).
- **En efterfølger har en forgænger:** når en forhandler tilføjes eller flytter, så led efter rækken for
  den, der solgte mærket i byen før, og afgør den i samme batch. BYD's pop-up i Kolding Storcenter og Lihn &
  Boi i Hobro blev stående ved siden af BYD Kolding og STS Biler Hobro.
- **Adressen vinder over kædens nål, når kæden selv og CVR er enige om den, og nålen står over 250 m væk på en
  anden vej** (18-11-2026, 16 nåle flyttet 264-944 m). Nålen sættes på adressens DAR-punkt, og en KILDEFEJL-post
  holder kædens post dér. Står nålen på samme vej eller på samme store grund (center, lufthavn, byggemarked,
  ladeplads), bliver den.
- **Et værksted er ikke en bilforhandler** (18-11-2026): en generisk «Bilforhandler <by>» omdøbes til
  forretningens navn, når CVR og en kilde mere (Bilbasens forhandlerside, forretningens egen side, kommunens
  miljøtilsyn) viser forretningen og dens bilsalg på adressen. Rækken fjernes kun, når to kilder viser værksted,
  bilsyn eller B2B-handel uden bilsalg til private. Et tomt bilsalgsmodul fra en hjemmesideskabelon er ikke bilsalg
  (BorgmesterBiler, Rønne); en side med egne biler til salg og «Køb / Salg / Bytte» er (VMK Biler, Køge).
- **Salgsstedet er P-enheden, ikke selskabets adresse** (19-11-2026): Premium Biler ApS har selskabsadresse hos
  ejeren i Ribe, men sin eneste P-enhed og Bilbasen-side i Vorbasse (39 km), og AM Bilhus stod i Varde, hvor
  ejernes holdingselskaber bor, men sælger fra Esbjerg Ø. Slå P-enheden op, når rækkens adresse kun findes som
  selskabsadresse. Omvendt kan et enkeltmandsfirmas P-enhed stå på ejerens bopæl: Havlykke Planteskoles egen side
  siger Pærgårdsvej 8A, CVR nr. 9, og rækken blev stående (19-11-2026).
- **En navnesøgning i CVR viser enheden, som den så ud, da navnet gjaldt** (19-11-2026): «Bilgaarden Vejle ApS»
  stod på Gammel Sving 13, men selskabet hedder i dag Byens Bilcenter ApS og står på Treldevej 150 i Fredericia.
  Slå enheden eller selskabet op på dags dato, før en adresse bruges som kilde.
- **CVR's adressetekst har ikke husnummerets bogstav** (`CVRAdresse_husnummerFra`): «Hobrovej 325» kan være 325A.
  Husnumre med bogstav tages fra DAR-adressen, som enheden peger på (`CVR_Adressering.Adresse`).
- **Kun en side, vi selv har hentet, er en kilde** (19-11-2026): syv Bilbasen-forhandlersider, som en websøgning
  fandt med adresse, sendte os til forsiden (HTTP 302 til /brugt/bil/), bl.a. A&M Ballerup, Frikke Automobiler og
  Sander Biler. Søgemaskinens uddrag er en gammel kopi.
- **Bilbasens bylister** (find-en-forhandler/lokal-<by>, siderne /side-N) viser navn, adresse og id; «Lukket»
  dér er åbningstiden lige nu, ikke en lukning (Karvil Biler Rødekro med 128 biler stod som «Lukket» kl. 9.20
  19-11-2026). Kun 31 byer har en liste; at en forhandler mangler i en byliste, er ikke en kilde.
- **En kildes egen fejl rettes i koden** (`retail_sources.KILDEFEJL`, `refresh_data.OK_KILDEFEJL`), ikke kun
  i CSV'en, ellers ruller den ugentlige kørsel den tilbage. KILDEFEJL UBRUGT melder, når en post i
  `retail_sources.KILDEFEJL` ikke rammer noget længere, og OK_KILDEFEJL UBRUGT (24-11-2026) det samme for
  `refresh_data.OK_KILDEFEJL`. KENDT UBRUGT (24-11-2026) melder en afgjort undtagelse i
  `refresh_retail.KENDT_UDEN_KILDE`, som ikke blev brugt, skønt mærket blev sammenlignet: kilden har rækken igen,
  eller rækken er væk. Alle tre lyser rødt i ugens varsel. Roamingkortet skifter stavemåde (23-30/11-2026 fra
  «Norre», «Stejlhoj», «Faelledvej» til danske bogstaver, 01-12 «Jaegergardsgade» med å som a), så en
  KILDEFEJL-nøgle rammer uanset stavemåden: æ/ae, ø/oe/o, å/aa/a og é/e regnes for ens inden for samme mærke
  (`retail_sources._kfnoegle`). Et nyt husnummer («Lufthavnsboulevarden 0») er en anden gadetekst, og nøglen
  skal rettes.
- **Midlertidigt lukket er ikke en lukning** (24-11-2026): en kildepost med `midlertidigt_lukket` (Gasoline Grills
  «Temporarily closed») parres som normalt og meldes som MIDLERTIDIGT LUKKET; rækken bliver, og et nyt sted, der er
  lukket, tilføjes ikke. CVR-tjekket regner en P-enhed med en kommende ophørsdato som aktiv, til datoen er nået
  (`cvr_tjek.aktiv_enhed`).
- **Efter et batch læses teksterne igen,** som blev skrevet før det: README sagde 20-10-2026 stadig, at
  mærkereglen «ikke er rettet endnu», selv om batchen havde rettet den.
- **En kæde kan først stå under «Mangler», når dens liste holdes ajour hver uge eller er efterprøvet**
  (`ANA_IKKE_AJOUR_LAG` i kort_soeg.html, `EFTERPROEVET` i tests/test_kort.py). Kæder, der kommer med i
  tjekket (fx når `ANA_MIN` ændres), holdes først op mod deres egen liste.

## Kvalitetskontrol
    python3 validate.py

`validate.py` v4 tjekker nu også (tilføjet 2026-09-08, fordi v3 gav "0 hårde fejl"
mens 74 rækker havde en adresse DAWA ikke har):

- **ADRESSE-EKSISTENS** via Klimadatastyrelsens Adressevask (v5.0; indtil 29-09-2026
  DAWA's `datavask`). Vaskens koder oversættes til A (1000/800/700), B (900, vejnavn
  rettet) og C (negative = findes ikke). Vasken arbejder på ENHEDER (etage/dør), så ved
  -500/-600 og ved de øvrige negative koder slås husnummeret op direkte i Adressevælgeren
  (fonetisk vejnavn, eksakt husnr+postnr); et eksakt træf betyder at adressen findes.
  Nyt tjek: **forældet betegnelse** - vasken svarer med et andet husnummer, og vores
  findes ikke i DAR i dag (fx "Vestergade 29, 7100" hedder nu 29B). v4.1 så det aldrig:
  DAWA's datavask svarede med den historiske version (kategori A) og lagde den nye i
  `aktueladresse`, som v4.1 ikke læste. 59 er rettet (commit 637347d), 11 står tilbage. BEMÆRK: DAWA's "C med samme husnr" (INFO) skjulte også
  rækker på en ANDEN vej (Smedeland 1 -> Murervangen 1); de er nu tjek-punkter. Et almindeligt `/adgangsadresser`-opslag
  kan IKKE bruges: `vejnavn`-parameteren kræver eksakt match, så "Helgeshøj Allé"
  (staves "Alle"), "Gl. Hovedvej" ("Gl.Hovedvej") og "Nr. Virumvej" ("Nr Viumvej")
  gav 250 falske fejl. Adressefeltet renses først — mellem-segmenter ("Bårse Runddel",
  "Terminal 3"), parenteser ("(2020)") og husnummer-intervaller ("51-53") fjernes,
  ellers drukner tjekket i parse-støj.
  Kategori C med SAMME husnr og postnr som rækken regnes som en stavevariant af
  vejnavnet, ikke en manglende adresse.
- **ADRESSE vs KOORDINAT**: afstanden fra rækkens koordinat til dens EGEN adresse.
  Kun en tjek-liste, ikke en hård fejl — de fjerneste legitime rækker ligger 428-449 m
  ude (store grunde), og forholdet "egen/nærmeste adresse" kan ikke skelne legitimt fra
  fejl. Listen fangede straks `EXPRESS EBELTOFT` på 1.104 m.

**Hård fejl kun hvor pipelinen garanterer noget:** `refresh_data.py` normaliserer OK-tank
og Tesla mod DAR, så en uafklaret adresse dér er en hård fejl. For de øvrige mærker er
det et kendt gap (se `REFRESH_LOG.md`) og havner på tjek-listen.

**Kategori-renhed** (sælger tank-rækken faktisk brændstof?) ligger i `reconcile.py`, ikke
i `validate.py`: samplacering på tværs af lagene er normal — 213 par ligger inden for
150 m, fordi Uno-X og Circle K sælger både brændstof og strøm samme sted. Kun operatørens
egen brændstofliste kan afgøre det. `reconcile.py` henter Circle K's `siteType` +
brændstofliste fra den indlejrede JSON på circlek.dk/station-search og Shells `logo_url`,
og afstemmer samtidig antallet (Circle K 206/206, Ingo 196/196).

Kørselstid: `validate.py` v5.0 bruger ~5 min lokalt (reverse 24 tråde mod DAR, vask +
adgangspunkt 16 tråde mod Adressevælgeren - den bryder sammen ved 32). Actionen giver 40 min.

## Kendte freshness-punkter (skal følges)
- **HK Benzin → Shell Express**: Hornsyld Købmandsgaard sælger sine ~21 jyske
  tankanlæg til DCC Energi; de konverteres til Shell Express (godkendt Q2 2026).
  HK Benzin-mærket forsvinder gradvist. Tjek https://hk-hornsyld.dk/find-tankstation
  og find.shell.com/dk ved næste refresh. (Fåborgvej 49 Årre er allerede konverteret.)
- Nyåbninger af eksisterende kæder (McDonald's, Circle K-ladehubs, Sunset) fanges
  ikke af validate.py — kræver re-scrape af kædernes egne finders.

## Restrisiko (ikke automatisk dækket) — se qa-audit critic
liveness/lukkede "zombie"-stationer · manglende enkelt-lokationer af dækkede kæder
(set-level reconciliation) · husnummer-nøjagtighed · cross-dataset-konsistens.
