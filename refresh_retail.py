#!/usr/bin/env python3
"""
refresh_retail.py — hold kaederne i KAEDER (detailhandel, tank og spisesteder) friske UDEN at omskrive haandverificerede data.

HVORFOR IKKE BARE ERSTATTE: foerste udgave hentede hver kaede og erstattede dens
raekker. En maalt koersel (16-09-2026) viste hvad det kostede:
    1.248 adresser omskrevet · 3 dubletter genindfoert · 12 navne forvaerret
Blandt dem netop den Netto Svinninge-dublet oprydningen havde fjernet, og
"Reberbanegade 3" -> "Reberbanegade 9" (Synoptik Amager Centret, rettet samme dag).

Aarsagen: dawa.normalize_rows er bygget til at normalisere RAA kildeadresser ÉN
gang. Koert igen paa data der allerede er normaliseret og haandrettet, flytter den
adressen til det naermeste DAWA-punkt og kasserer kildens husnummer. Og dens
'skipped' taeller kun om DAWA SVAREDE — ikke om adressen er rigtig. Den er altsaa
ingen verifikation; den er en omskrivning.

DERFOR: denne koersel TILFOEJER kun. Alt andet rapporteres.
  * butik hos kilden som vi ikke har  -> TILFOEJES (den er ny, saa der er intet
    haandarbejde at oedelaegge; adressen normaliseres som ved foerste hentning)
  * butik vi har som kilden ikke har  -> RAPPORTERES som mulig lukning, slettes ikke
  * adresse eller navn der afviger    -> RAPPORTERES, omskrives ikke
Fjernelser og rettelser vurderes i haanden. Det er samme princip som reconcile.py:
koerslen 08-09-2026 viste at 12 af 26 kandidater var falske.

Koer:  python3 refresh_retail.py [--apply]
Uden --apply skrives intet.
"""
import collections, csv, datetime, json, math, os, re, sys, time
import retail_sources as RS
import sources as S
import dawa
from dawa import normalize_rows, reverse_full, DawaNede

OUT = os.path.dirname(os.path.abspath(__file__))
NAER_M = 150             # samme butik, hvis den ligger inden for dette af en kildepost
MAX_NYE_PR_MAERKE = 0.10 # en kaede maa ikke vokse over 10 % paa én koersel
MIN_NYE_FRIT = 1         # ... men ét nyt anlaeg ad gangen er altid tilladt (se AFVIST i main)
# Ladelagets grænser, som tests/test_data.py ogsaa bruger: effekt pr. udtag og hoejst antal udtag.
LADE_KW = {'bil': (250, 600), 'lastbil': (250, 1200)}
LADE_MAX_ANTAL = 100
MAERKESKIFT_M = 150      # en 'ny' butik saa taet paa ejerens andet maerke er et maerkeskift
                         # (var 50: Kvickly -> SuperBrugsen Hjørring 10-2026 laa 107 m fra hinanden,
                         # fordi Coops nye pin er en geokodning af adressen; vagten om at det gamle
                         # maerke er vaek fra kilden holder fortsat to rigtige nabobutikker adskilt)
DK = (54.4, 57.9, 7.8, 15.3)

# Hvilke maerker HVER henter er ansvarlig for. Uden den kan koerslen ikke opdage at
# et helt maerke er forsvundet: 'pr'-dict'en bygges af kildesvaret, saa et maerke
# kilden ikke naevner, bliver aldrig kigget paa. Maalt i gennemgangen 17-09-2026:
# fjernes Brugsen-sektionen fra coop-svaret, skriver koerslen "0 mulige lukninger",
# exit 0 — og 265 butikker er usynligt uden for overvaagning.
# Genskab med:  python3 -c "import refresh_retail as R; R.vis_ejerskab()"
EJER = {
    'coop': ['Brugsen', 'Coop 365discount', 'Kvickly', 'SuperBrugsen'],
    'netto': ['Netto'],
    'seven_eleven': ['7-Eleven'],
    'rema': ['REMA 1000'],
    'dagrofa': ['Let-Køb', 'MENY', 'Min Købmand', 'SPAR'],
    'lidl': ['Lidl'],
    'apoteker': ['Apotek', 'Apoteksudsalg'],
    'matas': ['Matas'],
    'loevbjerg': ['Løvbjerg'],
    'imerco': ['Imerco', 'Imerco Home'],
    'kopkande': ['Kop & Kande'],
    'sport24': ['Sport 24', 'Sport 24 Outlet'],
    'bogide': ['Bog & idé'],
    'synoptik': ['Synoptik'],
    'thiele': ['Thiele'],
    'powerdk': ['POWER'],
    'toejeksperten': ['Tøjeksperten'],
    'jysk': ['JYSK'],
    'ilva': ['ILVA'],
    'ikea': ['IKEA', 'IKEA bestillingssted'],
    'stark': ['STARK'],
    'xlbyg': ['XL-BYG'],
    'bygma': ['Bygma'],
    'jemogfix': ['jem & fix'],
    'davidsen': ['Davidsen'],
    'silvan': ['Silvan'],
    'bauhaus': ['BAUHAUS'],
    'plantorama': ['Plantorama'],
    'lagkagehuset': ['Lagkagehuset'],
    'thansen': ['thansen'],
    'normal': ['Normal'],
    'harald_nyborg': ['Harald Nyborg'],
    'foetex': ['føtex', 'føtex food'],
    'bilka': ['Bilka'],
    'profiloptik': ['Profil Optik'],
    'nytsyn': ['Nyt Syn'],
    'fluegger': ['Flügger'],
    'fribikeshop': ['Fri BikeShop'],
    'maxizoo': ['Maxi Zoo'],
    'skoringen': ['Skoringen'],
    'unox': ['Uno-X'],
    'circlek_ingo': ['Circle K', 'Ingo'],
    'oil': ['OIL!'],
    'shell_tank': ['Shell'],
    'q8_f24': ['Q8', 'F24'],
    'goon': ["Go'on", 'Lavpris'],
    # Trin 1 mod fuld ugentlig daekning (17-11-2026): kaedernes egne lister.
    'kvik': ['Kvik'], 'hth': ['HTH'], 'svane': ['Svane Køkkenet'], 'nettoline': ['Nettoline'],
    'vordingborg': ['Vordingborg Køkkenet'], 'designa': ['Designa'], 'aubo': ['AUBO Køkken & Bad'],
    'tvis': ['Tvis Køkken'], 'invita': ['Invita'], 'unoform': ['uno form'], 'jke': ['JKE Design'],
    'multiform': ['Multiform'], 'oles_olie': ['Oles Olie'], 'billigblomst': ['Billigblomst'],
    'only': ['ONLY'], 'veromoda': ['Vero Moda'], 'jackjones': ['Jack & Jones'], 'onlyandsons': ['ONLY & SONS'],
    'pieces': ['PIECES'], 'vila': ['VILA'], 'nameit': ['NAME IT'], 'selected': ['SELECTED'],
    # Trin 2 (17-11-2026): udvalgsvarekaeder med egen liste (Elgiganten via Tjek, som kaeden selv fodrer).
    'sostrenegrene': ['Søstrene Grene'], 'landogfritid': ['Land & Fritid', 'DLG Landbutik'], 'skechers': ['Skechers'],
    'elgiganten': ['Elgiganten'], 'intersport': ['Intersport'],
    # Trin 2b (18-11-2026): Flying Tiger via Tjek (som kaeden selv fodrer), SENG, Biltema og Sports World fra egne sider.
    'flyingtiger': ['Flying Tiger Copenhagen'], 'seng': ['SENG'], 'biltema': ['Biltema'], 'sportsworld': ['Sports World'],
    'carlsjr': ["Carl's Jr."],
    'subway': ['Subway'],
    'halifax': ['Halifax'],
    'gasolinegrill': ['Gasoline Grill'],
    'burgerking': ['Burger King'],
    'espressohouse': ['Espresso House'],
    'sunset_boulevard': ['Sunset Boulevard'],
    'jagger': ['Jagger'],
    'dominos': ["Domino's Pizza"],
    'max_burgers': ['Max Burgers'],
    'fiveguys': ['Five Guys'],
    'starbucks': ['Starbucks'],
    'kfc': ['KFC'],
    'cocks_cows': ['Cocks & Cows'],
    # Ladere (etape 3c, fra 13-10-2026; foerste ugentlige koersel 19-10-2026): sources.py's hentere, i ladefilen (LADE).
    'clever': ['Clever'],
    'ionity': ['Ionity'],
    'ok_chargers': ['OK'],
    'eon': ['E.ON'],
    'circlek_ladere': ['Circle K'],
    # Etape 3c, resten (13-10-2026). norlys_lastbil leverer kun lastbilraekker og q8_ladere kun
    # bilraekker; noeglerne skiller bil og lastbil, saa den anden halvdel sammenlignes aldrig.
    'norlys_lastbil': ['Norlys'],
    'q8_ladere': ['Q8'],
    'spirii': ['Spirii'],
    'edf': ['EDF'],
    'stella': ['Stella'],
    'allego': ['Allego'],
    'eviny': ['Eviny'],
    'fastned': ['Fastned'],
    'powergo': ['PowerGo'],
    'ampgo': ['AmpGo'],
    'unox_lader': ['Uno-X'],
    'shell_recharge': ['Shell Recharge'],
    # Trin 1 (17-11-2026): Norlys' bilnet og EWII fra roamingkortet (KUN_RAPPORT, som Spirii og EDF).
    'norlys_bil': ['Norlys'],
    'ewii': ['EWII'],
}

# Butikker vi BEVIDST ikke vil have, selv om kilden lister dem. Uden denne kommer
# en haandslettet raekke tilbage naeste mandag — og med kildens adresse, ikke den
# rettede. Noeglen er (maerke, kildens gadetekst i lowercase) som KILDEFEJL, og
# hver post skal have en grund.
#
# De fleste udeladelser ligger i hentererne (thiele() frasorterer oejenlaser-
# klinikken, coop() Kvicklys vinbutik) eller fanges af DK-tjekket. Listen her er til
# enkeltbutikker, saa udeladelsen havner i KODEN og ikke kun i dataene.
UDELADT = {
    # ('Maerke', 'gade nr'): 'grunden, med belaeg',
    # Coop/Tjek lister faengselsbutikken; den er kun for indsatte. Coops fire andre
    # (Noerre Snede, Renbaek, Soender Omme, Noerre Alslev) var aldrig med, fordi
    # Coops API ikke gav dem en koordinat. Fjernet 30-09-2026.
    ('SuperBrugsen', 'søvej 27'): 'fængselsbutik (Søbysøgård Fængsel) - ikke åben for offentligheden',
    # OIL!'s folder: 'Kun for OIL! firmakort kunder'; industrigrund uden tankbygning
    # (BBR 321 kontor + lagre). Fjernet 01-10-2026, samme princip som faengselsbutikken.
    ('OIL!', 'jomfruløkken 9'): 'kun for OIL! firmakort-kunder - ikke en offentlig tankstation',
    # OK's lader paa Katrinebjergvej 58 er samme anlaeg som vores 'Stella Aarhus' (samme adresse,
    # 4 CCS, 34 m) - afgjort 08-09-2026 og tidligere vist som '= AFGJORT' i reconcile.py.
    ('OK', 'katrinebjergvej 58'): 'samme anlæg som "Stella Aarhus" (afgjort 08-09-2026)',
    # STARK's liste har 'STARK NDC Click&Collect' (fra 02-11-2026); CVR P 1032141095 'Stark Nationalt
    # Distributionscenter' har branche 521000/522500 (lager og godshaandtering). Et afhentningssted ved
    # distributionscentret er ikke en butik. Fjernet 04-11-2026.
    ('STARK', 'gammelager 11'): 'STARKs distributionscenter (afhentning af onlineordrer) - ikke en butik',
    # Designas liste har 'Designa Møldrup', Erhvervsvej 4 (17-11-2026): samme adresse, CVR-enhed (P 1021349123
    # 'Møldrup Tømmerhandel og Byggecenter A/S') og koordinat (0 m) som vores XL-BYG-raekke. En udstilling i
    # byggecentret, ikke en selvstaendig butik. Shop-in-shops taelles ikke (brugerens valg 17-11-2026), som SELECTED's i
    # Magasin og Salling (retail_sources._SHOP_IN_SHOP) og uno forms i HTH Køkkenforum (UNOFORM_I_ANDEN_BUTIK).
    ('Designa', 'erhvervsvej 4'): 'Designas udstilling i XL-BYG Møldrup (samme adresse og CVR-enhed) - shop-in-shop',
}

# Som UDELADT, men for en kildepost, der deler gade med en anden post fra samme kilde, saa gaden ikke kan vaere noeglen
# (UDELADT ville ogsaa fjerne den rigtige butik): (maerke, kildens navn) -> grunden med dato og belaeg.
UDELADT_NAVN = {
    # Nettos liste har 'Netto Amagerbrogade Byggenummer' med samme gade (Amagerbrogade 62) og samme koordinat som
    # 'Netto Amagerbrogade, Amagerbro'; CVR har kun én Netto-enhed paa adressen (P 1003017461 'Netto Amagerbrogade')
    # og ingen paa nr. 60, hvor vores dobbeltraekke stod. 'Byggenummer' er ikke et butiksnavn. 18-11-2026.
    ('Netto', 'Netto Amagerbrogade Byggenummer'): 'samme butik som "Netto Amagerbrogade, Amagerbro" - kildens '
                                                  'dobbeltpost (én Netto-enhed i CVR) - fjernet 18-11-2026',
}

# Afgjorte LADER ÆNDRET-forskelle: (maerke, vores Navn, felt, KILDENS vaerdi) -> grund. Kildens
# vaerdi er med i noeglen, saa linjen kommer igen, hvis kilden aendrer tallet.
# (OK Galten 4 -> 8 og OK Kongens Lyngby Syd 4 -> 6 stod her til 13-10-2026; siden taeller ok_chargers kun
# udtag, hvis effekt er bevist i OK's egne EVSE'er i roamingkortet, saa de to melder ikke laengere noget.)
LADER_KENDT = {
    # De aabne ladepunkter fra koerslen 30-11-2026 (gennemgaaet 01-12-2026): kun én kilde, eller kilderne er uenige.
    # Fjern posten, naar en anden kilde bekraefter operatoerens tal (ret saa raekken), eller naar tallet aendres igen.
    ('Ionity', 'IONITY Aarup', 'ladepunkter', '12'):
        "Ionitys mapdata 12 stik (connectors400kw 12); Q8Truck's roamingkort har 'IONITY Aarup HYC400 #2' med 6 "
        "EVSE'er à 400 kW, vi 6 - uafklaret (01-12-2026)",
    ('Ionity', 'IONITY Nørresundby', 'ladepunkter', '12'):
        "Ionitys mapdata 12 stik (10 x 400 + 2 x 350); Q8Truck's roamingkort har 'IONITY Nørresundby - CCS #02' med 6 "
        "EVSE'er (4 x 400 + 2 x 350), vi 6 - uafklaret (01-12-2026)",
    ('Clever', 'Lynladeplads Bilka - Slagelse', 'ladepunkter', '14'):
        "kun Clevers feed siger 14 (vi 12); Clever staar ikke i roamingkortet, og Electromaps' 'Bilka - Slagelse' "
        "(14 stik, 0 hurtige, opdateret 23-07-2025) er AC - uafklaret (01-12-2026)",
    ('E.ON', 'Davidsen - Blokhus', 'ladepunkter', '4'):
        "kun E.ON's stationsliste siger 4 (vi 2); anlaegget staar ikke i roamingkortet, og ingen anden kilde er "
        "fundet - uafklaret (01-12-2026)",
    ('Clever', 'Lynladestation Brønshøj', 'kW', '350'):
        "ét af 8 udtag (DK*CLE*E151056*1) staar med 350 i Clevers feed, tvillingeudtaget paa samme "
        "lader med 300; Clevers egen tekst for anlaegget siger 'max-effekt paa 300 kW' pr. lader (live og "
        "Wayback 21-05-2026) - 350 er en rest fra juli - 13-10-2026",
    # Norlys og EWII i roamingkortet (17-11-2026): antal udtag, hvor kortet og vores raekke er uenige. Hvor OSM
    # bekraefter vores tal, staar det; ellers er det uafklaret.
    ('Norlys', 'Norlys Pendlerplads Galten', 'ladepunkter', '2'):
        "OSM way/1458424120: capacity 4, 4 x CCS 300 kW = vores 4 (roamingkortet 2) - 17-11-2026",
    ('Norlys', 'Dandyvej 1x, Vejle', 'ladepunkter', '4'):
        "OSM way/1466209437: capacity 6, 6 x CCS 300 kW = vores 6 (roamingkortet 4) - 17-11-2026",
    ('Norlys', 'Norlys Pendlerplads Skanderborg S - Vrold', 'ladepunkter', '2'):
        "OSM node/13761700774 og /13761700775: 2 + 2 x CCS 300 kW = vores 4 (roamingkortet 2) - 17-11-2026",
    ('Norlys', 'Norlys Pendlerplads Skanderborg V', 'ladepunkter', '2'):
        "roamingkortet 2, vi 4; OSM node/13567145719 uden antal - uafklaret (17-11-2026)",
    ('Norlys', 'Rådhusparken 1, Horsens', 'ladepunkter', '3'):
        "roamingkortet 3 x 300 kW + ét 'Unknown'-udtag, vi 4 - uafklaret (17-11-2026)",
    ('Norlys', "McDonald's - Hillerød", 'ladepunkter', '10'):
        "roamingkortet 10 x 400 kW, vi 12 - uafklaret (17-11-2026)",
    ('Norlys', 'Meny Frederikssund', 'ladepunkter', '2'):
        "roamingkortet 2 x 300 kW, vi 4 - uafklaret (17-11-2026)",
    ('Norlys', 'Norlys Aalborg Lufthavn', 'ladepunkter', '13'):
        "Norlys 15-10-2026: fem 400 kW-lynladere med to udtag hver (10) og tre 300 kW-udtag 'dedikeret til taxier', "
        "som ikke er med; roamingkortet har alle 13",
    ('EWII', 'ABC Vamdrup', 'ladepunkter', '4'):
        "roamingkortet 2 x 400 + 2 x 300 kW, vi 2 - uafklaret; OSM har ABC Videbæk med 2 x CCS 400 kW (17-11-2026)",
    ('EWII', 'ABC Braedstrup', 'ladepunkter', '4'):
        "roamingkortet 2 x 400 + 2 x 300 kW, vi 2 - uafklaret; OSM har ABC Videbæk med 2 x CCS 400 kW (17-11-2026)",
    ('EWII', 'ABC Videbæk', 'ladepunkter', '4'):
        "OSM way/1390204429 'ABC Videbæk': 2 x CCS 400 kW = vores 2 (roamingkortet 2 x 400 + 2 x 300) - 17-11-2026",
    ('EWII', 'SDS Padborg (NDI - Nordisk Daek Import)', 'ladepunkter', '6'):
        "roamingkortet 6 x 400 kW, vi 4 - uafklaret (17-11-2026)",
    ('Spirii', 'FDM Jyllandsringen (DC)', 'kW', '300'):
        "FDM (ejeren) skriver 'DC-anlaeg paa 400 kW' med 2 CCS + 1 CHAdeMO (Kempower), men ikke hvad ét "
        "udtag faar alene; vores 280 (mobilsiden) og roamingkortets 300 er begge sekundaere - uafklaret, "
        "begge >= 250 kW - 13-10-2026",
}

# Raekker vi BEVIDST beholder, selv om kilden ikke har dem. De vises som 'KENDT' med
# grunden i stedet for 'MULIG LUKNING': en rapport, hvor de samme afgjorte poster staar
# hver uge, bliver ikke laest (reconcile.py meldte 10 nye ladeanlaeg i tre uger, uden at
# nogen saa det). Noeglen er (maerke, vores Navn). Hver post skal have en grund med belaeg.
# KENDT UBRUGT (24-11-2026): en post, der ikke bruges i en koersel, hvor maerket blev sammenlignet uden fejl, meldes -
# kilden har raekken igen, eller raekken er vaek, og posten skal ud. Ellers staar den tavs og viser sin gamle grund,
# hvis raekken senere forsvinder fra kilden af en anden grund (aabent punkt 20-10-2026). Se KENDT_RAMT nedenfor.
KENDT_UDEN_KILDE = {
    ('Espresso House', 'Lalandia Søndervig Espresso House'):
        "kaedens API udelader den, men smiley 1225327 (CVR 40523219, kontrol 19-06-2025) og "
        "lalandia.dk Søndervig ('På Torvet finder I også Espresso House') viser den (01-10-2026)",
    ('Shell', 'SHELL RØDEKRO'):
        "staar ikke i Shells oversigt fra 02-11-2026, men stationssiden find.shell.com/dk/fuel/10123271 "
        "viser den aaben med dagspriser 04-11-2026; forhandlerens CVR (P 1000069879) ophoerte 11-10-2026, og "
        "en ny er ikke registreret endnu - fjern posten, naar stationen igen staar i Shells oversigt",
    ('Shell', 'SHELL KNUDSHOVED'):
        "ombygget fra ubemandet Express til bemandet Shell ca. 01-10-2026 (ny CVR-P 1032724430 "
        "TCB Retail, smiley 1599706); Shells finder har endnu ingen ny post - fjern posten, naar den kommer",
    # Joint venturens fire anlaeg stod her under Clever indtil 15-10-2026; nu staar de under deres
    # egen operatoer og i OPERATOERSKIFTE nedenfor (ingen henter leverer dem, saa de behoever ingen KENDT-post).
    ('Shell Recharge', 'SHELL KNUDSHOVED'):
        "ombygget til bemandet Shell ca. 01-10-2026 og ude af Shells finder; DCC's egne EVSE'er i Q8Truck's "
        "roamingkort: 4 x 300 kW (E00130401/02), DCC: '400 kW-lynladere' (BygTek 07-07-2026) - ret effekt/antal "
        "og pin, naar Shell lister stationen igen (13-10-2026)",
    ('Spirii', 'DB Kirke Hyllinge Public'):
        "roamingkortet har 4 x 150 kW (DK*SPI*EDBKRHYDC1/2), Electromaps 'CCS2 x 8, 300 kW' "
        "(01-06-2026); sandsynligvis 2 x 300 kW med delt effekt - uafklaret (13-10-2026)",
    ('Stella', 'Stella Tobaksvejen'):
        "mangler i roamingkortet; Electromaps 'Stella - Tobaksvejen' 8 x CCS (30-07-2026)",
    ('Stella', 'Stella Strandvejen'):
        "mangler i roamingkortet; Electromaps 'Stella - Skovriderkroen' 6 x CCS (29-07-2026)",
    ('Stella', 'Stella Torvestrædet'):
        "mangler i roamingkortet; Electromaps 'Stella - Torvestrædet' 6 x CCS (29-07-2026)",
    ('Stella', 'Stella Aarhus'):
        "roamingkortet har kun 4 x 225 kW Stella-udtag paa Katrinebjergvej 58, OK's kort en OK-lokation "
        "(280 kW) samme sted - uafklaret, se UDELADT for OK (13-10-2026)",
    # Norlys-raekker, som roamingkortet ikke har (17-11-2026, norlys_bil).
    ('Norlys', 'Ladepark Aarup'):
        "roamingkortet har bil- og lastbiludtagene i én lokation (Industrivej 20: 12 x 300, 1 x 200 og 2 x 400 kW), som "
        "holdes ude som lastbilanlægget; Norlys (via.ritzau 06-2026): 7 lynladere, 13 udtag. Vores 400 kW mod kortets "
        "300 kW er uafklaret (17-11-2026)",
    # Bestseller-maerkernes egne lister mangler tre butikker, som CVR har som aktive (17-11-2026). Fjern posten, naar
    # CVR-enheden ophoerer (slet saa raekken), eller naar maerket viser butikken igen.
    ('Vero Moda', 'Vero Moda København NV'):
        "ikke i Vero Modas butiks-API 17-11-2026, men CVR P 1029548508 'VERO MODA Nørrebro' (477110) er aktiv på "
        "Lygten 2D (Nørrebro Bycenter), hvor ONLYs liste også har en butik",
    ('Vero Moda', 'Vero Moda Grenaa'):
        "ikke i Vero Modas butiks-API 17-11-2026, men CVR P 1029548621 'VERO MODA Grenå' (477110) er aktiv på Torvet 6A",
    ('Intersport', 'INTERSPORT Outlet Rosengårdcentret'):
        "staar ikke paa Intersports finder eller kampagneside (17-11-2026), men Rosengårdcentrets butiksside "
        "rosengaardcentret.dk/butikker/intersport-outlet/ viser den aaben ('i kælderetagen under føtex', aabent i dag "
        "17-11-2026); tilfoejet 30-09-2026 med to kilder. Fjern posten, hvis centret ikke laengere lister den",
    ('SELECTED', 'SELECTED Horsens'):
        "væk fra SELECTED's liste siden 02-2026 (arkivet), men CVR P 1019107287 'Selected Horsens' er aktiv 17-11-2026; "
        "Horsens Folkeblad: 'Selected lukker ved årsskiftet' (hsfo.dk forbyder os i robots.txt) - slet rækken, når "
        "CVR-enheden ophører",
    ('Espresso House', 'Espresso House Lalandia Billund'):
        "Lalandia Billund har TO caféer, og kaedens API har kun den ene (Ellehammers Alle 3, "
        "246 m vaek): lalandia.dk nævner 'Espresso House på Lalandia Plaza' og 'Espresso House "
        "ved Adventure Tower', og smiley har to registreringer paa P 1010767160 (01-10-2026)",
}

# Varslede operatoerskift for ladere (samme anlaeg, ny operatoer): (vores Operatør, vores Navn) -> (ny operatoer,
# grund med dato og belaeg). Melder den nye operatoers henter et NYT anlaeg inden for NAER_M af raekken, tilfoejes det
# IKKE: det er samme lader, og validate.py fanger kun kryds-maerke-dubletter paa identisk koordinat. Det meldes som
# OPERATØRSKIFTE, og raekken flyttes i haanden. Mangler raekken hos den gamle operatoers henter, meldes den som KENDT
# med grunden i stedet for MULIG LUKNING. Fjern posten, naar raekken er flyttet. (D1-undersoegelsen 15-10-2026: uden
# reglen blev Clevers post for Horsens Vest tilfoejet 20 m fra E.ON-raekken, og E.ON-raekken meldt som lukning.)
# 'Powered by E.ON Drive & Clever' er et 50/50-joint venture (Ultra-Fast Charging Venture Scandinavia ApS, CVR
# 40107584, EVSE-praefiks DK*UFC); anlaeggene staar hverken i Clevers feed eller E.ON's liste 15-10-2026.
_JV_GRUND = ("Clever overtager joint venturens seks danske lokationer inden årets udgang og viser dem som Clever "
             "omkring årsskiftet (Clever, via.ritzau.dk 11-08-2026); hverken i Clevers feed eller E.ON's liste "
             "15-10-2026")
OPERATOERSKIFTE = {
    ('E.ON', 'OmtankestationTM Horsens'): ('Clever',
        "Clever overtager i løbet af 2026 EDRI's lynladestation med 14 lynudtag ved afkørsel 56 Horsens Vest "
        "(Clever, via.ritzau.dk 11-08-2026); i E.ON's liste 15-10-2026 med 14 x 300 kW (DK*EFC)"),
    ('Powered by E.ON Drive & Clever', 'Halsskov UFC'): ('Clever', _JV_GRUND),
    ('Powered by E.ON Drive & Clever', 'Kliplev UFC'): ('Clever', _JV_GRUND),
    ('Powered by E.ON Drive & Clever', 'Haverslev UFC'): ('Clever', _JV_GRUND),
    ('Powered by E.ON Drive & Clever', 'Farø UFC'): ('Clever', _JV_GRUND),
}


def anden_operatoer_i_navn(egen, navn, operatoerer):
    """Den foerste operatoer i laget (ud over 'egen'), som laderaekkens navn naevner - ellers None.
    'Farø UFC (Powered by E.ON Drive & Clever)' under Clever naevner E.ON: forkert attribution eller et varslet
    skifte (15-10-2026). Bruges af validate.py som TJEK. 'OK' kun som selvstaendigt ord med versaler."""
    import re as _re
    rest = (navn or '').replace(egen, ' ')
    for o in sorted(operatoerer):
        if o == egen or o in egen or egen in o:      # 'Shell' i 'Shell Recharge'; 'Clever' i joint venturens navn
            continue
        if o == 'OK':
            m = r'(?<![A-Za-zÆØÅæøå])OK(?![A-Za-zÆØÅæøå])'
        elif o == 'E.ON':
            m = r'(?i)E\.ON(?![A-Za-zÆØÅæøå])|(?<![A-Za-zÆØÅæøå])EON(?![A-Za-zÆØÅæøå])'
        else:
            m = r'(?i)(?<![A-Za-zÆØÅæøå])' + _re.escape(o) + r'(?![A-Za-zÆØÅæøå])'
        if _re.search(m, rest):
            return o
    return None


def laderaekker_med_anden_operatoer(rows, mc=0, nc=1):
    """[(raekke, operatoer)] for laderaekker, hvis navn naevner en anden operatoer i laget end sin egen.
    validate.py melder dem som TJEK; her, saa det kan testes (validate.py kalder DAR paa topniveau)."""
    ops = {r[mc] for r in rows}
    return [(r, o) for r in rows for o in [anden_operatoer_i_navn(r[mc], r[nc], ops)] if o]

# 'sport24' blev taget ud 30-09-2026: sport24.dk's CloudFront svarer 403 "Request blocked" paa alt, ogsaa
# robots.txt, og en blokering omgaas ikke. Fra 18-11-2026 er den med igen, nu fra Tjek, som kaeden selv fodrer
# (retail_sources.sport24_tjek; Tjek's 55 Sport 24-butikker = vores 55). retail_sources.sport24() er bevaret.
# 'stella' er taget ud 04-11-2026: Stellas ladere staar ikke laengere paa Q8Truck's roamingkort (0 af
# kortets 421 ladesteder; 13-10-2026 stod de der), og Stella har ingen liste, vi maa hente (stella.dk
# forbyder os i robots.txt). Henteren fejlede ellers hver uge. De 8 Stella-raekker bliver staaende uden
# ugentlig overvaagning; retail_sources.stella() og Stellas KILDEFEJL-post er bevaret.
KAEDER = [(n, getattr(RS, n)) for n in (
    'coop', 'netto', 'seven_eleven', 'rema', 'dagrofa', 'lidl', 'apoteker', 'matas',
    'loevbjerg', 'imerco', 'kopkande', 'bogide', 'synoptik', 'thiele',
    'powerdk', 'toejeksperten', 'jysk', 'ilva', 'ikea', 'stark', 'xlbyg', 'bygma',
    'jemogfix', 'davidsen', 'silvan', 'bauhaus', 'plantorama', 'thansen',
    # Etape 2 (30-09-2026): kaedernes egne lister, hver efterproevet af en skeptiker.
    'normal', 'harald_nyborg', 'foetex', 'bilka', 'profiloptik', 'nytsyn', 'fluegger',
    'fribikeshop', 'maxizoo', 'skoringen',
    # Etape 3 (01-10-2026): tankkaeder; shell_tank kun til rapport (se KUN_RAPPORT).
    'unox', 'circlek_ingo', 'oil', 'shell_tank', 'q8_f24',
    # Etape 3b (01-10-2026): spisesteder; starbucks, kfc og cocks_cows kun til rapport.
    'carlsjr', 'subway', 'halifax', 'gasolinegrill', 'burgerking', 'espressohouse',
    'sunset_boulevard', 'jagger', 'dominos', 'max_burgers', 'fiveguys',
    'starbucks', 'kfc', 'cocks_cows')]
KAEDER += [('lagkagehuset', S.lagkagehuset)]
# Trin 1 mod fuld ugentlig daekning (17-11-2026): Go'on og Lavpris afstemtes hidtil kun af reconcile.py
# (rapport uden tilfoejelse og uden for varslet); nu som de andre tankkaeder.
KAEDER += [('goon', S.goon)]
KAEDER += [(n, getattr(RS, n)) for n in (
    'kvik', 'hth', 'svane', 'nettoline', 'vordingborg', 'designa', 'aubo', 'tvis', 'invita', 'unoform', 'jke',
    'multiform', 'oles_olie', 'billigblomst',
    'only', 'veromoda', 'jackjones', 'onlyandsons', 'pieces', 'vila', 'nameit', 'selected')]
# Trin 2 (17-11-2026): Søstrene Grene, Land & Fritid, Skechers, Elgiganten og Intersport. McDonald's, Louis Nielsen,
# H&M og Joe & The Juice spaerrer for os (se blokken 'TRIN 2' i retail_sources.py).
KAEDER += [(n, getattr(RS, n)) for n in ('sostrenegrene', 'landogfritid', 'skechers', 'elgiganten', 'intersport')]
# Trin 2b (18-11-2026): Flying Tiger, SENG, Biltema og Sports World. Ecco og Deichmann spaerrer for os (se blokken
# 'TRIN 2B' i retail_sources.py).
KAEDER += [(n, getattr(RS, n)) for n in ('flyingtiger', 'seng', 'biltema', 'sportsworld')]
# Trin 3 (18-11-2026): bilmaerkernes forhandlerlister - KUN RAPPORT (brugerens valg 18-11-2026). En forhandler staar
# hos os under sin gruppe, sit eget navn eller maerket (maerkereglen: Škodas 42 salgssteder staar under 12 navne, kun 7
# under 'Škoda'), saa en automatisk tilfoejelse under maerkets navn ville give raekker under forkert navn og dubletter.
# Listerne holdes i stedet op mod ALLE bilraekker i pladskraevende paa afstand (_bil_tjek): et salgssted uden bilraekke
# inden for NAER_M meldes som NY FORHANDLER, og en raekke under maerkets EGET navn (listen her) uden maerkets salgssted
# inden for NAER_M som MULIG LUKNING. Intet skrives. Henterne staar ikke i EJER: de ejer ingen raekker i den forstand,
# at de maa tilfoeje dem (Dacia, Land Rover og Polestar har ingen raekker under eget navn).
BIL_KAEDER = {'bil_skoda': ['Škoda'], 'bil_cupra': ['Cupra', 'Cupra SEAT'], 'bil_seat': ['Seat'],
              'bil_suzuki': ['Suzuki'], 'bil_renault': ['Renault'], 'bil_dacia': [], 'bil_ford': ['Ford'],
              'bil_hyundai': ['Hyundai'], 'bil_toyota': ['Toyota'], 'bil_subaru': ['Subaru'], 'bil_isuzu': ['Isuzu'],
              'bil_landrover': [], 'bil_polestar': []}
KAEDER += [(n, getattr(RS, n)) for n in BIL_KAEDER]
# Trin 4b (18-11-2026): Sport 24 og Sport 24 Outlet fra Tjek (se ovenfor ved den parkerede 'sport24').
KAEDER += [('sport24', RS.sport24_tjek)]
BIL_FIL = 'pladskraevende_dk.csv'
# Raekker i pladskraevende, der ikke er bilforhandlere: kaederne med egen henter (byggemarkeder, koekken, Plantorama;
# EJER) og navne, der siger havecenter, planteskole, baad eller camping. Ellers kunne et nyt salgssted 'daekkes' af
# et byggemarked paa naboadressen og aldrig blive meldt.
IKKE_BIL_NAVN = re.compile(r'(?i)plante|havecent|have\s*center|\bhave\b|haven\b|gartner|blomst|staude|grønne hjem'
                           r'|garden|gardn|plantul|væksthus|frøbutik|muldgaard|krukke|gårdbutik|haveservice|anlæg'
                           r'|hostahave|de gamles hjem|granite|esbjerg sand|maritime'
                           r'|marine|båd|baad|camping|camper|caravan|campingvogn|trailer')
# Salgssteder i maerkernes lister, som bevidst ikke staar paa kortet: (henter, kildens navn) -> grund med dato og belaeg.
BIL_KENDT = {
    ('bil_isuzu', 'Benny Djarlo Automobiler A/S'):
        "Isuzus tekst 'Niverød Erhverspark 2' er en stavefejl for Niverød Erhvervspark 2 (DAR), og naalen staar 10 km "
        "vaek; forhandleren staar hos os paa Niverød Erhvervspark 2 under Benny Djarlo Automobiler (18-11-2026)",
}
# Laderne (etape 3c, fra 13-10-2026). Tesla erstattes fortsat af refresh_data.py.
KAEDER += [('clever', S.clever), ('ionity', S.ionity), ('ok_chargers', S.ok_chargers)]
# Etape 3c (13-10-2026): operatoerernes egne lister, efterproevet af skeptikere.
KAEDER += [('eon', RS.eon), ('circlek_ladere', RS.circlek_ladere)]
KAEDER += [(n, getattr(RS, n)) for n in (
    'norlys_lastbil', 'q8_ladere', 'spirii', 'edf', 'allego', 'eviny', 'fastned',
    'powergo', 'ampgo', 'unox_lader', 'shell_recharge', 'norlys_bil', 'ewii')]
LADE_KAEDER = {'clever', 'ionity', 'ok_chargers', 'eon', 'circlek_ladere',
               'norlys_lastbil', 'q8_ladere', 'spirii', 'edf', 'allego', 'eviny',
               'fastned', 'powergo', 'ampgo', 'unox_lader', 'shell_recharge', 'norlys_bil', 'ewii'}
# Hentere, der kun leverer den ENE halvdel (bil eller lastbil): for dem kan BIL/LASTBIL-vagten ikke
# se, om kilden 'stadig har den anden halvdel dér', saa den springes over. Norlys' lastbilstationer
# ligger ofte 74-106 m fra en Norlys-bilpark (Korsør, Aarup, Køge); uden undtagelsen blev en ny
# lastbilstation meldt som et skifte med raadet 'ret Lastbil i haanden' (review 14-10-2026).
EN_HALVDEL = {'norlys_lastbil': 'lastbil', 'q8_ladere': 'bil', 'norlys_bil': 'bil'}   # henter -> den halvdel, den leverer
# (henter, maerke, halvdel), som henteren med vilje IKKE leverer, selv om vi har raekker i den halvdel;
# uden en post her melder main() HALVDEL MANGLER. Hver post skal have en grund med dato.
HALVDEL_IKKE_I_KILDEN = {}
# Hentere, hvis NYE anlaeg kun kan komme med via en haandtabel i retail_sources (kilden har ikke det,
# der skal til): de tilfoejer ikke selv nye anlaeg, kun dem i tabellen. Bruges af readme_tal.py.
TABEL_HENTERE = {'unox_lader': 'nye anlaeg kraever en post i UNOX_LADER (finderen har ingen effekt)'}
FILER = ('dagligvarer_dk.csv', 'udvalgsvarer_dk.csv', 'pladskraevende_dk.csv', 'tankstationer_dk.csv',
         'fastfood_kaeder_dk.csv', 'superladere_dk.csv')
# Tankfilen har en 8. kolonne, Lastbil ('ja' = rent lastbilanlaeg, eget kortlag). Bil- og
# lastbilanlaeg af samme maerke matches HVER FOR SIG: Uno-X Truck Frederiksvaerk staar 4 m
# fra Uno-X-bilstationen, og uden adskillelse kunne den ene 'daekke' den anden (01-10-2026).
TANK = 'tankstationer_dk.csv'
LASTBIL = '|lastbil'
# Ladefilen har kW, stik og antal FOER koordinaterne (lat/lon i kolonne 8/9, Lastbil i 10), og
# flere maerker findes baade som tankstation og som lader (Circle K, OK, Uno-X, Q8). Ladernes
# noegler faar derfor et eget suffiks, saa tank- og laderaekker af samme maerke aldrig blandes.
LADE = 'superladere_dk.csv'
LADEKEY = '|lade'
KOL = {LADE: (8, 9), }      # (lat, lon) pr. fil; standard (5, 6)
# Kaeder hvis nye anlaeg kun RAPPORTERES: Shells egne pins var forkerte for 6 af de 24
# anlaeg, Shell tilfoejede i 2025-26, saa en automatisk tilfoejelse ville arve dem.
KUN_RAPPORT = {'shell_tank',
               # Spisesteder (01-10-2026): Starbucks' pins staar forkert for 3 af 17 (Fisketorvet
               # 3,4 km), og adresseteksten er ASCII og ofte forkert; KFC's kilde er en
               # kontaktformular uden aabningsstatus; Cocks & Cows' gitter er ikke vedligeholdt
               # og har ingen koordinater.
               'starbucks', 'kfc', 'cocks_cows',
               # Circle K's ladere: ingen kW pr. udtag i kilden (kw=0 stopper ogsaa tilfoejelse).
               'circlek_ladere',
               # Ladere (13-10-2026): Norlys' lastbilstationer er aflaest af videoer (et nyt
               # video-id stopper henteren); Spirii og EDF kommer fra et roamingkort, der ikke er
               # komplet og kapper effekten; Shell Recharge arver Shells pins (se ovenfor).
               'norlys_lastbil', 'spirii', 'edf', 'shell_recharge',
               # PowerGo's 'Ladepunkter' kan taelle CHAdeMO med under CCS og skiller ikke 150 fra
               # 400 kW (Lillebaelt Syd: 21 for 14) - antallet er et loft, ikke et bevis (review 13-10-2026).
               'powergo',
               # Trin 1 (17-11-2026): roamingkortet er ikke operatoerens egen liste og har ogsaa firma-, sygehus- og
               # taxiudtag (Norlys Aalborg Lufthavn), saa nye anlaeg meldes kun.
               'norlys_bil', 'ewii'}


def _rk(fn, r):
    """Matchnoegle for vores egen raekke: maerket (+ LADEKEY i ladefilen), + LASTBIL for
    lastbilanlaeg i tank- og ladefilen."""
    if fn == LADE:
        return r[0] + LADEKEY + (LASTBIL if len(r) > 10 and r[10] == 'ja' else '')
    return r[0] + (LASTBIL if fn == TANK and len(r) > 7 and r[7] == 'ja' else '')


def _kk(x, lade=False):
    """Matchnoegle for en kildepost: maerket (+ LADEKEY for laderhentere), + LASTBIL naar
    henteren siger lastbil='ja'."""
    return ((x.get('brand') or '') + (LADEKEY if lade else '')
            + (LASTBIL if x.get('lastbil') == 'ja' else ''))


def _basis(k):
    """'Norlys|lade|lastbil' -> 'Norlys'."""
    return k.split(LADEKEY)[0].split(LASTBIL)[0]


def _ll(fn):
    return KOL.get(fn, (5, 6))


def hav(a, b, c, d):
    R = 6371000.0; r = math.pi / 180
    x = (c - a) * r; y = (d - b) * r
    return 2 * R * math.asin(math.sqrt(math.sin(x / 2) ** 2 +
                                       math.cos(a * r) * math.cos(c * r) * math.sin(y / 2) ** 2))


def _laes(fn):
    with open(os.path.join(OUT, fn), encoding='utf-8-sig') as f:
        r = list(csv.reader(f))
    return r[0], r[1:]


def _nk(s):
    import re as _re
    s = _re.sub(r'[^a-z0-9æøå ]', ' ', (s or '').lower())
    return ' '.join(s.split())


def _navn_ens(a, b):
    """Samme butik? Sammenlign uden versaler, tegn og kaedenavn."""
    import re as _re
    def k(s):
        s = _re.sub(r'[^a-z0-9æøå ]', ' ', (s or '').lower())
        return ' '.join(s.split())
    ka, kb = k(a), k(b)
    # KUN eksakt lighed. Delstreng-match parrede "THIELE Aalborg" med "THIELE Aalborg
    # Storcenter" — og dermed de to butikker OMVENDT, 5,7 km fra hinanden. Samme med
    # Bygma Esbjerg/Esbjerg N og jem & fix Esbjerg/Esbjerg V. En loes matcher rammer
    # naboen, ikke butikken.
    return bool(ka) and ka == kb


def _vores_koord(r, fn=None):
    """Vores EGEN raekke -> (lat, lon) eller None. float() paa en tom streng rejste
    ValueError midt i koerslen, saa alle fund fra de kaeder der allerede var koert
    igennem gik tabt, og den committede rapport blev et traceback."""
    la, lo = _ll(fn)
    try:
        return (float(r[la]), float(r[lo]))
    except (TypeError, ValueError, IndexError):
        return None


def _koord(x):
    try:
        la, lo = float(x['lat']), float(x['lon'])
    except (TypeError, ValueError, KeyError):
        return None
    return (la, lo) if DK[0] < la < DK[1] and DK[2] < lo < DK[3] else None


def _er_bilraekke(r):
    """En raekke i pladskraevende, der kan vaere en bilforhandler (se IKKE_BIL_NAVN)."""
    if r[0] in {m for ms in EJER.values() for m in ms} or r[0] == 'Havecenter':
        return False
    return not IKKE_BIL_NAVN.search(f'{r[0]} {r[1]}')


def _adr_noegle(gade, postnr):
    """Gade + postnr -> sammenligningsnoegle: 'Husby Allé 7' = 'Husby Alle 7', 'Gl. Køge Landevej 248' = 'Gammel Køge
    Landevej 248'. Husnummer og bogstav skal vaere ens."""
    s = (gade or '').lower().replace('allé', 'alle')
    s = re.sub(r'\bgl\.?\s', 'gammel ', s)
    s = re.sub(r'[^0-9a-zæøåäöü]', '', s)
    return (s, str(postnr or '').strip()) if s and postnr else None


# Sporing for KENDT UBRUGT: noeglerne i KENDT_UDEN_KILDE, der blev brugt, og de maerker, hvis raekker blev holdt op
# mod kilden i denne koersel. Nulstilles i main().
KENDT_RAMT, KENDT_SAMMENLIGNET, KENDT_HENTER = set(), {}, {}
# KENDT_SAMMENLIGNET: maerke -> den foerste henter, der sammenlignede; KENDT_HENTER: (maerke, Navn) -> henteren, der
# sammenlignede netop den raekke i hovedloekken (proevekoerslen 01-12-2026 navngav lastbilhenteren ved en Norlys-
# bilraekke). Bilmaerkerne har hver én henter (BIL_KAEDER), saa der er maerket nok.


def _bil_tjek(navn, raa, plads):
    """Et bilmaerkes liste (KUN RAPPORT) holdt op mod bilraekkerne i pladskraevende. raa: kildens poster med koordinat
    og 'salg'; plads: raekkerne i BIL_FIL. -> (linjer, nye forhandlere, mulige lukninger).

    Samme adresse er samme forhandler, uanset afstanden mellem naalene: maerkernes egne naale staar ofte forkert (18-11-2026:
    Škoda Slagelse og Esbjerg 157 m, Holstebro 285 m, Next Mobility Sønderborg 429 m, Isuzus Birkedam 2 i Kolding
    1,4 km), mens vores naal er DAR-punktet for adressen. Vores naale holdes op mod DAR af validate.py."""
    la_i, lo_i = _ll(BIL_FIL)
    bil = [r for r in plads if _er_bilraekke(r) and _vores_koord(r, BIL_FIL)]
    salg = [x for x in raa if x.get('salg')]
    vore_adr = {_adr_noegle(r[2].split(',')[0], r[3]) for r in bil} - {None}
    salg_adr = {_adr_noegle(x.get('street'), x.get('postnr')) for x in salg} - {None}
    linjer, n_ny, n_luk = [], 0, 0
    for x in salg:
        naer = min(((hav(*_koord(x), float(r[la_i]), float(r[lo_i])), r) for r in bil), key=lambda t: t[0],
                   default=None)
        if naer and naer[0] < NAER_M or _adr_noegle(x.get('street'), x.get('postnr')) in vore_adr:
            continue
        grund = BIL_KENDT.get((navn, x.get('name')))
        if grund:
            linjer.append(f'  {navn:16} KENDT           {x.get("brand")}: {(x.get("name") or "")[:30]} — {grund}'[:220])
            continue
        hint = f' (nærmeste: {naer[1][0]} | {naer[1][1][:28]}, {round(naer[0])} m)' if naer and naer[0] < 1000 else ''
        linjer.append(f'  {navn:16} NY FORHANDLER   {x.get("brand")}: {(x.get("name") or "")[:30]} · '
                      f'{x.get("street", "")[:28]}, {x.get("postnr", "")} {x.get("by", "")[:16]} — ingen '
                      f'bilforhandler hos os inden for {NAER_M} m{hint}; tilføjes IKKE automatisk (mærkereglen)'[:260])
        n_ny += 1
    for m in BIL_KAEDER.get(navn, ()):
        KENDT_SAMMENLIGNET.setdefault(m, navn)
    for r in bil:
        if r[0] not in BIL_KAEDER.get(navn, ()):
            continue
        p = (float(r[la_i]), float(r[lo_i]))
        if any(hav(*p, *_koord(x)) < NAER_M for x in salg) or _adr_noegle(r[2].split(',')[0], r[3]) in salg_adr:
            continue
        if (r[0], r[1]) in KENDT_UDEN_KILDE:
            KENDT_RAMT.add((r[0], r[1]))
            linjer.append(f'  {navn:16} KENDT           {r[0]}: {r[1][:30]} — {KENDT_UDEN_KILDE[(r[0], r[1])]}'[:220])
            continue
        # Har listen et rent vaerksted dér, findes forretningen (maerket siger det selv), men den er ikke
        # maerkeforhandler. Brugerens valg 18-11-2026: maerkets egen liste afgoer maerket (Bilbasens 'Mærkeforhandler
        # af' var aeldre for fem Ford- og Suzuki-raekker), saa raekken skal under forretningens eget navn, naar CVR har
        # forretningen. Det er en maerke-sag, ikke en lukning, og taelles ikke som MULIG LUKNING.
        vaerksted = any(hav(*p, *_koord(x)) < NAER_M or _adr_noegle(x.get('street'), x.get('postnr')) ==
                        _adr_noegle(r[2].split(',')[0], r[3]) for x in raa if not x.get('salg'))
        if vaerksted:
            linjer.append(f'  {navn:16} KUN VÆRKSTED    {r[0]}: {r[1][:30]} · {r[2][:40]} — mærkets liste har kun et '
                          f'værksted dér; flyt rækken til forretningens eget navn (mærkets liste afgør mærket), når '
                          f'CVR har forretningen; RETTES IKKE automatisk')
            continue
        linjer.append(f'  {navn:16} MULIG LUKNING   {r[0]}: {r[1][:30]} · {r[2][:40]} — mærkets liste har intet '
                      f'salgssted inden for {NAER_M} m; SLETTES IKKE automatisk')
        n_luk += 1
    return linjer, n_ny, n_luk


# Ugens fund som data (18-11-2026) til ugentlig_gennemgang.py, som slaar dem op i CVR. Rapporten klipper navn og
# adresse (30/40 tegn), saa den kan ikke laeses tilbage. Kun med --fund FIL (workflowet); proevekoersler skriver intet.
def _fund_post(henter, fn, r):
    la_i, lo_i = _ll(fn)
    try:
        lat, lon = float(r[la_i]), float(r[lo_i])
    except (ValueError, IndexError):
        lat = lon = None
    return {'henter': henter, 'fil': fn, 'maerke': r[0], 'navn': r[1], 'adresse': r[2], 'postnr': r[3],
            'lat': lat, 'lon': lon}


def _skriv_fund(sti, apply, luk, nye, fejlede):
    with open(sti, 'w', encoding='utf-8') as f:
        json.dump({'koersel': time.strftime('%Y-%m-%d %H:%M'), 'apply': bool(apply), 'mulige_lukninger': luk,
                   'nye': nye, 'fejlede_hentere': sorted(fejlede)}, f, ensure_ascii=False, indent=1)


# Genforsoeg (01-12-2026): af 24 henterfejl i de ti koersler 30-09 til 30-11-2026 var fire forbigaaende (PowerGo to
# gange, AmpGo og OIL!): kilden svarede igen dagen efter, men ugen stod roed, og kaedens raekker blev ikke holdt op mod
# den. En henter, der fejler i selve hentningen (HENTER FEJLEDE, ROBOTS-STOP, TOMT SVAR), proeves derfor én gang til,
# naar alle hentere er koert, og tidligst GENFORSOEG_PAUSE_S efter fejlen. Saa er en robots.txt med et forbigaaende
# udfald ogsaa udloebet i retail_sources' cache (ROBOTS_GENFORSOEG). Stoppede robots.txt et kald af en grund, der
# gaelder hele koerslen (et laest forbud, 401/403, Crawl-delay-budgettet), proeves henteren ikke igen: den ville hente
# de samme sider endnu en gang og blive stoppet igen (_proev_igen).
# Genforsoegene begynder kun, hvis hentningen sluttede foer GENFORSOEG_FRIST_S efter koerslens start (pausen afkortes
# til fristen), og intet genforsoeg starter efter fristen + GENFORSOEG_SLAK_S. Trinnet i workflowet tog 21,7 og 22,6
# min 23-11 og 30-11-2026 med 122 kilder; dets loft skal ligge mindst 15 min over fristen + slakken (testet).
GENFORSOEG_PAUSE_S = RS.ROBOTS_GENFORSOEG + 15
GENFORSOEG_FRIST_S = 30 * 60
GENFORSOEG_SLAK_S = 5 * 60


def _hent_en(hent):
    """Ét kald til en henter -> dict med svaret ('raa') eller fejlteksten ('fejl') og det, kaldet efterlod i
    retail_sources: robots-stop, omdirigeringer og KILDEFEJL-sporingen. Hver henters spor gemmes for sig, fordi
    sammenligningen foerst koerer, naar alle hentere (og genforsoegene) er faerdige."""
    stop_foer, omd_foer = len(RS.ROBOTS_STOP), len(RS.OMDIRIGERING_STOP)
    RS.KILDEFEJL_KALDT.clear(); RS.KILDEFEJL_RAMT.clear(); RS.KILDEFEJL_TVETYDIG.clear()
    kald = {'raa': None, 'fejl': None, 'hent': hent, 'forsoeg': 1, 'foerste': None, 'sprunget': False}
    try:
        kald['raa'] = hent()
    except Exception as e:
        kald['fejl'] = f'{type(e).__name__}: {e}'
    stop = RS.ROBOTS_STOP[stop_foer:]
    kald.update(stop=stop, stop_forbigaaende=[RS.robots_forbigaaende(u) for u, _ in stop],
                omd=RS.OMDIRIGERING_STOP[omd_foer:],
                kf_kaldt=set(RS.KILDEFEJL_KALDT), kf_ramt=set(RS.KILDEFEJL_RAMT),
                kf_tvetydig=set(RS.KILDEFEJL_TVETYDIG), slut=time.monotonic())
    return kald


def _hentfejl(kald):
    """Fejlede selve hentningen? -> (status, kort tekst) eller None. Samme raekkefoelge som rapporten."""
    if kald['fejl'] is not None:
        return 'HENTER FEJLEDE', kald['fejl']
    if kald['stop']:
        return 'ROBOTS-STOP', f"{len(kald['stop'])} kald stoppet ({kald['stop'][0][0]})"
    return None if kald['raa'] else ('TOMT SVAR', '0 poster')


def _proev_igen(kald):
    """Et genforsoeg ved HENTER FEJLEDE, ROBOTS-STOP og TOMT SVAR - men ikke, hvis robots.txt stoppede et kald af en
    grund, der ogsaa gaelder om fem minutter (se retail_sources.robots_forbigaaende)."""
    return bool(_hentfejl(kald)) and all(kald['stop_forbigaaende'])


def _hent_alle(kaeder, start):
    """Alle hentere i KAEDER's raekkefoelge og de fejlede én gang til (se GENFORSOEG_PAUSE_S). -> [(navn, kald)]; et
    genforsoegt kald har forsoeg=2 og 'foerste' = det foerste forsoegs fejl, og 'sprunget' er sat, hvis fristen
    forhindrede genforsoeget."""
    hentet = [(navn, _hent_en(hent)) for navn, hent in kaeder]
    igen = [i for i, (_, kald) in enumerate(hentet) if _proev_igen(kald)]
    if not igen:
        return hentet
    frist = start + GENFORSOEG_FRIST_S
    nu = time.monotonic()
    if nu > frist:
        for i in igen:
            hentet[i][1]['sprunget'] = True
        return hentet
    vent = min(max(hentet[i][1]['slut'] for i in igen) + GENFORSOEG_PAUSE_S, frist) - nu
    if vent > 0:
        time.sleep(vent)
    for i in igen:
        navn, kald = hentet[i]
        if time.monotonic() > frist + GENFORSOEG_SLAK_S:
            kald['sprunget'] = True
            continue
        ny = _hent_en(kald['hent'])
        status, tekst = _hentfejl(kald)
        ny.update(forsoeg=2, foerste=f'{status}: {tekst}')
        hentet[i] = (navn, ny)
    return hentet


# FEJLER IGEN (01-12-2026): Q8's ladere fejlede fire uger i traek (26-10 til 16-11-2026), og hver uges roede linje saa
# ud som den forriges. HENTER_HISTORIK husker, siden hvornaar hver henter har fejlet uafbrudt; fra anden uge faar den
# en FEJLER IGEN-linje, som varslet i workflowet viser foerst. Filen skrives kun med --apply (den ugentlige koersel,
# som committer den); proevekoersler laeser den kun. En henter, der virker i en koersel, er ude af filen og starter
# forfra; en uge uden faerdig koersel (op til HISTORIK_HUL_DAGE mellem to) bryder ikke raekken.
HENTER_HISTORIK = 'henter_fejl_historik.json'
HISTORIK_HUL_DAGE = 15


def _idag():
    return datetime.date.today()


def _ny_henter_historik(historik, fejlede, idag):
    """-> {henter: {'foerst': iso-dato, 'sidst': iso-dato}} for hentere, der fejler i dag."""
    ny = {}
    for n in sorted(fejlede):
        h = historik.get(n) if isinstance(historik.get(n), dict) else None
        try:
            fortsat = h is not None and 0 <= (idag - datetime.date.fromisoformat(h['sidst'])).days <= HISTORIK_HUL_DAGE
            foerst = datetime.date.fromisoformat(h['foerst']) if fortsat else idag
        except (KeyError, TypeError, ValueError):
            foerst = idag
        ny[n] = {'foerst': min(foerst, idag).isoformat(), 'sidst': idag.isoformat()}
    return ny


def main(apply=False, fund_fil=None):
    dawa.tag_dar_laas('refresh_retail.py')      # én DAR-tung koersel ad gangen (se dawa)
    filer = {fn: _laes(fn) for fn in FILER}
    hvor, egne = {}, collections.defaultdict(list)
    for fn, (_, body) in filer.items():
        for r in body:
            hvor[_rk(fn, r)] = fn
            egne[_rk(fn, r)].append(r)

    nye = collections.defaultdict(list)
    linjer, n_ny, n_luk, n_afvig, n_fejl = [], 0, 0, 0, 0
    n_bil = 0                             # nye bilforhandlere (BIL_KAEDER: kun rapport)
    fund_luk, fund_ny = [], []            # ugens fund som data (--fund; se _fund_post)
    # OPERATØRSKIFTE: raadet skrives foerst efter loekken, naar det vides, om den gamle operatoers kilde har mistet
    # anlaegget i samme koersel (review 16-10-2026: 'flyt i haanden', mens E.ON's liste stadig havde Horsens Vest,
    # gav ugen efter E.ON's post som NY BUTIK oven i den flyttede raekke).
    skift_linjer, mistet = [], set()
    fejlede = set()                       # hentere med mindst én fejl (n_fejl taeller linjerne)
    kf_kaldt, kf_ramt = {}, set()         # KILDEFEJL: maerke -> hentere, der anvendte posterne; noegler, der ramte
    kf_tvetydig = {}                      # KILDEFEJL-noegle -> henteren, hvor den ramte poster langt fra hinanden
    KENDT_RAMT.clear(); KENDT_SAMMENLIGNET.clear(); KENDT_HENTER.clear()

    start = time.monotonic()
    hentet = _hent_alle(KAEDER, start)
    t_hentet = time.monotonic()
    n_igen = sum(1 for _, kald in hentet if kald['forsoeg'] == 2)
    for navn, kald in hentet:
        raa = kald['raa']
        # Foran fejlteksten: om fejlen ogsaa kom ved genforsoeget, eller om fristen sprang det over.
        forsoeg = '(2 forsøg) ' if kald['forsoeg'] == 2 else '(intet genforsøg: tidsfristen) ' if kald['sprunget'] else ''
        if kald['forsoeg'] == 2 and not _hentfejl(kald):
            linjer.append(f'  {navn:16} HENTET IGEN     første forsøg: {kald["foerste"]}; genforsøget gav {len(raa)} '
                          f'poster, som sammenlignes som normalt'[:250])
        if kald['fejl'] is not None:
            linjer.append(f'  {navn:16} HENTER FEJLEDE  {forsoeg}{kald["fejl"]}'[:250]); n_fejl += 1
            fejlede.add(navn); continue
        # Stoppede robots.txt (eller Crawl-delay-budgettet) et kald undervejs, kan svaret mangle sider -
        # ogsaa naar henteren selv slugte fejlen. Saa bruges det ikke; ellers blev de sider til falske
        # lukninger (review 14-10-2026).
        omd = kald['omd']
        if omd:
            # Antal SIDER: en side, der er vaek, proeves igen og staar saa to gange i listen (testene 14-10-2026).
            linjer.append(f'  {navn:16} OMDIRIGERING    {len({u for u, _ in omd})} side(r) flytter til en sti, robots.txt forbyder '
                          f'(fx {omd[0][0]}) — fulgt ikke; siderne regnes som væk'[:250])
        stop = kald['stop']
        if stop:
            linjer.append(f'  {navn:16} ROBOTS-STOP     {forsoeg}{len(stop)} kald stoppet (fx {stop[0][0]}: {stop[0][1]}) '
                          f'— henterens svar bruges ikke'[:250]); n_fejl += 1
            fejlede.add(navn); continue
        # Et TOMT svar er ikke "kaeden har lukket alle butikker" — det er en henter
        # der er holdt op med at virke (side lagt om, regex matcher ikke, WAF svarer
        # 200 med en tom shell). Uden dette skrev koerslen "(ingen aendringer)" og
        # exit 0, mens hele maerket stod uden for overvaagning.
        if not raa:
            linjer.append(f'  {navn:16} TOMT SVAR       {forsoeg}kilden svarede med 0 poster — '
                          f'behandles som en fejl, ikke som 0 butikker'); n_fejl += 1
            fejlede.add(navn); continue
        # KILDEFEJL-sporingen samles over hele koerslen og meldes efter loekken (KILDEFEJL UBRUGT). En henter, der fejlede
        # ovenfor, er hoppet ud; en, der foerst fejler herunder (FORKERT HALVDEL, MÆRKE MANGLER, HALVDEL MANGLER), er
        # talt med, men dens maerker holdes ude af 'usikre' efter loekken.
        for b in sorted(kald['kf_kaldt']):
            kf_kaldt.setdefault(b, []).append(navn)
        kf_ramt |= kald['kf_ramt']
        for k in sorted(kald['kf_tvetydig']):
            kf_tvetydig.setdefault(k, navn)
        ukoord = [x for x in raa if _koord(x) is None]
        raa = [x for x in raa if _koord(x)]
        if navn in BIL_KAEDER:
            if ukoord:
                linjer.append(f'  {navn:16} INFO            {len(ukoord)} kildepost(er) uden brugbar dansk koordinat '
                              f'— ikke vurderet')
            bl, ny, luk = _bil_tjek(navn, raa, filer[BIL_FIL][1])
            linjer += bl; n_bil += ny; n_luk += luk
            continue
        # Fjern kildens EGNE dubletter ét sted for alle kaeder. toejeksperten.dk
        # lister "Toejeksperten Ballerup" to gange med identisk navn, gade OG
        # koordinat; saa faldt navnematchningen bort (navnet er ikke entydigt) og
        # naerhedsmatchningen parrede kun den foerste — den anden blev meldt som
        # NY BUTIK og skrevet ind som en byte-identisk dublet. Én hard error i
        # validate.py. En kildedublet er altid en kildedublet, saa den hoerer her.
        udeladt = [x for x in raa
                   if (x.get('brand'), ' '.join((x.get('street') or '').lower().split())) in UDELADT
                   or (x.get('brand'), (x.get('name') or '').strip()) in UDELADT_NAVN]
        if udeladt:
            raa = [x for x in raa if x not in udeladt]
            for x in udeladt:
                grund = (UDELADT.get((x.get('brand'), ' '.join((x.get('street') or '').lower().split())))
                         or UDELADT_NAVN[(x.get('brand'), (x.get('name') or '').strip())])
                linjer.append(f'  {navn:16} UDELADT         {x.get("brand")}: '
                              f'{x.get("street","")[:30]} — {grund}')
        foer = len(raa)
        raa = RS._naer_uniq(raa)
        if len(raa) < foer:
            linjer.append(f'  {navn:16} KILDEDUBLET     {foer - len(raa)} post(er) fra kilden '
                          f'var dubletter (samme navn og koordinat) — udeladt')
        # Én linje pr. KAEDE, ikke pr. maerke: coop viste de samme 10 poster fire
        # gange, saa laeseren talte 40. Og den forsvandt helt, hvis kaedens maerker
        # alle blev afvist — for den laa inde i maerkeloekken.
        if ukoord:
            linjer.append(f'  {navn:16} INFO            {len(ukoord)} kildepost(er) uden '
                          f'brugbar dansk koordinat — ikke vurderet (kan blive til '
                          f'falske lukninger)')
        # En henter i EN_HALVDEL leverer kun sin egen halvdel, og BIL/LASTBIL-vagten springes over for den.
        # En post fra den anden halvdel er derfor en fejl i henteren, ikke et anlaeg (testene 14-10-2026).
        if navn in EN_HALVDEL:
            forkert = [x for x in raa if ('lastbil' if x.get('lastbil') == 'ja' else 'bil') != EN_HALVDEL[navn]]
            if forkert:
                linjer.append(f'  {navn:16} FORKERT HALVDEL {len(forkert)} post(er) er ikke {EN_HALVDEL[navn]} '
                              f'(fx {(forkert[0].get("name") or "")[:30]}) — udeladt; ret henteren')
                n_fejl += 1
                fejlede.add(navn)
                raa = [x for x in raa if x not in forkert]
        pr = collections.defaultdict(list)
        for x in raa:
            pr[_kk(x, navn in LADE_KAEDER)].append(x)
        # Maerker denne henter ER ansvarlig for, men som slet ikke optraeder i svaret.
        # 'pr' bygges af kildesvaret, saa uden dette blev de aldrig kigget paa: fjernes
        # Brugsen fra coop-svaret, meldte koerslen "0 mulige lukninger" og exit 0,
        # mens 265 butikker stod uden for overvaagning.
        lk = LADEKEY if navn in LADE_KAEDER else ''
        til_stede = {_basis(k) for k in pr}
        for maerke in EJER.get(navn, []):
            vi_har = len(egne.get(maerke + lk, [])) + len(egne.get(maerke + lk + LASTBIL, []))
            if maerke not in til_stede and vi_har:
                linjer.append(f'  {navn:16} MÆRKE MANGLER   {maerke}: kilden nævner det slet ikke, '
                              f'men vi har {vi_har} rækker — behandles som en fejl')
                n_fejl += 1
                fejlede.add(navn)
                continue
            # Samme fejl paa halvdel-niveau (fundet af testene 14-10-2026): giver en henter, der plejer at
            # levere baade bil- og lastbilanlaeg, pludselig kun den ene halvdel, blev den andens raekker
            # aldrig sammenlignet - og rapporten sagde intet (Uno-X har 81 lastbilanlaeg i tankfilen).
            for lb, h in (('', 'bil'), (LASTBIL, 'lastbil')):
                if navn in EN_HALVDEL and EN_HALVDEL[navn] != h:
                    continue
                n_vore = len(egne.get(maerke + lk + lb, []))
                if n_vore and maerke in til_stede and not pr.get(maerke + lk + lb) \
                        and (navn, maerke, h) not in HALVDEL_IKKE_I_KILDEN:
                    linjer.append(f'  {navn:16} HALVDEL MANGLER {maerke} ({h}): kilden har ingen {h}-poster, '
                                  f'men vi har {n_vore} rækker — behandles som en fejl')
                    n_fejl += 1
                    fejlede.add(navn)
        for maerke, xs in pr.items():
            # En kaedes FOERSTE lastbilanlaeg: maerket kendes fra tankfilen, men vi har
            # endnu ingen lastbilraekker for det.
            if maerke not in hvor and maerke.endswith(LASTBIL) and hvor.get(maerke[:-len(LASTBIL)]) in (TANK, LADE):
                hvor[maerke] = hvor[maerke[:-len(LASTBIL)]]
            if maerke not in hvor:
                linjer.append(f'  {navn:16} UKENDT MÆRKE    {maerke!r} findes ikke i nogen CSV — '
                              f'kategorien er en planlovsafgørelse, ikke en teknisk'); continue
            fn = hvor[maerke]
            la_i, lo_i = _ll(fn)
            vore = [r for r in egne[maerke] if _vores_koord(r, fn)]
            if len(vore) < len(egne[maerke]):
                linjer.append(f'  {navn:16} UBRUGELIG RÆKKE {maerke}: '
                              f'{len(egne[maerke]) - len(vore)} af vores egne rækker har ingen '
                              f'brugbar koordinat og kan ikke sammenlignes')
            # Match FOERST paa navn, saa paa naerhed. Naerhed alene duer ikke: har vi
            # flyttet en raekke mere end NAER_M for at rette den (16-09-2026 blev 10
            # Dagrofa- og Matas-koordinater flyttet 1-10 km), ser kildens gamle punkt
            # ud som en ny butik og vores rettede som en lukning. Med navnematchning
            # bliver det i stedet en KOORDINAT-AFVIGELSE, som er det den er.
            # Navnematch duer KUN naar navnet er entydigt paa begge sider. Alle
            # Matas-raekker hedder bare "Matas", saa eksakt match parrede tilfaeldige
            # butikker — "Soendergade 6, Frederikshavn" med "Raadhuscentret 37",
            # 255 km fra hinanden. Er navnet ikke entydigt, afgoer naerheden.
            _t_k = collections.Counter(_nk(x.get('name')) for x in xs)
            _t_v = collections.Counter(_nk(r[1]) for r in vore)
            entydig = {n for n in _t_k if _t_k[n] == 1 and _t_v.get(n) == 1}
            brugt_vore, brugt_kilde, afvig, parret = set(), set(), [], []
            for i, x in enumerate(xs):
                if _nk(x.get('name')) not in entydig:
                    continue
                for j, r in enumerate(vore):
                    if j in brugt_vore or not _navn_ens(x.get('name'), r[1]):
                        continue
                    d = hav(*_koord(x), float(r[la_i]), float(r[lo_i]))
                    brugt_vore.add(j); brugt_kilde.add(i); parret.append((x, r))
                    if d > NAER_M:
                        afvig.append((r, x, d))
                    break
            # NAERMESTE, ikke foerste. 'break ved foerste inden for 150 m' tog raekken
            # i CSV-raekkefoelge: for Matas matches alle 264 paa naerhed alene (ingen
            # entydige navne), og fire Matas-par ligger under 150 m fra hinanden
            # (Frederiksberg 7 m). Lukkede den ene af to nabobutikker, udpegede
            # rapporten den anden — foelger man den, sletter man den AABNE butik.
            par = sorted((hav(*_koord(x), float(r[la_i]), float(r[lo_i])), i, j)
                         for i, x in enumerate(xs) if i not in brugt_kilde
                         for j, r in enumerate(vore) if j not in brugt_vore)
            for d, i, j in par:
                if d >= NAER_M or i in brugt_kilde or j in brugt_vore:
                    continue
                brugt_vore.add(j); brugt_kilde.add(i); parret.append((xs[i], vore[j]))
            mangler = [x for i, x in enumerate(xs) if i not in brugt_kilde]
            lukket = [r for j, r in enumerate(vore) if j not in brugt_vore]
            # Midlertidigt lukket (24-11-2026; Gasoline Grill Broens Gadekøkken stod med 'Temporarily closed' 20-10-2026
            # og blev meldt som MULIG LUKNING): kilden har stedet, men det holder lukket en tid. Den parrede raekke
            # bliver og faar sin egen linje, saa ingen sletter den; et nyt sted, der er lukket, tilfoejes ikke.
            for x, r in parret:
                if x.get('midlertidigt_lukket'):
                    linjer.append(f'  {navn:16} MIDLERTIDIGT LUKKET {maerke}: {r[1][:30]} · {r[2][:40]} — kilden: '
                                  f'«{x["midlertidigt_lukket"]}»; rækken bliver')
            for x in mangler:
                if x.get('midlertidigt_lukket'):
                    linjer.append(f'  {navn:16} MIDLERTIDIGT LUKKET {maerke}: {(x.get("name") or "")[:30]} · '
                                  f'{(x.get("street") or "")[:40]} — ny hos kilden, men lukket; tilføjes IKKE')
            mangler = [x for x in mangler if not x.get('midlertidigt_lukket')]
            # Ladere: kilden kender effekt og antal ladepunkter. Afviger de fra vores parrede
            # raekke (OK Galten: 4 -> 8 udtag 06-10-2026), meldes det; intet rettes automatisk.
            if fn == LADE:
                for x, r in parret:
                    kw, ant = str(x.get('kw') or ''), str(x.get('count') or '')
                    forskel = []
                    for t, v, k in (('kW', r[5], kw), ('ladepunkter', r[7], ant)):
                        if not k or v == k:
                            continue
                        grund = LADER_KENDT.get((_basis(maerke), r[1], t, k))
                        if grund:
                            linjer.append(f'  {navn:16} KENDT           {maerke}: {r[1][:30]} — {t} {v} -> {k}: {grund}'[:220])
                        else:
                            forskel.append(f'{t} {v} -> {k}')
                    if forskel:
                        linjer.append(f'  {navn:16} LADER ÆNDRET    {maerke}: {r[1][:30]} — kilden siger '
                                      + ', '.join(forskel) + '; RETTES IKKE automatisk')
            for r, x, d in afvig:
                linjer.append(f'  {navn:16} KOORD-AFVIGELSE {maerke}: {r[1][:26]} — vores '
                              f'{r[2][:30]} ligger {round(d)} m fra kildens {x.get("street","")[:26]}; '
                              f'RETTES IKKE automatisk')
            n_afvig += len(afvig)
            # Lukninger rapporteres FOER enhver 'continue'. Laa de efter, slugte
            # AFVIST- og DAWA-udfaldet dem, og slutlinjen paastod "0 mulige
            # lukninger" i netop den uge hvor kilden opfoerte sig underligt.
            kendt = [r for r in lukket if (_basis(maerke), r[1]) in KENDT_UDEN_KILDE]
            lukket = [r for r in lukket if (_basis(maerke), r[1]) not in KENDT_UDEN_KILDE]
            KENDT_SAMMENLIGNET.setdefault(_basis(maerke), navn)
            for r in vore:
                KENDT_HENTER.setdefault((_basis(maerke), r[1]), navn)
            KENDT_RAMT.update((_basis(maerke), r[1]) for r in kendt)
            for r in kendt:
                linjer.append(f'  {navn:16} KENDT           {maerke}: {r[1][:30]} — '
                              f'{KENDT_UDEN_KILDE[(_basis(maerke), r[1])]}'[:200])
            # Et varslet operatoerskift: den gamle operatoers kilde har mistet anlaegget, fordi en anden overtager det.
            # Kun ladere: en tankstation med samme maerke og navn (41 Uno-X-par) maa ikke skjules (review 16-10-2026).
            skifte = [r for r in lukket if fn == LADE and (_basis(maerke), r[1]) in OPERATOERSKIFTE]
            mistet.update((r[0], r[1]) for r in skifte)
            lukket = [r for r in lukket if r not in skifte]
            for r in skifte:
                ny, grund = OPERATOERSKIFTE[(_basis(maerke), r[1])]
                linjer.append(f'  {navn:16} KENDT           {maerke}: {r[1][:30]} — venter på skifte til {ny}: '
                              f'{grund}'[:220])
            for r in lukket:
                linjer.append(f'  {navn:16} MULIG LUKNING   {maerke}: {r[1][:30]} · {r[2][:40]} '
                              f'— kilden har den ikke; SLETTES IKKE automatisk')
                fund_luk.append(_fund_post(navn, fn, r))
            n_luk += len(lukket)
            # MAERKESKIFT: samme ejer, nyt maerke, samme sted. Q8 og F24 deler én liste med
            # faelles id'er og pins (ligesom Circle K/Ingo og Coops fire kaeder). Konverteres
            # en station, staar den under det nye maerke paa den gamle pin, og uden dette blev
            # den tilfoejet oven paa den gamle raekke: en haard kryds-maerke-dublet i validate.py
            # (fundet i review 02-10-2026). Det er kun et skifte, naar kilden IKKE laengere har
            # det gamle maerke paa stedet; staar begge der, er det to butikker (fx Kvickly og
            # 365discount i samme center), og den nye tilfoejes normalt. Den gamle raekke
            # meldes som MULIG LUKNING under sit eget maerke; ret maerket i haanden.
            soestre = [m for m in EJER.get(navn, []) if m != _basis(maerke)]
            if mangler and soestre:
                lb = LASTBIL if maerke.endswith(LASTBIL) else ''
                andre = [r for m in soestre for r in egne.get(m + lk + lb, []) if _vores_koord(r, fn)]
                kilde_andre = [x2 for m in soestre for x2 in pr.get(m + lk + lb, [])]
                skift = []
                for x in mangler:
                    naer = min(((hav(*_koord(x), float(r[la_i]), float(r[lo_i])), r) for r in andre),
                               key=lambda t: t[0], default=None)
                    if not naer or naer[0] >= MAERKESKIFT_M:
                        continue
                    if any(hav(*_koord(x2), float(naer[1][la_i]), float(naer[1][lo_i])) < MAERKESKIFT_M
                           for x2 in kilde_andre if x2.get('brand') == naer[1][0]):
                        continue                  # det gamle maerke staar der stadig: to butikker
                    skift.append(x)
                    linjer.append(f'  {navn:16} MÆRKESKIFT      {maerke}: {(x.get("name") or "")[:28]} — vores '
                                  f'{naer[1][0]}-række "{naer[1][1][:28]}" står {round(naer[0])} m væk og '
                                  f'er væk fra kilden; tilføjes IKKE - ret mærket i hånden')
                mangler = [x for x in mangler if x not in skift]
            # BIL/LASTBIL-SKIFT: bil- og lastbilanlaeg af samme maerke matches hver for sig (noeglen
            # 'maerke|lastbil'). Flytter kilden et anlaeg fra den ene halvdel til den anden (E.ON's
            # chargingUseCase, Uno-X' truck-flag), blev den nye post tilfoejet oven paa vores raekke i
            # den anden halvdel - en dublet 0 m fra den gamle (reproduceret i review 13-10-2026 med
            # MAN Tilst og Cafeteria Storebælt). Staar vores raekke fra den anden halvdel inden for
            # NAER_M, og har kilden den ikke laengere dér, er det et skifte: meld, tilfoej ikke.
            anden_h = 'bil' if maerke.endswith(LASTBIL) else 'lastbil'
            # Vagten gaelder OGSAA, naar den anden halvdel staar i HALVDEL_IKKE_I_KILDEN: kilden kan saa
            # aldrig vise, at det er to anlaeg, og en post ved vores raekke i den anden halvdel ville blive
            # en dublet paa tvaers af lagene (review 14-10-2026). Kun beskeden er en anden.
            ikke_leveret = (navn, _basis(maerke), anden_h) in HALVDEL_IKKE_I_KILDEN
            if mangler and fn in (LADE, TANK) and navn not in EN_HALVDEL:
                anden = maerke[:-len(LASTBIL)] if maerke.endswith(LASTBIL) else maerke + LASTBIL
                andre_r = [r for r in egne.get(anden, []) if _vores_koord(r, fn)]
                kilde_anden = pr.get(anden, [])
                flip = []
                for x in (mangler if andre_r else []):
                    naer = min(((hav(*_koord(x), float(r[la_i]), float(r[lo_i])), r) for r in andre_r),
                               key=lambda t: t[0], default=None)
                    if not naer or naer[0] >= NAER_M:
                        continue
                    if any(hav(*_koord(x2), float(naer[1][la_i]), float(naer[1][lo_i])) < NAER_M
                           for x2 in kilde_anden):
                        continue                  # kilden har stadig den anden halvdel dér: to anlaeg
                    flip.append(x)
                    raad = (f'kilden leverer ikke {anden_h}halvdelen; kan være samme anlæg - vurder i hånden'
                            if ikke_leveret else 'ret Lastbil i hånden')
                    linjer.append(f'  {navn:16} BIL/LASTBIL     {maerke}: {(x.get("name") or "")[:28]} — vores '
                                  f'{"lastbil" if anden.endswith(LASTBIL) else "bil"}række "{naer[1][1][:28]}" '
                                  f'står {round(naer[0])} m væk og er væk fra kilden dér; tilføjes IKKE - {raad}')
                mangler = [x for x in mangler if x not in flip]
            # OPERATØRSKIFTE: den nye operatoers kilde viser et anlaeg, vi har under en anden operatoer, og som staar i
            # OPERATOERSKIFTE med netop denne som ny operatoer (fx Clevers post for Horsens Vest 20 m fra E.ON-raekken).
            if mangler and fn == LADE:
                vente = [r for r in filer[LADE][1] if _vores_koord(r, fn)
                         and OPERATOERSKIFTE.get((r[0], r[1]), ('',))[0] == _basis(maerke)]
                skift = []
                for x in (mangler if vente else []):
                    naer = min(((hav(*_koord(x), float(r[la_i]), float(r[lo_i])), r) for r in vente),
                               key=lambda t: t[0], default=None)
                    if naer and naer[0] < NAER_M:
                        skift.append(x)
                        skift_linjer.append((len(linjer), (naer[1][0], naer[1][1]), _basis(maerke)))
                        linjer.append(f'  {navn:16} OPERATØRSKIFTE  {maerke}: {(x.get("name") or "")[:28]} — vores '
                                      f'{naer[1][0]}-række "{naer[1][1][:28]}" står {round(naer[0])} m væk og står i '
                                      f'OPERATOERSKIFTE; tilføjes IKKE - ')
                mangler = [x for x in mangler if x not in skift]
            # Hoejst 10 % nye pr. koersel, men ét nyt er altid tilladt (MIN_NYE_FRIT). 17-09-2026 skulle
            # spaerren stoppe IKEA 6 -> 8 (33 %), men 'flere end 2 OG flere end 10 %' er det samme som det
            # gamle max(2, 10 %): 2 nye slap stadig igennem for ethvert maerke under 20 raekker (fundet af
            # testene 14-10-2026). Med MIN_NYE_FRIT = 1 afvises 2 nye til IKEA; 40 raekker taaler 4.
            # Ladere uden brugbar effekt, stik eller antal meldes FOER vaekstspaerren, saa spaerren kun
            # taeller anlaeg, der kan tilfoejes: ellers kunne én ufuldstaendig post faa et rigtigt nyt anlaeg
            # ved siden af afvist (testene 14-10-2026, efter MIN_NYE_FRIT = 1).
            def _int(v):
                try:
                    return int(float(v))
                except (TypeError, ValueError, OverflowError):   # ogsaa 'inf' (testene 14-10-2026)
                    return 0
            gulv, loft = LADE_KW['lastbil' if maerke.endswith(LASTBIL) else 'bil']
            if mangler and fn == LADE:
                # En lader uden effekt, stik og antal ladepunkter kan ikke vises rigtigt, og effekten afgoer,
                # om den overhovedet hoerer til laget. Lagets loft (validate.py): ét CCS-udtag paa en bilraekke
                # giver hoejst 600 kW, en lastbilraekke med MCS hoejst 1.200 kW. Uden loftet kunne en henter
                # uden eget loft (clever) eller med 1.200 for alle (ok_chargers) tilfoeje en bilraekke paa 1.000 kW.
                # Samme graenser som tests/test_data.py: en raekke, testen ville afvise, maa ikke tilfoejes
                # - ellers stopper én kildevaerdi hele ugens udgivelse (review 14-10-2026).
                ufuld = [x for x in mangler if not (gulv <= _int(x.get('kw')) <= loft
                                                    and 0 < _int(x.get('count')) <= LADE_MAX_ANTAL
                                                    and str(x.get('plug') or '').strip())]
                for x in ufuld:
                    linjer.append(f'  {navn:16} NY (UFULDSTÆNDIG) {maerke}: {(x.get("name") or "")[:30]} — '
                                  f'mangler effekt/stik/antal, eller effekten er uden for {gulv}-{loft} kW '
                                  f'(kW={x.get("kw")!r}, antal={x.get("count")!r}); tilføjes IKKE')
                mangler = [x for x in mangler if x not in ufuld]
            if mangler and len(mangler) > MIN_NYE_FRIT and \
               len(mangler) > len(vore) * MAX_NYE_PR_MAERKE:
                if navn in KUN_RAPPORT:
                    # KUN_RAPPORT skriver aldrig noget, saa spaerren maa ikke skjule navnene paa de nye
                    # anlaeg (Spirii 11 + 2 nye gav én AFVIST-linje uden navne; testene 14-10-2026). De
                    # meldes med kildens egne tekster, uden adresseopslag i DAR (mulig kildefejl).
                    import html as _h
                    _r = lambda s: ' '.join(_h.unescape(s or '').split())
                    for x in mangler[:20]:
                        linjer.append(f'  {navn:16} NY (RAPPORT)    {maerke}: {_r(x.get("name"))[:30]} · '
                                      f'{_r(x.get("street"))[:40]} — tilføjes IKKE (KUN_RAPPORT; '
                                      f'{len(mangler)} nye mod {len(vore)}, over {MAX_NYE_PR_MAERKE:.0%})')
                    if len(mangler) > 20:
                        linjer.append(f'  {navn:16} NY (RAPPORT)    {maerke}: ... og {len(mangler) - 20} flere '
                                      f'— mulig kildefejl')
                    continue
                linjer.append(f'  {navn:16} AFVIST          {maerke}: {len(mangler)} nye mod '
                              f'{len(vore)} eksisterende — over {MAX_NYE_PR_MAERKE:.0%}, '
                              f'ser ud som en kildefejl (fx '
                              + ', '.join((x.get('name') or '?')[:30] for x in mangler[:3]) + ')'); continue
            if mangler:
                # Rens ogsaa her: kilderne leverer HTML, og en enkelt henter kan
                # have sin egen parser der ikke gaar gennem _ld_store.
                import html as _h
                _r = lambda s: ' '.join(_h.unescape(s or '').split())
                basis = _basis(maerke)
                if fn == LADE:
                    rows = [[basis, _r(x.get('name')) or basis,
                             f"{_r(x.get('street'))}, {x.get('postnr','')} {_r(x.get('by'))}".strip(', '),
                             str(x.get('postnr') or ''), _r(x.get('by')),
                             str(_int(x.get('kw'))), x.get('plug'), str(_int(x.get('count'))),
                             f"{_koord(x)[0]:.6f}", f"{_koord(x)[1]:.6f}",
                             'ja' if maerke.endswith(LASTBIL) else ''] for x in mangler]
                else:
                    rows = [[basis, _r(x.get('name')) or basis,
                             f"{_r(x.get('street'))}, {x.get('postnr','')} {_r(x.get('by'))}".strip(', '),
                             str(x.get('postnr') or ''), _r(x.get('by')),
                             f"{_koord(x)[0]:.6f}", f"{_koord(x)[1]:.6f}"] for x in mangler]
                    if fn == TANK:            # 8. kolonne: Lastbil
                        for r in rows:
                            r.append('ja' if maerke.endswith(LASTBIL) else '')
                if not rows:
                    continue
                st = []
                raekker_foer = list(rows)
                normalize_rows(rows, adr=2, postnr=3, by=4, lat=la_i, lon=lo_i, workers=6, status_ud=st)
                # 'ingen-adresse' = ingen dansk adresse inden for 3,3 km: en udenlandsk
                # koordinat eller en kildefejl. Udelad RAEKKEN - men det er ikke et
                # udfald, saa den maa ikke faa hele maerkets nye butikker afvist.
                for r, s in zip(rows, st):
                    if s == 'ingen-adresse':
                        linjer.append(f'  {navn:16} UDEN FOR DK?    {maerke}: {r[1][:26]} — '
                                      f'ingen dansk adresse inden for 3 km; udeladt')
                skip = sum(1 for s in st if s not in ('ok', 'ingen-adresse'))
                rows = [r for r, s in zip(rows, st) if s != 'ingen-adresse']
                rows = [r for r in rows if r[3].strip() and r[4].strip()]
                # DK-boksen raekker ~60 km ind i Tyskland og Sverige. En udenlandsk
                # butik faar en opdigtet dansk adresse, fordi DAWA-reverse svarer med
                # det naermeste danske punkt UANSET afstand. Maal derfor hvor langt
                # der er til den adresse DAWA fandt.
                langt = []
                ok_raekker = {id(r) for r, s in zip(raekker_foer, st) if s == 'ok'}
                for r in rows:
                    # Raekker hvor opslaget fejlede, taeller allerede i 'skip' og afviser
                    # maerket nedenfor; spoerg ikke DAR igen. Og et nyt udfald HER maa ikke
                    # crashe hele koerslen for alle kaederne (fundet i review 29-09-2026).
                    if id(r) not in ok_raekker:
                        continue
                    try:
                        rv = reverse_full(float(r[la_i]), float(r[lo_i]))
                    except DawaNede:
                        skip += 1
                        continue
                    # None = ingen adresse inden for 3,3 km (DAR-udgaven; DAWA fandt altid én)
                    if rv is None or hav(float(r[la_i]), float(r[lo_i]), rv[4], rv[5]) > 2000:
                        langt.append(r)
                        linjer.append(f'  {navn:16} UDEN FOR DK?    {maerke}: {r[1][:26]} — '
                                      + (f'naermeste danske adresse ligger '
                                         f'{round(hav(float(r[la_i]), float(r[lo_i]), rv[4], rv[5])/1000)} km vaek'
                                         if rv else 'ingen dansk adresse inden for 3 km') + '; udeladt')
                rows = [r for r in rows if r not in langt]
                if skip:
                    linjer.append(f'  {navn:16} AFVIST          {maerke}: adresse-opslaget (DAR) svarede ikke for '
                                  f'{skip} af {len(mangler)} nye — prøv igen senere'); continue
                # Ingen eksakt dublet: samme maerke, navn og adresse (og halvdel) som en raekke, vi har, eller en,
                # der lige er tilfoejet. Flytter kilden en pin 150-300 m for en butik uden entydigt navn (264 x
                # 'Matas'), bliver kildeposten ellers NY BUTIK med vores raekkes adresse - og den blokerende
                # data-test stopper hele ugens udgivelse, hver uge (review 14-10-2026).
                lbi = 10 if fn == LADE else 7 if fn == TANK else None
                noegle = lambda r: (r[0], r[1], r[2], r[lbi] if lbi is not None and len(r) > lbi else '')
                kendte = {noegle(r) for r in filer[fn][1]} | {noegle(r) for r in nye[fn]}
                ude = []
                for r in rows:
                    if noegle(r) in kendte:
                        ude.append(r)
                        linjer.append(f'  {navn:16} DUBLET          {maerke}: {r[1][:30]} · {r[2][:40]} — samme '
                                      f'mærke, navn og adresse som en eksisterende eller netop tilføjet række; '
                                      f'tilføjes IKKE (kildens pin flyttet?)')
                    kendte.add(noegle(r))
                rows = [r for r in rows if r not in ude]
                if navn in KUN_RAPPORT:
                    for r in rows:
                        linjer.append(f'  {navn:16} NY (RAPPORT)    {maerke}: {r[1][:30]} · {r[2][:40]} '
                                      f'— tilføjes IKKE automatisk (KUN_RAPPORT)')
                    continue
                nye[hvor[maerke]] += rows; n_ny += len(rows)
                for r in rows:
                    linjer.append(f'  {navn:16} NY BUTIK        {maerke}: {r[1][:30]} · {r[2][:40]}')
                    fund_ny.append(_fund_post(navn, hvor[maerke], r))
            pass

    # KILDEFEJL UBRUGT: en post i retail_sources.KILDEFEJL, som ingen kildepost har ramt i hele koerslen. Kilden har
    # skrevet gadeteksten om eller fjernet butikken, og posten kan selv vaere blevet forkert (Fri BikeShop Skagen
    # 19-10-2026). Samlet over koerslen, fordi flere hentere deler maerker: proevekoerslen 20-10-2026 meldte Circle K's
    # tre lastbilposter som ubrugte fra circlek_ladere, skoent circlek_ingo havde ramt dem. Et maerke, som en fejlet
    # henter ejer (EJER), meldes ikke: dens poster kan mangle i svaret. Vagten ser kun maerker, som en henter sender
    # gennem _ret_kildefejl; tests/test_kode.py kraever, at hvert maerke i KILDEFEJL har saadan en henter.
    usikre = {m for n in fejlede for m in EJER.get(n, [])}
    for b, gade in sorted(k for k in RS.KILDEFEJL if k[0] in kf_kaldt and k[0] not in usikre and k not in kf_ramt):
        linjer.append(f'  {kf_kaldt[b][0]:16} KILDEFEJL UBRUGT {b}: {gade!r} — ingen kildepost har den gadetekst '
                      f'længere (kilden har skrevet om eller fjernet butikken); efterprøv rækken, og ret eller fjern '
                      f'posten i retail_sources.KILDEFEJL'[:250])
    # KENDT UBRUGT (24-11-2026, se KENDT_UDEN_KILDE): kun maerker, der blev sammenlignet, og ikke dem, en fejlet henter
    # ejer - dens raekker kan mangle i svaret.
    usikre_k = usikre | {m for n in fejlede for m in BIL_KAEDER.get(n, ())}
    for b, rn in sorted(k for k in KENDT_UDEN_KILDE
                        if k[0] in KENDT_SAMMENLIGNET and k[0] not in usikre_k and k not in KENDT_RAMT):
        linjer.append(f'  {KENDT_HENTER.get((b, rn), KENDT_SAMMENLIGNET[b]):16} KENDT UBRUGT    {b}: {rn[:30]} — posten er ikke brugt i denne kørsel (kilden har '
                      f'rækken igen, eller rækken er væk); fjern den i refresh_retail.KENDT_UDEN_KILDE'[:250])
    # KILDEFEJL TVETYDIG: noeglen ramte kildeposter mere end 1 km fra hinanden, saa posten blev ikke brugt (04-11-2026,
    # se retail_sources._ret_kildefejl). Varslet i workflowet lyser roedt paa linjen.
    for (b, gade), h in sorted(kf_tvetydig.items()):
        linjer.append(f'  {h:16} KILDEFEJL TVETYDIG {b}: {gade!r} — noeglen rammer kildeposter mere end '
                      f'{RS.KILDEFEJL_TVETYDIG_M} m fra hinanden, saa den er ikke brugt; giv posten i '
                      f'retail_sources.KILDEFEJL en entydig gadetekst eller fjern den'[:250])
    # FEJLER IGEN (se HENTER_HISTORIK): ikke en fejllinje mere - henteren har allerede sin linje ovenfor.
    historik_sti = os.path.join(OUT, HENTER_HISTORIK)
    historik = {}
    if os.path.exists(historik_sti):
        try:
            with open(historik_sti, encoding='utf-8') as f:
                historik = json.load(f)
            if not isinstance(historik, dict):
                raise ValueError('ikke et JSON-objekt')
        except (OSError, ValueError) as e:
            linjer.append(f'  {"(historik)":16} INFO            {HENTER_HISTORIK} kunne ikke læses ({type(e).__name__}: '
                          f'{e}); ugerne tælles forfra'[:250])
            historik = {}
    idag = _idag()
    ny_historik = _ny_henter_historik(historik, fejlede, idag)
    for n, h in ny_historik.items():
        uger = (idag - datetime.date.fromisoformat(h['foerst'])).days // 7 + 1
        if uger >= 2:
            foerst = datetime.date.fromisoformat(h['foerst'])
            linjer.append(f'  {n:16} FEJLER IGEN     {uger}. uge i træk (første fejl {foerst:%d-%m-%Y}): kædens rækker er '
                          f'ikke holdt op mod kilden siden; ret henteren nu')
    if apply:
        with open(historik_sti, 'w', encoding='utf-8') as f:
            json.dump(ny_historik, f, ensure_ascii=False, indent=1)
            f.write('\n')
    hentes = {m for k in LADE_KAEDER for m in EJER.get(k, [])}
    for i, (op, rn), ny in skift_linjer:
        linjer[i] += (f'flyt rækken til {ny} i hånden' if (op, rn) in mistet or op not in hentes else
                      f'{op}s kilde har den stadig (eller blev ikke læst): flyt IKKE endnu - ellers tilføjes '
                      f'{op}s post igen som NY BUTIK')
    print('\n'.join(linjer).replace(LADEKEY, ' (lader)').replace(LASTBIL, ' (lastbil)')
          if linjer else '  (ingen ændringer)')
    skrevet = 0
    for fn, (head, body) in filer.items():
        if not nye[fn]:
            continue
        ud = body + [r + [''] * (len(head) - len(r)) for r in nye[fn]]
        ud.sort(key=lambda z: (z[0], str(z[3])))
        print(f'  {fn}: {len(body)} -> {len(ud)} (+{len(nye[fn])} nye)')
        if apply:
            with open(os.path.join(OUT, fn), 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.writer(f); w.writerow(head); w.writerows(ud)
            skrevet += 1
    print(f'\n{n_ny} nye butikker · {n_luk} mulige lukninger (ikke slettet) · '
          f'{n_afvig} koordinat-afvigelser · {len(fejlede)} henter(e) fejlede ({n_fejl} fejllinjer) · '
          f'{skrevet} fil(er) skrevet · {n_bil} nye bilforhandlere (kun rapport)'
          + ('' if apply else '   [ingen --apply: intet skrevet]'))
    print(f'Tid: hentning {(t_hentet - start) / 60:.1f} min (heraf {n_igen} genforsøg), i alt '
          f'{(time.monotonic() - start) / 60:.1f} min')
    # Exit-koden: 2 naar en HENTER fejlede — det er en rigtig fejl, og trinnet skal
    # lyse roedt i Actions. Mulige lukninger og afvigelser er derimod normale fund
    # til gennemsyn og maa ikke faelde jobbet; de staar i loggen.
    # (Foerste udgave returnerede 0 for alt undtagen en exception, saa enhver
    # afvisning var usynlig. Anden udgave returnerede 1 ved lukninger, hvilket ville
    # faelde trinnet hver gang en kaede lukkede en butik — ogsaa naar alt var i orden.)
    if fund_fil:
        _skriv_fund(fund_fil, apply, fund_luk, fund_ny, fejlede)
    return 2 if n_fejl else 0


if __name__ == '__main__':
    _fund = sys.argv[sys.argv.index('--fund') + 1] if '--fund' in sys.argv else None
    sys.exit(main(apply='--apply' in sys.argv, fund_fil=_fund))
