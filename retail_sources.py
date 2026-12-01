#!/usr/bin/env python3
"""
retail_sources.py — hentere for de 52 retailkaeder i dagligvarer/udvalgsvarer/
pladskraevende-lagene. Sidestykke til sources.py, som kun daekker tank og ladere.

HVORFOR: kilderne til 6.488 af 9.954 raekker fandtes indtil nu KUN som prosa i
REFRESH_LOG.md. Uden kode kan retail-data ikke genopfriskes maskinelt.

Hver hente-funktion returnerer en liste af dicts i SAMME format som sources.py:
    {'brand','name','street','postnr','by','lat','lon'}
Adresserne er kildens raa tekst — de normaliseres mod DAWA (se dawa.py) FOER de
skrives til CSV. Hvor kilden mangler koordinat eller postnummer staar feltet tomt
(hhv. None og ''), og DAWA maa udfylde det; det er noteret i den enkelte docstring.

KATEGORI pr. maerke staar i KATEGORI nedenfor (planlovens § 5 n, stk. 1, nr. 3 som
laest 2026-09-11: moebler hoerer i UDVALGSVARER, apotek og Matas i DAGLIGVARER).

FAELDER DER GAELDER HELE FILEN
  1. Brug IKKE re.escape() paa maerkenavne i Overpass-forespoergsler — den
     escaper mellemrum og & i Python 3.9 og giver 0 traeffere.
  2. Et tomt svar fra Overpass eller en 200 med tom liste betyder IKKE at kaeden
     ikke findes; tjenesten svarer 200 naar den timer ud internt. Proev et andet
     spejl. Samme for DAWA-datavask: hoejst 8 traade.
  3. Kaeder uden samlet liste hentes side-for-side (Matas 266 sider, jem & fix
     139, JYSK 117, Toejeksperten 106, Thiele 83, Synoptik 69, Bygma 66,
     Silvan 49, ILVA 40, IKEA 12) — ca. 950 HTTP-kald, som _pages() koerer med
     8 traade. Hele proben tager under et minut. _pages() har et `limit` til
     stikproever, hvis en enkelt kaede skal fejlfindes.
  4. ETIK: thansen.dk forbyder eksplicit ClaudeBot i robots.txt (thansen hentes
     derfor fra Tjek, se thansen()); cvrapi.dk har 'User-agent: * / Disallow: /'.
     normalstores.com forbød ClaudeBot 15-09-2026, men havde 30-09-2026 fjernet
     forbuddet ('User-agent: * / Disallow:'); dens Cloudflare afviser stadig
     ClaudeBot/anthropic-ai-UA'erne (Anthropics crawlere), men tillader Claude-User,
     dvs. brugerstyrede hentninger som denne. normal() tjekker robots.txt ved hver
     koersel og stopper, hvis forbuddet kommer igen. (flyingtiger.com og
     bluebay-marine.dk stod tidligere paa listen ved en FEJL — begge siger
     'User-agent: ClaudeBot / Allow: /'.) jemogfix.dk naevner ogsaa ClaudeBot, men
     dens gruppe forbyder kun /soeg/ og /webshop/checkout/ — butikssiderne er
     tilladte. coop.dk forbyder /umbraco/ (se coop()).

Status pr. 2026-09-11 (alle 27 probet, se __main__ — 4.822 raekker, ~75 sek.):
  coop 875 · netto 584 · apoteker 559 · dagrofa 491 · rema 437 · matas 265
  lidl 171 · imerco 165 · jemogfix 139 · sport24 122 · jysk 117 · bogide 108
  toejeksperten 106 · synoptik 99 · thiele 82 · stark 81 · xlbyg 73 · bygma 64
  kopkande 52 · silvan 49 · davidsen 47 · ilva 40 · powerdk 31 · bauhaus 19
  loevbjerg 18 · plantorama 16 · ikea 12
  Antallene stemmer med CSV-erne paa naer smaa afvigelser, der alle er
  nyaabninger eller sammenlaegninger — se den enkelte docstring.
  30-09-2026 (etape 2) kom egne hentere til: normal, harald_nyborg, foetex (føtex
  og føtex food), bilka, profiloptik, nytsyn, fluegger, fribikeshop, maxizoo og
  skoringen - se afsnittet ETAPE 2 nederst.
  ✗ H&M, Zara, Louis Nielsen, Sengespecialisten, BoConcept og bil-/have-/lystbaadsforhandlere har INGEN
    parser her — de kommer fra OSM (sources.osm_brand) eller er bag bot-beskyttelse.
    Se NOTER_UDEN_PARSER. (Elgiganten og Intersport fik hentere i trin 2 17-11-2026, Flying Tiger i trin 2b
    18-11-2026 - se blokkene TRIN 2 og TRIN 2B nederst.)
"""
import concurrent.futures as _cf
import time
import gzip
import html as _html
import unicodedata
import json
import re
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
      'Accept-Encoding': 'gzip'}

# Maerke -> kortlag. Bruges af apply_refresh.py til at vaelge CSV-fil.
KATEGORI = {
    # dagligvarer (§ 5 n: varer til loebende forbrug + personlig pleje)
    'Netto': 'dagligvarer', 'Apotek': 'dagligvarer', 'Apoteksudsalg': 'dagligvarer',
    'REMA 1000': 'dagligvarer', 'Coop 365discount': 'dagligvarer',
    'Brugsen': 'dagligvarer', 'SuperBrugsen': 'dagligvarer', 'Kvickly': 'dagligvarer',
    'Matas': 'dagligvarer', 'Lidl': 'dagligvarer', 'MENY': 'dagligvarer',
    'SPAR': 'dagligvarer', 'Min Købmand': 'dagligvarer', 'Let-Køb': 'dagligvarer',
    'Løvbjerg': 'dagligvarer',
    # udvalgsvarer (inkl. moebler, jf. VEJ 9290/2010)
    'Imerco': 'udvalgsvarer', 'Imerco Home': 'udvalgsvarer', 'JYSK': 'udvalgsvarer',
    'Sport 24': 'udvalgsvarer', 'Sport 24 Outlet': 'udvalgsvarer',
    'Bog & idé': 'udvalgsvarer', 'Tøjeksperten': 'udvalgsvarer',
    'Synoptik': 'udvalgsvarer', 'Thiele': 'udvalgsvarer', 'Kop & Kande': 'udvalgsvarer',
    'ILVA': 'udvalgsvarer', 'POWER': 'udvalgsvarer', 'IKEA': 'udvalgsvarer',
    'IKEA bestillingssted': 'udvalgsvarer',
    # pladskraevende (byggematerialer, toemmer, planter, havebrugsvarer)
    'STARK': 'pladskraevende', 'XL-BYG': 'pladskraevende', 'Bygma': 'pladskraevende',
    'jem & fix': 'pladskraevende', 'Davidsen': 'pladskraevende',
    'Silvan': 'pladskraevende', 'BAUHAUS': 'pladskraevende',
    'Plantorama': 'pladskraevende',
}

NOTER_UDEN_PARSER = {
    'Elgiganten': 'Vercel bot-beskyttelse - fra 17-11-2026 elgiganten() via Tjek',
    'H&M / H&M HOME': 'Akamai, selv robots.txt giver 403 — OSM',
    'Zara': 'bot-beskyttelse — OSM (kun 2 fundet, underrepraesenteret)',
    'Louis Nielsen': 'louisnielsen.dk svarer med en Cloudflare Managed Challenge paa alt '
        '(30-09-2026), og Tjek er foraeldet (har Fisketorvet, lukket 2023). De 80 raekker '
        'stammer fra arkiverede sider; laget kan kun overvaages via CVR (82 aktive '
        'P-enheder i branche 477410 daekker alle 80).',
    'Flying Tiger Copenhagen': 'egen finder er en Uberall-widget med noegle - fra 18-11-2026 flyingtiger() via Tjek',
    'Sengespecialisten / BoConcept': 'ingen aaben kilde fundet — OSM (Intersport: intersport() fra 17-11-2026)',
    '7-Eleven, Lagkagehuset': '7-Eleven fra OSM; Lagkagehuset har sources.lagkagehuset()',
    'Bilforhandler / Havecenter / Lystbådsforhandler / Campingvognsforhandler':
        'der findes intet samlet register — OSM shop=car / garden_centre / boat / caravan. '
        'shop=car_repair og car_parts er IKKE detailhandel og skal frasorteres.',
}

# ---------------------------------------------------------------- HTTP-hjaelpere
class RobotsForbudt(RuntimeError):
    """Vaertens robots.txt forbyder stien (eller kunne ikke laeses): intet kald."""


# Vaerter uden robots-tjek, med grund. Datafordelerens GraphQL er et API med vores egen noegle og
# vilkaar og svarer 401 paa alle stier uden noeglen, ogsaa /robots.txt (14-10-2026); dawa._gql kalder
# den direkte, og staar den her, kan en omdirigering dertil heller ikke blive til et falsk forbud.
ROBOTS_UNDTAGET = {'graphql.datafordeler.dk': 'Datafordelerens GraphQL: vores noegle og vilkaar (14-10-2026)'}
# Hver gang robots.txt (eller Crawl-delay-budgettet) stopper et kald: (url, grund). refresh_retail
# bruger ikke en henters resultat, hvis listen voksede under henteren - uanset om henteren selv
# slugte fejlen (23 brede 'except Exception' i henterne, review 14-10-2026).
ROBOTS_STOP = []
# Omdirigeringer til et forbudt maal (url, grund): maalet hentes ikke, siden regnes som vaek.
OMDIRIGERING_STOP = []


class RobotsOmdirigeringForbudt(RobotsForbudt):
    """En omdirigering peger paa en sti, robots.txt forbyder: maalet hentes ikke (_pages: siden er vaek)."""


def _tjek_robots(url, log=True, omdirigering=False, kilde=None):
    """ALLE kald gaar gennem _raw, og _raw spoerger vaertens robots.txt foerst (RFC 9309, se
    _robots_tilladt; cachet pr. vaert pr. koersel i _ROBOTS). Saa kan en henter ikke glemme det:
    13-10-2026 tjekkede 38 af 75 ugentlige hentere den ikke selv - de var gennemgaaet i haanden
    30-09-2026, men en vaert, der senere forbyder en sti, ville ikke blive opdaget. robots.txt
    selv hentes uden tjek (og alt, mens den hentes: en omdirigering af robots.txt foelges, RFC 9309).
    Omdirigeringer tjekkes ogsaa (_RobotsOmdirigering). En url uden http(s)-skema og vaert afvises
    straks: '/butikker/x' fra et sitemap gav foer en selv-laas i _robots_tilladt (review 14-10-2026)."""
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname:
        raise ValueError(f'ikke en http(s)-url: {url!r}')
    if getattr(_LOG_IKKE, 'aktiv', False):
        log = False                           # dawa._get's kald - ogsaa deres omdirigeringer (review 14-10-2026)
    if p.path == '/robots.txt' or getattr(_ROBOTS_HENTES, 'aktiv', False):
        return
    if p.hostname in ROBOTS_UNDTAGET:
        return
    if not _robots_tilladt(url):
        vaert = f'{p.scheme}://{p.netloc}'
        grund = (f'robots.txt paa {p.netloc} kunne ikke laeses ({_ROBOTS_GRUND.get(vaert, "ukendt")}) - '
                 f'regnes som forbud' if _ROBOTS.get(vaert) is None
                 else f'robots.txt paa {p.netloc} forbyder {p.path}')
        # Uden query-streng: den kan baere et token (adressevaelger.dk's ?token=), og linjen kan ende i
        # en committet rapport (review 14-10-2026).
        uden_query = f'{p.scheme}://{p.netloc}{p.path}'
        # Kun et LAEST forbud goer en omdirigering til 'siden er vaek'. Kunne maalets robots.txt ikke laeses
        # (5xx/timeout), er det et udfald: stop henteren, ellers blev et kort udfald hos en anden vaert til
        # en falsk lukning (testene 14-10-2026).
        if omdirigering and _ROBOTS.get(vaert) is not None:
            # Et omdirigeringsmaal er ikke den side, henteren bad om: en lukket butiks side, der flytter
            # til en forbudt soegeside, er en side, der er VAEK - ikke et stop for hele kaeden (review).
            # Listen gemmer den omdirigerede SIDE (uden query), saa tre lukkede butikker, der alle flytter
            # til samme soegeside, taeller som tre (review 14-10-2026).
            ks = urllib.parse.urlsplit(kilde) if kilde else p
            if log:
                OMDIRIGERING_STOP.append((f'{ks.scheme}://{ks.netloc}{ks.path}', grund + f' (maal {p.path})'))
            raise RobotsOmdirigeringForbudt(grund + ' (omdirigering) - foelger ikke')
        if log:
            ROBOTS_STOP.append((uden_query, grund))
        raise RobotsForbudt(grund + ' - henter ikke')
    _vent_crawl_delay(url, log=log)


class _RobotsOmdirigering(urllib.request.HTTPRedirectHandler):
    """urlopen foelger 301/302/303/307 (og 308 i 3.12) uden om _raw, saa en butiksside, der flytter
    til en forbudt soegeside eller en anden vaert, blev hentet uden robots-tjek og Crawl-delay
    (review 14-10-2026). Nu tjekkes hvert nyt maal, foer det foelges."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ny = super().redirect_request(req, fp, code, msg, headers, newurl)
        if ny is not None:                    # kun en omdirigering, urllib faktisk foelger, tjekkes
            _tjek_robots(newurl, omdirigering=True, kilde=req.full_url)
        return ny


# Gaelder alle urlopen-kald i processen, ogsaa i sources.py, refresh_data.py og dawa.py (de importerer
# dette modul, foer de kalder nettet). tests/test_kode.py tillader kun dette ene sted.
urllib.request.install_opener(urllib.request.build_opener(_RobotsOmdirigering))


def _raw(url, timeout=90, data=None, headers=None, method=None):
    _tjek_robots(url)
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            b = gzip.decompress(b)
        return b

def _text(url, timeout=90, **kw):
    return _raw(url, timeout, **kw).decode('utf-8', 'replace')

def _json(url, timeout=90, **kw):
    return json.loads(_raw(url, timeout, **kw))

def _post_form(url, body, timeout=90):
    """POST application/x-www-form-urlencoded -> JSON."""
    return json.loads(_raw(url, timeout, data=body.encode(),
                           headers={'Content-Type': 'application/x-www-form-urlencoded'},
                           method='POST'))

def _post_json(url, obj, timeout=90, headers=None):
    h = {'Content-Type': 'application/json'}
    if headers:
        h.update(headers)
    return json.loads(_raw(url, timeout, data=json.dumps(obj).encode(),
                           headers=h, method='POST'))

def _f(v):
    """Tal eller None. Kildernes koordinater er tekst lige saa ofte som tal."""
    try:
        return round(float(str(v).strip()), 6)
    except (TypeError, ValueError):
        return None

# Danmark inkl. Bornholm. Bruges til at fange kilder der bytter lat/lon om.
DK_LAT = (54.4, 57.9)
DK_LON = (7.9, 15.3)

def _dk_koord(lat, lon):
    """Sanity-tjek et koordinatpar mod Danmarks udstraekning.

    Tre ting gaar galt i kilderne, og alle tre fanges her:
      * 0,0 ("Null Island") — Coop har 24 butikker med Location [0,0], typisk
        faengselsbutikker og bageriudsalg. De skal have None, saa DAWA geokoder
        dem fra adressen i stedet for at saette en nal i Guineabugten.
      * byttet raekkefoelge — Netto leverer coordinates som [lon, lat], men ÉN
        butik (Frederiksborgvej 71) kommer som [lat, lon]. Plantoramas GraphQL
        bytter dem om paa ALLE 16.
      * tekst i stedet for tal.
    -> (lat, lon) eller (None, None). Bytter KUN naar det byttede par er
    gyldigt og det oprindelige ikke er — ellers roeres der ikke ved noget."""
    a, b = _f(lat), _f(lon)
    ok = lambda y, x: (y is not None and x is not None
                       and DK_LAT[0] <= y <= DK_LAT[1] and DK_LON[0] <= x <= DK_LON[1])
    if ok(a, b):
        return a, b
    if ok(b, a):
        return b, a
    return None, None

def _map(fn, seq, workers=8):
    """Parallel hentning. 8 traade — 15 udtoemte DAWA-datavask 2026-09-10."""
    with _cf.ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, seq))

# ---------------------------------------------------------------- parse-hjaelpere
def _balanced(text, start, open_c='{', close_c='}'):
    """Klip det balancerede JSON-udtryk der begynder ved text[start].
    Strengbevidst — en '}' inde i en streng afslutter ikke objektet."""
    d = 0
    i = start
    instr = esc = False
    while i < len(text):
        c = text[i]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == open_c:
                d += 1
            elif c == close_c:
                d -= 1
                if d == 0:
                    return text[start:i + 1]
        i += 1
    raise ValueError('ubalanceret JSON fra position %d' % start)

def _json_after(text, key, open_c='{'):
    """Find "<key>" i text og parse det JSON-udtryk der foelger efter kolon."""
    m = re.search(r'"%s"\s*:\s*' % re.escape(key), text)
    if not m:
        raise ValueError('noeglen "%s" findes ikke i svaret' % key)
    i = text.index(open_c, m.end())
    return json.loads(_balanced(text, i, open_c, ']' if open_c == '[' else '}'))

def _next_data(h):
    """Next.js pages-router: <script id="__NEXT_DATA__">."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    if not m:
        raise ValueError('__NEXT_DATA__ ikke fundet')
    return json.loads(m.group(1))

def _flight(h):
    """Next.js app-router (13+): RSC-payloaden ligger i self.__next_f.push([1,"..."]).
    Hver chunk er en JSON-streng; de skal samles FOER de parses, fordi et objekt
    godt kan vaere delt over to chunks."""
    out = []
    for c in re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', h, re.S):
        try:
            out.append(json.loads(c))
        except ValueError:
            pass
    return ''.join(out)

def _find_key(o, key):
    """Alle vaerdier for `key` et vilkaarligt sted i en JSON-traestruktur."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from _find_key(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from _find_key(v, key)

def _ren(s):
    """Afkod HTML-entiteter og saml mellemrum.

    thiele() udsendte "THIELE RO&#8217;s Torv" — en raa entitet direkte i
    butiksnavnet. Kilderne leverer HTML, saa det skal ske ét sted, ikke pr. henter."""
    return ' '.join(_html.unescape(s or '').split())


def _ldjson(h):
    """Alle schema.org-objekter i <script type="application/ld+json">.
    Udpakker baade lister og @graph — ILVA lagrer sin butik i et @graph.

    FAELDE: Bygma udstiller UGYLDIG JSON-LD paa 13 af 66 butikssider, paa to
    maader: manglende komma mellem to elementer i openingHoursSpecification
    ("}\n{" i stedet for "},\n{"), og efterstillet komma foer ] eller }
    ("Thursday",\n]). En streng json.loads springer de sider over, og man faar
    52 i stedet for 64 butikker. Derfor ét lempeligt reparationsforsoeg, og
    KUN naar den raa parse fejler."""
    out = []
    # '+' kan vaere HTML-kodet: jemogfix.dk skriver type="application/ld&#x2B;json"
    # (30-09-2026). Med kun 'ld\+json' fandt henteren 0 af 139 butikker.
    for b in re.findall(r'<script[^>]+application/ld(?:\+|&#x2[bB];|&#43;)json[^>]*>(.*?)</script>', h, re.S):
        b = b.strip()
        try:
            d = json.loads(b)
        except ValueError:
            lap = re.sub(r'\}\s*\{', '},{', b)
            lap = re.sub(r',\s*([\]}])', r'\1', lap)
            try:
                d = json.loads(lap)
            except ValueError:
                # sidste udvej: smid aabningstiderne vaek. Det er dem der er
                # oedelagte (manglende komma, manglende [), og vi bruger dem
                # ikke — navn, adresse og geo staar foer dem.
                k = lap.find('"openingHoursSpecification"')
                if k < 0:
                    continue
                try:
                    d = json.loads(lap[:lap.rindex(',', 0, k)] + '}')
                except ValueError:
                    continue
        stak = d if isinstance(d, list) else [d]
        while stak:
            o = stak.pop()
            if not isinstance(o, dict):
                continue
            if isinstance(o.get('@graph'), list):
                stak.extend(x for x in o['@graph'] if isinstance(x, dict))
                continue
            out.append(o)
    return out

def _ld_store(h, brand, name_fallback=''):
    """Traek ét butiks-dict ud af en sides JSON-LD. Kraever address; geo maa mangle
    (jem & fix har fx adresse i LD men koordinat i et Google Maps-link)."""
    for o in _ldjson(h):
        a = o.get('address')
        if not isinstance(a, dict) or not a.get('streetAddress'):
            continue
        if str(o.get('@type', '')) in ('Organization', 'WebSite', 'BreadcrumbList'):
            continue
        g = o.get('geo') or {}
        return {'brand': brand, 'name': _ren(o.get('name') or name_fallback),
                'street': _ren(a.get('streetAddress')),
                'postnr': str(a.get('postalCode') or '').strip(),
                'by': _ren(a.get('addressLocality')),
                'lat': _f(g.get('latitude')), 'lon': _f(g.get('longitude'))}
    return None

def _sitemap(url, timeout=90, _dybde=0, _set=None):
    """Alle <loc> i et sitemap; folger sitemapindex rekursivt og pakker .gz ud
    (Plantorama udstiller kun gzippede delsitemaps). Relative <loc> i et index
    gores absolutte — ellers fejler Plantorama med 'unknown url type'."""
    seen = _set if _set is not None else set()
    if url in seen or _dybde > 2:
        return []
    seen.add(url)
    b = _raw(url, timeout)
    if b[:2] == b'\x1f\x8b':
        b = gzip.decompress(b)
    x = b.decode('utf-8', 'replace')
    locs = [s.strip() for s in re.findall(r'<loc>\s*([^<]+?)\s*</loc>', x)]
    if '<sitemapindex' in x:
        out = []
        for s in locs:
            out += _sitemap(urllib.parse.urljoin(url, s), timeout, _dybde + 1, seen)
        return out
    # Ogsaa en urlset kan have relative <loc> (sitemaps.org kraever absolutte, men Plantorama har haft
    # dem): uden urljoin blev de til url'er uden skema (review 14-10-2026).
    return [urllib.parse.urljoin(url, s) for s in locs]

MAX_SIDEFEJL = 0.02      # over dette afbrydes henteren i stedet for at svare halvt


def _pages(urls, parse, limit=None, workers=8, maks_fejl=None):
    """Hent en liste af butikssider parallelt og saml de parsede raekker.
    `limit` er til probe-brug: hent kun de foerste N sider.

    AFBRYDER hvis for mange sider fejler. Foer slugte den enhver undtagelse pr.
    side og filtrerede resultatet vaek, saa et netvaerkshik paa 50 af Matas' 265
    sider gav 215 butikker — og refresh_retail.py ville melde 50 FALSKE lukninger.
    Samme faelde som "tomt svar ser ud som findes ikke", blot paa sideniveau.
    En halv hentning er aldrig brugbar; derfor fejler den hoejt."""
    ws = urls[:limit] if limit else urls
    fejl, vaek = [], []
    def one(u):
        try:
            return parse(_text(u, 60), u)
        except RobotsOmdirigeringForbudt:
            vaek.append(u)                        # siden flytter til et forbudt maal: den er vaek (review)
            return None
        except RobotsForbudt:
            raise                                 # ikke en sidefejl, der skal proeves igen
        except urllib.error.HTTPError as e:
            # 404/410: siden er VAEK fra kilden (lukket butik, doed url) - et svar, ikke et udfald. Butikken
            # bliver MULIG LUKNING, og resten af kaeden overvaages stadig; foer stoppede én doed url en
            # kaede under 50 sider hver uge og skjulte netop lukningen (review 14-10-2026).
            if e.code in (404, 410):
                vaek.append(u)
            else:
                fejl.append((u, f'{type(e).__name__}: {e}'[:80]))
            return None
        except Exception as e:
            fejl.append((u, f'{type(e).__name__}: {e}'[:80]))
            return None
    ud = [r for r in _map(one, ws, workers) if r]
    # Proev de fejlede sider ÉN gang til foer vagten doemmer. En levende side med
    # 117 undersider har jaevnligt et par forbigaaende timeouts; uden dette faldt
    # hele kaeden ud paa 6 af 117 (maalt 17-09-2026), og saa mister man ugens
    # aegte nyheder for noget der forsvinder ved naeste forsoeg.
    if fejl or vaek:
        # Ogsaa 404/410 proeves igen: en forbigaaende 404 (deploy, CDN) blev ellers en falsk lukning (review
        # 14-10-2026). En side regnes som vaek, naar den er det i andet forsoeg.
        igen = [u for u, _ in fejl] + vaek
        fejl, vaek = [], []
        time.sleep(2)
        ud += [r for r in _map(one, igen, max(2, workers // 2)) if r]
    # Ingen fast tolerance paa 2 sider: for IKEA (12 sider) var 2 manglende butikker 17 % og blev to
    # falske MULIG LUKNING (fundet af testene 14-10-2026). Under 50 sider taales ingen fejlede sider.
    # maks_fejl: en henter, hvis sider rummer flere butikker hver (synoptik's bysider), taaler ingen.
    if len(fejl) > (int(len(ws) * MAX_SIDEFEJL) if maks_fejl is None else maks_fejl):
        raise RuntimeError(f'{len(fejl)} af {len(ws)} butikssider fejlede '
                           f'(fx {fejl[0][0]} — {fejl[0][1]}) — AFBRYDER frem for '
                           f'at svare med {len(ud)} butikker')
    import sys as _sys
    # Er mange sider vaek paa én gang, er siden lagt om (nye url'er), ikke kaeden lukket: alle 6 faste
    # IKEA-varehussider med 404 ville ellers give 6 falske MULIG LUKNING (testene 14-10-2026).
    # Mindst 2 sider: én lukket Bygma-butik har to slugs i sitemappet (review 14-10-2026); 2 % for store kaeder.
    if len(vaek) > max(2, int(len(ws) * MAX_SIDEFEJL)):
        raise RuntimeError(f'{len(vaek)} af {len(ws)} butikssider er vaek (404/410 eller forbudt omdirigering) - '
                           f'siden er lagt om; AFBRYDER frem for at melde {len(vaek)} lukninger: ' + ', '.join(vaek[:5]))
    if fejl:
        print(f'  _pages           {len(fejl)} af {len(ws)} butikssider fejlede to gange - butikkerne bag dem '
              f'kan staa som MULIG LUKNING: ' + ', '.join(u for u, _ in fejl[:5]), file=_sys.stderr)
    if vaek:
        print(f'  _pages           {len(vaek)} af {len(ws)} butikssider er vaek fra kilden (404/410 eller omdirigering '
              f'til en forbudt sti): '
              + ', '.join(vaek[:5]), file=_sys.stderr)
    # Sider der returnerer None UDEN undtagelse er en anden sag: Bygmas JSON-LD er
    # tom paa to sider, og det er et kendt vilkaar, ikke en fejl. De taelles ikke her.
    return ud

# ================================================================ DAGLIGVARER
# Coops fire kaeder i eTilbudsavis/Tjek: (vores maerke, Tjek-forhandler, navnepraefiks,
# forventet antal). Se coop().
COOP_TJEK = (('Coop 365discount', 'DWZE1w', '365discount', (270, 380)),
             ('Brugsen', 'd311fg', None, (220, 320)),
             ('SuperBrugsen', '0b1e8', None, (180, 260)),
             ('Kvickly', 'c1edq', None, (50, 75)))

# Kendte fejl i kildernes EGNE data. Rettes HER, ikke i CSV'en — ellers foreslaar
# refresh_retail.py dem igen ved hver ugentlig koersel, og en erstatningskoersel
# ruller dem tilbage. Maalt 16-09-2026: uden disse blev 11 haandrettede koordinater
# meldt som afvigelser og fire raekker som "ny butik" + "mulig lukning".
#
# KOORDINATERNE ER LAEST UD AF CSV'EN, ikke skoennet. Foerste udgave havde tal jeg
# skrev ud af hovedet — Soebysoegaard endte 2.990 m fra sin egen adresse i stedet
# for paa den. Enhver koordinat her skal kunne findes i den raekke den retter.
#
# NOEGLEN er (maerke, kildens gadetekst i lowercase) — IKKE (maerke, postnr), som
# ville ramme hver butik kaeden har i det postnummer. Vaerdien er de felter der skal
# overskrives, og hver post skal have belaegget skrevet ved siden af.
KILDEFEJL = {
    # IKKE en post for SuperBrugsen Hårlev ('bredgade 5'): SuperBrugsen Karup har samme gadetekst, og noeglen har
    # intet postnummer (proevekoerslen 04-11-2026, se _ret_kildefejl). Tjek's pin staar 160 m fra vores raekke, saa
    # rapporten melder en KOORD-AFVIGELSE; vores raekke staar paa DAR-punktet, hvor CVR har butikken.
    # bygma.dk's JSON-LD har navnet haardkodet til "Bygma Bindslev" paa tre
    # butikssider i tre landsdele. Sidens egen <h1> er rigtig.
    ('Bygma', 'strandvejen 10b'): {'name': 'Bygma Fanø'},
    ('Bygma', 'suderbovej 11'): {'name': 'Bygma Frederikshavn'},
    # matas.dk's JSON-LD peger paa Borgerdiget 70B, 1,2 km fra butikken paa Herlev Torv.
    ('Matas', 'herlev bymidte butikscenter'): {'street': 'Herlev Torv 2', 'postnr': '2730',
                                               'lat': 55.723627, 'lon': 12.439253},
    # Matas' slug siger "gaagaden-2-b"; OEstergade 2B findes, OEstergade 2 goer ikke.
    # Kildens koordinat ligger 1.373 m fra bymidten.
    ('Matas', 'østergade 2'): {'street': 'Østergade 2B', 'lat': 55.095010, 'lon': 10.243210},
    # Matas' koordinat for Holstebro ligger 7 km ude ved Struer.
    ('Matas', 'gågaden, nørregade 12'): {'lat': 56.358887, 'lon': 8.617200},
    # Shell Kildebjerg Nord: Shells pin staar paa den forkerte side af E20, 55 m fra Syd-
    # stationens tankbygning. Nord har BBR-tankbygning (1993) paa 532A. Syd: tankbygning og
    # tanke er registreret paa 531A, ikke 531B (efterproevet 01-10-2026).
    ('Shell', 'fynske motorvej 532a'): {'lat': 55.394674, 'lon': 10.190558},
    ('Shell', 'fynske motorvej 531b'): {'street': 'Fynske Motorvej 531A', 'lat': 55.39424, 'lon': 10.18654},
    # Maxi Zoo Kolding N: kaedens 'Vejlevej 251-261' findes ikke i DAR, og Stockist-pinnen
    # reverse-geokoder til nr. 249 - uden for kaedens eget interval. CVR-P-enheden
    # 'Maxi Zoo Kolding N' og OSM-noden staar paa 255A (efterproevet 30-09-2026).
    ('Maxi Zoo', 'vejlevej 251-261'): {'street': 'Vejlevej 255A', 'lat': 55.514166, 'lon': 9.454399},
    # jem & fix Silkeborg flyttede til en ny bygning (BBR: 322, opfoert 2026, 1.598 m2;
    # aabningsfest 20-09-2026). Kaedens pin ligger 180 m vest for den, paa Gubsøtoften;
    # bygningen staar 7 m fra DAR-punktet for Nordre Højmarksvej 25.
    ('jem & fix', 'nordre højmarksvej 25'): {'lat': 56.198026, 'lon': 9.549040},
    # REMA's pin for Sluseholmen (aabnet 24-09-2026) ligger i nabohuset AL-Huset ved
    # metroen (Sluseholmen 3), 170 m fra butikken. Butikken er den eneste detailenhed i
    # Forbundshuset, Sluseholmen 1A (BBR: 1.201 m2, enhed 322); OSM-noden staar 4 m
    # derfra. Adressen 'Sluseholmen 1' er REMA's, CVR-P-enhedens og Foedevarestyrelsens.
    ('REMA 1000', 'sluseholmen 1'): {'lat': 55.644312, 'lon': 12.545965},
    # Nordborg Apotek flyttede 03/05-10-2026 fra Storegade 28 til Løjtertoft 24, den tidligere
    # Fakta/365discount-bygning (BBR 322, opfoert 2003, 805 m2; ny 341 m2-enhed projekteret
    # 03-09-2026). apoteket.dk skiftede adresse men satte pinnen 156 m vest for bygningen, paa
    # aaben grund (ingen BBR-bygning inden for 40 m). Vaerdien er DAR-punktet for Løjtertoft 24,
    # laest fra CSV'en.
    ('Apotek', 'løjtertoft 24'): {'lat': 55.055729, 'lon': 9.748221},
    # Dagrofas feed har koordinater 1-9 km fra butikkernes egne adresser. Adressen
    # svarer i alle syv tilfaelde til butikkens navn (LETKOEB Fjelstrup <-> Fjelstrup
    # Noerrevej), saa det er koordinatet der er forkert.
    ('Let-Køb', 'fjelstrup nørrevej 3'): {'lat': 55.323105, 'lon': 9.563612},
    ('Let-Køb', 'nykøbingvej 177'): {'lat': 54.804322, 'lon': 11.994108},
    ('Let-Køb', 'møllevej 21'): {'lat': 54.741822, 'lon': 11.957523},
    ('Let-Køb', 'svendborgvej 1'): {'lat': 55.178479, 'lon': 10.524476},
    # LETKØB Kramnitze: kaedens pin staar paa en gaard paa Klokkerholmsvej 2/4, 6,9 km fra
    # butikken, og 'Kramnitsevej' findes ikke i DAR. CVR-P-enheden 1027210194 (Kramnitze
    # Købmand ApS, branche 471120) har Kramnitzevej 45A, og BBR har en butiksbygning (322,
    # 335 m2) 2 m fra DAR-punktet for 45A. Stod forkert paa kortet fra 10-09 til 02-10-2026
    # (fundet i review; refresh_retail parrede den paa navn og saa aldrig afstanden).
    ('Let-Køb', 'kramnitsevej 45'): {'street': 'Kramnitzevej 45A', 'lat': 54.704932, 'lon': 11.258109},
    ('Min Købmand', 'amtoftvej 22'): {'lat': 57.007704, 'lon': 8.941656},
    ('Min Købmand', 'holmeåvej 15'): {'lat': 55.605104, 'lon': 8.940223},
    ('MENY', 'blåvandvej 26'): {'lat': 55.555522, 'lon': 8.133708},
    # MENY's eget feed (api.meny.dk) har for fire butikker en pin, der ikke er butikkens (15-10-2026):
    # Naestved staar ved Ved Stadion 2, 607 m fra DAR-punktet for Østergade 16; Vaerloese, Sønder Omme og
    # Låsby har byens koordinat i hele bueminutter (55.7833/12.3833 = 55°47'/12°23' osv.), 502-600 m fra
    # butikken. Adressen er rigtig: Lagkagehusets egne data har samme adresse (Naestved, Vaerloese), og OSM's
    # Meny-objekter staar 2-20 m fra DAR-punkterne. Vaerdien er DAR-punktet for adressen.
    ('MENY', 'østergade 16-18'): {'lat': 55.228761, 'lon': 11.7618},
    ('MENY', 'bymidten 23'): {'lat': 55.784261, 'lon': 12.373859},
    ('MENY', 'vejlevej 8'): {'lat': 55.838006, 'lon': 8.897826},
    ('MENY', 'hovedgaden 11-13'): {'lat': 56.150852, 'lon': 9.808743},
    # (Lagkagehuset 'Rønnede Meny', 15-10-2026, er fjernet 18-11-2026: caféerne i MENY udelades i
    # sources.lagkagehuset(), saa posten ville aldrig ramme og blive meldt som KILDEFEJL UBRUGT.)
    ('SPAR', 'skomagertorvet 7'): {'lat': 56.981296, 'lon': 9.637495},
    # synoptik.dk's koordinat for Amager Centret er Holmbladsgade-butikkens punkt.
    ('Synoptik', 'reberbanegade 3'): {'lat': 55.662829, 'lon': 12.603788},
    # thansen: kaedens egen liste (eTilbudsavis/Tjek) er den rigtige POPULATION, men
    # dens tekst er ikke altid en DAR-adresse (centernavne, "8-10", historiske
    # betegnelser), og fire koordinater ligger 259-1.712 m fra butikken - kaeden har
    # opdateret adressen men ikke pinnen (Skive staar stadig ved den gamle butik paa
    # Holstebrovej 68A). Vaerdierne er LAEST FRA CSV'EN 29-09-2026, ikke skrevet i haanden.
    # thansen Bramming: kaedens koordinat ligger 259 m fra adressen
    ('thansen', 'vardevej 4d'): {'street': 'Vardevej 4D', 'postnr': '6740', 'lat': 55.469040, 'lon': 8.678335},
    # thansen Brøndby: kaeden skriver 'Roskildevej 537'
    ('thansen', 'roskildevej 537'): {'street': 'Roskildevej 537A', 'postnr': '2605', 'lat': 55.667621, 'lon': 12.421145},
    # thansen Egå: kaeden skriver 'Gåseagervej 8-10'
    ('thansen', 'gåseagervej 8-10'): {'street': 'Gåseagervej 10B', 'postnr': '8250', 'lat': 56.213889, 'lon': 10.280975},
    # thansen Esbjerg: kaeden skriver 'Gl. Vardevej 233'
    ('thansen', 'gl. vardevej 233'): {'street': 'Gl Vardevej 233', 'postnr': '6715', 'lat': 55.507377, 'lon': 8.451489},
    # thansen Faaborg: kaedens koordinat ligger 342 m fra adressen
    ('thansen', 'markedspladsen 7d'): {'street': 'Markedspladsen 7D', 'postnr': '5600', 'lat': 55.099784, 'lon': 10.242799},
    # thansen Frederikshavn: kaeden skriver 'H.C. Ørstedsvej 1'
    ('thansen', 'h.c. ørstedsvej 1'): {'street': 'H.C. Ørsteds Vej 1', 'postnr': '9900', 'lat': 57.445068, 'lon': 10.494324},
    # thansen Frederiksværk: kaeden skriver 'Industrivej 1B'
    ('thansen', 'industrivej 1b'): {'street': 'Industrivej 1K', 'postnr': '3300', 'lat': 55.978611, 'lon': 12.004594},
    # thansen Grindsted: kaeden skriver 'Trehøjevej 14'
    ('thansen', 'trehøjevej 14'): {'street': 'Trehøjevej 14A', 'postnr': '7200', 'lat': 55.763830, 'lon': 8.899600},
    # thansen Hadsten: kaeden skriver 'Gadebergcentret'
    ('thansen', 'gadebergcentret'): {'street': 'Gammel Sellingvej 1B', 'postnr': '8370', 'lat': 56.321722, 'lon': 10.043318},
    # thansen Haslev: kaeden skriver 'Lysholm Allé 87'
    ('thansen', 'lysholm allé 87'): {'street': 'Lysholm Alle 87', 'postnr': '4690', 'lat': 55.328527, 'lon': 11.931921},
    # thansen Holbæk: kaeden skriver 'Holbæk Megacenter'
    ('thansen', 'holbæk megacenter'): {'street': 'Frejasvej 14', 'postnr': '4300', 'lat': 55.704311, 'lon': 11.672046},
    # thansen Horsens: kaeden skriver 'Høegh Guldbergsgade 15E'
    ('thansen', 'høegh guldbergsgade 15e'): {'street': 'Høegh Guldbergs Gade 15E', 'postnr': '8700', 'lat': 55.854156, 'lon': 9.851458},
    # thansen Korsør: kaeden skriver 'Motalavej 145'
    ('thansen', 'motalavej 145'): {'street': 'Motalavej 145B', 'postnr': '4220', 'lat': 55.349718, 'lon': 11.141601},
    # thansen Køge: kaeden skriver 'Gl. Lyngvej 21C'
    ('thansen', 'gl. lyngvej 21c'): {'street': 'Gammel Lyngvej 21C', 'postnr': '4600', 'lat': 55.481939, 'lon': 12.182985},
    # thansen Maribo: kaeden skriver 'Vesterbrogade 1 c'
    ('thansen', 'vesterbrogade 1 c'): {'street': 'Vesterbrogade 1C', 'postnr': '4930', 'lat': 54.774876, 'lon': 11.493188},
    # thansen Ribe: kaeden skriver 'Marskcentret'
    ('thansen', 'marskcentret'): {'street': 'Moltkes Alle 12', 'postnr': '6760', 'lat': 55.334581, 'lon': 8.772820},
    # thansen Rødovre: kaeden skriver 'Sandbækvej 3'
    ('thansen', 'sandbækvej 3'): {'street': 'Sandbækvej 3A', 'postnr': '2610', 'lat': 55.693005, 'lon': 12.430812},
    # thansen Skive: kaedens koordinat ligger 470 m fra adressen
    ('thansen', 'østergårdsbakken 5'): {'street': 'Østergårdsbakken 5', 'postnr': '7800', 'lat': 56.569789, 'lon': 8.997008},
    # thansen Svendborg: kaeden skriver 'Svendborg Storcenter'
    ('thansen', 'svendborg storcenter'): {'street': 'Vestergade 167D', 'postnr': '5700', 'lat': 55.063416, 'lon': 10.588694},
    # thansen Tønder: kaeden skriver 'Ndr. Landevej 26c'; kaedens koordinat ligger 1712 m fra adressen
    ('thansen', 'ndr. landevej 26c'): {'street': 'Centerbuen 4', 'postnr': '6270', 'lat': 54.951120, 'lon': 8.886813},
    # thansen Vejle Nord: kaeden skriver 'Solkilde Allé 5b'
    ('thansen', 'solkilde allé 5b'): {'street': 'Solkilde Alle 5B', 'postnr': '7100', 'lat': 55.725245, 'lon': 9.583609},
    # thansen Viborg: kaeden skriver 'Viborg Storcenter'
    ('thansen', 'viborg storcenter'): {'street': 'Holstebrovej 81M', 'postnr': '8800', 'lat': 56.446545, 'lon': 9.364496},
    # thansen Ølstykke: kaeden skriver 'Egedal Storbutikker'
    ('thansen', 'egedal storbutikker'): {'street': 'Valdemarsvej 1B', 'postnr': '3650', 'lat': 55.777221, 'lon': 12.184014},
}

# Fjerne naale (18-11-2026, brugerens «kun hvis det giver mening»): kaedens egen adressetekst og CVR er enige om
# adressen, men kaedens nål stod 264-944 m vaek paa en anden vej. Naalen flyttes til adressens DAR-punkt; uden posten
# her var kaedens gamle punkt blevet en NY BUTIK hver mandag (Matas hedder alle «Matas», saa navnet kan ikke parre).
# Belaeg pr. post: kaedens adresse (18-11-2026) | CVR-enheden paa adressen | flytning.
KILDEFEJL.update({
    # Storvorde Sejlflod Apotek: kaeden «Rødhøjvej 2» | CVR Storvorde Sejlflod Apotek (aktiv) | 547 m
    ('Apotek', 'rødhøjvej 2'): {'lat': 57.000115, 'lon': 10.101044},
    # Matas: kaeden «Rosensgade 27» | CVR Matas 16985 (aktiv) | 439 m
    ('Matas', 'rosensgade 27'): {'lat': 55.972316, 'lon': 10.14637},
    # SPAR Vissenbjerg: kaeden «Vestergade 9» | CVR SPAR Vissenbjerg ApS (aktiv) | 432 m
    ('SPAR', 'vestergade 9'): {'lat': 55.385799, 'lon': 10.130366},
    # SPAR Holstebro, Borbjerg: kaeden «Købmandsgade 1, Borbjerg» | CVR Spar/ Bjørn Ryttersgaard Jacobsen (aktiv) | 431 m
    ('SPAR', 'købmandsgade 1, borbjerg'): {'lat': 56.406834, 'lon': 8.75074},
    # Matas: kaeden «Egedal Centret 72-74» | CVR MATAS 18880 (aktiv) | 418 m
    ('Matas', 'egedal centret 72-74'): {'lat': 55.768126, 'lon': 12.19169},
    # Netto Vallensbæk: kaeden «Vallensbæk Stationstorv 52» | CVR NETTO (aktiv) | 413 m
    ('Netto', 'vallensbæk stationstorv 52'): {'lat': 55.622692, 'lon': 12.389248},
    # Matas: kaeden «Nærum Vænge Torv 12-14» | CVR MATAS 16888 (aktiv) | 406 m
    ('Matas', 'nærum vænge torv 12-14'): {'lat': 55.814499, 'lon': 12.529749},
    # Netto Brede: kaeden «Lystoftevej 52» | CVR NETTO BREDE TORV (aktiv) | 389 m
    ('Netto', 'lystoftevej 52'): {'lat': 55.793736, 'lon': 12.504478},
    # MENY Roslev: kaeden «Sallingsundvej 2-4» | CVR MENY Roslev (aktiv) | 350 m
    ('MENY', 'sallingsundvej 2-4'): {'lat': 56.701198, 'lon': 8.990261},
    # MENY Viborg: kaeden «Marsk Stigs Vej 2B» | CVR MENY Viborg Marsk Stigs Vej (aktiv) | 283 m
    ('MENY', 'marsk stigs vej 2b'): {'lat': 56.443423, 'lon': 9.390106},
    # Netto Rørby: kaeden «Gl. Sorøvej 6» | CVR Netto Rørby (aktiv) | 279 m
    ('Netto', 'gl. sorøvej 6'): {'lat': 55.645128, 'lon': 11.160208},
    # Apoteket Værløse Gågaden: kaeden «Bymidten 55» | CVR Apoteket Værløse Gågaden (aktiv) | 264 m
    ('Apotek', 'bymidten 55'): {'lat': 55.783291, 'lon': 12.374794},
    # Imerco Aabybro: kaeden «Aabybrocentret 7» | CVR Imerco Aabybro (aktiv) | 944 m
    ('Imerco', 'aabybrocentret 7'): {'lat': 57.159573, 'lon': 9.734053},
    # Tøjeksperten Storcenter Nord: kaeden «Finlandsgade 17» | CVR TØJEKSPERTEN STORCENTER NORD (aktiv) | 569 m
    ('Tøjeksperten', 'finlandsgade 17'): {'lat': 56.169353, 'lon': 10.188777},
    # Sport 24 Outlet Næstved: kaeden «Vestergårdsvej 42» | CVR Sport 24 Outlet Næstved (aktiv) | 286 m
    ('Sport 24 Outlet', 'vestergårdsvej 42'): {'lat': 55.254589, 'lon': 11.795134},
    # Kop & Kande Østerbro ved Søerne: kaeden «Østerbrogade 56» | CVR KOP & KANDE ØSTERBRO ApS (aktiv) | 284 m
    ('Kop & Kande', 'østerbrogade 56'): {'lat': 55.697735, 'lon': 12.57924},
})


_KF_TRANSLIT = str.maketrans({'æ': 'ae', 'ø': 'o', 'å': 'a', 'é': 'e', 'ä': 'ae', 'ö': 'o', 'ü': 'u'})
_KF_INDEKS = {}


def _kf_norm(gade):
    """Gadetekst uden stavemaade: 'Fælledvej 1' og 'Faelledvej 1' -> 'faelledvej 1'; 'Nørre Allé' og 'Noerre Alle' ->
    'norre alle'; 'Jægergårdsgade', 'Jaegergaardsgade' og 'Jaegergardsgade' (roamingkortet 01-12-2026) ->
    'jaegergardsgade'. å skrives baade 'aa' og 'a', ø baade 'oe' og 'o'."""
    g = ' '.join(unicodedata.normalize('NFC', gade or '').lower().translate(_KF_TRANSLIT).split())
    return g.replace('aa', 'a').replace('oe', 'o')


def _kfnoegle(r):
    """(maerke, gadetekst), som noeglen i KILDEFEJL er skrevet. Q8Truck's roamingkort skiftede stavemaade fire gange
    paa to uger ('Norre', 'Stejlhoj', 'Lykkebaekvej', 'Faelledvej' 17-11 -> med æøå 23-30/11-2026), og hver gang
    ramte posten intet, og kørslen lyste roedt. En post rammer nu, uanset om kilden staver med æøå eller ae/o/aa."""
    b, g = r.get('brand'), ' '.join((r.get('street') or '').lower().split())
    if (b, g) in KILDEFEJL:
        return (b, g)
    noegle = (id(KILDEFEJL), len(KILDEFEJL))
    if _KF_INDEKS.get('noegle') != noegle:
        _KF_INDEKS.clear()
        _KF_INDEKS['noegle'] = noegle
        _KF_INDEKS['idx'] = {(kb, _kf_norm(kg)): (kb, kg) for kb, kg in KILDEFEJL}
    return _KF_INDEKS['idx'].get((b, _kf_norm(g)), (b, g))


# Hvilke maerker _ret_kildefejl er kaldt for, og hvilke noegler der ramte (20-10-2026). refresh_retail nulstiller dem
# foer hver henter, samler dem over hele koerslen og melder en post, som ingen kildepost har ramt (KILDEFEJL UBRUGT):
# Fri BikeShop Skagens post fra 30-09-2026 holdt butikken paa den lukkede adresse, og da kaeden skrev 'Vestre Strandvej
# 4' om til '4B' 19-10, saa det kun ud som en almindelig koordinat-afvigelse.
# KILDEFEJL_TVETYDIG: noegler, der ramte kildeposter mere end KILDEFEJL_TVETYDIG_M fra hinanden (se _ret_kildefejl).
KILDEFEJL_KALDT, KILDEFEJL_RAMT, KILDEFEJL_TVETYDIG = set(), set(), set()
KILDEFEJL_TVETYDIG_M = 1000


def _ret_kildefejl(rows):
    """Anvend KILDEFEJL paa en henters raekker (og noter maerkerne og de noegler, der ramte).

    Noeglen er maerke + kildens gadetekst UDEN postnummer. Rammer den poster mere end 1 km fra hinanden, er det to
    butikker: 04-11-2026 skulle ('SuperBrugsen', 'bredgade 5') holde SuperBrugsen Hårlevs pin, men SuperBrugsen Karup
    har ogsaa Bredgade 5, saa proevekoerslen flyttede Karups post til Hårlev og gav en falsk NY BUTIK og en falsk
    MULIG LUKNING. En saadan post anvendes ikke (med --apply var Karup ellers blevet tilfoejet en gang til), og
    refresh_retail melder KILDEFEJL TVETYDIG. Poster paa samme sted (et bil- og et lastbilanlaeg) rettes begge."""
    grupper = {}
    for r in rows:
        k = _kfnoegle(r)
        if k in KILDEFEJL:
            grupper.setdefault(k, []).append(r)
    tvetydig = set()
    for k, rr in grupper.items():
        pkt = []
        for r in rr:
            try:
                pkt.append((float(r['lat']), float(r['lon'])))
            except (KeyError, TypeError, ValueError):
                pass
        if any(_afst_m(*a, *b) > KILDEFEJL_TVETYDIG_M for i, a in enumerate(pkt) for b in pkt[i + 1:]):
            tvetydig.add(k)
    for r in rows:
        KILDEFEJL_KALDT.add(r.get('brand'))
        k = _kfnoegle(r)
        f = KILDEFEJL.get(k)
        if f:
            KILDEFEJL_RAMT.add(k)
            if k in tvetydig:
                KILDEFEJL_TVETYDIG.add(k)
            else:
                r.update(f)
    return rows


def _uniq(rows):
    """Fjern kildens egne dubletter: samme navn OG samme koordinat.

    7-eleven.dk lister "7-Eleven Bispebjerg Hospital" to gange med identiske
    koordinater; netto.dk har Svinninge som to store-id'er 60 m fra hinanden.
    Uden dette kom dubletterne igen ved hver ugentlig koersel."""
    set_, ud = set(), []
    for r in rows:
        k = ((r.get('name') or '').strip().lower(),
             round(float(r['lat']), 6) if r.get('lat') else None,
             round(float(r['lon']), 6) if r.get('lon') else None)
        if k in set_:
            continue
        set_.add(k); ud.append(r)
    return ud


def _naer_uniq(rows, m=120):
    """Som _uniq, men fanger ogsaa dubletter der ligger LIDT fra hinanden.

    netto.dk's feed har Svinninge to gange med samme navn og adresse, men 60 m
    mellem koordinaterne, saa _uniq's eksakte sammenligning misser den."""
    import math as _m
    ud = []
    for r in rows:
        try:
            la, lo = float(r['lat']), float(r['lon'])
        except (TypeError, ValueError, KeyError):
            ud.append(r); continue
        dub = False
        for o in ud:
            try:
                oa, ob = float(o['lat']), float(o['lon'])
            except (TypeError, ValueError, KeyError):
                continue
            # Navn ALENE duer ikke: alle Matas-raekker hedder "Matas", saa en Matas og
            # en Matas LIFE 8 m fra hinanden i Frederiksberg Centret blev slaaet
            # sammen. Gaden skal med — den skelner de to formater.
            if (o.get('name') or '').strip().lower() != (r.get('name') or '').strip().lower():
                continue
            if ' '.join((o.get('street') or '').lower().split()) != \
               ' '.join((r.get('street') or '').lower().split()):
                continue
            R = 6371000.0; rad = _m.pi / 180
            x = (oa - la) * rad; y = (ob - lo) * rad
            d = 2 * R * _m.asin(_m.sqrt(_m.sin(x / 2) ** 2 +
                                        _m.cos(la * rad) * _m.cos(oa * rad) * _m.sin(y / 2) ** 2))
            if d < m:
                dub = True; break
        if not dub:
            ud.append(r)
    return ud


def coop():
    """Coops fire kaeder (Coop 365discount, Brugsen, SuperBrugsen, Kvickly) fra
    eTilbudsavis/Tjek, som Coop selv fodrer. Se _tjek().

    30-09-2026: erstatter POST coop.dk/umbraco/api/Chains/GetAllStores. robots.txt paa
    coop.dk og alle fire kaededomaener forbyder /umbraco/ for alle bots, og det var den
    sti henteren kaldte hver uge. Kaedernes sitemaps (/find-butik/<navn>/<id>/) er
    tilladte, men butikssiderne henter adresse og koordinat i browseren fra samme
    /umbraco/-API, saa sitemaps'ene giver kun listen - ikke hvor butikkerne ligger.

    Kontrolleret 30-09-2026 mod vores 864 Coop-raekker, der kom fra /umbraco/-API'et:
    alle 864 genfundet inden for 150 m (365discount 320/320, Brugsen 264/264,
    SuperBrugsen 218/218, Kvickly 62/62). Tjek havde allerede fjernet Brugsen Virklund
    (lukket 24-09-2026) og havde SuperBrugsen Virklund (aabnet samme dag). Kaedernes
    sitemaps har 873 butikssider; forskellen er faengselsbutikker og et bageriudsalg,
    som /umbraco/-API'et heller ikke gav en koordinat for. Tjek er dermed IKKE
    foraeldet for Coop, som det er for Kvik og Fluegger (se _tjek).

    FAELDER:
      * Tjek kalder kaeden '365discount' og butikkerne '365discount <sted>'; vores
        maerke hedder 'Coop 365discount', butiksnavnene '365discount <sted>' - derfor
        praefikset. Uden det blev navnet 'Coop 365discount 365discount Struer'.
      * Kvickly-forhandleren har ogsaa vinbutikken 'Kvickly Odder MEGAVIN' (Stampmøllevej
        52B), som /umbraco/-API'et ikke leverede og som ikke er et supermarked.
      * Tjek har faengselsbutikken SuperBrugsen Søbysøgård Fængsel (Søvej 27). Den er
        ikke aaben for offentligheden og udelades i refresh_retail.UDELADT."""
    out = []
    for brand, forhandler, praefiks, n in COOP_TJEK:
        out += _tjek(forhandler, brand, forventet=n, prefiks=praefiks,
                     behold=lambda s: 'megavin' not in (s.get('name') or '').lower())
    return out

def netto():
    """netto.dk/find-butik/ er server-renderet Next.js (app-router). Butikslisten
    ligger i RSC-payloaden under noeglen "initialStores" — IKKE i __NEXT_DATA__,
    og IKKE i et API vi kan kalde direkte.

    FAELDE: payloaden er dobbelt-escapet (\\" i HTML'en). _flight() samler og
    afescaper chunkene; derefter kan _json_after finde noeglen. Koordinat er
    coordinates = [lon, lat] — omvendt raekkefoelge, som hos Coop. ÉN butik
    (Frederiksborgvej 71, 2400 Koebenhavn NV) kommer dog som [lat, lon];
    _dk_koord() retter den.
    Forventet: 584."""
    raw = _flight(_text('https://netto.dk/find-butik/', 120))
    arr = _json_after(raw, 'initialStores', '[')
    out = []
    for x in arr:
        a = x.get('address') or {}
        c = (x.get('coordinates') or []) + [None, None]
        lat, lon = _dk_koord(c[1], c[0])
        # Kilden HAR butiksnavne ("Netto Oebro", "Netto Chr. Moellers Plads").
        # Parseren byggede foer navnet af gade+by, saa popuppen viste adressen to
        # gange og butikkens eget navn gik tabt paa alle 582 raekker.
        out.append({'brand': 'Netto',
                    'name': (x.get('name') or '').strip() or
                            ((a.get('street') or '') + ', ' + (a.get('city') or '')).strip(', '),
                    'street': (a.get('street') or '').strip(),
                    'postnr': str(a.get('zip') or ''), 'by': (a.get('city') or '').strip(),
                    'lat': lat, 'lon': lon})
    # KILDEFEJL anvendes (18-11-2026): Netto Vallensbæk, Brede og Rørby stod 279-413 m fra deres adresser.
    return _ret_kildefejl(_naer_uniq(out))

def seven_eleven():
    """7-Eleven. /find-butik/ er server-renderet HTML: hver butik er en
    <div class="store-listing" data-latitude=".." data-longitude=".."> med <h3>navn</h3>
    og <address>gade<br/>postnr by</address>.

    FAELDER:
      * <address> er HTML-escapet (K&#xF8;benhavn) — skal unescapes.
      * <h3> er ofte "Gade nr, BY" og altsaa ikke et rigtigt butiksnavn; brug det
        som det er, men saet "7-Eleven " foran naar det ikke allerede staar der.
      * Laget kom tidligere fra OSM. Antallet stemte (172=172), men populationen var
        en anden: 8 af kaedens butikker manglede og 8 CSV-raekker fandtes ikke hos
        kaeden. Derfor denne henter — afstem raekke for raekke, ikke paa totalen.
    Forventet: 172."""
    h = _text('https://www.7-eleven.dk/find-butik/', 120)
    out = []
    for m in re.finditer(r'class="store-listing"[^>]*data-latitude="([-\d.]+)"[^>]*'
                         r'data-longitude="([-\d.]+)"(.*?)</address>', h, re.S):
        lat, lon, blok = _f(m.group(1)), _f(m.group(2)), m.group(3)
        h3 = re.search(r'<h3>(.*?)</h3>', blok, re.S)
        ad = re.search(r'<address>(.*?)$', blok, re.S)
        if not ad:
            continue
        linjer = [_html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
                  for x in re.split(r'<br\s*/?>', ad.group(1))]
        linjer = [x for x in linjer if x]
        gade = linjer[0] if linjer else ''
        pnby = re.match(r'(\d{4})\s+(.*)$', linjer[1]) if len(linjer) > 1 else None
        navn = _html.unescape(re.sub(r'<[^>]+>', '', h3.group(1))).strip() if h3 else ''
        # <h3> er som regel selve adressen ("Torvegade 49, KBH K"). Er den blot gaden
        # igen, saa brug byen i stedet — ellers viser popuppen adressen to gange,
        # praecis som Netto-raekkerne gjorde.
        # <h3> er som regel adressen plus en forkortet by ("Torvegade 49, KBH K").
        # Kaeden har ikke rigtige butiksnavne, saa gaden ER det mest sigende navn —
        # men by-halen skal vaek, ellers staar byen to gange i popuppen.
        kerne = re.sub(r'^7-?eleven\s*', '', navn, flags=re.I).strip()
        kerne = re.sub(r',\s*[^,]*$', '', kerne).strip() if ',' in kerne else kerne
        navn = ('7-Eleven ' + (kerne or gade)).strip()
        out.append({'brand': '7-Eleven', 'name': navn or '7-Eleven',
                    'street': gade, 'postnr': pnby.group(1) if pnby else '',
                    'by': pnby.group(2).strip() if pnby else '', 'lat': lat, 'lon': lon})
    return _uniq(out)

def thansen():
    """thansen (T. Hansen Gruppen A/S, CVR 15242485) fra kaedens EGEN butiksliste.

    Kilden er eTilbudsavis' butiks-API (Tjek), som kaeden selv fodrer:
    squid-api.tjek.com/v2/stores?dealer_ids=bf85Cg. Den gav 29-09-2026 praecis 86
    butikker - samme tal som kaeden selv oplyser - og CVR bekraeftede 82 af dem paa
    samme adresse og de sidste 4 paa et gammelt nabonummer. Hverken squid-api.tjek.com
    (ingen robots.txt) eller tjek.com (Allow: /) forbyder hentning. API'et er
    udokumenteret; forsvinder det, skal fejlen vaere hoej, ikke tavs.

    thansen.dk selv svarer 403 Forbidden til automatiserede klienter (29-09-2026),
    ogsaa paa robots.txt.

    HVORFOR IKKE OSM LAENGERE: det OSM-baserede lag havde kun 63 af 86 rigtige.
    13 pins var forkerte - flyttede butikker (Glostrup, Maribo, Ikast, Grenaa,
    Lemvig, Slagelse, Tilst, Hobro, Nykoebing F, Helsinge), en dublet (Skive), en
    byggeplads (Bjerringbro) og en butik der foerst aabner 30-10-2026 (Holstebro
    Hyldgaardvej). OSM OG openhours.dk var enige om flere af de forkerte: to
    kilder der kopierer samme foraeldede oplysning er ikke to bekraeftelser.

    FAELDER:
      * Kaedens tekst er ikke altid en DAR-adresse, og fire koordinater er
        foraeldede. Begge dele rettes via KILDEFEJL (noeglet paa kaedens gadetekst).
      * Kaedens KOORDINAT er ikke til at stole paa, dens ADRESSE er: i alle fire
        tilfaelde laa vores pin 7-25 m fra adressens officielle punkt, kaedens
        257-1.712 m vaek.
    Forventet: ~86."""
    return _tjek('bf85Cg', 'thansen', forventet=(60, 130))


TJEK_GENNEMLOEB = 10            # se _tjek: Tjek's offset-sider er ikke stabile


def _tjek(dealer_id, brand, forventet, prefiks=None, behold=None):
    """En kaedes EGEN butiksliste fra eTilbudsavis/Tjek (squid-api.tjek.com), som kaeden
    selv fodrer. Bygget til thansen (29-09-2026: praecis kaedens 86) og genbrugt til
    kaeder uden officiel henter.

    FAELDER (maalt):
      * country.id == 'DK' omfatter Faeroeerne, Island og Groenland (Sport 24 har 9
        dér). Kraev et 4-cifret postnr og en koordinat i DK-boksen.
      * Kaedens ADRESSE er til at stole paa, dens KOORDINAT ikke altid (thansen:
        fire pins 259-1.712 m vaek). Den slags rettes i KILDEFEJL.
      * "Kolding (Sdr. Ringvej)" -> "Kolding Sdr. Ringvej": to butikker i samme by.
      * En forhandler kan rumme andre kaeder (Salling: Matinique, Hugo, Boss) -
        filtrér med behold(butik) -> bool.
    forventet = (min, max); uden for det er en koerselsfejl, ikke lukninger/aabninger.

    BRUG KUN HVOR LISTEN ER EFTERPROEVET. Tjek-listen er kaedens tilbudsavis-opsaetning,
    ikke dens butiksregister, og mange kaeder rydder den ikke op. Gennemgang 29-30/9-2026
    (16 kaeder, 173 uoverensstemmelser, efterforsker + skeptiker pr. post):
      * PAALIDELIG: thansen (praecis 86), Harald Nyborg (3 manglende fundet).
      * BRUGBAR MED FORBEHOLD: Normal (8 manglende fundet, men listen har ogsaa
        kaedens cafe 'Original' i Silkeborg og en butik foer aabningsdagen).
      * FORAELDET - brug kaedens egen butiksfinder: Kvik (kvik.dk/find-butik har 35 =
        vores 35; Tjek har 11 lukkede, bl.a. Roenne lukket 31/8-2023), Fluegger (egen
        liste 102 = vores; Tjek har lukkede og malerfirmaer der ikke laengere er Fluegger),
        Intersport (ikke ryddet op siden 2024: lukkede butikker og butikker der blev til
        Sport 24 i 2025), Louis Nielsen (Fisketorvet, lukket feb. 2023, staar der stadig).
      * DELMAENGDE (kun tilbudsavis-butikker): Bygma, Davidsen, Silvan.
      * BLANDER KAEDER: Salling (Matinique/Hugo/Boss), foetex (Outlet = non-food),
        Bilka ('Bilka Hjoerring' er A-Z).
    En foraeldet liste i refresh_retail ville GENINDFOERE lukkede butikker hver uge."""
    # Tjek's sidevisning er IKKE stabil: offset-siderne overlapper og springer butikker over fra kald til
    # kald (365discount 13-10-2026: 314, 308 og 314 forskellige af kaedens 320 i tre kald i traek, med
    # skiftende huller - i en fuld koersel blev det til 12 falske MULIG LUKNING). limit > 100 giver 400,
    # og order_by hjaelper ikke. Derfor gennemloebes listen flere gange, og butikkerne samles paa Tjek's
    # id, til TO gennemloeb i traek ikke finder nogen nye (ét tomt gennemloeb var ikke nok: det gav 308 i
    # én af tre proever, 13-10-2026); hoejst TJEK_GENNEMLOEB.
    set_, ud, tomme = set(), [], 0
    for gennemloeb in range(TJEK_GENNEMLOEB):
        nye, off = 0, 0
        while True:
            side = _json(f'https://squid-api.tjek.com/v2/stores?dealer_ids={dealer_id}&limit=100&offset={off}', 60)
            if not isinstance(side, list):
                raise RuntimeError(f'{brand}: uventet svar fra Tjek: {str(side)[:200]}')
            for b in side:
                k = b.get('id') or (b.get('name'), b.get('street'))
                if k not in set_:
                    set_.add(k)
                    ud.append(b)
                    nye += 1
            if len(side) < 100:
                break
            off += 100
        tomme = 0 if nye else tomme + 1
        if tomme >= 2:
            break
    else:
        # Loftet naaet, mens gennemloebene stadig fandt nye butikker: listen faldt ikke til ro, og en
        # ufuldstaendig liste giver falske lukninger (fundet af testene 14-10-2026).
        raise RuntimeError(f'{brand}: Tjek-listen faldt ikke til ro efter {TJEK_GENNEMLOEB} gennemløb '
                           f'({len(set_)} butikker) - bruges ikke')
    out = []
    for s in ud:
        if (s.get('country') or {}).get('id') != 'DK':
            continue
        if not re.fullmatch(r'\d{4}', str(s.get('zip_code') or '').strip()) or _dk_koord(s.get('latitude'), s.get('longitude'))[0] is None:
            continue
        if behold and not behold(s):
            continue
        navn = (s.get('name') or '').strip()
        m = re.match(r'(.*?)\s*\((.*)\)\s*$', navn)
        navn = f'{m.group(1)} {m.group(2)}' if m else navn
        # Coop kalder en butik 'COOP SuperBrugsen Hjørring' i overgangen efter et kaedeskift
        # (Kvickly -> SuperBrugsen, 10-2026); uden dette blev navnet 'SuperBrugsen COOP
        # SuperBrugsen Hjørring'. Coops andre tidligere 'Coop SuperBrugsen' hedder 'SuperBrugsen X'.
        navn = re.sub(r'(?i)^coop\s+(?=\S)', '', navn)
        pre = brand if prefiks is None else prefiks
        if pre and navn.lower().startswith(pre.lower()):
            navn = navn[len(pre):].strip(' -')
        out.append({'brand': brand, 'name': f'{pre} {navn}'.strip() if pre else navn,
                    'street': ' '.join((s.get('street') or '').split()),
                    'postnr': (s.get('zip_code') or '').strip(), 'by': (s.get('city') or '').strip(),
                    'lat': _f(s.get('latitude')), 'lon': _f(s.get('longitude'))})
    out = _ret_kildefejl(_uniq(out))
    lo, hi = forventet
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'{brand}: Tjek gav {len(out)} butikker (forventet {lo}-{hi}) '
                           f'- behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out

def rema():
    """REMA 1000's app-API: cphapp.rema1000.dk/api/v3/stores?per_page=1000.
    FAELDE: v1 og v2 svarer 405 Method Not Allowed — kun v3 virker. Uden
    per_page kommer der én side. Koordinat i location.latitude/longitude.
    `address` indeholder ofte centernavn efter et komma ("Reberbanen 7 st.,
    Cimbria Parken") — behold kun foerste led som gade.
    Forventet: 437."""
    d = _json('https://cphapp.rema1000.dk/api/v3/stores?per_page=1000')
    out = []
    for x in d.get('data', []):
        loc = x.get('location') or {}
        out.append({'brand': 'REMA 1000', 'name': (x.get('name') or '').strip(),
                    'street': (x.get('address') or '').split(',')[0].strip(),
                    'postnr': str(x.get('postal_code') or ''),
                    'by': (x.get('city') or '').strip(),
                    'lat': _f(loc.get('latitude')), 'lon': _f(loc.get('longitude'))})
    return _ret_kildefejl(out)

DAGROFA_SITES = [('MENY', 'https://api.meny.dk'),
                 ('SPAR', 'https://api.spar.dk'),
                 ('Min Købmand', 'https://api.xn--minkbmand-o8a.dk'),
                 ('Let-Køb', 'https://api.xn--letkb-yua.dk')]

def dagrofa():
    """Dagrofas fire kaeder koerer paa SAMME Drupal JSON:API — én parser, fire
    kaeder. Sti: /api/node/store paa hvert domaene (IDN-domaenerne er
    punycode: api.xn--minkbmand-o8a.dk = api.minkøbmand.dk,
    api.xn--letkb-yua.dk = api.letkøb.dk).

    FAELDER:
      * page[limit] er capped paa 50 — der SKAL pagineres. Folg links.next;
        den URL kommer tilbage som http:// og med et stort include=, som vi
        skriver om til https og fjerner (include henter billeder og gor svaret
        6x stoerre uden at tilfoeje adresser).
      * En side med limit=50 kan give 47-49 poster (upublicerede noder).
      * Adresse i attributes.field_address, koordinat i field_location.lat/lon.
      * Én Let-Koeb-post mangler koordinat: 'LETKØB H.C. Ørstedsvej - Shopbox',
        oprettet og sidst aendret 09-08-2022, med adressen Classensgade 44, 2100 -
        MIN KØBMAND København Ø's adresse. Det er en efterladt skabelonpost, ikke en
        butik (efterproevet 01-10-2026). refresh_retail springer poster uden
        koordinat over og melder dem som INFO.
    Forventet: 491 i alt (Min Købmand 167, SPAR 138, MENY 116, Let-Køb 70)."""
    out = []
    for brand, base in DAGROFA_SITES:
        url = base + '/api/node/store?page%5Blimit%5D=50'
        while url:
            d = _json(url)
            for x in d.get('data', []):
                a = x.get('attributes') or {}
                ad = a.get('field_address') or {}
                lo = a.get('field_location') or {}
                if (ad.get('country_code') or 'DK') != 'DK':
                    continue
                out.append({'brand': brand, 'name': (a.get('title') or '').strip(),
                            'street': (ad.get('address_line1') or '').strip(),
                            'postnr': str(ad.get('postal_code') or ''),
                            'by': (ad.get('locality') or '').strip(),
                            'lat': _f(lo.get('lat')), 'lon': _f(lo.get('lon'))})
            nxt = ((d.get('links') or {}).get('next') or {}).get('href')
            url = re.sub(r'&include=[^&]*', '', nxt.replace('http://', 'https://')) if nxt else None
    return _ret_kildefejl(out)

LIDL_KEY = 'KxboQtt40BG4VpBL16IhaRd2CXh0QbAc'

def lidl():
    """Lidl via Schwarz-koncernens API. Kraever header x-apikey (noeglen ligger
    aabent i lidl.dk's frontend-bundle).

    FAELDER:
      * Stien er live.api.schwarz/odj/stores-api/v2/myapi/stores-frontend/stores
        — basen UDEN /stores svarer 404 "Invalid Path", og /stores/ med
        afsluttende skraastreg ligeledes.
      * Filtret heder country_code i snake_case; countryCode giver 404.
      * limit er cappet paa 250 (meta.total siger hvor mange der er i alt).
      * Data i items; koordinat i address.latitude/longitude — ikke i roden.
    Forventet: 171."""
    d = _json('https://live.api.schwarz/odj/stores-api/v2/myapi/stores-frontend/'
              'stores?country_code=DK&limit=250', headers={'x-apikey': LIDL_KEY})
    out = []
    for x in d.get('items', []):
        a = x.get('address') or {}
        gade = ' '.join(p for p in (a.get('streetName'), a.get('streetNumber')) if p)
        out.append({'brand': 'Lidl', 'name': (x.get('storeName') or '').strip(),
                    'street': gade.strip(), 'postnr': str(a.get('zip') or ''),
                    'by': (a.get('city') or '').strip(),
                    'lat': _f(a.get('latitude')), 'lon': _f(a.get('longitude'))})
    return out

def apoteker():
    """Danmarks Apotekerforening: apoteket.dk/Pharmacy/GetAllPharmacies -> 559
    enheder i data-listen.

    FAELDE: /GetAllPharmaciesCount svarer 540, ikke 559. Forskellen er ikke en
    fejl: 19 af enhederne har pharmacyNumber med suffiks -A1..-A3 og er
    APOTEKSUDSALG — en filial, ikke et apotek. Taellingen daekker kun apoteker.
    Udsalgene faar derfor deres eget maerke 'Apoteksudsalg', saa designreglen om
    korrekt brand-attribution holder.
    23-11-2026: nummereringen er lagt om - udsalgene har nu femcifrede numre ('08210') uden -A-suffiks, og koerslen
    meldte 'Apoteksudsalg: kilden naevner det slet ikke'. Kildens eget navn siger det ('Aakirkeby Apoteksudsalg',
    'Apoteksudsalg i Noord Center'; alle 20 femcifrede, 24-11-2026), saa navnet afgoer nu; suffikset er reserve.
    Forventet: 547 Apotek + 20 Apoteksudsalg (24-11-2026)."""
    d = _json('https://www.apoteket.dk/Pharmacy/GetAllPharmacies')
    out = []
    for x in d.get('data', []):
        nr = str(x.get('pharmacyNumber') or '')
        udsalg = bool(re.search(r'-A\d$', nr)) or 'apoteksudsalg' in (x.get('name') or '').lower()
        out.append({'brand': 'Apoteksudsalg' if udsalg else 'Apotek',
                    'name': (x.get('name') or '').strip(),
                    'street': (x.get('street') or '').strip(),
                    'postnr': str(x.get('zipCode') or ''),
                    'by': (x.get('city') or '').strip(),
                    'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))})
    return _ret_kildefejl(out)   # Nordborg-pinnen (se KILDEFEJL)

def matas():
    """Matas har intet butiks-API, men /find-butik lister alle butiks-slugs som
    /find-butik/<by>---<gade>, og HVER butiksside har schema.org-JSON-LD af typen
    HealthAndBeautyBusiness med baade address og geo.

    FAELDER:
      * Slug-formen er /find-butik/<slug>; /butik/<slug> (som ogsaa optraeder i
        HTML'en) svarer 400.
      * /butiksoversigt svarer 404 — indekset ER /find-butik.
      * 266 sider = 266 kald. Én af dem leverer ingen JSON-LD, saa udbyttet
        er 265; det er ikke en parserfejl.
    Forventet: 265 af 266 slugs (263 i CSV)."""
    h = _text('https://www.matas.dk/find-butik', 90)
    slugs = sorted(set(re.findall(r'"(/find-butik/[^"/]+)"', h)))
    urls = ['https://www.matas.dk' + s for s in slugs]
    return _ret_kildefejl(_pages(urls, lambda t, u: _ld_store(t, 'Matas')))

def loevbjerg():
    """Loevbjerg. Butikslisten ligger som en almindelig JS-literal
    `var locations = [...]` paa /butikker-aabningstider (Drupal-site, ingen API).
    Felterne heder lat/long (ikke lon!) og er TEKST. Forventet: 18."""
    h = _text('https://www.lovbjerg.dk/butikker-aabningstider', 60)
    # 30-11-2026: siden er lagt om, og 'var locations' er vaek (henteren fejlede: substring not found). Hver butik
    # staar nu som et kort: <div class="item ..." data-lat=".." data-long=".."> med navnet i <p class="text-bold"> og
    # adressen i <p class="address ...">gade<br>postnr by</p> - 36 kort for 18 butikker (hvert kort staar to gange).
    if 'var locations' not in h:
        out, set_ = [], set()
        for la, lo, blok in re.findall(r'<div class="item[^"]*"[^>]*?data-lat="([^"]+)"\s+data-long="([^"]+)"[^>]*>'
                                       r'(.*?)<div class="opening-hours', h, re.S):
            navn = re.search(r'<p class="text-bold">(.*?)</p>', blok, re.S)
            adr = re.search(r'<p class="address[^"]*">(.*?)</p>', blok, re.S)
            if not (navn and adr):
                continue
            linjer = [_ren(_html.unescape(re.sub(r'<[^>]+>', ' ', x))) for x in re.split(r'<br\s*/?>', adr.group(1))]
            linjer = [x.strip(' ,') for x in linjer if x.strip(' ,')]
            m = re.match(r'^(\d{4})\s+(.+)$', linjer[-1]) if linjer else None
            # Centerbutikker har centernavnet paa sin egen linje ('Tarup Centret' / 'Rugvang 36-38' / '5210 Odense NV'):
            # gaden er linjen foer postnummeret, som i den gamle liste.
            gade = linjer[-2] if len(linjer) >= 2 else ''
            post = {'brand': 'Løvbjerg', 'name': _ren(_html.unescape(navn.group(1))), 'street': gade,
                    'postnr': m.group(1) if m else '', 'by': m.group(2) if m else '', 'lat': _f(la), 'lon': _f(lo)}
            k = (post['name'], post['street'])
            if k not in set_:
                set_.add(k)
                out.append(post)
        if not 12 <= len(out) <= 30:
            raise RuntimeError(f'loevbjerg: {len(out)} butikker (forventet ~18) - siden er lagt om igen')
        return out
    i = h.index('[', h.index('var locations'))
    arr = json.loads(_balanced(h, i, '[', ']'))
    # address har ved centerbutikker centernavnet paa sin egen linje: "Tarup Centret
    # \nRugvang 36-38". Linjeskiftet endte inde i CSV-feltet (Tarup, Trøjborg; fundet
    # 30-09-2026). Kun sidste linje er gadeadressen; centret staar allerede i navnet.
    return [{'brand': 'Løvbjerg', 'name': _ren(x.get('title')),
             'street': _ren((x.get('address') or '').strip().split('\n')[-1]),
             'postnr': str(x.get('zip') or ''), 'by': (x.get('city') or '').strip(),
             'lat': _f(x.get('lat')), 'lon': _f(x.get('long'))} for x in arr]

# ================================================================ UDVALGSVARER
def imerco():
    """Imerco. ENHVER butiksside (type p71StoreDetailsPage) har hele
    butikslisten indlejret under noeglen "storeList" -> data[]. Der er altsaa
    ingen grund til at hente 165 sider — ét kald raekker.

    FAELDER:
      * storeList._count siger 200; det er sidestoerrelsen, ikke antallet.
        len(data) er 165.
      * name er "Imerco Home <by>" for Home-butikkerne. De faar deres EGET maerke
        'Imerco Home' (41 butikker) — samme regel som H&M HOME, IKEA
        bestillingssted og Sport 24 Outlet. Laa de under 'Imerco', sagde de fire
        afgoerelser fire forskellige ting.
      * /butikker svarer 404 — stien er /find-imerco/<slug>.
      * KILDEFEJL anvendes (18-11-2026): Imerco Aabybros nål stod 944 m fra Aabybro Centret 7.
    Forventet: 165."""
    h = _text('https://www.imerco.dk/find-imerco/imerco-aarhus-store-torv', 90)
    L = _json_after(h, 'storeList')['data']
    return _ret_kildefejl([{'brand': 'Imerco Home' if (x.get('name') or '').strip().startswith('Imerco Home')
                                     else 'Imerco',
                            'name': (x.get('name') or '').strip(),
                            'street': (x.get('address1') or '').strip(),
                            'postnr': str(x.get('postalCode') or ''), 'by': (x.get('city') or '').strip(),
                            'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))}
                           for x in L if (x.get('countryCode') or 'DK') == 'DK'])

def kopkande():
    """Kop & Kande koerer samme Umbraco-platform som Imerco (samme ejer), men
    noeglen heder "stateCmsStores" og ligger paa /find-butik.

    FAELDER:
      * Domaenet er kop-kande.dk. kopkande.dk og kopogkande.dk findes ikke /
        redirecter; www.kopkande.dk har intet DNS.
      * /butikker svarer 404 — stien er /find-butik.
      * latitude/longitude er TEKST, og hver post har et description-felt med
        HTML der indeholder baade { og } — derfor skal udklippet vaere
        strengbevidst (_balanced), ikke et regex.
      * `country` er fritekst og staves TRE maader for Danmark: 'Danmark' (50),
        'Denmark' (1) og 'DK' (1). Et filter paa 'Danmark' alene taber to
        butikker. De 4 oevrige poster er Groenland, Island, Faeroerne og Kina
        og SKAL ud.
    Forventet: 56 poster, hvoraf 52 danske."""
    h = _text('https://kop-kande.dk/find-butik', 90)
    L = _json_after(h, 'stateCmsStores', '[')
    # KILDEFEJL anvendes (18-11-2026): Kop & Kande Østerbro ved Søernes nål stod 284 m fra Østerbrogade 56.
    return _ret_kildefejl([{'brand': 'Kop & Kande', 'name': (x.get('storeName') or '').strip(),
                            'street': (x.get('address') or '').strip(),
                            'postnr': str(x.get('postalCode') or ''), 'by': (x.get('city') or '').strip(),
                            'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))}
                           for x in L
                           if (x.get('country') or 'Danmark').strip().lower() in ('danmark', 'denmark', 'dk')])

def sport24():
    """Sport 24. /stores/ er Next.js pages-router; butikslisten ligger i
    __NEXT_DATA__ under "stores".

    FAELDER:
      * /butikker svarer 308 med tom body — stien er /stores/ MED skraastreg.
      * locationCoordinates er ÉN streng "lat,lon" — ikke to felter.
      * `type` skiller de to kaeder: 'Sport 24' (61), 'Sport 24 Outlet' (58) og
        3 kombinationsbutikker ('SPORT 24 & SPORT 24 OUTLET'). Vi bruger type
        som maerke, jf. designreglen om korrekt brand-attribution; de tre
        kombi-butikker faar 'Sport 24' (den primaere kaede paa adressen).
    Forventet: 122 (64 Sport 24 + 58 Sport 24 Outlet; 112 i CSV, hvor de to
    kaeder var slaaet sammen under ét maerke)."""
    d = _next_data(_text('https://www.sport24.dk/stores/', 90))
    L = next(x for x in _find_key(d, 'stores') if isinstance(x, list) and x
             and isinstance(x[0], dict) and 'street' in x[0])
    out = []
    for x in L:
        if not x.get('status'):
            continue
        t = (x.get('type') or 'Sport 24').strip()
        brand = 'Sport 24' if t.upper().startswith('SPORT 24 &') else t
        co = (x.get('locationCoordinates') or '').split(',')
        # Navnet skal baere maerket, ogsaa naar det er outlet-formatet: ellers hed
        # alle 57 outlet-raekker 'Sport 24 <by>' under maerket 'Sport 24 Outlet'.
        out.append({'brand': brand, 'name': (brand + ' ' + (x.get('name') or '')).strip(),
                    'street': (x.get('street') or '').strip(),
                    'postnr': str(x.get('zipcode') or ''), 'by': (x.get('city') or '').strip(),
                    'lat': _f(co[0]) if co else None,
                    'lon': _f(co[1]) if len(co) > 1 else None})
    return out

# Sport 24 fra Tjek (18-11-2026). sport24.dk's CloudFront svarer 403 paa alt siden 30-09-2026, men kaeden fodrer selv
# to forhandlere paa Tjek/eTilbudsavis. Efterproevet 18-11-2026: Tjek's 55 Sport 24-butikker er praecis vores 55 (fra
# sport24.dk's egen liste foer spaerringen), og 54 af de 58 outletbutikker har samme navn som hos os; de to, vi ikke
# havde, er Sport 24 Outlet Ringkøbing (CVR: ny P-enhed 1032682347, Rindumgaards Allé 101) og Herlev BIG Centers
# outlet, der staar som 'Flytning' fra nr. 37 til 39 i samme center.
# Herlev BIG Center: Tjek kalder butikken 'Sport 24 Outlet Herlev BIG Center Flytning, åbner 19/11' paa Herlev
# Hovedgade 39 (flytning fra nr. 37 i samme center; DAR-punkterne for 37 og 39 ligger 16 m fra hinanden), men Tjek's
# naal staar 273 m vaek. Rettet til DAR-punktet for nr. 39, saa butikken parres med vores raekke i stedet for at blive
# en ny raekke oven i den (18-11-2026). Fjern posten, naar Tjek's naal er rigtig (KILDEFEJL UBRUGT melder, naar
# gadeteksten aendres).
KILDEFEJL.update({
    ('Sport 24 Outlet', 'herlev hovedgade 39'): {'lat': 55.71771, 'lon': 12.450449},
})

SPORT24_TJEK = {'Sport 24': ('5f760L', (40, 75)),            # 18-11-2026: 55
                'Sport 24 Outlet': ('47aelL', (40, 80))}     # 58


def sport24_tjek():
    """Sport 24 og Sport 24 Outlet fra deres to forhandlere paa Tjek (se SPORT24_TJEK). Navnet er Tjek's ('Sport 24
    Aalborg Storcenter', 'Sport 24 Outlet Hjørring') - som hos os."""
    out = []
    for brand, (dealer, spaend) in SPORT24_TJEK.items():
        out += _tjek(dealer, brand, forventet=spaend, prefiks=brand)
    return out


def bogide():
    """Bog & idé. Shopify-butik med Indeks Retails store-locator-app. Appen
    henter fra en app-proxy paa butikkens EGET domaene:
        /apps/indeks-store-locator/store-locator/locations
    (API_BASE_URL staar i store-locator.js paa cdn.shopify.com).

    FAELDER:
      * Domaenet er bog-ide.dk; bogogide.dk har intet DNS.
      * /butikker svarer 404 — locator-siden er /pages/find-butik.
      * Svaret er UTF-8 men serveres uden charset; afkod eksplicit.
      * coordinates.lat/lng (ikke lon).
    Forventet: 108."""
    d = _json('https://www.bog-ide.dk/apps/indeks-store-locator/store-locator/locations', 60)
    out = []
    for x in d.get('locations', []):
        a = x.get('address') or {}
        c = x.get('coordinates') or {}
        if (a.get('country') or 'Denmark') not in ('Denmark', 'Danmark', 'DK'):
            continue
        out.append({'brand': 'Bog & idé', 'name': (x.get('name') or '').strip(),
                    'street': (a.get('address1') or '').strip(),
                    'postnr': str(a.get('zip') or ''), 'by': (a.get('city') or '').strip(),
                    'lat': _f(c.get('lat')), 'lon': _f(c.get('lng'))})
    return out

def synoptik():
    """Synoptik. Der findes et api.synoptik.dk/stores, men det kan KUN slaa en
    enkelt butik op (/stores/<id>); GET /stores svarer "Cannot GET /stores".
    Indgangen er /butiksoversigt, der linker til ALLE butikker.

    FAELDER:
      * Oversigten linker TO slags URL'er: 14 by-sider (/butikker/<by>) for de
        store byer og 55 enkeltbutiks-sider (/butikker/<by>/<butik>). Man skal
        hente BEGGE slags. Et regex der kun tager /butikker/<noget> og kalder
        det en by-side giver 54 x 404, fordi de fleste byer ikke HAR en by-side.
      * By-siden har listen i initialProps.pageProps.stores; enkeltbutiks-siden
        har ÉN butik i initialProps.pageProps.storeData. Samme feltnavne
        (streetName, postalCode, town, lat, lon, code).
      * country 'GL' forekommer (Nuuk) og skal frasorteres.
      * De to slags sider overlapper — dedupliker paa `code`.
    Forventet: 99."""
    h = _text('https://www.synoptik.dk/butiksoversigt', 90)
    urls = sorted(set(re.findall(r'https://www\.synoptik\.dk/butikker/[^"\s<]+', h)))
    def one(t, u):
        d = _next_data(t)
        ud = []
        for L in _find_key(d, 'stores'):
            if isinstance(L, list) and L and isinstance(L[0], dict) and 'streetName' in L[0]:
                ud += L
        for x in _find_key(d, 'storeData'):
            if isinstance(x, dict) and 'streetName' in x:
                ud.append(x)
        return ud
    # Gennem _pages (genforsoeg, tolerance og 404/410-reglen): 'except Exception: return []' gjorde en
    # timeout paa en side til en falsk MULIG LUKNING uden et ord i rapporten (review 14-10-2026).
    ud, set_ = [], set()
    for L in _pages(urls, one, maks_fejl=0):      # en byside rummer flere butikker: ingen fejlede sider
        for x in L:
            k = x.get('code') or (x.get('slug'), x.get('postalCode'))
            if k in set_ or (x.get('country') or 'DK') != 'DK':
                continue
            set_.add(k)
            ud.append({'brand': 'Synoptik', 'name': (x.get('name') or '').strip(),
                       'street': (x.get('streetName') or '').strip(),
                       'postnr': str(x.get('postalCode') or ''),
                       'by': (x.get('town') or '').strip(),
                       'lat': _f(x.get('lat')), 'lon': _f(x.get('lon'))})
    if not SYNOPTIK_FORVENTET[0] <= len(ud) <= SYNOPTIK_FORVENTET[1]:
        raise RuntimeError(f'synoptik: {len(ud)} butikker, forventet {SYNOPTIK_FORVENTET} - siden er lavet om')
    return _ret_kildefejl(ud)

SYNOPTIK_FORVENTET = (80, 125)            # 98 i data 14-10-2026 ('Forventet: 99' i docstringen)

def thiele():
    """Thiele. Butikssiderne staar i /butikker-sitemap.xml (under
    sitemap_index.xml). Hver side har koordinat og adresse i et HTML-attribut:
        <div id="single-butik-map" data-butik='{"title":...,"lat":..,"lng":..}'>

    FAELDER:
      * JSON-LD paa siderne er tom (@type mangler) — brug data-butik.
      * address1 er ÉN streng "Jernbanegade 7, 6900, Skjern" (gade, postnr, by)
        — den skal splittes paa komma.
      * Sitemappet indeholder ogsaa 'thiele-ojenlaser-klinik', som er en klinik
        og ikke en optikerbutik. Den frasorteres.
    Forventet: 82 butikker (83 sider minus klinikken; 83 i CSV, som altsaa
    har klinikken med)."""
    urls = [u for u in _sitemap('https://www.thiele.dk/sitemap_index.xml')
            if re.search(r'/butikker/[^/]+/?$', u) and 'klinik' not in u]
    def parse(t, u):
        m = re.search(r"data-butik='(\{.*?\})'", t, re.S)
        if not m:
            return None
        b = json.loads(_html.unescape(m.group(1)))
        dele = [p.strip() for p in (b.get('address1') or '').split(',')]
        pn = next((p for p in dele if re.fullmatch(r'\d{4}', p)), '')
        # title er DOBBELT-kodet: attributten afkodes ovenfor, men vaerdien inde i
        # JSON'en er selv escapet ("RO&#8217;s Torv"). Derfor _ren paa felterne.
        return {'brand': 'Thiele', 'name': _ren(b.get('title')),
                'street': _ren(dele[0]) if dele else '', 'postnr': pn,
                'by': _ren(dele[-1]) if len(dele) > 2 else '',
                'lat': _f(b.get('lat')), 'lon': _f(b.get('lng'))}
    return _pages(urls, parse)

def powerdk():
    """POWER. Rent JSON-API: www.power.dk/api/v2/stores — ingen noegle, ingen
    paginering, lat/longitude direkte i posten.

    FAELDER:
      * /butikker og /butikker/find svarer 500; find-butik-siden er en Angular-
        SPA uden data i HTML'en. API'et er den eneste kilde.
      * isDealer/isFlagship findes; alle 31 er pt. False/False.
    Forventet: 31 (30 i CSV)."""
    d = _json('https://www.power.dk/api/v2/stores', 60)
    return [{'brand': 'POWER', 'name': (x.get('name') or '').strip(),
             'street': (x.get('address') or '').strip(),
             'postnr': str(x.get('zipCode') or ''), 'by': (x.get('city') or '').strip(),
             'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))} for x in d]

def toejeksperten():
    """Toejeksperten. Butikssiderne staar i sitemappet /da-dk/sitemap/content
    (sitemap-INDEKSET er /da-dk/sitemap/root). Hver side er Next.js
    pages-router, og butikkens data ligger FLADT i __NEXT_DATA__ som
    storeName / address / zipcode / city / latitude / longitude / countryCode.

    FAELDER:
      * Siderne har OGSAA et meta.markup med LocalBusiness-JSON-LD, men det er
        null paa 2/3 af butikkerne (fx Aalborg Stc., Randers Storcenter,
        Esbjerg). En parser der laener sig paa markup faar kun ~35 af 105.
        Brug de flade felter.
      * Der findes ingen /butikker-oversigt med data — kun sitemappet.
    Forventet: 106."""
    urls = [u for u in _sitemap('https://www.toejeksperten.dk/da-dk/sitemap/root')
            if re.search(r'/butikker/.+', u)]
    def parse(t, u):
        d = _next_data(t)
        # find det objekt der HAR baade storeName og latitude
        stak = [d]
        while stak:
            o = stak.pop()
            if isinstance(o, dict):
                if 'storeName' in o and 'latitude' in o:
                    if (o.get('countryCode') or 'DK') != 'DK':
                        return None
                    return {'brand': 'Tøjeksperten', 'name': (o.get('storeName') or '').strip(),
                            'street': (o.get('address') or '').strip(),
                            'postnr': str(o.get('zipcode') or ''),
                            'by': (o.get('city') or '').strip(),
                            'lat': _f(o.get('latitude')), 'lon': _f(o.get('longitude'))}
                stak.extend(o.values())
            elif isinstance(o, list):
                stak.extend(o)
        # En side UDEN butiksobjekt skal kaste, saa _pages proever den igen. Foer gav den
        # None, som _pages stille filtrerer fra: Tøjeksperten Birkerød manglede 05-10-2026 og
        # blev meldt som mulig lukning, skoent siden var i orden dagen efter.
        raise ValueError(f'ingen butiksdata paa {u}')
    # KILDEFEJL anvendes (18-11-2026): Tøjeksperten Storcenter Nords nål stod 569 m fra Finlandsgade 17.
    return _ret_kildefejl(_pages(urls, parse))

def jysk():
    """JYSK. Butikssiderne staar i jysk.dk/sitemap.xml som
    /butikker-og-abningstider/<by>/<vej> (117 stk.). Hver side har JSON-LD af
    typen Store med address + geo.

    FAELDER:
      * Oversigtssiden findes i to stavemaader — /butikker-og-aabningstider
        (med dobbelt-a) og /butikker-og-abningstider. Kun den SIDSTE bruges
        som praefiks for butikssiderne.
      * RSC-payloaden (__next_f) indeholder INGEN koordinater; det er kun
        JSON-LD'en der har dem.
    Forventet: 117."""
    urls = [u for u in _sitemap('https://jysk.dk/sitemap.xml')
            if re.search(r'/butikker-og-abningstider/[^/]+/[^/]+$', u)]
    return _pages(urls, lambda t, u: _ld_store(t, 'JYSK'))

ILVA_OVERSIGT = 'https://ilva.dk/pages/bolighuse-og-abningstider'
# Samme Storefront-API-version som temaets store-locator.js (13-10-2026). En udloebet version
# 'falder frem' hos Shopify: svaret paa 2025-01 kom 13-10-2026 med 'X-Shopify-API-Version:
# 2025-10'. Den skal kun aendres, hvis et felt i ILVA_GQL forsvinder.
ILVA_API_VERSION = '2025-01'
# ilva.dk/agents.md (Shopifys standardtekst, laest 13-10-2026) beder agenter om at give sig til
# kende og naevner Web Bot Auth (signerede kald) for server-til-server-trafik. Det er IKKE
# implementeret - henteren giver sig til kende med projektets egen UA, ingen personlige
# kontaktdata. robots.txt (RFC 9309) tillader /pages/ og /api/; tjekkes ved hver koersel.
ILVA_UA = {'User-Agent': 'kartago-retailkort/1.0 (+https://github.com/sfpkartago/retailkort)'}
ILVA_FORVENTET = (34, 46)          # 13-10-2026: 40
ILVA_GQL = '''query Locations {
  locations(first: 100) {
    nodes {
      name
      address { address1 zip city countryCode latitude longitude }
      bolighus: metafield(namespace: "custom", key: "bolighusside") {
        reference { ... on Metaobject { fields { key reference { ... on Page { handle } } } } }
      }
    }
    pageInfo { hasNextPage }
  }
}'''


def ilva():
    """ILVA (ILVA A/S, CVR 28505108) fra kaedens EGEN butiksfinder.

    ilva.dk flyttede i oktober 2026 til Shopify. De gamle butikssider
    /om-ilva/aabningstider/<butik>/s-<id>/ er vaek (/om-ilva/aabningstider/ omdirigerer til
    oversigten nedenfor), og sitemap.xml er Shopifys indeks (products/pages/collections/blogs/
    articles/metaobject_pages); den gamle henter gav 0 (TOMT SVAR 13-10-2026).
    Kilde nu: oversigten /pages/bolighuse-og-abningstider har elementet <store-locator-page>
    med data-shop-domain ('ilvadk.myshopify.com') og data-storefront-token. Med dem kalder
    temaets store-locator.js Shopifys Storefront API - POST https://<shop>/api/2025-01/
    graphql.json, header X-Shopify-Storefront-Access-Token, forespoergslen 'locations' - og
    viser ALLE lokationer i svaret som bolighuse (kun en outlet-knap filtrerer). Ét kald giver
    alle butikker med navn, adresse, postnr, by og koordinat. Tokenet er Shopifys OFFENTLIGE
    storefront-token, som enhver browser faar med siden (samme slags som LIDL_KEY); det laeses
    fra siden ved hver koersel. Ingen tilmelding.
    ROBOTS (13-10-2026): ilva.dk har 'User-agent: *' med 'Allow: /' og ingen regel for /pages/
    eller /api/; ilvadk.myshopify.com/robots.txt omdirigerer (301) til samme fil. Begge tjekkes
    ved hver koersel.

    Efterproevet 13-10-2026 mod de 40 CSV-raekker, DAR, BBR og CVR (44 aktive P-enheder under
    CVR 28505108: 39 af de 40 butikker, hovedkontoret i Sabro og tre lagre; ILVA Terndrup har
    ingen P-enhed under ILVA A/S, og Randers staar der to gange, se nedenfor):
      * 40 navne ordret som vores; 36 parret inden for 150 m. De fire andre var de samme
        butikker med samme navn og gade, men 181-741 m mellem pinnene:
        - Randers er flyttet fra Marsvej 10 til Juventusvej 1B (ny P-enhed 'ILVA A/S, Randers
          Juventusvej' fra 01-02-2026; BBR: butiksbygning paa 1B opfoert 2026). Vores raekke
          havde den nye gade, men den gamle butiks punkt og husnummeret '1', som ikke er et
          aktivt husnummer i DAR (Adressevasken oversaetter den gamle betegnelse til 1A, som
          er jem & fix' adresse ifoelge jemogfix.dk).
        - Kolding ligger i Kolding Storcenter, Skovvangen 42 (kaedens side, CVR, centrets
          butiksside); vores punkt stod 856 m vaek paa Vejlevej 162. Kaedens pin er centrets
          faelles punkt (samme som Bog & idé og THIELE Kolding Storcenter), 116 m fra
          DAR-punktet - i detailfilerne en TJEK-linje i validate.py, ingen fejl.
          Nykøbing F: kaedens pin staar 0 m fra DAR-punktet
          for Guldborgsundcentret 26 (BBR: centerbygning opfoert 2019); vores laa 181 m vaek
          ved nr. 23. I begge tilfaelde var det vores punkt, der var forkert.
        - Naestved: kaedens pin er forkert (se KILDEFEJL nedenfor).
    FAELDER:
      * Butikssiderne /pages/ilva-<by> staar i sitemap_pages_1.xml, men har kun Organization-
        JSON-LD og ingen adresse eller koordinat i HTML'en; butiksboksen fyldes i browseren
        ('Finder bolighuse...'). En _ld_store-parser faar 0.
      * Storefront API's 'locations' er kun lokationer med afhentning i butik. En lokation
        uden bolighusside (metafeltet custom.bolighusside -> en Page), fx et lager med
        afhentning, springes over. En ny butik dukker derfor foerst op, naar ILVA har lavet
        dens side.
      * address1 skriver husbogstavet med mellemrum eller smaat ('Klostermosevej 123 A',
        'Ove Jensens Allé 19a'). Det samles og goeres stort her.
      * curl fik 13-10-2026 en Cloudflare-udfordring ('Verifying your connection') paa
        /sitemap.xml, mens urllib fik 200. En udfordring omgaas IKKE: faar henteren en, mangler
        <store-locator-page>, og den fejler hoejt.
    Forventet: 40."""
    if not _robots_tilladt(ILVA_OVERSIGT):
        raise RuntimeError('ilva: robots.txt paa ilva.dk forbyder nu oversigtssiden - henter ikke')
    h = _text(ILVA_OVERSIGT, 60, headers=ILVA_UA)
    tag = re.search(r'<store-(?:locator-page|page-info)\b[^>]*>', h)
    dom = tok = None
    if tag:
        m1 = re.search(r'data-shop-domain="([a-z0-9.-]+)"', tag.group(0))
        m2 = re.search(r'data-storefront-token="([0-9a-f]{20,})"', tag.group(0))
        dom, tok = (m1.group(1) if m1 else None), (m2.group(1) if m2 else None)
    if not (dom and tok):
        raise RuntimeError('ilva: oversigtssiden har ikke laengere butiksfinderens shop-domaene og '
                           'storefront-token (<store-locator-page>) - siden er lagt om eller svarede '
                           'med en udfordring; AFBRYDER')
    api = f'https://{dom}/api/{ILVA_API_VERSION}/graphql.json'
    if not _robots_tilladt(api):
        raise RuntimeError(f'ilva: robots.txt forbyder nu {api} - henter ikke')
    d = _post_json(api, {'query': ILVA_GQL}, 60,
                   headers=dict(ILVA_UA, **{'Accept': 'application/json',
                                            'X-Shopify-Storefront-Access-Token': tok}))
    if d.get('errors'):
        raise RuntimeError('ilva: Storefront API svarede med fejl: '
                           + json.dumps(d['errors'], ensure_ascii=False)[:300])
    loc = (d.get('data') or {}).get('locations') or {}
    if (loc.get('pageInfo') or {}).get('hasNextPage'):
        raise RuntimeError('ilva: over 100 lokationer - svaret er afkortet; AFBRYDER')
    out = []
    for n in loc.get('nodes') or []:
        a = n.get('address') or {}
        if (a.get('countryCode') or 'DK') != 'DK':
            continue
        felter = ((n.get('bolighus') or {}).get('reference') or {}).get('fields') or []
        if not any((f.get('reference') or {}).get('handle') for f in felter):
            continue                    # ingen bolighusside: ikke en butik (fx et lager)
        navn = _ren(n.get('name'))
        if not navn.upper().startswith('ILVA'):
            navn = 'ILVA ' + navn
        gade = re.sub(r'(\d)([a-zæøå])$', lambda m: m.group(1) + m.group(2).upper(),
                      _normal_gade_nr(a.get('address1') or ''))
        la, lo = _dk_koord(a.get('latitude'), a.get('longitude'))
        out.append({'brand': 'ILVA', 'name': navn, 'street': gade,
                    'postnr': _dk_postnr(a.get('zip')), 'by': _ren(a.get('city')),
                    'lat': la, 'lon': lo})
    out = _ret_kildefejl(_uniq(out))
    if not ILVA_FORVENTET[0] <= len(out) <= ILVA_FORVENTET[1]:
        raise RuntimeError(f'ilva: {len(out)} butikker (forventet ~40, {ILVA_FORVENTET[0]}-'
                           f'{ILVA_FORVENTET[1]}) - AFBRYDER frem for at melde falske '
                           f'aabninger eller lukninger')
    return out


# ILVA's egne pins, der staar forkert. Efterproevet 13-10-2026 mod DAR, BBR og CVR; vaerdien er
# laest fra den CSV-raekke, den retter.
KILDEFEJL.update({
    # ILVA Naestved: kaeden (address1), CVR (P 1028123333 'ILVA A/S, Næstved', startet
    # 01-04-2022) og vores raekke siger Vestergårdsvej 40. BBR har ÉN bygning paa adressen,
    # et butikscenter (324) opfoert 2022 paa 10.902 m2, 80 m fra DAR-punktet; DAR's nr. 40 er
    # centrets vestende (42-58 ligger 40-126 m oestligere, bl.a. Maxi Zoo 48 og SENG 54).
    # Kaedens pin staar 531 m mod vest ved Merkurvej 3C (smaa butiksbygninger fra 1996-2005);
    # den gamle pin i vores raekke stod 247 m vest for DAR-punktet, ved JYSK (nr. 28).
    # Vaerdien er DAR-punktet for Vestergårdsvej 40.
    ('ILVA', 'vestergårdsvej 40'): {'lat': 55.254475, 'lon': 11.794533},
})

IKEA_SIDER = ['https://www.ikea.com/dk/da/stores/%s/' % s for s in
              ('aalborg', 'aarhus', 'gentofte', 'kobenhavn', 'odense', 'taastrup')]

def ikea():
    """IKEA Danmark. /dk/da/stores/ lister de 6 varehuse, og
    /dk/da/stores/planning-studios/ lister de 6 'Plan and order points'.
    Hver side har et <script type="text/hydrate"> med data.storeConfig:
    name, lat, lng, address.street/zipCode/city.

    FAELDER:
      * /dk/da/meta-data/navigation/stores*.json (det gamle IKEA-API) svarer 404.
      * JSON-LD findes kun paa varehussiderne (FurnitureStore), ikke paa
        PAOP-siderne — brug storeConfig for begge.
      * window.ikea.geo i sidehovedet er BESOEGENDES position (55.67594,
        Koebenhavn), ikke butikkens. Den maa aldrig opfanges som koordinat.
      * Plan and order points er bestillingssteder, ikke varehuse, og faar
        eget maerke 'IKEA bestillingssted' (6 af de 12 lokationer).
    Forventet: 6 + 6."""
    ps = _text('https://www.ikea.com/dk/da/stores/planning-studios/', 90)
    paop = ['https://www.ikea.com' + p for p in
            sorted(set(re.findall(r'/dk/da/stores/planning-studios/[a-z0-9\-]+/', ps)))]
    def parse(t, u):
        # En side kan have FLERE storeConfig: 17-11-2026 havde Sønderborg-bestillingsstedets side Randers' blok
        # foerst (en henvisning til et andet sted) og sin egen bagefter, saa begge sider gav 'Randers', og
        # dubletvagten stoppede henteren 16-11 og 17-11. 18-11 var det omvendt: Randers-siden havde Sønderborgs blok
        # foerst og en reklametitel ('IKEA køkken, bad, garderobe - Plan and order point Randers'), saa et krav om
        # titel == navn valgte forkert. Sidens egen blok er den, hvis stednavn (sidste ord i navnet) staar i titlen
        # eller i url'en ('...-randers-pub73da2d10/'); uden match bruges den foerste som foer.
        scs = []
        for m in re.finditer(r'<script type="text/hydrate"[^>]*>', t):
            i = t.index('{', m.end())
            try:
                d = json.loads(_balanced(t, i))
            except ValueError:
                continue
            scs += [x for x in _find_key(d, 'storeConfig') if isinstance(x, dict)]
        # 24-11-2026 havde Københavns varehusside Herning-bestillingsstedets blok foerst og 'IKEA Copenhagen -
        # Dybboelsbro' bagefter; ingen af dem matchede titlen ('IKEA København - ...'), saa den foerste blev valgt, og
        # dubletvagten stoppede henteren. En varehusside giver nu kun et varehus og en bestillingsstedsside kun et
        # bestillingssted; navnereglen nedenfor afgoer stadig mellem flere af samme slags.
        paop_side = '/planning-studios/' in u
        samme = [x for x in scs if ('order point' in (x.get('name') or '').lower()) == paop_side]
        scs = samme or scs
        tm = re.search(r'<title>\s*(.*?)\s*(?:-\s*IKEA\s*)?</title>', t, re.S)
        titel = _ren(tm.group(1)) if tm else ''

        def egen(sc):
            navn = (sc.get('name') or '').strip()
            sted = navn.split()[-1].lower() if navn else ''
            ascii_ = sted.replace('ø', 'o').replace('æ', 'ae').replace('å', 'aa')
            return bool(sted) and (navn == titel or sted in titel.lower() or ascii_ in u.lower())
        for sc in sorted(scs, key=lambda x: not egen(x))[:1]:
            a = sc.get('address') or {}
            nv = (sc.get('name') or '').strip()
            return {'brand': 'IKEA bestillingssted' if 'order point' in nv.lower() else 'IKEA',
                    'name': nv, 'street': (a.get('street') or '').strip(),
                    'postnr': str(a.get('zipCode') or ''), 'by': (a.get('city') or '').strip(),
                    'lat': _f(sc.get('lat')), 'lon': _f(sc.get('lng')), '_url': u}
        # Ingen storeConfig (fx en udfordringsside, der svarer 200): en fejlet side, som _pages proever
        # igen og ellers afbryder paa - ikke 'ingen butik', som blev en falsk MULIG LUKNING (testene 14-10-2026).
        raise ValueError(f'ingen storeConfig paa {u}')
    rows = _pages(IKEA_SIDER + paop, parse)
    # 13-10-2026 svarede Esbjerg-sidens URL et oejeblik med Hernings storeConfig: to 'Herning' og
    # ingen Esbjerg, saa Esbjerg stod som MULIG LUKNING (minutter efter var siden rigtig igen).
    # Giver to sider samme butik, hentes de igen; sker det stadig, er det en kildefejl, ikke lukninger.
    def _dub(rows):
        foerste, dub = {}, set()
        for r in rows:
            u0 = foerste.setdefault(r['name'], r['_url'])
            if u0 != r['_url']:
                dub |= {u0, r['_url']}
        return dub
    dub = _dub(rows)
    for _ in range(2):                    # hoejst to genhentninger; tjek efter HVER (review 14-10-2026)
        if not dub:
            break
        time.sleep(5)
        igen = {r['_url']: r for r in _pages(sorted(dub), parse)}
        rows = [igen.get(r['_url'], r) for r in rows]
        dub = _dub(rows)
    if dub:
        raise RuntimeError(f'ikea: {len(dub)} butikssider gav samme butik (fx {sorted(dub)[0]}) - '
                           f'kildefejl, ikke lukninger')
    for r in rows:
        r.pop('_url', None)
    return rows

# ================================================================ PLADSKRAEVENDE
def stark():
    """STARK. /forretninger har butikslisten i et Vue-attribut,
    HTML-entity-escapet: <delievery-and-shop v-bind:stores="[{&quot;StoreId&quot;...

    FAELDE: v-bind:stores optraeder TRE gange paa siden. To af dem har kun
    {StoreId, Name} (butiksvaelgeren i sidehovedet og -foden); kun ÉN har
    Address/ZipCode/Lat/Lon. Vaelg derfor den forekomst der har 'Lat' — ellers
    faar man 81 butikker uden adresse.
    Forventet: 81 (80 i CSV)."""
    h = _text('https://www.stark.dk/forretninger', 120)
    bedst = None
    for m in re.finditer(r'v-bind:stores="(\[.*?\])"', h, re.S):
        try:
            L = json.loads(_html.unescape(m.group(1)))
        except ValueError:
            continue
        if L and isinstance(L[0], dict) and 'Lat' in L[0]:
            bedst = L
    if bedst is None:
        raise RuntimeError('stark: ingen v-bind:stores med Lat paa /forretninger')
    return [{'brand': 'STARK', 'name': (x.get('Name') or '').strip(),
             'street': (x.get('Address') or '').strip(),
             'postnr': str(x.get('ZipCode') or ''), 'by': (x.get('City') or '').strip(),
             'lat': _f(x.get('Lat')), 'lon': _f(x.get('Lon'))} for x in bedst]

def xlbyg():
    """XL-BYG. /find-xl-byg er Next.js app-router; forhandlerlisten ligger i
    RSC-payloaden under "stores" med latitude/longitude/postalCode/address/city.

    FAELDER:
      * Stien er /find-xl-byg — /forhandlere og /find-forhandler svarer 404.
      * Payloaden er 2,8 MB; hent med gzip (UA ovenfor saetter Accept-Encoding).
      * Navnene indeholder forhandlerens EGET firmanavn
        ("XL-BYG Grønvold & Schou A/S Slagelse (G&S)") — det skal bevares,
        jf. designreglen om rigtige forretningsnavne.
    Forventet: 73 (65 i CSV)."""
    raw = _flight(_text('https://www.xl-byg.dk/find-xl-byg', 150))
    L = _json_after(raw, 'stores', '[')
    return [{'brand': 'XL-BYG', 'name': (x.get('name') or '').strip(),
             'street': (x.get('address') or '').strip(),
             'postnr': str(x.get('postalCode') or ''), 'by': (x.get('city') or '').strip(),
             'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))} for x in L]

def bygma():
    """Bygma. Butikssiderne staar i bygma.dk/sitemap.xml som /butikker/<slug>/.
    Hver side har JSON-LD af typen HardwareStore med address + geo.

    FAELDER:
      * /forhandlere svarer 301. Stien er /butikker/.
      * Sitemappet har BAADE /butikker/bygma-esbjerg-n/ og /butikker/esbjergn/
        for samme afdeling (gammel og ny slug) — dedupliker paa adresse, ellers
        faar man 66 raekker hvor der er 64 butikker.
      * Bygmas JSON-LD er UGYLDIG paa 13 sider (se _ldjson) og HELT TOM paa 2
        (Soroe og Nykoebing F). De to har en HTML-fallback nedenfor. Uden begge
        lapper giver kilden 52 i stedet for 64.
    Forventet: 64 efter dedublering (66 URL'er)."""
    urls = [u for u in _sitemap('https://www.bygma.dk/sitemap.xml')
            if re.search(r'/butikker/[^/]+/?$', u)]

    def parse(t, u):
        r = _ld_store(t, 'Bygma')
        if r:
            return r
        # to sider (Sorø, Nykøbing F) har en HELT TOM ld+json-blok. Deres
        # adresse staar i info-boksen og koordinaten i Google-rutelinket.
        nv = re.search(r'<h1[^>]*>([^<]+)</h1>', t)
        ad = re.search(r'<h4>Adresse- og kontaktinfo</h4>\s*<div>([^<]+)</div>\s*'
                       r'<div>(\d{4})\s+([^<]+)</div>', t, re.S)
        co = re.search(r'destination=(-?\d+\.\d+),(-?\d+\.\d+)', t)
        if not (nv and ad):
            return None
        return {'brand': 'Bygma',
                'name': _html.unescape(nv.group(1)).split(' - ')[0].strip(),
                'street': _html.unescape(ad.group(1)).strip(),
                'postnr': ad.group(2), 'by': _html.unescape(ad.group(3)).strip(),
                'lat': _f(co.group(1)) if co else None,
                'lon': _f(co.group(2)) if co else None}
    raekker = _pages(urls, parse)
    ud, set_ = [], set()
    for r in raekker:
        k = (r['street'].lower(), r['postnr'])
        if k in set_:
            continue
        set_.add(k)
        ud.append(r)
    return _ret_kildefejl(ud)

def jemogfix():
    """jem & fix. Butikssiderne staar i jemogfix.dk/sitemap som
    /butikker-og-aabningstider/<by>/. JSON-LD'en (HardwareStore) har adresse
    men INGEN geo — koordinaten staar i sidens "Find vej"-link:
        maps.google.com/?q=<lat>,<lon>

    FAELDER:
      * robots.txt naevner ClaudeBot, men den gruppe forbyder kun /soeg/ og
        /webshop/checkout/. Butikssiderne er tilladte.
      * JSON-LD'ens description kan naevne en ANDEN vej end streetAddress
        (Billund: "Søndre Elkærvej 2" i teksten, "Lille Elkærvej 2" i
        streetAddress). streetAddress er den rigtige.
      * addressLocality har foranstillet mellemrum (" Billund") — strip.
      * JSON-LD'ens name er sidens TITEL, ikke butikkens navn ("Lavpris
        byggemarked på Jagtvej 141 | jem & fix"). Navnet saettes derfor ud fra
        byen, som de ovrige kaeder ("jem & fix Valby"); to butikker i samme by
        skelnes af vejnavnet.
    Forventet: 139.

    30-09-2026: sitemap'et (www.jemogfix.dk/sitemap -> /umbraco/surface/Sitemap/
    GetContentSiteMap) var TOMT - 0 adresser - og henteren gav 0 butikker, selvom
    butikssiderne stadig svarede 200. Butikslisten tages nu fra oversigtssiden, der
    linker til alle 139; sitemap'et bruges oveni, hvis det kommer igen."""
    h = _text('https://www.jemogfix.dk/butikker-og-aabningstider/', 90)
    urls = {'https://www.jemogfix.dk' + p
            for p in re.findall(r'href="(/butikker-og-aabningstider/[^/"]+/)"', h)}
    try:
        urls |= {u.rstrip('/') + '/' for u in _sitemap('https://www.jemogfix.dk/sitemap')
                 if re.search(r'/butikker-og-aabningstider/[^/]+/?$', u)}
    except Exception:
        pass    # oversigtssiden er hovedkilden; et doedt sitemap maa ikke vaelte den
    urls = sorted(urls)
    def parse(t, u):
        r = _ld_store(t, 'jem & fix')
        if not r:
            return None
        # Endnu ikke aabnede butikker: kaeden lister dem ca. en uge foer. 12-10-2026 stod CITY
        # Jernbanevej 6 (Lyngby) og M.P. Bruuns Gade 29 (Aarhus C) med 'Åbner d. 18. oktober
        # kl. 8.00' og TOMME aabningstider - og botten tilfoejede dem. Kraev begge dele, saa en
        # glemt aabningstekst efter aabningen ikke skjuler en aaben butik.
        ld = next((o for o in _ldjson(t) if isinstance(o.get('address'), dict)
                   and o['address'].get('streetAddress')
                   and str(o.get('@type', '')) not in ('Organization', 'WebSite', 'BreadcrumbList')), {})
        if not ld.get('openingHoursSpecification') and _aabner_senere(ld.get('description') or ''):
            return None
        m = re.search(r'maps\.google\.com/\?q=(-?\d+\.\d+),(-?\d+\.\d+)', t) \
            or re.search(r'maps/place/(-?\d+\.\d+),(-?\d+\.\d+)', t)
        if m:
            r['lat'], r['lon'] = _f(m.group(1)), _f(m.group(2))
        r['name'] = 'jem & fix ' + (r.get('by') or '').strip()
        return r
    rows = _pages(urls, parse)
    optalt = {}
    for r in rows:
        optalt[r['name']] = optalt.get(r['name'], 0) + 1
    for r in rows:
        if optalt.get(r['name'], 0) > 1:
            vej = re.sub(r'\s+\d+.*$', '', r.get('street') or '').strip()
            if vej:
                r['name'] = f"{r['name']} ({vej})"
    return _ret_kildefejl(rows)

def davidsen():
    """Davidsen (Davidsen Trælast & Byggecenter). /find-butik har hele listen i
    et FindShopBlock -> "shops" i sidens inline-JSON.

    FAELDER:
      * Domaenet er davidsen.dk; davidsenshop.dk og davidsen.as redirecter dertil.
      * Hver post har et description-felt med HTML (inkl. { og }) — udklippet
        skal vaere strengbevidst.
      * Feltet heder postalCode, ikke zip.
    Forventet: 47."""
    h = _text('https://www.davidsen.dk/find-butik', 120)
    L = _json_after(h, 'shops', '[')
    return [{'brand': 'Davidsen', 'name': (x.get('name') or '').strip(),
             'street': (x.get('address') or '').strip(),
             'postnr': str(x.get('postalCode') or ''), 'by': (x.get('city') or '').strip(),
             'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))} for x in L]

def silvan():
    """Silvan. Butikslisten paa /butikker hydreres klientsidet og findes IKKE i
    HTML'en; til gengaeld har hver butiksside (/butikker/<by>, 49 i sitemappet)
    sin butik i Nuxt's payload.

    FAELDE — payloaden er devalue-FLADET: et <script> med én stor JSON-liste,
    hvor objekternes vaerdier er HELTALS-INDEKS ind i samme liste. `{"name":4093,
    "latitude":4095}` betyder A[4093] og A[4095]. Man skal altsaa slaa op, ikke
    laese direkte — og address er selv et saadant objekt.

    Silvans webapi (webapi.silvan.dk/api/experience/*) har intet store-endpoint,
    og deres Contentful-space har ingen store-content-type; sitemappet er vejen.
    Forventet: 49 (47 i CSV)."""
    urls = [u for u in _sitemap('https://www.silvan.dk/sitemap.xml')
            if re.search(r'/butikker/[^/]+$', u)]
    def parse(t, u):
        for m in re.finditer(r'<script[^>]*>(\[.*?\])</script>', t, re.S):
            s = m.group(1)
            if '"latitude"' not in s:
                continue
            A = json.loads(s)
            res = lambda v: A[v] if isinstance(v, int) and 0 <= v < len(A) else v
            for o in A:
                if isinstance(o, dict) and 'latitude' in o and 'address' in o:
                    st = {k: res(v) for k, v in o.items()}
                    ad = st.get('address')
                    ad = {k: res(v) for k, v in ad.items()} if isinstance(ad, dict) else {}
                    return {'brand': 'Silvan', 'name': 'Silvan ' + (st.get('name') or '').strip(),
                            'street': (ad.get('streetName') or '').strip(),
                            'postnr': str(ad.get('postalCode') or ''),
                            'by': (ad.get('city') or '').strip(),
                            'lat': _f(st.get('latitude')), 'lon': _f(st.get('longitude'))}
        return None
    return _pages(urls, parse)

def bauhaus():
    """BAUHAUS. /varehus har alle varehuse i et inline-script:
        $('#google-map').googleMapConfig({ stores: {"59":{...},"91":{...}} })
    — et OBJEKT med entity_id som noegle, ikke en liste.

    FAELDER:
      * /butikker, /varehuse og /find-varehus svarer 404. Stien er /varehus
        (ental).
      * Siden har ogsaa et <symbol id="stores"> i sit SVG-sprite; et regex paa
        "stores" alene rammer det foerst. Soeg paa 'stores:' i script-blokken
        eller paa entity_id.
      * latitude/longitude er TEKST med efterstillede nuller ("55.50850700").
      * `link` er slug, `name` er kun bynavnet — praefiks 'BAUHAUS'.
      * country_id er UBRUGELIG som filter: ét varehus (Tilst) har
        country_id='Anelystparken 16', altsaa sin egen gadeadresse — felterne
        er forskudt i kildedata. Et filter country_id=='DK' taber det varehus.
        Alle 19 er danske; filtrér kun paa status.
    Forventet: 19."""
    h = _text('https://www.bauhaus.dk/varehus', 120)
    m = re.search(r'stores:\s*\{', h)
    if not m:
        raise RuntimeError('bauhaus: "stores:" ikke fundet paa /varehus')
    d = json.loads(_balanced(h, h.index('{', m.end() - 1)))
    out = []
    for x in d.values():
        if str(x.get('status')) not in ('1', 'True', 'true'):
            continue
        out.append({'brand': 'BAUHAUS', 'name': 'BAUHAUS ' + (x.get('name') or '').strip(),
                    'street': (x.get('address') or '').strip(),
                    'postnr': str(x.get('postcode') or ''), 'by': (x.get('name') or '').strip(),
                    'lat': _f(x.get('latitude')), 'lon': _f(x.get('longitude'))})
    return out

PLANTORAMA_GQL = 'https://www.plantorama.dk/prod-app-api/graphql'

def plantorama():
    """Plantorama. GraphQL: POST /prod-app-api/graphql med query getAllStores.
    (Endpointet og forespoergslen staar i /assets/javascripts/site.js.)

    FAELDE — VIGTIG: kilden har BYTTET OM paa latitude og longitude. Viborg
    kommer som latitude=9.364051, longitude=56.445664; 9,36 kan ikke vaere en
    dansk breddegrad. Vi bytter dem tilbage her. Tjek ved enhver genopfriskning
    om Plantorama har rettet fejlen — hvis de gor, skal byttet FJERNES.
    _dk_koord() bytter tilbage og er selvkorrigerende: retter Plantorama
    fejlen i kilden, gaar det stadig godt — den bytter kun naar det er noedigt.

    Butikssiderne (/find-center-og-aabningstider/<slug>) har hverken JSON-LD
    eller koordinat — de henter fra samme GraphQL. Plantorama.dk's robots.txt
    og llms.txt tillader eksplicit AI-crawlere paa butikssider.
    Forventet: 16."""
    q = ('query getAllStores { allStores { value { address city id latitude '
         'longitude name phone zipCode } } }')
    d = _post_json(PLANTORAMA_GQL, {'query': q}, 60)
    out = []
    for x in ((d.get('data') or {}).get('allStores') or {}).get('value') or []:
        a, b = _dk_koord(x.get('latitude'), x.get('longitude'))
        out.append({'brand': 'Plantorama',
                    'name': 'Plantorama ' + (x.get('name') or '').strip(),
                    'street': (x.get('address') or '').split(',')[0].strip(),
                    'postnr': str(x.get('zipCode') or ''),
                    'by': (x.get('city') or '').strip(), 'lat': a, 'lon': b})
    return out

# ---------------------------------------------------------------- alle kilder
KILDER = [coop, netto, rema, dagrofa, lidl, apoteker, matas, loevbjerg,
          imerco, kopkande, sport24, bogide, synoptik, thiele, powerdk,
          toejeksperten, jysk, ilva, ikea,
          stark, xlbyg, bygma, jemogfix, davidsen, silvan, bauhaus, plantorama]

# Kilder der henter én side pr. butik (mange HTTP-kald, se faelde 3 i hovedet).
SIDE_FOR_SIDE = {'matas', 'thiele', 'toejeksperten', 'jysk', 'ilva', 'bygma',
                 'jemogfix', 'silvan', 'ikea', 'synoptik'}

# ================================================================ ETAPE 2: KAEDERNES EGNE LISTER
# Tilfoejet 30-09-2026 for at daekke maerker, der ikke blev overvaaget ugentligt. Hver kilde
# er kaedens egen, robots.txt-kontrolleret og efterproevet mod vores raekker; se docstrings.

# ---- Normal (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
import urllib.error
import threading as _threading

_ROBOTS = {}
_ROBOTS_LAAS = _threading.Lock()
_SIDSTE_KALD = {}       # vaert -> time.monotonic() for det seneste kald dertil (ogsaa robots.txt)
_KALD_LAASE = {}        # vaert -> Lock, saa traade ikke kalder en vaert med Crawl-delay samtidig
_KALD_LAASE_LAAS = _threading.Lock()   # egen laas: _ROBOTS_LAAS holdes under robots-hentninger (op til 63 s)
_PROEV_IGEN = object()  # _robots_tilladt: forbigaaende udfald, proev én gang til
_ROBOTS_GRUND = {}      # vaert -> hvorfor robots.txt ikke kunne laeses (til meldingen i _tjek_robots)
_ROBOTS_HENTES = _threading.local()    # .aktiv mens denne traad henter en robots.txt (ingen genindgang)
_LOG_IKKE = _threading.local()         # .aktiv under dawa._get's kald: stop skrives ikke i ROBOTS_STOP
CRAWL_BUDGET = 300      # sekunder Crawl-delay-ventetid pr. vaert pr. koersel; derover stoppes henteren
_ROBOTS_FORBIGAAENDE = {}   # vaert -> time.monotonic() for et forbigaaende udfald (5xx/timeout to gange)
ROBOTS_GENFORSOEG = 300     # sekunder, foer en robots.txt med forbigaaende udfald hentes igen
_VENTET = {}            # vaert -> samlet ventetid i denne koersel
_CLAUDE_AGENTER = ('claudebot', 'claude-user', 'claude-searchbot', 'claude-web', 'anthropic-ai')


def _robots_tilladt(url, agenter=_CLAUDE_AGENTER):
    """Maa `url` hentes efter vaertens robots.txt? Laeses i haanden efter RFC 9309,
    fordi urllib.robotparser ignorerer reglen om laengste match (se REFRESH.md, goon.nu).

    Vi skal overholde BAADE '*'-gruppen og enhver gruppe der naevner en Claude-agent:
    henteren sender en browser-UA, men repoets regel er at et eksplicit ClaudeBot-forbud
    respekteres (normalstores.com havde et 15-09-2026 og havde fjernet det 30-09-2026).
    Den strengeste fortolkning er valgt med vilje: forbyder EN af grupperne stien, hentes
    der ikke. 4xx paa robots.txt = ingen regler (RFC 9309 2.3.1.3) - undtagen 401/403/429,
    som er en blokering; 5xx og timeout = alt forbudt (2.3.1.4). En omdirigering, som
    urllib i Python 3.9 ikke foelger (308), giver ogsaa 'forbudt' - fejler hoejt, ikke tavst.

    Kaldes for HVERT kald (_raw -> _tjek_robots), saa svaret caches pr. vaert pr. koersel.
    Et forbigaaende udfald (5xx, timeout, afbrudt forbindelse) proeves én gang til, foer
    vaerten regnes som forbudt resten af koerslen; en laas sikrer, at traade, der starter
    samtidig, ikke henter filen hver for sig."""
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname:
        raise ValueError(f'ikke en http(s)-url: {url!r}')    # foer laasen (se _tjek_robots)
    vaert = f'{p.scheme}://{p.netloc}'
    # Et FORBIGAAENDE udfald (5xx, timeout) proeves igen efter ROBOTS_GENFORSOEG sekunder: ellers gjaldt
    # to timeouts ved foerste kald som forbud hele koerslen, og validate.py's adressevask stod stille
    # (review 14-10-2026). 401/403/429 er en blokering og proeves ikke igen.
    if vaert in _ROBOTS_FORBIGAAENDE and time.monotonic() - _ROBOTS_FORBIGAAENDE[vaert] > ROBOTS_GENFORSOEG:
        with _ROBOTS_LAAS:
            if vaert in _ROBOTS_FORBIGAAENDE and time.monotonic() - _ROBOTS_FORBIGAAENDE[vaert] > ROBOTS_GENFORSOEG:
                _ROBOTS.pop(vaert, None)
                del _ROBOTS_FORBIGAAENDE[vaert]
    if vaert not in _ROBOTS:
        with _ROBOTS_LAAS:
            for forsoeg in (1, 2):
                if vaert in _ROBOTS:
                    break
                _ROBOTS_HENTES.aktiv = True
                try:
                    svar = _text(vaert + '/robots.txt', 30)
                except urllib.error.HTTPError as e:
                    _ROBOTS_GRUND[vaert] = f'HTTP {e.code}'
                    if 400 <= e.code < 500:
                        svar = '' if e.code not in (401, 403, 429) else None
                        if e.code == 429:             # en hastighedsgraense, ikke en blokering (review 14-10-2026)
                            _ROBOTS_FORBIGAAENDE[vaert] = time.monotonic()
                    else:
                        svar = None if forsoeg == 2 else _PROEV_IGEN
                        if forsoeg == 2:
                            _ROBOTS_FORBIGAAENDE[vaert] = time.monotonic()
                except Exception as e:
                    _ROBOTS_GRUND[vaert] = f'{type(e).__name__}: {e}'[:80]
                    svar = None if forsoeg == 2 else _PROEV_IGEN
                    if forsoeg == 2:
                        _ROBOTS_FORBIGAAENDE[vaert] = time.monotonic()
                finally:
                    _ROBOTS_HENTES.aktiv = False
                # Tidspunktet FOER _ROBOTS: andre traade laeser _ROBOTS uden laas, og ser de vaerten
                # i cachen foer tidspunktet, venter de ikke Crawl-delay efter robots.txt (testene 14-10-2026).
                _SIDSTE_KALD[vaert] = time.monotonic()
                if svar is _PROEV_IGEN:
                    time.sleep(3)
                else:
                    _ROBOTS[vaert] = svar
    tekst = _ROBOTS[vaert]
    if tekst is None:
        return False
    # _text afkoder med 'utf-8', saa en BOM bliver staaende som '﻿' foran foerste
    # linje, og str.strip() fjerner den ikke. Saa blev 'User-agent: ClaudeBot / Disallow: /'
    # ikke genkendt, og stien blev meldt TILLADT (testet 30-09-2026; ligeher.nu og
    # pub.fvst.dk leverer netop filer med BOM).
    tekst = tekst.lstrip('﻿')
    grupper, cur, regler_set = [], None, False
    for linje in tekst.splitlines():
        linje = linje.split('#', 1)[0].strip()
        if ':' not in linje:
            continue
        k, v = (s.strip() for s in linje.split(':', 1))
        k = k.lower()
        if k == 'user-agent':
            if cur is None or regler_set:
                cur = ([], []); grupper.append(cur); regler_set = False
            cur[0].extend(_ua_navne(v))
        elif k in ('allow', 'disallow') and cur is not None:
            regler_set = True
            if v:
                cur[1].append((k == 'allow', _robots_norm(v)))
    sti = _robots_norm((p.path or '/') + ('?' + p.query if p.query else ''))

    def rammer(m):
        rx = ''.join('.*' if c == '*' else '$' if (c == '$' and i == len(m) - 1) else re.escape(c)
                     for i, c in enumerate(m))
        return re.match(rx, sti) is not None

    def tillader(regler):
        bedst = None                        # (laengde, allow): laengst vinder, Allow ved lige
        for allow, m in regler:
            if rammer(m) and (bedst is None or (len(m), allow) > bedst):
                bedst = (len(m), allow)
        return bedst is None or bedst[1]
    # RFC 9309 2.2.1: flere grupper for samme agent laegges sammen til én. '*' og hver Claude-agent
    # overholdes stadig hver for sig (den strengeste fortolkning, se ovenfor), men en senere
    # 'User-agent: * / Allow: /a/b' gaelder nu sammen med en tidligere 'User-agent: * / Disallow: /a'.
    pr_agent = {}
    for navne, regler in grupper:
        for a in navne:
            if a == '*' or a in agenter:
                pr_agent.setdefault(a, []).extend(regler)
    return all(tillader(r) for r in pr_agent.values())


def robots_forbigaaende(url):
    """Kunne vaertens robots.txt ikke laeses paa grund af et forbigaaende udfald (5xx, timeout eller 429, se
    _robots_tilladt)? Saa hentes den igen efter ROBOTS_GENFORSOEG, og refresh_retail proever henteren én gang til
    (01-12-2026). Et laest forbud, 401/403 og Crawl-delay-budgettet gaelder hele koerslen og proeves ikke igen."""
    p = urllib.parse.urlsplit(url)
    return f'{p.scheme}://{p.netloc}' in _ROBOTS_FORBIGAAENDE


def _ua_navne(v):
    """'ClaudeBot/1.0 (+https://...)' -> ['claudebot']; 'ClaudeBot, GPTBot' -> ['claudebot', 'gptbot'];
    'ClaudeBot;' -> ['claudebot'] (+ versions-tokens). Foer blev hele vaerdien brugt, saa en
    ClaudeBot-gruppe skrevet saadan blev overset, og en forbudt sti meldt TILLADT (review 14-10-2026)."""
    # Alle tokens i vaerdien taeller (den strengeste fortolkning): 'GPTBot/1.0, ClaudeBot/1.0' blev foer
    # klippet ved foerste '/' til ['gptbot'], saa ClaudeBot-forbuddet blev overset (testene 14-10-2026).
    # Versionsnumre og url-dele bliver ogsaa tokens, men de kan ikke ligne '*' eller en Claude-agent.
    return [t.lower() for t in re.findall(r'[A-Za-z0-9_*\-]+', v)]


def _robots_norm(s):
    """RFC 9309 2.2.2: foer sti og regel sammenlignes, procent-kodes tegn uden for ASCII (UTF-8), og
    %XX for et 'unreserved' tegn (A-Z a-z 0-9 - . _ ~) afkodes; andre %XX skrives med store bogstaver.
    Ellers matchede 'Disallow: /butik/æble' ikke '/butik/%C3%A6ble' og 'Disallow: /%7Eadmin' ikke
    '/~admin' - stien blev meldt TILLADT (fundet af testene 14-10-2026)."""
    s = ''.join(c if ord(c) < 128 else urllib.parse.quote(c, safe='') for c in s)

    def afkod(m):
        c = chr(int(m.group(1), 16))
        return c if re.fullmatch(r'[A-Za-z0-9._~-]', c) else '%' + m.group(1).upper()
    return re.sub(r'%([0-9A-Fa-f]{2})', afkod, s)


def _crawl_delay(vaert, agenter=_CLAUDE_AGENTER, loft=None):
    """Sekunder mellem to kald til `vaert` ('https://x.dk') efter robots.txt's Crawl-delay (ikke en
    del af RFC 9309, men respekteres): den strengeste i '*'-gruppen og i grupper for en Claude-agent
    plus linjer uden for enhver gruppe (halifax.dk har 'Crawl-delay: 10' foer Yoast-blokken).
    Grupper for andre bots gaelder ikke os (starbucks.com: 'User-Agent: MJ12bot / Crawl-Delay: 5';
    maxizoo.dk: AhrefsBot, MJ12bot, Pinterest - 14-10-2026). Laeser den robots.txt, _robots_tilladt
    allerede har hentet. 0 hvis ingen. Intet loft som standard: en vaert, der beder om 60 s, faar 60 s
    (foer 30 s - et brud); bliver ventetiden for lang, stopper CRAWL_BUDGET henteren i stedet."""
    tekst = (_ROBOTS.get(vaert) or '').lstrip('\ufeff')
    tal, agenter_nu, i_regler, gaelder = [], [], True, True    # foer foerste gruppe: gaelder alle
    for linje in tekst.splitlines():
        linje = linje.split('#', 1)[0].strip()
        if ':' not in linje:
            continue
        k, v = (s.strip() for s in linje.split(':', 1))
        k = k.lower()
        if k == 'user-agent':
            if i_regler:                          # en ny gruppe begynder
                agenter_nu, i_regler = [], False
            agenter_nu.extend(_ua_navne(v))
            gaelder = any(a == '*' or a in agenter for a in agenter_nu)
            continue
        i_regler = True
        if k == 'crawl-delay' and gaelder:
            try:
                d = float(v)
            except ValueError:
                continue
            if d >= 0:                            # 'nan' (nan >= 0 er falsk) og negative tal ignoreres
                tal.append(d)
    if not tal:
        return 0
    return min(max(tal), loft) if loft else max(tal)


def _vent_crawl_delay(url, log=True):
    """Kaldes af _tjek_robots foer HVERT kald: venter, til Crawl-delay (for os, se _crawl_delay) er
    gaaet siden det seneste kald til samme vaert, robots.txt-hentningen medregnet. 14-10-2026 hentede
    loevbjerg() lovbjerg.dk's butiksside straks efter robots.txt, skoent 'User-agent: *' beder om
    10 s; halifax() og cocks_cows() ventede selv. Nu goer alle hentere det, ogsaa traade i _map."""
    p = urllib.parse.urlsplit(url)
    vaert = f'{p.scheme}://{p.netloc}'
    d = _crawl_delay(vaert)
    if not d:
        return
    with _KALD_LAASE_LAAS:
        laas = _KALD_LAASE.setdefault(vaert, _threading.Lock())
    with laas:
        if vaert in _SIDSTE_KALD:
            vent = _SIDSTE_KALD[vaert] + d - time.monotonic()
            if vent > 0:
                # Et budget pr. vaert, saa en lang Crawl-delay stopper ÉN henter i stedet for at draebe
                # hele retail-trinnet ved dets 25-minutters loft (review 14-10-2026).
                if _VENTET.get(vaert, 0) + vent > CRAWL_BUDGET:
                    grund = (f'Crawl-delay {d:g} s paa {p.netloc}: budgettet paa {CRAWL_BUDGET} s ventetid '
                             f'pr. koersel er brugt')
                    if log:
                        ROBOTS_STOP.append((f'{p.scheme}://{p.netloc}{p.path}', grund))
                    raise RobotsForbudt(grund + ' - henter ikke flere sider')
                _VENTET[vaert] = _VENTET.get(vaert, 0) + vent
                time.sleep(vent)
        _SIDSTE_KALD[vaert] = time.monotonic()


# Etage/lejemaal som et helt komma-led: 'st. th.', '1. 7', 'st. 4', 'lejemål 2300',
# 'Plan 2 - butik 63'.
_ENHED = re.compile(r'^(?:st|stuen|kl|kld|\d{1,2})\.?(?:\s*(?:th|tv|mf|\d{1,3})\.?)?$'
                    r'|^(?:lejemål|lejemaal|plan|butik|unit)\b', re.I)


def _normal_gade_nr(s):
    """Kaedens adressetekst -> 'Vej nr'.

    Fjerner etage/lejemaal ('Kastetvej 37, st.', 'Ballerup-Centret 2, 1. 7'),
    centernavne som ekstra komma-led - baade FOER vejen ('Metropol, Østergade 30') og
    EFTER ('Løven 4, City Syd') -, skriver 'Markedsvej 24 B' som '24B' og goer et
    husnummer-interval til dets foerste nummer ('Torvegade 45-47' -> 'Torvegade 45',
    'Skråvej 6A-6B' -> 'Skråvej 6A', 'Fælledvej 1C-D' -> 'Fælledvej 1C').
    dawa.split_street klarer selv intervaller uden bogstav, men ikke '6A-6B' og ikke et
    centernavn foran vejen; og KILDEFEJL/UDELADT noegler paa netop denne tekst."""
    dele = [d.strip() for d in _ren(s).split(',') if d.strip()]
    rest = [d for d in dele if not _ENHED.search(d)] or dele[:1]
    med_nr = [d for d in rest if re.search(r'[^\W\d_].*\s\d', d)]
    g = med_nr[0] if med_nr else (rest[0] if rest else '')
    g = re.sub(r'\s+(?:st|stuen)\.?(?:\s*(?:th|tv|mf)\.?)?$', '', g, flags=re.I)
    g = re.sub(r'(\d+)\s*([A-Za-zÆØÅæøå]?)\s*-\s*\d*\s*[A-Za-zÆØÅæøå]?$',
               lambda m: m.group(1) + m.group(2).upper(), g)
    g = re.sub(r'(\d)\s+([A-Za-zÆØÅæøå])$', lambda m: m.group(1) + m.group(2).upper(), g)
    return g.strip()


def _dk_postnr(pn):
    """4 cifre og ikke 39xx (Groenland). Faeroeerne har 3 cifre, Sverige/Tyskland 5."""
    pn = str(pn or '').strip()
    return pn if re.fullmatch(r'\d{4}', pn) and not pn.startswith('39') else ''


def _afst_m(a, b, c, d):
    """Afstand i meter (haversine) mellem (a, b) og (c, d)."""
    import math as _m
    r = _m.pi / 180
    x, y = (c - a) * r, (d - b) * r
    return 2 * 6371000.0 * _m.asin(_m.sqrt(_m.sin(x / 2) ** 2 +
                                           _m.cos(a * r) * _m.cos(c * r) * _m.sin(y / 2) ** 2))


def _gmaps_naal(url, lat, lon):
    """Kaedens koordinat -> Google-stedets naal, NAAR koordinaten er kortets midtpunkt.

    Et Google Maps-link har to slags koordinater: '@lat,lon' er KORTUDSNITTETS midte,
    '!3d<lat>!4d<lon>' (den sidste i linket) er selve stedets naal. For de tre nyeste
    Normal-poster (30-09-2026: Aalborg Kennedy Arkaden, Espergærde Centret, Fredericia
    Erritsø) er latitude/longitude kopieret fra '@', og naalen ligger 156-162 m vaek:
    Erritsø-naalen staar 0 m fra DAR-punktet for CVR-adressen Strevelinsvej 1C, mens
    kaedens koordinat giver 'Gl. Landevej 63'; Kennedy-naalen 56 m fra CVR's John F.
    Kennedys Plads 1B mod 206 m. Rettes KUN naar koordinaten er '@' (hoejst 3 m) og
    naalen ligger over 30 m derfra - det rammer ingen af de 168 aabne butikker i dag.
    (Et link kan pege paa en ANDEN butik, fx Køge Brogade -> 'NORMAL Køge, Strædet', men
    der er koordinaten ikke '@', saa den roeres ikke.)"""
    if lat is None or not url:
        return lat, lon
    vp = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', url)
    naale = re.findall(r'!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)', url)
    if not vp or not naale:
        return lat, lon
    nla, nlo = _dk_koord(*naale[-1])
    if nla is None or _afst_m(lat, lon, float(vp.group(1)), float(vp.group(2))) > 3 \
            or _afst_m(lat, lon, nla, nlo) <= 30:
        return lat, lon
    return nla, nlo


_MAANED = {'januar': 1, 'februar': 2, 'marts': 3, 'april': 4, 'maj': 5, 'juni': 6, 'juli': 7,
           'august': 8, 'september': 9, 'oktober': 10, 'november': 11, 'december': 12}


def _aabner_senere(tekst, idag=None):
    """'(åbner snart)' -> True; '(åbner den 30. september)' -> True indtil den dag.
    En aabningstekst vi ikke kan laese regnes som 'endnu ikke aaben'. Uden aar: en dato
    mere end et halvt aar tilbage er naeste aars ('åbner den 5. januar' set i december)."""
    import datetime as _dt
    t = _ren(tekst).lower()
    if 'åbner' not in t and 'aabner' not in t:
        return False
    idag = idag or _dt.date.today()
    m = re.search(r'(\d{1,2})\.?\s*([a-zæøå]+)', t)
    if not m or m.group(2) not in _MAANED:
        return True
    try:
        d = _dt.date(idag.year, _MAANED[m.group(2)], int(m.group(1)))
        if (idag - d).days > 183:
            d = d.replace(year=idag.year + 1)
        elif (d - idag).days > 183:
            # 'Åbner 20. november' laest i februar er en forældet tekst fra sidste aar.
            d = d.replace(year=idag.year - 1)
    except ValueError:
        return True
    return d > idag


NORMAL_URL = 'https://www.normalstores.com/stores?culture=da-dk'
NORMAL_TJEK = 'pZEC1r'      # Normal paa Tjek/eTilbudsavis (squid-api.tjek.com/v2/dealers, 04-11-2026)


def normal():
    """Normal (NORMAL A/S, CVR 34883793) fra kaedens butiksliste paa Tjek/eTilbudsavis.

    Fra senest 26-10-2026 forbyder www.normalstores.com/robots.txt ClaudeBot, anthropic-ai og
    Claude-Web hele sitet ('Disallow: /'), saa kaedens egen butiksfinder (_normal_egen_liste)
    hentes ikke laengere; de ugentlige koersler 26-10 og 02-11-2026 fejlede paa det. Tjek er
    kaedens tilbudsavis-opsaetning, som kaeden selv fodrer, og Tjek's robots.txt tillader os -
    samme loesning som for thansen (29-09-2026).

    Efterproevet 04-11-2026 mod vores 169 raekker (fra kaedens egen liste 19-10-2026): Tjek har
    170 poster. Den ene er kaedens cafe 'Normal Original' i Silkeborg; den frasorteres. 165
    ligger inden for 150 m af vores raekker (median 21 m). De sidste 4 er samme butik, men Tjek's
    pin staar 156-317 m forkert (Køge Brogade, Egedal Centret, Ballerup og Kennedy Arkaden); de
    holdes paa vores pin i KILDEFEJL, ligesom kaedens egne forkerte pins blev det.

    FAELDER:
      * Tjek kan vise en butik foer aabningsdagen (gennemgang 29-30/9-2026), og der er intet
        'åbner snart'-felt som i kaedens egen liste.
      * Tjek skriver gaden som kaeden ('Brogade 11-13', 'Centertorvet 4-8'), ikke altid som
        normalstores.com; KILDEFEJL-noeglerne er Tjek's tekster.
      * Navne: Tjek skriver 'Normal <by>, <sted>'. Som i _normal_egen_liste bliver det
        'Normal <by> <sted>', og staar byen forrest i stedet, bruges kun stedet. Navnet bruges
        kun til nye raekker; refresh_retail parrer paa navn og naerhed.
    Forventet: 169 (04-11-2026)."""
    def behold(s):
        return not re.search(r'(?i)\boriginal\b', s.get('name') or '')
    out = _tjek(NORMAL_TJEK, 'Normal', forventet=(150, 200), behold=behold)
    for x in out:
        by_, _, sted = x['name'][len('Normal '):].partition(', ')
        if sted:
            x['name'] = 'Normal ' + (sted if sted.lower().startswith(by_.lower()) else f'{by_} {sted}')
    return out


def _normal_egen_liste():
    """Normal (NORMAL A/S, CVR 34883793) fra kaedens EGEN butiksfinder.

    BRUGES IKKE fra 04-11-2026: robots.txt paa www.normalstores.com forbyder os (se normal(),
    der henter fra Tjek). Bevaret, hvis kaeden aabner igen; KILDEFEJL-noeglerne nedenfor er nu
    Tjek's gadetekster.

    Kilde: www.normalstores.com/stores?culture=da-dk - det JSON-endpoint som
    /dk/find-butikaabningstid/ selv kalder (Vue-appens storesGet; basePath er
    window.appData.cmsHost). Ét kald, 173 poster 30-09-2026. normal.dk og
    www.normal.dk viderestiller til www.normalstores.com/dk/.

    ROBOTS: 15-09-2026 forbød normalstores.com ClaudeBot. Det var Cloudflares styrede
    robots.txt (Wayback 03-05-2026: 'Content-Signal: search=yes,ai-train=no' og
    'User-agent: ClaudeBot / Disallow: /' m.fl.). 30-09-2026 er den slaaet fra: robots.txt
    er 'User-agent: * / Disallow:' uanset UA. Cloudflare BLOKERER dog stadig UA'erne
    ClaudeBot og anthropic-ai paa /stores og /dk/robots.txt ('Your request was blocked.',
    403; kun /robots.txt svarer dem) - et fravalg af AI-TRAENING; Claude-User og
    Claude-SearchBot faar 200 paa /stores. Listen bruges ikke til traening. Slaar
    vaerten den styrede robots.txt til igen, fanger _robots_tilladt ClaudeBot-gruppen, og
    henteren fejler hoejt i stedet for at hente. Pythons standard-UA faar Cloudflare 1010.

    Efterproevet 30-09-2026 mod de 168 CSV-raekker, CVR's P-enheder (183 aktive under
    34883793) og Foedevarestyrelsens smiley-register (180 registreringer):
      * Alle 168 aabne butikker svarer til en P-enhed/smiley-registrering; de oevrige
        P-enheder er HQ, lagre, kantiner, e-handel, cafeen Original, City Vest (2015) og
        seks 2021-enheder (Blåvand, Faaborg, Assens, Marielyst, Løkken, Ringkøbing) - de
        syv sidste uden butik i listen og uden smiley-registrering. De nyeste P-enheder
        (Kennedy Arkaden 28-07-2026, Erritsø 14-07-2026) staar i listen: kilden er aktuel.
      * 165 parret inden for 150 m efter KILDEFEJL. Lyngby Storcenter (kaedens pin 183 m
        forkert; centrets egen side og naboerne afgjorde det) er rettet i KILDEFEJL
        01-10-2026, saa alle parres nu uden KOORD-AFVIGELSE.
      * 1 ny: Aalborg Kennedy Arkaden, aabnede 30-09-2026 (LigeHer.nu, Ritzau).
      * 1 CSV-dublet: 'Normal Silkeborg', Viborgvej 14 - samme butik som 'Normal Silkeborg
        Nørrevænget' (Viborgvej 16A): kaedens telefon +45 42 13 04 22 staar paa den
        OSM-node raekken kom fra; CVR og smiley har én enhed dér.
      * Haderslev FLYTTEDE 29-04-2026 fra Gravene til Bispegade 15 (kaedens
        pressemeddelelse 18-04-2026; CVR-adressen skiftede med virkning mellem 15-04 og
        01-05-2026; ny smiley-registrering 1515377). Kaedens pin staar stadig ved den
        gamle butik - se KILDEFEJL.
    Tjek (pZEC1r) havde samme dag 169: de 168 + cafeen Original, men ikke de 2 uaabnede.

    FAELDER:
      * Listen er IKKE kun butikker: cafeen 'Original' i Silkeborg ('(Lukket permanent)',
        cafeoriginal@normal.dk) og to 'Kaffebar' Rolig' (Aalborg Algade 19, Aarhus
        Søndergade 39-43) paa samme adresse som en butik. Rigtige butikker har en
        butiksmail DKnnnn@normal.dk (Rosengårdcentret skriver 'dk1081' med smaat);
        de tre har ingen. Filtrér paa mailen OG navnet.
      * Status staar i namePostFix, ikke i et felt: '(åbner snart)' (Espergærde,
        Fredericia Erritsø), '(åbner den 30. september)' (Aalborg Kennedy Arkaden) og
        '(Lukket permanent)'. Uaabnede butikker har desuden closed=true alle ugens dage
        - bruges som reserve, hvis teksten mangler. Hørsholm har en gammel
        '(Lukket i perioden 23/8 - 4/9 - genåbning 5/9)' og er aaben.
      * NYE butikker faar kortudsnittets midte som koordinat i stedet for stedets naal
        (156-162 m forkert paa de tre nyeste) - se _gmaps_naal. Uden rettelsen skrev
        refresh_retail Kennedy Arkaden som 'John F. Kennedys Plads 3' (7-Eleven Aalborg
        Station), og Espergærde ville faa 'Vestermarken 12'.
      * Kaeden opdaterer adresseTEKSTEN, men ikke altid pinnen: Haderslev staar paa
        Bispegade 15 med pin ved den gamle butik, og ugekoerslen ser det ikke, fordi
        pinnen stadig er enig med vores gamle raekke.
      * Kaedens pin ligger over 150 m fra DAR-punktet for dens EGEN adresse i 12 af 168
        tilfaelde, mest i storcentre. Google-linket i googleMapsUrl peger undertiden paa
        en ANDEN butik ('NORMAL Køge, Strædet' for Brogade) eller et gammelt navn
        ('NORMAL Haderslev, Gravene').
      * address er fri tekst: centernavne foran vejen ('Metropol, Østergade 30'),
        lejemaal ('Plan 2 - butik 63'), etager ('1. 7', 'st. th.'), intervaller
        ('Nygade 1-3') og forkortelser ('John F. Kennedys Pl. 1', som DAR ikke kender).
        Se _normal_gade_nr. 32 af 168 findes ikke ordret i DAR.
      * Enkelte koordinater har kun 3 decimaler (Viborg Sct. Mathias Centret 56.449,
        9.405; Vejle Bryggen 55.705, 9.53).
      * culture=da-dk giver kun danske butikker; postnr- og DK-tjek er en sikring.
    Navn: 'Normal <by> <sted>' ud fra kaedens '<by>, <sted>'; staar byen allerede
    forrest i stedet ('Lyngby, Lyngby Storcenter'), bruges kun stedet.
    Forventet: 168 (170 butiksposter minus 2 'åbner snart', 30-09-2026)."""
    if not _robots_tilladt(NORMAL_URL):
        raise RuntimeError('normal: robots.txt paa www.normalstores.com forbyder nu /stores '
                           '- henter ikke (ClaudeBot var forbudt 15-09-2026)')
    d = _json(NORMAL_URL, 60)
    if not isinstance(d, list):
        raise RuntimeError(f'normal: uventet svar fra /stores: {str(d)[:200]}')
    out = []
    for x in d:
        navn = _ren(x.get('name'))
        post = _ren(x.get('namePostFix')).lower()
        if not re.fullmatch(r'dk\d{3,5}@normal\.dk', (x.get('email') or '').strip().lower()):
            continue                     # cafeen Original og Kaffebar' Rolig
        if re.search(r'kaffebar|caf[eé]|^original\b', navn, re.I):
            continue
        if 'permanent' in post or _aabner_senere(post):
            continue
        tider = x.get('openingHours') or []
        if tider and all(t.get('closed') for t in tider) and 'midlertidig' not in post:
            continue                     # lukket alle ugens dage = ikke aaben
        pn = _dk_postnr(x.get('postalCode'))
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if not pn or (lat is None and x.get('latitude') not in (None, '', 0)):
            continue                     # udenlandsk post eller koordinat uden for DK
        lat, lon = _gmaps_naal(x.get('googleMapsUrl'), lat, lon)
        by_, _, sted = (s.strip() for s in navn.partition(','))
        if sted.lower().startswith(by_.lower()):
            by_ = ''
        out.append({'brand': 'Normal', 'name': ' '.join(p for p in ('Normal', by_, sted) if p),
                    'street': _normal_gade_nr(x.get('address')), 'postnr': pn,
                    'by': _ren(x.get('city')), 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    if not 140 <= len(out) <= 210:
        raise RuntimeError(f'normal: {len(out)} butikker (forventet 140-210) - behandles som '
                           f'en koerselsfejl, ikke som lukninger/aabninger')
    return out


# Kendte fejl hos Normal (30-09-2026). Noeglen er kaedens gadetekst EFTER _normal_gade_nr.
# Koordinaterne er LAEST UD AF CSV'EN (vores raekke for samme butik) - undtagen Haderslev,
# hvor vores raekke er den gamle butik; dér er det DAR-punktet for den adresse CVR, smiley
# og kaeden selv angiver. Kan flyttes ind i KILDEFEJL-literalen. For Køge, Viborg, Herlev,
# Egedal og Ballerup er navnene forskellige OG pinnene over 150 m fra hinanden: uden posten
# tilfoejer refresh_retail butikken som NY BUTIK - en dublet - og melder vores raekke som
# mulig lukning.
KILDEFEJL.update({
    # --- Kaedens pin er forkert; CVR, smiley og OSM staar paa vores raekke.
    # Normal Køge Brogade: kaedens pin staar 45 m fra dens egen 'Køge, Strædet' (Rådhusstræde
    # 8C) og 322 m fra DAR-punktet for Brogade 11. Vores raekke staar 2 m fra det; CVR
    # P 1021500484 har Brogade 11 siden 2016, og OSM-noden med samme P-nummer staar 0 m fra
    # vores raekke. Kaedens Google-link peger paa 'NORMAL Køge, Strædet'.
    # Tjek skriver 'Brogade 11-13' og har samme forkerte pin (317 m fra vores, 04-11-2026).
    ('Normal', 'brogade 11-13'): {'lat': 55.455436, 'lon': 12.182177},
    # Normal Viborg Sct. Mathias Gade: CVR P 1020550690 har nr. 33 siden 2015; vores raekke
    # og OSM-noden staar 1 m fra DAR-punktet for 33, kaedens pin 182 m vest ved nr. 15C.
    ('Normal', 'sct. mathias gade 33'): {'lat': 56.449438, 'lon': 9.407599},
    # Normal Aarhus Storcenter Nord: CVR P 1026265866 = Finlandsgade 17, 41 m fra vores
    # raekke (= OSM-vejen); kaedens pin staar 248 m vaek i et andet postnummer (8210).
    ('Normal', 'finlandsgade 17'): {'lat': 56.169714, 'lon': 10.188919},
    # Normal Rødovre Centrum: 'Rødovre Centrum 35' findes ikke i DAR. CVR P 1021152508 =
    # Rødovre Centrum 1M, 35 m fra vores raekke (= OSM-noden); kaedens eget Google-sted
    # ligger 57 m fra vores raekke og 190 m fra kaedens pin.
    # Tjek skriver ogsaa 'Rødovre Centrum 35' med en pin 244 m fra vores (04-11-2026).
    ('Normal', 'rødovre centrum 35'): {'street': 'Rødovre Centrum 1N', 'lat': 55.679313, 'lon': 12.458711},
    # Normal Lyngby Storcenter: centrets egen butiksside siger 'i stueetagen, lige ved
    # indgangen fra Kanalvejsparken ... mellem Søstrene Grene og Joe & the Juice'. Kanalvej
    # er centrets oestside. Vores raekke (= OSM-noden 8598925318, shop=chemist) staar 14 m
    # fra vores Joe & The Juice Kanalvej og 63 m fra Søstrene Grene Lyngby Storcenter;
    # kaedens pin staar 183 m vaek i centrets sydvestlige hjoerne (01-10-2026).
    ('Normal', 'lyngby storcenter 1'): {'lat': 55.772424, 'lon': 12.50659},
    # --- UAFKLARET: kilderne er uenige om HVOR i centret butikken ligger (167-264 m).
    # Posterne holder vores pin, saa der ikke kommer en dublet. Revurdér; flyttes vores
    # raekke, skal posten slettes eller have de nye koordinater.
    # Normal Herlev Bymidte: FOR vores raekke: OSM-noden (P 1020550704, level 0,
    # start_date 2023-09-28), og den gamle OSM-node 200 m nord er sat til shop=vacant.
    # IMOD: CVR (Herlev Torv 28D -> Herlev Bygade 22 mellem 2022 og 2024), den nye
    # smiley-registrering 1359332 (Herlev Bygade 22), kaedens pin (29 m fra Herlev Bygade 22)
    # og kaedens Google-sted (5 m). Vores raekke staar 28 m fra centerbygningen (BBR 324).
    ('Normal', 'herlev torv 2'): {'lat': 55.723395, 'lon': 12.440382},
    # Normal Egedal Centret: FOR vores raekke (DAR-punktet for Centertorvet 4, lagt ind
    # 30-09-2026 ud fra kaedens tekst): kaedens tekst 'Centertorvet 4-8' og Egedal Centrets
    # egen butiksside (Centertorvet 4, rettet 26-03-2025). IMOD: CVR P 1020998578 (Egedal
    # Centret 90 siden 2019, 44E i 2016), smiley 577918 (Egedal Centret 90, sidst kontrolleret
    # 2017), kaedens pin (7 m fra Egedal Centret 90) og kaedens Google-sted (22 m). Ingen
    # OSM-node.
    # Tjek skriver 'Centertorvet 4-8'; Tjek's pin staar 264 m fra vores (04-11-2026).
    ('Normal', 'centertorvet 4-8'): {'lat': 55.768270, 'lon': 12.195231},
    # Normal Ballerup Stationscenter: butikken er i Ballerup Centret (centrets egen
    # butiksliste; CVR P 1019794152 = Ballerup-Centret 2 siden 2019, foer Banetoften 30).
    # Vores raekke er DAR-punktet for Ballerup-Centret 2 (lagt ind 30-09-2026) ved
    # indkoerslen, 100 m fra centerbygningen (BBR 324, 1973); kaedens pin og navn samt den
    # gamle smiley-registrering ('Ballerup Stationscenter', Banetoften 30) peger paa
    # stationsdelen (BBR 324 Banegårdspladsen 3, 1989), 167 m fra vores. Ingen OSM-node.
    # Tjek skriver 'Ballerup-Centret 2, 1. 7'; Tjek's pin staar 167 m fra vores (04-11-2026).
    ('Normal', 'ballerup-centret 2, 1. 7'): {'lat': 55.728983, 'lon': 12.355854},
    # --- Ny og flyttet butik.
    # Normal Aalborg Kennedy Arkaden (aabnede 30-09-2026): CVR P 1032601460 og smiley
    # 1599052 har John F. Kennedys Plads 1B. Kaedens 'John F. Kennedys Pl. 1' findes ikke i
    # DAR ('Pl.' genkendes ikke, og der er kun 1A-1U), saa refresh_retail faldt tilbage til
    # adressen ved pinnen. Pinnen rettes af _gmaps_naal til Google-stedet (56 m fra 1B).
    # Tjek skriver ogsaa 'John F. Kennedys Pl. 1', og Tjek's pin staar 156 m vest for vores (04-11-2026).
    ('Normal', 'john f. kennedys pl. 1'): {'street': 'John F. Kennedys Plads 1B', 'lat': 57.042295, 'lon': 9.918793},
    # Normal Haderslev Bispegade: flyttede 29-04-2026 fra Gravene til Bispegade 15 (kaedens
    # pressemeddelelse 18-04-2026; CVR P 1021873221 skiftede adresse med virkning mellem
    # 15-04 og 01-05-2026; ny smiley-registrering 1515377). Kaedens pin staar stadig 77 m
    # fra vores GAMLE raekke (Nørregade 19 / Gravene 1). Koordinat = DAR-punktet for
    # Bispegade 15 (BBR-butiksbygningen Bispegade 13 staar 17 m derfra). Foerste ugekoersel
    # tilfoejer derfor 'Normal Haderslev Bispegade' og melder 'Normal Haderslev' som mulig
    # lukning; den gamle raekke skal slettes i haanden (eller flyttes hertil foerst).
    ('Normal', 'bispegade 15'): {'lat': 55.250509, 'lon': 9.485774},
})


# ---- Harald_Nyborg (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# Kraever hjaelperne _robots_tilladt, _normal_gade_nr og _dk_postnr fra Normal-blokken
# (retail_sources.normal); indsaet den foerst.

HARALD_NYBORG_URL = 'https://www.harald-nyborg.dk/butikker'


def harald_nyborg():
    """Harald Nyborg (Harald Nyborg A/S, CVR 37783315) fra kaedens EGEN butiksliste.

    Kilde: www.harald-nyborg.dk/butikker. Siden er server-renderet og har HELE listen
    i window.initialQueryClientState - en dehydreret React Query-cache, hvor 'state' er
    en JSON-STRENG med JSON indeni (to json.loads). Listen ligger under queryKey
    '/internal/physicalshop/listAllPhysicalShops'.

    ROBOTS: 'Disallow: /api/' og 'Disallow: /internal/' for alle. Klientens eget kald
    til /internal/physicalshop/... er altsaa FORBUDT og maa ikke bruges direkte - men
    /butikker er tilladt, og dataene staar allerede i den side. Henteren laeser
    robots.txt ved hver koersel og fejler hoejt, hvis /butikker bliver forbudt.
    Sitemap'et (sitemap-bizzkitcms.xml) har kun /butikker, ingen butikssider.

    Efterproevet 30-09-2026: 74 butikker = vores 74, samme butikker. 70 parret inden
    for 150 m (median 28 m); de sidste 4 (Grenå, Næstved, Nykøbing Mors, Ribe) har
    kaedens pin 155-253 m fra vores raekke og 167-250 m fra DAR-punktet for kaedens egen
    adresse, mens vores raekke staar ved BBR-butiksbygningen med den adresse - rettes i
    KILDEFEJL. Tjek (883cJ) gav de samme 74 med samme pins og adresser. Kaeden skriver
    selv 'mere end 70 butikker' paa siden.

    FAELDER:
      * address har ekstra led: 'Løven 4, City Syd', 'Prøvestenscenteret, Birkedalsvej
        16', 'Herlev Hovedgade 41, BIG', 'Industrivej Syd 5, Birk'; intervaller
        ('Gladsaxevej 367-371', 'Fælledvej 1C-D') og 'Markedsvej 24 B'. Se _normal_gade_nr.
      * 14 af 74 adresser findes ikke ordret i DAR: stavemaader ('Gl. Lyngvej',
        'H.C.Ørstedsvej', 'Midtpunkt 37' for Hørsholm Midtpunkt) og bogstaver der
        mangler eller er for meget (Vejlevej 255 -> DAR 255C, Marsvej 19 -> 19C,
        Vindrosen 1A -> 1). Afstem paa koordinat, ikke paa tekst.
      * city kan have bydel efter komma ('Tilst, Århus', 'Viby J., Århus') og
        foranstillede mellemrum (' Haslev'); name kan have efterstillet mellemrum
        ('Hørsholm ').
      * Lat/lon er TEKST ('57.151698').
    Navn: 'Harald Nyborg <kaedens navn>', ' - ' -> ' ' ('Aarhus - Tilst' -> 'Aarhus
    Tilst') og uden formatet ' - Citybutik' (København NV/V), som vores raekker.
    Forventet: 74."""
    if not _robots_tilladt(HARALD_NYBORG_URL):
        raise RuntimeError('harald_nyborg: robots.txt paa www.harald-nyborg.dk forbyder nu '
                           '/butikker - henter ikke')
    h = _text(HARALD_NYBORG_URL, 90)
    m = re.search(r'window\.initialQueryClientState\s*=\s*', h)
    if not m:
        raise RuntimeError('harald_nyborg: initialQueryClientState findes ikke paa /butikker')
    ydre = json.loads(_balanced(h, h.index('{', m.end())))
    st = ydre.get('state', ydre)
    st = json.loads(st) if isinstance(st, str) else st
    butikker = None
    for q in (st or {}).get('queries') or []:
        if 'physicalshop' in json.dumps(q.get('queryKey')).lower():
            butikker = (q.get('state') or {}).get('data')
            break
    if not isinstance(butikker, list):
        raise RuntimeError('harald_nyborg: butikslisten (physicalshop) mangler paa /butikker')
    out = []
    for x in butikker:
        a = x.get('address') or {}
        pn = _dk_postnr(a.get('zipCode'))
        lat, lon = _dk_koord(a.get('latitude'), a.get('longitude'))
        if not pn or (lat is None and a.get('latitude') not in (None, '')):
            continue
        navn = re.sub(r'\s*-\s*citybutik$', '', _ren(x.get('name')), flags=re.I)
        navn = _ren(navn.replace(' - ', ' ')).rstrip('.')
        out.append({'brand': 'Harald Nyborg', 'name': f'Harald Nyborg {navn}',
                    'street': _normal_gade_nr(a.get('address')), 'postnr': pn,
                    'by': _ren(_ren(a.get('city')).split(',')[0]), 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    if not 60 <= len(out) <= 95:
        raise RuntimeError(f'harald_nyborg: {len(out)} butikker (forventet 60-95) - behandles '
                           f'som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# Kendte pin-fejl hos Harald Nyborg (30-09-2026). KOORDINATERNE ER LAEST UD AF CSV'EN
# (vores raekke for samme butik); noeglen er kaedens gadetekst EFTER _normal_gade_nr. Navnene er
# ens, saa uden posterne ville refresh_retail melde fire KOORD-AFVIGELSER hver uge.
KILDEFEJL.update({
    # Harald Nyborg: kaedens pin 167-250 m fra adressen og paa en anden adresse (reverse:
    # Hesselvang 7, Lunavej 2, Næssundvej 9A, Bohrsvej 2); vores raekke staar 7-48 m fra
    # DAR-punktet og ved BBR-butiksbygningen med kaedens egen adresse (Næstved: centret
    # Vestergårdsvej 30).
    ('Harald Nyborg', 'hesselvang 20'): {'lat': 56.384362, 'lon': 10.865404},
    ('Harald Nyborg', 'vestergårdsvej 32'): {'lat': 55.254567, 'lon': 11.792685},
    ('Harald Nyborg', 'vester fald 4'): {'lat': 56.788959, 'lon': 8.827509},
    ('Harald Nyborg', 'industrivej 20c'): {'lat': 55.350747, 'lon': 8.778473},
})


# ---- foetex (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# Salling Group: foetex.dk og bilka.dk er samme Nuxt 2-frontend. Butiksoversigten har
# kaedens egen butiksliste i window.__NUXT__ som stores:{<butiksnr>:"/kundeservice/
# find-butik/<slug>/c/<slug>/",...}. Adresse og koordinat henter siden derimod i
# browseren fra api.sallinggroup.com/v2/stores, og robots.txt paa api.sallinggroup.com
# er 'Disallow: /' med Allow KUN for /v1/ecommerce/*/search/ og /v1/ecommerce/*/cms/pages
# (laest 30-09-2026). Den sti kaldes derfor ikke - heller ikke med frontendens token.
SALLING_OVERSIGT = {
    'foetex': 'https://www.foetex.dk/kundeservice/find-din-foetex/',
    'bilka': 'https://www.bilka.dk/kundeservice/info/find-din-bilka/c/find-din-bilka/',
}
# Butikssider der staar i kaedens oversigt, selv om butikken er lukket. Hver post skal
# have sit belaeg skrevet ved siden af.
SALLING_UDGAAET = {
    # foetex.dk side 1346 'føtex City Vest' (Aarhus V). Siden er en tom CMS-skal som alle
    # butikssider (adressen kommer fra /v2/stores). Salling Group opgiver 119 butikker
    # under 'føtex, føtex food og føtex city' (sallinggroup.com/kaeder-butikker/noegletal,
    # pr. 31-08-2026) mod 120 sider; Tjek har 119 og ingen City Vest, og CVR har ingen
    # Salling-P-enhed i City Vest. De 119 andre sider parrer 1:1 med Tjek. (30-09-2026)
    'foetex-city-vest',
}
SALLING_SLAEK = 2    # tilladt forskel mellem Tjek og kaedens egen liste pr. maerke

# Tjek-koordinater der ligger 157-490 m fra vores pin. Toerkoersel af refresh_retail
# 30-09-2026 UDEN disse: 4 NY BUTIK (alle fire DUBLETTER - de har et andet navn end vores
# raekke og slipper under 10 %-spaerren, saa --apply ville skrive dem ind), 4 falske
# MULIG LUKNING og 6 ugentlige KOORD-AFVIGELSER. Koordinaterne er LAEST FRA
# dagligvarer_dk.csv 30-09-2026, og i 9 af 10 tilfaelde ligger vores pin 4-61 m fra
# DAR-punktet for butikkens egen adresse og/eller ved BBR-bygningen (322 detailhandel)
# paa den adresse; Tjeks pin goer ikke.
KILDEFEJL.update({
    # Tjek-pin ved Perlegade 81 (bymidten), 485 m fra DAR-punktet for Kastanie Alle 3
    ('føtex', 'kastanie allé 3'): {'lat': 54.909249, 'lon': 9.792012},
    # Tjek-pin ved H.C. Ørsteds Vej 27, 392 m fra nr. 4B; vores pin 4 m fra 4B
    ('føtex', 'hc ørstedsvej 4'): {'lat': 55.675844, 'lon': 12.545707},
    # 'Kanalgaden 1' findes ikke i DAR; vores pin staar ved BBR-butiksbygningen
    # (Kanaltorvet 1) og 42 m fra CVR-adressen Nordmarks Alle 10
    ('føtex', 'kanalgaden 1'): {'lat': 55.655568, 'lon': 12.355420},
    # DR Byen: Tjek-pin (4 decimaler) 147 m fra DAR-punktet for nr. 102, vores 50 m.
    # NB: vores raekke hedder 'føtex Ørestad, Amagerfælledvej 108'; kaeden OG CVR siger 102.
    ('føtex', 'amagerfælledvej 102'): {'lat': 55.656741, 'lon': 12.592205},
    # Fisketorvet: TVIVLSOM. Begge pins ligger i centret (BBR 324, 124.377 m2; 87 hhv.
    # 107 m fra bygningens punkt), men DAR-punktet for Kalvebod Brygge 59 er 40 m fra
    # Tjeks pin og 155 m fra vores. Flyttes CSV-raekken, skal denne post slettes.
    ('føtex', 'kalvebod brygge 59'): {'lat': 55.661658, 'lon': 12.559903},
    # Tjek-pin ved Emma Gads Vej 31; DAR nr. 13 og 15 ligger begge 5 m fra vores pin
    ('føtex food', 'michael strungesvej 15'): {'lat': 55.637912, 'lon': 12.581626},
    # Bilka: vores pin staar ved BBR-butiksbygningen paa kaedens egen adresse, Tjeks ikke
    ('Bilka', 'høegh guldbergsgade 10'): {'lat': 55.857608, 'lon': 9.852333},
    ('Bilka', 'niels bohrs alle 150'): {'lat': 55.378061, 'lon': 10.431422},
    ('Bilka', 'over bølgen 1'): {'lat': 55.598719, 'lon': 12.325443},
    ('Bilka', 'idagårdsvej 1'): {'lat': 55.390199, 'lon': 11.355717},
})


def _salling_kaedeliste(kaede):
    """Slugs i kaedens egen butiksliste (foetex.dk/bilka.dk), minus SALLING_UDGAAET."""
    url = SALLING_OVERSIGT[kaede]
    h = _text(url, 60)
    i = h.find('stores:{', max(0, h.find('window.__NUXT__')))
    if i < 0:
        raise RuntimeError(f'{kaede}: ingen stores:{{...}} i __NUXT__ paa {url} - '
                           f'siden er lagt om, og Tjek kan ikke efterproeves')
    blok = _balanced(h, i + len('stores:'))
    slugs = set(re.findall(r'\d+:"/kundeservice/find-butik/([^/"]+)/', blok))
    if len(slugs) < 10:
        raise RuntimeError(f'{kaede}: kun {len(slugs)} butikker i kaedens liste paa {url}')
    return slugs - SALLING_UDGAAET


def _salling_gade(s):
    """Tjek-gadetekst -> kun gade + husnummer. Tjek skriver etage, lokale og ekstra
    numre efter nummeret: 'Strandgade 83, St', "Ro's Torv 1, St 41", 'Nørre Voldgade
    94,96', 'Tordenskjoldsgade 21 St', 'Cityringen 24 DØR 392'. dawa.split_street
    laeser 'Cityringen 24 DØR 392' som vej 'Cityringen 24 DØR' nr. 392."""
    s = ' '.join((s or '').split()).split(',')[0].strip()
    return re.sub(r'\s+(?:st|kl|d[øo]r)\.?(?:\s+\S+)?$', '', s, flags=re.I)


def _salling_vagt(maerke, raekker, egne):
    if abs(len(raekker) - len(egne)) > SALLING_SLAEK:
        raise RuntimeError(f'{maerke}: Tjek har {len(raekker)} butikker, kaedens egen liste '
                           f'{len(egne)} - Tjek er ikke efterproevet og bruges ikke '
                           f'(behandles som en koerselsfejl, ikke som lukninger/aabninger)')


def foetex():
    """føtex og føtex food (Salling Group) fra eTilbudsavis/Tjek, som Salling selv fodrer
    (squid-api.tjek.com, forhandler bdf5A), EFTERPROEVET mod kaedens egen butiksliste paa
    foetex.dk/kundeservice/find-din-foetex/ ved hver koersel (SALLING_SLAEK).

    HVORFOR TJEK: foetex.dk har kaedens liste (120 butikssider, se SALLING_OVERSIGT), men
    ingen adresser; de kommer fra api.sallinggroup.com/v2/stores, som robots.txt forbyder,
    og developer-API'et kraever en noegle vi ikke har. Tjek bruges kun fordi den stemmer
    med kaedens EGEN liste - og det kontrolleres ved hver koersel.

    Kontrolleret 30-09-2026: Tjek 120 = 102 føtex (inkl. City og Go!) + 17 føtex food +
    1 føtex Outlet. De 119 butikker parrer 1:1 med kaedens sider; den 120. side (City Vest)
    er lukket, se SALLING_UDGAAET. Salling Group opgiver 119 (noegletal pr. 31-08-2026).
    Mod vores CSV: samme 102 + 17 butikker, ingen nye og ingen lukkede. 113 parrede inden
    for 150 m; 6 Tjek-pins laa 167-490 m fra vores og rettes i KILDEFEJL (5 paaviseligt
    forkerte, Fisketorvet tvivlsom).

    FORUDSAETNING FOER refresh_retail.KAEDER: vores raekke 'føtex Big, Herlev' (Herlev Torv
    24B) er i virkeligheden føtex Herlev (kaeden og CVR: Herlev Bygade 9; DAR-punktet 41 m
    fra pinnen) og skal omdoebes til 'føtex Herlev'. Ellers parrer refresh_retail den paa
    NAVN med kaedens rigtige 'føtex Big, Herlev' (Herlev Hovedgade 25, 805 m vaek), og
    --apply skriver føtex Herlev ind som dublet. Med omdoebningen: 0 nye, 0 lukninger.

    FAELDER:
      * Tjek har 'føtex Outlet Øst' (Cityringen 6, Taastrup) - et non-food-outlet, som
        hverken er paa foetex.dk's liste eller i Sallings optaelling. Frasorteres.
      * foetex.dk's butikssider er tomme CMS-skaller; siden for en lukket butik bliver
        staaende (City Vest). En side beviser altsaa ikke at butikken er aaben.
      * Tjeks ADRESSE er kaedens egen (CVR er enig i de fleste tilfaelde), men 5 af dens
        KOORDINATER er paaviseligt forkerte - Sønderborg 485 m inde i bymidten, City Hc
        Ørstedsvej 392 m. Se KILDEFEJL; pinnene kan ikke bruges ukontrolleret.
      * CVR har 'FØTEX FOOD BLEGDAMSVEJ' (Blegdamsvej 118) som aktiv P-enhed, men den er
        hverken hos kaeden eller i Tjek - CVR halter; brug den ikke som kilde.
      * Tjek-navnene er 'føtex Food X'; vores maerke og navne er 'føtex food X'.
      * Gadeteksten har etage/lokale efter nummeret - se _salling_gade. 'Rødovre Centrum
        198 1m' og 'Benediktssgade 46' (sic) staar som kilden skriver; de matches paa
        naerhed og normaliseres af DAWA, hvis de nogensinde bliver nye.
    Forventet: føtex 102, føtex food 17."""
    egne = _salling_kaedeliste('foetex')
    egne_food = {s for s in egne if s.startswith('foetex-food-')}
    er_food = lambda s: re.match(r'føtex\s+food\b', s.get('name') or '', re.I)
    fx = _tjek('bdf5A', 'føtex', forventet=(85, 125),
               behold=lambda s: not er_food(s) and 'outlet' not in (s.get('name') or '').lower())
    ff = _tjek('bdf5A', 'føtex food', forventet=(10, 30), prefiks='føtex food', behold=er_food)
    _salling_vagt('føtex', fx, egne - egne_food)
    _salling_vagt('føtex food', ff, egne_food)
    for r in fx + ff:
        r['street'] = _salling_gade(r['street'])
    return _ret_kildefejl(fx + ff)


def bilka():
    """Bilka (Salling Group) fra eTilbudsavis/Tjek (forhandler 93f13), EFTERPROEVET mod
    kaedens egen butiksliste paa bilka.dk/kundeservice/info/find-din-bilka/ ved hver
    koersel. Samme opbygning og samme grund som foetex() - se den og SALLING_OVERSIGT.

    Kontrolleret 30-09-2026: bilka.dk lister 19 sider = 18 Bilka + 'a-z-hjoerring';
    Tjek har de samme 19, og Salling Group skriver '18 lavprisvarehuse og et A-Z varehus'
    (sallinggroup.com/kaeder-butikker; noegletal: Bilka 19 pr. 31-08-2026).
    Mod vores CSV: samme 18 varehuse. 14 parrede inden for 150 m; 4 Tjek-pins laa 157-287 m
    fra varehuset (vores pin staar ved BBR-butiksbygningen, Tjeks ikke) - se KILDEFEJL.

    FAELDER:
      * 'A-Z Hjørring' (A. F. Heidemannsvej 20) ligger under Bilka baade hos Tjek og paa
        bilka.dk, men er Sallings A-Z-varehus, ikke en Bilka. Tjek har tidligere kaldt
        det 'Bilka Hjørring' (se _tjek), og med det navn slap det igennem baade navne-
        filtret og taellevagten (19 mod 18) - derfor frasorteres det OGSAA paa adressen.
      * Tjek-navnene har centernavne med komma: 'Bilka One Stop, Fields', 'Bilka Waves,
        Hundige'. De beholdes; 'Bilka Waves, Hundige' er derfor IKKE navnelig med vores
        'Bilka Hundige', og uden KILDEFEJL-rettelsen blev den en falsk ny butik.
      * Bilka Randers: Tjek og CVR skriver Merkurvej 53, vores raekke Minervavej 6 -
        pinnene ligger 46 m fra hinanden, saa det er samme varehus; matchningen sker
        paa naerhed.
    Forventet: 18."""
    egne = {s for s in _salling_kaedeliste('bilka') if s.startswith('bilka-')}
    az = lambda s: re.search(r'a\.?\s*f\.?\s*heidemanns?\s*vej', s.get('street') or '', re.I)
    bk = _tjek('93f13', 'Bilka', forventet=(14, 24),
               behold=lambda s: (s.get('name') or '').strip().lower().startswith('bilka')
                                and not az(s))
    _salling_vagt('Bilka', bk, egne)
    for r in bk:
        r['street'] = _salling_gade(r['street'])
    return _ret_kildefejl(bk)


# ---- Profil_Optik (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
def _optik_gade(s):
    """Optikerkaedernes adressefelt -> 'vejnavn husnr[bogstav]'.

    Felterne har linjeskift ('Adelgade 25G\\nStore Torv\\n'), etage/doer ('Algade 28,
    st. th', 'Skelagervej 7. st. 6'), centernavn efter komma ('Ørbækvej 75,
    Rosengårdcentret'), intervaller ('Nørrebrogade 122-124', 'Farum Bytorv 55+57',
    'Torvegade 3C+3D') og bogstav med mellemrum eller smaat ('Algade 69 A', 'Vasevej
    109a'). dawa.split_street klarer de fleste, men IKKE '+' (intet husnummer) og
    ikke '7. st. 6' (den giver husnr 6). Foerste husnummer vinder, som i vores raekker."""
    s = _ren((s or '').strip().split('\n')[0])
    m = re.match(r'^(.*?[^\d\s])\s*(\d+)(?:\s?([A-Za-zÆØÅæøå])(?![A-Za-zÆØÅæøå.]))?', s)
    return f'{m.group(1).strip()} {m.group(2)}{(m.group(3) or "").upper()}' if m else s


# Profil Optik, maalt 30-09-2026: kaedens ADRESSE er rigtig (den staar ens i finderen,
# paa butikssiden og i JSON-LD'en, og CVR-P-enhederne under Synsam Group Denmark A/S
# staar paa den: 'Profil Optik Herning 12070' paa Bredgade 11, 'Nordborg 12310' paa
# Stationsvej 6, 'Vejle 12215' paa Torvegade 3C, 'Fields København' paa Arne Jacobsens
# Allé 12), men kaedens pin staar 167-289 m vaek - i fem tilfaelde 1-16 m fra en ANDEN
# adresse. Vores raekker staar praecis paa DAR-punktet for kaedens adresse (0 m).
# Koordinaterne er LAEST FRA udvalgsvarer_dk.csv. Uden dem ville refresh_retail melde
# seks koordinat-afvigelser hver uge, og et navneskifte hos kaeden ville give en
# dubletraekke (kaedens pin er over 150 m fra vores raekke).
# OBS: noeglen er kun (maerke, gade). Aabner Profil Optik en butik paa samme gade og
# nummer i en ANDEN by (fx 'Stationsvej 6', 'Bredgade 11'), faar den disse koordinater.
# (Kan flyttes ind i KILDEFEJL-literalen.)
KILDEFEJL.update({
    # Herning: kaedens pin er Bredgade 30H (2 m), 214 m fra Bredgade 11
    ('Profil Optik', 'bredgade 11'): {'lat': 56.136121, 'lon': 8.973872},
    # Fields: kaedens pin er Ørestads Boulevard 94 (16 m), 182 m fra Arne Jacobsens Allé 12
    ('Profil Optik', 'arne jacobsens alle 12'): {'lat': 55.630999, 'lon': 12.575893},
    # Nordborg: kaedens pin er Ridepladsen 1 (4 m), 289 m fra Stationsvej 6
    ('Profil Optik', 'stationsvej 6'): {'lat': 55.056786, 'lon': 9.742359},
    # Rosengårdcentret: kaedens pin ligger 271 m fra centrets adresse Ørbækvej 75
    ('Profil Optik', 'ørbækvej 75'): {'lat': 55.382488, 'lon': 10.428085},
    # Taastrup: kaedens pin er Taastrup Torv 8 (4 m), 210 m vaek. DAR har 62A, 62B og 62C,
    # men ikke 62; CVR-P-enheden 'Profil Optik Taastrup' staar paa 62A, vores raekke paa
    # 62C (5 m fra 62A)
    ('Profil Optik', 'taastrup hovedgade 62'): {'street': 'Taastrup Hovedgade 62C',
                                                'lat': 55.650163, 'lon': 12.301360},
    # Vejle: kaedens pin er Nørregade 5D (1 m), 167 m fra Torvegade 3C
    ('Profil Optik', 'torvegade 3c'): {'lat': 55.708498, 'lon': 9.532938},
})


def profiloptik():
    """Profil Optik. /find-butik er Next.js pages-router, og HELE butikslisten ligger i
    __NEXT_DATA__ under props.pageProps.filteredStores - ét kald, ingen noegle. Felter:
    storeNumber, name, address, zip, city, lat, lng, findable, bookable, slug.
    Kilde: https://www.profiloptik.dk/find-butik. robots.txt forbyder kun /search og
    ?page=/?filter=/?f=-parametre.

    Kontrolleret 30-09-2026: 114 poster = 113 danske + Torshavn. De samme 114 slugs
    staar i sitemap.xml (/optiker/<slug>; de 10 oevrige /optiker-sider er by-sider).
    Mod vores 113 raekker: 107 paa samme punkt (0 m) og 6 med samme navn og adresse,
    men kaedens pin 167-289 m vaek (se KILDEFEJL ovenfor). Derefter 113/113, 0 nye,
    0 mulige lukninger. CVR (branche 477410): 112 af de 113 har en aktiv P-enhed under
    Synsam Group Denmark A/S (CVR 31058724) - 109 med kaedens storeNumber i navnet
    ('Profil Optik Herning 12070') og 3 uden nummer paa samme adresse; Rosengårdcentret
    findes kun som 'Synsam Recycling Store - Rosengårdscenteret' paa Ørbækvej 75. Ti af
    P-enhederne staar paa en anden, aeldre adresse end kaedens (fx Faaborg: Mellemgade 3
    for Torvegade 14), saa CVR-adressen er ikke bedre end kaedens.
    Kaeden skriver selv '115 butikker' paa /lokale-optiker (markedsfoeringstekst).

    FAELDER:
      * 'Profil Optik Torshavn NLA' (Hoyviksvegur 67, 110 Torshavn) er med i listen.
        Kraev 4-cifret postnr og dansk koordinat (_dk_koord).
      * CVR har stadig en aktiv P-enhed 'Profil Optik Aakirkeby 12361' (Eskildsgade 3),
        men den er ikke i finderen eller sitemappet, butikssiden giver 404, og
        adressen drives i dag af Borre & Severin Optik. CVR halter; finderen er aktuel.
      * name har efterstillede mellemrum ('Profil Optik Kolding Storcenter ') - _ren.
      * address er ikke altid en DAR-adresse ('Farum Bytorv 55+57', 'Nørrebrogade
        122-124', 'Ørbækvej 75, Rosengårdcentret', 'Algade 28, st. th') - _optik_gade.
      * city er postdistriktet uden bydel og med mellemrum ('Odense ' for 5220,
        'Randers' for 8900). DAWA saetter det rigtige navn paa nye raekker.
      * Kaedens pin er forkert paa 6 butikker, adressen ikke - rettet i KILDEFEJL.
      * Holstebros to butikker hedder blot 'Profil Optik Nørregade'/'Grønsgade' hos
        kaeden, og 'Profil Optik Ros Torv' hedder hos os '... RO's Torv Roskilde'.
        De tre matches paa afstand (0 m); de oevrige 110 navne er ens.
      * Der er intet aabningsdato-felt; en butik, der endnu ikke er aabnet, kan kun
        kendes paa findable=false (frasorteret). bookable=false har kun Torshavn.
      * 'Profil Optik Sports' er en afdeling i de almindelige butikker, ikke butikker.
    Forventet: 113."""
    d = _next_data(_text('https://www.profiloptik.dk/find-butik', 90))
    L = next((x for x in _find_key(d, 'filteredStores') if isinstance(x, list)), None)
    if not L:
        raise RuntimeError('profiloptik: filteredStores findes ikke i __NEXT_DATA__ paa /find-butik')
    out = []
    for x in L:
        pn = str(x.get('zip') or '').strip()
        lat, lon = _dk_koord(x.get('lat'), x.get('lng'))
        if not re.fullmatch(r'\d{4}', pn) or lat is None or x.get('findable') is False:
            continue
        out.append({'brand': 'Profil Optik', 'name': _ren(x.get('name')),
                    'street': _optik_gade(x.get('address')), 'postnr': pn,
                    'by': _ren(x.get('city')), 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    if not 90 <= len(out) <= 140:
        raise RuntimeError(f'profiloptik: {len(out)} butikker (forventet 90-140) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Nyt_Syn (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# Kraever _optik_gade() fra Profil Optik-blokken.
# Nyt Syn Roskilde, maalt 30-09-2026: kaedens pin er Algade 42 (3 m), 433 m fra
# butikkens adresse Stændertorvet 6 (ogsaa CVR: SØREN FRID OPTIQUE ApS, P-enhed paa
# Stændertorvet 6); vores raekke staar paa DAR-punktet (0 m, LAEST FRA CSV'EN).
# Kaedens navn ('Nyt Syn Roskilde - Søren Frid Optique') er ikke vores, saa uden
# rettelsen ville refresh_retail melde en NY BUTIK + en MULIG LUKNING og skrive
# butikken ind to gange (simuleret 30-09-2026: 2 nye af 59 slipper under spaerren).
# (Kan flyttes ind i KILDEFEJL-literalen.)
KILDEFEJL.update({
    ('Nyt Syn', 'stændertorvet 6'): {'lat': 55.641012, 'lon': 12.080954},
})


def nytsyn():
    """Nyt Syn. Butiksfinderen (AngularJS-komponenten <store-finder> paa /optiker)
    henter hele listen fra kaedens eget API - stien staar i /bundles/scripts.js
    (storeFinderService.getStores). Ét kald, JSON, ingen noegle:
        https://www.nytsyn.dk/api/store/getstores?countryCode=DK
    robots.txt forbyder kun /episerver/ og '/TODO SEARCH PAGE/'.

    Kontrolleret 30-09-2026: 63 poster -> 60 butikker. 58 af vores 59 raekker paa samme
    punkt (0 m); Roskilde har kaedens pin 433 m vaek (KILDEFEJL ovenfor). Den 60.
    MANGLEDE hos os: Nyt Syn Brande, Torvet 2 (DAR: Torvet 2A-2D; pinnen staar paa 2C),
    7330 Brande. Den er ikke ny (Id 11135), men butiksoversigten linker 'Nyt Syn
    Brande' til Bramming-siden. Butikssiden har aabningstider, syv medarbejdere og CVR
    44648962 (Nyt Syn 7330 Brande ApS; P-enheden 'Nyt Syn Brande' paa Torvet 2A er
    aktiv siden 01-03-2024). countryCode=FO giver Torshavn, GL giver Sisimiut og
    Aasiaat; de kommer ikke med i DK-kaldet. Kaeden skriver selv 'mere end 60
    butikker' (60 danske + 3 i FO/GL).
    CVR (branche 477410) har 42 aktive P-enheder, hvor P-enheden eller ejerselskabet
    hedder 'Nyt Syn ...'. De fire adresser, API'et ikke har, er hovedkontoret
    (Skæringvej 98, Lystrup), Bogense (lukket), Langeskov Centret (lagt sammen med
    Kerteminde; Langeskov Handels side for Nyt Syn viser i dag butikken paa Langegade
    29 i Kerteminde) og Brandts Passage i Odense (butikssiden giver 404; ejerselskabet
    Nyt Syn Odense ApS driver i dag Folkebo). API'et er altsaa mere aktuelt end CVR.

    FAELDER:
      * Svaret har to GRUPPESIDER ('Randers butikkerne', 'Aarhus butikkerne') og en
        LUKKET butik ('Nyt Syn Bogense' - siden siger 'Nyt Syn Bogense er lukket').
        Alle tre har tomt Id og Position 0,0. Kraev Id og dansk koordinat.
      * Groenlands postnumre er 4-cifrede (3911 Sisimiut, 3950 Aasiaat i GL-kaldet),
        saa det er koordinattjekket (_dk_koord), ikke postnummeret, der holder dem ude.
      * CanReserveInStore er False paa fem AABNE butikker (Optikkens Hus, Holms
        Optik, Søborg, Slagelse, Brovst) - feltet siger intet om aaben/lukket.
      * De haandskrevne lister paa /optiker og /om-nyt-syn/butiksoversigt er
        foraeldede: de linker til Jyderup, Middelfart og Skagen (404) og til Bogense
        (lukket), og 'Nyt Syn Brande' peger paa Bramming-siden. Brug kun API'et.
      * StreetName har linjeskift og ekstra linjer ('Adelgade 25G\\nStore Torv\\n',
        'Skelagervej 7. st. 6') - _optik_gade. City kan have punktum ('København K.')
        og efterstillet mellemrum ('Vejle ').
      * Title er HTML-kodet ('Jesper&#39;s Optik') og ofte forretningens eget navn
        uden by ('Nyt Syn Theilgaard Optik' i Esbjerg, 'Nyt Syn Folkebo' i Odense M).
        Vores raekker har butiksoversigtens linktekster ('Nyt Syn Esbjerg'), og 16 af
        59 navne afviger - de matches paa afstand (alle 0 m).
      * Der er intet aabningsdato-felt; en butik, der endnu ikke er aabnet, kan ikke
        kendes i svaret.
    Forventet: 60."""
    L = _json('https://www.nytsyn.dk/api/store/getstores?countryCode=DK', 60)
    if not isinstance(L, list):
        raise RuntimeError(f'nytsyn: uventet svar fra /api/store/getstores: {str(L)[:200]}')
    out = []
    for x in L:
        c, p = x.get('Content') or {}, x.get('Position') or {}
        pn = str(c.get('Zip') or '').strip()
        lat, lon = _dk_koord(p.get('Lat'), p.get('Lng'))
        if (not str(x.get('Id') or '').strip() or lat is None
                or not re.fullmatch(r'\d{4}', pn) or (c.get('Country') or 'DK') != 'DK'):
            continue
        out.append({'brand': 'Nyt Syn', 'name': _ren(c.get('Title')),
                    'street': _optik_gade(c.get('StreetName')), 'postnr': pn,
                    'by': _ren(c.get('City')).rstrip('.').strip(), 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    if not 45 <= len(out) <= 80:
        raise RuntimeError(f'nytsyn: {len(out)} butikker (forventet 45-80) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Fluegger (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# ---------------------------------------------------------------- Nuxt 2-hjaelpere
_JS_TAL = re.compile(r'-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')
_JS_NAVN = re.compile(r'[A-Za-z_$][\w$]*')


def _js_vaerdi(s, i, var):
    """Parse ÉN JS-literal fra s[i] -> (vaerdi, position efter den).

    Nuxt 2 skriver sin tilstand med devalue: noegler staar uden anfoerselstegn, og
    gentagne vaerdier er erstattet af parameternavne (a, b, aj, a$ ...). Navnene slaas
    op i var = {parameternavn: argument}. Kun det devalue faktisk udsender er med:
    strenge, tal, true/false/null, void 0, Array(n), objekter og lister."""
    while s[i] in ' \t\r\n':
        i += 1
    c = s[i]
    if c == '"':
        j = i + 1
        while s[j] != '"':
            j += 2 if s[j] == '\\' else 1
        return json.loads(s[i:j + 1]), j + 1
    if c in '{[':
        slut, ud, i = ('}' if c == '{' else ']'), ({} if c == '{' else []), i + 1
        while True:
            while s[i] in ' ,\t\r\n':
                i += 1
            if s[i] == slut:
                return ud, i + 1
            if c == '[':
                v, i = _js_vaerdi(s, i, var)
                ud.append(v)
                continue
            if s[i] == '"':
                k, i = _js_vaerdi(s, i, var)
            else:
                m = _JS_NAVN.match(s, i) or _JS_TAL.match(s, i)
                if not m:
                    raise ValueError(f'uventet noegle i Nuxt-data ved position {i}')
                k, i = m.group(0), m.end()
            ud[k], i = _js_vaerdi(s, s.index(':', i) + 1, var)
    m = _JS_TAL.match(s, i) if (c.isdigit() or c in '-.') else None
    if m:
        t = m.group(0)
        return (float(t) if re.search(r'[.eE]', t) else int(t)), m.end()
    m = _JS_NAVN.match(s, i)
    if not m:
        raise ValueError(f'uventet tegn {c!r} i Nuxt-data ved position {i}')
    w, i = m.group(0), m.end()
    if w in ('true', 'false', 'null'):
        return {'true': True, 'false': False, 'null': None}[w], i
    if w == 'void':                                  # void 0 = undefined
        return None, re.compile(r'\s*0').match(s, i).end()
    if w == 'Array':                                 # Array(3) = 3 tomme pladser
        m = re.compile(r'\((\d+)\)').match(s, i)
        return [None] * int(m.group(1)), m.end()
    return var.get(w), i


def _js_hop(s, i):
    """Spring ét JS-udtryk over -> positionen for det ',' eller ')' der afslutter det.
    Til de argumenter _js_vaerdi ikke kender (new Date(...), Object.create(null) ...);
    de bruges ikke af butikslisten, men maa ikke vaelte hele henteren."""
    d = 0
    while True:
        c = s[i]
        if c == '"':
            i += 1
            while s[i] != '"':
                i += 2 if s[i] == '\\' else 1
        elif c in '([{':
            d += 1
        elif c in ')]}':
            if d == 0:
                return i
            d -= 1
        elif c == ',' and d == 0:
            return i
        i += 1


def _nuxt2(h):
    """Nuxt 2: window.__NUXT__=(function(a,b,...){return {...}}(v1,v2,...)).
    -> (var, krop): var = {parameternavn: vaerdi}, krop = funktionskroppens tekst, som
    _js_vaerdi(krop, i, var) kan laese fra. (Nuxt 3 og Next.js har _next_data/_flight.)"""
    m = re.search(r'window\.__NUXT__\s*=\s*\(function\(([^)]*)\)\s*\{', h)
    if not m:
        raise ValueError('window.__NUXT__ (Nuxt 2) ikke fundet')
    start = m.end() - 1
    krop = _balanced(h, start)
    i = start + len(krop)
    if h[i] != '(':
        raise ValueError('uventet form paa window.__NUXT__')
    args, i = [], i + 1
    while True:
        while h[i] in ' \t\r\n':
            i += 1
        if h[i] == ')':
            break
        try:
            v, j = _js_vaerdi(h, i, {})
            while h[j] in ' \t\r\n':
                j += 1
            if h[j] not in ',)':
                raise ValueError
        except (ValueError, AttributeError, IndexError):
            v, j = None, _js_hop(h, i)
        args.append(v)
        i = j + 1 if h[j] == ',' else j
    return dict(zip([p.strip() for p in m.group(1).split(',')], args)), krop


def _gade_ren(s):
    """Kildens gadefelt -> 'vej husnr'. Klipper centernavn, etage, bydel og parentes
    fra, og skriver husbogstavet sammen med nummeret. Maalte eksempler:
      'Gudenåcentret,Gl.Stationsvej 5' -> 'Gl.Stationsvej 5'
      'Prøvestenscenteret, Birkedalsvej 12' -> 'Birkedalsvej 12'
      'Kalvøvej 3, stuen' / 'Hedegårdsvej 1,  Durup' -> 'Kalvøvej 3' / 'Hedegårdsvej 1'
      'Farum Hovedgade 83 st. th.' / 'Dronning Dagmars Vej 208 ST' -> uden etagen
      'Kindhestegade 6B (Dania)' -> 'Kindhestegade 6B'
      'hjørringvej 163 a' -> 'Hjørringvej 163A'
    Intervaller ('Roskildevej 254-258') bevares; dem klarer dawa.split_street."""
    s = ' '.join(re.sub(r'\([^)]*\)', ' ', _ren(s)).split())
    led = [p.strip() for p in s.split(',') if p.strip()]
    s = next((p for p in led if re.search(r'[^\W\d_]{2,}.*\d', p)), led[0] if led else '')
    s = re.sub(r'\s+(?:st|stuen|kl|kld|kælder)\.?(?:\s+(?:th|tv|mf)\.?)?$', '', s, flags=re.I)
    s = re.sub(r'(\d)\s+([A-Za-zÆØÅæøå])$', lambda m: m.group(1) + m.group(2).upper(), s)
    return s[:1].upper() + s[1:]


FLUEGGER_URL = 'https://www.flugger.dk/kontakt/butikker/?page=40'


def fluegger():
    """Flügger farver fra kaedens EGEN butiksliste: www.flugger.dk/kontakt/butikker/.

    Siden er Next.js (app-router) og server-renderer listen i RSC-payloaden
    (self.__next_f, laeses med _flight) som "initialStores": id, name, openingHours,
    address.streetAddress/postalCode/city/country/latitude/longitude. Den viser 8
    butikker pr. side, men ?page=N giver ALLE butikker til og med side N. page=40 giver
    plads til 320; initialHasNextPage skal vaere false, ellers er listen afkortet, og
    henteren fejler hoejt. Indtil oktober 2026 var siden Nuxt 2 (window.__NUXT__, med
    hasMoreResults); omlaegningen fik henteren til at fejle i proevekoerslen 20-10-2026,
    og de samme felter laa nu i "initialStores".

    Kontrolleret 30-09-2026: 102 poster, alle 'Denmark'. 101 er aabne og ligger alle
    0 m fra vores 101 raekker (vores pins ER kaedens). Den 102. er Strandvejen 6,
    Koebenhavn OE: uden aabningstider, koordinat, e-mail og telefon. Kaedens egen nyhed
    ('Flügger rykker ind paa Oesterbro med to nye butikker') siger at den aabner
    'senere paa efteraaret'; Jagtvej 219 aabnede 1. september. Raekken blev fjernet fra
    kortet 30-09-2026 (commit a5dd937) og holdes ude her.

    robots.txt: www.flugger.dk har 'User-agent: * / Allow: /'. api.flugger.dk har
    ingen robots.txt (404), men kaldes ikke direkte: POST /stores/b2c svarede 400 uden
    de headere sidens JavaScript saetter (X-Forwarded-Host, X-Catalog-Id), og dem
    efterligner vi ikke. Den server-renderede side er et almindeligt GET.

    FAELDER:
      * Tjek/eTilbudsavis er FORAELDET for Fluegger (lukkede butikker og malerfirmaer
        der ikke laengere er Fluegger) - brug ikke _tjek her.
      * En butik der endnu ikke er aabnet staar paa listen UDEN aabningstider: i Nuxt
        2-udgaven var openFrom null, i Next.js-udgaven er openFrom og openTo "" alle dage,
        isOpen er true (siger intet) og koordinaten 0. Den frasorteres; naar kaeden
        laegger tider ind, kommer den selv med. Kun Strandvejen 6 manglede tider
        30-09-2026 og 20-10-2026.
      * streetAddress er raa tekst: 'Gudenåcentret,Gl.Stationsvej 5', 'Kalvøvej 3,
        stuen', 'Farum Hovedgade 83 st. th.', 'Hedegårdsvej 1,  Durup', 'hjørringvej
        163 a' - se _gade_ren. Kaeden skriver 'Gl. Kongevej 137' og 'Rønnedevej 6 A',
        hvor DAR har Gammel Kongevej 137B og 6A; DAR-normaliseringen retter det.
      * To af kaedens husnumre FINDES IKKE i DAR (slaaet op 30-09-2026): Koege
        'Københavnsvej 155' (vores 151, 40 m fra pinden) og Roedovre 'Erhvervsvej 25'
        (vores 23, 42 m). Vores raekker er rigtige; kaedens pin er den samme.
      * postnr/by er kaedens: 'Esbjerg' 6700 (DAR: 6715 Esbjerg N), 'Fakse' (Faxe),
        'Odense Sø', 'Aalborg Sv'.
      * Navne: 'Flügger farver <kaedens navn>'. Kaeden bruger bynavnet, saa to butikker
        i samme by (Fredericia, Koege, Roedovre, Silkeborg, Skive, Kbh. OE) faar
        ', <vej>' efter, og ', <vej nr>' naar de ogsaa deler vej (Frederiksberg C,
        Gl. Kongevej 137 og 148) - som i CSV'en.
      * Roedovre, Islevdalvej 122 (hverdage 06-16, lukket i weekenden) er kaedens nye
        butik 'maalrettet professionelle malere' (tidl. PP Professional Paint). Den staar
        paa kaedens B2C-liste og paa kortet og er ikke en fejl.
      * Kaedens 'Fakta om Flügger' siger 115 forretninger i Danmark; siden er fra
        omkring 2015 (naevner 125-aars jubilaeet og Kina). Butikslisten er sandheden.
    20-10-2026 (Next.js-udgaven): 101 poster, 100 med aabningstider; Strandvejen 6 er
    stadig uden tider og koordinat.
    Forventet: 100 (101 poster minus Strandvejen 6, til den aabner)."""
    raw = _flight(_text(FLUEGGER_URL, 120))
    if '"initialStores"' not in raw:
        raise RuntimeError('fluegger: "initialStores" findes ikke i RSC-payloaden - siden er lagt om')
    L = _json_after(raw, 'initialStores', '[')
    m = re.search(r'"initialHasNextPage"\s*:\s*(\w+)', raw)
    if not m or m.group(1) != 'false':
        raise RuntimeError(f'fluegger: initialHasNextPage={m.group(1) if m else None} - listen er afkortet '
                           f'ved {len(L)} butikker; haev page= i FLUEGGER_URL')
    out = []
    for x in L:
        a = x.get('address') or {}
        if (a.get('country') or 'Denmark').strip().lower() not in ('denmark', 'danmark', 'dk'):
            continue
        pn = str(a.get('postalCode') or '').strip()
        if not re.fullmatch(r'\d{4}', pn):
            continue
        dage = ((x.get('openingHours') or {}).get('weekdays') or {}).values()
        if not any((d or {}).get('openFrom') for d in dage):
            continue                    # ingen aabningstider = ikke aabnet endnu
        la, lo = _dk_koord(a.get('latitude'), a.get('longitude'))
        out.append({'brand': 'Flügger', 'name': _ren(x.get('name')),
                    'street': _gade_ren(a.get('streetAddress')), 'postnr': pn,
                    'by': _ren(a.get('city')), 'lat': la, 'lon': lo})
    vej = lambda r: re.sub(r'\s+\d.*$', '', r['street'])
    n_navn, n_vej = {}, {}
    for r in out:
        n_navn[r['name']] = n_navn.get(r['name'], 0) + 1
        n_vej[(r['name'], vej(r))] = n_vej.get((r['name'], vej(r)), 0) + 1
    for r in out:
        kerne = r['name']
        if n_navn[kerne] > 1:
            kerne += ', ' + (r['street'] if n_vej[(r['name'], vej(r))] > 1 else vej(r))
        r['name'] = 'Flügger farver ' + kerne
    if not 80 <= len(out) <= 130:
        raise RuntimeError(f'fluegger: {len(out)} butikker (forventet 80-130) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return _ret_kildefejl(out)


# ---- Fri_BikeShop (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# Lukning MED kendt genaabning i extraInfo: 'ferielukket', 'FERIE UGE 42', 'Juleferie lukket', 'Åbner
# igen d. 2/1-2026', 'Vi er tilbage igen i uge 43', 'lukket mellem jul og nytår'. Bevidst IKKE
# 'lukket' alene og IKKE 'midlertidigt lukket' (Skagen og Kbh. OE har staaet saadan): en
# aabent-endt eller varig lukning skal meldes som MULIG LUKNING og ses af et menneske.
_FB_FERIE = re.compile(r'(?i)ferie|\b(?:åbner|åben|åbent|aabner|aaben|tilbage)\s+igen\b|\bgen(?:å|aa)bn|\bjul(?:en)?\b|nyt(?:å|aa)r')


def fribikeshop():
    """Fri BikeShop fra kaedens EGEN butiksliste: www.fribikeshop.dk/butikker/.

    Siden (Umbraco + Vue) har hele listen i sin indlejrede JSON under "stores" - to
    gange: foerst den fulde liste (guid, isDeleted, information.name/address/
    cvrNumber, openingHours, settings), senere en kort (name, address, link) som ogsaa
    staar paa forsiden. Vi bruger den fulde, fordi den har isDeleted.
    address: address/zipCode/city/latitude/longitude/region.

    Kontrolleret 30-09-2026: 97 butikker, ingen isDeleted, begge lister ens (samme 97
    guid, navne og adresser). Alle 97 ligger 0 m fra vores 97 raekker og har samme
    navn (vores pins ER kaedens). Kaeden siger selv 'tæt på 100 butikker' og 'over 90
    butikker'. Tjek er ikke brugt: kaedens egen liste er tilgaengelig.

    robots.txt (www.fribikeshop.dk) forbyder /umbraco, /sog, /soeg, /search, kurv/
    checkout m.m. og URL'er med ?f_/?s_ - /butikker/ er tilladt.

    FAELDER:
      * Sitemappet har 5 butikssider UDEN for listen, og de er IKKE butikker: Aabenraa
        (udtraadt af kaeden 30/9-2024), Mejdal (udtraadt 22/8-2025) og Bjerringbro
        (lukket 31/1-2023) staar som lukke-sider; Lynge er en foraeldreloes side (sidst
        rettet 5/5-2025, intet butiksobjekt); skagen/shop-in-shop er en varekategori.
        Brug derfor listen, ikke sitemappet.
      * /butikker/koebenhavn/amager (listens link) viderestilles til .../amagerbro/.
      * address er raa tekst: 'Prøvestenscenteret, Birkedalsvej 12', 'Dronning Dagmars
        Vej 208 ST', 'Kindhestegade 6B (Dania)', 'Tårnvej 229, 231', 'Ove Jensens Allé
        19 C' - se _gade_ren. Intervaller ('Roskildevej 254-258') bevares.
      * Frederiksberg: kaeden skriver 'Peter Bangs Vej 38', som IKKE findes i DAR
        (slaaet op 30-09-2026); vores 'Peter Bangs Vej 36' findes, 41 m fra pinden,
        og kaedens pin er identisk med vores. CVR har butikkens P-enhed (Fri Bikeshop
        Frederiksberg ApS) paa hjoernet, H.V. Nyholms Vej 2, som ogsaa er DAR-adressen
        naermest pinden (13 m).
      * city kan have efterstillet mellemrum ('Frederikssund ').
      * 'Aarhus, Frederiks Allé elcykler' (nr. 160) er en SELVSTAENDIG elcykelbutik
        over for 'Aarhus, Frederiks Allé' (nr. 139) - ikke en dublet.
      * information indeholder ejerens navn; det bruges ikke.
      * Listen har intet 'aabner snart'-felt. En butik uden aabningstider paa nogen
        ugedag frasorteres derfor som ikke aabnet endnu - samme regel som fluegger().
        30-09-2026 havde alle 97 tider, saa reglen fjerner ingen i dag.
      * Ugedagsfelterne er IKKE de faste tider, men de naeste 7 dage fra i dag med
        lukkedage lagt ovenpaa (specialOpeningHours, type 2, open=null; datoer i
        fortiden fjernes fra listen). En hel uges ferielukning giver derfor 7 x null,
        selv om butikken staar paa listen: Randers C og Faaborg (ferie uge 42) blev
        meldt som 'MULIG LUKNING' 12-10-2026. I julen 2025 (Wayback 28-12-2025) havde
        fire butikker 7 x null; kun Roenne havde lukkedage i specialOpeningHours -
        Ikast og Noerresundby havde blot ferieteksten i extraInfo, Maribo intet.
        En butik uden tider frasorteres derfor kun, naar den hverken har en lukkedag i
        specialOpeningHours eller en ferie-/genaabningstekst i extraInfo (_FB_FERIE).
        'lukket' og 'midlertidigt lukket' alene taeller ikke: de skal meldes. Maribo
        (7 x null, ingen tekst, ingen lukkedage) ville stadig blive meldt.
      * Skagen: butikken er FLYTTET fra Fiskergangen 10 til Vestre Strandvej 4B (kaedens egen
        side 20-10-2026: 'senest omkring 20 aar paa Fiskergangen 10. I dag finder du os paa
        Vestre Strandvej 4B'; Skagennyt 16-12-2025 og 14-07-2026). En KILDEFEJL-post fra
        30-09-2026 flyttede den fejlagtigt tilbage til Fiskergangen; den er fjernet 20-10-2026.
        Lære: refresh_retail melder nu en KILDEFEJL-post, som ingen kildepost rammer
        (KILDEFEJL UBRUGT), saa en foraeldet rettelse ses ugen efter, at kilden skriver om.
      * CVR 30-09-2026: 89 af 97 har en aktiv P-enhed fra butikkens eget CVR-nr. inden
        for 150 m. De otte andre er ejerens bopael (Ringsted, Soeborg, Frederikshavn/
        Skagen: Kavallerivej 5 er et parcelhus), foraeldede CVR-adresser (Grenaa
        Noerregade 2, Viborg H.C. Andersens Vej 2; kaedens side, OSM og nettet siger
        Markedsgade 51 og Jegstrupvej 17), Randers C uden egen P-enhed, og Roedovre
        Roskildevej, hvis P-enhed paa nr. 254 ikke kunne slaas op i DAR. CVR halter:
        Mejdals P-enhed hedder stadig 'Fri Bikeshop Holstebro Aps Mejdal', selv om
        butikken udtraadte 22-8-2025.
    Forventet: 97."""
    h = _text('https://www.fribikeshop.dk/butikker/', 90)
    L = None
    for m in re.finditer(r'"stores"\s*:\s*\[', h):
        try:
            c = json.loads(_balanced(h, h.index('[', m.start()), '[', ']'))
        except ValueError:
            continue
        if c and isinstance(c[0], dict) and 'information' in c[0]:
            L = c
            break
    if L is None:
        raise RuntimeError('fribikeshop: "stores" med information findes ikke paa /butikker/')
    out = []
    for x in L:
        if x.get('isDeleted'):
            continue
        inf = x.get('information') or {}
        a = inf.get('address') or {}
        pn = str(a.get('zipCode') or '').strip()
        if not re.fullmatch(r'\d{4}', pn):
            continue
        oh = x.get('openingHours') or {}
        if not any(oh.get(d + 'Open') for d in ('monday', 'tuesday', 'wednesday', 'thursday',
                                                  'friday', 'saturday', 'sunday')):
            # 7 x null er ogsaa en hel uges ferielukning (se FAELDER). Kun en butik uden
            # lukkedage og uden ferietekst er 'ikke aabnet endnu'.
            lukkedag = any(not sp.get('open') for sp in (oh.get('specialOpeningHours') or []))
            if not (lukkedag or _FB_FERIE.search(_ren(re.sub(r'<[^>]+>', ' ', oh.get('extraInfo') or '')))):
                continue                # ingen aabningstider = ikke aabnet endnu
        navn = _ren(inf.get('name'))
        if not navn.lower().startswith('fri bikeshop'):
            navn = ('Fri BikeShop ' + navn).strip()
        la, lo = _dk_koord(a.get('latitude'), a.get('longitude'))
        out.append({'brand': 'Fri BikeShop', 'name': navn,
                    'street': _gade_ren(a.get('address')), 'postnr': pn,
                    'by': _ren(a.get('city')), 'lat': la, 'lon': lo})
    if not 70 <= len(out) <= 130:
        raise RuntimeError(f'fribikeshop: {len(out)} butikker (forventet 70-130) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return _ret_kildefejl(_uniq(out))


# ---- Maxi_Zoo (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# ---------------------------------------------------------------- Maxi Zoo
# Tilfoejet 30-09-2026. refresh_retail.py: EJER['maxizoo'] = ['Maxi Zoo'] og 'maxizoo' i
# KAEDER; KATEGORI['Maxi Zoo'] = 'udvalgsvarer'. _maxizoo_gade_nr, _dato_i og _IKKE_BUTIK bruges
# ogsaa af skoringen().
_BOGSTAV = 'A-Za-zÆØÅæøå'
# Poster i en kaedes butiksliste, som ikke er butikker. Ingen af de to kilder har dem
# 30-09-2026 - vagten er til den dag kaeden laegger webshoppen eller lageret ind.
_IKKE_BUTIK = re.compile(r'(?i)\b(web-?shop|lager|centrallager|hovedkontor|kontor|administration)\b')


def _maxizoo_gade_nr(s):
    """Gade + husnummer ud af en adresselinje med centernavn, etage og intervaller.

    Kaedernes adressefelt er ikke en DAR-betegnelse: 'Spinderiet, Valby Torvegade 13',
    'Silkeborgvej (hjørnearkaden) 39', 'Amagerbrogade 34, st.th.', 'Stürups Plads
    1/Stengade', 'Kinavej 8 A+B', 'Langebro 40 B'. dawa.split_street klarer komma-led
    og etager, men ikke en parentes midt i vejnavnet, '/' eller 'A+B' - saa falder
    normaliseringen tavst tilbage til reverse-adressen, og kildens husnummer gaar tabt.
    -> 'Valby Torvegade 13', 'Silkeborgvej 39', 'Amagerbrogade 34', 'Stürups Plads 1',
       'Kinavej 8A', 'Langebro 40B'. Et led uden husnummer ('Kolding Storcenter')
    returneres som det er."""
    s = re.sub(r'\([^)]*\)', ' ', _ren(s))
    led = [' '.join(p.split()) for p in re.split(r'[,/]', s)]
    led = [p for p in led if p]
    # foerste led med et ord paa mindst to bogstaver efterfulgt af et husnummer;
    # etage-led ('st.th.', '1. 44', 'st.1') og centernavne uden tal springes over
    med_nr = [p for p in led if re.search(r'[%s]{2}.*\s\d' % _BOGSTAV, p)
              and not re.match(r'(?i)(st|stuen|kl|kld)\b', p)]
    g = (med_nr or led or [''])[0]
    g = re.sub(r'(\d)\s*-\s*(\d)', r'\1-\2', g)                            # '251 - 261'
    g = re.sub(r'(\d)\s+([%s])(?=$|[\s+-])' % _BOGSTAV, r'\1\2', g)        # '40 B' -> '40B'
    g = re.sub(r'(\d[%s]?)\+[%s]$' % (_BOGSTAV, _BOGSTAV), r'\1', g)      # '8A+B' -> '8A'
    return g


def _dato_i(tekst, idag):
    """'Åbner 2/10' / 'Lukker 31.12.26' -> datetime.date eller None. Uden aarstal
    vaelges den dato der ligger NAERMEST idag, hoejst et halvt aar frem eller
    tilbage: 'Åbner 5/1' set i december er januar naeste aar, og 'Åbner 2/10' set i
    januar er oktober i FJOR.

    FAELDE (fundet i review 30-09-2026): foerste udgave rykkede kun datoer, der laa
    over et halvt aar TILBAGE. Glemmer kaeden at fjerne '(Åbner 2/10)' efter
    aabningen, blev datoen fra 1. januar til 2/10 i det nye aar - butikken forsvandt
    fra listen og blev meldt som mulig lukning hver uge til oktober. Tilsvarende
    blev '(Lukker 31/12)' set i januar til 31/12 i det nye aar, og en lukket butik
    blev staaende. Et aarstal kan kun staa efter '/' eller '.' - '2/10-12/10' er et
    interval, ikke aar 2012."""
    import datetime as _dt
    m = re.search(r'(\d{1,2})\s*[/.]\s*(\d{1,2})(?:\s*[/.]\s*(\d{2,4}))?', tekst)
    if not m:
        return None
    dag, md = int(m.group(1)), int(m.group(2))
    try:
        if m.group(3):
            aar = int(m.group(3))
            return _dt.date(aar + 2000 if aar < 100 else aar, md, dag)
        d = _dt.date(idag.year, md, dag)
        if (idag - d).days > 183:
            d = _dt.date(idag.year + 1, md, dag)
        elif (d - idag).days > 183:
            d = _dt.date(idag.year - 1, md, dag)
    except ValueError:
        return None
    return d


def maxizoo():
    """Maxi Zoo (Fressnapf-koncernen). maxizoo.dk er en Shopify-butik; butiksfinderen
    paa /pages/butikker er en Stockist.co-widget (data-stockist-widget-tag
    "map_pqkjnry3" 30-09-2026), og widget.min.js henter HELE listen i ét kald:
        https://stockist.co/api/v1/<tag>/locations/all
    Kaeden vedligeholder selv listen i Stockist; hver post linker til kaedens egen
    butiksside (custom field 'Se butik' -> /pages/butikker/<slug>). Tagget laeses fra
    siden ved hver koersel: skifter kaeden kort, ville det gamle tag blive ved med at
    svare - med en foraeldet liste og uden fejl.
    robots.txt (30-09-2026): stockist.co har 'User-agent: * / Disallow:' (alt
    tilladt, kun ia_archiver er udelukket); maxizoo.dk forbyder kun Shopifys
    standardstier (cart, checkout, account, policies m.fl.). Ingen af dem naevner
    ClaudeBot.

    Efterproevet 30-09-2026: 88 poster = 86 butikker + 2 skabelonposter. De 86 er
    praecis de 86 butikssider i kaedens sitemap_metaobject_pages_1.xml (samme slugs),
    og de 85 aabne genfindes alle inden for 150 m af vores 85 raekker, alle under
    1 m og med samme navn. Kaeden skriver selv 'mere end 80 fysiske butikker'
    (/pages/about-us).
    Uafhaengigt (review 30-09-2026): CVR 10117224 (Maxi Zoo Denmark A/S) har 89
    aktive P-enheder = de 86 butikker (85 inden for 150 m; Kolding N's P-enhed staar
    paa Vejlevej 255A, 273 m fra pinnen) + administrationen i Ballerup + en dublet for
    Fields + 'Maxi Zoo Nykøbing Falster XXL', Eggertsvej 28 (start 1/9-2026). Den er
    ikke aabnet: kaedens side for Nykøbing F viser Guldborgsundcentret 40 med denne
    uges aabningstider, og hverken Stockist, sitemappet eller OSM har den. Ingen
    butiks-P-enhed er ophoert siden 2024 (kun filialkontoret Sletvej 2E, 30/4-2026).
    OSM har 70 Maxi Zoo-noder, alle inden for 326 m af en butik i listen.

    FAELDER:
      * To skabelonposter fra Stockist: navn 'Name', adresse 'Address Line 1',
        postnr 'Postal Code' og koordinat i Tjekkiet (49.70, 13.26). Kraev at navnet
        begynder med 'Maxi Zoo' OG en dansk koordinat.
      * Kommende butikker staar med aabningsdatoen i navnet: 'Maxi Zoo Fields
        (Åbner 2/10)' (Arne Jacobsens Allé 12; butikssiden viser lukket til fredag
        2/10-2026). De udelades til datoen; derefter tages de med, og parentesen
        fjernes fra navnet, hvis kaeden ikke selv har gjort det. En parentes uden
        dato ('Åbner snart') udelades, til kaeden retter navnet. 'Lukker <dato>'
        behandles spejlvendt. Datoen uden aarstal tolkes som den naermeste (se
        _dato_i): staar '(Åbner 2/10)' der stadig i januar, er Fields fortsat med.
        Staar den der endnu i april, ligger naeste 2/10 naermest, og butikken
        falder ud som mulig lukning - det kan ikke afgoeres uden aarstal.
      * Shopifys butiksvaelger (store-selector, click & collect) paa hver side har
        kun 84: Helsingør mangler (butikken har almindelige aabningstider) og Fields
        er ikke kommet med. Kontaktformularens butiksliste har 79. Ingen af dem er
        butiksregistret - brug Stockist.
      * postal_code og city er BYTTET om paa to poster (Frederiksberg Domus Vista:
        'Frederiksberg' / '2000', Rødovre Centrum: 'Rødovre' / '2610'). Postnummeret
        er det 4-cifrede tal i et af de to felter, byen det andet felt.
      * city er fritekst: 'Herlev BIG' (butiksnavnet), 'København Ø.' (punktum),
        'Århus C'/'Århus N' (DAR: Aarhus), 'Tåstrup' (DAR: Taastrup). Rettes ved
        DAWA-normaliseringen.
      * address_line_1 har centernavne i PARENTES midt i gaden ('Silkeborgvej
        (hjørnearkaden) 39', 'Frejasvej (Holbæk megacenter) 26') og foran et komma
        ('Vestamagercentret, Ugandavej 111') - se _maxizoo_gade_nr.
      * Widget-konfigurationen (api/v1/<tag>/widget.js) har max_results=100. Kommer
        svaret op paa 100, kan listen vaere klippet - saa fejler henteren hellere end
        at melde falske lukninger.
      * description er intern driftsinfo ('Hundevask ude af drift') - bruges ikke.
    Forventet: 85 (86 fra 2/10-2026, naar Fields har aabnet)."""
    import datetime as _dt
    idag = _dt.date.today()
    h = _text('https://www.maxizoo.dk/pages/butikker', 60)
    m = re.search(r'data-stockist-widget-tag="([A-Za-z0-9_]+)"', h)
    if not m:
        raise RuntimeError('Maxi Zoo: Stockist-widgetten findes ikke laengere paa /pages/butikker')
    d = _json(f'https://stockist.co/api/v1/{m.group(1)}/locations/all', 60)
    if not isinstance(d, list):
        raise RuntimeError(f'Maxi Zoo: uventet svar fra Stockist: {str(d)[:200]}')
    if len(d) >= 100:
        raise RuntimeError(f'Maxi Zoo: Stockist gav {len(d)} poster; widgetten har '
                           f'max_results=100 - kontrollér at listen ikke er klippet')
    out = []
    for x in d:
        navn = _ren(x.get('name'))
        if not navn.lower().startswith('maxi zoo') or _IKKE_BUTIK.search(navn):
            continue
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if lat is None:
            continue
        m = re.search(r'\s*\(([^)]*)\)\s*$', navn)
        if m and re.search(r'(?i)åbn|kommer|snart', m.group(1)):
            dato = _dato_i(m.group(1), idag)
            if dato is None or dato > idag:
                continue                      # ikke aabnet endnu
            navn = navn[:m.start()].strip()
        elif m and re.search(r'(?i)lukke', m.group(1)):
            dato = _dato_i(m.group(1), idag)
            if dato is None or dato <= idag:
                continue                      # 'Lukket', eller lukkedatoen er naaet
            navn = navn[:m.start()].strip()
        pn, by = str(x.get('postal_code') or '').strip(), _ren(x.get('city'))
        if not re.fullmatch(r'\d{4}', pn) and re.fullmatch(r'\d{4}', by):
            pn, by = by, pn                   # byttet om i kilden
        if not re.fullmatch(r'\d{4}', pn):
            continue
        out.append({'brand': 'Maxi Zoo', 'name': navn,
                    'street': _maxizoo_gade_nr(x.get('address_line_1')),
                    'postnr': pn, 'by': by.rstrip('.'), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_uniq(out))


# ---- Skoringen (etape 2, 30-09-2026: bygget af en efterforsker, genkoert og godkendt af en skeptiker)
# ---------------------------------------------------------------- Skoringen
# Tilfoejet 30-09-2026. KRAEVER _maxizoo_gade_nr og _IKKE_BUTIK fra Maxi Zoo-blokken. refresh_retail.py:
# EJER['skoringen'] = ['Skoringen'] og 'skoringen' i KAEDER; KATEGORI['Skoringen'] = 'udvalgsvarer'.
# KILDEFEJL.update skal staa EFTER KILDEFEJL er defineret (fx i UDVALGSVARER-afsnittet).

# Skoringens pins i fem storcentre ligger 155-259 m fra DAR-punktet for kaedens EGEN
# adresse; vores fem raekker staar praecis paa adressepunktet (0 m, maalt 30-09-2026
# med dawa._q). CVR-P-enhederne har de samme adresser, og OSM-noderne for Kolding,
# Næstved og Rosengård ligger 51, 18 og 4 m fra vores punkt mod 248, 166 og 256 m fra
# kaedens. (De oevrige 77 Skoringen-raekker staar paa kaedens egen pin, under 6 m.)
# Uden disse meldte hver ugentlig koersel fem KOORD-AFVIGELSER. VAERDIERNE ER LAEST
# FRA CSV'EN.
KILDEFEJL.update({
    # Skoringen Korsør: naermeste adresse ved kaedens pin er Havnepladsen 2 (156 m vaek)
    ('Skoringen', 'havnearkaderne 13'): {'lat': 55.330488, 'lon': 11.139787},
    # Skoringen Kolding Storcenter: kaeden skriver kun centernavnet; centrets DAR-adresse
    # er Skovvangen 42. Kaedens pin ligger 247 m derfra (naermeste adresse Skovvangen 40)
    ('Skoringen', 'kolding storcenter'): {'street': 'Skovvangen 42', 'lat': 55.513908, 'lon': 9.460066},
    # Skoringen Næstved Storcenter: 'Næstved Storcenter 23' findes ikke i DAR, nr. 3 goer.
    # Kaedens pin ligger 155 m vaek (naermeste adresse Holsted Alle 1)
    ('Skoringen', 'næstved storcenter 23'): {'street': 'Næstved Storcenter 3', 'lat': 55.253270, 'lon': 11.780621},
    # Skoringen Rosengårdcentret: kaedens pin ligger 259 m fra Ørbækvej 75 (ved Ørbækvej 75B)
    ('Skoringen', 'ørbækvej 75'): {'lat': 55.382488, 'lon': 10.428085},
    # Skoringen Storcenter Nord (aabnet 27-08-2026): kaedens pin ligger 184 m fra
    # Finlandsgade 17 (naermeste adresse Åbogade 8)
    ('Skoringen', 'finlandsgade 17'): {'lat': 56.169353, 'lon': 10.188777},
})


def skoringen():
    """Skoringen (Skoringen Danmark, chainId 'SDK'). skoringen.dk er en Angular-app;
    butiksfinderen /find-butik henter hele kaedens liste - Danmark OG Norge - fra
    kaedens eget API i ét kald:
        https://api.skoringen.dk/api/stores
    (SPA_API_STORES_URL i sidens <script id="skoringen-app-state">; main-*.js kalder
    GET ${apiStoresUrl} og filtrerer paa chainId - intet andet filter i browseren).
    robots.txt (30-09-2026): api.skoringen.dk har ingen (404 = ingen begraensninger,
    RFC 9309 2.3.1.3); www.skoringen.dk forbyder kun /dk/, /no/, /campaigns*,
    /segments*, /globale-spots*, /highlighted-products* og /forfattere*. Ingen af
    dem naevner ClaudeBot.

    Efterproevet 30-09-2026: 154 poster = 82 'SDK' (countryId DK) + 72 'SNO' (Norge).
    De 82 er alle active/showOnWeb/isOpen og er samme 82 butikker som vores 82 raekker
    (81 med identisk navn; kaedens 'Skoringen, Slagelse Megacenter' er vores
    'Skoringen Slagelse, Megacenter' - refresh_retail ser bort fra kommaet); 77
    ligger inden for 6 m af vores punkt. De sidste fem er storcenterbutikker, hvor
    kaedens pin ligger 155-259 m fra DAR-punktet for dens egen adresse - de rettes i
    KILDEFEJL. Kaeden oplyser intet samlet butiksantal paa skoringen.dk (andre steder
    '160 butikker i Danmark og Norge'; API'et har 154).
    Listen er AKTUEL (review 30-09-2026): Storcenter Nord er med (CVR-P-enhed fra
    27-08-2026); de lukkede er ude - Hammel og Vanløse Kronen (active=false; Kronen
    Vanløses egen butiksliste har ikke Skoringen), Solrød Center 33, Holbæk Ahlgade
    66, Skælskør og Sorø (siderne 301-omdirigeres til /find-butik; Sorø-P-enheden
    ophoerte 31-07-2024). Frontenden (main-*.js, getApiStores) filtrerer KUN paa
    chainId; showOnWeb og showOnStoresOverview bruges ikke.

    FAELDER:
      * chainId 'SNO' er Skoringen Norge (norske postnumre er ogsaa 4-cifrede, saa
        et postnummer-tjek alene fanger dem ikke). Kun 'SDK' + countryId 'DK'.
      * Sitemappet har 84 butikssider (/find-butik/<slug>), men to af dem er LUKKEDE
        butikker, hvis sider stadig findes, med active=false i sidens app-state:
        Hammel (Østergade 30, id 2506) og Vanløse Kronen (Vanløse Torv 1, id 2211).
        API'et udelader dem; en sitemap-henter ville genindfoere dem hver uge.
        Tre slugs er desuden omdoebt (skoringen-roedovre-centrum ->
        skoringen-roedovre-roedovre-centrum, skoringen-naestved-storcenter ->
        skoringen-naestved-naestved-storcenter, skoringen-holbaek-city ->
        skoringen-holbaek-ahlgade-21), og Vejle Nørregades storeUrl ender paa '/',
        saa sidste led er tomt. Sammenlign aldrig paa slug.
      * Lukkede butikker 301-omdirigeres til /find-butik, mens deres P-enheder kan
        staa som AKTIVE i CVR i aarevis (Solrød Center 33, Holbæk Ahlgade 66 og
        Skælskør Algade 19 gjorde 30-09-2026). En slug der aldrig har fandtes, giver
        404. CVR er derfor ikke et lukketjek for Skoringen.
      * cvr-feltet i API'et er ikke til at stole paa: Hobro (Adelgade 23, aaben) har
        30998596, som ikke findes i CVR 2024-2026, og Nykøbing Mors' cvr (Smalbro Sko
        ApS) har kun en P-enhed i Thisted. Brug det ikke til noget.
      * Butikssidernes JSON-LD (Store) har ingen geo; koordinaten findes kun i
        API'et og i app-state. latitude/longitude er TEKST.
      * address2 er gadefeltet (= JSON-LD streetAddress). Det har centernavne i et
        komma-led ('Spinderiet, Valby Torvegade 13', 'Aalborgstorcenter,Hobrovej 452')
        og etager ('RO's Torv 1, st.1') - se _maxizoo_gade_nr. I centre er husnummeret ofte
        centerets INTERNE butiksnummer ('Fisketorvet ShoppingCenter 269', 'Frederiksberg
        Centret 1240', 'Glostrup Shoppingcenter 1021', 'City 2 - 345'); det er ikke
        DAR-adresser, og vores raekker har DAR-adressen (Kalvebod Brygge 59, Falkoner
        Alle 21, ...). Match derfor paa navn/koordinat, ikke paa gadetekst.
      * NY BUTIK i et storcenter kan faa en NABOADRESSE: med centrets interne nummer
        og en pin 150-260 m fra adressepunktet falder normaliseringen tilbage til
        reverse. Simuleret 30-09-2026 paa alle 82, som om de var nye: 71 fik praecis
        vores adresse, 11 en anden (fx 'Næstved Storcenter 23' -> 'Holsted Alle 1',
        'WAVES, Over Bølgen 15H' -> 'Hegnsgården 3', 'Frederiksberg Centret 1240' ->
        'Solbjerg Plads 4C', 'Brogade 17' -> 'Brogade 16B'). De tre butikker med de
        nyeste P-enheder (Storcenter Nord 27-08-2026, Slagelse Megacenter 16-08-2026,
        Holbæk Megacenter 31-12-2025) fik alle den rigtige. Efterse nye
        centerbutikker i ugens rapport.
      * address4 er IKKE et bedre alternativ: 'Exnergade' (stavefejl), 'Esbjerg
        Storcenter', '8000 Aarhus C' og tom for Kolding City.
      * city er postnummerets officielle navn ('Grenaa', 'Kongens Lyngby', 'Taastrup')
        og stemmer med vores 82; address3 er kaedens visningstekst ('8500 Grenå').
      * storeName er 'Skoringen, <sted>'; vores navne har intet komma efter
        'Skoringen' ('Skoringen København V, Fisketorvet').
      * openingFrom er 1753-01-01 (SQL Servers mindstedato) paa alle 154. En dato i
        fremtiden tolkes som en butik der ikke har aabnet endnu og udelades til da.
      * isOpen er IKKE 'aaben lige nu' (det er isOpenRightNow) - filtreres ikke.
      * SNEAX og Bagfocus er koncepter i Skoringen-butikkerne (isSneaxChain,
        isBagFocusChain), ikke egne butikker.
    Forventet: 82."""
    import datetime as _dt
    idag = _dt.date.today().isoformat()
    d = _json('https://api.skoringen.dk/api/stores', 60)
    if not isinstance(d, list):
        raise RuntimeError(f'Skoringen: uventet svar fra API: {str(d)[:200]}')
    out = []
    for x in d:
        if str(x.get('chainId') or '').upper() != 'SDK' or \
           str(x.get('countryId') or 'DK').upper() != 'DK':
            continue
        if x.get('active') is False or _IKKE_BUTIK.search(_ren(x.get('storeName'))):
            continue
        if str(x.get('openingFrom') or '')[:10] > idag:
            continue                          # ikke aabnet endnu
        pn = str(x.get('postalCode') or '').strip()
        if not re.fullmatch(r'\d{4}', pn):
            continue
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        navn = re.sub(r'^Skoringen\s*,\s*', 'Skoringen ', _ren(x.get('storeName')))
        by = _ren(x.get('city')) or _ren(re.sub(r'^\s*\d{4}\s+', '', x.get('address3') or ''))
        out.append({'brand': 'Skoringen', 'name': navn,
                    'street': _maxizoo_gade_nr(x.get('address2') or x.get('address4')),
                    'postnr': pn, 'by': by, 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_uniq(out))


# ================================================================ ETAPE 3: TANKSTATIONER
# Tilfoejet 01-10-2026. Raekkerne har ogsaa 'lastbil' ('ja' = rent lastbilanlaeg), og
# refresh_retail matcher bil- og lastbilanlaeg hver for sig. shell_tank er kun til rapport.

# ---- UnoX (etape 3, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker)
# ---- Uno-X (etape 3, 01-10-2026; genkoert og rettet af skeptiker 01-10-2026)
# Kraever _robots_tilladt og _dk_postnr fra Normal-blokken (retail_sources.normal).

UNOX_URL = 'https://unoxmobility.dk/privat/find-station'
_UNOX_BRAENDSTOF = re.compile(r'blyfri|diesel|hvo|benzin', re.I)


def _unox_gade(s):
    """Uno-X' adressetekst -> 'Vej nr'.

    Truck-posterne er fastbreddefelter ('Lundvej 1' + 16 mellemrum), 'Balstrupvej 92 (GPS ADR)'
    har en intern note i parentes, 'Stenstrupvej 4, Doense' har landsbyen som ekstra komma-led,
    og '15 A' skrives '15A' som i DAR. Husnummer-intervaller ('Jagtvej 213-215', 'Møllegade
    14-22') bevares, fordi vores raekker skriver dem saadan."""
    s = re.sub(r'\s*\([^)]*\)', '', _ren(s))
    dele = [d.strip() for d in s.split(',') if d.strip()]
    med_nr = [d for d in dele if re.search(r'\d', d)]
    s = med_nr[0] if med_nr else (dele[0] if dele else '')
    return re.sub(r'(\d)\s+([A-Za-zÆØÅæøå])$', lambda m: m.group(1) + m.group(2).upper(), s)


def unox():
    """Uno-X (Uno-X Mobility Danmark A/S, CVR 33807910) fra kaedens EGEN stationsfinder:
    bilstationer (lastbil='') og Uno-X Truck-anlaeg (lastbil='ja').

    Kilde: unoxmobility.dk/privat/find-station. Siden er Next.js app-router; hele
    stationslisten (DK, NO og SE, 860 poster 01-10-2026) ligger i RSC-payloaden
    (self.__next_f.push) som "initialStations". /erhverv/find-station og kortet paa
    /erhverv/produkter/truckanlaeg (defaultFilter 'truck-dk') bruger SAMME liste - de to
    find-station-sider gav byte-identiske 860 poster, og 30-09 og 01-10 var ens.
    robots.txt: 'User-Agent: * / Allow: /' og ingen Claude-gruppe (laest 01-10-2026);
    _robots_tilladt tjekkes ved hver koersel. Ingen noegle, ingen WAF-udfordring, ét kald
    (~0,9 MB, under et sekund).

    Efterproevet 01-10-2026 mod tankstationer_dk.csv (Uno-X: 279 bil + 21 lastbil):
      * Bil: 279 i kilden = vores 279 = tallet kaeden selv skriver paa
        /privat/produkter/braendstof ('Tank Blyfri 95, Blyfri 100 og diesel paa 279 Uno-X
        stationer i Danmark'). Alle 279 parret, alle 0 m fra hinanden.
      * Lastbil: 81 Uno-X Truck-anlaeg i kilden mod vores 21 (de gamle YX-pins fra Go'ons
        partnerkort, som er praecis de 21). Alle 21 parret (efter KILDEFEJL hoejst 54 m);
        60 findes kun i kilden - 20 som eget truckspor ved en af vores Uno-X-bilstationer,
        40 som selvstaendige anlaeg. Kaeden oplyser intet antal for truck-nettet. CVR kan
        ikke efterproeve dem: selskabet har kun 3 P-enheder (hovedkontor, Rønne, 'Truck
        Ishøj 8034'). OSM har et Uno-X/YX-tankanlaeg inden for 150 m ved 32-33 af de 81.
        Skeptikerens efterproevning af de 60 nye: 47 har uafhaengig stoette (OSM-node
        25, BBR-tankbygning 325 eller dieseltank >= 20.000 l inden for 60 m 36, Uno-X'
        egne redaktionelle sider 8: Næstved-nyheden 13-04-2026, HVO-siden 'Ishøj, Køge,
        Roskilde, Randers og Horsens', truckladningssiden 'Nørresundby, Nyborg, Horsens,
        Vejen, Kolding, Padborg' + Køge); 13 har kun kaedens liste (Gilleleje, Rønne,
        Roskilde, Øm, Sorø, Holbæk, Tølløse, Kalundborg, Fakse, Padborg 3, Esbjerg N,
        Taulov, Aalborg) - OSM daekker truckoeer daarligt, og ubemandede dieselanlaeg
        staar ikke altid i BBR.

    FAELDER:
      * Truck-anlaeggene har brand=None (ikke 'Uno-X') og kendes paa truck=True +
        'Truckanlæg' i services. Deres products naevner ALDRIG diesel - kun AdBlue og
        Bio100 HVO, og 16 har en tom liste - saa braendstoflisten kan IKKE bruges som
        filter for lastbil. 'Tankning' i services foelger blot AdBlue og siger intet.
      * brand='El' (9) og 'El Truck' (2: 'Truck Køge EL', 'Truck Nyborg EL') er rene
        ladelokationer med active_tankning=False og hoerer ikke hjemme her (superladere-
        laget, hvis >=250 kW). De ligger paa samme adresse som truckanlaeggene i Køge og
        Nyborg, saa afstand kan ikke skille dem - flagene kan. (En tidligere optaelling
        paa 83 truckposter talte de to med.)
      * Tre TESTPOSTER med brand='Uno-X' og country='DK': 'Wayne Malmø' (svensk postnr
        21124), 'Wayne Herning' og 'Oberthur' (Rødovre) - opkaldt efter standerens og
        betalingsterminalens leverandoerer. De har fuelPointCount=0, products=None og ALLE
        tre koordinaten for Uno-X Albertslund (Roskildevej 117). Uden fuelPointCount-
        filteret giver de to falske stationer i Herning/Rødovre og en dublet i Albertslund.
      * 20 truckanlaeg har egen post (nr. 9xx/9xxx) men ligger 1-97 m fra en bilstation,
        fx 'Uno-X Truck Give 2' 1 m fra 'Give Diagonalvejen' og 'Uno-X Truck Nyborg' paa
        samme adresse som 'Nyborg, Storebæltsvej'. Det er selvstaendige lastbilspor (eget
        stationsnr., egen kortaftale) - IKKE dubletter; vores 'Uno-X Truck Purhus' og
        'Uno-X Truck Viborg' staar allerede saadan ved siden af bilstationen. Det samme
        gaelder truckcentre med flere maerker (Taastrup, Vejle DTC, Aarhus Vandvejen 5,
        Hirtshals, Sæby): ét anlaeg pr. maerke.
      * Kaedens truck-pins er ofte geokodede adresser ('Balstrupvej 92 (GPS ADR)'), ikke
        anlaeggets placering: Ringsted, Struer, Vejle og Aarhus ligger 70-149 m fra vores
        raekker, som staar ved BBR-tankbygningen/OSM-noden. Rettet i KILDEFEJL nedenfor;
        Ringsted (149 m) ville ellers glide over 150 m-graensen og give en falsk
        ny+lukket-melding. Pinnen for 'Uno-X Truck Hirtshals' er TEGN FOR TEGN den samme
        som Shells egen for 'SHELL CRT HIRTSHALS' (begge har geokodet Dalsagervej 3) - to
        anlaeg i Hirtshals Transportcenter, ikke en dublet. MEN validate.py regner samme
        koordinat under to maerker i tankstationer_dk.csv som en HAARD fejl (XDUP_HAARD),
        saa pinnen flyttes i KILDEFEJL til DAR-punktet for kaedens egen adresse.
        Sæby-pinnen er en geokodning af 'Trafikcenter Sæby (Syd) 1' og staar 9 m fra OK
        Sæby; Brande-pinnen staar 42 m fra OSM's 'OK Truck Diesel' og 111 m fra OSM's
        'Uno-X Truck'. Begge rettet i KILDEFEJL (se belaegget dér).
      * UAFKLAREDE PLACERINGER (ikke rettet, fordi intet belaeg peger paa et bestemt
        punkt): 'Uno-X Truck Korsør' staar paa DAR-punktet Storebæltsvej 44, 13 m fra OK
        Korsør; paa samme grund staar et andet tankanlaeg 110 m mod oest (BBR 325 fra
        2004, 75.000 l-tank, unavngiven OSM-node), som lige saa vel kan vaere OK's eget.
        'Uno-X Truck Køge' og vores 'Go'on Køge' (lastbil) skriver begge 'Centervej 2',
        som ikke findes i DAR, og BBR har kun ét anlaeg ved de to pins (Servicevej 1, 2020,
        fire dieseltanke paa 50-100.000 l; Circle K's og Shells truckanlaeg paa Centervej 4
        ligger 135-160 m derfra) - muligvis en faelles facilitet. 'Uno-X Truck Kolding 1'
        (Birkedam 14) er i OSM (2022) tagget 'OK Truck Diesel Kolding'.
      * Navnene er IKKE entydige: 'Frederiksværk', 'Skive', 'Kastrup', 'Korsør' og
        'Rødovre Roskildevej' er hver to forskellige bilstationer. Brug koordinaten.
      * Navne og adresser paa truck-posterne er polstret med mellemrum; byerne er
        kaedens stavning ('Århus C', 'Grenå', 'Fakse'), ikke DAR's postnummernavne. To
        bilnavne har dobbelt mellemrum hos kaeden ('Nykøbing F.  v/Rema', 'Odense C
        Næsbyvej'), og vores CSV har dem ordret; _ren samler dem.
      * Adresseteksterne findes ikke altid i DAR: 'Hanehovedvej 49', 'Nørregade 61' og
        'Markedsgade 23' (se KILDEFEJL), 'Trafikcenter Sæby 1' (DAR: Trafikcenter Sæby Syd),
        'Centervej 2' (Køge), 'Industribuen 19' og 'Bredgade 9' (kun med bogstav i DAR).
        De oevrige 30 adresseforskelle mod vores bilraekker er DAR-normaliseringer
        ('Ndr.' -> 'Nordre', husbogstaver) paa samme punkt (0 m).
    Navn: kaedens stationName som i vores raekker - bilstationer 'Fjerritslev',
    'Næstved Karrebækvej', truckanlaeg 'Uno-X Truck Vejle'.
    INTEGRATION: raekkerne har 'lastbil', som refresh_retail skriver i tankstationer_dk.csv's
    kolonne 7 (rebuild.py laeser den dér), og bil- og lastbilanlaeg matches hver for sig
    (noeglen 'maerke|lastbil'). De 60 manglende truckanlaeg blev tilfoejet én gang i haanden
    01-10-2026, fordi baade 10 %-spaerren pr. maerke og feedets 10 %-loft pr. lag ellers
    afviste dem; de ugentlige smaa tilgange tilfoejes automatisk.
    Forventet: 360 (279 bilstationer + 81 truckanlaeg, 01-10-2026)."""
    if not _robots_tilladt(UNOX_URL):
        raise RuntimeError('unox: robots.txt paa unoxmobility.dk forbyder nu /privat/find-station '
                           '- henter ikke')
    raw = _flight(_text(UNOX_URL, 60))
    poster = []
    for m in re.finditer(r'"initialStations"\s*:\s*', raw):
        arr = json.loads(_balanced(raw, raw.index('[', m.end()), '[', ']'))
        if len(arr) > len(poster):        # den foerste forekomst er en tom liste
            poster = arr
    if not poster:
        raise RuntimeError('unox: "initialStations" ikke fundet i find-station - siden er lagt om')
    out = []
    for x in poster:
        if x.get('country') != 'DK':
            continue
        pn = _dk_postnr(_ren(x.get('stationZipcode')))
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if not pn or lat is None:
            continue                      # 'Wayne Malmø' (21124) og poster uden koordinat
        if not x.get('active_tankning') or (x.get('fuelPointCount') or 0) <= 0:
            continue                      # El, El Truck og testposterne
        tjenester = set(x.get('services') or [])
        if x.get('truck'):
            if 'Truckanlæg' not in tjenester:
                continue
            lastbil = 'ja'
        elif x.get('brand') == 'Uno-X' and any(_UNOX_BRAENDSTOF.search(p)
                                               for p in (x.get('products') or [])):
            lastbil = ''
        else:
            continue
        out.append({'brand': 'Uno-X', 'name': _ren(x.get('stationName')),
                    'street': _unox_gade(x.get('stationAddress')), 'postnr': pn,
                    'by': _ren(x.get('stationCity')), 'lat': lat, 'lon': lon,
                    'lastbil': lastbil})
    out = _ret_kildefejl(_uniq(out))
    n_bil = sum(1 for r in out if not r['lastbil'])
    n_lb = len(out) - n_bil
    # Hver delmaengde vagtes for sig: forsvinder truck-flaget eller 'Truckanlæg'-teksten,
    # falder 81 lastbilanlaeg ud, mens totalen stadig ser plausibel ud.
    if not 250 <= n_bil <= 320 or not 60 <= n_lb <= 110:
        raise RuntimeError(f'unox: {n_bil} bilstationer (forventet 250-320) og {n_lb} '
                           f'truckanlaeg (forventet 60-110) - behandles som en koerselsfejl, '
                           f'ikke som lukninger/aabninger')
    return out


# Kendte fejl hos Uno-X (01-10-2026). Noeglen er kaedens gadetekst EFTER _unox_gade; hver
# noegle rammer praecis de poster der staar i kommentaren (tjekket mod alle 360). Koordinater
# for anlaeg vi HAR er LAEST UD AF CSV'EN (vores raekke for samme anlaeg); for anlaeg vi endnu
# ikke har er det DAR-punktet for kaedens egen adresse (som Normal Haderslev).
KILDEFEJL.update({
    # --- Truckanlaeg vi har, hvor kaedens pin er forkert (70-149 m).
    # Uno-X Truck Ringsted: kaedens pin ('Balstrupvej 92 (GPS ADR)') staar 149 m fra vores
    # raekke og 91 m fra DAR-punktet; ingen BBR-tankbygning inden for 30 m af pinnen. Vores
    # raekke staar inden for 30 m af BBR-bygningen med anvendelse 325 (tankstation), hvis
    # husnummer er Balstrupvej 92.
    ('Uno-X', 'balstrupvej 92'): {'lat': 55.434421, 'lon': 11.812564},
    # Uno-X Truck Struer: kaedens pin staar 121 m fra vores raekke, 112 m fra DAR-punktet for
    # Fælledvej 27 og 83 m fra Fælledvej 12; vores raekke staar 15 m fra DAR-punktet.
    ('Uno-X', 'fælledvej 27'): {'lat': 56.474094, 'lon': 8.583884},
    # Uno-X Truck Vejle (DTC): OSM-noden 'Uno-X Truck' (node 13096870193, mellem Shell-,
    # Circle K-, OK- og IDS-oeerne) staar 5 m fra vores raekke og 81 m fra kaedens pin, som
    # ligger ved DTC Torvet 24; BBR-tankbygningen Dieselvej 30 er inden for 30 m af vores.
    ('Uno-X', 'dieselvej 30'): {'lat': 55.747684, 'lon': 9.588618},
    # Uno-X Truck Aarhus (Vandvejen 5, havnen): OSM-noden 'Uno X' (node 3544869522) staar
    # 0 m fra vores raekke og 70 m fra kaedens pin; BBR-tankbygningen er inden for 30 m af vores.
    ('Uno-X', 'vandvejen 5'): {'lat': 56.143101, 'lon': 10.230775},
    # --- Adressetekster der ikke passer til kaedens EGEN pin.
    # Uno-X Truck Tåstrup: kaeden skriver 'Letland Alle 3', men dens pin staar 2 m fra
    # DAR-punktet for Estland Alle 3 og 310 m fra DAR's Letland Alle 3, hvor der intet
    # tankanlaeg er. Pinnen er truckcentret (OSM: 'STC Letland Alle', 3 m), hvor ogsaa
    # Circle K's og Shells truckraekker staar (<= 4 m) - alle med Estland Alle 3.
    ('Uno-X', 'letland alle 3'): {'street': 'Estland Alle 3'},
    # Frederiksværk (bil, nr. 787) OG Uno-X Truck Frederiksværk (nr. 9513): Hanehovedvej
    # har intet nr. 49 (naermeste nummer 415 m vaek). Begge pins staar 2 m fra BBR-
    # tankbygningen Gl. Hundestedvej 3, som er vores bilraekkes adresse.
    ('Uno-X', 'hanehovedvej 49'): {'street': 'Gl. Hundestedvej 3'},
    # Frederiksværk (nr. 2417, den anden bilstation af samme navn): Nørregade har intet
    # nr. 61; vores raekke (0 m fra pinnen) er DAR-punktet Åsebro 1.
    ('Uno-X', 'nørregade 61'): {'street': 'Åsebro 1'},
    # Nykøbing F Markedsgade (nr. 1140): Markedsgade i 4800 slutter ved nr. 22; vores
    # raekke (0 m fra pinnen) er DAR-punktet Fejøgade 31, 5 m fra pinnen.
    ('Uno-X', 'markedsgade 23'): {'street': 'Fejøgade 31'},
    # Uno-X Truck Brabrand: DAR's Logistikparken 1 ligger 553 m fra kaedens pin uden nogen
    # tankbygning inden for 150 m; pinnen staar 16 m fra BBR-tankbygningen (325) med husnummer
    # Logistikparken 17F. (Circle K's truckanlaeg, Logistikparken 19, er 123 m derfra.)
    ('Uno-X', 'logistikparken 1'): {'street': 'Logistikparken 17F'},
    # --- Truckanlaeg vi endnu ikke har, hvor pinnen er grebet forkert.
    # Uno-X Truck Roskilde 2: kaedens pin staar 361 m fra DAR-punktet for dens egen adresse
    # Vestre Hedevej 26 (reverse: Vestre Hedevej 34). Ved DAR-punktet staar tre BBR-
    # tankbygninger (325) med husnummer Vestre Hedevej 26, 10-49 m derfra; ved pinnen ingen.
    # Uden posten faar raekken baade forkert punkt og adressen 'Vestre Hedevej 34'.
    ('Uno-X', 'vestre hedevej 26'): {'lat': 55.64291, 'lon': 12.135254},
    # --- Tilfoejet af skeptikeren 01-10-2026.
    # Uno-X Truck Brande: kaedens pin staar paa OK's truckoe (OSM 'OK Truck Diesel',
    # 42 m; BBR 70.000 l-tank paa Sjællandsvej 2D), 61 m fra DAR's Sjællandsvej 4 (Burger
    # King). Uno-X' anlaeg er paa 2A: OSM-noden 'Uno-X Truck' (node 5154120274, brand
    # Uno-X, fuel:HGV_diesel, redigeret 16-11-2025) staar 1 m fra DAR-punktet for
    # Sjællandsvej 2A, BBR-tankbygningen (325, 2016) 2 m og dens 40.000 l-dieseltank (2015)
    # 5 m derfra. OK Brande (2D) har sin egen 325-bygning (2020) og egne tanke (2019).
    ('Uno-X', 'sjællandsvej 4'): {'street': 'Sjællandsvej 2A', 'lat': 55.927251, 'lon': 9.158276},
    # Uno-X Truck Sæby: kaedens 'Trafikcenter Sæby 1' findes ikke i DAR, og pinnen er en
    # geokodning der staar 9 m fra OK Sæby (OK's egen adresse: Trafikcenter Sæby Syd 1).
    # Truckoeerne staar paa raekke 60-80 m mod oest: OSM 'STC Sæby' (Circle K, redigeret
    # 25-05-2025), 'OK Truck Diesel Sæby', 'IDS Sæby', 'Shell Truck Diesel' og 'Uno-X Diesel
    # Service' (node 1693505472, fuel:HGV_diesel). Koordinaten er den sidste; DAR-adressen
    # dér er Trafikcenter Sæby Syd 14 (14 m), som ogsaa er vores Circle K-truckraekkes.
    # DAR-PUNKTET for nr. 14 kan IKKE bruges: det er tegn for tegn Circle K-raekkens
    # koordinat, og samme koordinat under to maerker er en haard fejl i validate.py.
    ('Uno-X', 'trafikcenter sæby 1'): {'street': 'Trafikcenter Sæby Syd 14', 'lat': 57.313174, 'lon': 10.451035},
    # Uno-X Truck Hirtshals: kaedens pin er tegn for tegn vores SHELL CRT HIRTSHALS'
    # (57.576454, 9.985207) - begge er geokodninger af transportcentrets adresse
    # Dalsagervej 3, ikke en dublet (Shell, Circle K, Go'on og Uno-X har hver et anlaeg;
    # BBR har fire ens tankbygninger fra 2010 paa Dalsagervej 1/1D/1E/1F). Samme
    # koordinat under to maerker er en haard fejl i validate.py (XDUP_HAARD), og intet
    # belaeg peger paa en bestemt af de fire oeer, saa raekken faar DAR-punktet for
    # kaedens egen adresse (64 m fra pinnen, 64 m fra Shell, 76 m fra Circle K).
    ('Uno-X', 'dalsagervej 3'): {'lat': 57.576196, 'lon': 9.986172},
})


# ---- Circle_K (etape 3, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker)
# ---- Circle K og Ingo (etape 3, 01-10-2026: tanklagets hentere)
# Til retail_sources.py efter etape 2-blokken: bruger _robots_tilladt, _normal_gade_nr og
# _dk_postnr fra Normal-blokken. Saettes den i sources.py, skal den i stedet have:
#   from retail_sources import (_json, _text, _json_after, _ren, _dk_koord, _uniq, KILDEFEJL,
#                               _ret_kildefejl, _robots_tilladt, _normal_gade_nr, _dk_postnr)
# Raekkerne har 'lastbil' ('ja' for lastbilanlaeg), som tankstationer_dk.csv's kolonne Lastbil.
# INTEGRATION: refresh_retail koerer den som 'circlek_ingo' (EJER ['Circle K', 'Ingo']), matcher
# pr. (maerke, Lastbil) og skriver kolonnen Lastbil. Et maerkeskift paa samme anlaeg (Circle K
# -> Ingo: 17 anlaeg i 2023; Ingo -> Circle K: Herlev Hovedgade 56 i 2022) meldes som
# MÆRKESKIFT og tilfoejes ikke (refresh_retail, fra 02-10-2026): en 'ny' post inden for 50 m
# af en raekke med ejerens andet maerke, naar kilden ikke laengere har det gamle maerke dér.

CIRCLEK_SOEG_URL = 'https://www.circlek.dk/station-search'
# Circle K's offentlige pris-API (lovkravet om offentliggjorte braendstofpriser), dokumenteret
# paa ingo.dk/vores-lave-priser/brændstofpriser/api ('DK Fuel Prices API doc 2_1.pdf', 2026-03):
# GET med headeren X-App-Name: PRICES - en fast, offentlig vaerdi, ikke en noegle.
CIRCLEK_PRIS_URL = 'https://api.circlek.com/eu/prices/v1/fuel/countries/DK'
# Circle K's egne brand-koder (stamdatafeltet 'brand') -> (vores maerke, Lastbil).
# En ny kode faar henteren til at fejle, saa maerket bliver en beslutning, ikke et gaet.
CIRCLEK_BRAND = {'CIRCLEK': ('Circle K', ''), 'CKAUTOMAT': ('Circle K', ''),
                 'INGO': ('Ingo', ''), 'TRUCK': ('Circle K', 'ja')}
CIRCLEK_IKKE_BRAENDSTOF = {'EU_EV_CHARGER', 'EU_ADBLUE'}   # 'EL Ladestander', 'AdBlue pumpe'
CIRCLEK_PRIS_SLAEK = 5    # tilladt uenighed mellem stamdata og pris-API om bilstationerne
# Seneste koersels afvigelser, saa en rapport kan sige HVORFOR et anlaeg mangler: 'uden_pris'
# = bilstationer i stamdata, der ikke staar paa prislisten (udeladt), 'kun_pris' = prisanlaeg
# uden stamdata (ikke udsendt), 'pris_api' = antal prisanlaeg eller None hvis API'et ikke svarede.
CIRCLEK_SIDSTE = {}


def _ck_gade(s):
    """Circle K's gadetekst -> 'Vej nr'. Stednavnet efter kommaet ryger ('Storegade 12,
    Assentoft', 'Sydmotorvejen 383, Øst'), ogsaa efter skraastreg ('Tårnborgvej
    31/Kongebroen'); 'Kuldyssen 2.' mister punktummet, '35c' bliver '35C', og et interval
    ('Næstvedvej 36-38') bliver dets foerste nummer (_normal_gade_nr)."""
    g = _normal_gade_nr(_ren(s).split('/')[0])
    g = re.sub(r'(\d)\.$', r'\1', g)
    return re.sub(r'(\d)([a-zæøå])$', lambda m: m.group(1) + m.group(2).upper(), g)


def _ck_priser():
    """Pris-API'et -> {site-id: post} for anlaeg med mindst én literpris, eller None hvis det
    ikke svarer brugbart. Kun et efterproevnings-signal: uden det bruges stamdataene alene,
    og henteren fejler ikke. API'et giver 429 (Too Many Requests) efter faa kald i traek -
    kald det én gang pr. koersel."""
    try:
        if not _robots_tilladt(CIRCLEK_PRIS_URL):
            return None
        d = _json(CIRCLEK_PRIS_URL, 60, headers={'X-App-Name': 'PRICES'})
        ud = {str(s.get('id')): s for s in (d.get('sites') or [])
              if isinstance(s, dict) and s.get('fuelPrices')}
    except Exception:
        return None
    return ud if len(ud) >= 300 else None


def circlek_ingo():
    """Circle K og Ingo (Circle K Danmark A/S, CVR 28142412) fra Circle K's EGNE stamdata.

    Kilde: www.circlek.dk/station-search - siden har alle danske anlaeg indlejret som
    drupalSettings-JSON (ck_sim_search.station_results; samme data som
    sources.circlek_sites() laeser). Ét kald (1,75 MB): 443 anlaeg 01-10-2026, hvert med
    brand-kode, siteType, status, braendstofliste, adresse og koordinat. De samme 443 slugs
    staar i circlek.dk/stations og sitemaps/stations/sitemap.xml; ingo.dk/station-search
    har de samme 196 Ingo-anlaeg, felt for felt. robots.txt paa www.circlek.dk forbyder
    ingen af stierne og naevner ingen Claude-agent; api.circlek.com/robots.txt er 404.
    EFTERPROEVES ved hver koersel mod Circle K's offentlige pris-API (CIRCLEK_PRIS_URL),
    den lovpligtige prisliste pr. station: dens 402 anlaeg er praecis de 206 + 196
    bilstationer nedenfor (01-10-2026, alle med samme landspris, opdateret 30-09). Et
    bilanlaeg, der ikke staar paa prislisten, udelades som ikke aabent. Et prisanlaeg, som
    stamdataene mangler, udsendes IKKE: uden stamdata er der hverken siteType, braendstof-
    liste eller koordinat, og refresh_retail springer poster uden koordinat over. Begge
    slags staar i CIRCLEK_SIDSTE til rapporten. Er de to Circle K-kilder uenige om flere end
    CIRCLEK_PRIS_SLAEK, fejler henteren.

    De 443 (01-10-2026) efter Circle K's egen brand-kode:
      * CIRCLEK 206: 205 stationer + 'CIRCLE K BILLUND LUFTHAVN', en butik i terminalen
        ('DODO with Non COCO Fuel', ingen braendstof), som udelades. circlek.dk/om:
        '435 lokationer, hvoraf 205 er Circle K-stationer' (435 = 443 minus 8 EV).
      * CKAUTOMAT 9: 'CIRCLE K AUTOMAT VALBY LANGGADE' (benzin og diesel) kommer med som
        Circle K; de 8 andre har siteType 'EV' (ren ladelokation, superlader-laget).
      * INGO 196, alle med benzin og diesel. ingo.dk: 'ca 200 stationer i Danmark'.
      * TRUCK 32 -> Lastbil='ja'. Brugerens regel (10-09-2026): et lastbilanlaeg kommer
        kun med, hvis det har diesel OG AdBlue. 25 opfylder den; 6 har kun diesel
        (Vallensbækvej Brøndby, Vamdrup, Ole Larsen Transport, Åbenrå, Padborg Hermesvej,
        'ANDEL BALLERUP - TRUCK, HOME'), og 'TRUCK HOME, CONTINO' har ingen braendstof.
    Efterproevet 01-10-2026 mod tankstationer_dk.csv: alle 206 + 25 + 196 parret inden for
    150 m med samme navn (421 paa samme koordinat; CIRCLE K TRUCK VIBORG 100 m). Ingen nye,
    ingen mulige lukninger. Circle K Danmark A/S' aktive P-enheder i CVR (branche 473000):
    alle har en raekke herfra inden for 150 m, undtagen de 15 afgjorte i
    cvr_tjek.KENDTE_MANGLER og Fabrikvej 14, Viborg (225 m fra CIRCLE K TRUCK VIBORG).
    Miljoestyrelsens DMA (dma.mst.dk, 250 aktive anlaeg under CVR 28142412, revision
    01-10-2026): ogsaa her har alle en raekke inden for 150 m, undtagen KENDTE_MANGLER, en
    IMO-vaskehal (Agerøvej 1, Tilst), Circle K Terminal (Rørdalsvej 38), en forældet Shell-
    registrering (Lygten 51) og Transportcenter Nord (168 m fra TRUCKANLÆG FREDERIKSHAVN).

    FAELDER:
      * Navnet afgoer intet: 'CIRCLE K RECHARGE CITY' lyder som en ladehub, men er
        siteType 'ST' med miles 95, miles Diesel og HVO100 og SKAL med; 'CIRCLE K EV
        TAPPERNØJE VEST' er siteType 'EV'. Kriteriet er siteType + braendstoflisten.
      * Tom braendstofliste er IKKE det samme som 'EV': Billund Lufthavn og TRUCK HOME,
        CONTINO er siteType 'ST' uden braendstof, og tre EV-anlaeg har 'EL Ladestander' i
        listen. 'EL Ladestander' og AdBlue taeller ikke som braendstof.
      * Motorvejsanlaeggene Ejer Bavnehøj Ø+V, Karlslunde Ø+V, Skærup Ø og Tappernøje V
        blev OK i januar 2026 (Vejdirektoratets rastepladsudbud). Circle K har kun ladere
        tilbage paa tre af dem (siteType 'EV' her), men driver stadig Skærup V (616A) og
        Tappernøje Ø (383) - de er siteType 'ST' og SKAL med.
      * Lukkede anlaeg omdoebes '...-CL' og forsvinder fra listen (stationssiden siger
        'Station closed down'); status er 'Active' paa alle 443. financialStatus 'Initial'
        (2 EV-anlaeg) er endnu ikke aabnet og udelades ALTID - ogsaa naar pris-API'et ikke
        svarer, saa resultatet ikke afhaenger af om API'et var oppe.
      * HVO100 er diesel (EN 15940) og taeller som diesel i lastbilreglen: Circle K havde en
        ren HVO100-lastbilpumpe (Noerremarken, cvr_tjek.KENDTE_MANGLER).
      * Gadeteksten er ikke altid en DAR-adresse: 37 af de 427 er det ikke (Adressevask +
        DAR 01-10-2026) - 13 mangler eller har forkert husbogstav ('Fabrikvej 16' = 16A-D),
        24 findes slet ikke ('Hovedvej 55, Seggelund', 'Nordjyske Motorvej 318', 'Waves
        Storcenter 13 C', 'Letland Alle 42'). KILDEFEJL nedenfor retter de 10, hvor vores
        raekke har BBR-tankbygningens eller naermeste DAR-adresse. Resten skal gennem
        dawa.normalize_one(..., bygning='325'), hvis de nogensinde bliver nye. To Ingo-
        anlaeg hedder 'Åbenråvej 1' (Haderslev 6100, rigtig, og Sønderborg 6400, hvor DAR
        og BBR siger Dybbølgade 42A), saa noeglen (maerke, gade) kan ikke skelne dem.
        Kildens koordinat er pumpernes (median 12 m til DAR-adressen).
      * Pris-API'et har hverken koordinater eller lastbilanlaeg og giver 429 efter faa kald;
        det er kun en efterproevning, og et udfald falder tilbage til stamdataene.
    Navn: Circle K's eget anlaegsnavn med samlede mellemrum ('CIRCLE K SØNDERBRO,  AALBORG'
    -> 'CIRCLE K SØNDERBRO, AALBORG'), som i CSV'en.
    Forventet: Circle K 206 + 25 lastbil, Ingo 196 (01-10-2026)."""
    if not _robots_tilladt(CIRCLEK_SOEG_URL):
        raise RuntimeError('circlek_ingo: robots.txt paa www.circlek.dk forbyder nu '
                           '/station-search - henter ikke')
    h = _text(CIRCLEK_SOEG_URL, 90)
    try:
        sr = _json_after(h, 'station_results')
    except ValueError as e:
        raise RuntimeError(f'circlek_ingo: station_results ikke fundet paa {CIRCLEK_SOEG_URL} '
                           f'- siden er lagt om ({e})')
    if not isinstance(sr, dict) or len(sr) < 350:
        raise RuntimeError(f'circlek_ingo: {len(sr) if isinstance(sr, dict) else "?"} anlaeg i '
                           f'station_results (forventet ~440)')
    priser = _ck_priser()
    out, ukendte, uden_pris = [], [], []
    for sid, v in sr.items():
        s = v.get('/sites/{siteId}') or {}
        a = (v.get('/sites/{siteId}/addresses') or {}).get('PHYSICAL') or {}
        loc = v.get('/sites/{siteId}/location') or {}
        info = v.get('/sites/{siteId}/opening-info') or {}
        fuels = [str(f.get('name') or '').upper() for f in (v.get('/sites/{siteId}/fuels') or [])
                 if isinstance(f, dict)]
        braendstof = [f for f in fuels if f not in CIRCLEK_IKKE_BRAENDSTOF]
        if s.get('status') != 'Active' or info.get('hiddenInSim'):
            continue
        if s.get('siteType') != 'ST' or not braendstof:
            continue                     # ren ladelokation, lufthavnsbutik, Truck Home
        if (a.get('country') or 'DK').upper() != 'DK':
            continue
        kode = (s.get('brand') or '').upper()
        if kode not in CIRCLEK_BRAND:
            ukendte.append(f"{kode or '?'}: {s.get('name')}")
            continue
        maerke, lastbil = CIRCLEK_BRAND[kode]
        if s.get('financialStatus') == 'Initial':
            continue                     # oprettet, ikke aabnet (uanset pris-API)
        if lastbil:
            if 'EU_ADBLUE' not in fuels or not any('DIESEL' in f or 'HVO' in f for f in braendstof):
                continue                 # brugerens regel: lastbil kun med diesel OG AdBlue
        elif priser is not None and str(sid) not in priser:
            uden_pris.append(s.get('name'))
            continue                     # ikke paa Circle K's prisliste = ikke aaben
        pn = _dk_postnr(a.get('postalCode'))
        if not pn:
            continue
        lat, lon = _dk_koord(loc.get('lat'), loc.get('lng'))
        out.append({'brand': maerke, 'name': _ren(s.get('name')), 'street': _ck_gade(a.get('street')),
                    'postnr': pn, 'by': _ren(a.get('city')), 'lat': lat, 'lon': lon,
                    'lastbil': lastbil})
    if ukendte:
        raise RuntimeError(f"circlek_ingo: ukendt brand-kode i Circle K's stamdata "
                           f"({'; '.join(ukendte[:5])}) - tag stilling til maerket i CIRCLEK_BRAND")
    nye = [] if priser is None else [_ren(p.get('name')) for k, p in priser.items() if k not in sr]
    CIRCLEK_SIDSTE.clear()
    CIRCLEK_SIDSTE.update({'uden_pris': list(uden_pris), 'kun_pris': nye,
                           'pris_api': None if priser is None else len(priser)})
    if len(uden_pris) > CIRCLEK_PRIS_SLAEK or len(nye) > CIRCLEK_PRIS_SLAEK:
        raise RuntimeError(f'circlek_ingo: stamdata og pris-API er uenige: {len(uden_pris)} '
                           f'bilstationer uden priser (fx {uden_pris[:3]}) og {len(nye)} '
                           f'prisanlaeg uden stamdata (fx {nye[:3]}) - behandles som en '
                           f'koerselsfejl, ikke som lukninger/aabninger')
    # Prisanlaeg uden stamdata udsendes ikke (se docstring); de staar i CIRCLEK_SIDSTE.
    out = _ret_kildefejl(_uniq(out))
    n = lambda m, lb: sum(1 for r in out if r['brand'] == m and r['lastbil'] == lb)
    for m, lb, lo, hi in (('Circle K', '', 180, 240), ('Circle K', 'ja', 15, 40), ('Ingo', '', 170, 230)):
        if not lo <= n(m, lb) <= hi:
            raise RuntimeError(f'circlek_ingo: {n(m, lb)} {m}{" lastbil" if lb else ""} (forventet '
                               f'{lo}-{hi}) - behandles som en koerselsfejl, ikke som '
                               f'lukninger/aabninger')
    return out


# Circle K's gadetekst findes ikke i DAR (efterproevet 01-10-2026 mod DAR og BBR). Vaerdien
# er vores raekkes adresse, LAEST FRA tankstationer_dk.csv; i alle 10 er det BBR-tank-
# bygningens (325) adresse eller naermeste DAR-adresse til Circle K's egen koordinat, som
# vores raekke deler. Noeglen er kildens tekst EFTER _ck_gade og er entydig inden for
# maerket. (17 Ingo-raekker har stadig kildens ikke-eksisterende tekst i CSV'en; de faar
# foerst en post her, naar raekken er rettet - ellers er koden og dataene uenige.)
KILDEFEJL.update({
    # INGO SEGGELUND: 'Hovedvej 55, Seggelund'; BBR-tankbygningen 19 m fra koordinaten
    ('Ingo', 'hovedvej 55'): {'street': 'Seggelund Hovedvej 55'},
    # CIRCLE K LIND: 'Hovedgaden 2 A, Lind'; BBR-tankbygningen 7 m
    ('Circle K', 'hovedgaden 2a'): {'street': 'Lind Hovedgade 2A'},
    # CIRCLE K HELSINGØR: nr. 26 findes ikke; BBR-tankbygningen er nr. 24, 14 m
    ('Circle K', 'kongevejen 26'): {'street': 'Kongevejen 24'},
    # CIRCLE K LAURIDS SKAUSGADE, HADERSLEV: nr. 21 findes ikke; BBR-tankbygningen er nr. 23
    ('Circle K', 'laurids skaus gade 21'): {'street': 'Laurids Skaus Gade 23'},
    # CIRCLE K MOTORVEJSCENTER HIMMERLAND: motorvejens kilometrering; BBR-tankbygningen
    ('Circle K', 'nordjyske motorvej 318'): {'street': 'Himmerland Vest 2'},
    # INGO HUNDIGE, WAVES STORCENTER: centernavnet; naermeste DAR-adresse 26 m
    ('Ingo', 'waves storcenter 13c'): {'street': 'Over Bølgen 13'},
    # INGO KASTRUP, AMAGER LANDEVEJ: nr. 177 findes ikke; BBR-tankbygningen 2 m
    ('Ingo', 'amager landevej 177'): {'street': 'Magle Alle 1A'},
    # TRUCKANLÆG HERNING: 'Hi-Park 33' findes ikke; naermeste DAR-adresse 34 m
    ('Circle K', 'hi-park 33'): {'street': 'Transportbuen 2'},
    # TRUCKANLÆG HØJE TÅSTRUP: 'Letland Alle 42' findes ikke; naermeste DAR-adresse 2 m
    ('Circle K', 'letland alle 42'): {'street': 'Estland Alle 3'},
    # TRUCKANLÆG SÆBY: 'Sæby Syd 1' findes ikke; naermeste DAR-adresse 7 m
    ('Circle K', 'sæby syd 1'): {'street': 'Trafikcenter Sæby Syd 14'},
})


# ---- OIL (etape 3, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker)
# ---- OIL! (etape 3, 01-10-2026: kaedens lovpligtige pris-API + stationsfolderen; DAR-punkter via dawa.py)
# ---------------------------------------------------------------- OIL! tank & go
# Bruger _dk_koord, _json, _map, _normal_gade_nr, _raw, _ret_kildefejl, _robots_tilladt, _text
# og _uniq fra retail_sources. KRAEVER pypdf til stationsfolderen: weekly-refresh.yml
# installerer den (den manglede indtil 02-10-2026, saa OIL! fejlede paa hver GitHub-koersel,
# mens den lokale proeve gik fint). refresh_retail koerer den som 'oil' (EJER ['OIL!']).
import collections as _collections
import datetime as _datetime
import json
import re
import string as _string
import unicodedata as _unicodedata
import urllib.parse

OIL_API = 'https://apim-fuel-prices-prod.azure-api.net/Oil-FuelPrices/prices'
OIL_FINDER = 'https://www.oil-tankstationer.dk/tankstationer-find-din-station/'
OIL_DOWNLOADS = 'https://www.oil-tankstationer.dk/nyheder-info/downloads-i-et-overblik/'
OIL_MIN = 60              # API og folder havde hver 71 stationer 01-10-2026; faerre = kilde- eller parserfejl
OIL_MAX_UDEN_PUNKT = 3    # stationer uden DAR-punkt, foer henteren giver op
OIL_MAX_UENIGE = 6        # stationer kun i API'et eller kun i folderen, foer henteren giver op
OIL_API_MAX_ALDER = 14    # dage: et pris-API der ikke er opdateret i to uger, er ikke en levende liste
OIL_PAR_M = 250           # API- og folderpost er samme station, hvis punkterne ligger saa taet


def _oil_api_poster():
    """Kaedens lovpligtige pris-API -> [{'navn', 'gade', 'postnr', 'by', 'lat', 'lon'}].

    Ét kald uden parametre giver alle stationer med station_id, station_name, address, gps og
    updated. Dokumentationen ('Oil-API-Dokumentation-V3.pdf', linket fra kaedens prisside:
    'Ønsker du adgang til vores lovpligtige API løsning ...') siger 'offentlig via Azure API
    Management - ingen subscription key nødvendig'. GPS'en bruges KUN til at parre og skille
    lige gode adresser ad, aldrig som punkt: Herfølge ligger 19,7 km forkert, Skive 35,6 km,
    Sæby 178 km (55.73 for 57.33), Varde 1,8 km (01-10-2026)."""
    if not _robots_tilladt(OIL_API):
        raise RuntimeError(f'OIL!: robots.txt forbyder nu {OIL_API}')
    d = _json(OIL_API, 60)
    if not isinstance(d, list) or len(d) < OIL_MIN:
        raise RuntimeError(f"OIL!: pris-API'et gav {len(d) if isinstance(d, list) else type(d).__name__} "
                           f"poster (forventet ~71)")
    datoer = [str(x.get('updated') or '')[:10] for x in d]
    nyeste = max((t for t in datoer if re.fullmatch(r'\d{4}-\d{2}-\d{2}', t)), default='')
    if not nyeste or (_datetime.date.today() - _datetime.date.fromisoformat(nyeste)).days > OIL_API_MAX_ALDER:
        raise RuntimeError(f"OIL!: pris-API'et er ikke opdateret siden {nyeste or '?'} - "
                           f"listen er ikke laengere levende")
    ud = []
    for x in d:
        # 'Bystævnevej 3, Bolbro, 5200 Odense V' · 'Apholmenvej 3  9900 Frederikshavn' (intet
        # komma) · 'Viborgvej 165, 8210 Århus V.' · 'Christian X´s vej 112' · 'Agerøvej 1 A'
        a = ' '.join(str(x.get('address') or '').replace('´', "'").replace('’', "'").split())
        m = re.search(r'(?:^|[\s,])(\d{4})\s+([^\d,][^,]*?)\.?$', a)
        gade, pn, by = (a[:m.start()].strip(' ,'), m.group(1), m.group(2).strip()) if m else (a, '', '')
        dele = [s.strip() for s in gade.split(',') if s.strip()]
        med_nr = [s for s in dele if re.search(r'[^\W\d_].*\s\d', s)]
        tal = re.findall(r'\d+(?:\.\d+)?', str(x.get('gps') or ''))
        la, lo = _dk_koord(*tal[:2]) if len(tal) >= 2 else (None, None)
        ud.append({'navn': ' '.join(str(x.get('station_name') or '').split()),
                   'gade': _normal_gade_nr(med_nr[0] if med_nr else gade),
                   'postnr': pn, 'by': by, 'lat': la, 'lon': lo})
    return ud


def _oil_folder_url():
    """Den aktuelle stationsfolder. Filnavnet skifter med hver udgave
    ('OIL-DK_Find-din-station_folder_2026-07.pdf'), saa linket laeses fra finder-siden
    ved hver koersel - og fra downloads-siden, hvis finderen holder op med at linke."""
    import html as _h
    for side in (OIL_FINDER, OIL_DOWNLOADS):
        if not _robots_tilladt(side):
            raise RuntimeError(f'OIL!: robots.txt forbyder nu {side}')
        h = _text(side, 60)
        links = {urllib.parse.urljoin(side, _h.unescape(u))
                 for u in re.findall(r'href="([^"]*find-din-station[^"]*\.pdf(?:\?[^"]*)?)"', h, re.I)}
        if links:
            # flere udgaver linket: den med det seneste aar-maaned i filnavnet
            return max(links, key=lambda u: (re.findall(r'(\d{4})-(\d{2})', u) or [('0', '0')])[-1])
    raise RuntimeError('OIL!: stationsfolderen (PDF) er hverken linket fra find-din-station '
                       'eller fra downloads-siden')


def _oil_pdf_tekst(b):
    try:
        import pypdf
    except ImportError:
        raise RuntimeError('OIL!: henteren kraever pypdf (pip install pypdf) til at laese '
                           'stationsfolderen') from None
    import io
    return '\n'.join((p.extract_text() or '') for p in pypdf.PdfReader(io.BytesIO(b)).pages)


def _oil_folder_poster(tekst):
    """Folderens tekst -> [(sted, gade, postnr, by, fodnote)].

    Hver station er tre linjer: stednavn, gade + husnr og 'DK-<postnr> <by>'. En stjerne
    efter byen henviser til en fodnote ('* Kun for OIL! firmakort kunder.'). Bryder
    tre-linje-moenstret (gade uden husnummer, sted med cifre), er layoutet aendret -
    saa fejler henteren hellere end at gaette."""
    linjer = [' '.join(l.split()) for l in tekst.splitlines()]
    linjer = [l for l in linjer if l]
    noter = {}
    for l in linjer:
        m = re.match(r'^(\*+)\s*(\S.*)$', l)
        if m:
            noter[m.group(1)] = m.group(2).rstrip('.')
    ud = []
    for i, l in enumerate(linjer):
        m = re.match(r'^DK-(\d{4})\s+(.*?)\s*(\*+)?$', l)
        if not m:
            continue
        sted, gade = (linjer[i - 2], linjer[i - 1]) if i >= 2 else ('', '')
        if not re.search(r'[^\W\d_].*\s\d', gade) or re.search(r'\d', sted) or sted.startswith('DK-'):
            raise RuntimeError(f'OIL!: folderens opbygning er aendret omkring {l!r} '
                               f'(sted {sted!r}, gade {gade!r})')
        ud.append((sted, gade, m.group(1), m.group(2).strip(), noter.get(m.group(3) or '', '')))
    return ud


def _oil_ord(s):
    """Vejnavn -> normaliserede ord: aeoeaa foer accenterne fjernes (ellers bliver 'Århus'
    til 'arhus'), forkortelser udskrevet som i dawa._FORK ('Ndr.' -> 'nordre')."""
    import dawa
    s = (s or '').lower().replace('æ', 'ae').replace('ø', 'oe').replace('å', 'aa')
    s = ''.join(c for c in _unicodedata.normalize('NFKD', s) if not _unicodedata.combining(c))
    fork = dict(dawa._FORK)
    return [fork.get(w, w) for w in re.findall(r'[a-z0-9]+', s)]


def _oil_et_tegn(x, y):
    """Hoejst én tastefejl mellem x og y (indsat, slettet, byttet eller ombyttet tegn)."""
    if x == y:
        return True
    if abs(len(x) - len(y)) > 1:
        return False
    if len(x) == len(y):
        d = [i for i in range(len(x)) if x[i] != y[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1
                               and x[d[0]] == y[d[1]] and x[d[1]] == y[d[0]])
    k, l = sorted((x, y), key=len)
    return any(k == l[:i] + l[i + 1:] for i in range(len(l)))


def _oil_samme_vej(a, b):
    """Er DAR-vejnavnet b en stavevariant af kildens a - ikke blot en vej der ligner?

    Godtager: samme bogstaver uden mellemrum/tegn ('Th. Brorsensvej' ~ 'Th. Brorsens Vej',
    'Nørre Allé' ~ 'Nørre Alle'), initialer ('Eli Christensens Vej' ~ 'E Christensens Vej')
    og én tastefejl i et ord paa mindst 5 tegn, hvis de tre foerste bogstaver er ens
    ('Sigrundsvej' ~ 'Sigrunsvej'). Afviser forskellige veje, som difflib >= 0,8 og
    dawa._ligner godtager: 'Torvegade'/'Storegade' (0,89), 'Østergade'/'Vestergade' (0,90),
    'Kirkevej'/'Birkevej' (0,88), 'Skolevej'/'Skovvej' (0,80)."""
    ta, tb = _oil_ord(a), _oil_ord(b)
    if not ta or not tb:
        return False
    if ''.join(ta) == ''.join(tb):
        return True
    if len(ta) != len(tb):
        return False

    def ord_ens(x, y):
        if x == y:
            return True
        k, l = sorted((x, y), key=len)
        if len(k) <= 2 and l.startswith(k):
            return True
        return len(k) >= 5 and x[:3] == y[:3] and _oil_et_tegn(x, y)
    return all(ord_ens(x, y) for x, y in zip(ta, tb))


def _oil_geokod(gade, pn):
    """Kildens adresse -> (DAR-post {vejnavn, husnr, postnr, postnrnavn, y, x}, metode).

    Ingen af kilderne har brugbare koordinater, saa stationen placeres paa DAR-adgangspunktet.
    I raekkefoelge:
      'dar'            vej + husnr + postnr findes eksakt i DAR
      'dar-vask'       Adressevasken kender adressen: eksakt/historisk ('Vestergade 1A' ->
                       'Hans Grams Gade 1A') eller en stavevariant af SAMME vej (_oil_samme_vej:
                       'Grundtvigs Allé' -> 'Grundtvigs Alle', 'Sigrundsvej' -> 'Sigrunsvej')
      'dar-vejnavn'    samme husnr i postnummeret paa en stavevariant af vejen
                       ('Eli Christensens Vej 1B' -> DAR 'E Christensens Vej 1B')
      'dar-familie'    husnummeret findes ikke, men familien goer ('Nørre Allé 12' -> 12A/12B):
                       familiens midtpunkt
      'dar-nabonummer' vejen findes, familien ikke ('Damhusvej 1B'): naermeste husnummer
                       paa vejen (hoejst 4 numre vaek)
    -> (None, grund) hvis intet holder. Et udfald i DAR/Adressevasken rejser DawaNede."""
    import dawa
    s = _normal_gade_nr((gade or '').replace('’', "'").replace('´', "'"))
    vej, nr = dawa.split_street(s)
    if not (vej and nr and re.fullmatch(r'\d{4}', pn or '')):
        return None, 'intet husnummer eller postnummer'
    hit = dawa._q(vejnavn=vej, husnr=nr, postnr=pn)
    if hit:
        return hit[0], 'dar'
    kat, a, kode, tekst = dawa.vask(f'{s}, {pn} {dawa.postnumre().get(pn, "")}'.strip())
    if kat is None:
        raise dawa.DawaNede(f'Adressevasken svarede ikke ({s}, {pn}): {tekst}')
    if a and a.get('vejnavn') and a.get('husnr') and \
            (kat == 'A' or (kat == 'B' and _oil_samme_vej(vej, a['vejnavn']))):
        hit = dawa._q(vejnavn=a['vejnavn'], husnr=a['husnr'], postnr=a.get('postnr') or pn)
        if hit:
            return hit[0], 'dar-vask'
    # husnummer-familien i postnummeret ('12', '12A' ... '12Z'); DAR kan ikke startsWith
    base = dawa._base(nr)
    dawa._postnumre_indlaes()
    pid = dawa._pn_nr.get(pn)
    if not (base and pid):
        return None, 'ukendt postnummer'
    fam = [base] + [base + c for c in _string.ascii_uppercase]
    noder = dawa._alle('DAR_Husnummer', '{' + f'status:{{in:{dawa.AKTIV}}}, postnummer:{{eq:"{pid}"}}, '
                       f'husnummertekst:{{in:{json.dumps(fam)}}}' + '}', dawa.HF)
    # Findes kildens vej i postnummeret, er det kun nummeret der er galt: hold dig til vejen.
    # Ellers kun en STAVEVARIANT af vejen - ikke 'den der ligner mest': med difflib >= 0,8
    # blev API'ets 'Torvegade 23, 3720' (Nexø har 3730) til 'Storegade 23, 3720 Aakirkeby',
    # 13 km fra stationen (testet 01-10-2026).
    paa_vejen = bool(dawa.on_street(vej, pn))
    veje = {}
    for x in dawa._mini(noder):
        if (x['vejnavn'] == vej) if paa_vejen else _oil_samme_vej(vej, x['vejnavn']):
            veje.setdefault(x['vejnavn'], []).append(x)
    if len(veje) > 1:
        return None, f'flertydigt vejnavn ({" / ".join(sorted(veje))})'
    if veje:
        vejnavn, xs = next(iter(veje.items()))
        eks = [x for x in xs if x['husnr'].upper() == nr.upper()]
        if eks:
            return eks[0], 'dar-vejnavn'
        midt = dict(xs[0], husnr=nr, y=sum(x['y'] for x in xs) / len(xs),
                    x=sum(x['x'] for x in xs) / len(xs))
        return midt, 'dar-familie'
    if paa_vejen:
        alle = dawa.on_street(vej, pn)
        tal = [(abs(int(dawa._base(c[1])) - int(base)), c) for c in alle if dawa._base(c[1])]
        if tal:
            d, c = min(tal, key=lambda t: (t[0], t[1][1]))
            if d <= 4:
                return {'vejnavn': c[0], 'husnr': c[1], 'postnr': c[2], 'postnrnavn': c[3],
                        'y': c[4], 'x': c[5]}, 'dar-nabonummer'
    return None, f'ikke i DAR ({tekst})'


def _oil_api_navn(n):
    """API'ets stationsnavn i CSV'ens stil: 'OIL! tank & go Vejle, Nord' -> 'Vejle (Nord)',
    'OIL! tank & go Horsens Centrum' -> 'Horsens (Centrum)'."""
    s = ' '.join(re.sub(r'^\s*OIL!?\s*tank\s*&\s*go\b', '', n or '', flags=re.I).split())
    m = re.match(r'^(.+?),\s*(.+)$', s) or re.match(r'^(.+?)\s+(Nord|Syd|Øst|Vest|Centrum|Midt)$', s)
    return f'{m.group(1)} ({m.group(2)})' if m else s


def oil():
    """OIL! tank & go ApS (CVR 36552816) fra kaedens EGNE lister: det lovpligtige pris-API
    (hvilke stationer der saelger braendstof i dag) og stationsfolderen (rene adresser).

    KILDER:
      * POPULATION: apim-fuel-prices-prod.azure-api.net/Oil-FuelPrices/prices - kaedens
        lovpligtige, aabne pris-API (dokumentation linket fra prissiden: 'Ønsker du adgang til
        vores lovpligtige API løsning ...'; 'ingen subscription key nødvendig'). Opdateres
        dagligt ('updated'), 71 stationer 01-10-2026. En station der lukker, holder op med at
        faa priser; en ny kommer med, saa snart den saelger braendstof.
      * ADRESSER: folderen 'OIL! Tankstationer i Danmark' (PDF), linket fra finder-siden og
        downloads-siden: /fileadmin/user_upload/dk/downloads-dk/OIL-DK_Find-din-station_folder_
        <aaaa-mm>.pdf ('Version 2 / 2026', oprettet 01-07-2026, 71 stationer). Har stednavn,
        gade, 'DK-<postnr> <by>' og fodnoten om firmakort - men er et oejebliksbillede, der
        kommer et par gange om aaret.
    Ingen af dem har brugbare koordinater: stationen placeres paa DAR-adgangspunktet for
    adressen (_oil_geokod), og 'geokode' paa hver raekke siger hvordan og fra hvilken kilde.
    API- og folderposter parres paa vej+husnr, saa paa DAR-punkt, saa paa API'ets GPS (begge
    inden for OIL_PAR_M) og til sidst paa postnummer, hvis der kun er én tilbage paa hver side.
    Af to adresser vinder den der findes mest direkte i DAR; er begge eksakte DAR-adresser og
    forskellige, den der ligger naermest API'ets GPS.
    Kun i API'et = ny station (navn fra API'et); den faar kun et punkt, naar adressen findes
    direkte i DAR ('dar'/'dar-vask') og API'ets GPS ikke ligger over 2 km derfra - ellers
    lat=None, saa refresh melder den uden at tilfoeje den. Kun i folderen = saelger ikke
    braendstof nu (lukket eller ikke aabnet) og udelades, saa vores raekke meldes som mulig
    lukning. Flere end OIL_MAX_UENIGE uenigheder i alt = fejl.

    ROBOTS (01-10-2026, laest efter RFC 9309, laengste match): www.oil-tankstationer.dk har
    'User-Agent: * / Allow: /' med bl.a. 'Disallow: /*?id=*' (TYPO3's 'non-realurl URLs').
    Finderens kort henter sine data fra /index.php?id=158&tx_oil_petrolstationlist[...]
    &type=89657201 - den rammes af '/*?id=*' og er FORBUDT og bruges ikke. Finder-siden,
    downloads-siden og /fileadmin/-PDF'en er tilladte. apim-fuel-prices-prod.azure-api.net
    svarer 404 paa robots.txt = ingen regler (RFC 9309 2.3.1.3). robots.txt tjekkes ved
    hver koersel for hver URL.

    EFTERPROEVET 01-10-2026: API'et og folderen har de samme 71 stationer (69 med samme vej
    og husnr; Sigrundsvej/Sigrunsvej og Industrivej 2/1 parres paa punktet). CVR 36552816 har
    73 aktive P-enheder (alle branche 473000) = de 71 + hovedkontoret (Andkærvej 26A, Vejle)
    + 'OIL! tank & go Hammelev' (Egemarken 1, start 10-04-2026; BBR's tankbygning dér har
    status 3 = sagsgrunddata, endnu ikke opfoert) - ingen af de to er i API'et eller
    folderen. Kaedens side /om-oil/oil-tank-go/ skriver '70 stationer i Danmark' (formentlig
    skrevet foer Kolding Syd aabnede 18-06-2026). Alle 71 genfindes inden for 150 m af vores
    71 OIL!-raekker (median 5 m), ingen lastbilraekker; 58 af 71 navne er identiske med vores.
    Seks par ligger 110-149 m fra hinanden. I fem af dem er det VORES pin (finderens gamle
    kortpin) der ligger skaevt: BBR-tankbygningen (325) staar ved DAR-punktet i Herning (0 m),
    Viborg (5 m), Rødekro (0-6 m) og Esbjerg V/Sædding Ringvej (31 m), og i Grindsted staar
    butiksbygningen paa Glentevej 3 14 m fra DAR-punktet, mens vores pin reverse-geokoder til
    Vestergade 68 (API'ets GPS ligger ved DAR-punktet i alle fem undtagen Rødekro). Hjørring
    (149 m) er uafgjort: ingen tankbygning ved nogen af punkterne.

    FAELDER:
      * API'ets GPS er ubrugelig som punkt (se _oil_api_poster), og dets tekst har fejl:
        'Nyborg' har Ringes adresse og omvendt, 'Torvegade 23, 3720 Nexø' (Nexø er 3730),
        'Sigrundsvej' (DAR: Sigrunsvej), 'Nordre Boulevard 203' (DAR: 203A). Derfor kommer
        navnet fra folderen og adressen fra den kilde DAR bekraefter.
      * Folderen har ogsaa fejl: Ølgod 'Industrivej 1' - API'et, CVR og vores raekke siger 2,
        og API'ets GPS ligger 20 m fra DAR-punktet for nr. 2 og 60 m fra nr. 1 (BBR: Industrivej
        2 er butiksbygningen fra 2020). Den eksakte adresse naermest GPS'en vinder.
      * Adresser der ikke er DAR-adresser: 'Eli Christensens Vej 1B' (DAR: E Christensens
        Vej), 'Nørre Allé 12' (kun 12A/12B; punktet er familiens midte, adressen kildens),
        'Damhusvej 1B' (findes ikke; punktet er Damhusvej 2, 52 m fra BBR-tankbygningen paa
        Vejlevej 307), 'Vordingborgvej 78 C-E' (-> 78C), Vojens 'Vestergade 1A' (omdoebt: Hans
        Grams Gade 1A).
      * En lignende vej er ikke samme vej: _oil_samme_vej godtager kun stavevarianter.
      * Randers NØ (Jomfruløkken 9, erhvervsomraade) har stjerne i folderen: 'Kun for OIL!
        firmakort kunder'. API'et har priser paa 95 E10, diesel og AdBlue der. Den returneres
        med 'kun_firmakort': True og lastbil='' - om den hoerer paa et offentligt kort, er en
        beslutning, ikke en teknisk fejl.
      * Navne: folderens stednavn ('Bolbro', 'Seden'), byen hvor den forlaenger stedet
        ('Aalborg' + 'Aalborg SV'). Gaar et navn igen (to i Vejle, Ribe, Horsens ...), bruges
        API'ets navn i CSV'ens stil ('Vejle (Syd)', 'Ribe (Centrum)'), saa navnene er entydige.
        API'ets navne bruges ikke alene: 'Nyborg' og 'Ringe' er byttet om dér.
      * Ingen af kilderne siger lastbil-only. En ny station kun i API'et faar lastbil='' -
        tjek den i haanden, foer den tilfoejes (refresh melder den som NY BUTIK).
      * Finderens detaljeside for Kolding (Syd) har 'Vonsildvej 105 A' og en pin 265 m nord for
        stationen; API, folder, CVR og BBR siger Peter Møllers Vej 1. Finderen er ikke kilde.
    Forventet: 71."""
    import dawa
    api = _oil_api_poster()
    url = _oil_folder_url()
    if not _robots_tilladt(url):
        raise RuntimeError(f'OIL!: robots.txt forbyder nu {url}')
    folder = _oil_folder_poster(_oil_pdf_tekst(_raw(url, 60)))
    if len(folder) < OIL_MIN:
        raise RuntimeError(f'OIL!: folderen {url} gav kun {len(folder)} stationer '
                           f'(forventet ~71) - layoutet er formentlig aendret')
    gA = _map(lambda x: _oil_geokod(x['gade'], x['postnr']), api, 6)
    gF = _map(lambda p: _oil_geokod(p[1], p[2]), folder, 6)

    # Par API -> folder, én-til-én. (1) Samme vej + husnr, hvis noeglen er entydig i begge
    # lister (postnr ignoreres - API'et skriver 3720 for Nexø). (2) DAR-punkterne. (3) API'ets
    # GPS mod folderens DAR-punkt. Naermeste par foerst.
    def noegle(gade):
        vej, nr = dawa.split_street(_normal_gade_nr(gade))     # '78 C-E' -> '78C' i begge
        return (''.join(_oil_ord(vej)), nr.upper()) if vej and nr else None
    kA, kF = [noegle(x['gade']) for x in api], [noegle(p[1]) for p in folder]
    par = {i: kF.index(k) for i, k in enumerate(kA) if k and kA.count(k) == 1 and kF.count(k) == 1}

    def naermest(punkt):
        brugt = set(par.values())
        P = sorted((dawa.hav(*punkt(i), gF[j][0]['y'], gF[j][0]['x']), i, j)
                   for i in range(len(api)) if i not in par and punkt(i)
                   for j in range(len(folder)) if j not in brugt and gF[j][0])
        for d, i, j in P:
            if d <= OIL_PAR_M and i not in par and j not in brugt:
                par[i] = j
                brugt.add(j)
    naermest(lambda i: (gA[i][0]['y'], gA[i][0]['x']) if gA[i][0] else None)
    naermest(lambda i: (api[i]['lat'], api[i]['lon']) if api[i]['lat'] is not None else None)
    # (4) Én tilbage paa hver side i samme postnummer: samme station med tekstfejl i begge.
    rest_a = _collections.defaultdict(list)
    for i in range(len(api)):
        if i not in par:
            rest_a[api[i]['postnr']].append(i)
    rest_f = _collections.defaultdict(list)
    for j in range(len(folder)):
        if j not in par.values():
            rest_f[folder[j][2]].append(j)
    for pn, ii in rest_a.items():
        if len(ii) == 1 and len(rest_f.get(pn, [])) == 1:
            par[ii[0]] = rest_f[pn][0]
    kun_api = [api[i]['navn'] for i in range(len(api)) if i not in par]
    kun_folder = [f'{p[0]} ({p[1]})' for j, p in enumerate(folder) if j not in par.values()]
    if len(kun_api) + len(kun_folder) > OIL_MAX_UENIGE:
        raise RuntimeError(f"OIL!: pris-API'et og folderen er uenige om {len(kun_api) + len(kun_folder)} "
                           f"stationer (kun API: {kun_api[:4]}; kun folder: {kun_folder[:4]}) - "
                           f"en af kilderne er formentlig i stykker")

    navne = dawa.postnumre()
    rang = {'dar': 0, 'dar-vask': 1, 'dar-vejnavn': 2, 'dar-familie': 3, 'dar-nabonummer': 4}
    out = []
    for i, x in enumerate(api):
        j = par.get(i)
        kand = [(gA[i][0], gA[i][1], x['gade'], x['postnr'], 'api', 0)]
        if j is not None:
            kand.append((gF[j][0], gF[j][1], folder[j][1], folder[j][2], 'folder', 1))

        def vaerdi(k):
            h, metode, _, _, _, orden = k
            if not h:
                return (9, 0, orden)
            dg = dawa.hav(h['y'], h['x'], x['lat'], x['lon']) if x['lat'] is not None else 0
            return (rang.get(metode, 8), dg if metode == 'dar' else 0, orden)
        h, metode, gade, pn, kilde, _ = min(kand, key=vaerdi)
        if j is not None:
            sted, _, _, by, note = folder[j]
            if by.lower().startswith(sted.lower()) and len(by) > len(sted):
                sted = by                                   # 'Aalborg' + 'Aalborg SV'
        else:
            sted, by, note = _oil_api_navn(x['navn']), x['by'], ''   # ny station: kun i API'et
            # Kun API'ets tekst bag sig: placer den kun, naar adressen findes direkte i DAR og
            # API'ets GPS ikke modsiger den med over 2 km. 'Østergade 49C' med et forkert
            # postnr lander ellers paa naboens Østergade i en anden by ('dar-nabonummer').
            # En ny station uden punkt bliver en INFO-linje i refresh, ikke en ny raekke.
            dg = dawa.hav(h['y'], h['x'], x['lat'], x['lon']) if h and x['lat'] is not None else 0
            if h and (metode not in ('dar', 'dar-vask') or dg > 2000):
                h, metode = None, f'ikke placeret: kun i API\'et, {metode}, API-GPS {dg:.0f} m fra adressen'
        r = {'brand': 'OIL!', 'name': f'OIL! tank & go {sted}',
             'street': _normal_gade_nr(gade.replace('’', "'").replace('´', "'")), 'postnr': pn,
             'by': navne.get(pn) or by,
             'lat': None, 'lon': None, 'lastbil': '', 'kun_firmakort': 'firmakort' in note.lower(),
             'geokode': f'{metode} ({kilde})' if h else metode, '_api_navn': x['navn']}
        if h:
            if metode != 'dar-nabonummer':     # nabonummeret giver kun punktet, ikke adressen
                r['street'] = f"{h['vejnavn']} {h['husnr']}"   # familie: kildens nr
            r['postnr'] = str(h.get('postnr') or pn)
            r['by'] = h.get('postnrnavn') or r['by']
            r['lat'], r['lon'] = round(h['y'], 6), round(h['x'], 6)
        out.append(r)

    # API'et kan liste samme station to gange (to station_id'er): samme adresse = én raekke
    set_, ud = set(), []
    for r in out:
        k = (r['street'].lower(), r['postnr'])
        if k not in set_:
            set_.add(k)
            ud.append(r)
    # Entydige navne: et navn der gaar igen (folderens 'Vejle' x 2), faar API'ets navn i
    # CSV'ens stil; er det stadig ikke entydigt, vejnavnet i parentes.
    def med_vej(r):
        vej = re.sub(r'\s+\S*\d\S*$', '', r['street'])
        return f"{r['name']} ({vej})"
    for trin in (lambda r: f"OIL! tank & go {_oil_api_navn(r['_api_navn'])}", med_vej):
        tael = _collections.Counter(r['name'] for r in ud)
        for r in ud:
            if tael[r['name']] > 1:
                r['name'] = trin(r)
    for r in ud:
        del r['_api_navn']
    uden = [r for r in ud if r['lat'] is None]
    if len(uden) > OIL_MAX_UDEN_PUNKT:
        raise RuntimeError(f'OIL!: {len(uden)} af {len(ud)} adresser fandtes ikke i DAR '
                           f'(fx {uden[0]["street"]}, {uden[0]["postnr"]}: {uden[0]["geokode"]})')
    return _ret_kildefejl(_uniq(ud))


# ---- Shell (etape 3, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker)
# ---- Shell (etape 3, 01-10-2026: kaedens egen stationsliste, find.shell.com)
# Skrevet til retail_sources.py (hjaelperne er dér). I sources.py: tilfoej foerst
#   from retail_sources import _text, _dk_koord, _ren, _pages, _robots_tilladt, \
#       KILDEFEJL, _ret_kildefejl, _afst_m
# Navnet er shell_tank() og IKKE shell(): sources.shell() findes og bruges af
# reconcile.py (adresse-afstemning og logo-klassifikation), som venter dens format.
SHELL_LAND = 'https://find.shell.com/dk/fuel/locations/da_DK'
SHELL_FORVENTET = (195, 235)          # 01-10-2026: 214 (202 bil + 12 lastbil)
_SHELL_LASTBIL = {'adblue_truck', 'hgv_lane', 'truckport', 'high_speed_diesel_pump'}
# Et 'anlaeg' uden braendstofdata, der hedder sådan, er en butik/vask/cafe (Shell fører
# 'Express Butik Niels B' som eget anlaeg 24 m fra tankanlaegget).
_SHELL_IKKE_TANK = re.compile(r'\b(BUTIK|SHOP|KIOSK|CAF[EÉ]|VASK|WASH)', re.I)
SHELL_ANNEKS_M = 60      # anlaeg uden braendstofdata saa taet paa et tankanlaeg = anneks
SHELL_SOESTER_M = 30     # to anlaeg med forskellig vej/postnr saa taet = kopieret pin

# Kendte fejl i Shells EGNE koordinater. Noegle og format som KILDEFEJL; koordinaterne
# er LAEST FRA tankstationer_dk.csv 01-10-2026 og efterproevet mod DAR, BBR og HK's
# egne pins (hk-hornsyld.dk/find-tankstation, de tidligere HK Benzin-anlaeg).
# Fem af dem er samme fejl: Shell har givet et anlaeg et SOESTERANLAEGS koordinat.
# (Genkontrolleret af en skeptiker 01-10-2026: alle seks raekker staar 0-7 m fra
# DAR-punktet for Shells egen adresse og 4-38 m fra tankbygningen/-tanken; OSM og
# HK's pins er enige, Shells raa pins staar paa soesteranlaeggene.)
KILDEFEJL.update({
    # SHELL EXPRESS SUNDS: Shells punkt er SHELL EXPRESS LUNDs (12 m fra Lunds, 59 km
    # fra Sunds). Raekken staar 0 m fra DAR-punktet og 4 m fra BBR-tankbygningen (325).
    ('Shell', 'sunds hovedgade 24'): {'lat': 56.201863, 'lon': 9.017779},
    # SHELL EXPRESS FAABORG (Årre): Shells punkt er identisk med SHELL EXPRESS
    # KOLLEMORTENs (50 km vaek). Raekken: 0 m fra DAR, 13 m fra BBR-tankbygningen.
    ('Shell', 'faaborgvej 49'): {'lat': 55.586326, 'lon': 8.741098},
    # SHELL EXPRESS HOVEN: Shells punkt er SHELL EXPRESS STRUERs (begge 'Bredgade';
    # 72 km vaek). Raekken: 0 m fra DAR, 6 m fra HK's pin, 32 m fra en aktiv 40.000 l-
    # tank til mineralske olieprodukter (BBR teknisk anlaeg, 2001) paa Bredgade 10.
    ('Shell', 'bredgade 10'): {'lat': 55.850582, 'lon': 8.759696},
    # SHELL EXPRESS BARRIT: Shells punkt er SHELL EXPRESS HORNSYLDs (6,2 km vaek).
    # Raekken: 0 m fra DAR, 10 m fra HK's pin, 38 m fra BBR-tankbygningen (nr. 167).
    ('Shell', 'barrit langgade 169'): {'lat': 55.707292, 'lon': 9.903668},
    # SHELL HEDEHUSENE ROSKILDEVEJ: Shells punkt er HOVEDGADEN 482's (2 m derfra,
    # 1,2 km fra Roskildevej 335) - samme fejl som 08-09-2026 (REFRESH.md). Raekken:
    # 0 m fra DAR, 25 m fra BBR-tankbygningen.
    ('Shell', 'roskildevej 335'): {'lat': 55.650971, 'lon': 12.221417},
    # SHELL CRT KOLDING: Shells punkt ligger 172 m mod vest, 83 m fra Clevers ladehub
    # paa Kokholm 4A. Raekken: 7 m fra DAR-punktet for Kokholm 8 og 10 m fra en
    # 100.000 l DIESELtank (BBR teknisk anlaeg, indhold 13 = diesel, 2020) paa nr. 8.
    ('Shell', 'kokholm 8'): {'lat': 55.532769, 'lon': 9.475221},
})


def _shell_app(h):
    """find.shell.com er en Inertia-app: sidens data ligger i data-page="app"-JSON."""
    m = re.search(r'data-page="app"[^>]*>\s*(\{.*?\})\s*</script>', h, re.S)
    if not m:
        raise ValueError('data-page="app" ikke fundet')
    return json.loads(_html.unescape(m.group(1)))


def _shell_stort(s):
    """'RANDERS NV' -> 'Randers NV', 'GL. KØGE LANDEVEJ 168' -> 'Gl. Køge Landevej 168'.
    Kun tekst der staar HELT med versaler roeres; Shells blandede tekst er urort."""
    s = _ren(s).strip(' ,')
    if not s or s != s.upper():
        return s
    return re.sub(r'\b(Nv|Sv|Nø|Sø)\b', lambda m: m.group(1).upper(), s.title())


def _shell_vej(r):
    """Vejnavnet uden husnummer, til soester-vagten: 'Bredgade 10' -> 'bredgade'."""
    return re.sub(r'\s*\d.*$', '', (r.get('street') or '')).strip().lower()


_SHELL_CRAWL = {}        # ét gennemloeb af find.shell.com pr. koersel, delt af shell_tank og shell_recharge


def _shell_crawl(hvem):
    """Landesiden -> 169 bysider -> én stationsside pr. anlaeg paa find.shell.com.
    -> (stationer {id: byside-post}, st_urls {id: stationsside}, detaljer {stationsside: location}).

    Flyttet ud af shell_tank 13-10-2026, da shell_recharge kom til: de to hentere laeser de samme
    ~385 sider, og resultatet gemmes for koerslen, saa siden kun gennemgaas én gang. Et mislykket
    gennemloeb gemmes ikke (naeste henter proever selv). `hvem` staar foerst i fejlbeskederne.
    Vagterne er shell_tanks: ALLE by- og stationssider skal lykkes, og ingen byside maa vise
    faerre anlaeg end landesidens 'count' - en manglende side er manglende stationer og dermed
    falske lukninger."""
    if 'ud' in _SHELL_CRAWL:
        return _SHELL_CRAWL['ud']

    def _tjek(u):
        if not _robots_tilladt(u):
            raise RuntimeError(f'{hvem}: find.shell.com/robots.txt forbyder {u} (eller kunne ikke '
                               f'laeses) - stopper')
        return u

    top = _shell_app(_text(_tjek(SHELL_LAND)))
    byer = top['props']['geographicListProps']['locations']
    by_urls = [_tjek('https://find.shell.com' + b['link']) for b in byer]
    antal = {u: b.get('count') for u, b in zip(by_urls, byer)}
    sider = _pages(by_urls, lambda h, u: (u, _shell_app(h)['props']['stationListProps']['locations']))
    if {u for u, _ in sider} != set(by_urls):
        raise RuntimeError(f'{hvem}: {len(set(by_urls) - {u for u, _ in sider})} af '
                           f'{len(by_urls)} bysider uden data - AFBRYDER frem for at svare halvt')
    korte = [u for u, liste in sider if isinstance(antal.get(u), int) and len(liste) < antal[u]]
    if korte:
        raise RuntimeError(f'{hvem}: {len(korte)} bysider viser faerre anlaeg end landesidens '
                           f'count (fx {korte[0]}) - bladres der nu? AFBRYDER')
    stationer = {}
    for _, liste in sider:
        for x in liste:
            stationer.setdefault(str(x['id']), x)

    st_urls = {sid: _tjek('https://find.shell.com' + x['link']) for sid, x in stationer.items()}

    def _detalje(h, u):
        # En side UDEN location-data skal kaste, saa _pages proever den igen. Foer gav den
        # (u, None), som er sandt, saa der kom intet nyt forsoeg, og vagten nedenfor
        # afbroed hele Shell for én forbigaaende tom side (EXPRESS VIBY J, 01-10-2026;
        # siden svarede fint minutter efter).
        loc = _shell_app(h)['props'].get('location')
        if not loc:
            raise ValueError('stationssiden har ingen location-data')
        return u, loc
    detaljer = {u: d for u, d in _pages(list(st_urls.values()), _detalje)}
    mangler = [sid for sid, u in st_urls.items() if not detaljer.get(u)]
    if mangler:
        raise RuntimeError(f'{hvem}: {len(mangler)} stationssider uden data (fx id {mangler[0]}) '
                           f'- AFBRYDER frem for at svare halvt')
    _SHELL_CRAWL['ud'] = (stationer, st_urls, detaljer)
    return _SHELL_CRAWL['ud']


def shell_tank():
    """Shell (DCC Energi driver Shell i DK) fra kaedens EGEN stationsfinder find.shell.com.

    Kilde: landesiden find.shell.com/dk/fuel/locations/da_DK -> 170 bysider
    (props.geographicListProps.locations, med 'count' pr. by) -> stationerne
    (props.stationListProps.locations: id, navn, adresse, logo_url) -> én stationsside
    pr. anlaeg (props.location: lat/lng, fuels, fuel_pricing, amenities, ev_charging,
    site_status, country_code). Siderne er Inertia-apps med data i data-page="app".
    01-10-2026: 216 anlaeg; bysidernes 'count' summer til 216 = antal unikke id'er
    (hoejst 5 pr. by, ingen bladring). DCC Energi skrev 02-03-2026, at HK-koebet
    giver '216 bemandede og ubemandede tankstationer'; siden er Hundige revet ned
    (BBR 04-03-2026), og et af de 21 HK-anlaeg staar endnu ikke i finderen.
    ~390 kald, ca. 1 min med 8 traade. robots.txt (find.shell.com) er tom - kun en
    kommentar - og tjekkes ved hver koersel. (Shells andre kort-vaerter,
    shellretaillocator/shellfleetlocator.geoapp.me, svarer 403 paa robots.txt og
    bruges IKKE; fleetlocatoren paa shell.dk/find-station er desuden Shell Card-
    accept, dvs. partnerstationer, ikke Shell-maerket.)

    VERIFIKATION 01-10-2026: 214 anlaeg mod vores 213 Shell-raekker (202 + 11 lastbil).
    Bil 202/202 og lastbil 11/12 matchet inden for 150 m (naermeste par, efter
    KILDEFEJL); kun kilden har Shell Truck Recharge City, Horsens (se FAELDER).
    Shells navne ER CSV'ens navne: 212 af de 213 raekker har et kildeanlaeg med samme
    navn, 210 af dem 0 m fra hinanden (Port of Aarhus 47 m, Padborg Nord 112 m). Den
    sidste er Express Butik Niels B (se nedenfor). Lastbil-markeringen er ens paa alle
    212. Listen er AKTUEL: den har Kildebjerg Nord/Syd og Tuelsø Syd (DCC fra
    1/1-2026) og de 20 konverterede HK-anlaeg, og ingen af de lukkede Shell-P-enheder
    i cvr_tjek.KENDTE_MANGLER (Hundige, Aarhus N, CRT Olievej, CRT Lejrvejen,
    Karrebaekvej -> Uno-X). OSM's 41 'Shell'-punkter uden kildeanlaeg (data 31-05-2026)
    er forældet OSM: 40 staar hoejst 57 m fra en raekke med et andet maerke (Uno-X 26,
    Ingo 8, Go'on 3, Circle K 2, OK 1), det sidste paa det nedrevne Hundige-anlaeg.
    NB: 210 af vores raekker har Shells EGNE koordinater, saa et 0 m-match beviser
    kun, at CSV'en kom herfra - ikke at punktet er rigtigt (se FAELDER).

    KATEGORI efter Shells STAMDATA, ikke efter navn eller afstand:
      * braendstof = 'fuels'. Kun naar 'fuels' er TOM, bruges noeglerne i
        'fuel_pricing.prices': SHELL EXPRESS ALLINGÅBRO og SKOVLUND (konverterede
        HK Benzin-anlaeg) har tom 'fuels', men live literpriser paa benzin og diesel.
        Omvendt maa priserne IKKE overtrumfe en udfyldt 'fuels': Shell CRT
        Svenstrup har fuels = diesel + HVO, men prislisten naevner ogsaa benzin -
        med foreningsmaengden blev lastbilanlaegget til en bilstation.
      * ren EV = logo destination-charging-ev, eller hverken benzin eller diesel men
        ladning (ladekoder eller 'ev_charging'). Rammer SHELL RECHARGE AALBORG ØST
        (300 kW, staar i superladere) og 'Express Butik Niels B' - butikken paa
        Niels Bohrs Allé 148, som Shell fører som eget anlaeg: ingen braendstof,
        ingen priser, kaffe/mad og 2 x 300 kW. Selve tankanlaegget dér er
        'EXPRESS NIELS B ODENSE' (24 m fra butikken); vores raekke har butikkens
        navn og punkt og matcher det paa afstand.
      * lastbil ('ja') = diesel uden benzin OG lastbil-tegn (adblue_truck, hgv_lane,
        truckport, high_speed_diesel_pump) eller CRT/TRUCK i navnet: de 9 Shell CRT
        (Commercial Road Transport), TRUCKSTOP - PORT OF AARHUS, Shell CRT Padborg
        Nord og Shell Truck Recharge City. hgv_lane ALENE er ikke nok - 96 bil-
        stationer har det.
      * INGEN braendstofdata (hverken 'fuels' eller prisnoegler) og ingen ladning:
        beholdes kun som bilstation, naar navnet ikke er en butik/vask/cafe OG der
        ikke staar et Shell-tankanlaeg paa samme vej og postnr inden for
        SHELL_ANNEKS_M (efter KILDEFEJL).
        Rammer i dag kun SHELL EXPRESS SUNDS (konverteret HK-anlaeg; logo
        conventional-fuel-site, BBR-tankbygning og CVR-P-enhed 'H.K Olie, Sunds' paa
        adressen). Uden de to vagter ville butikken paa Niels Bohrs Allé blive en
        'ny' bilstation 24 m fra tankanlaegget den dag, Shell fjerner dens ladedata.
        Kun gas/brint (LNG/CNG/H2, findes ikke i DK i dag) -> udeladt.
      * site_status skal vaere 'Active' (alle 216 er det; feltet kan altsaa ikke
        melde lukninger). open_status 'closed'/'unknown' er IKKE lukket - det er
        aabningstiden netop nu (SHELL NIBE aabner kl. 12).

    FAELDER
      * Shells koordinater er IKKE altid stationens: seks rettes i KILDEFEJL ovenfor,
        fem af dem med et soesteranlaegs punkt (Sunds/Lund, Faaborg/Kollemorten,
        Hoven/Struer, Barrit/Hornsyld, Hedehusene Roskildevej/Hovedgaden). Uden dem:
        6 falske 'nye' + 6 falske lukninger paa ren afstand, og 6 KOORD-AFVIGELSER
        (172 m - 72 km) i refresh_retail's navnematch hver uge. Soesterfejlen ramte 4
        af de 20 HK-konverteringer i 2026 - den kommer igen ved naeste konvertering.
        Derfor SOESTER-VAGTEN: to anlaeg inden for SHELL_SOESTER_M med forskelligt
        vejnavn eller postnr AFBRYDER koerslen (efter KILDEFEJL) med begge navne, saa
        en kopieret pin aldrig tilfoejes som en ny raekke oven i soesterens.
      * Flere Shell-pins er forkerte i BAADE kilden og CSV'en (raekkerne kom herfra),
        og de rettes derfor IKKE her - KILDEFEJL-koordinater skal kunne findes i CSV'en:
        SHELL EXPRESS RÅSTED, SHELL RYOMGÅRD, SHELL TØRRING og SHELL VORUP staar
        127-141 m VEST for anlaegget (DAR-punkt, BBR 325/tanke, CVR-P-enhed og OSM er
        enige; samme forskydning, ca. 0,0022 grader laengde). SHELL KILDEBJERG NORD
        staar paa den forkerte side af E20, 55 m fra Syd-anlaeggets tankbygning og
        209 m fra sit eget (Fynske Motorvej 532A); SYD staar ca. 75 m fra 531A.
        Rettes CSV'en, skal NORD ogsaa i KILDEFEJL (209 m > 150 m); de andre er under
        150 m og matcher uden.
      * Shells postnumre og bynavne er ofte skaeve ('ÅLBORG', 'TÅSTRUP', 'GIve', 6710
        for Hjerting) - adressen SKAL gennem dawa.normalize_one (DAR); koordinaten
        afgoer.
      * gaden kan have et lokalitetsled efter komma ('KØBENHAVNSVEJ 302, ØRSLEV',
        'VORDINGBORGVEJ 424,DALBY BORUP') - kun leddet foer kommaet er vej + nr.
      * Shell Truck Recharge City deler grund med CIRCLE K RECHARGE CITY (vores
        bil-raekke, Kai Lindbergs Vej 2A, 26 m): Shells lastbilpumpe er et eget anlaeg
        i Shells stamdata (diesel + GTL, adblue_truck, truckport) - ingen dublet.
        Recharge City's truckdieselanlaeg (aabnet 15-01-2024) har fire udbydere -
        Shell, OK, Circle K og IDS - og OSM har dem som fire pumper (hgv=designated);
        Shells staar 46 m fra Shells pin ved BBR-bygningen paa Kai Lindbergs Vej 2B.
        Shells 'Kai Lindbergs Vej 12' findes ikke i DAR.
      * ALLE by- og stationssider skal lykkes, og ingen byside maa vise faerre anlaeg
        end landesidens 'count' (det ville vaere bladring eller en afkortet side): en
        manglende side er manglende stationer og dermed falske lukninger, saa
        henteren afbryder hellere end at svare halvt.

    Forventet: 214 (202 bil + 12 lastbil)."""
    stationer, st_urls, detaljer = _shell_crawl('Shell')

    out = []
    for sid, x in stationer.items():
        d = detaljer[st_urls[sid]]
        if (d.get('country_code') or 'DK').upper() != 'DK':
            continue
        if (d.get('site_status') or '').lower() != 'active':
            continue
        fuels = set(d.get('fuels') or []) or set((d.get('fuel_pricing') or {}).get('prices') or {})
        benzin = {f for f in fuels if 'gasoline' in f or 'unleaded' in f or '98' in f}
        diesel = {f for f in fuels if 'diesel' in f or 'hvo' in f or f == 'gtl'}
        el = {f for f in fuels if 'recharge' in f or 'electric' in f}
        logo = (x.get('logo_url') or '').rsplit('/', 1)[-1]
        if logo.startswith('destination-charging') or \
                (not (benzin or diesel) and (el or d.get('ev_charging'))):
            continue                                  # ren ladelokation (evt. med butik)
        if fuels and not (benzin or diesel):
            continue                                  # kun gas/brint: ikke dette lag
        navn = _ren(x.get('name') or d.get('name'))
        if not fuels and _SHELL_IKKE_TANK.search(navn):
            continue                                  # butik/vask/cafe som eget 'anlaeg'
        lastbil = bool(diesel and not benzin and
                       (_SHELL_LASTBIL & set(d.get('amenities') or [])
                        or re.search(r'\b(CRT|TRUCK)', navn, re.I)))
        # bysidens format: 'gade[, lokalitet]\npostnr\nby\nDK'
        dele = [p.strip() for p in (x.get('formatted_address') or '').split('\n')]
        pn = next((p for p in dele[1:] if re.fullmatch(r'\d{4}', p)), '')
        i = dele.index(pn) if pn else -1
        lat, lon = _dk_koord(d.get('lat'), d.get('lng'))
        out.append({'brand': 'Shell', 'name': navn,
                    'street': _shell_stort(dele[0].split(',')[0]),
                    'postnr': pn, 'by': _shell_stort(dele[i + 1]) if 0 < i < len(dele) - 1 else '',
                    'lat': lat, 'lon': lon, 'lastbil': 'ja' if lastbil else '',
                    '_uden_data': not fuels})
    lo, hi = SHELL_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'Shell: {len(out)} anlaeg, forventet {lo}-{hi} - AFBRYDER')
    out = _ret_kildefejl(out)

    # Anlaeg uden braendstofdata ved et Shell-tankanlaeg paa SAMME vej og postnr er et
    # anneks (butik/vask), ikke en station. Foerst EFTER KILDEFEJL, og kun paa samme
    # vej: Sunds' raa pin staar 12 m fra Lund (Silkeborgvej) - det er en kopieret pin,
    # som soester-vagten nedenfor skal melde, ikke et anneks der skal forsvinde.
    tank = [r for r in out if not r['_uden_data'] and r['lat'] is not None]
    out = [r for r in out if not (r['_uden_data'] and r['lat'] is not None and any(
        _afst_m(r['lat'], r['lon'], t['lat'], t['lon']) <= SHELL_ANNEKS_M
        and _shell_vej(r) == _shell_vej(t) and r['postnr'] == t['postnr'] for t in tank))]

    # SOESTER-VAGT: to anlaeg paa samme punkt med forskellig vej eller postnr er en
    # kopieret pin (fire af de 20 HK-konverteringer fik én i 2026). Den skal i KILDEFEJL
    # med raekkens efterproevede koordinat - ellers tilfoejer refresh_retail anlaegget
    # oven i soesteren med soesterens adresse.
    med = [r for r in out if r['lat'] is not None]
    soestre = []
    for j, a in enumerate(med):
        for b in med[j + 1:]:
            dd = _afst_m(a['lat'], a['lon'], b['lat'], b['lon'])
            if dd <= SHELL_SOESTER_M and (_shell_vej(a) != _shell_vej(b) or a['postnr'] != b['postnr']):
                soestre.append(f"{a['name']} ({a['street']}, {a['postnr']}) / "
                               f"{b['name']} ({b['street']}, {b['postnr']}) {dd:.0f} m")
    if soestre:
        raise RuntimeError(f'Shell: {len(soestre)} par af anlaeg har samme pin men forskellig '
                           f'adresse - kopieret koordinat i Shells data; ret i KILDEFEJL '
                           f'(efterproevet mod DAR/BBR) foer naeste koersel: ' + '; '.join(soestre))
    for r in out:
        r.pop('_uden_data', None)
    return out



# ---- Q8_F24 (etape 3, 01-10-2026: bygget af en efterforsker; skeptikeren blev afbrudt, saa
#      paastandene er efterproevet i hovedsessionen mod kaedens raadata, CVR, BBR, OSM og Wayback)
# ---- Q8 og F24. Kraever _robots_tilladt og _dk_postnr fra Normal-blokken.
Q8_F24_URLS = ('https://www.f24.dk/find-station/', 'https://www.q8.dk/find-station/')
Q8_F24_NETVAERK = ('Q8', 'F24')   # kaedens egne net; q8.dk viser ogsaa Shell og Shell Express (17-11-2026)
# Rigtigt braendstof. FUEL_WITH_APP er en betalingsmaade, FUEL_AD_BLUE_* er AdBlue.
_Q8_BENZIN = ('FUEL_GO_EASY_95', 'FUEL_GO_EASY_98_EXTRA')
_Q8_LASTBIL = ('FUEL_GO_EASY_DIESEL_HIGH_SPEED', 'FUEL_AD_BLUE_TRUCK')


def _q8_f24_liste(url):
    """Stationslisten paa en find-station-side -> liste af dicts.

    To formater. Indtil oktober 2026 stod listen som JSON direkte i HTML'en ("stations": [...] med
    postalCode, latitude/longitude og allServices). f24.dk er fra senest 02-11-2026 Next.js
    (app-router): listen ligger i RSC-payloaden (_flight), og hver post er kortere - id, name,
    network, street, city, position {lat, lng}, stationType og genericTags (FUEL, WASH, CHARGE ...),
    uden postnummer og uden de detaljerede tags. Den ugentlige koersel 02-11-2026 fejlede paa det
    (q8_f24 og q8_ladere). q8.dk havde 04-11-2026 stadig det gamle format."""
    if not _robots_tilladt(url):
        raise RuntimeError(f'q8_f24: robots.txt forbyder nu {url} - henter ikke')
    h = _text(url, 90)
    for tekst in (h, _flight(h)):
        m = re.search(r'"stations"\s*:\s*\[', tekst)
        if m:
            return json.loads(_balanced(tekst, tekst.index('[', m.start()), '[', ']'))
    raise RuntimeError(f'q8_f24: "stations" findes ikke paa {url} - siden er lavet om')


def _q8_f24_stationer():
    """Q8's og F24's stationer fra begge sider, flettet paa id -> {id: post}.

    f24.dk er den nyeste (se q8_f24): dens vaerdier vinder - ogsaa koordinaten, som det nye format kun har
    som position {lat, lng} - og q8.dk udfylder de felter, f24.dk's nye format ikke har (postalCode,
    allServices). 04-11-2026 var de to siders koordinater ens (0 m paa alle 244). Afviger siderne med mere
    end 10 stationer, er en af dem i stykker: AFBRYDER.

    Kun Q8- og F24-stationer (Q8_F24_NETVAERK): q8.dk's finder viste 17-11-2026 ogsaa 217 Shell- og Shell
    Express-stationer (network 'Shell'/'ShellExpress', id 'shell-<nr>'), som f24.dk ikke har; uden filteret
    afbroed vagten baade q8_f24 og q8_ladere (prøvekørslen 17-11-2026), og Shells stationer hentes af shell_tank."""
    lister = [[x for x in _q8_f24_liste(u) if x.get('network') in Q8_F24_NETVAERK] for u in Q8_F24_URLS]
    ids = [{str(x.get('id')) for x in l} for l in lister]
    if len(ids[0] ^ ids[1]) > 10:
        raise RuntimeError(f'q8_f24: f24.dk har {len(ids[0])} og q8.dk {len(ids[1])} stationer, '
                           f'{len(ids[0] ^ ids[1])} forskellige - en af listerne er i stykker')
    alle = {}
    for l in reversed(lister):                # q8.dk foerst, f24.dk ovenpaa: f24.dk's vaerdier vinder
        for x in l:
            p = alle.setdefault(str(x.get('id')), {})
            p.update({k: v for k, v in x.items() if v not in (None, '', [], {})})
            pos = x.get('position')
            if x.get('latitude') in (None, '') and isinstance(pos, dict) and pos.get('lat') is not None:
                p['latitude'], p['longitude'] = pos.get('lat'), pos.get('lng')   # det nye format: kun position
    return alle


def _q8_distrikt(sted):
    """'København Nv' -> 'København NV'. Kun de to-bogstavs postdistrikter staar med lille
    andet bogstav hos kaeden; 'Nykøbing Sj', 'Viby J' og 'Esbjerg Ø' er allerede rigtige."""
    return re.sub(r'\s(nv|sv|nø|sø)$', lambda m: ' ' + m.group(1).upper(), sted, flags=re.I)


def _q8_navn(navn):
    """Kaedens '<sted>, <gade>' i CSV'ens stil ('Ålborg SV, Scheelsmindevej 2')."""
    sted, _, gade = _ren(navn).partition(', ')
    sted = _q8_distrikt(sted)
    return f'{sted}, {gade}' if gade else sted


def _q8_gade(gade):
    """Gadedelen af kaedens navn -> 'Vej nr'.

    'Tårnvej 300/Tæbyvej' -> 'Tårnvej 300' og 'Holmegårdsvej/Højengen 1' -> 'Højengen 1'
    (hjoernegrunde: leddet MED husnummer), 'Silkeborgmotorvejen 242B (Nord)' ->
    'Silkeborgmotorvejen 242B', 'Esbjergmotorvejen 647 B' -> 'Esbjergmotorvejen 647B'.
    Intervaller ('Brostykkevej 104-108') beholdes; dawa.split_street klarer dem.
    Uden husnummer ('Motorvejen Nord', 'Slotsgade/Hovedvejen') kommer kun vejen med, og
    adressen afgoeres af koordinaten ved normaliseringen."""
    s = _ren(re.sub(r'\([^)]*\)', ' ', gade or ''))
    dele = [d.strip() for d in s.split('/') if d.strip()]
    med_nr = [d for d in dele if re.search(r'\d', d)]
    g = med_nr[0] if med_nr else (dele[0] if dele else '')
    return re.sub(r'(\d)\s+([A-Za-zÆØÅæøå])$', lambda m: m.group(1) + m.group(2).upper(), g)


def q8_f24():
    """Q8 og F24 (Q8 Danmark A/S, CVR 61082913) fra kaedens EGEN stationsliste.

    Kilde: www.f24.dk/find-station/ og www.q8.dk/find-station/. Begge sider (samme
    Optimizely-CMS) har HELE Q8+F24-listen indlejret i HTML'en som "stations": [...]
    med id, navn, gade, postnr, koordinat, network ('Q8'/'F24'), stationType
    ('MANNED'/'AUTOMATIC') og allServices (FUEL_GO_EASY_95, CAR_WASH, CHARGE_... ).
    Kortet viser netop den liste, naar der ikke er valgt filter;
    POST /station/GetStationsBasedOnFilter/ bruges kun ved filter/soegning.
    Maerket er network (= networkIcon q8.svg/f24.svg), det kunden ser.
    robots.txt paa begge vaerter: 'User-agent: * / Disallow: /soeg/' (01-10-2026).

    Efterproevet 01-10-2026 mod tankstationer_dk.csv, som da havde 105 Q8 og 143 F24:
      * Q8 103/103 og F24 140/140 genfundet paa 0 m (raekkerne kom fra denne liste i
        juli); ingen station i kaedens liste manglede hos os.
      * Fem raekker fandtes kun hos os og blev slettet 01-10-2026. Hovedsessionen
        efterproevede dem selv mod kaedens raadata, CVR, BBR, OSM og Wayback, fordi
        skeptiker-agenten blev afbrudt:
        - 'Q8 Frøslev Vest Motorvejscenter' og F24 'Frøslev Øst, Sønderjyske Motorvej 765'
          er Circle K: CVR har Circle K-P-enhederne 1031844718 (nr. 764) og 1031844696
          (nr. 765) fra 01-01-2026, og vores Circle K-raekker staar 15-18 m derfra. Q8's
          gamle P-enheder (1003139526, 1010068904) staar stadig som aktive - CVR halter -
          men deres adresser (Motorvejen 1 og 2, 6330) findes ikke i DAR, saa cvr_tjek's
          sikkerhedsnet melder dem ikke.
        - 'Q8 Vestervig' (Tygstrupvej 3A) var ikke Q8: den stod hverken i Q8's liste
          16-06-2026 (Wayback, 244 stationer) eller i dag, Q8 Danmark har ingen P-enhed i
          7752-7770, ingen P-enhed i branche 473000 ligger i 7770, og OSM-noden 3050985661
          har aldrig haft et maerke (versioner fra 2014 og 2017). BBR har en tankbygning
          (325, 30 m2, 2014) paa Tygstrupvej 1 med ukendt operatoer. Navnet var 'Q8 ...',
          ikke kaedens '<sted>, <gade>', saa raekken kom ikke fra kaedens liste.
        - 'Hillerød, Frejasvej 23D' og 'Kirke Hyllinge, Vintapperbuen 1A' er VASKEHALLER:
          kaedens liste giver dem kun CAR_WASH/WASH_WITH_APP, og CVR kalder Vintapperbuen-
          enheden 'F24 Vask' (P 1023807668). De filtreres fra her.
        'Q8 Kildebjerg Nord Motorvej' (nu Shell) var allerede slettet ved etape 3a.

    FAELDER:
      * Fra senest 02-11-2026 er f24.dk Next.js med en kortere post pr. station (se _q8_f24_liste):
        listerne flettes derfor felt for felt paa id (_q8_f24_stationer), og braendstof er
        genericTags 'FUEL', hvor de detaljerede tags mangler.
      * De to sider er IKKE ens. www.q8.dk mangler F24 'Thisted, Thisted Kystvej 9' (ogsaa
        i sitemap.xml, og stationssiden giver 404 paa q8.dk men 200 paa f24.dk), og 12
        F24-anlaegs 150 kW-ladere. Det er vaertsnavnet, ikke backend-instansen: samme
        ARRAffinity gav begge svar (30-09 og 01-10-2026, 4 runder). f24.dk er den
        nyeste. Thisted er en aktiv station (CVR P 1013720904 siden 2006, OSM brand=F24
        5 m fra raekken). Derfor hentes BEGGE og flettes paa id med f24.dk's post
        foerst; en henter paa q8.dk alene havde meldt Thisted som lukket.
        Afviger siderne med mere end 10 stationer, er en af dem i stykker: AFBRYDER.
      * Listen har vaskehaller uden braendstof (se ovenfor). Kun FUEL_GO_EASY_*/
        FUEL_DIESEL_* taeller; FUEL_WITH_APP (betaling) og FUEL_AD_BLUE_* goer ikke.
        Ingen anlaeg er i dag rene ladeanlaeg eller rene lastbilanlaeg: alle 243 med
        braendstof har GoEasy 95. Uden benzin, men med high speed-diesel eller
        lastbil-AdBlue, ville et anlaeg blive Lastbil=ja.
      * temporaryHours er tom paa alle 245, og der er intet felt for planlagt/lukket;
        en lukket station forsvinder blot fra listen (Frøslev, se ovenfor).
      * Kaedens 'street' er smaat efter foerste ord ('Thisted kystvej 9', 'Midtjyske
        motorvej 135'); navnets gadedel er den samme tekst med rigtige versaler og bruges
        i stedet (ens uden versaler paa alle 245). city er upaalidelig: 2860 hedder
        'Herlev', 7400 'Søby v', 9382 'Vildmosen' - postnr/by tages fra koordinaten ved
        normaliseringen. Kaeden skriver ogsaa 'Hirtshalsmotovejen 74' (DAR:
        Hirtshalsmotorvejen) og 'Fåborgvej' (DAR: Faaborgvej).
      * Navn: kaedens eget ('<sted>, <gade>'). To-bogstavs postdistrikter skrives med
        versaler ('Ålborg SV'); refresh_retail sammenligner uden versaler. Kaeden kalder
        Dynamovej 2 (2860 Søborg) 'Herlev, Dynamovej 2'; vores raekke hedder 'Søborg, ...'.
      * Q8Truck (www.q8truck.com, Q8's lastbilkort) er et ANDET net: 48 danske anlaeg,
        hvoraf 29 er Q8/F24-anlaeggene herfra og 19 er lastbilanlaeg paa transportcentre
        og vognmandsgaarde. De er ikke med her - se q8truck().
    Forventet: 103 Q8 + 140 F24 (01-10-2026; 245 poster minus 2 vaskehaller)."""
    alle = _q8_f24_stationer()
    out, ukendt = [], []
    for x in alle.values():
        brand = {'Q8': 'Q8', 'F24': 'F24'}.get((x.get('network') or '').strip())
        if not brand:
            ukendt.append(f"{x.get('network')!r}: {x.get('name')}")
            continue
        tags = {s.get('specificTag') for s in x.get('allServices') or [] if isinstance(s, dict)}
        braendstof = {t for t in tags if t and t.startswith('FUEL_')
                      and t != 'FUEL_WITH_APP' and 'AD_BLUE' not in t}
        if not tags and 'FUEL' in (x.get('genericTags') or []):
            braendstof = {'FUEL'}             # kun f24.dk's nye format: ingen detaljerede tags
        if not braendstof:
            continue                          # vaskehal (eller ren lader)
        if (x.get('country') or 'Danmark').strip().lower() not in ('danmark', 'denmark', 'dk'):
            continue
        # Postnummeret kan mangle for en station, der kun staar paa f24.dk (Thisted Kystvej 9): det
        # bruges kun til nye raekker, og dem giver normaliseringen postnummer ud fra koordinaten.
        pn = _dk_postnr(x.get('postalCode')) or ''
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if lat is None:
            continue
        navn = _q8_navn(x.get('name'))
        gade = navn.partition(', ')[2] or _ren(x.get('street'))
        lastbil = '' if tags & set(_Q8_BENZIN) or not tags & set(_Q8_LASTBIL) else 'ja'
        out.append({'brand': brand, 'name': navn, 'street': _q8_gade(gade), 'postnr': pn,
                    'by': _q8_distrikt(_ren(x.get('city')).title()), 'lat': lat, 'lon': lon,
                    'lastbil': lastbil})
    if ukendt:
        raise RuntimeError(f'q8_f24: ukendt network paa {len(ukendt)} stationer (fx {ukendt[0]}) '
                           f'- nyt maerke? Tag stilling foer det kommer paa kortet')
    out = _uniq(out)
    n = {b: sum(1 for r in out if r['brand'] == b) for b in ('Q8', 'F24')}
    if not (85 <= n['Q8'] <= 120 and 120 <= n['F24'] <= 165):
        raise RuntimeError(f'q8_f24: {n} (forventet ~103 Q8 og ~140 F24) - behandles som en '
                           f'koerselsfejl, ikke som lukninger/aabninger')
    return out


def q8():
    """Kun Q8-anlaeggene fra q8_f24(). Forventet: 103."""
    return [r for r in q8_f24() if r['brand'] == 'Q8']


def f24():
    """Kun F24-anlaeggene fra q8_f24(). Forventet: 140."""
    return [r for r in q8_f24() if r['brand'] == 'F24']


Q8TRUCK_URL = 'https://www.q8truck.com/api/poi/locations'
Q8TRUCK_SIDE = 25            # lokationer pr. kald; take over 25 ignoreres (04-11-2026)
Q8TRUCK_MAX_SIDER = 120      # 3.000 lokationer; flere er en loekke, der ikke slutter


def _q8truck_alle(query, timeout=90):
    """Alle lokationer for en forespoergsel til Q8Truck's /api/poi/locations, side for side.

    Fra senest 26-10-2026 giver API'et hoejst 25 lokationer pr. kald, ogsaa med take=1000, og
    bladres med skip (take=25, skip=0, 25, 50 ...). Foer gav ét kald alle (489 ladesteder den
    13-10-2026); de ugentlige koersler 26-10 og 02-11-2026 fik derfor kun 25, og q8_ladere,
    spirii, edf og stella fejlede begge uger. En side med faerre end 25 er den sidste.
    04-11-2026: 421 ladesteder (>= 250 kW) paa 17 sider, ens ved to gennemloeb. Samme lokation
    paa to sider betyder, at raekkefoelgen skiftede undervejs (som Tjek, se _tjek); saa er listen
    ikke til at stole paa, og der rejses en fejl i stedet for at give falske lukninger."""
    ud, sete = [], set()
    for side in range(Q8TRUCK_MAX_SIDER):
        d = _post_json(Q8TRUCK_URL, {'query': dict(query, take=Q8TRUCK_SIDE, skip=side * Q8TRUCK_SIDE)}, timeout)
        res = (d or {}).get('results') if isinstance(d, dict) else None
        if not isinstance(res, list):
            raise RuntimeError(f'q8truck: uventet svar paa side {side + 1}: {str(d)[:150]}')
        for x in res:
            k = x.get('id') or json.dumps([x.get('name'), x.get('coordinates')], sort_keys=True)
            if k in sete:
                raise RuntimeError(f'q8truck: lokation {k} staar paa to sider - sidevisningen er ikke stabil')
            sete.add(k)
        ud += res
        if len(res) < Q8TRUCK_SIDE:
            return ud
    raise RuntimeError(f'q8truck: over {Q8TRUCK_MAX_SIDER} sider a {Q8TRUCK_SIDE} - stopper')


def q8truck():
    """KANDIDATER til lastbillaget: Q8Truck-anlaeg i Danmark, der ikke er et Q8/F24-anlaeg.

    IKKE i den ugentlige koersel endnu - maerket skal afgoeres foerst (se nedenfor).

    Kilde: Q8Truck International B.V.'s stationsfinder (www.q8truck.com/da/stations,
    linket fra q8.dk/erhverv/q8truck/ som 'Kort over alle Q8Truck-anlaeg'). Next.js-appen
    kalder POST /api/poi/locations; {'query': {'country': 'DK', 'hasFueling': true}} giver
    alle danske anlaeg (48 den 01-10-2026; fra oktober 2026 side for side, se _q8truck_alle).
    robots.txt: 'User-Agent: * / Allow: /' og kun /preview-visual-editor forbudt.

    Navnet baerer nettet i parentes: '(Q8)', '(F24)', '(Q8Truck/Q8)' og '(Q8Truck/F24)' er
    de 29 Q8/F24-anlaeg, som q8_f24() allerede har som personbilanlaeg (kodeserie DK8xxx
    for de nyeste). '(Q8Truck)' og '(Q8Truck/Cargo Syd)' er de 19 rene lastbilanlaeg:
    produkter kun diesel/AdBlue/HVO100/LBG, ingen benzin.

    FAELDER:
      * MAERKET er uafklaret. Q8Truck er et kortnet ('+1.200 anlaeg i Europa'), og flere
        anlaeg ligger paa en vognmands eller en anden kaedes grund: 'Høje Tåstrup TC' 0-1 m
        fra SHELL CRT TAASTRUP og Uno-X Truck Tåstrup, 'Køge TC_E20' 17 m fra CIRCLE K
        TRUCK KØGE, 'Sæby Syd TC_E45' 50 m fra TRUCKANLÆG SÆBY, 'Vejle TC_E45' 48 m fra
        TRUCKANLÆG DTC VEJLE, 'Hirtshals TC' 40 m fra Go'on Hirtshals - Truck, 'Nørre
        Alslev TC' 50 m fra CIRCLE K TRUCK NØRRE ALSLEV. Kun 'Padborg (IDS Truck Center,
        Thorsvej 3)' er med sikkerhed Q8's eget (CVR P 1003139599: Q8 DANMARK A/S,
        Thorsvej 3, branche 468100, siden 1985) - 3 m fra vores F24 Padborg, Thorsvej 1.
      * Adressefeltet begynder ofte med vaertens firmanavn ('Kolding Lastvognscenter ApS
        Platinvej 55', 'K Hansen Transport A/S Park Alle 18'); kun koordinaten er brugbar.
    Navn: 'Q8Truck <sted>' ud fra '<sted> (Q8Truck) (DKnnnn)'.
    Forventet: 19 (01-10-2026)."""
    if not _robots_tilladt(Q8TRUCK_URL):
        raise RuntimeError('q8truck: robots.txt paa www.q8truck.com forbyder nu /api/ - henter ikke')
    # Uden Referer: API'et svarer det samme uden, og en Referer fra en side, kaldet ikke kom fra,
    # er forfalsket (review 13-10-2026).
    out = []
    for x in _q8truck_alle({'country': 'DK', 'hasFueling': True}, 60):
        navn = _ren(x.get('name'))
        los = x.get('q8TruckLos') or {}
        if not x.get('isQ8TruckLocation') or not x.get('hasFueling'):
            continue
        if re.search(r'\((?:Q8Truck/)?(?:Q8|F24)\)', navn):
            continue                          # Q8/F24-anlaeg: kommer fra q8_f24()
        if (los.get('state') or 'Open') not in ('Open', 'TemporarilyClosed'):
            continue
        a = los.get('address') or {}
        if (a.get('country') or 'DK').upper() != 'DK':
            continue
        c = x.get('coordinates') or {}
        lat, lon = _dk_koord(c.get('latitude'), c.get('longitude'))
        if lat is None:
            continue
        sted = _ren(re.sub(r'\s*\(.*$', '', navn).replace('_', ' '))
        out.append({'brand': 'Q8', 'name': f'Q8Truck {sted}', 'street': _ren(a.get('street')),
                    'postnr': _dk_postnr(re.sub(r'^DK-', '', a.get('zipCode') or '')),
                    'by': _ren(a.get('city')), 'lat': lat, 'lon': lon, 'lastbil': 'ja'})
    if not 10 <= len(out) <= 35:
        raise RuntimeError(f'q8truck: {len(out)} anlaeg (forventet ~19) - koerselsfejl')
    return out


# ================================================================ ETAPE 3B: SPISESTEDER
# Tilfoejet 01-10-2026. Hver blok er bygget af en efterforsker og genkoert og efterproevet af
# en skeptiker, der ogsaa rettede koden (bl.a. 'aabner snart'-filtre og pin-vagter mod DAR).
# Carl's Jr.-blokken skal staa foerst: Subway, Halifax og Gasoline Grill bruger dens
# hjaelpere (_robots_krav, _vaert_crawl_delay, _dar_adressepunkt, _ikke_aaben_endnu).
# Starbucks, KFC og Cocks & Cows er kun til rapport (refresh_retail.KUN_RAPPORT).
# McDonald's og Joe & The Juice har ingen tilladt kaedekilde (Akamai/Vercel-blokering).


# ---- Carl's Jr. (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ================================================================ ETAPE 3: SPISESTEDER
# Carl's Jr., Subway, Halifax og Gasoline Grill - tilfoejet 01-10-2026.
# Kaedernes EGNE lister. robots.txt er laest i haanden (RFC 9309, laengste match) og tjekkes
# igen ved hver koersel med _robots_tilladt - for HVER url der hentes, ikke kun startsiden.
# Efterproevet 01-10-2026 (bygget, derefter genkoert og rettet af en skeptiker) mod
# fastfood_kaeder_dk.csv, Foedevarestyrelsens smiley-register (pub.fvst.dk/publikationer/
# Smileydata.xml, hentet samme dag), CVR og DAR - se den enkelte docstring.
#
# Indkoblet 01-10-2026 (etape 3b): fastfood_kaeder_dk.csv er med i refresh_retail.FILER, og de
# fire hentere staar i KAEDER og EJER ('carlsjr': ["Carl's Jr."], 'subway': ['Subway'],
# 'halifax': ['Halifax'], 'gasolinegrill': ['Gasoline Grill']).
# halifax() og gasolinegrill() slaar adresser op i DAR (som oil()) og kraever derfor
# Datafordeler-noeglen, ligesom normaliseringen i refresh_retail. carlsjr() bruger DAR til at
# kontrollere kaedens naale, men klarer sig uden (se docstring).

# ---------------------------------------------------------------- faelles hjaelpere
# Bruges af alle fire hentere. Indsaettes de enkeltvis, kommer disse med hver gang;
# en identisk gentagelse er harmloes.


def _vaert_crawl_delay(url, loft=30):
    """Sekunder fra vaertens 'Crawl-delay' (ikke en del af RFC 9309, men respekteres).
    Laeses af den robots.txt _robots_tilladt allerede har hentet - kald den foerst.
    Den strengeste linje gaelder, ogsaa en uden for en User-agent-gruppe (halifax.dk har
    'Crawl-delay: 10' foer Yoast-blokken). 0 hvis ingen."""
    p = urllib.parse.urlsplit(url)
    tekst = _ROBOTS.get(f'{p.scheme}://{p.netloc}') or ''
    tal = [float(x) for x in re.findall(r'(?im)^\s*crawl-delay\s*:\s*([\d.]+)', tekst)]
    return min(max(tal), loft) if tal else 0


def _robots_krav(navn, *urls):
    """Rejser RuntimeError hvis robots.txt forbyder EN af urls. robots.txt hentes én gang pr.
    vaert (_ROBOTS-cachen), saa det koster intet at tjekke hver side for sig."""
    for url in urls:
        if not _robots_tilladt(url):
            raise RuntimeError(f'{navn}: robots.txt forbyder nu {url} - henter ikke')


def _dar_adressepunkt(gade, pn):
    """Kaedens 'Vej nr' + postnr -> (lat, lon, postnrnavn) fra DAR, el. (None, None, '').
    Bruger oil()'s opslag (_oil_geokod: eksakt, Adressevask, stavevariant, husnummerfamilie).
    Et DAR-udfald rejser DawaNede - det maa ikke ligne 'findes ikke'."""
    hit, _ = _oil_geokod(gade, pn)
    if not hit:
        return None, None, ''
    return round(hit['y'], 6), round(hit['x'], 6), hit.get('postnrnavn') or ''


# Kort statustekst (et navn, et listekort, en aabningslinje) der siger 'ikke aabnet endnu'.
# _aabner_senere klarer 'åbner snart' og 'åbner den 5. november'; dette tager resten.
# Bruges KUN paa korte tekster: en hel restaurantside kan sige 'køkkenet åbner kl. 11'.
_IKKE_AABEN = re.compile(r'kommer snart|åbner snart|aabner snart|coming soon|opening soon'
                         r'|opens (?:on|in)\b|grand opening', re.I)


def _ikke_aaben_endnu(tekst):
    return bool(tekst) and (_aabner_senere(tekst) or bool(_IKKE_AABEN.search(_ren(tekst))))


# ---------------------------------------------------------------- Carl's Jr.
KILDEFEJL.update({
    # Carl's Jr Kolding Storcenter: kaedens koordinat (55.500952, 9.482216) ligger ved Kolding
    # Sygehus (DAR naermest: Sygehusvej 2), 1,9 km fra centret. Restauranten ligger paa Bilka
    # Torv / Blaa indgang i Kolding Storcenter (centrets egen butiksside koldingstorcenter.dk/
    # butikker/carls-jr, 01-10-2026) og har smiley 73161 ('Carl's Jr. Kolding 1953', Skovvangen
    # 42) - samme id som kaedens attributes.smileyscheme. Koordinaten er LAEST FRA CSV'EN
    # (raekken 'Carl's Jr Kolding Storcenter', Skovvangen 40 = DAR-punktet; Bilka-bygningen,
    # BBR 322 paa nr. 40, staar 73 m derfra). carlsjr()'s naalekontrol ville give samme punkt;
    # posten staar her som belaeg. Efterproevet 01-10-2026.
    ("Carl's Jr.", 'skovvangen 40-42'): {'lat': 55.511859, 'lon': 9.459589},
    # Carl's Jr Storcenter Nord: kaedens pin staar i centrets nordende (DAR naermest:
    # Helsingforsgade 19E), 229 m fra vores raekke paa DAR-punktet for Finlandsgade 17 - den
    # adresse kaeden, smiley 706423 og CVR-P-enheden 1022386790 bruger. Begge punkter er paa
    # centrets grund (BBR: butikscentret, anvendelse 324, ligger midt imellem). Ikke en grov
    # fejl, men uden rettelsen melder refresh_retail en KOORD-AFVIGELSE hver uge for det samme
    # sted. Koordinaten er LAEST FRA CSV'EN. Efterproevet 01-10-2026.
    ("Carl's Jr.", 'finlandsgade 17'): {'lat': 56.169353, 'lon': 10.188777},
})


# Usynlige tegn kaederne har i navnene (U+200B nulbreddemellemrum m.fl.). str.split() og
# dermed _ren() fjerner dem IKKE.
_USYNLIGE_TEGN = dict.fromkeys(map(ord, '​‌‍⁠﻿'))


def _carls_navn(s):
    return _ren((s or '').translate(_USYNLIGE_TEGN)).replace('’', "'").replace('´', "'")


CARLSJR_URL = 'https://carlsjr.dk/om-carls-jr/find-os/'
# Kaedens naal maa hoejst ligge saa langt fra DAR-punktet for kaedens EGEN adresse. Maalt
# 01-10-2026: 14 af 15 ligger 6-229 m derfra (store centre/Bilka-grunde); Kolding 1.871 m.
CARLSJR_MAX_NAAL_M = 500


def carlsjr():
    """Carl's Jr. (drives af Salling Group A/S, CVR 35954716) fra kaedens EGEN restaurantliste.

    Kilde: carlsjr.dk/om-carls-jr/find-os/ (Next.js app-router). Hele listen ligger server-
    renderet i RSC-payloaden under "initialStores" - samme opbygning som netto.dk (netto()):
    name, address{street, zip, city, country}, coordinates [lon, lat], sapSiteId,
    attributes.smileyscheme (= Foedevarestyrelsens smiley-id) og hours for de naeste 7 dage.
    robots.txt: 'User-agent: * / Allow: /' (01-10-2026).

    Efterproevet 01-10-2026: 15 restauranter = vores 15 = kaedens eget tal ('Salling Group
    driver alle 15 Carl's Jr. restauranter i Danmark', carlsjr.dk/om-carls-jr/). Smiley-
    registret har praecis 15 Carl's Jr.-restauranter under CVR 35954716 (+ kaedehovedkontoret,
    Søndergade 27) og ingen andre, og alle 15 CVR-P-enheder er aktive (9 deler Bilka-varehusets
    P-enhed). Horsens ('Carls Jr. Recharge City Horsens', P 1029623003, aktiv siden 11-09-2023)
    er endnu ikke smiley-kontrolleret, men staar paa listen med aabningstider alle 7 dage.
    13 kildepunkter ligger 6-139 m fra vores raekker; de to sidste rettes i KILDEFEJL (Kolding
    Storcenter 1,9 km vaek ved sygehuset, Storcenter Nord 229 m inde paa centrets grund).
    Navnene er CSV'ens ('Carl's Jr Vejle'), saa refresh_retail parrer paa navn.

    FAELDER:
      * 6 af 15 navne begynder med et usynligt U+200B ('\\u200bCarl's Jr Tilst'). _ren() fjerner
        det ikke, og saa er navnet aldrig lig CSV'ens - derfor _carls_navn().
      * coordinates er [lon, lat] (som Netto); _dk_koord vender et byttet par.
      * NAALENE ER IKKE ALTID RIGTIGE (Kolding: 1,9 km vaek). En ny restaurant tilfoejes
        automatisk med kaedens naal, saa hver naal kontrolleres mod DAR-punktet for kaedens
        egen adresse (_dar_adressepunkt; alle 15 adresser findes). Ligger den over
        CARLSJR_MAX_NAAL_M fra adressen (eller mangler den), bruges adressepunktet. Svarer
        DAR ikke, eller mangler Datafordeler-noeglen, beholdes naalene (KILDEFEJL retter
        stadig Kolding).
      * Gaden er kaedens stavning: 'Solkildealle 2' (DAR: Solkilde Alle 2), 'Skovvangen 40-42',
        'Karl Krøyers Vej 19-21', 'Storebæltsvej 7A' (smiley: 7 D). city er upraecis (5230
        'Odense', 8960 'Randers Sø') - postnr/by tages fra DAR ved normaliseringen.
      * Der er intet felt for 'aabner snart', og created/modified er tidspunktet siden blev
        bygget. En restaurant med aabningstider der ALLE er 'closed' de naeste 7 dage (ikke
        aabnet endnu eller midlertidigt lukket) udelades - refresh_retail melder den saa som
        mulig lukning i stedet for at tilfoeje den. En lukket restaurant forsvinder fra listen.
      * Sidefodens 'Carl's Jr. Danmark, Søndergade 27, 8000 Århus C' er hovedkontoret (fri
        tekst, ikke i initialStores).
    Forventet: 15."""
    import dawa
    _robots_krav('carlsjr', CARLSJR_URL)
    arr = _json_after(_flight(_text(CARLSJR_URL, 90)), 'initialStores', '[')
    out = []
    for x in arr:
        a = x.get('address') or {}
        if (x.get('brand') or 'carlsjr') != 'carlsjr' or (a.get('country') or 'DK') != 'DK':
            continue
        navn = _carls_navn(x.get('name'))
        if _ikke_aaben_endnu(navn):
            continue
        timer = [t for t in (x.get('hours') or []) if isinstance(t, dict)]
        if timer and all(t.get('closed') for t in timer):
            continue                                  # lukket hele ugen
        c = (x.get('coordinates') or []) + [None, None]
        lat, lon = _dk_koord(c[1], c[0])
        out.append({'brand': "Carl's Jr.", 'name': navn or "Carl's Jr",
                    'street': _ren(a.get('street')), 'postnr': _dk_postnr(a.get('zip')),
                    'by': _q8_distrikt(_ren(a.get('city'))), 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    for r in out:
        if _kfnoegle(r) in KILDEFEJL or not (r['street'] and r['postnr']):
            continue
        try:
            la, lo, _ = _dar_adressepunkt(r['street'], r['postnr'])
        except (dawa.DawaNede, dawa.NoegleMangler):
            break                                     # DAR nede/ingen noegle: behold naalene
        if la is not None and (r['lat'] is None or
                               _afst_m(r['lat'], r['lon'], la, lo) > CARLSJR_MAX_NAAL_M):
            r['lat'], r['lon'] = la, lo
    if not 10 <= len(out) <= 30:
        raise RuntimeError(f"carlsjr: {len(out)} restauranter (forventet ~15) - behandles som en "
                           f"koerselsfejl, ikke som lukninger/aabninger")
    return out


# ---- Subway (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---------------------------------------------------------------- Subway
# Kraever de faelles hjaelpere fra Carl's Jr.-blokken (afsnittet 'faelles hjaelpere' oeverst
# i ETAPE 3: SPISESTEDER).
SUBWAY_URL = 'https://restaurants.subway.com/denmark'
# 'Butik 1051', 'Storcenter 1': Yext-linjen er en enhed, ikke en gade.
_SUBWAY_ENHED = re.compile(r'^(?:butik|storcenter|unit|shop)\b', re.I)
# Butikker hvis c_storeStatusType=false er FORAELDET (franchisenr. -> belaeg). Alle andre med
# false udelades (se docstring).
_SUBWAY_STATUS_FORAELDET = {
    # Subway Kolding Storcenter (S14 ApS, CVR 42425834, P 1027211166, aktiv siden 31-05-2021):
    # 'Store Closed'/'Disaster' i Yext, men 01-10-2026 viser subway.dk/butikker den som 'Åben
    # nu' (Skovvangen 42C, i dag 10-20), Kolding Storcenters butiksside har ugens
    # aabningstider (28/9-4/10), og smiley 995599 er aktiv (sidste kontrol 05-03-2024).
    '69031': 'Kolding Storcenter - flaget er foraeldet (efterproevet 01-10-2026)',
}


def _subway_side(h, u):
    """En Yext-restaurantside -> raekke-dict. Lukkede/udenlandske/ikke-aabne faar '_ude': True,
    saa subway() kan skelne dem fra sider der slet ikke blev hentet (_pages taeller dem ikke)."""
    m = re.search(r'<script class="js-hours-config" type="text/data">(.*?)</script>', h, re.S)
    if not m:
        raise ValueError(f'Yext-profilen mangler paa {u}')
    p = json.loads(m.group(1)).get('profile') or {}
    a = p.get('address') or {}
    if p.get('closed') or (a.get('countryCode') or 'DK') != 'DK':
        return {'_ude': True}
    if p.get('c_storeStatusType') is False and \
            str(p.get('c_franchiseNum') or '') not in _SUBWAY_STATUS_FORAELDET:
        return {'_ude': True}                         # 'Store Closed', ikke aabnet endnu o.l.
    fm = p.get('featuredMessage')
    if any(_ikke_aaben_endnu(t) for t in (p.get('name'), p.get('c_storeStatusTypeDesc'),
                                          fm.get('description') if isinstance(fm, dict) else fm)):
        return {'_ude': True}
    linje1 = _ren(a.get('line1'))
    gade = linje1.split(',')[0].strip()
    navn = f'Subway {gade}'
    if _SUBWAY_ENHED.match(gade):
        if a.get('extraDescription'):
            navn += f" ({_ren(a.get('extraDescription'))})"
        gade = _ren(a.get('line2')) or gade
    k = p.get('yextDisplayCoordinate') or p.get('geocodedCoordinate') or {}
    lat, lon = _dk_koord(k.get('lat'), k.get('long'))
    by = _ren(a.get('city'))
    return {'brand': 'Subway', 'name': navn, 'street': gade,
            'postnr': _dk_postnr(a.get('postalCode')),
            'by': {'Copenhagen': 'København'}.get(by, by), 'lat': lat, 'lon': lon}


def subway():
    """Subway fra kaedens EGEN restaurantfinder, restaurants.subway.com (Subway IP LLC, Yext).

    Kilde: restaurants.subway.com/denmark - en by-oversigt med antal pr. by
    ('data-count="(3)"'). Byer med én restaurant linker direkte til restaurantsiden, de andre
    (Aalborg, Copenhagen) til en byside med 'Teaser-title'-links. Hver restaurantside har hele
    Yext-profilen som JSON i <script class="js-hours-config">: address{line1, line2,
    extraDescription, postalCode, city}, closed, c_storeStatusType, yextDisplayCoordinate,
    c_franchiseNum. 1 + 2 + 15 sider. robots.txt: 'User-agent: *' uden regler (01-10-2026);
    hver side tjekkes alligevel.

    Efterproevet 01-10-2026: 15 restauranter = vores 15, alle 15 paa 0 m (CSV'en kom herfra).
    Uafhaengigt: www.subway.dk/butikker (den danske master-franchisetager Subcom Denmark ApS,
    CVR 45576523) viser de samme 15 som 'Åben nu'; CVR har 14 aktive restaurant-P-enheder under
    Subcom + S14 ApS (CVR 42425834) i Kolding; smiley-registret har praecis disse 15. Yext-
    naalene ligger 1-165 m fra DAR-punktet for butikkens adresse (Field's 165 m).

    HVORFOR IKKE www.subway.dk/butikker som kilde (ét kald, samme 15): dens punkter er
    upaalidelige ('Aalborg City' med Amager Centrets koordinat, Kolding 1 km vaek), Ishøj
    mangler postnummer, Vejle Banegårds CMS-beskrivelse er stadig 'Kommer snart!' (kortet
    siger 'Åben nu'), og robots.txt dér forbyder /api/ og /_next/. Den er en god
    KRYDSKONTROL af populationen, ikke en kilde til koordinater.

    FAELDER:
      * Stierne har ikke-ASCII ('denmark/ishøj/butik-1051', 'østeragade-16') og skal
        procent-kodes, ellers fejler urllib med UnicodeEncodeError.
      * line1 er ikke altid en gade: 'Butik 1051' (gaden staar i line2: 'Ishøj Store Torv 24')
        og 'Storcenter 1' (Lyngby; ingen line2). Navnet faar da centret i parentes som i CSV'en
        ('Subway Butik 1051 (Ishøj Bycenter)'). 'Reberbanegade 3, Amager Øst' -> 'Reberbanegade 3'.
      * city er engelsk/upraecis ('Copenhagen', 9200 'Aalborg', 8960 'Randers'); postnr/by
        tages fra DAR ved normaliseringen.
      * Yexts 'closed' er permanent lukning. c_storeStatusType=false ('Store Closed', evt. en
        butik der ikke er aabnet endnu) udelades OGSAA - ellers ville den ugentlige koersel
        tilfoeje en butik foer den aabner - undtagen franchisenumre i _SUBWAY_STATUS_FORAELDET:
        Kolding (S14 ApS, 69031) har haft 'Store Closed'/'Disaster' siden 2022, mens den er
        aaben (se dict'en). En udeladt eksisterende butik meldes som mulig lukning, slettes ikke.
      * Antallet tjekkes mod summen af by-oversigtens data-count; afviger det, er en side
        faldet ud, og henteren giver op i stedet for at melde falske lukninger.
    Forventet: 15."""
    _robots_krav('subway', SUBWAY_URL)
    kod = lambda u: urllib.parse.quote(urllib.parse.unquote(u), safe=':/')
    h = _text(SUBWAY_URL, 90)
    led = re.findall(r'class="Directory-listLink" href="([^"]+)"[^>]*data-count="\((\d+)\)"', h)
    if not led:
        raise RuntimeError(f'subway: ingen byer paa {SUBWAY_URL} - siden er lavet om')
    forventet = sum(int(n) for _, n in led)
    sider = []
    for href, n in led:
        u = urllib.parse.urljoin(SUBWAY_URL, _html.unescape(href))
        if int(n) == 1 and urllib.parse.urlsplit(u).path.count('/') >= 3:
            sider.append(u)
            continue
        _robots_krav('subway', kod(u))
        hb = _text(kod(u), 90)
        sider += [urllib.parse.urljoin(u, _html.unescape(x))
                  for x in re.findall(r'<a href="([^"]+)" class="Teaser-title"', hb)]
    sider = [kod(u) for u in dict.fromkeys(sider)]
    if len(sider) != forventet:
        raise RuntimeError(f'subway: {len(sider)} restaurantsider, men by-oversigten siger '
                           f'{forventet} - AFBRYDER')
    _robots_krav('subway', *sider)
    # Hver side er en restaurant, saa en manglende side ville blive en falsk lukning. Derfor
    # kraeves ALLE sider (_pages taaler i dag heller ingen fejlede sider under 50; foer to).
    raa = _pages(sider, _subway_side, workers=4)
    if len(raa) < forventet:
        raise RuntimeError(f'subway: kun {len(raa)} af {forventet} restaurantsider kunne hentes '
                           f'- AFBRYDER frem for at melde falske lukninger')
    out = _ret_kildefejl(_uniq([r for r in raa if not r.get('_ude')]))
    if not 10 <= len(out) <= 40:
        raise RuntimeError(f'subway: {len(out)} restauranter (forventet ~15) - behandles som en '
                           f'koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Halifax (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---------------------------------------------------------------- Halifax
# Kraever de faelles hjaelpere fra Carl's Jr.-blokken (afsnittet 'faelles hjaelpere' oeverst
# i ETAPE 3: SPISESTEDER).
KILDEFEJL.update({
    # Halifax Lyngby: kaeden skriver kun 'Handelstorvet, 2800 Lyngby' (intet husnummer), saa
    # adressen kan ikke slaas op. Restauranten er kaedens 'Orangeri paa Handelstorvet': BBR's
    # restaurantbygning (333, opfoert 2022, 156 m2) paa Nørgaardsvej 1B, som ogsaa er
    # CVR-P-enheden 1022373206's adresse (smiley 1240534 'Halifax Burgers Lyngby' skriver
    # 'Handelstorvet 0'). DAR's eneste adresse paa Handelstorvet, nr. 10, er IKKE restauranten:
    # det er kaelderindgangen til butiksbygningen Lyngby Hovedgade 49B, 46 m derfra. Vores raekke
    # staar paa Nørgaardsvej 1B's DAR-punkt. Koordinaten er LAEST FRA CSV'EN. Efterproevet 02-10-2026.
    ('Halifax', 'handelstorvet'): {'street': 'Nørgaardsvej 1B', 'postnr': '2800',
                                   'by': 'Kongens Lyngby', 'lat': 55.770018, 'lon': 12.505776},
})


HALIFAX_URL = 'https://halifax.dk/restauranter/'
HALIFAX_SIDER = ('https://halifax.dk/wp-json/wp/v2/pages?parent={}&per_page=100'
                 '&_fields=id,slug,link,title,content')
_HALIFAX_ADR = re.compile(r'<a href="https?://(?:maps\.app\.goo\.gl|goo\.gl|'
                          r'(?:www\.)?google\.[a-z]+/maps)[^"]*">'
                          r'\s*([^<]+?),\s*(\d{4})\s+([^<]+?)\s*</a>')


def halifax():
    """Halifax (Halifax A/S, CVR 29938008) fra kaedens EGEN restaurantliste.

    Kilde: halifax.dk/restauranter/ (WordPress/YOOtheme). Gitteret dér er listen: ét kort pr.
    restaurant med omraadet ('Amager') og gaden ('Amagerbro Torv 13'), men UDEN postnummer og
    koordinat. Postnummeret staar paa restaurantsiderne ('Skomagergade 38, 4000 Roskilde', et
    Google Maps-kortlink uden koordinat); de hentes i ét kald fra sidernes WordPress REST-API
    (/wp-json/wp/v2/pages?parent=<restauranter-sidens id>), med restaurantsiderne selv som
    reserve (ogsaa hvis robots.txt engang forbyder /wp-json/). Punktet er adressens DAR-punkt
    (_dar_adressepunkt); vores 10 raekker staar ogsaa paa DAR-punkterne.
    robots.txt: 'User-agent: * / Disallow:' (alt tilladt) og 'Crawl-delay: 10' - overholdt,
    ogsaa mellem robots.txt og foerste side. Hver url tjekkes mod robots.txt.

    Efterproevet 01-10-2026: 10 restauranter; vi havde 11. Den 11., 'Halifax Nørrebro
    (Frederiksborggade)', Frederiksborggade 35, LUKKEDE 28-02-2026: siden omdirigeres (301) til
    København K, dens deaktiverede tekst (sidst rettet 27-02-2026) siger 'Halifax Nørrebro
    lukker den 28. februar ... farvel til den første Halifax nogensinde. Siden 2007 ...', og
    smiley-registret har nu 'Philly & Burgers Nørreport ApS' (CVR 46522788, stiftet 29-05-2026)
    paa adressen, kontrolleret 05-08 og 28-09-2026. Raekken er slettet i etape 3b. Smiley-registret har praecis 10 Halifax-
    restauranter under CVR 29938008 - de samme 10 som gitteret; de matcher vores raekker paa 0 m.

    FAELDER:
      * Menuen oeverst paa alle sider har STADIG 'Halifax Nørrebro' (omdirigeret), og REST-API'et
        giver den som en publiceret side. Populationen tages derfor KUN fra gitteret.
      * Et kort der siger 'Åbner snart'/'Kommer snart' (ny restaurant) udelades; ellers ville
        den ugentlige koersel tilfoeje den foer den aabner.
      * Lyngby har ingen husnummer ('Handelstorvet, 2800 Lyngby') - rettes i KILDEFEJL til
        CVR-P-enhedens og BBR-restaurantens adresse, Nørgaardsvej 1B (Handelstorvet 10 er en
        kaelderbutik i nabobygningen). Kaedens bynavne er uensartede
        ('2100 København', '2300 københavn S', '1360 Indre By'); by tages fra DAR.
      * Crawl-delay 10: kaldene ligger 10 s fra hinanden (reserven yderligere 10 s pr. side).
      * Navnet er 'Halifax ' + kortets omraade, som i CSV'en ('Halifax Østerbro').
      * CVR duer ikke til aaben/lukket her: Halifax A/S har stadig aktive P-enheder for
        Frederiksborggade 35 (lukket 28-02-2026) og Jernbanegade 4, Odense (i dag Madklubben
        Odense ifoelge smiley-registret).
    Forventet: 10."""
    import http.client
    _robots_krav('halifax', HALIFAX_URL)
    pause = _vaert_crawl_delay(HALIFAX_URL)
    time.sleep(pause)                                 # robots.txt blev lige hentet
    h = _text(HALIFAX_URL, 90)
    kort = []
    for blok in re.split(r'class="[^"]*fs-load-more-item', h)[1:]:
        t = re.search(r'<h3[^>]*>\s*<a href="(https://halifax\.dk/restauranter/[^"/]+/)"[^>]*>'
                      r'(.*?)</a>', blok, re.S)
        g = re.search(r'<div class="el-content[^"]*">(.*?)</div>', blok, re.S)
        if not t:
            continue
        omraade = _ren(re.sub(r'<[^>]+>', ' ', t.group(2)))
        gade = _ren(re.sub(r'<[^>]+>', ' ', g.group(1))) if g else ''
        # Kortets egne tekster: titel, adresse og evt. etiketter ('Læs mere', 'Book bord' i dag)
        etiket = ' '.join(_ren(re.sub(r'<[^>]+>', ' ', x)) for x in re.findall(
            r'<(?:div|span)[^>]*class="[^"]*(?:el-meta|el-subtitle|fs-grid-meta|uk-label|uk-badge)'
            r'[^"]*"[^>]*>(.*?)</(?:div|span)>', blok, re.S))
        if _ikke_aaben_endnu(f'{omraade} {gade} {etiket}'):
            continue                                  # ikke aabnet endnu
        kort.append((t.group(1), omraade, gade))
    if not kort:
        raise RuntimeError(f'halifax: ingen restaurantkort paa {HALIFAX_URL} - siden er lavet om')
    pid = re.search(r'\bpage-id-(\d+)\b', h)
    adr = {}
    if pid and _robots_tilladt(HALIFAX_SIDER.format(pid.group(1))):
        time.sleep(pause)
        try:
            for s in _json(HALIFAX_SIDER.format(pid.group(1)), 60):
                m = _HALIFAX_ADR.search(((s.get('content') or {}).get('rendered')) or '')
                if m:
                    adr[s.get('link')] = m.groups()
        except (OSError, ValueError, TypeError, AttributeError, http.client.HTTPException):
            adr = {}                                  # URLError/timeout er OSError -> reserven
    out = []
    for link, omraade, gade in kort:
        if link not in adr:              # reserve: restaurantsiden selv
            _robots_krav('halifax', link)
            time.sleep(pause)
            m = _HALIFAX_ADR.search(_text(link, 60))
            if not m:
                raise RuntimeError(f'halifax: ingen adresse paa {link} - siden er lavet om')
            adr[link] = m.groups()
        g, pn, by = (_ren(x) for x in adr[link])
        out.append({'brand': 'Halifax', 'name': f'Halifax {omraade}', 'street': g or gade,
                    'postnr': _dk_postnr(pn), 'by': by, 'lat': None, 'lon': None})
    out = _ret_kildefejl(out)
    for r in out:
        if r['lat'] is None:
            r['lat'], r['lon'], navn = _dar_adressepunkt(r['street'], r['postnr'])
            r['by'] = navn or r['by']
    if not 7 <= len(out) <= 25:
        raise RuntimeError(f'halifax: {len(out)} restauranter (forventet ~10) - behandles som en '
                           f'koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Gasoline Grill (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---------------------------------------------------------------- Gasoline Grill
# Kraever de faelles hjaelpere fra Carl's Jr.-blokken (afsnittet 'faelles hjaelpere' oeverst
# i ETAPE 3: SPISESTEDER).
GASOLINEGRILL_URL = 'https://www.gasolinegrill.com/locations'
_GG_STED = re.compile(r'^CPH\s+[A-ZÆØÅ]{1,2}$', re.I)          # 'CPH K', 'CPH V'
# Landeled i Maps-linkets destination ('..., 211 34 Malmö, Sweden'). Sverige og Tyskland er de
# vigtige: DK-boksen i _dk_koord daekker Skaane og Sydslesvig. Faeroeerne/Groenland fanges ogsaa
# af koordinaten og postnummeret (_dk_postnr).
_GG_UDLAND = {'sweden', 'sverige', 'germany', 'deutschland', 'tyskland', 'norway', 'norge',
              'united kingdom', 'uk', 'england', 'scotland', 'ireland', 'usa', 'united states',
              'finland', 'suomi', 'iceland', 'island', 'netherlands', 'nederland', 'the netherlands',
              'belgium', 'france', 'spain', 'españa', 'italy', 'italia', 'poland', 'polska',
              'switzerland', 'austria', 'österreich', 'estonia', 'latvia', 'lithuania', 'portugal',
              'faroe islands', 'færøerne', 'føroyar', 'greenland', 'grønland', 'kalaallit nunaat',
              'united arab emirates', 'canada', 'australia', 'japan', 'singapore'}


def _gg_titel(s):
    """'NIELS HEMMINGSENS GADE' -> 'Niels Hemmingsens Gade'; 'CPH' bevares."""
    return ' '.join(w if w.upper() == 'CPH' else w[:1].upper() + w[1:].lower() for w in s.split())


def _gg_naal(url):
    """Stedets naal fra et Google Maps-link: '!3d<lat>!4d<lon>' (sidste par) eller i et
    rutelink '!1d<lon>!2d<lat>'. ALDRIG '@lat,lon' - det er kortudsnittets midte, og den ligger
    op til 1 km fra stedet (Landgreven: '@55.682682,12.5082787,12z')."""
    p = re.findall(r'!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)', url)
    if p:
        return _dk_koord(*p[-1])
    p = re.findall(r'!1d(-?\d+\.\d+)!2d(-?\d+\.\d+)', url)
    if p:
        return _dk_koord(p[-1][1], p[-1][0])
    return None, None


def _gg_udland(dest):
    """Er Maps-destinationen i et andet land? Kun naar sidste komma-led ER et kendt land
    ('..., 211 34 Malmö, Sweden' -> ja; '..., 2770 Kastrup, Denmark' -> nej). Et bynavn uden
    postnummer ('..., Hellerup') eller ingen landeled ('Gasoline Grill - Carlsberg Byen',
    'Købmagergade 23, 1150 København') -> nej; saa afgoer naalen (_dk_koord og
    refresh_retail's DK-tjek)."""
    dele = [d.strip() for d in (dest or '').split(',') if d.strip()]
    return len(dele) >= 2 and dele[-1].lower() in _GG_UDLAND


def gasolinegrill():
    """Gasoline Grill (flere driftsselskaber, hovedkontor CVR 41644214) fra kaedens EGEN liste.

    Kilde: www.gasolinegrill.com/locations (Webflow CMS). Ét listeelement pr. restaurant:
    overskrift ('LANDGREVEN 10 – CPH K', 'BROENS GADEKØKKEN – STRANDGADE 95'), aabningstekst,
    et skjult/synligt 'Temporarily closed'-skilt og et Google Maps-link til stedet med dets
    naal. Ét kald. robots.txt: kun en Sitemap-linje, ingen regler (01-10-2026).

    Efterproevet 01-10-2026: 10 restauranter = vores 10; 9 naale ligger 0 m fra vores raekker
    (CSV'en kom herfra) og 2-30 m fra DAR-punktet for adressen. Købmagergade (aabnet april
    2025) har intet koordinat i linket og placeres paa DAR-punktet for Købmagergade 23, 1150 -
    ogsaa vores raekkes punkt. Smiley-registret har alle 10 (Tivoli-enheden under Tivoli A/S,
    lufthavnen under SSP) og derudover kun kaedens foodtruck og hovedkontor (Købmagergade 23)
    og en ekstra SSP-registrering i lufthavnen - ingen restauranter kaeden ikke lister.

    FAELDER:
      * Lufthavnen ('CPH AIRPORT – BETWEEN GATES B AND C') er AIRSIDE - efter security, kun
        for rejsende. Kaeden lister den som en almindelig restaurant, og CSV'en har den
        ('... (Terminal 2, between Gates B and C)'). Smiley har to SSP-enheder for Gasoline
        Grill i Lufthavnsboulevarden 14 ('Airsite Torvet T3' og 'SSP DK AFD. B662'); kaeden
        kun én.
      * Maps-linkene er af tre slags: rutelink med '!1d<lon>!2d<lat>', stedlink med
        '!3d<lat>!4d<lon>' (Carlsberg Byen, intet adressefelt) og et soegelink med daddr= og
        ingen koordinat (Købmagergade). '@lat,lon' er kortudsnittet, ikke stedet.
      * Adressen tages fra linkets destination ('Øster Allé 56, 2100 København' - rigtige
        versaler og postnummer), ellers fra overskriftens led med husnummer ('BRYGGERNES PLADS
        1' -> 'Bryggernes Plads 1', uden postnummer; normaliseringen udfylder det fra
        koordinaten). Lufthavnens destination er 'Lufthavnsboulevarden Terminal 2' - ingen
        DAR-adresse, men naalen er rigtig. Tivolis '1630' er Tivolis eget postnummer; DAR har
        Vesterbrogade 3 i 1620.
      * DK-boksen (_dk_koord) raekker ind i Skaane og Sydslesvig, saa et udenlandsk sted
        frasorteres paa destinationens landeled (_gg_udland).
      * Tivoli-restauranten ligger inde i haven (entré) og foelger Tivolis saesoner; kun
        restaurantsiden har 'Special dates'. Listen siger intet om det, og saesonlukning er
        ikke en lukning.
      * 'Temporarily closed' staar paa ALLE elementer, men er skjult med w-condition-invisible.
        Uden den klasse er restauranten midlertidigt lukket. Til 24-11-2026 blev den udeladt, saa
        refresh_retail meldte den som MULIG LUKNING (Broens Gadekøkken 20-10-2026), og en sletning
        laa lige for. Nu kommer den med, maerket 'midlertidigt_lukket', og refresh_retail melder den
        som MIDLERTIDIGT LUKKET: raekken bliver, og en ny lukket restaurant tilfoejes ikke.
      * Navne i CSV'ens stil 'Gasoline Grill - <sted>': overskriftens ikke-adresse-led
        ('Broens Gadekøkken', 'Tivoli Gardens', 'CPH Airport'), ellers vejnavnet
        ('Landgreven', 'Værnedamsvej'). CSV'en har haandskrevne varianter ('Landgreven (OG)',
        'Tivoli'); refresh_retail parrer dem paa naerhed.
    Forventet: 10."""
    _robots_krav('gasolinegrill', GASOLINEGRILL_URL)
    h = _text(GASOLINEGRILL_URL, 90)
    out = []
    for blok in re.split(r'<div role="listitem" class="locations-list_item w-dyn-item">', h)[1:]:
        o = re.search(r'class="heading-style-h5">(.*?)</div>', blok, re.S)
        if not o:
            continue
        skilt = re.search(r'<div class="tile_warning([^"]*)">(.*?)</div>', blok, re.S)
        lukket = (_ren(re.sub(r'<[^>]+>', ' ', skilt.group(2))) or 'Temporarily closed') \
            if skilt and 'w-condition-invisible' not in skilt.group(1) else ''
        t = re.search(r'class="text-size-regular">(.*?)</div>', blok, re.S)
        tekst = _ren(re.sub(r'<[^>]+>', ' ', t.group(1))) if t else ''
        if _ikke_aaben_endnu(tekst) or _ikke_aaben_endnu(_ren(o.group(1))):
            continue                                  # ikke aabnet endnu
        m = re.search(r'href="(https?://(?:www\.)?google\.[a-z.]+/maps[^"]*)"', blok)
        link = _html.unescape(m.group(1)) if m else ''
        lat, lon = _gg_naal(link)
        dest = re.search(r'/maps/dir//([^/@?]+)', link) or re.search(r'[?&]daddr=([^&]+)', link)
        dest = urllib.parse.unquote_plus(dest.group(1)) if dest else ''
        if _gg_udland(dest):
            continue                                  # udenlandsk
        # 'Gasoline Grill, Landgreven 10, 1301 København, Denmark' -> ('Landgreven 10', '1301')
        dpn = re.search(r"(?:^|,)\s*([^,]*\d[^,]*?),\s*(\d{4})\s+([^,]+)", dest)
        led = [d.strip() for d in re.split(r'\s+[–—-]\s+', _ren(o.group(1))) if d.strip()]
        med_nr = [d for d in led if re.search(r'\d', d)]
        uden = [d for d in led if not re.search(r'\d', d) and not _GG_STED.match(d)]
        if dpn:
            gade = dpn.group(1).strip()               # linkets stavning ('Øster Allé 56')
        elif med_nr:                                  # 'ØSTER ALLE 56, ST.', 'KØBMAGERGADE 23, 1150'
            gade = _gg_titel(re.sub(r',?\s*(?:st\.?|\d{4})\s*$', '', med_nr[0], flags=re.I).strip())
        else:
            gade = ''
        sted = _gg_titel(uden[0]) if uden else re.sub(r'\s+\d.*$', '', gade)
        post = {'brand': 'Gasoline Grill', 'name': f'Gasoline Grill - {sted}', 'street': gade,
                'postnr': _dk_postnr(dpn.group(2)) if dpn else '',
                'by': _ren(dpn.group(3)) if dpn else '', 'lat': lat, 'lon': lon}
        if lukket:
            post['midlertidigt_lukket'] = lukket[:60]  # kildens skilt, fx 'Temporarily closed'
        out.append(post)
    out = _ret_kildefejl(_uniq(out))
    for r in out:
        if r['lat'] is None and r['street'] and r['postnr']:
            r['lat'], r['lon'], by = _dar_adressepunkt(r['street'], r['postnr'])
            r['by'] = by or r['by']
    if not 7 <= len(out) <= 25:
        raise RuntimeError(f'gasolinegrill: {len(out)} restauranter (forventet ~10) - behandles som '
                           f'en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Burger King (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---- Burger King (etape 3 food, 01-10-2026: kaedens eget bestillings-API; genkoert og
# efterproevet af en skeptiker samme dag, som tilfoejede pin-vagten i _bk_dar)
# Kraever _robots_tilladt og _dk_postnr fra Normal-blokken.

BK_API = 'https://bk-dk-ordering-api-fd-hrcjbpbyehdgf8dc.z01.azurefd.net'
# radius i meter og top skal BEGGE med - mangler en af dem, svarer API'et med en tom liste.
BK_LISTE_URL = BK_API + '/api/v2/restaurants?latitude=56.0&longitude=11.0&radius=1000000&top=1000'
BK_ALLE_URL = BK_API + '/api/v2/support/restaurants'
# Pin-vagt (se _bk_dar): saa langt fra DAR-punktet for kaedens EGEN adresse maa pinnen ligge.
BK_PIN_M = 300


def _bk_adresse(s):
    """Burger Kings storeAddress -> (gade, postnr, by). Teksten er indtastet i haanden pr.
    restaurant og har mindst seks formater (01-10-2026):
      'Banegårdspladsen 10\\t8000\\tÅrhus C'         (tabulator-adskilt)
      'Sjællandsvej 4, 7330 Brande'                (komma)
      'Teknologisvinget 5, Aabybro 9440'           (by FOER postnr)
      'Kildeparken 10 8722 Hedensted Danmark'      (intet skilletegn, land til sidst)
      'Industriparken 11, Haverslev, 9610 Nørager' (landsby som ekstra led)
      'Lyngby Kulturcenter, Klampenborgvej 215 J, 2800 Lyngby' (centernavn foran)
      'Søndre Ringvej 41'                          (intet postnr - 11 af 61)
    '215 J' skrives '215J' som i DAR; intervaller ('Snaremosevej 180-182') bevares."""
    t = _ren((s or '').replace('\t', ', '))
    t = re.sub(r'[,\s]*\b(?:Danmark|Denmark)\s*$', '', t, flags=re.I)
    dele = [d.strip() for d in t.split(',') if d.strip()]
    pn = by = ''
    gader = []
    for i, d in enumerate(dele):
        if not pn:
            m = (re.fullmatch(r'(?P<pn>\d{4})(?:\s+(?P<by>\D.*))?', d)
                 or re.fullmatch(r'(?P<by>\D+?)\s+(?P<pn>\d{4})', d)
                 or re.fullmatch(r'(?P<gade>.*?\d+\s*[A-Za-z]?)\s+(?P<pn>\d{4})\s+(?P<by>\D.*)', d))
            if m and _dk_postnr(m.group('pn')):
                g = m.groupdict()
                pn, by = m.group('pn'), (g.get('by') or '').strip()
                if g.get('gade'):
                    gader.append(g['gade'])
                if not by and i + 1 < len(dele) and not re.search(r'\d', dele[i + 1]):
                    by = dele[i + 1]                  # tabulatorformatet: '8000', 'Århus C'
                continue
        if by and d == by:
            continue
        gader.append(d)
    med_nr = [g for g in gader
              if re.search(r'[^\W\d_].*\s\d+\s*[A-Za-z]?(?:\s*-\s*\d+\s*[A-Za-z]?)?$', g)]
    gade = med_nr[0] if med_nr else (gader[0] if gader else '')
    gade = re.sub(r'(\d)\s+([A-Za-zÆØÅæøå])$', lambda m: m.group(1) + m.group(2).upper(), gade)
    return gade, pn, by


def _bk_dar(rows, kf_koord=frozenset()):
    """DAR-efterbehandling (dawa.py mod Datafordeleren). Tre ting pr. restaurant:
      1. POSTNR der mangler i kildeteksten (11 af 61): kaedens EGEN adresse i DAR (vej +
         husnr, det punkt der ligger naermest kaedens koordinat, hoejst 1.000 m vaek);
         ellers det naermeste DAR-punkt til koordinaten (hoejst 300 m).
      2. PIN-VAGT: ligger kaedens koordinat over BK_PIN_M (300 m) fra DAR-punktet for
         kaedens EGEN adresse i samme postnr, er det pinnen der er forkert, og koordinaten
         erstattes af DAR-punktet. Maalt 01-10-2026: de fire kendte pin-fejl (Galten,
         Esbjerg Broen, Hjørring, Taastrup) ligger 465-3.111 m fra adressen; alle oevrige
         pins hoejst 193 m (Tilst, dernaest Nyborg 124 m) - et klart hul, saa vagten roerer
         ingen andre. Uden den arver en NY restaurant med samme slags fejl en forkert
         koordinat, og refresh_retail's normalisering giver den saa ogsaa adressen ved den
         forkerte pin (samme grund som Shell staar i KUN_RAPPORT). For de fire kendte
         goer KILDEFEJL det samme - den daekker ogsaa, naar DAR ikke svarer. Har KILDEFEJL
         sat koordinaten, roeres den ikke af vagten (den er efterproevet i haanden).
         Kaedens tekst er ikke altid en DAR-adresse ('Nyholmvej 3-6', 'Hannemanns alle
         30', 'Nordre Landevej 26'); saa findes intet punkt, og pinnen beholdes.
      3. BY saettes til DAR's postnummernavn ('Kbh V' -> 'København V', 'Århus C' ->
         'Aarhus C', 'Lyngby' -> 'Kongens Lyngby').
    Svarer DAR ikke (ingen noegle, udfald), beholdes kaedens tekst og pin, og postnr kan
    staa tomt: eksisterende raekker matches paa navn/koordinat, ikke postnr, og
    refresh_retail afviser selv nye raekker, naar adresseopslaget i DAR fejler."""
    try:
        import dawa
        navne = dawa.postnumre()
    except Exception:
        return rows

    def en(r):
        try:
            vej, nr = dawa.split_street(r['street'])
            # Uden postnr: hele landet (vej + husnr), saa postnr kan findes ved naermeste punkt.
            egne = (dawa._q(vejnavn=vej, husnr=nr, postnr=r['postnr'] or None)
                    if vej and nr else [])
            if not r['postnr']:
                kand = sorted((dawa.hav(r['lat'], r['lon'], h['y'], h['x']), h['postnr'])
                              for h in egne)
                if kand and kand[0][0] <= 1000:
                    r['postnr'] = kand[0][1]
                else:
                    rv = dawa.reverse_full(r['lat'], r['lon'])
                    if rv and dawa.hav(r['lat'], r['lon'], rv[4], rv[5]) <= 300:
                        r['postnr'] = rv[2]
            i_pn = [h for h in egne if r['postnr'] and h['postnr'] == r['postnr']]
            # En koordinat fra KILDEFEJL er haandefterproevet og vinder altid over vagten.
            # kf_koord afgoeres FOER _ret_kildefejl: en post der ogsaa retter gaden
            # (Holstebro: 'Nyholmvej 3-6' -> 'Nyholmvej 8') har bagefter en anden noegle.
            if i_pn and id(r) not in kf_koord:
                d, h = min(((dawa.hav(r['lat'], r['lon'], h['y'], h['x']), h) for h in i_pn),
                           key=lambda t: t[0])
                if d > BK_PIN_M:
                    r['lat'], r['lon'] = round(h['y'], 6), round(h['x'], 6)
        except Exception:
            pass                                      # DAR-udfald for én raekke: behold kaedens
        if r['postnr'] in navne:
            r['by'] = navne[r['postnr']]
    _map(en, rows, 6)                                 # ~60 opslag; 6 traade som normalize_rows
    return rows


def burgerking():
    """Burger King fra kaedens EGET bestillings-API - det samme som burgerking.dk's
    restaurantkort kalder (Angular-app; APP_API_URL staar i main.*.js).

    Kilde: GET bk-dk-ordering-api-fd-hrcjbpbyehdgf8dc.z01.azurefd.net/api/v2/restaurants
    ?latitude=&longitude=&radius=&top= - praecis SPA'ens eget kald (fetchRestaurantsList).
    radius er i meter, og radius OG top skal begge med: med kun latitude/longitude svarer den
    200 med en tom liste. Ét kald fra midten af landet med radius 1.000 km giver alle
    restauranter med navn, adressetekst og koordinat. (Den bare URL uden parametre gav
    01-10-2026 ogsaa alle 61 med samme felter - REFRESH.md's 'død (404)' fra 08-09-2026 gaelder
    ikke laengere - men SPA'en bruger den ikke, saa den kan aendres uden varsel.)
    Vagt: /api/v2/support/restaurants (feedback-formularens liste: id, slug, navn) skal
    daekkes af kortlisten - de var id for id ens 01-10-2026 (61 = 61).
    robots.txt (01-10-2026): API-vaerten svarer 404 (= ingen regler, RFC 9309 2.3.1.3);
    burgerking.dk serverer SPA'ens index.html som robots.txt (ingen regler). Ingen noegle,
    ingen WAF-udfordring. _robots_tilladt tjekkes ved hver koersel.

    Efterproevet 01-10-2026 mod fastfood_kaeder_dk.csv (Burger King: 61 raekker):
    61 i kilden = vores 61, alle 61 navne er tegn for tegn vores. 57 par ligger 0 m fra
    hinanden; de sidste fire er kaedens egne pin-fejl (rettet i KILDEFEJL nedenfor og af
    pin-vagten i _bk_dar), saa henteren giver 61/61 paa 0 m, og postnr/by er vores for alle 61.
    Uafhaengigt: Foedevarestyrelsens smiley-register (pub.fvst.dk/publikationer/Smileydata.xml,
    opdateret 01-10-2026) har praecis 61 'Burger King'-registreringer, én pr. restaurant
    (Poppelstykket = 'Burger King Valby', Ellebjergvej 142); ingen BK-registrering mangler i
    listen. CVR: 'Burger King <by>'-P-enheder hos 34879699, Cresco Food 19033546, Mano Foods-
    selskaberne og HMSHost i lufthavnen. Svenstrup drives af Selch Svenstrup Drift ApS (CVR
    40812040; P 1025070077 staar paa kontoret, Prins Paris Alle 14, men smiley-registreringen
    hedder 'Burger King Svenstrup'). Mano Foods 18's Ankervej 8 i Nykøbing F er et vaerksted
    (BBR 223), ikke en manglende restaurant.

    FAELDER:
      * Fire pins ligger 465-3.111 m fra restaurantens EGEN adresse (Esbjerg Broen,
        Galten, Hjørring, Taastrup). Vores raekker staar 0 m fra DAR-punktet for kaedens
        egen adresse. Uden KILDEFEJL og pin-vagten bliver de til KOORD-AFVIGELSE hver uge
        (navnene er entydige), og en ren afstandsmatchning melder dem som 4 nye + 4 lukkede.
      * Tilst og Holstebro: kaedens pin - og dermed VORES raekke - staar formentlig ved en
        anden bygning end restauranten, men under vagtens 300 m (begge er drive-thru). Tilst:
        193 m nord for DAR-punktet for kaedens egen 'Blomstervej 2R', hvor BBR har en
        restaurantbygning (anvendelse 333, opfoert 2022) og OSM restauranten; BK's
        pressemeddelelse 01-11-2022 aabnede den paa 'Blomstervej 2R' i november 2022. Ved
        pinnen staar et butiks-/fitnesshus (2B). Holstebro: pinnen staar paa et
        butikshus fra 1973 (Nyholmvej 3A); CVR-P-enheden 'Burger King Holstebro' (siden
        01-08-2007) og en restaurantbygning (333, opfoert 2007) og OSM staar paa Nyholmvej 8,
        170 m vaek. Vores to raekker stod paa kaedens pins indtil 02-10-2026; de er flyttet til
        restauranterne, og KILDEFEJL retter pinnene til de samme koordinater. Flyttes en af
        dem igen, skal KILDEFEJL rettes i samme aendring - ellers KOORD-AFVIGELSE hver uge.
        Samme for Kastrup (Lufthavnen): kaedens pin staar ved P10/P12-parkeringshusene, 255 m
        fra restauranten i Terminal 3.
      * isOpen er 'aaben NU' (SPA'en viser den ved dagens aabningstider), IKKE 'drives'.
        Den maa ikke bruges som filter - en natkoersel ville give 0 restauranter.
        showDetailsAsComingSoonPage = restauranten er annonceret men ikke aabnet (SPA'en
        viser en 'kommer snart'-side); de udelades. 0 af 61 01-10-2026.
      * Adresseteksten har mindst seks formater, og 11 af 61 mangler postnr (se
        _bk_adresse og _bk_dar). Lufthavnen hedder 'Københavns Lufthavn, Terminal 3,
        Landside 1. sal' - landside, dvs. offentligt tilgaengelig (adresse og pin rettet i
        KILDEFEJL).
      * Navnene har efterstillede mellemrum ('Roskilde  ', 'Copenhagen Fields ').
      * Slugs er ikke stabile noegler ('Copenhagen-Norreport', 'århus', 'roskilde  ').
    Navn: kaedens storeName som i vores raekker ('Copenhagen Nørreport', 'Kolding DT
    (Vejlevej)', 'Kastrup (Lufthavnen)').
    Forventet: 61 (01-10-2026)."""
    for u in (BK_LISTE_URL, BK_ALLE_URL):
        if not _robots_tilladt(u):
            raise RuntimeError(f'burgerking: robots.txt forbyder nu {u} - henter ikke')
    d = _json(BK_LISTE_URL, 60)
    if not isinstance(d, dict) or d.get('hasErrors') or not isinstance(d.get('data'), list):
        raise RuntimeError(f'burgerking: uventet svar fra restaurant-API: {str(d)[:200]}')
    poster = d['data']
    if len(poster) >= 1000:
        raise RuntimeError('burgerking: svaret ramte top=1000 - listen kan vaere afkortet')
    alle = (_json(BK_ALLE_URL, 60) or {}).get('data') or []
    mangler = {x.get('id') for x in alle} - {x.get('id') for x in poster}
    if not alle or len(mangler) > max(2, len(alle) // 10):
        raise RuntimeError(f'burgerking: kortlisten mangler {len(mangler)} af feedback-listens '
                           f'{len(alle)} restauranter - API\'et er lagt om')
    out = []
    for x in poster:
        if x.get('showDetailsAsComingSoonPage'):
            continue                                  # annonceret, ikke aabnet
        k = (x.get('storeLocation') or {}).get('coordinates') or {}
        lat, lon = _dk_koord(k.get('latitude'), k.get('longitude'))
        if lat is None:
            continue
        gade, pn, by = _bk_adresse(x.get('storeAddress'))
        out.append({'brand': 'Burger King', 'name': _ren(x.get('storeName')),
                    'street': gade, 'postnr': pn, 'by': by, 'lat': lat, 'lon': lon})
    out = _uniq(out)
    kf_koord = {id(r) for r in out if 'lat' in (KILDEFEJL.get(_kfnoegle(r)) or {})}
    out = _bk_dar(_ret_kildefejl(out), kf_koord)
    if not 45 <= len(out) <= 85:
        raise RuntimeError(f'burgerking: {len(out)} restauranter (forventet 45-85) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# Kendte fejl i Burger Kings egne data (01-10-2026). Noeglen er gadeteksten EFTER
# _bk_adresse. Koordinaterne er LAEST UD AF fastfood_kaeder_dk.csv (vores raekke for samme
# restaurant), og hver er 0 m fra DAR-punktet for kaedens EGEN adresse (dawa._q).
KILDEFEJL.update({
    # Esbjerg Broen (Broen Shopping, Exnersgade 18): kaedens pin staar 2.196 m mod nordvest
    # (DAR-reverse: Mågeparken 20).
    ('Burger King', 'exnersgade 18'): {'lat': 55.465456, 'lon': 8.458878},
    # Galten: kaedens pin staar 3.111 m mod nord (reverse: Wedelslundvej 10, 199 m).
    ('Burger King', 'erhvervsparken klank 2'): {'lat': 56.14675, 'lon': 9.91837},
    # Hjørring: kaedens pin staar 1.154 m mod vest (reverse: Vendiavej 4E).
    ('Burger King', 'frederikshavnsvej 86'): {'lat': 57.455267, 'lon': 10.014844},
    # Taastrup: kaedens pin staar 465 m mod syd ved Helgeshøj Alle 33 (reverse 52 m) -
    # samme fejl som validate.py v5 fandt i vores egen raekke i september.
    ('Burger King', 'helgeshøj alle 32b'): {'lat': 55.66125, 'lon': 12.283589},
    # Kastrup (Lufthavnen): kaeden skriver 'Københavns Lufthavn, Terminal 3, Landside 1. sal'
    # (_bk_adresse giver 'Terminal 3'), men kaedens pin (55.6299852, 12.653485) staar paa
    # Ellehammersvej ved et fodgaengerfelt ved P10/P12-parkeringshusene - i ingen bygning,
    # 188 m fra Terminal 3. OSM-node 4434134245 (smiley 116025 'Burger King T3', CVR P
    # 1015196188, level=1) staar inde i Terminal 3, 255 m fra kaedens pin; naermeste DAR-punkt
    # er Kastrup Tværvej C 4 (31 m). 'Landside' = foer sikkerhedskontrollen, aaben for alle.
    # Koordinaten er vores raekkes (rettet 02-10-2026; foer stod den paa kaedens pin).
    ('Burger King', 'terminal 3'): {'street': 'Kastrup Tværvej C 4', 'postnr': '2770',
                                    'lat': 55.629101, 'lon': 12.64974},
    # --- Adressetekster der ikke er en DAR-adresse ved kaedens egen pin (pinnen er rigtig).
    # Rødovre: 'Jyllingevej 336C' findes ikke i DAR (heller ikke som 336; Jyllingevej i 2610
    # slutter ved nr. 322). Pinnen staar 10 m fra DAR's Islevdalvej 40, og CVR-P-enheden
    # 1023537814 (Mano Foods 9 ApS, BK-franchisetager, branche 561110; smiley 'Burger King
    # Jyllingevej') har samme tekst som kaeden, men er knyttet til DAR-adressen Islevdalvej 40.
    # (Vores raekke skrev 'Jyllingevej 322', 242 m fra sin egen koordinat; rettet 01-10-2026.)
    ('Burger King', 'jyllingevej 336c'): {'street': 'Islevdalvej 40', 'postnr': '2610'},
    # Vanløse: 'Jernbane Allé 44' findes ikke i 2720 (naermeste er nr. 42, 18 m; DAR har en
    # 'Jernbane Alle 44' i Taastrup). Pinnen staar 16 m fra Frode Jakobsens Plads 2, hvor CVR
    # har P-enheden 'Burger King Vanløse' (1023054422) - vores raekkes og smileys adresse.
    ('Burger King', 'jernbane allé 44'): {'street': 'Frode Jakobsens Plads 2', 'postnr': '2720'},
    # Tilst: kaedens pin (og tidligere vores) staar 193 m fra restauranten, paa en
    # butiks-/fitnessbygning (Blomstervej 2B). Ved DAR-punktet for kaedens egen adresse,
    # Blomstervej 2R, har BBR en restaurantbygning (333, opfoert 2022) 5 m vaek, og OSM's
    # BK-omrids staar 2 m vaek; BK's pressemeddelelse 01-11-2022 aabnede den paa 'Blomstervej
    # 2R'. Pin-vagten (BK_PIN_M = 300 m) griber ikke ved 193 m (01-10-2026).
    ('Burger King', 'blomstervej 2r'): {'lat': 56.181224, 'lon': 10.124981},
    # Holstebro: 'Nyholmvej 3-6' er ikke en DAR-adresse, og pinnen staar paa en butiksbygning
    # fra 1973 (Nyholmvej 3A). CVR P 1013500246 'Burger King Holstebro' (siden 01-08-2007)
    # er knyttet til DAR Nyholmvej 8, hvor BBR har en restaurantbygning (333, opfoert 2007,
    # 364 m2) 1 m fra OSM's BK-omrids; kaeden kalder den drive-thru (01-10-2026).
    ('Burger King', 'nyholmvej 3-6'): {'street': 'Nyholmvej 8', 'lat': 56.376383, 'lon': 8.619051},
})


# ---- Espresso House (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---- Espresso House (etape 3 food, 01-10-2026: kaedens eget kaffebar-API, myespressohouse.com)
# Bygget af en efterforsker, genkoert og rettet af en skeptiker 01-10-2026 (se docstring).
# Kraever _robots_tilladt, _normal_gade_nr og _dk_postnr fra Normal-blokken. KILDEFEJL.update
# skal staa EFTER KILDEFEJL er defineret. refresh_retail.py: EJER['espressohouse'] =
# ['Espresso House'], 'espressohouse' i KAEDER og fastfood_kaeder_dk.csv i FILER (indkoblet 01-10-2026).
#
# Fire kaffebarer hvor kaedens pin ligger 151-163 m fra vores raekke for SAMME bar. Uden disse
# ville den foerste ugentlige koersel tilfoeje fire dubletter (kun-tilfoej) og melde vores fire
# raekker som mulige lukninger. KOORDINATERNE ER LAEST FRA fastfood_kaeder_dk.csv 01-10-2026.
# (Vores Espresso House-raekker er OSM-objekter; koordinaterne er OSM-kortlaeggernes.)
KILDEFEJL.update({
    # Rødovre Centrum: kaedens EGEN adresse er 'Rødovre Centrum 202' (= CVR-P-enhed 1022791946 og
    # smiley 715018); vores raekke staar 30 m fra DAR-punktet for 202, kaedens pin 163 m vaek.
    ('Espresso House', 'rødovre centrum 202'): {'lat': 55.67977, 'lon': 12.456719},
    # CPH Airport - Terminal EF: CVR-P-enheden 'Espresso House Airport Finger E' (1030322963) og
    # smiley 'Espresso House Gate E og F' (1430564) staar paa Terminalvej Airside 8, hvor vores
    # raekke staar (4 m fra DAR-punktet); kaedens tekst er 'Flyvervej 65' (et faelles lufthavns-
    # punkt), pinnen 156 m derfra. Samme bar: kaeden har ingen anden ved finger E.
    ('Espresso House', 'flyvervej 65'): {'street': 'Terminalvej Airside 8', 'lat': 55.62782, 'lon': 12.652519},
    # Plantorama Egå: smiley 'Espresso house - Plantorama Egå' (795363) og Plantoramas egne data
    # siger Grenåvej 517B; vores raekke staar 1 m fra vores Plantorama-raekke. Kaedens pin staar
    # 156 m mod nord paa DAR-punktet for 517E.
    ('Espresso House', 'grenåvej 517'): {'street': 'Grenåvej 517B', 'lat': 56.233174, 'lon': 10.294612},
    # Field's, Plan 1: smiley har baade 'Fields Plan 0' og 'Fields Plan 1'. Plan 0 matcher 23 m fra
    # 'Espresso House Fields'; Plan 1 ligger 151 m fra 'Espresso House Fields 1.' (OSM-kortlagt i
    # centret 40 m fra Plan 0). Kaedens pin for Plan 1 er blot centrets adressepunkt.
    ('Espresso House', "arne jacobsen's allé"): {'lat': 55.630121, 'lon': 12.577651},
    # Lalandia (Billund): DAR staver vejen 'Ellehammers Alle'. Med kaedens 'Allé' finder
    # adressevasken ikke kildens adresse og skriver det naermeste DAR-punkt, 'Firhøjevej 25'
    # (41 m) - afproevet med dawa.normalize_one_ex 01-10-2026. 'Ellehammers Alle 3' er Lalandia
    # Billund A/S' adresse i CVR (P 1010767160) og smiley ('Lalandia espresso house' og 'Baresso -
    # Plaza Take-away'). Kun gaden rettes; kaedens pin bevares.
    ('Espresso House', 'ellehammers allé 3'): {'street': 'Ellehammers Alle 3'},
})

ESPRESSOHOUSE_API = 'https://myespressohouse.com/beproud/api/CoffeeShop/v2'
# Selvbetjente kaffeautomater (Barista Station) og deres noter - ikke kaffebarer.
_EH_AUTOMAT = re.compile(r'barista\s*station|maskinen\s+finder\s+du', re.I)
# Kaedens egen lukkemarkering i irregularOpeningHours (Tivoli 23-12-2026: 'Sidste Åbningsdag').
_EH_SIDSTE = re.compile(r'sidste\s+(?:å|aa)bningsdag|lukker\s+permanent|lukket\s+permanent', re.I)
_EH_VEJ = re.compile(r'(?:vej|gade|all[eé]|plads|torv|boulevard|stræde|vænge|brygge|kaj)$', re.I)
# Barer kaeden STADIG lister, men som er lukket. Noegle: coffeeShopId. Hver post skal have belaeg.
_EH_LUKKET = {
    # Østerbrogade 72: CVR-P-enheden 1009077819 'Espresso House - Østerbrogade' OPHOERTE
    # 30-04-2025; ingen smiley-registrering under Espresso House paa adressen, men 'Wedogreens
    # Trianglen' (CVR 30506448, P 1032005957, startet 06-01-2026, smiley-kontrol 15-04-2026).
    # Kaeden har glemt posten og find-us-siden (id 7146, fra 2016-serien). Dens
    # preorderOnline=false er IKKE belaeg: aabne kaededrevne barer har det ogsaa (Kolding
    # Storcenter, id 7139, 02-10-2026) - se FAELDER i espressohouse().
    7146: 'Østerbrogade 72 - lukket 30-04-2025 (CVR), Wedogreens paa adressen',
}
# Sidste aabningsdag kaeden har meldt, hvis posten skulle forsvinde fra irregularOpeningHours.
# API'et viser KUN fremtidige datoer (laveste dato i hele svaret 01-10-2026 = i dag), saa en
# 'Sidste Åbningsdag' er vaek dagen efter - en regel om 'dato < i dag' kan aldrig slaa til.
_EH_SIDSTE_DAG = {
    7155: '2026-12-23',     # Tivoli, Vesterbrogade 3: irregularReason 'Sidste Åbningsdag' (laest 01-10-2026)
}
EH_VARSEL_DAGE = 7          # ugekoerslen (mandage) ser varslet hoejst 6 dage foer sidste dag


def _eh_gade(a1, a2):
    """Kaedens address1/address2 -> 'Vej nr'.

    address1 er gadefeltet, men kan have centernavn, etage, butiksnummer eller hele
    adressen ('Fields Shoppingcenter, Plan 0, Arne jacobsens Allé 12', 'Merkurvej 1D st.
    121', 'Helgeshøj Alle 32, 2630 Taastrup, Danmark', 'Skovvangen 41 6000 Kolding').
    address2 er oftest tom eller en NOTE ('Vores app kan ikke benyttes ...'); kun naar
    address1 er et rent centernavn uden tal, er address2 gaden ('Waves Shoppingcenter' |
    'Over Bølgen 10 F')."""
    a1 = _ren(a1).replace('’', "'")
    a2 = _ren(a2).replace('’', "'")
    if not re.search(r'\d', a1) and re.search(r'[^\W\d_].*\s\d', a2) and len(a2) <= 60:
        a1 = a2
    a1 = re.sub(r',?\s*(?<!\d)\d{4}\s+[^\d,]+(?:,\s*Danmark)?\s*$', '', a1)
    a1 = re.sub(r'\s+(?:opgang|indgang)\s+\S+\s*$', '', a1, flags=re.I)
    a1 = re.sub(r'\s+(?:st|stuen|kl)\.?\s*\d*\s*$', '', a1, flags=re.I)
    # 'Glostrup Shoppingcenter, Butik 19': centrets DAR-adresse ER butiksnummeret (CVR: nr. 19)
    a1 = re.sub(r'^([^\d,]+),\s*butik\s+(\d+[A-Za-z]?)$', r'\1 \2', a1, flags=re.I)
    g = _normal_gade_nr(a1)
    if not re.search(r'\d', g):
        # 'Fields Shoppingcenter, Plan 1, Arne Jacobsen's Allé' -> vejen, ikke centernavnet
        vej = [d.strip() for d in a1.split(',') if _EH_VEJ.search(d.strip())]
        g = vej[-1] if vej else g
    return g[:1].upper() + g[1:]


def espressohouse():
    """Espresso House (Espresso House Denmark A/S, CVR 10011663) fra kaedens EGET API:
        GET https://myespressohouse.com/beproud/api/CoffeeShop/v2
    Det er netop det kald espressohouse.com's 'Find us'-sider laver (useSWR i
    pages/find-us/[location]-*.js og [...slug]-*.js). Headeren Accept-Language skifter kun
    ugedagenes sprog - samme 483 poster paa da/en/sv. Ét kald, hele Norden + Tyskland.
    robots.txt (01-10-2026): myespressohouse.com svarer 404 = ingen begraensninger (RFC 9309
    2.3.1.3); espressohouse.com har 'User-agent: * / Allow: /'. Ingen naevner ClaudeBot.
    Tjekkes ved hver koersel med _robots_tilladt. (espressohouse.dk er et parkeret domaene.)

    Efterproevet 01-10-2026: 483 poster, 89 med country 'Denmark' = 63 kaffebarer + 26
    'Barista Station'. Hjemmesidens finder skjuler navne der staar mere end én gang (i praksis
    de 26 automater); sitemappet har 457 find-us-sider = 483 - 26. De 63: 54 kaedeejede (id
    71xx; 4 i Kastrup Lufthavn), 7 i Plantorama-varehuse og 2 i Lalandia (id 73xx). Heraf er
    ÉN lukket (Østerbrogade, se _EH_LUKKET) -> 62 raekker.
    KRYDSTJEK (skeptiker 01-10-2026): hver af de 62 har en smiley-registrering eller aktiv
    CVR-P-enhed paa adressen eller inden for 300 m (Rigshospitalet staar paa hospitalets
    Blegdamsvej 3A, 370 m; Lalandia Billund paa Ellehammers Alle 3, 86 m), undtagen Plantorama
    Aalborg, som Plantoramas egen side bekraefter ('Espresso House, som ligger midt i
    Plantorama Aalborg'; sidens skabelon lister de samme 7 Plantorama-barer). Kaeden HAR fjernet
    sine andre lukninger 2025-26 (CVR: Amagerbrogade 51, Bernstorffsgade 4, Søborg, Banegårds-
    pladsen 16, Viborg, Farum, Bernstorffsgade 16) og har den nyeste (The Mayor, P-enhed
    11-03-2026). Mod vores dengang 63 raekker (naermeste par, 150 m) med KILDEFEJL: 58 matchede.
    NYE (tilfoejet 02-10-2026): CPH Airport - Terminal 3 Torvet (airside; CVR P 1029940769,
    smiley 1405426), Plantorama Aalborg, Lalandia Billund (kaedens pin; Lalandia lister TO
    Espresso House i Billund - 'på Lalandia Plaza' og 'ved Adventure Tower' ved indgangen - og
    vores 'Espresso House Lalandia Billund' 246 m vaek er den anden; to OSM-objekter, to
    smiley-registreringer) og Lalandia Rødby (lalandia.dk, smiley 86674).
    KUN HOS OS (afgjort 02-10-2026): 'Espresso House Administration' (Vimmelskaftet 43 =
    hovedkontoret; smiley 'Kontorvirksomhed') - slettet; 'Espresso House Tivoli' (Bernstorffsgade
    1A) og 'Espresso House Vesterbrogade' (3B) var to raekker for kaedens ENE Tivoli-bar (én
    smiley/CVR-enhed, Vesterbrogade 3) - nu én raekke, 'Espresso House Tivoli' paa Vesterbrogade
    3B; 'Espresso House Københavns Lufthavn' stod paa lufthavnens faelles adressepunkter - smiley
    og CVR har praecis fire Espresso House i lufthavnen, ligesom kaeden; slettet, da T3 Torvet
    blev tilfoejet; 'Espresso House Lalandia Billund' og 'Lalandia Søndervig Espresso House'
    (smiley 1225327, lalandia.dk 'På Torvet') findes - beholdt; de staar i
    refresh_retail.KENDT_UDEN_KILDE og meldes som KENDT, ikke som mulige lukninger.

    FAELDER:
      * Listen er IKKE altid aktuel: Østerbrogade 72 lukkede 30-04-2025 (CVR) og staar der
        stadig, med aabningstider og egen find-us-side. Den udelades eksplicit via _EH_LUKKET.
        preorderOnline=false er IKKE et lukketegn: 02-10-2026 havde to aabne barer (Kolding
        Storcenter, Østerport) det slaaet fra med normale aabningstider, og en regel paa feltet
        meldte dem som mulige lukninger og ville have holdt en ny bar ude.
      * 'Barista Station' (id 7503xx) er selvbetjente kaffeautomater paa OK Plus-tanke,
        hospitaler og kontorer - ikke kaffebarer. Udelades paa navnet, noten 'Maskinen finder
        du ...' og dubletnavnet (talt blandt de DANSKE poster, ikke hele Norden).
      * Lukninger: 'Sidste Åbningsdag' i irregularOpeningHours (Tivoli 23-12-2026). API'et
        viser kun FREMTIDIGE datoer, saa varslet forsvinder dagen efter. Baren udelades fra
        EH_VARSEL_DAGE foer sidste dag (ugekoerslen ser det) og bagefter via _EH_SIDSTE_DAG.
        Alle syv ugedage 00:00-00:00 er kaedens egen 'Closed' (textClosed) - udelades.
      * country er en TEKST ('Denmark', 'Sweden', ...). Kraev desuden dansk postnr (4 cifre,
        ikke 39xx) og en koordinat i DK-boksen.
      * postalCode er '1050 København K', '2970  Hørsholm', kun '2770' (+ city) eller None -
        saa staar postnr og by i address1. Bynavnet er kaedens ('8000 Aarhus', '8000 Århus');
        DAR-normaliseringen af nye raekker retter det.
      * address1 kan vaere centerets butiksnummer eller en hospitalsopgang ('Lyngby Storcenter,
        Stuen 41', 'Juliane Maries Vej Opgang 4'). Match paa koordinat, ikke paa gadetekst.
      * Navnene er kaedens stednavne ('Rundetårn', 'Spinderiet', 'Scandic, The Mayor');
        navnet bliver 'Espresso House <stednavn>' uden komma, som vores raekker.
      * Lufthavnens fire (Terminal 2, Landside, Terminal 3 Torvet, Terminal EF) staar som
        almindelige kaffebarer; T3 Torvet og EF ligger efter sikkerhedskontrollen (airside).
      * CVR er IKKE en kontrolliste: P-enhederne hedder stadig 'baresso coffee' (seks), to er
        produktionskoekkener ('foodprep'), én er hovedkontoret, Næstved (Sct Mortens Gade 5D)
        er aktiv i CVR uden bar, og Plantorama/Lalandia-barerne har andre ejere.
    Forventet: 62."""
    import collections as _co, datetime as _dt
    if not _robots_tilladt(ESPRESSOHOUSE_API):
        raise RuntimeError('Espresso House: robots.txt paa myespressohouse.com forbyder nu API-stien')
    d = _json(ESPRESSOHOUSE_API, 60, headers={'Accept-Language': 'da'})
    alle = d.get('coffeeShops') if isinstance(d, dict) else None
    if not isinstance(alle, list) or not alle:
        raise RuntimeError(f'Espresso House: uventet svar fra API: {str(d)[:200]}')
    dk = [x for x in alle if _ren(x.get('country')).lower() in ('denmark', 'danmark')]
    idag = _dt.date.today()
    varsel = (idag + _dt.timedelta(days=EH_VARSEL_DAGE)).isoformat()
    antal = _co.Counter(_ren(x.get('coffeeShopName')).lower() for x in dk)
    out = []
    for x in dk:
        raa = _ren(x.get('coffeeShopName'))
        tekst = ' '.join(_ren(x.get(k)) for k in ('coffeeShopName', 'address1', 'address2'))
        if not raa or _EH_AUTOMAT.search(tekst) or antal[raa.lower()] > 1:
            continue
        if x.get('coffeeShopId') in _EH_LUKKET:
            continue
        oh = x.get('openingHours') or []
        if len(oh) >= 7 and all(str(o.get('openFrom'))[:5] == str(o.get('openTo'))[:5] == '00:00'
                                for o in oh):
            continue                          # 'Closed' alle ugens dage
        sidste = [str(i.get('irregularDay') or '')[:10] for i in (x.get('irregularOpeningHours') or [])
                  if _EH_SIDSTE.search(_ren(i.get('irregularReason')))]
        if x.get('coffeeShopId') in _EH_SIDSTE_DAG:
            sidste.append(_EH_SIDSTE_DAG[x['coffeeShopId']])
        if any(s and s < varsel for s in sidste):
            continue                          # kaedens egen sidste aabningsdag er naer eller passeret
        m = re.match(r'(\d{4})\b\s*(.*)$', _ren(x.get('postalCode'))) or \
            re.search(r'(?<!\d)(\d{4})\s+([^\d,]+)', _ren(x.get('address1')))
        pn = _dk_postnr(m.group(1)) if m else ''
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if not pn or lat is None:
            continue
        by = re.sub(r',?\s*Danmark$', '', m.group(2).strip(' ,')).strip() or _ren(x.get('city'))
        navn = re.sub(r'\s*,\s*', ' ', raa.replace('’', "'"))
        out.append({'brand': 'Espresso House', 'name': f'Espresso House {navn}',
                    'street': _eh_gade(x.get('address1'), x.get('address2')),
                    'postnr': pn, 'by': by, 'lat': lat, 'lon': lon})
    out = _ret_kildefejl(_uniq(out))
    if not 45 <= len(out) <= 85:
        raise RuntimeError(f'Espresso House: API gav {len(out)} danske kaffebarer (forventet ~62) '
                           f'- behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Sunset Boulevard (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---- Sunset Boulevard (etape 3, 01-10-2026: kaedens bestillingssystem + Lalandias egen side;
#      revideret 01-10-2026: DAR-kontrol af kaedens pins, Skejby-anker, rettet docstring)
# 18-11-2026: webshoppen er lagt om til en ny app, og det gamle API (p-bifrostbackend.sprinting.io/api/shops) svarer nu
# med en tom liste. Den nye app henter samme liste (samme felter, 47 poster) fra sin backend p-bifrostnest.sprinting.io
# (/api/v2/intusr/shops); kaldet kraever ingen saerlige headere, og vaertens robots.txt er tom. Appen gaar ogsaa gennem
# shop.sunset-boulevard.dk/api/v2/..., men den vaert svarede 403 paa robots.txt samme aften (regnes som forbud).
SUNSET_URL = ('https://p-bifrostnest.sprinting.io/api/v2/intusr/shops'
              '?tenantId=100&onlyActive=true&timeZone=Europe%2FCopenhagen')
SUNSET_LALANDIA_URL = 'https://www.lalandia.dk/da-dk/r%C3%B8dby/spis'
SUNSET_FORVENTET = (38, 60)       # 01-10-2026: 46 i bestillingssystemet + Lalandia = 47
# Kaedens pin flyttes til DAR-punktet for kaedens EGEN adresse (eksakt vej, husnr og postnr,
# ét hit), naar den ligger mere end dette derfra. Maalt 01-10-2026 paa de 46: 32 af de 33
# adresser DAR kan slaa op, staar i CSV'en paa netop DAR-punktet (0 m; Strøget: kaeden 25D,
# vi 25A); reglen retter de fem kendte pinfejl (177 m-7,2 km) og Viborg Sct. Mathias (170 m),
# flytter syv pins paa 101-144 m ind paa raekken (0 m) og flytter ingen pin vaek fra den.
# Den er sikringen for NYE restauranter: flere af de nyeste pins staar km forkert (Hammelev,
# aabnet 26-02-2026: 7,2 km), og uden kontrollen ville refresh_retail skrive en ny restaurant
# paa pinnens sted med reverse-adressen dér.
SUNSET_DAR_M = 100
# Kaedens pins, der staar forkert. Noeglen er kaedens eget restaurantnummer (shopNumber),
# fordi adresseteksten er fri tekst ('Esbjerg Storcenter Gl. Vardevej 230 Butik 29').
# KOORDINATERNE ER LAEST UD AF fastfood_kaeder_dk.csv (01-10-2026) og er DAR-adgangspunktet
# for kaedens EGEN adresse (0 m), undtagen storcentrene. Efterproevet i DAR og BBR 01-10-2026.
# Posterne her bruges uden DAR-opslag (de fem foerste ville DAR-kontrollen ogsaa rette).
SUNSET_PINFEJL = {
    # Greve: pinnen staar paa Rendebjergvej 19, 4030 Tune, 4,3 km vaek. Mosede Landevej 62 har
    # en BBR-restaurantbygning (anvendelse 333, 395 m2, opfoert 2020) 3 m fra adressepunktet.
    '12507': {'lat': 55.584644, 'lon': 12.258387},
    # Hammelev: pinnen staar ved Billundvej 5 i Vojens, 7,2 km vaek. Egemarken 11 har en
    # BBR-restaurantbygning (333, 388 m2, opfoert 2026) 3 m fra adressepunktet.
    '24552': {'lat': 55.244023, 'lon': 9.397372},
    # Tilst: pinnen staar ved Topkaervej 10, 8200 Aarhus N, 2,95 km vaek. Blomstervej 2P har en
    # BBR-restaurantbygning (333, 394 m2, 2019) 7 m fra adressepunktet.
    '12475': {'lat': 56.181372, 'lon': 10.124466},
    # Roulund: pinnen staar ved Drejebaenken 55, 386 m vest for Drejebaenken 3, der har en
    # BBR-restaurantbygning (333, 392 m2, 2023) 3 m fra adressepunktet. Ingen 333 ved pinnen.
    '14257': {'lat': 55.353858, 'lon': 10.420217},
    # Roedekro: pinnen staar paa Brunde Oest 18 (BBR 322, detailhandel), 177 m fra Kometvej 3A,
    # der har en BBR-restaurantbygning (333, 388 m2, 2018) 3 m fra adressepunktet.
    '11607': {'lat': 55.068323, 'lon': 9.360964},
    # Fire storcentre: pinnen peger paa et andet punkt i SAMME center (reverse: Oerbaekvej 75B,
    # Trekronervej 12, Arne Jacobsens Alle 4D, Gl Vardevej 230D) 158-231 m fra centrets
    # adressepunkt, hvor raekken staar. Ankeret holder ugekoerslens 150 m-match stabilt.
    '9943': {'lat': 55.382488, 'lon': 10.428085},     # Rosengaardcentret, 231 m
    '9973': {'lat': 56.448497, 'lon': 9.40556},       # Viborg Sct. Mathias Centret, 170 m
    '9924': {'lat': 55.630999, 'lon': 12.575893},     # Field's, 169 m
    '9955': {'lat': 55.508717, 'lon': 8.447385},      # Esbjerg Storcenter, 158 m
    # Skejby (Karl Krøyers Vej 15): pinnen staar 146 m fra raekken - 4 m fra graensen, og
    # navnet er ikke ens ('Aarhus - Skejby' / 'Skejby'), saa et lille ryk i pinnen gav en
    # dublet. DAR-kontrollen fanger den ikke: kaeden skriver 'Karl Krøyers vej' (lille v).
    '11495': {'lat': 56.20633, 'lon': 10.174254},
}
# Sunset i Lalandia Roedby drives af Lalandia A/S og staar IKKE (aktiv) i kaedens
# bestillingssystem ('LALANDIA A/S Sunset Rødby', inaktiv, koordinat 0,0); Lalandia skriver
# selv, at Sunset-appen ikke kan bruges dér. Restauranten bekraeftes paa Lalandias egen
# spiseside. Koordinaten er LAEST UD AF CSV'EN.
SUNSET_LALANDIA = {'brand': 'Sunset Boulevard', 'name': 'Rødby - Lalandia',
                   'street': 'Lalandia Centret 1', 'postnr': '4970', 'by': 'Rødby',
                   'lat': 54.666077, 'lon': 11.333418}
_SUNSET_LALANDIA_TEGN = re.compile(r'Sunset Boulevard\s+(?:(?!Sunset Boulevard).){0,300}?'
                                   r'(?:Åbent i dag|Holder lukket i dag|Se alle åbningstider)')
_SUNSET_IKKE_RESTAURANT = re.compile(r'(?i)\btest\b|sandkasse|food ?cost|hovedkontor|onlinepos')
# Fysiske kanaler i postens deliveryMethods (de AKTIVE kanaler; shopOptions.deliveryMethods er
# en skabelon med alle seks). Alle 46 restauranter har EAT_IN og TAKE_OUT 01-10-2026; en post
# med KUN levering er et ghost kitchen og hoerer ikke paa kortet.
_SUNSET_FYSISK = {'EAT_IN', 'TAKE_OUT', 'DRIVE_THROUGH', 'DRIVE_IN', 'PARKING_LOT'}


def _sunset_gade(s):
    """Kaedens adressetekst -> 'Vej nr'.

    'Kometvej 3A, Brunde' -> 'Kometvej 3A', 'Merkurvej 1A, st. 3' -> 'Merkurvej 1A',
    'Passagerterminalen 10 (efter check-in)' -> 'Passagerterminalen 10', 'Frederiksberggade
    25 D' -> 'Frederiksberggade 25D', 'Strevelinsvej 2B Erritsø' -> 'Strevelinsvej 2B',
    'Gl. Aarhusvej 3 Sdr. Borup' -> 'Gl. Aarhusvej 3', 'Chr. d. 8s vej 37 st. tv.' ->
    'Chr. d. 8s vej 37', '... Gl. Vardevej 230 Butik 29' -> '... Gl. Vardevej 230',
    'DREJEBÆNKEN 3' -> 'Drejebænken 3'. Centernavne foran vejen ('Esbjerg Storcenter Gl.
    Vardevej 230', 'Rosengårdscentret Grøngade 180') bliver staaende; DAR-normaliseringen i
    refresh_retail falder dér tilbage paa koordinaten."""
    s = _ren(re.sub(r'\([^)]*\)', ' ', s or ''))
    s = re.sub(r'\s+[Bb]utik\s+\d+\w*', '', s)
    s = _normal_gade_nr(s)
    s = re.sub(r'\s+(?:st|stuen)\.?(?:\s*(?:th|tv|mf)\.?)?$', '', s, flags=re.I)
    # efterhaengt bydel/landsby: 'Strevelinsvej 2B Erritsø', 'Gl. Aarhusvej 3 Sdr. Borup'
    s = re.sub(r'(\d[A-ZÆØÅ]?)(?:\s+[A-ZÆØÅ][a-zæøå]*\.?)+$', r'\1', s)
    if s.isupper():
        s = s.title()
    return s.strip(' ,')


def _sunset_dar_punkt(gade, pn):
    """DAR-adgangspunktet for kaedens egen adresse, naar DAR har den ENTYDIGT (eksakt vejnavn,
    husnr og postnr) -> (lat, lon) eller None. Rejser dawa.DawaNede ved udfald.
    Bevidst eksakt: 'Klosterparks alle 10' (Ringsted, CVR og smiley: nr. 6) og 'Rødovre Centrum
    141' slaas ikke op - en loesere soegning kunne flytte en rigtig pin til et forkert nummer."""
    import dawa
    vej, husnr = dawa.split_street(gade)
    if not (vej and husnr and pn):
        return None
    hits = dawa._q(vejnavn=vej, husnr=husnr, postnr=pn, per_side=2)
    if len(hits) != 1:
        return None
    return float(hits[0]['y']), float(hits[0]['x'])


def sunset_boulevard():
    """Sunset Boulevard (Danske Koncept Restauranter A/S, CVR 30241509, hovedkontor Nordager 26,
    Kolding; mange restauranter drives af franchiseselskaber med eget CVR, fx Lalandia A/S og
    Billund Lufthavn A/S) fra kaedens EGET bestillingssystem.

    Kilde: shop.sunset-boulevard.dk (kaedens webshop, Sprinting Software's 'Bifrost') kalder
    GET p-bifrostnest.sprinting.io/api/v2/intusr/shops?tenantId=100&onlyActive=true (indtil
    18-11-2026 p-bifrostbackend.sprinting.io/api/shops, der nu er tom). Ét kald giver
    alle aktive restauranter med restaurantnummer, adresse, koordinat, status og operatoerens
    CVR (shopOptions.vat.cvr) - 47 poster 01-10-2026: 46 restauranter + en testbutik. Tenant
    100 er Danmark; Groenland (101), Faeroeerne (102) og Harrislee (104) er egne tenants.
    ROBOTS: p-bifrostnest.sprinting.io/robots.txt er en tom fil (18-11-2026), ligesom
    p-bifrostbackend.sprinting.io's var - intet forbudt. shop.sunset-boulevard.dk svarer 403 paa
    robots.txt (18-11-2026 om aftenen) og bruges ikke. www.sunset-boulevard.dk svarer derimod 454 med en JavaScript-proof-of-work
    ('Checking your browser', simply.com) paa ALT, ogsaa robots.txt; den omgaas ikke, og
    vaerten bruges ikke. (_robots_tilladt regner 454 som 'ingen robots.txt' = tilladt.)

    Efterproevet 01-10-2026 mod de 47 CSV-raekker, Foedevarestyrelsens smiley-register, CVR,
    DAR, BBR, Lalandias, Kolding Storcenters og Billund Lufthavns egne sider og pressen:
      * Smiley-registeret har praecis 47 Sunset-restauranter, én pr. CSV-raekke (inkl.
        Lalandia under Lalandia A/S, CVR 27084303, og Billund under Billund Lufthavn A/S).
      * Alle 46 aktive restauranter svarer til en raekke. 37 ligger inden for 150 m med
        kaedens egne pins (Skejby 146 m - ankret); de 9 oevrige er SUNSET_PINFEJL (fem pins
        177 m-7,2 km forkert, bekraeftet af BBR-restaurantbygninger paa kaedens egne
        adresser, og fire storcentre). Efter rettelserne er det stoerste par 117 m (Rødovre).
      * 'Rødby - Lalandia' findes kun paa Lalandias side (se SUNSET_LALANDIA): Lalandia
        A/S driver den, aabningstider 02-04/10-2026, lukket hverdage uden for ferier.
      * Kolding Storcenter er aktiv, men webshoppen skriver 'lukket grundet renovering'
        (temporarilyClosedOptions) - den er med; centrets egen side har den aaben med
        normale tider (uge 40). Billund Lufthavn staar som 'Passagerterminalen 10 (efter
        check-in)', altsaa airside (lufthavnens side: ca. 250 pladser, efter sikkerheds-
        kontrollen), og er skjult i webshop og app; kaeden lister den som en almindelig,
        aktiv restaurant, og vi har den.
      * Hammelev (Egemarken 11) aabnede 26-02-2026 som kaedens restaurant nr. 47.
    FAELDER:
      * Koordinaten er [lon, lat] (GeoJSON-raekkefoelge), og et par poster har den som
        tekst ('12.5648168'). _dk_koord retter begge.
      * Kaedens pins kan staa km forkert, ogsaa paa de nyeste restauranter - se SUNSET_DAR_M.
        Pins mere end SUNSET_DAR_M fra DAR-punktet for kaedens egen adresse flyttes dertil;
        svarer DAR ikke, fejler henteren hoejt i stedet for at sende ukontrollerede pins
        videre til den automatiske tilfoejelse.
      * Uden onlyActive (og med onlyActive=true) kommer kun de aktive; onlyActive=false giver
        79 poster: 32 inaktive ekstra - lukkede (Klostertorvet, Hovedbanegaarden, Esbjerg
        Kongensgade, Lyngby Kulturhus (i dag Jagger) og Koebmagergade 43 (i dag Otto Pizza,
        samme koncern som Jagger), og de fire Grab'nGo-forsoeg Toender, Lemvig, Svendborg
        Nyborgvej 2A og Varde Vestre Landevej 82, lukket 2024-25 ifoelge pressen), test- og
        driftsposter og Thorshavn med postnr '100'. De fire Grab'nGo-steder har stadig aktive
        P-enheder i CVR (CVR halter), men ingen smiley-registrering. onlyActive=true skrives
        eksplicit, saa en aendret standard ikke slipper de lukkede ind.
      * En aktiv testbutik ('Test-Sprinting Software', koordinat 0,0, by 'TEST') - den
        frafiltreres paa navn og koordinat. En post med kun 'DELIVERY' i deliveryMethods
        (ghost kitchen) springes over; der er ingen 01-10-2026.
      * Navnet: shopNameAlias er kaedens korte stednavn ('Greve', 'Aarhus, Skejby'). Vores
        stil er '<By>' eller '<By> - <Sted>', saa ', ' bliver ' - ' (32 af 47 er ens med
        vores efter refresh_retails navnenormalisering; 'Aarhus - Skejby' hedder hos os
        'Skejby'). De parres paa afstand. Gaden er fri tekst - se _sunset_gade -, og zip kan
        vaere '5220 ' eller '1561' (Havneholmen; DAR og CVR siger ogsaa 1561, og CSV'en har
        1561 fra 02-10-2026).
        Kaedens husnummer er ikke altid det registrerede (Ringsted 'Klosterparks alle 10',
        CVR og smiley nr. 6; Strøget '25 D', CVR og smiley 25A) - vores raekker er rigtige.
    Forventet: 47 (46 + Lalandia)."""
    import dawa
    if not _robots_tilladt(SUNSET_URL):
        raise RuntimeError('sunset_boulevard: robots.txt paa p-bifrostnest.sprinting.io '
                           'forbyder nu /api/v2/intusr/shops - henter ikke')
    data = _json(SUNSET_URL, 90, headers={'Accept': 'application/json'})
    if not isinstance(data, list):
        raise RuntimeError(f'sunset_boulevard: uventet svar: {str(data)[:200]}')
    poster = []
    for x in data:
        a = x.get('shopAddress') or {}
        navn_raa = _ren(x.get('shopName'))
        if not x.get('shopIsActive') or _SUNSET_IKKE_RESTAURANT.search(navn_raa):
            continue
        if (a.get('country') or 'DK').strip().upper() != 'DK':
            continue
        kanaler = {str(m).upper() for m in (x.get('deliveryMethods') or []) if isinstance(m, str)}
        if kanaler and not kanaler & _SUNSET_FYSISK:      # kun levering: ghost kitchen
            continue
        k = x.get('shopCoordinates') or [None, None]
        lat, lon = _dk_koord(k[1], k[0]) if len(k) == 2 else (None, None)
        pn = _dk_postnr(a.get('zip'))
        if lat is None or not pn:
            continue
        sted = _ren(x.get('shopNameAlias')) or re.sub(r'^Sunset Boulevard[,\s]*', '', navn_raa)
        poster.append((str(x.get('shopNumber')).strip(),
                       {'brand': 'Sunset Boulevard', 'name': sted.replace(', ', ' - '),
                        'street': _sunset_gade(a.get('street')), 'postnr': pn,
                        'by': _ren(a.get('city')), 'lat': lat, 'lon': lon}))

    def kontroller(p):
        nr, r = p
        rettet = SUNSET_PINFEJL.get(nr)
        if rettet:
            r['lat'], r['lon'] = rettet['lat'], rettet['lon']
            return r
        try:
            punkt = _sunset_dar_punkt(r['street'], r['postnr'])
        except Exception as e:      # dawa.DawaNede, NoegleMangler, netfejl
            raise RuntimeError(f'sunset_boulevard: DAR svarede ikke ved pin-kontrollen '
                               f'({type(e).__name__}: {dawa._skrub(e)[:120]}) - sender ikke '
                               f'ukontrollerede pins videre') from None
        if punkt and _afst_m(r['lat'], r['lon'], *punkt) > SUNSET_DAR_M:
            r['lat'], r['lon'] = round(punkt[0], 6), round(punkt[1], 6)
        return r
    out = _map(kontroller, poster, workers=8)
    # Lalandia: kun hvis Lalandias egen spiseside stadig har restauranten MED aabningstider.
    # Navnet alene duer ikke: siden skriver ogsaa 'Sunset Boulevard App ... kan ikke benyttes'.
    # Et udfald her koster kun én 'MULIG LUKNING'-linje i rapporten, saa det faelder ikke
    # hele kaeden.
    try:
        if _robots_tilladt(SUNSET_LALANDIA_URL) and _SUNSET_LALANDIA_TEGN.search(
                _ren(re.sub(r'<[^>]+>', ' ', _text(SUNSET_LALANDIA_URL, 60)))):
            out.append(dict(SUNSET_LALANDIA))
    except Exception:
        pass
    out = _uniq(out)
    lo, hi = SUNSET_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'sunset_boulevard: {len(out)} restauranter (forventet ~47) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Jagger (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ---- Jagger (etape 3, 01-10-2026: kaedens HeapsGo-webshop; revideret 01-10-2026: kun
#      noeglehovedet sendes, robots-tjek foer genlaesning af noeglen, efterproevning i docstring)
JAGGER_URL = ('https://drinks.heapsapp.com/api/v0/venues-list-all/default'
              '?latitude=55.68&longitude=12.57')
JAGGER_WEBSHOP = 'https://jagger.heapsgo.com/'
# Webshoppens OFFENTLIGE klientnoegle: den staar i jagger.heapsgo.com/app-*.js og sendes af
# enhver browser, der aabner webshoppen (samme slags som LIDL_KEY). Ingen tilmelding. Skifter
# den, laeses den igen fra webshoppens bundle (se _jagger_noegle).
JAGGER_NOEGLE = '37e6443f-1fea-4559-b286-ca0f86d688ae'
JAGGER_FORVENTET = (12, 30)       # 01-10-2026: 18


def _jagger_noegle():
    """Laes X-Drinks-Api-Key ud af webshoppens app-bundle -> noeglen el. None."""
    try:
        if not _robots_tilladt(JAGGER_WEBSHOP):
            return None
        h = _text(JAGGER_WEBSHOP, 60)
        for js in re.findall(r'src="(/app-[0-9a-f]+\.js)"', h):
            m = re.search(r'"X-Drinks-Api-Key"\s*:\s*"([0-9a-f-]{20,})"',
                          _text(urllib.parse.urljoin(JAGGER_WEBSHOP, js), 60))
            if m:
                return m.group(1)
    except Exception:
        return None
    return None


def _jagger_adresse(s):
    """'Rødovre Centrum 1M, st. 43, 2610 Rødovre' -> ('Rødovre Centrum 1M', '2610', 'Rødovre').
    Kaeden skriver ogsaa uden komma ('Falkoner Allé 21  2000 Frederiksberg'), med smaat
    husbogstav ('Sluseholmen 12a') og forkortet ('Göteborg Pl. 19', 'H.C Andersens Boulevard')."""
    s = _ren(s)
    m = re.search(r'[,\s]\s*(\d{4})\s+([^,\d]*)$', s)
    if not m:
        return _normal_gade_nr(s), '', ''
    gade = _normal_gade_nr(s[:m.start()].strip(' ,'))
    gade = re.sub(r'(\d)([a-zæøå])$', lambda k: k.group(1) + k.group(2).upper(), gade)
    return gade, m.group(1), m.group(2).strip()


def jagger():
    """Jagger (Jagger Copenhagen ApS / Jagger Junk ApS, CVR 37319627, 'BUZZ CPH' med OTTO og
    RITTA) fra kaedens EGEN webshop.

    Kilde: jagger.heapsgo.com - Jaggers webshop paa HeapsGo-platformen (samme platform som
    kaedens app 'BUZZ CPH', Android-pakke com.heapsgo.jagger.android) - kalder GET
    drinks.heapsapp.com/api/v0/venues-list-all/default?latitude=..&longitude=.. med
    webshoppens offentlige klientnoegle (X-Drinks-Api-Key, se JAGGER_NOEGLE; andre hoveder
    behoeves ikke). Ét kald giver ALLE restauranter (links: kun 'all', ingen sider) med navn,
    adresse, koordinat, landekode og is_open/open_for_orders; latitude/longitude styrer kun
    sorteringen. Jagger Norway (Oslo) er en anden organisation og kommer ikke med.
    ROBOTS: drinks.heapsapp.com/robots.txt er 'User-agent: *' uden regler, og
    jagger.heapsgo.com siger 'Allow: /'. www.jagger.dk og alle *.jagger.dk (wildcard-DNS til
    simply.com) svarer 454 med en JavaScript-proof-of-work - den omgaas ikke.

    Efterproevet 01-10-2026 mod de 18 CSV-raekker, DAR, kaedens karriereside
    (careers.buzzcph.com/en/locations: 18 danske + 2 i Oslo), CVR og Foedevarestyrelsens
    smiley-register (18 Jagger-restauranter under CVR 37319627 + hovedkontor + et eksternt
    koekken i Roedekro, der ikke er en restaurant):
      * 18/18 parret inden for 150 m (stoerst foer rettelserne: Indre By 112 m, FRB. Centret
        83 m, Roedovre 75 m); 17 navne var ordret som vores ('Jagger Rødovre Centrum' hed hos
        os 'Jagger Rødovre'; omdoebt 02-10-2026). Ingen mangler og ingen ekstra. Kaedens pins staar hoejst 42 m
        fra DAR-punktet for dens egen adresse, hvor DAR kan slaa den op (13 af 18).
      * Rettet i CSV'en 02-10-2026: 'Jagger Indre By' stod paa Koebmagergade 43, som er Otto Pizza (CVR P
        1022924695, smiley 'Otto Pizza'). Jagger er Koebmagergade 29: webshoppen, CVR P
        1032714540 og smiley 1593025 'Jagger - KMG 29'; kaedens pin staar 1 m fra
        DAR-punktet for nr. 29. Ogsaa 'Jagger Strandlodsvej' stod paa 15D, som er Pizza
        Ottos enhed (CVR) - Jagger er 15A ifoelge kaeden (pin 1 m fra DAR 15A), 15E ifoelge
        CVR og smiley; 'Jagger Søborg' stod paa nr. 35, 2870 - CVR og smiley siger 35A,
        2860 Søborg; 'Jagger Rødovre' paa 1R (Sunset Boulevards nummer) - Jagger er 1M.
        Ugekoerslen saa det ikke (parret paa navn/afstand).
    FAELDER:
      * Uden X-Drinks-Api-Key svarer API'et 400 'Api key or api name missing', med en forkert
        noegle 400 'Invalid api key format'. Noeglen laeses igen fra webshoppens app-*.js,
        hvis den gamle afvises (400/401/403).
      * address er fri tekst og ikke altid en DAR-adresse: 'H.C Andersens Boulevard 12',
        'Göteborg Pl. 19', 'Søborg Hovedgade 35, 2860 Søborg' (DAR: 35 er 2870 Dyssegård,
        35A-D er 2860), 'Rødovre Centrum 1M, st. 43' (karrieresiden: '1 R, 1, 202').
      * dawa._loose fjerner 'é' i stedet for at goere det til 'e', saa 'Falkoner Allé 84'
        ikke genkendes som DAR's 'Falkoner Alle' og normaliseres til nabonummeret 86. Det
        rammer kun NYE raekker (eksisterende matches paa afstand).
      * Platformen baerer ogsaa OTTO og RITTA (samme CVR, ofte paa naboadressen); kun
        titler, der begynder med 'Jagger', tages med. Et rent leveringskoekken (kun
        'courier' i shop_collection_methods) springes over; der er ingen 01-10-2026.
    Forventet: 18."""
    if not _robots_tilladt(JAGGER_URL):
        raise RuntimeError('jagger: robots.txt paa drinks.heapsapp.com forbyder nu /api/ - henter ikke')

    def hent(noegle):
        return _json(JAGGER_URL, 60, headers={'Accept': 'application/json',
                                              'X-Drinks-Api-Key': noegle})
    try:
        d = hent(JAGGER_NOEGLE)
    except urllib.error.HTTPError as e:
        if e.code not in (400, 401, 403):
            raise
        ny = _jagger_noegle()
        if not ny or ny == JAGGER_NOEGLE:
            raise RuntimeError(f'jagger: API\'et afviste klientnoeglen (HTTP {e.code}), og '
                               f'webshoppens bundle har ingen ny')
        d = hent(ny)
    poster = ((d or {}).get('venues') or {}).get('items')
    if not isinstance(poster, list):
        raise RuntimeError(f'jagger: uventet svar: {str(d)[:200]}')
    out = []
    for x in poster:
        navn = _ren(x.get('title'))
        if (x.get('country_alpha_3_code') or '').upper() != 'DNK' or not navn.lower().startswith('jagger'):
            continue
        # Alle 18 har 'pickup' og 'eat-in' 01-10-2026; kun 'courier' = rent leveringskoekken.
        metoder = {str(m).lower() for m in (x.get('shop_collection_methods') or [])}
        if metoder and not metoder & {'pickup', 'eat-in'}:
            continue
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        gade, pn, by = _jagger_adresse(x.get('address'))
        if lat is None:
            continue
        out.append({'brand': 'Jagger', 'name': navn, 'street': gade, 'postnr': _dk_postnr(pn),
                    'by': by, 'lat': lat, 'lon': lon})
    out = _uniq(out)
    lo, hi = JAGGER_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'jagger: {len(out)} restauranter (forventet ~18) - behandles som en '
                           f'koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Domino's Pizza (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
# ================================================================ ETAPE 3b: SPISESTEDER, SMAA KAEDER
# ---- Domino's, MAX, Five Guys, KFC og Cocks & Cows (etape 3b, 01-10-2026: bygget af en
#      efterforsker, genkoert og efterproevet af en skeptiker samme dag; kaedernes egne lister,
#      robots.txt laest i haanden, efterproevet mod fastfood_kaeder_dk.csv, CVR (Datafordeleren),
#      Foedevarestyrelsens smiley-register (pub.fvst.dk/publikationer/Smileydata.xml), OSM og presse).
#      Alle fem returnerer maerket som i CSV'en: "Domino's Pizza", 'Max Burgers', 'Five Guys',
#      'KFC', 'Cocks & Cows'. kfc og cocks_cows er KUN til rapport (refresh_retail.KUN_RAPPORT):
#      KFC's population er en kontaktformular og adresserne CVR's/DAR's, og Cocks & Cows' gitter
#      vedligeholdes ikke (lufthavnens kort stod der 9 maaneder efter lukningen). Kraever
#      _robots_tilladt, _dk_postnr, _aabner_senere, _normal_gade_nr og _oil_geokod ovenfor.

DOMINOS_URL = 'https://www.dominos.dk/butikker'
DOMINOS_FORVENTET = (3, 25)          # 01-10-2026: 6 (kaeden genaabnede i DK i 2025-26)
# 'Kommer snart' / 'Coming soon' uden ordet 'åbner' fanges ikke af _aabner_senere.
_DOMINOS_SENERE = re.compile(r'(?i)\b(?:snart|coming soon)\b')


def dominos():
    """Domino's Pizza fra kaedens EGEN butiksliste (www.dominos.dk/butikker).

    Kilde: siden er server-renderet React. Hele butikslisten ligger i den indlejrede
    app-state som "shops": [...] med ID, Area, Address, Zip, City, Latitude, Longitude,
    IsHidden, Disabled og NotificationText; /butikker viser de samme 6 som synlig tekst, og
    forsiden har samme liste. Ét kald. api.dominos.dk bruges ikke.
    robots.txt: www.dominos.dk/robots.txt svarer 404 (01-10-2026) = ingen regler (RFC 9309
    2.3.1.3); api.dominos.dk ligeledes 404.

    Efterproevet 01-10-2026 mod fastfood_kaeder_dk.csv (6 Domino's-raekker): 6/6 genfundet
    paa 0 m (raekkerne kom fra denne liste), ingen mangler. CVR har praecis 6 aktive
    P-enheder under kaedens tre franchisetagere - IndDk ApS (44962233: Hvidovre, Rødovre
    Port), Trio NVN ApS (45303071: Amagerbrogade, Slagelse) og T&M ApS (45060039: Roskilde,
    Greve) - og alle 6 adresser har en smiley-registrering (Roskilde under 'T&M ApS').
    Kaeden oplyser intet samlet antal.

    FAELDER:
      * Filtrér IKKE paa Status/StoreStatus: de ligner 'aaben lige nu' (1 for alle kl. 14,
        ved siden af StoreClosesIn i sekunder), og saa ville en koersel om natten melde alle
        butikker lukket. Kun IsHidden og Disabled (betydningen er ikke dokumenteret, men en
        skjult/deaktiveret butik skal ikke tilfoejes automatisk; det giver hoejst en 'mulig
        lukning' til gennemsyn) og en NotificationText som 'Åbner den ...' (_aabner_senere)
        eller 'Kommer snart' / 'Coming soon' holder en butik ude.
      * Kun levering (AcceptsPickup false, AcceptsDelivery true) er et leveringskoekken, ikke
        et spisested, og springes over. 01-10-2026 tager alle 6 imod afhentning og levering.
      * Kaeden skriver 'Over bølgen 37'; DAR, CVR og smiley siger 'Over Bølgen 37A' (Greve
        Waves). Koordinaten er rigtig (11 m fra DAR-punktet for 37A), og raekken matches paa
        den. Ligeledes 'Sdr. Stationsvej' (DAR: 'Sdr.Stationsvej').
      * Butiks-ID 1 findes ikke (listen har ID 2-7); det er ikke en fejl.
      * Navnet er "Domino's <Area>" som i CSV'en ("Domino's Greve Waves").
    Forventet: 6."""
    if not _robots_tilladt(DOMINOS_URL):
        raise RuntimeError(f'dominos: robots.txt forbyder nu {DOMINOS_URL} - henter ikke')
    h = _text(DOMINOS_URL, 60)
    m = re.search(r'"shops"\s*:\s*\[', h)
    if not m:
        raise RuntimeError('dominos: "shops" findes ikke paa /butikker - siden er lavet om')
    out = []
    for s in json.loads(_balanced(h, h.index('[', m.start()), '[', ']')):
        note = _ren(s.get('NotificationText'))
        if s.get('IsHidden') or s.get('Disabled') or _aabner_senere(note) or _DOMINOS_SENERE.search(note):
            continue
        if s.get('AcceptsPickup') is False and s.get('AcceptsDelivery'):
            continue                          # kun levering - ikke et spisested
        pn = _dk_postnr(s.get('Zip'))
        lat, lon = _dk_koord(s.get('Latitude'), s.get('Longitude'))
        omraade = _ren(s.get('Area'))
        if not pn or lat is None or not omraade:
            continue
        out.append({'brand': "Domino's Pizza", 'name': f"Domino's {omraade}",
                    'street': _ren(s.get('Address')), 'postnr': pn, 'by': _ren(s.get('City')),
                    'lat': lat, 'lon': lon})
    out = _uniq(out)
    lo, hi = DOMINOS_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'dominos: {len(out)} butikker (forventet {lo}-{hi}) - behandles som '
                           f'en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Max Burgers (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
MAX_URL = 'https://www.max.dk/find-max/restauranter/'
MAX_FORVENTET = (4, 20)              # 01-10-2026: 6


def _max_navn(navn, gade):
    """Kaedens restaurantnavn i CSV'ens stil: 'Gammeltorv København | MAX.' -> 'Gammeltorv
    København', 'MAX Hovedbanegården, Banegårdspladsen 6.' -> 'MAX Hovedbanegården',
    'Ringsted ' -> 'Ringsted'. En hale der blot er gadeadressen skaeres af."""
    s = re.sub(r'\s*\|\s*MAX\.?\s*$', '', _ren(navn), flags=re.I).strip(' .')
    g = _ren(gade).strip(' .')
    if g and s.lower().endswith(', ' + g.lower()):
        s = s[:-(len(g) + 2)].strip(' ,')
    return s or g


def max_burgers():
    """MAX Burgers (WE LOVE BURGERS A/S, CVR 34613052) fra kaedens EGEN restaurantliste.

    Kilde: www.max.dk/find-max/restauranter/ (Episerver). Listen er indlejret i HTML'en som
    data-props paa <div data-app="RestaurantList"> (HTML-escapet JSON): countryId 'da' og
    restaurants med name, streetAddress, postalCode ('1457 København'), latitude, longitude,
    link, hasDriveIn og openingHours. Ét kald.
    robots.txt: www.max.dk/robots.txt omdirigerer (301) til /robots.txt/: 'User-agent: * /
    Allow: / / Disallow: /episerver/*' (01-10-2026).

    Efterproevet 01-10-2026 mod fastfood_kaeder_dk.csv (6 MAX-raekker): 6/6 genfundet paa
    0 m, ingen mangler. CVR: WE LOVE BURGERS A/S har praecis 6 restaurant-P-enheder (plus
    selskabets egen P-enhed paa Gammeltorv 4), og alle 6 har en smiley-registrering.
    Kaedens 'MAX har {0} restauranter i {1}' regnes i browseren af samme liste - intet
    uafhaengigt antal.

    FAELDER:
      * Brug IKKE sitemap'et: det har en 7. restaurantside, /copenhagen-5---dybbolsbro/,
        uden adresse og med 'Midlertidigt lukket' - en tom pladsholder ved siden af den
        rigtige Kaktus-side (/copenhagen-cactus/). Listen har kun de 6.
      * postalCode er 'postnr by' i ét felt, og kaedens postnummer er ikke altid DAR's:
        Hovedbanegården staar som 1577, DAR, CVR og smiley siger Banegårdspladsen 6, 1570.
        Koordinaten er rigtig (0 m), og normaliseringen tager postnr fra DAR.
      * Kaeden skriver 'Klosterparks Allé 20' (DAR: 'Klosterparks Alle').
      * Navnene er uensartede hos kaeden; _max_navn giver CSV'ens navn for 4 af 6. Vores
        'BIG Shopping, Herlev' og 'Copenhagen, Kaktus (Dybbølsbro)' er haandrettede og
        matches paa naerhed (0 m).
      * En restaurant uden aabningstider springes over (ligner en pladsholder/ikke aabnet).
    Forventet: 6."""
    if not _robots_tilladt(MAX_URL):
        raise RuntimeError(f'max_burgers: robots.txt forbyder nu {MAX_URL} - henter ikke')
    h = _text(MAX_URL, 60)
    tag = re.search(r'<[^>]*data-app="RestaurantList"[^>]*>', h)
    m = re.search(r'data-props="([^"]*)"', tag.group(0)) if tag else None
    if not m:
        raise RuntimeError('max_burgers: RestaurantList findes ikke paa siden - siden er lavet om')
    d = json.loads(_html.unescape(m.group(1)))
    if (d.get('countryId') or '').lower() != 'da':
        raise RuntimeError(f"max_burgers: countryId er {d.get('countryId')!r}, ikke 'da'")
    out = []
    for r in d.get('restaurants') or []:
        mm = re.match(r'\s*(\d{4})\s*(.*)$', _ren(r.get('postalCode')))
        pn = _dk_postnr(mm.group(1)) if mm else ''
        lat, lon = _dk_koord(r.get('latitude'), r.get('longitude'))
        if not pn or lat is None or not r.get('openingHours') or _aabner_senere(r.get('name') or ''):
            continue
        out.append({'brand': 'Max Burgers', 'name': _max_navn(r.get('name'), r.get('streetAddress')),
                    'street': _ren(r.get('streetAddress')), 'postnr': pn,
                    'by': _ren(mm.group(2)) or _ren(r.get('city')), 'lat': lat, 'lon': lon})
    out = _uniq(out)
    lo, hi = MAX_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'max_burgers: {len(out)} restauranter (forventet {lo}-{hi}) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Five Guys (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; godkendt)
FIVEGUYS_ROD = 'https://restaurants.fiveguys.dk/'
FIVEGUYS_FORVENTET = (1, 15)         # 01-10-2026: 2
_FG_DAGE = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
# Et komma-led der kun er et vejtype-ord + husnummer, hoerer til leddet foer det.
_FG_VEJHALE = re.compile(r'(?i)(?:all[eé]|vej|gade|plads|boulevard|torv|stræde|brygge|vænge|'
                         r'park|have|kaj)\s+\d+\s*[A-Za-zÆØÅæøå]?')


def _fg_dokument(url):
    """Yext Pages: sidens data ligger som pageProps: JSON.parse(decodeURIComponent("..."))."""
    if not _robots_tilladt(url):
        raise RuntimeError(f'fiveguys: robots.txt forbyder nu {url} - henter ikke')
    m = re.search(r'pageProps:\s*JSON\.parse\(decodeURIComponent\("(.*?)"\)\)', _text(url, 60), re.S)
    if not m:
        raise RuntimeError(f'fiveguys: pageProps findes ikke paa {url} - siden er lavet om')
    return json.loads(urllib.parse.unquote(m.group(1))).get('document') or {}


def _fg_gade(line1):
    """'1-503, Arne Jacobsens, Allé 12' -> 'Arne Jacobsens Allé 12'; lejemaalet ('1-503')
    fjernes, og kommaet midt i vejnavnet lukkes. 'Kalvebod Brygge 59' er uaendret."""
    dele = [d.strip() for d in _ren(line1).split(',') if d.strip()]
    dele = [d for d in dele if not re.fullmatch(r'[\d\s\-–/.]+', d)]
    led = []
    for d in dele:
        if led and _FG_VEJHALE.fullmatch(d) and not re.search(r'\d', led[-1]):
            led[-1] = f'{led[-1]} {d}'
        else:
            led.append(d)
    med_nr = [d for d in led if re.search(r'[^\W\d_].*\s\d', d)]
    return med_nr[0] if med_nr else (led[0] if led else '')


def fiveguys():
    """Five Guys fra kaedens EGEN restaurantfinder (restaurants.fiveguys.dk, Yext Pages).

    Kilde: forsiden er Yext-mappen 'All Locations' (document.dm_directoryChildren = byerne,
    hver med slug og dm_baseEntityCount); hver byside (/copenhagen) har restauranterne i
    document.dm_directoryChildren med address {line1, line2, city, postalCode, countryCode},
    geomodifier, hours, slug og yextDisplayCoordinate. Data staar URL-kodet i
    'pageProps: JSON.parse(decodeURIComponent("..."))'. 1 + antal byer kald (2 i dag).
    robots.txt: 'User-agent: * / Disallow: /directory' - forsiden og bysiderne er tilladte
    (01-10-2026). www.fiveguys.dk (WordPress) har ingen restaurantliste.

    Efterproevet 01-10-2026: kaeden har 2 restauranter (dm_baseEntityCount 2):
      * Field's: samme restaurant som vores raekke, men kaedens punkt ligger 263 m fra den.
        Vores raekke staar paa DAR-punktet for centrets adresse (Arne Jacobsens Allé 12, midt
        paa vestsiden); restauranten ligger ved hovedindgangen under Nordisk Film Biografer
        med egen indgang udefra (presse ved aabningen 29-06-2026), og kaedens punkt
        reverse-geokoder til Ørestads Boulevard 102C ved hovedindgangen. Vores koordinat er
        rettet til kaedens 02-10-2026 (0 m), saa der kommer ingen KOORD-AFVIGELSE.
      * Fisketorvet, Kalvebod Brygge 59, Kajen Food Hall plan 1, tilfoejet 02-10-2026: aabnede
        03-08-2026 (Westfield/presse), smiley 1588245 'Five Guys Fisketorvet' (kontrolleret
        02-09-2026), CVR 45805492 'FG Fisketorvet ApS'.

    FAELDER:
      * line1 er rodet: '1-503, Arne Jacobsens, Allé 12' (lejemaal + komma midt i
        vejnavnet) - se _fg_gade. city er engelsk ('Copenhagen'); normaliseringen tager
        postnr/by fra DAR.
      * CVR hjaelper ikke med adresserne: begge selskaber (FG Fields ApS, FG Fisketorvet ApS)
        og deres P-enheder staar paa kontoradressen Kalvebod Brygge 39.
      * Fisketorvets Yext-punkt ligger 139 m fra DAR-punktet for Kalvebod Brygge 59 (stort
        center); kaedens punkt bruges.
      * En restaurant uden aabningstider er 'coming soon' (_site.c_comingSoonOpenHours er
        'opening') og springes over.
      * Antallet af restauranter paa bysiderne skal stemme med forsidens dm_baseEntityCount,
        ellers AFBRYDES der.
      * Navn: 'Five Guys ' + geomodifier uden bynavnet ("Field's Copenhagen" -> "Five Guys
        Field's", som i CSV'en).
    Forventet: 2."""
    rod = _fg_dokument(FIVEGUYS_ROD)
    byer = [b for b in rod.get('dm_directoryChildren') or [] if b.get('slug')]
    if not byer:
        raise RuntimeError('fiveguys: forsiden har ingen byer (dm_directoryChildren) - siden er lavet om')
    oplyst = sum(int(b.get('dm_baseEntityCount') or 0) for b in byer)
    alle = []
    for b in byer:
        alle += _fg_dokument(urllib.parse.urljoin(FIVEGUYS_ROD, urllib.parse.quote(b['slug'])))\
            .get('dm_directoryChildren') or []
    if len(alle) != oplyst:
        raise RuntimeError(f'fiveguys: bysiderne har {len(alle)} restauranter, forsiden siger '
                           f'{oplyst} - en side er i stykker')
    out = []
    for x in alle:
        a = x.get('address') or {}
        if (a.get('countryCode') or 'DK').upper() != 'DK':
            continue
        if not any(((x.get('hours') or {}).get(d) or {}).get('openIntervals') for d in _FG_DAGE):
            continue                       # coming soon
        c = x.get('yextDisplayCoordinate') or {}
        lat, lon = _dk_koord(c.get('latitude'), c.get('longitude'))
        pn = _dk_postnr(a.get('postalCode'))
        if lat is None or not pn:
            continue
        by = _ren(a.get('city'))
        sted = _ren(x.get('geomodifier'))
        if by and sted.lower().endswith(' ' + by.lower()):
            sted = sted[:-(len(by) + 1)].strip()
        out.append({'brand': 'Five Guys', 'name': f'Five Guys {sted}'.strip(),
                    'street': _fg_gade(a.get('line1')), 'postnr': pn,
                    'by': {'copenhagen': 'København'}.get(by.lower(), by), 'lat': lat, 'lon': lon})
    out = _uniq(out)
    lo, hi = FIVEGUYS_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'fiveguys: {len(out)} restauranter (forventet {lo}-{hi}) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Starbucks (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; kun rapport)
# ---- Starbucks (etape 3, 01-10-2026: Starbucks' egen globale butiksfinder; revideret 01-10-2026:
#      et svar, der ikke er en liste, er en fejl - ikke et tomt omraade; KUN_RAPPORT, se docstring)
STARBUCKS_URL = 'https://www.starbucks.com/apiproxy/v1/locations?lat=%s&lng=%s'
STARBUCKS_FORVENTET = (12, 25)    # 01-10-2026: 17
# API'et svarer med butikkerne inden for 25 miles (40,2 km) af punktet. De 30 punkter er
# valgt (graadig maengdedaekning, 01-10-2026), saa ALLE 3.113 forskellige butikskoordinater i
# de fem CSV'er - dvs. hele det beboede Danmark inkl. Bornholm, Laesoe og Anholt - ligger
# hoejst 36 km fra et punkt. Kaldene gaar ét ad gangen med STARBUCKS_PAUSE imellem: fire
# parallelle traade udloeste 01-10-2026 Akamais 'Access Denied' (403) efter ca. 30 kald.
_SB_GITTER = [(54.8, 11.6), (54.9, 9.2), (54.9, 10.25), (55.0, 12.35), (55.0, 14.75),
              (55.1, 9.2), (55.2, 10.7), (55.3, 8.9), (55.3, 11.75), (55.4, 8.0),
              (55.4, 9.35), (55.5, 9.95), (55.7, 8.75), (55.7, 11.3), (55.8, 12.2),
              (55.9, 10.55), (55.9, 12.65), (56.0, 8.6), (56.0, 9.65), (56.3, 8.0),
              (56.3, 9.8), (56.4, 8.75), (56.4, 11.45), (56.5, 10.4), (56.7, 9.8),
              (56.7, 10.1), (56.8, 8.6), (56.9, 9.2), (57.3, 10.1), (57.5, 10.7)]
STARBUCKS_PAUSE = 2.0             # sekunder mellem kaldene
# Starbucks' pins, der staar forkert. Noeglen er Starbucks' storeNumber. KOORDINATERNE (og
# gaden) ER LAEST UD AF fastfood_kaeder_dk.csv (01-10-2026). Efterproevet i DAR 01-10-2026.
STARBUCKS_PINFEJL = {
    # 'Copenhagen Fisketorvet Fotex' (i foetex, Fisketorvet): pinnen staar paa Blytsvej 11,
    # 2000 Frederiksberg, 3,4 km fra centret. Raekken staar 75 m fra DAR-punktet for
    # Havneholmen 3 (DAR-postnr 1561) og 55 m fra vores foetex Fisketorvet.
    '25903-242948': {'street': 'Havneholmen 3', 'postnr': '1561', 'lat': 55.661794, 'lon': 12.560741},
    # 'Bilka Skalborg': pinnen staar paa den anden side af Hobrovej (reverse: Hobrovej 465E),
    # 219 m fra DAR-punktet for Bilkas Hobrovej 450; raekken staar 2 m fra det.
    '23109-224384': {'lat': 57.004707, 'lon': 9.87618},
    # 'Odense Rosengaardcenter': pinnen giver Goertlervej 6 i centret, 154 m fra raekken
    # (Oerbaekvej 75C; DAR-punktet 35 m derfra). Samme center - raekken er ankeret.
    '83408-313034': {'street': 'Ørbækvej 75C', 'lat': 55.383018, 'lon': 10.427913},
}


def _starbucks_gade(a):
    """Starbucks' adresselinje -> 'Vej nr' (stadig i Starbucks' ASCII-stavning).
    'Vesterbrogade 1e, 1550 Copenhaguen' -> 'Vesterbrogade 1e', 'Oerbaekvej 75 5220 Odense'
    -> 'Oerbaekvej 75', 'Vestergade 21 Fyn' -> 'Vestergade 21'."""
    s = _ren(a.get('streetAddressLine1'))
    s = re.sub(r',?\s*\d{4}\s+[^\d,]+$', '', s)
    s = re.sub(r'(\d\s?[A-Za-z]?)\s+[A-Z][a-z]+$', r'\1', s)
    return s.strip(' ,')


def starbucks():
    """Starbucks i Danmark (Salling Group som licenstager, 'DANSK'; Koebenhavns Hovedbanegaard
    drives af SSP) fra Starbucks' EGEN butiksfinder.

    Kilde: www.starbucks.com/store-locator kalder GET /apiproxy/v1/locations?lat=..&lng=..
    (kraever 'X-Requested-With: XMLHttpRequest', ellers 400) og faar butikkerne inden for
    25 miles af punktet med storeNumber, navn, adresse, koordinat og licenstager
    (marketBusinessUnitCode). Der er ingen landeliste, saa Danmark daekkes af _SB_GITTER.
    starbucks.dk er en parkeret domaene uden indhold. ROBOTS: www.starbucks.com/robots.txt
    er 'User-agent: * / Disallow:' (kun MJ12bot har Crawl-Delay) - intet forbudt.

    Efterproevet 01-10-2026 mod de 17 CSV-raekker og DAR:
      * 17 danske butikker = vores 17. Med Starbucks' egne pins parres 14 inden for 150 m;
        de tre oevrige er STARBUCKS_PINFEJL (Fisketorvet 3,4 km, Skalborg 220 m paa den
        forkerte side af Hobrovej, Rosengaardcentret 154 m). Ingen mangler, ingen ekstra.
      * Navnene laves af DAR-adressen ('Starbucks <vej>'), som i CSV'en: 16 af 17 bliver
        ordret som vores; Frederiksberg Centret bliver 'Starbucks Falkoner Alle' (vores:
        'Starbucks Solbjergvej', 103 m - samme center, parres paa afstand).
    FAELDER:
      * Akamai foran www.starbucks.com: fire parallelle traade gav 01-10-2026 'Access
        Denied' (403) efter ca. 30 kald, og hele vaerten - ogsaa robots.txt - var blokeret i
        ca. 11 minutter. Derfor ét kald ad gangen, STARBUCKS_PAUSE imellem, 30 punkter i
        stedet for et fuldt gitter, og stop ved foerste 403/429. Under en blokering giver
        robots.txt 403, og _robots_tilladt siger nej - henteren stopper saa allerede dér.
        Ugekoerslen koerer fra GitHub Actions; blokerer Akamai den IP, fejler henteren hoejt
        (HENTER FEJLEDE), og laget staar uovervaaget den uge.
      * Navne og adresser er paa engelsk/ASCII ('Copenhaguen Fiolstraede', 'Over Boelgen 1',
        'Norregade 6', 'Radhuspladsen Absalons Gaard', 'Salling Department Store Algade').
        ø er skrevet baade 'oe' og 'o', å baade 'aa' og 'a', saa stavningen kan ikke
        regnes tilbage. Adressen laegges derfor gennem dawa.normalize_one_ex (DAR) her,
        og navnet tages af DAR-vejnavnet. Svarer DAR ikke, fejler henteren hoejt.
      * Svaret kan omfatte Tyskland (Kiel) og Sverige: kun countryCode 'DK' tages med.
      * Starbucks' pins kan staa km forkert (Fisketorvet: Frederiksberg) - se ovenfor. Og
        adresseteksten er ikke altid butikkens ('Norregade 6' for butikken paa Nørregade
        23/25 i Vejle, 'Salling Department Store Sondergade 27'), saa en pin kan IKKE
        efterproeves mod teksten som hos Sunset. En ny butik med forkert pin ville faa navn
        og adresse fra reverse-opslaget ved pinnen (Fisketorvet-pinnen gav 'Blytsvej').
        Koer derfor henteren som KUN_RAPPORT i refresh_retail: nye butikker meldes og
        laegges ind i haanden; lukninger meldes som for alle andre.
    Efterproevet ogsaa mod Foedevarestyrelsens smiley-register 01-10-2026: 16 Starbucks under
    Salling Group (CVR 35954716, inkl. 'Industriens Hus' = Vesterbrogade 1E) + 'SSP DK AFD.
    225 Starbucks' (Banegaardspladsen 7) = 17 = finderens 16 'DANSK' + 1 'SSP_LTD'. CVR har
    to foraeldede P-enheder ('Starbucks Axeltowers', 'Starbucks' Nordre Fasanvej 25) uden
    smiley-registrering - dér er i dag hhv. Joe & The Juice og foetex.
    Forventet: 17."""
    import dawa
    url0 = STARBUCKS_URL % _SB_GITTER[0]
    if not _robots_tilladt(url0):
        raise RuntimeError('starbucks: robots.txt paa www.starbucks.com kunne ikke laeses (403 = '
                           'Akamai-blokering) eller forbyder nu /apiproxy/ - henter ikke')
    hdr = {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'}
    svar = []
    for i, p in enumerate(_SB_GITTER):
        if i:
            time.sleep(STARBUCKS_PAUSE)
        for forsoeg in (1, 2):
            try:
                svar.append(_json(STARBUCKS_URL % p, 60, headers=hdr))
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):      # Akamai: stop med det samme, proev ikke igen
                    raise RuntimeError(f'starbucks: www.starbucks.com svarede {e.code} ved punkt '
                                       f'{i + 1} af {len(_SB_GITTER)} - blokeret/begraenset, '
                                       f'AFBRYDER frem for at svare med et hul i landet')
                if forsoeg == 2:
                    raise
            except (OSError, ValueError):     # URLError, socket.timeout (3.9), afbrudt svar
                if forsoeg == 2:
                    raise
            time.sleep(5)
    butikker = {}
    for i, liste in enumerate(svar):
        # Et omraade uden butikker er en tom liste. Alt andet (en fejl-dict, en tom side fra
        # Akamai) er et HUL i daekningen, som ellers blev til falske 'MULIG LUKNING'-linjer.
        if not isinstance(liste, list):
            raise RuntimeError(f'starbucks: uventet svar ved punkt {i + 1} af {len(_SB_GITTER)}: '
                               f'{str(liste)[:150]}')
        for x in liste:
            s = (x or {}).get('store') or {}
            if (s.get('address') or {}).get('countryCode') == 'DK' and s.get('storeNumber'):
                butikker[s['storeNumber']] = s
    out = []
    for nr, s in sorted(butikker.items()):
        a = s.get('address') or {}
        c = s.get('coordinates') or {}
        lat, lon = _dk_koord(c.get('latitude'), c.get('longitude'))
        if lat is None:
            continue
        r = {'street': _starbucks_gade(a), 'postnr': _dk_postnr(a.get('postalCode')),
             'by': _ren(a.get('city')), 'lat': lat, 'lon': lon}
        r.update(STARBUCKS_PINFEJL.get(nr, {}))
        adr, pn, by, status = dawa.normalize_one_ex(r['street'], r['postnr'], r['by'],
                                                    r['lat'], r['lon'])
        if status == 'dawa-nede':
            raise RuntimeError('starbucks: DAR svarede ikke - navnene kan ikke laves (proev igen)')
        if status == 'ok':
            r['street'] = re.sub(r',\s*\d{4}\b.*$', '', adr).strip()
            r['postnr'], r['by'] = pn, by
        vej = dawa.split_street(r['street'])[0] or _ren(s.get('name'))
        out.append({'brand': 'Starbucks', 'name': f'Starbucks {vej}', **r})
    out = _uniq(out)
    lo, hi = STARBUCKS_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'starbucks: {len(out)} danske butikker (forventet ~17) - behandles '
                           f'som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- KFC (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; kun rapport)
KFC_KONTAKT = 'https://kfc.dk/kontakta-os/'
KFC_CVR = 30173716                   # NSP Gallus AB A/S, KFC's franchisetager i Danmark
KFC_FORVENTET = (1, 15)              # 01-10-2026: 2


def kfc():
    """KFC: kaedens EGEN restaurantliste fra kfc.dk, adresserne fra kaedens P-enheder i CVR.

    Kilde 1 (hvilke restauranter): kontaktformularen paa kfc.dk/kontakta-os/ har et
    'Restaurant'-felt (Gravity Forms <select>) med kaedens restauranter: 'København, Fields'
    og 'København, Rådhuspladsen' (01-10-2026) plus 'Andet'. Det er den eneste liste paa
    kfc.dk; sitemap'et har kun forside, allergener og kontakt.
    Kilde 2 (hvor): restauranterne er P-enheder under NSP Gallus AB A/S (CVR 30173716) med
    navnet 'KFC <sted>': P 1032048087 'KFC Fields' (Arne Jacobsens Allé 12, 2300) og
    P 1032256755 'KFC Rådhuspladsen' (Rådhuspladsen 55, 1550). Adressen slaas op i DAR.
    robots.txt: kfc.dk forbyder kun /wp-admin/. 'Bestil online' (order.kfc.nu, og
    kfc.futureordering.com, samme platform) har 'Allow: /$' og 'Disallow: /' - kun
    forsiden; restaurant-API'et bag bestillingen maa IKKE bruges (01-10-2026).

    Efterproevet 01-10-2026: Fields er genfundet (DAR-punktet 126 m fra vores raekke, Field's
    er et stort center). Rådhuspladsen manglede og er tilfoejet 02-10-2026: genaabnet 04-08-2026 (presse; job-
    opslag 'KFC Rådhuspladsen åbner'), smiley 1588285 kontrolleret 04-08 og 11-08-2026.

    FAELDER:
      * CVR er kun adressebog, ikke populationen: CVR har ogsaa P 1032256763 'KFC Rødovre'
        (Tårnvej 3, 2610), som ikke er aabnet (ikke i formularen, ingen smiley; pressen
        kalder den 'planlagt'). Den kommer med, naar kaeden saetter den i formularen.
      * Et sted i formularen uden P-enhed 'KFC <sted>' gives uden koordinat (refresh_retail
        melder det som INFO); find adressen i CVR/smiley og ret navnet her.
      * Navnet bygges som CSV'ens 'København S, Fields': DAR's postnummernavn + stedet.
      * Rådhuspladsen 55 er ogsaa Burger King-raekkens adresse (smiley 115685, Nordic Service
        Partners A/S, CVR 19033546 - samme koncern som KFC's NSP Gallus); KFC-punktet ligger
        4 m fra Burger King-raekken. To restauranter i samme hus, ikke en dublet.
      * Kraever Datafordeler-noeglen (CVR og DAR), som resten af den ugentlige koersel.
    Forventet: 2."""
    from cvr_tjek import _sider       # CVR via Datafordeleren (samme noegle som DAR)
    if not _robots_tilladt(KFC_KONTAKT):
        raise RuntimeError(f'kfc: robots.txt forbyder nu {KFC_KONTAKT} - henter ikke')
    m = re.search(r'>\s*Restaurant\s*<.*?<select[^>]*>(.*?)</select>', _text(KFC_KONTAKT, 60), re.S)
    if not m:
        raise RuntimeError('kfc: Restaurant-feltet findes ikke i kontaktformularen - siden er lavet om')
    steder = [v for v in (_ren(_html.unescape(x)) for x in
                          re.findall(r"<option[^>]*value=['\"]([^'\"]*)['\"]", m.group(1)))
              if v and v.lower() not in ('andet', 'annat', 'other')]
    pe = _sider('CVR_Produktionsenhed', f'{{tilknyttetVirksomhedsCVRNummer:{{eq:{KFC_CVR}}}}}',
                'id status produktionsenhedOphoersdato')
    ids = json.dumps([x['id'] for x in pe if x['status'] == 'aktiv' and not x['produktionsenhedOphoersdato']])
    navn = {r['CVREnhedsId']: r['vaerdi'] for r in
            _sider('CVR_Navn', f'{{CVREnhedsId:{{in:{ids}}}}}', 'CVREnhedsId vaerdi')}
    def nk(s):                        # "Field's" og 'Fields' giver samme noegle
        return re.sub(r'[^a-z0-9æøå]', '', (s or '').lower())
    pr_sted = {}
    for r in _sider('CVR_Adressering', f'{{CVREnhedsId:{{in:{ids}}}}}',
                    'CVREnhedsId AdresseringAnvendelse CVRAdresse_vejnavn CVRAdresse_husnummerFra '
                    'CVRAdresse_postnummer'):
        mm = re.match(r'(?i)\s*kfc\s+(.+?)\s*$', navn.get(r['CVREnhedsId']) or '')
        if mm and r['AdresseringAnvendelse'] == 'beliggenhedsadresse' and r['CVRAdresse_vejnavn']:
            pr_sted[nk(mm.group(1))] = (f"{r['CVRAdresse_vejnavn']} {r['CVRAdresse_husnummerFra'] or ''}".strip(),
                                        str(r['CVRAdresse_postnummer'] or ''))
    out, byer = [], [nk(s.rpartition(',')[0]) for s in steder]
    for s in steder:
        by, _, sted = (x.strip() for x in s.rpartition(','))
        # 'København, Fields' -> P-enheden 'KFC Fields'; ellers bynavnet, men kun naar byen kun
        # har den ene restaurant i formularen ('Rødovre, X' -> 'KFC Rødovre').
        gade, pn = pr_sted.get(nk(sted)) or (pr_sted.get(nk(by)) if byer.count(nk(by)) == 1 else None) \
            or ('', '')
        hit = _oil_geokod(gade, pn)[0] if gade else None
        if not hit:
            out.append({'brand': 'KFC', 'name': s, 'street': gade, 'postnr': pn, 'by': by,
                        'lat': None, 'lon': None})
            continue
        out.append({'brand': 'KFC', 'name': f"{hit['postnrnavn']}, {sted}" if by else s,
                    'street': f"{hit['vejnavn']} {hit['husnr']}", 'postnr': hit['postnr'],
                    'by': hit['postnrnavn'], 'lat': round(hit['y'], 6), 'lon': round(hit['x'], 6)})
    lo, hi = KFC_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'kfc: {len(out)} restauranter (forventet {lo}-{hi}) - behandles som '
                           f'en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Cocks & Cows (etape 3b, 01-10-2026: bygget af en efterforsker, genkoert og efterproevet af en skeptiker; kun rapport)
CC_URL = 'https://cocksandcows.dk/restaurants/'
CC_FORVENTET = (3, 12)               # 01-10-2026: 5
CC_PAUSE = 10                        # robots.txt: 'Crawl-delay: 10' (mellem robots.txt og siden)
CC_SAESON = {'tisvilde'}             # saesonrestauranter: aabningstekst holder dem ikke ude
# Kort i gitteret, som kaeden har afmeldt alle andre steder. Springes KUN over, saa laenge
# siden ikke har en adresse for kortet; faar det en igen, er restauranten med igen. Noeglen er
# kortets titel i lowercase; hver post skal have belaeg.
CC_UDGAAET = {
    # Lufthavnen (Terminal 2, airside) er lukket: menupunkterne var aktive 14-12-2025 og
    # udkommenteret 10-02-2026 (Wayback), /restaurants/cph-airport/ giver 404 (01-10-2026) og
    # er ude af page-sitemap.xml, ingen smiley-kontrol siden 27-10-2025 (de to foregaaende kom
    # med 10 og 6 maaneders mellemrum; smiley 758198), og RestaurantGuru: 'The spot is
    # permanently closed' (seneste anmeldelser ca. 01-2026). CVR P 1023723405 (Cock's & Cows
    # CPH Airport ApS) er stadig aktiv - CVR halter. Kun kortet uden adresse staar tilbage.
    'københavns lufthavn': 'lukket ca. 01-2026; kaeden har fjernet den alle andre steder',
}
_CC_ADR = re.compile(r'^(.+?\d+\s*[A-Za-zÆØÅæøå]?)\s*,\s*(\d{4})\s+(.+)$')
# Kaeden skriver statustekster paa baade dansk og engelsk ('Back next summer', 'Opens 1st
# may', 'Åbner den 1. maj'); _aabner_senere kender kun 'åbner'.
_CC_IKKE_AABEN = re.compile(r'(?i)\b(?:opens|opening|coming soon|back next|snart|genåbner|'
                            r'lukket|closed)\b')


def _cc_ikke_aaben(tekst):
    t = _ren(tekst)
    return bool(t) and (_aabner_senere(t) or bool(_CC_IKKE_AABEN.search(t)))


def _cc_punkt(gade, pn, by):
    """Kaedens adresse -> DAR-post via _oil_geokod. Tivoli Food Hall staar med Tivolis
    firmapostnummer 1630, som ikke er et adressepostnummer i DAR ('ukendt postnummer');
    saa slaas vej + husnummer op i hele landet, og hittet hvis postnummernavn begynder med
    kaedens bynavn vinder, hvis det er entydigt (Vesterbrogade 3 -> 1620 København V)."""
    import dawa
    hit, grund = _oil_geokod(gade, pn)
    if hit or grund != 'ukendt postnummer':
        return hit
    vej, nr = dawa.split_street(_normal_gade_nr(gade))
    kand = [x for x in dawa._q(vejnavn=vej, husnr=nr)
            if (x.get('postnrnavn') or '').lower().startswith((by or '').lower())]
    return kand[0] if len({x['postnr'] for x in kand}) == 1 else None


def cocks_cows():
    """Cocks & Cows (Cocks & Cows ApS, CVR 32439292) fra kaedens EGEN restaurantliste.

    Kilde: cocksandcows.dk/restaurants/ (WordPress/YOOtheme). Restauranterne er gitteret i
    <main>: ét el-item pr. restaurant med titel (h3.el-title), adresse eller statustekst
    (div.el-meta) og link. Kort uden adresse faar den fra off-canvas-menuerne paa samme side
    ('Menu', 'Book bord', 'Drop in venues'); HTML-kommentarer fjernes foerst, for det er
    saadan kaeden afmelder en restaurant. Kaedens adresser har ingen koordinat, saa punktet er
    DAR-adgangspunktet (_cc_punkt). Ét kald til kaeden.
    robots.txt: 'User-agent: * / Disallow: /wp-admin/ / Allow: /wp-admin/admin-ajax.php /
    Crawl-delay: 10' (01-10-2026) - derfor CC_PAUSE mellem robots.txt og siden.

    Efterproevet 01-10-2026 mod fastfood_kaeder_dk.csv (dengang 7 raekker, nu 5): 5 genfundet paa 0 m
    (Gammel Strand, Lyngby, SP34, Tivoli Food Hall, Tisvilde); alle 5 er aktive P-enheder i
    CVR, og Tivoli Food Hall staar ogsaa paa tivoli.dk's egen Food Hall-side. To raekker var
    IKKE aabne Cocks & Cows-restauranter og er slettet 02-10-2026:
      * 'Cocks & Cows CPH Airport (Terminal 2)': lukket ca. 01-2026 (se CC_UDGAAET).
      * 'Cocks & Cows Camping Bar Kødbyen' (Kødboderne 9): minigolfbaren 'Camping Kødbyen'
        (maerket Camping, camping.bar, med Boltens Gård, Aaen og Malmö; CVR P 1022722707
        'Camping Kødbyen' under Cocks & Cows ApS). Kaeden naevner den kun i 'Book bord'-
        menuen ('Minigolf & Burgers'), ikke i restaurantgitteret.

    FAELDER:
      * Gitteret vedligeholdes daarligt: lufthavnens kort stod der stadig 9 maaneder efter
        lukningen, og Tisvilde har staaet som 'Back next summer' siden mindst 11-2025, ogsaa
        i maj 2026, men var aaben i juli (smiley 03-07-2026). Et kort er derfor kun med, naar
        siden har en adresse for det (paa kortet eller i en aktiv menu). Et kort uden adresse
        gives uden koordinat (refresh_retail melder det som INFO) - medmindre det staar i
        CC_UDGAAET. Brug aldrig en haandskrevet adresse til at holde et kort i live: det
        skjulte lufthavnens lukning i den foerste udgave af denne henter.
      * Statustekster paa dansk og engelsk ('Opens 1st may', 'Coming soon', 'Åbner den 1.
        maj', 'Midlertidigt lukket') paa kortet eller i menuerne holder en restaurant ude,
        undtagen saesonrestauranter (CC_SAESON).
      * Tivoli Food Hall staar med firmapostnummeret 1630 (DAR: Vesterbrogade 3, 1620).
      * Menuerne har forskellige titler for samme sted ('København V (SP34)' / 'København K
        (SP34)'); gitteret er populationen, menuerne kun adressebog og status.
      * Navn: 'Cocks & Cows ' + stedet i parentes ('SP34'), gaden for en ren bydel
        ('København K' -> 'Gammel Strand') eller titlen. CSV'ens 'Gammel Strand (flagship)'
        og 'Tisvilde (seasonal)' er haandrettede (matches paa naerhed, 0 m).
    Forventet: 5."""
    if not _robots_tilladt(CC_URL):
        raise RuntimeError(f'cocks_cows: robots.txt forbyder nu {CC_URL} - henter ikke')
    time.sleep(CC_PAUSE)
    h = _text(CC_URL, 60)
    i0, i1 = h.find('<main'), h.find('</main>')
    if i0 < 0 or i1 < i0:
        raise RuntimeError('cocks_cows: <main> findes ikke paa /restaurants/ - siden er lavet om')
    aktiv = re.sub(r'<!--.*?-->', ' ', h, flags=re.S)     # udkommenteret = afmeldt af kaeden
    menu, status = {}, {}
    for t, a in re.findall(r'<div class="by">(.*?)<br\s*/?>\s*<span class="by adresse">(.*?)</span>',
                           aktiv, re.S):
        menu.setdefault(_ren(re.sub(r'<[^>]+>', ' ', t)).lower(), _ren(a))
    for t, b in re.findall(r'<div class="by">((?:(?!<div class="by">).)*?)<br(?:(?!<div class="by">).)*?'
                           r'<div class="offcanvas_badge[^"]*">(.*?)</div>', aktiv, re.S):
        status.setdefault(_ren(re.sub(r'<[^>]+>', ' ', t)).lower(), []).append(
            _ren(re.sub(r'<[^>]+>', ' ', b)))
    out = []
    for blk in re.split(r'<div class="el-item', h[i0:i1])[1:]:
        t = re.search(r'<h3 class="el-title[^"]*">(.*?)</h3>', blk, re.S)
        if not t:
            continue
        titel = _ren(re.sub(r'<[^>]+>', ' ', t.group(1)))
        meta = re.search(r'<div class="el-meta[^"]*">(.*?)</div>', blk, re.S)
        meta = _ren(re.sub(r'<[^>]+>', ' ', meta.group(1))) if meta else ''
        href = re.search(r'href="([^"]+)"', blk[:t.start()])
        nogle = titel.lower()
        # Kun restaurantkort: et link til /restaurants/, en adresse paa kortet eller et menunavn.
        if not ((href and '/restaurants/' in href.group(1)) or _CC_ADR.match(meta) or nogle in menu):
            continue
        adr = meta if _CC_ADR.match(meta) else menu.get(nogle, '')
        if not adr and nogle in CC_UDGAAET:
            continue                       # afmeldt af kaeden; kun kortet staar tilbage
        if nogle not in CC_SAESON and (_cc_ikke_aaben('' if _CC_ADR.match(meta) else meta)
                                       or any(_cc_ikke_aaben(b) for b in status.get(nogle, []))):
            continue
        m = _CC_ADR.match(adr)
        gade, pn, by = (_ren(m.group(1)), m.group(2), _ren(m.group(3))) if m else ('', '', '')
        p = re.search(r'\(([^)]+)\)', titel)
        sted = p.group(1) if p else (re.sub(r'\s+\d.*$', '', gade) if gade and
                                     re.fullmatch(r'(?i)københavn\s+[a-zø]{1,2}', titel) else titel)
        # Et nyt kort uden adresse nogen steder gives uden koordinat (refresh_retail melder det
        # som INFO); find da ud af, om det er en ny eller en afmeldt restaurant.
        hit = _cc_punkt(gade, pn, by) if gade else None
        out.append({'brand': 'Cocks & Cows', 'name': f'Cocks & Cows {sted}', 'street': gade,
                    'postnr': hit['postnr'] if hit else pn, 'by': hit['postnrnavn'] if hit else by,
                    'lat': round(hit['y'], 6) if hit else None, 'lon': round(hit['x'], 6) if hit else None})
    out = _uniq(out)
    lo, hi = CC_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'cocks_cows: {len(out)} restauranter (forventet {lo}-{hi}) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ================================================================ ETAPE 3C: LADERE
# Tilfoejet 13-10-2026. Hver blok er bygget af en efterforsker og genkoert og rettet af en
# skeptiker. Henterne returnerer ogsaa 'kw', 'plug', 'count' og 'lastbil'; refresh_retail koerer
# dem mod superladere_dk.csv (LADE_KAEDER) og tilfoejer kun nye anlaeg med effekt, stik og antal.


# ---- E.ON (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- E.ON (etape 3c: ladere >= 250 kW fra E.ON Drive's egen stationsliste; bygget 06-10-2026,
#      genkoert og rettet af skeptikere 06-10 og 13-10-2026)
EON_URL = 'https://www.edri.com/api/stations'
EON_FORVENTET = (62, 110)     # 13-10-2026: 70 anlaeg (65 bil + 5 lastbil) uden taxi-hubben; 06-10: 71; 08-09: 68
EON_MIN_DK = 750              # danske lokationer i alt, alle effekter (13-10-2026: 949; 08-09: 946)
EON_MIN_DK_EVSE = 3900        # unikke danske EVSE-id'er, alle effekter (13-10-2026: 4.848)
EON_GULV = 250
EON_LOFT_BIL, EON_LOFT_LASTBIL = 600, 1200     # som validate.py
EON_I_DRIFT, EON_DEFEKT = 'inservice', 'outoforder'   # adminStatus uden mellemrum/bindestreg;
                                                      # 'disabled' = slaaet fra (0 kW i dag)
EON_PRAEFIKS = 'DKEFC'        # E.ON's danske operatoer-ID i EVSE-id'et ('DK*EFC*E107000')
_EON_STIK = (('CCS', 'CCS'), ('MCS', 'MCS'), ('CHADEMO', 'CHAdeMO'), ('TESLA', 'Tesla'), ('NACS', 'Tesla'))
_EON_DC_STIK = ('CCS', 'MCS', 'CHAdeMO')        # altid DC, uanset hvad currentType siger
# Et navn der er en hel adresse med postnr: 'Toldbodvej 8, 6330 Padborg' -> 'E.ON Padborg'
_EON_ADRESSENAVN = re.compile(r'^[^\d,]+\d+\s*[A-Za-zÆØÅæøå]?\s*,\s*\d{4}\s*,?\s*'
                              r'(.+?)(?:\s*,\s*(?:Danmark|Denmark))?$')
# E.ON markerer selv lokationer med begraenset adgang i navnet: '(Taxi only)' (6 i DK, 13-10-2026),
# '(Delebil)'/'(delebil)' (18, 22 kW) og '(Erhvervskøretøjer)' (1, 22 kW); kun Bådehavnsgade
# naar 250 kW i dag. Det er ikke offentlige ladere (OK's roamingvisning viser dem med samme
# navn), og repoets praecedens er at udelade ikke-offentlige anlaeg (UDELADT: OIL!
# Jomfruløkken 9, 'kun for OIL! firmakort-kunder'). Nye af slagsen tilfoejes derfor IKKE.
_EON_BEGRAENSET = re.compile(r'\((?:taxi\s*only|delebil|erhvervsk\w*)\)', re.I)
# Den eneste af dem paa >= 250 kW, 'Bådehavnsgade 42 (Taxi only)' (Dantaxi's 'Danhub', 5 lynladere
# = 10 x 300 kW: 'Currently, only taxis from Dantaxi are able to use Danhub', cleantechnica.com
# 22-05-2021; mangler i OK's roamingvisning), blev slettet af superladere_dk.csv 13-10-2026 efter
# samme praecedens. Skal en begraenset lokation alligevel staa paa kortet, laegges dens noegle
# (_eon_gade(address) i lowercase) her - ellers meldes raekken som MULIG LUKNING hver uge.
_EON_BEGRAENSET_KENDT = set()

KILDEFEJL.update({
    # E.ON's feed kalder lokationen 'Passenger+Truck', fordi den ogsaa rummer de gamle bil-ladere
    # (2 x 50 kW CCS + 6 x 22 kW AC). De seks 400 kW-udtag (3 HYC 400) er derimod E.ON's
    # ladestation til tung transport: 'three of Denmark's first publicly accessible charging
    # stations, which are specially dedicated to heavy transport, are established at the
    # Hirtshals Transport Center' (portofhirtshals.dk 30-01-2023) og 'Denmark's largest charging
    # station for electric trucks ... three fast chargers at 400 kW each, capable of charging six
    # electric trucks simultaneously' (portofhirtshals.dk 04-10-2023). Raekken staar med
    # Lastbil=ja siden 10-09-2026 (OSM node/13793754382 hgv=designated).
    ('E.ON', 'dalsagervej 3'): {'lastbil': 'ja'},
})


def _eon_navn(navn):
    """E.ON's navn som i CSV'en: kildens egen tekst med samlede mellemrum; et rent adressenavn
    med postnr bliver 'E.ON <by>' ('Toldbodvej 8, 6330 Padborg' staar som 'E.ON Padborg')."""
    n = _ren(navn)
    m = _EON_ADRESSENAVN.match(n)
    return f'E.ON {m.group(1)}' if m else n


def _eon_gade(s):
    """Kildens adressefelt -> 'Vej nr' til DAR-normaliseringen.
    'Letland Allé (Estland Allé), 2630 Taastrup, Danmark' -> 'Letland Allé';
    'Kongevejen 42 / Ved præstemosevej 4B' -> 'Kongevejen 42'; 'Fynske Motorvej 571,' ->
    'Fynske Motorvej 571'; 'Harte Syd- Esbjerg Motorvejen 647B' -> 'Esbjerg Motorvejen 647B'."""
    g = re.sub(r'\([^)]*\)', ' ', _ren(s))
    g = re.split(r'\s*/\s*', g)[0]
    dele = [d.strip() for d in g.split(',') if d.strip()]
    dele = [d for d in dele if not re.fullmatch(r'(?i)\d{4}(?:\s+.*)?|danmark|denmark', d)] or dele[:1]
    med_nr = [d for d in dele if re.search(r'[^\W\d_].*\s\d', d)]
    g = med_nr[0] if med_nr else (dele[0] if dele else '')
    g = re.sub(r'^[^\d,-]*[^\s\d,-]-\s+(?=\D)', '', g)        # 'Harte Syd- ' foran vejen
    return ' '.join(g.split())


def _eon_stik(c):
    """Stikkets type -> 'CCS' / 'MCS' / 'CHAdeMO' / 'Tesla', eller '' (Type2 m.fl.)."""
    t = str(c.get('type') or '').upper().replace(' ', '')
    return next((lbl for k, lbl in _EON_STIK if t.startswith(k)), '')


def _eon_udtag(e):
    """EVSE -> (effekt i kW, set af stiktyper paa >= EON_GULV). Effekten er det hoejeste DC-stik;
    et EVSE uden stikliste faar maxPower. AC-stik (Type2 11-22 kW) kan aldrig give 250 kW.
    Et CCS-, MCS- eller CHAdeMO-stik er DC, ogsaa naar currentType siger 'AC' (Rødovre Centrum
    DK*EFC*E1451 staar 06- og 13-10-2026 som 'CCS', 200 kW, 'AC'); ellers ville et forkert maerket
    300 kW-udtag forsvinde fra antallet."""
    cs = [c for c in (e.get('connectors') or []) if isinstance(c, dict)]
    dc = [c for c in cs if str(c.get('currentType') or '').upper() != 'AC' or _eon_stik(c) in _EON_DC_STIK]
    if cs:
        kw = max([float(c.get('power') or 0) for c in dc] or [0])
    else:
        kw = float(e.get('maxPower') or 0)
    stik = {_eon_stik(c) for c in dc if float(c.get('power') or 0) >= EON_GULV} - {''}
    return kw, stik


def eon():
    """E.ON Drive's ladeanlaeg med udtag paa mindst 250 kW, fra E.ON's EGEN stationsliste.

    Kilde: E.ON Drive Infrastructure's kortside www.edri.com/da-dk/where-to-charge henter sine
    stationer fra /api/stations ('stationsUrl' i sidens RSC-data; 06-10-2026 laa listen ogsaa
    indlejret som 'initialStations', 13-10-2026 ikke laengere). Ét kald, ca. 4,9 MB JSON
    (gzip 0,36 MB), ingen noegle: 2.318 lokationer med 12 landekoder (13-10-2026), heraf 949 danske
    med 4.848 unikke EVSE'er. Hver lokation har name, address, postalCode, city, countryCode,
    operatorName, chargingUseCase ('Passenger' / 'Truck' / 'Passenger+Truck'), latitude og
    longitude som tekst og en liste af evses: customEvseId, adminStatus, maxPower og connectors
    (type, power, currentType). Samme kilde som efterproevningen 08-09-2026 (68/68).
    robots.txt (www.edri.com, Last-Modified 12-10-2026): 'User-agent: * / Disallow: /admin/*' -
    /api/ er tilladt, og ingen gruppe naevner Claude. Tjekkes ved hver koersel.

    Udvalg: countryCode 'DK'; EVSE'er med E.ON's eget operatoer-ID (customEvseId 'DK*EFC*...',
    alle 4.901 danske EVSE'er 13-10-2026, operatorName 'E.ON Drive Public' paa alle 949 - en
    roamingpartner ville have et andet praefiks og springes over); adminStatus 'in-service'
    eller 'out of order' (en midlertidigt defekt lader er stadig anlaeggets; 'disabled' er
    slaaet fra), men mindst ét hurtigt udtag skal vaere 'in-service': et anlaeg hvor alle er
    'out of order', kan vaere ikke-aabnet og tilfoejes ikke (Viby Torv 1A har 06- og 13-10-2026
    4 x 150 kW, alle 'out of order'). Lokationer som E.ON selv kalder '(Taxi only)',
    '(Delebil)' eller '(Erhvervskøretøjer)' er ikke offentlige og springes over (se
    _EON_BEGRAENSET).
    Effekt_kW = hoejeste udtag; Antal = unikke EVSE'er paa 250-600 kW (lastbil: 250-1.200 kW,
    som validate.py). Et EVSE er ét udtag, ogsaa med to stik: Harald Nyborg Brande har 4
    EVSE'er, hvoraf to har to CCS-stik paa 400 kW (= 4, som vores raekke og OK's
    roamingvisning), og Stilling UFC's EVSE med CCS 300 kW + Type2 11 kW er ét hurtigt udtag
    (Type2 kommer ikke i Stik).
    Lastbil='ja' for chargingUseCase 'Truck' (MAN Avedøre og MAN Tilst: 'til lastbiler', E.ON
    30-06-2026; Høje Taastrup Transportcenter; Padborg: 'Denmark's largest charging station
    dedicated to heavy transport', news.eonenergy.com). 'Passenger+Truck' betyder delt brug og
    bliver en bilraekke (Cafeteria Storebælt, som ogsaa staar saadan i CSV'en); undtagelsen er
    Hirtshals Transport Center, hvis 400 kW-udtag er E.ON's lastbilstation (se KILDEFEJL ovenfor).
    Navnet er E.ON's eget (som de eksisterende raekker); et navn der er en hel adresse med
    postnr bliver 'E.ON <by>' (vores 'E.ON Padborg' = kildens 'Toldbodvej 8, 6330 Padborg').

    Efterproevet 06-10-2026 mod superladere_dk.csv (68 E.ON-raekker): 68/68 genfundet inden for
    150 m, 3 nye anlaeg, alle taget i drift ifoelge E.ON's pressemeddelelse 02-10-2026:
    Torkilstrup Nord (Holbækmotorvejen 152A, 1 HYC 400 = 2 x 400 kW, 14-07), Risingsvej 57E
    (Odense, 4 HYC 400 = 8 x 400 kW, 19-08) og 'Mcdonald's Holstebro - Måbjerg' (Hjermvej 32,
    3 HYC 400 = 6 x 400 kW, 25-09). Afvigelser dengang: Vandværket - Rabarbervej #5 8 -> 4
    udtag (se FAELDER); Høje Taastrup Transportcenter og MAN Tilst ('2 Alpitronic HYC 400 til
    lastbiler', E.ON 30-06-2026) er 'Truck', men stod uden Lastbil=ja. Rettet i CSV'en.
    Genkoert 13-10-2026 (live): 71 anlaeg (66 bil + 5 lastbil) = vores 71 E.ON-raekker, 71/71
    parret (median 0 m, hoejst 74 m), 0 afvigelser i kW, antal, Stik og Lastbil. Krydstjek mod
    OK's kort (geo-emobility.okcloud.dk, roamingvisning, operatorId 'DE*UFC'): de 70
    offentlige anlaeg staar dér med PRAECIS de samme hurtige EVSE-id'er og samme effekt
    (Vandværket: 10 unikke EVSE'er, heraf 4 CCS = E107000-E107003); kun 'Bådehavnsgade 42
    (Taxi only)' mangler dér. Paa Risingsvej 57E staar OK's eget 240 kW-anlaeg 16 m fra E.ON's
    - to anlaeg, DK*OKO- og DK*EFC-udtag.

    FAELDER:
      * Kilden gentager hele EVSE-listen for 8-9 danske lokationer (samme customEvseId og
        stationId to gange). Vandværket - Rabarbervej #5 har 10 EVSE'er to gange, ogsaa de fire
        300 kW-udtag E107000-E107003 (to dobbeltstandere, connector 1+2): talt raat 8, rigtigt
        4. Derfor deduplikeres paa customEvseId (EVSE-id'et er udtagets id) - ogsaa PAA TVAERS
        af lokationer: et udtag der allerede er talt ved en tidligere lokation, taelles ikke
        igen (0 tilfaelde 13-10-2026, men en dubleret lokation med andet navn ville ellers blive
        tilfoejet som et nyt anlaeg oven i det gamle). Samme id med to stationId (Rødovre Centrum
        E1451, Davidsen Brørup E199817) er en gammel og en ny registrering af samme udtag.
      * Filtrér paa countryCode, ikke paa koordinat: DK-boksen i _dk_koord daekker Skåne og
        Sydslesvig, og 18 udenlandske E.ON-anlaeg paa 300-400 kW har koordinat i boksen
        (13-10-2026), bl.a. Varberg, Malmö, Ronneby, Raststätte Ellund og Fleggaard i Harrislee
        og Süderlügum. Én svensk post har countryCode 'JV-SE'.
      * En dansk post har koordinat i Groenland ('Frankrigsgade 4', 77,2 N / 44,4 V, postnr
        9999, 22 kW); _dk_koord giver None. Et hurtigt anlaeg uden brugbar koordinat sendes
        videre med lat/lon None, saa refresh-jobbet melder det (INFO) i stedet for at det
        forsvinder i stilhed.
      * Adressefeltet er rodet ('Letland Allé (Estland Allé), 2630 Taastrup, Danmark',
        'Kongevejen 42 / Ved præstemosevej 4B', 'Ørstedvej' uden nummer for Stilling UFC,
        'Vester Kær 21' og 'Auktionskajen 7', som ikke findes i DAR) og postnummeret
        upaalideligt ('Chrst. Boecksvej 634' har 3840 for 3480, 'Gl. Århusvej 3' har 8900 for
        8940). _eon_gade rydder teksten; DAR-normaliseringen tager postnr og by fra koordinaten.
      * maxPower og stikkenes power kan vaere uenige (Prinsessegade 2B: maxPower 22, stik
        175/175/22). Stikkene vinder; ingen af de uenige er i naerheden af 250 kW i dag.
        currentType kan ogsaa vaere forkert ('CCS' som 'AC', 'Type2' som 'DC' paa Hotel
        Gilleleje Strand og Stiager 2); derfor afgoer stiktypen, om et stik er DC (_eon_udtag).
      * Effekten er E.ON's konfigurerede effekt pr. udtag, ikke altid hardwarens: Borups Allé
        UFC staar med 4 x 300 kW, selv om E.ON's pressemeddelelse 30-06-2026 kalder den '2
        Alpitronic HYC 400'. Kildens 300 kW beholdes (det er det, ét udtag faar alene).
      * Et udtag over loftet (600 kW bil, 1.200 kW lastbil) taeller ikke; ingen danske EVSE'er
        er over 400 kW 13-10-2026. Loftet vaelges ud fra chargingUseCase FOER KILDEFEJL; faar
        Hirtshals Transport Center en dag MCS over 600 kW, skal undtagelsen flyttes ind foer
        loftet.
      * Kun E.ON's EGEN liste taeller: OK's roamingvisning viste 13-10-2026 ogsaa 'Sunset
        Boulevard - Ringkøbing' (Rindumgaards Allé, 4 CCS DK*EFC*E6226-E6229, 400 kW), som
        hverken staar i /api/stations eller i E.ON's kvartalsmeddelelser - formentlig endnu
        ikke aabnet. Den kommer med af sig selv, naar E.ON lister den.
      * Navnene staar som E.ON skriver dem ('Mcdonald's Holstebro - Måbjerg',
        'OmtankestationTM Horsens'); kun mellemrum samles.
      * Bil og lastbil matches hver for sig i refresh-jobbet. Er vi uenige med E.ON om
        Lastbil, bliver det derfor IKKE en afvigelse, men et nyt anlaeg + en mulig lukning
        paa samme sted, og validate.py ser ingen dublet (noeglen er maerke + Lastbil). Med
        CSV'en fra 06-10-2026 (HEAD) ville foerste koersel tilfoeje 2 dubletter (MAN Tilst og
        Høje Taastrup som lastbilraekker, der dengang slap under MIN_NYE_FRIT) og melde de to
        bilraekker som mulige lukninger - simuleret 13-10-2026. Ret raekken, eller laeg en
        post i KILDEFEJL, foer en uenighed kobles paa.
      * Et partielt svar skal fejle, ikke give lukninger: under EON_MIN_DK lokationer, under
        EON_MIN_DK_EVSE unikke EVSE-id'er (EVSE-listerne afkortet) eller et antal anlaeg uden
        for EON_FORVENTET giver RuntimeError.
    Forventet: 70 (13-10-2026, efter at taxi-hubben paa Bådehavnsgade er sorteret fra)."""
    if not _robots_tilladt(EON_URL):
        raise RuntimeError(f'eon: robots.txt forbyder nu {EON_URL} - henter ikke')
    d = _json(EON_URL, 180)
    if not isinstance(d, list):
        raise RuntimeError(f'eon: svaret er {type(d).__name__}, ikke en liste af lokationer - '
                           f'API\'et er lavet om')
    dk = [x for x in d if isinstance(x, dict) and str(x.get('countryCode') or '').strip().upper() == 'DK']
    if len(dk) < EON_MIN_DK:
        raise RuntimeError(f'eon: {len(dk)} danske lokationer (forventet mindst {EON_MIN_DK}) - '
                           f'behandles som en koerselsfejl, ikke som lukninger')
    n_evse = len({str(e.get('customEvseId') or '') for x in dk for e in (x.get('evses') or [])
                  if isinstance(e, dict)} - {''})
    if n_evse < EON_MIN_DK_EVSE:
        raise RuntimeError(f'eon: {n_evse} unikke danske EVSE\'er (forventet mindst {EON_MIN_DK_EVSE}) - '
                           f'EVSE-listerne ser afkortede ud; behandles som en koerselsfejl')
    out, brugt = [], set()                        # brugt: hurtige udtag talt ved en tidligere lokation
    for x in dk:
        if _EON_BEGRAENSET.search(_ren(x.get('name'))) and \
                _eon_gade(x.get('address')).lower() not in _EON_BEGRAENSET_KENDT:
            continue                              # taxa/delebil/erhverv: ikke offentlig (se ovenfor)
        lastbil = 'ja' if str(x.get('chargingUseCase') or '').strip().lower() == 'truck' else ''
        loft = EON_LOFT_LASTBIL if lastbil else EON_LOFT_BIL
        set_, kws, stik, i_drift = set(), [], set(), False
        for e in x.get('evses') or []:
            if not isinstance(e, dict):
                continue
            eid = re.sub(r'[\s*]', '', str(e.get('customEvseId') or '')).upper()
            if not eid.startswith(EON_PRAEFIKS):
                continue                          # ikke E.ON's eget udtag
            status = re.sub(r'[\s_-]', '', str(e.get('adminStatus') or '').lower())
            if status not in (EON_I_DRIFT, EON_DEFEKT):
                continue
            kw, s = _eon_udtag(e)
            if not EON_GULV <= kw <= loft or eid in set_ or eid in brugt:
                continue                          # for svagt/over loftet, eller en dublet
            set_.add(eid)
            kws.append(kw)
            stik |= s
            i_drift = i_drift or status == EON_I_DRIFT
        if not kws or not i_drift:
            continue                              # intet hurtigt udtag i drift (se FAELDER)
        brugt |= set_
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        plug = '+'.join(lbl for lbl in ('CCS', 'MCS', 'CHAdeMO', 'Tesla') if lbl in stik) or 'CCS'
        out.append({'brand': 'E.ON', 'name': _eon_navn(x.get('name')),
                    'street': _eon_gade(x.get('address')), 'postnr': _dk_postnr(x.get('postalCode')),
                    'by': _ren(x.get('city')), 'lat': lat, 'lon': lon,
                    'kw': int(round(max(kws))), 'plug': plug, 'count': len(kws), 'lastbil': lastbil})
    out = _ret_kildefejl(_uniq(out))
    lo, hi = EON_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'eon: {len(out)} anlaeg >= {EON_GULV} kW (forventet {lo}-{hi}) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Circle K (ladere) (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af to skeptikere; kun rapport: Circle K's kort-API med kW pr. udtag er spaerret for os, se docstring)
# ---- Circle K ladere (etape 3c: Circle K's EGNE stamdata - kun bestanden; effekt og antal ladepunkter
#      staar kun i Circle K's kort-API, hvis robots.txt svarer 403 - se docstring. Revideret 13-10-2026.)
# Bruger _json_after, _text, _robots_tilladt, _ren, _dk_postnr, _dk_koord, _uniq, _ret_kildefejl og
# _ck_gade (fra circlek_ingo) fra retail_sources. refresh_retail koerer den som 'circlek_ladere' i
# LADE_KAEDER og KUN_RAPPORT med EJER {'circlek_ladere': ['Circle K']}: kW og antal er 0 (= ukendt),
# saa en ny post bliver meldt som 'NY (UFULDSTÆNDIG)' og ALDRIG tilfoejet automatisk, og 'LADER ÆNDRET'
# tier for parrede raekker.
CIRCLEK_LADE_URL = 'https://www.circlek.dk/station-search'
CIRCLEK_LADE_MAERKER = {'CIRCLEK', 'CKAUTOMAT', 'TRUCK'}   # Circle K's brand-koder med ladere
CIRCLEK_LADE_FORVENTET = {'': (110, 175), 'ja': (2, 15)}   # 06- og 13-10-2026: 130 bil + 5 lastbil
# Anlaeg Circle K selv markerer med ladere, men som IKKE hoerer i >=250 kW-laget. Noeglen er Circle K's
# site-id (stabilt; navn og gadetekst skifter). Hver post skal have en grund med belaeg.
# De fire forhandlerdrevne stationer ('DODO with COCO Fuel') har 'Lynlader' (Circle K's definition:
# min. 100 kW, circlek.dk/faq/hvad-er-en-lynlader), men Drivkraft Danmarks medlemskort vioplader.dk/
# lynladestationer (operatoer 'Circle K' i infoboksen) viser 200 kW og 2 ladepladser paa alle fire, og
# ingen af dem kom med i juli-hentningen fra Circle K's ladekort (superladere_dk.csv 21-07-2026), skoent
# flaget er fra 2025 (efterproevet 06-10-2026; infoboksene /ot_maps/renderInfoBox?ot_maps_id=1&node_id=
# 1448, 1456, 1506 og 1550 viste igen 'Circle K', 200 kW, 2 ladepladser, 'I drift' 13-10-2026). Kjellerup
# har ogsaa 2 x CCS 200 kW i OSM (way/1449458885).
CIRCLEK_LADE_UDELADT = {
    '10626': 'Kjellerup, Parallelvej 6: 200 kW / 2 (vioplader.dk CP-00812; OSM way/1449458885)',
    '10229': 'Bogense, Odensevej 136: 200 kW / 2 (vioplader.dk CP-00804)',
    '10440': 'Viborgvej 93, Skive: 200 kW / 2 (vioplader.dk CP-00906)',
    '10464': 'Assentoft, Storegade 12: 200 kW / 2 (vioplader.dk CP-00862)',
    # CIRCLE K EV TAXA 4X35, Rosenlunds Allé 8, Vanløse = taxaselskabets hovedkontor. Ingen services,
    # aabningstider eller ladeflag; i stamdataene senest i juli 2026 (tank-CSV'en 21-07-2026), men hverken
    # med i juli-hentningen fra Circle K's ladekort, paa vioplader.dk eller i OSM: flaadeladning.
    '11103': 'EV Taxa 4x35: ladning paa taxaselskabets egen grund - ikke offentlig',
}
_CK_LADE_VERSAL = {'KBH', 'EV', 'MC', 'VTS', 'NV', 'SV', 'NØ', 'SØ', 'N', 'S', 'Ø', 'V', 'C', 'M', 'F', 'J'}


def _ck_ladenavn(navn):
    """Circle K's anlaegsnavn -> vores navnestil: 'CIRCLE K ROSKILDEVEJ, VALBY' -> 'Circle K
    Roskildevej, Valby', 'CIRCLE K ODENSE SØ' -> 'Circle K Odense SØ', 'CIRCLE K EV VTS VOJENS' ->
    'Circle K EV VTS Vojens'. Forkortelser bevares som Circle K skriver dem ('Ringstedv.roskilde',
    'Esbern Snaresv.,kal'), ligesom i de eksisterende raekker."""
    rest = re.sub(r'^CIRCLE\s*K\s+', '', _ren(navn), flags=re.I)
    ud = []
    for w in rest.split():
        kerne = w.strip('.,')
        ud.append(w if kerne.isupper() and kerne in _CK_LADE_VERSAL else w.capitalize())
    return ('Circle K ' + ' '.join(ud)).strip()


def circlek_ladere():
    """Circle K's lynladeanlaeg (Circle K Danmark A/S, CVR 28142412) fra Circle K's EGNE stamdata -
    KUN bestanden. kw=0, count=0 og plug='' betyder UKENDT, ikke 0.

    Kilde: www.circlek.dk/station-search - samme indlejrede drupalSettings-JSON som circlek_ingo()
    (ck_sim_search.station_results, 443 anlaeg 06-10-2026). Et anlaeg regnes som ladeanlaeg, naar
    Circle K selv siger det: siteType 'EV' (ren ladelokation), servicen EU_HIGH_SPEED_CHARGER
    ('Lynlader'), braendstoffet EU_EV_CHARGER ('EL Ladestander') eller servicen EU_EV_TRUCK_CHARGER
    ('EV Truck Ladestander', -> en ekstra post med lastbil='ja'). robots.txt paa www.circlek.dk
    forbyder ingen af stierne og naevner ingen Claude-agent (laest 06-10-2026); den laeses igen ved
    hver koersel.
    HVORFOR IKKE EFFEKT/ANTAL: det gamle webkort (circlek.dk/opladning-af-elbil/ladestandere/elbil-
    opladning-kort, Angular + STOMP-websocket) viderestiller (301) til /opladning/opladningskort. Den
    side HAR et levende kort: web-komponenten <ev-map> med apiBaseUrl
    'https://map-prod-public.evmaps-prod.alpaque.net' (GET /api/v4/locations?latitude&longitude&
    distance&zoomLevel&cpoNames[] -> evsePools/clusters og /api/v4/locations/{evsePoolId} -> evses;
    filteret maxPowerFrom tyder paa, at effekten pr. EVSE er der). Men vaertens robots.txt svarer 403
    (CloudFront-funktion, samme svar for enhver User-Agent, ogsaa paa '/'), og _robots_tilladt regner
    401/403/429 som en blokering; vaerten er formentlig kun aaben med circlek.dk som Origin/Referer,
    og det forfalsker vi ikke. Ikke kaldt (efterproevet 13-10-2026); spoerg Circle K om adgang, hvis
    effekt og antal skal hentes herfra.
    Stamdataenes '/equipments' er tom paa alle 443, stationssiderne (/station/<slug>) viser kun de
    samme flag, og pris-API'et (CIRCLEK_PRIS_URL) har ingen el. Ruteplanlaeggeren paa circlek.no er en
    Chargetrip-app, hvis API kraever Circle K's klientnoegle til en betalt tredjepartstjeneste - ikke
    brugt. Den nationale AFIR-adgang (Vejdirektoratets Dataudveksler) kraever login. Drivkraft
    Danmarks medlemskort (vioplader.dk/lynladestationer) har effekt og ladepladser pr. anlaeg, men
    er foraeldet for Circle K: Nørresundby 4 (Circle K 27-04-2026: 8), Kerteminde 300 kW (Circle K
    08-03-2024: 400 kW), og det mangler Odense SØ, Næsby og Ribe. Af vores 132 raekker afveg 55 i kW
    og 57 i antal fra den naermeste vioplader-post (13-10-2026), mens alle antal, Circle K selv har
    offentliggjort, stemmer med vores - det duer kun som efterproevning i haanden. Effekt og antal
    afstemmes derfor i haanden (Circle K Charge-appen, Circle K's pressemeddelelser paa via.ritzau.dk,
    OSM) - refresh_retail tilfoejer intet herfra. Circle K's egne ladere er 300 eller 400 kW pr.
    lader, delt mellem to udtag (Circle K 10-12-2024: 'først med 300kW og i dag med op til 400kW';
    FDM 09-05-2023 om Tappernøje: 'seks lynladere med 300 kW til deling mellem to biler', 12 pladser
    pr. side) - Effekt_kW er laderens effekt, som ét udtag faar alene.
    Efterproevet 06-10-2026 mod superladere_dk.csv (129 bil + 2 lastbil): 127 bil + 1 lastbil parret
    inden for 150 m; Odense SØ og Truck Sdr Borup parres paa navn (vores pins stod 151 og 157 m fra
    Circle K's - OSM's ladere ligger 13 og 34 m fra Circle K's pin). Genkoert 13-10-2026 (135 poster
    paa 0,7 s) mod 129 bil + 3 lastbil (pins flyttet, Padborg (lastbil) tilfoejet): 128 bil + 3
    lastbil parret. Kun i kilden: Næsby (Bogensevej 102; Circle K 24-09-2026: 'to nye ladere med fire
    lynladepunkter'; effekten fra installatoeren CBRE: '2 x 400 kW' - TILFOEJET 13-10-2026 som 400/4)
    og Ribe (Bohrsvej 1 = BBR-tankbygningen, flag fra 28-09-2026; JydskeVestkysten 22-09-2026: 'to nye
    lynladere med fire ladepunkter', ingen effekt - venter; NB Norlys' 'Bohrsvej 2, Ribe' staar 89 m
    nord for og er et andet anlaeg), samt lastbilsporene ved Trafikcenter Slagelse (Circle K
    23-10-2024: 4 ladepladser a 400 kW, 'dedikeret til lastbiler' - TILFOEJET 13-10-2026) og Gammelby
    Ringvej (aaben siden 2025, antal ukendt - venter; circlek.dk/erhverv/opladning-af-elbil/
    truckopladning: 'Åbne truck stationer'; Circle K 11-09-2025: '14 lynladepladser til lastbiler
    fordelt på fem ... truckstationer' uden fordeling; OSM way/434233297 har 2 ved Ørstedsvej,
    REFRESH_LOG 10-09-2026). Kun hos os: Hjallese (Svendborgvej 1) - SLETTET 13-10-2026: ingen ladeflag
    i stamdataene (131 af 133 Circle K-raekker har flaget, og det saettes hurtigt: Næsby 25-09, Ribe
    28-09), ingen 'Lynlader' paa stationssiden live eller i Wayback 2023-2026; raekken kom fra en
    vioplader-post uden driftstatus og er formentlig en forveksling med Hjallesevej 25 (installatoeren:
    'Circle K Odense C (Hjallesevej) ... 3 x 400 kW' = vores 400/6). Taendes flaget, kommer den igen
    som NY (UFULDSTÆNDIG) i rapporten.
    Antal ladepunkter stemmer med Circle K's egne tal for de 11
    motorvejsanlaeg (05-01-2026), Odense SØ og Recharge City (12), Nørresundby (8), Sønderbro (6), EV
    VTS Vojens (4; Circle K 18-02-2026), Kerteminde (4 x 400 kW) og Tønder (4 x 300 kW).

    FAELDER:
      * 'Lynlader' er IKKE det samme som >=250 kW: Circle K's definition er 'min. 100 kW'. De fire
        forhandlerdrevne stationer ('DODO with COCO Fuel': Bogense, Kjellerup, Viborgvej Skive,
        Assentoft) har 200 kW / 2 (vioplader.dk) og staar i CIRCLEK_LADE_UDELADT (noegle: site-id).
        En NY forhandlerstation med flag skal tjekkes paa vioplader.dk eller i appen, foer den tilfoejes.
      * Servicen alene er ikke nok: fem motorvejsanlaeg (Himmerland, Sorø, Skærup V, Ustrup Ø/V) og
        N.Ringgade Aarhus har kun braendstoffet 'EL Ladestander', og EV-anlaeggene (siteType 'EV',
        brand CKAUTOMAT) har ofte ingen af delene (EV VTS Vojens) - siteType afgoer dem.
      * financialStatus 'Initial' er oprettet, ikke aabnet (EV Amagerbrogade, EV Hundige 06-10-2026)
        - udelades ALTID, ligesom i circlek_ingo(). Et EV-anlaeg UDEN evPricingRegion har heller
        ingen ladepris og er ikke i drift: EV Hillerød (Herredsvejen 10, ved Ingo-stationen) er
        'Active' men uden pris og flag, ikke med i juli-hentningen fra Circle K's ladekort (skoent det
        stod i stamdataene), ikke paa vioplader.dk og ikke i OSM. De fem EV-anlaeg i drift (Tappernøje
        V, Ejer Bavnehøj Ø+V, EV VTS Vojens, Taxa 4x35) har alle en prisregion. Faar det en prisregion
        eller et flag, kommer det med af sig selv.
      * Flaggene siger ikke HVIS hardware det er: Circle K har ogsaa 'samarbejde med andre
        ladeoperatører om ladestandere på vores stationer' (circlek.dk/lad-din-elbil-op), og appen
        viser E.ON's ladere (Circle K 01-09-2025). Tjek en ny post for en anden operatoers raekke
        inden for 150 m, foer den tilfoejes (Ribe: Norlys 89 m).
      * Lastbil: Circle K har ÉT anlaeg med baade bil- og lastbilladere (Ørstedsvej, Gammelby Ringvej,
        Padborg, Trafikcenter Slagelse); EU_EV_TRUCK_CHARGER giver en ekstra post med lastbil='ja' paa
        samme pin, saa refresh_retail parrer den med vores lastbilraekke (noeglen 'Circle K|lade|
        lastbil'). Brand-koden TRUCK ('TRUCKANLÆG DANSKE FRAGTMÆND', Engelsholmvej 39, Sdr Borup) er
        et rent lastbilanlaeg og giver KUN lastbilposten; navnet tages fra stednavnet i gadeteksten
        ('Circle K Truck Sdr Borup', som vores raekke). 31 andre TRUCK-anlaeg er ren diesel uden ladere.
        De fem anlaeg, circlek.dk's truckside naevner under 'Opladning til truck hos vores partner
        E.ON' (Høje Taastrup, Storebælt, Toldpladsen Padborg, Hirtshals, Tyrstrup), er E.ON's.
      * En ny brand-kode med ladere (fx INGO) faar henteren til at fejle: maerket paa standeren skal
        afgoeres i haanden, ikke gaettes (samme princip som CIRCLEK_BRAND i circlek_ingo).
      * Pins: Circle K's koordinat er tankanlaeggets; ladeparken kan ligge op til ~150 m derfra
        (Himmerland 108 m, Skærup V 159 m i OSM) - Skærup V's pin flyttes derfor IKKE til ladeparken,
        for saa melder refresh_retail en KOORD-AFVIGELSE hver uge. Fire af vores pins stod 118-187 m
        fra laderne (Odense SØ: ved Drejebænken 5/3B, hvor vioplader.dk har Allego's lader - Circle K's
        er ved BBR-tankbygningen paa Drejebænken 15; Frøslev Vest og Truck Sdr Borup: geokodet
        adressepunkt; Recharge City), mens OSM's ladere ligger 13-59 m fra stamdata-pinnen. Ved Sdr
        Borup er adressen ved laderen Engelsholmvej 45 (DAR, 21-32 m; tankraekken bruger den), ikke
        Circle K's 'Engelsholmvej 39', hvis adressepunkt ligger 187 m vaek.
      * Et anlaeg uden brugbar dansk koordinat udsendes med lat/lon None, saa refresh_retail melder
        det som INFO i stedet for at det i stilhed forsvinder og ligner en lukning.
    Navn: Circle K's anlaegsnavn i vores stil (_ck_ladenavn; 109 af de 128 parrede er identiske med
    vores); lastbilposten faar ' (lastbil)', som 'Circle K Ørstedsvej. Skanderborg (lastbil)'.
    Forventet: 130 bil + 5 lastbil (06-10-2026 og 13-10-2026)."""
    if not _robots_tilladt(CIRCLEK_LADE_URL):
        raise RuntimeError('circlek_ladere: robots.txt paa www.circlek.dk forbyder nu /station-search '
                           '- henter ikke')
    h = _text(CIRCLEK_LADE_URL, 90)
    try:
        sr = _json_after(h, 'station_results')
    except ValueError as e:
        raise RuntimeError(f'circlek_ladere: station_results ikke fundet paa {CIRCLEK_LADE_URL} - siden '
                           f'er lagt om ({e})')
    if not isinstance(sr, dict) or len(sr) < 350:
        raise RuntimeError(f'circlek_ladere: {len(sr) if isinstance(sr, dict) else "?"} anlaeg i '
                           f'station_results (forventet ~440) - behandles som en koerselsfejl')
    aktiv = lambda x: (isinstance(x, dict) and x.get('state') == 'ENABLED' and not x.get('inPreparation'))
    out, ukendte = [], []
    for sid, v in sr.items():
        s = v.get('/sites/{siteId}') or {}
        a = (v.get('/sites/{siteId}/addresses') or {}).get('PHYSICAL') or {}
        loc = v.get('/sites/{siteId}/location') or {}
        info = v.get('/sites/{siteId}/opening-info') or {}
        bi = v.get('/sites/{siteId}/business-info') or {}
        svc = {x.get('name'): x for x in (v.get('/sites/{siteId}/services') or []) if isinstance(x, dict)}
        fuels = {str(f.get('name') or '').upper() for f in (v.get('/sites/{siteId}/fuels') or [])
                 if isinstance(f, dict)}
        lastbil = aktiv(svc.get('EU_EV_TRUCK_CHARGER'))
        flag = aktiv(svc.get('EU_HIGH_SPEED_CHARGER')) or 'EU_EV_CHARGER' in fuels
        bil = s.get('siteType') == 'EV' or flag
        if not (bil or lastbil):
            continue
        if s.get('status') != 'Active' or info.get('hiddenInSim') or s.get('financialStatus') == 'Initial':
            continue                     # lukket, skjult eller oprettet-men-ikke-aabnet
        if s.get('siteType') == 'EV' and not (flag or lastbil) and not bi.get('evPricingRegion'):
            continue                     # EV-anlaeg uden flag og uden ladepris: ikke i drift (EV Hillerød)
        if (a.get('country') or 'DK').upper() != 'DK' or str(sid) in CIRCLEK_LADE_UDELADT:
            continue
        kode = (s.get('brand') or '').upper()
        if kode not in CIRCLEK_LADE_MAERKER:
            ukendte.append(f"{kode or '?'}: {s.get('name')}")
            continue
        lat, lon = _dk_koord(loc.get('lat'), loc.get('lng'))   # (None, None) -> INFO i refresh_retail
        gade_raa = _ren(a.get('street'))
        navn = _ck_ladenavn(s.get('name'))
        post = {'brand': 'Circle K', 'street': _ck_gade(gade_raa), 'postnr': _dk_postnr(a.get('postalCode')),
                'by': _ren(a.get('city')), 'lat': lat, 'lon': lon, 'kw': 0, 'plug': '', 'count': 0}
        if kode == 'TRUCK':
            sted = (gade_raa.split(',', 1)[1].strip() if ',' in gade_raa else '') or _ren(a.get('city'))
            out.append({**post, 'name': f'Circle K Truck {sted}'.strip(), 'lastbil': 'ja'})
            continue                     # rent lastbilanlaeg: ingen bilpost
        if bil:
            out.append({**post, 'name': navn, 'lastbil': ''})
        if lastbil:
            out.append({**post, 'name': f'{navn} (lastbil)', 'lastbil': 'ja'})
    if ukendte:
        raise RuntimeError(f"circlek_ladere: ladere under en ny brand-kode i Circle K's stamdata "
                           f"({'; '.join(ukendte[:5])}) - afgoer maerket paa standeren i haanden")
    out = _ret_kildefejl(_uniq(out))
    for lb, (lo, hi) in CIRCLEK_LADE_FORVENTET.items():
        n = sum(1 for r in out if r['lastbil'] == lb)
        if not lo <= n <= hi:
            raise RuntimeError(f'circlek_ladere: {n} {"lastbil" if lb else "bil"}anlaeg (forventet '
                               f'{lo}-{hi}) - behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Norlys (lastbil) (etape 3c, 13-10-2026: fundet og bygget af en skeptiker, adresser og antal aflaest af Norlys' egne videoer; kun rapport)
NORLYS_LASTBIL_URL = ('https://norlys.dk/erhverv/opladning/transportvirksomheder/'
                      'se-ladestationer-til-tung-trafik/')
NORLYS_LASTBIL_MIN = 8      # faerre videoer end dette = siden er lagt om, ikke tre lukninger
# Wistia-video-id paa Norlys' side -> (byoverskrift, navn, gade, postnr, by, lat, lon, kW, antal, stik).
# Gade og antal udtag er AFLAEST af videoens egne tekstskilte 13-10-2026 ("Velkommen til Norlys
# ladestation til tung transport" + adresse, og "<N> x ladeudtag"). Effekten staar ikke paa
# siden; se docstringen for kilden til hvert tal. kW None = ukendt -> udelades (se FAELDER).
# Koordinaterne er vores egne raekkers (1-87 m fra DAR-punktet for Norlys' adresse); Korsoer
# og Odense er DAR-adressepunktet for adressen paa skiltet.
NORLYS_LASTBIL = {
    'r3a8ge234x': ('Aarhus', 'Aarhus Havn', 'Oceanvej 2', '8000', 'Aarhus C',
                   56.14021, 10.224742, 400, 4, 'CCS'),
    'yeqb2d8mtb': ('Aarup', 'Industrivej 20', 'Industrivej 20', '5560', 'Aarup',
                   55.412761, 10.054583, 400, 2, 'CCS'),
    'tezyp9s536': ('Esbjerg', 'Norlys Esbjerg', 'Taurusvej 5', '6700', 'Esbjerg',
                   55.458858, 8.464008, 400, 4, 'CCS'),
    'ck5mz86qgn': ('Herning', 'Transportbuen 7, Herning', 'Transportbuen 7', '7400', 'Herning',
                   56.123426, 9.099601, 400, 8, 'CCS'),
    'aytgc6c2mr': ('Hillerød', 'Lokesvej 1', 'Lokesvej 1', '3400', 'Hillerød',
                   55.92847, 12.258054, 400, 4, 'CCS'),
    'ltvscw0l0u': ('Hvidovre', 'Norlys Hvidovre', 'Hammerholmen 2', '2650', 'Hvidovre',
                   55.613105, 12.481868, 400, 2, 'CCS'),
    'onerm9spbq': ('Køge', 'Dieselvej 5', 'Dieselvej 5', '4600', 'Køge',
                   55.489522, 12.164307, 400, 8, 'CCS'),
    'bd5gg73qcp': ('Korsør', 'Energivej 8B, Korsør', 'Energivej 8B', '4220', 'Korsør',
                   55.354182, 11.141465, 400, 4, 'CCS'),
    'wcds3dzsc9': ('Odense', 'Højmevej 19, Odense', 'Højmevej 19', '5250', 'Odense SV',
                   55.355791, 10.333162, 400, 2, 'CCS'),
    'd84zl25scj': ('Randers', 'Gl. Århusvej 6, Sdr. Borup', 'Gl. Århusvej 6', '8940', 'Randers SV',
                   56.411421, 10.076323, 1000, 8, 'CCS+MCS'),
    '6kg54t6hap': ('Vejle', 'Sysselvej 48, Vejle', 'Sysselvej 48', '7100', 'Vejle',
                   55.745448, 9.598353, 400, 14, 'CCS'),
}


def _norlys_lastbil_videoer(h):
    """Siden -> [(byoverskrift, wistia-id)] fra videoTile-blokken 'Se vores ladestationer til
    tung transport'. Blokken ligger som HTML-escapet JSON i et section-elements data-properties;
    alle blokke proeves, saa attributternes raekkefoelge er ligegyldig."""
    for blok in re.findall(r'data-properties="([^"]*)"', h):
        if 'videoTile' not in blok:
            continue
        try:
            d = json.loads(_html.unescape(blok))
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get('contentTypeAlias') != 'videoTile':
            continue
        p = d.get('properties') or {}
        if 'tung transport' not in (p.get('videoHeading') or '').lower():
            continue
        ud = []
        for v in p.get('videos') or []:
            # 23-11-2026 (Umbraco-blokliste v2): hver video ligger nu i {"content": {"properties": ...},
            # "settings": null} - foer direkte som {"properties": ...}. Begge former laeses.
            q = ((v or {}).get('content') or v or {}).get('properties') or {}
            by, vid = ' '.join((q.get('heading') or '').split()), (q.get('wistiaVideoId') or '').strip()
            if vid and (by, vid) not in ud:
                ud.append((by, vid))
        return ud
    raise RuntimeError('ingen videoTile "tung transport" paa siden - lagt om? '
                       f'({NORLYS_LASTBIL_URL})')


def norlys_lastbil():
    """Norlys' offentlige ladestationer til tung transport (lastbiler og busser), fra Norlys' EGEN
    side. KUN lastbilraekker: Norlys' bilnet (lynladeparker, McDonald's, Plantorama m.fl., 160+
    raekker) har ingen aaben liste - kortet paa norlys.dk er Montas, og alle dets datakald kraever
    et bearer-token (api.monta.app svarer 401, 13-10-2026).

    Kilde: norlys.dk/erhverv/opladning/transportvirksomheder/se-ladestationer-til-tung-trafik/
    ('Se vores ladestationer til tung transport'; transportsiden linker dertil med 'Se videoer af
    ALLE vores ladestationer'). Siden har én kort video pr. station med byen som overskrift og et
    Wistia-id (11 stationer 13-10-2026). Adressen og antallet af udtag staar KUN i videoernes
    tekstskilte, ikke i HTML'en; de er aflaest 13-10-2026 og ligger i NORLYS_LASTBIL. Henteren
    laeser byerne og video-id'erne live og stopper (RuntimeError) ved et ukendt eller udskiftet
    id, saa nogen ser den nye video igennem i stedet for at en station gaettes ind.
    robots.txt (norlys.dk, 13-10-2026): 'User-agent: * / Disallow:' - alt tilladt; fast.wistia.com
    tillader /embed/medias/ (bruges kun til fejlbeskeden ved et ukendt id). Tjekkes ved hver koersel.

    Effekt (staar ikke paa siden): Randers 1.000 kW MCS (videoens skilt '1.000 kWh lader' og
    Dansk e-Mobilitet 12-12-2025: 'Danmarks foerste offentlige MCS-lader i Sdr. Borup ved
    Randers'); Hilleroed 400 (skiltet 'Op til 400 kW'); Aarhus, Esbjerg og Korsoer 400 (Norlys,
    Via Ritzau 26-10-2023: '400 kW paa alle tre lokationer'); Aarup 400 (Norlys 30-03-2026: 'op
    til 400 kW pr. ladeplads'); Herning, Koege, Vejle og Hvidovre 400 som vores raekker (Norlys'
    Monta-data, juli 2026); Odense 400 (skiltet 'Op til 400 kW' paa standeren i videoen, 14,8-16,0 s;
    aflaest af en efterforsker og en skeptiker hver for sig 13-10-2026).

    Efterproevet 13-10-2026 mod superladere_dk.csv (170 Norlys-raekker, 4 med Lastbil=ja): 9 af
    de 11 stationer er vores raekker (DAR-punktet for skiltets adresse ligger 1-87 m fra vores
    naal), Korsoer og Odense mangler, og alle 4 lastbilraekker staar paa listen (0 kun hos os).
    Aarhus Havn, Norlys Esbjerg, Lokesvej 1, Norlys Hvidovre og Sysselvej 48 staar som
    BILraekker (Lastbil tom) og skal have Lastbil=ja; Aarhus har 8 udtag mod skiltets 4 og
    adressen Oceanvej 4 (skiltet og DAR-punktet 1 m fra vores naal: Oceanvej 2); 'Dieselvej 8'
    findes ikke i DAR (skiltet: Dieselvej 5, 11 m fra naalen); Sdr. Borup staar med 400 kW / CCS.
    De rettes i CSV'en og Korsoer tilfoejes, FOER henteren kobles paa - ellers melder
    refresh_retail de fem som nye lastbilanlaeg oven paa bilraekkerne.

    FAELDER:
      * Data staar i videoerne, ikke i teksten. Et nyt eller udskiftet video-id stopper henteren:
        Aarup og Odense fik nye videoer 12-10-2026 ('Norlys ladestation i Aarup/Odense'), saa et
        nyt id er et reelt tegn paa en aendring (fx flere udtag). Ret NORLYS_LASTBIL efter skiltene:
        fast.wistia.com/embed/medias/<id>.json giver mp4- og storyboard-URL'er (embed-ssl.wistia.com,
        robots tillader); adressen staar i de foerste ca. 3 s, '<N> x ladeudtag' omkring 6-10 s.
      * Kun Lastbil='ja'-poster: refresh_retail matcher bil- og lastbilraekker hver for sig
        (noeglen 'Norlys|lade|lastbil'), saa Norlys' bilraekker sammenlignes aldrig med denne
        liste og kan ikke blive til falske lukninger.
      * Norlys saelger lastbilladere 'fra 90-400 kW' (transportsiden): en ny station kan altsaa ligge
        under 250 kW. Effekten skal aflaeses (skilt, video, pressemeddelelse), foer posten faar kW;
        kW None i NORLYS_LASTBIL = ukendt -> posten udelades. Odense var ukendt, til skiltet 'Op til
        400 kW' blev fundet i videoen 13-10-2026. Pinnen er DAR-adgangspunktet for Højmevej 19, ikke
        selve laderen (Overpass-spejlene svarede ikke den dag).
      * Aarhus (Dania Connect) er kun offentlig kl. 6-17 (Norlys 26-10-2023); den er stadig en
        offentlig lastbilstation.
      * Byoverskrifterne har efterstillede mellemrum ('Aarhus '); de normaliseres.
      * Forsvinder en kendt by fra siden, udelades dens raekke, og refresh_retail melder MULIG
        LUKNING. Faerre end NORLYS_LASTBIL_MIN videoer behandles som en omlagt side (fejl).

    Forventet: 11 (11 videoer, 13-10-2026).
    """
    if not _robots_tilladt(NORLYS_LASTBIL_URL):
        raise RuntimeError('robots.txt paa norlys.dk forbyder nu lastbilsiden - hentes ikke')
    par = _norlys_lastbil_videoer(_text(NORLYS_LASTBIL_URL, 60))
    if len(par) < NORLYS_LASTBIL_MIN:
        raise RuntimeError(f'kun {len(par)} videoer (mindst {NORLYS_LASTBIL_MIN}) - siden lagt om? '
                           'bruges ikke')
    ukendt = [(by, vid) for by, vid in par if vid not in NORLYS_LASTBIL]
    omdoebt = [(by, vid) for by, vid in par if vid in NORLYS_LASTBIL
               and by.casefold() != NORLYS_LASTBIL[vid][0].casefold()]
    if ukendt or omdoebt:
        # Kort og med byen FOERST: refresh_retail klipper fejllinjen ved 250 tegn.
        navne = []
        for by, vid in ukendt:
            u = f'https://fast.wistia.com/embed/medias/{vid}.json'
            try:
                navn = _json(u, 30)['media']['name'] if _robots_tilladt(u) else '?'
            except Exception:
                navn = '?'
            navne.append(f'{by} ({vid}, "{navn}")')
        navne += [f'{by} ({vid}, var {NORLYS_LASTBIL[vid][0]})' for by, vid in omdoebt]
        raise RuntimeError('ny/aendret video: ' + '; '.join(navne) + ' - ret NORLYS_LASTBIL efter '
                           'skiltene (adresse, "N x ladeudtag"); intet tilfoejet')
    ud = []
    for by, vid in par:
        _, navn, gade, pn, bynavn, lat, lon, kw, antal, stik = NORLYS_LASTBIL[vid]
        if kw is None:
            continue                       # effekt ukendt (Odense) - se FAELDER
        lat, lon = _dk_koord(lat, lon)
        if lat is None or not _dk_postnr(pn):
            raise RuntimeError(f'ugyldig koordinat/postnr i NORLYS_LASTBIL for {vid}')
        ud.append({'brand': 'Norlys', 'name': navn, 'street': gade, 'postnr': pn, 'by': bynavn,
                   'lat': lat, 'lon': lon, 'kw': int(kw), 'plug': stik, 'count': int(antal),
                   'lastbil': 'ja'})
    if not ud:
        raise RuntimeError('0 stationer efter udvaelgelsen - bruges ikke')
    return ud


# ---- Q8 (ladere) (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- Q8-ladere (etape 3c, 06-10-2026: Q8's egne EVSE'er fra q8truck.com + Q8's stationsliste;
#      genkoert og rettet af en skeptiker 13-10-2026)
# Kraever Q8TRUCK_URL, Q8_F24_URLS, _q8_f24_liste, _q8_navn, _q8_gade og _q8_distrikt fra Q8_F24-
# blokken og _afst_m fra Normal-blokken.
Q8_LADE_TAG = 'CHARGE_QUICK_CHARGE_300KW'     # q8.dk: 'Lynladning 300+ kW'
Q8_LADE_PRAEFIKS = 'DK*Q8E'                   # Q8 Danmarks EVSE-operatoer-id
Q8_LADE_FORVENTET = (3, 20)                   # 06-10 og 13-10-2026: 5
Q8_LADE_PAR_M = 300                           # EVSE-lokation og Q8-station er samme anlaeg
Q8TRUCK_LADE_SPAEND = (200, 1499)             # 13-10-2026: 489 lokationer >= 250 kW, 04-11-2026: 421
ROAMING_LOFT = 600                            # validate.py: et CCS-udtag paa en bilraekke <= 600 kW
_Q8TRUCK_LADE_CACHE = {}                      # én hentning pr. koersel for q8_ladere/spirii/edf/stella
# Q8-stationer med 300+ kW-maerket, som Q8Truck's ladekort ikke har EVSE'er for. Noegle: Q8's
# stations-id. Laeses af q8_ladere(), saa de ikke taeller mod vagten for manglende EVSE-data.
Q8_LADE_UDEN_EVSE = {
    # F24 Padborg, Thorsvej 1: 27 m fra vores 'Q8 Truck Padborg' (lastbillader, OSM
    # node/13850293182 brand=Q8 hgv=designated, 7 m fra raekken). Hverken q8truck.com's
    # ladekort eller fueling-posten 'Padborg (Q8Truck) (DK3422)' har ladepunkter (13-10-2026).
    '2699656': 'F24 Padborg, Thorsvej 1 - lastbillader uden roaming-data',
}


def _q8truck_ladesteder(floor=250):
    """Alle danske ladelokationer med et udtag paa >= floor kW i Q8Truck's stationsfinder.

    Kilde: www.q8truck.com/da/stations?mode=charging (Q8Truck International B.V., Q8's
    lastbilkort; linket fra q8.dk/erhverv/q8truck/). Siden POST'er til /api/poi/locations;
    {'query': {'country': 'DK', 'hasCharging': True, 'minimalPower': N}} giver alle danske
    lokationer (489 den 13-10-2026 med N=249, 421 den 04-11-2026; side for side, se _q8truck_alle) med pr. EVSE: id (EVSE-ID med
    operatoer-praefiks, fx 'DK*Q8E*E78005'), stiktype, maxPower og status. Det er roaming-data:
    Q8's egne ladere (DK*Q8E) og andre operatoerers. robots.txt: 'User-Agent: * / Allow: /',
    kun /preview-visual-editor forbudt. Tjekkes ved hver koersel.

    FAELDER:
      * minimalPower er EKSKLUSIV: N=150 giver ingen lokation med 150 kW som staerkeste udtag,
        N=149 giver 233 (13-10-2026). Der spoerges derfor med floor - 1; et anlaeg paa
        praecis 250 kW ville ellers forsvinde i stilhed.
      * 'take' gav HTTP 500 indtil oktober 2026; nu er 25 pr. kald loftet, og der bladres med skip
        (_q8truck_alle). Over 1.500 lokationer er stadig en fejl: saa er filteret ikke slaaet til.
      * Kortet er ikke komplet for alle operatoerer: Allego mangler halvdelen af sine
        300 kW-udtag, Stella tre hubs. Effekten kan vaere kappet: 400 kW-udstyr staar ofte
        som 360 kW (E.ON Lillebælt Syd, EDF Korsør, Spirii Silkeborg og IBF Charge).
      * Hvert EVSE har kun ét 'chargingConnectorType'. Et EVSE med baade CCS og CHAdeMO kan
        staa som CHAdeMO 50 kW (Fastned), saa CCS-tal herfra kan vaere for lave.
      * Status ('Available', 'Busy', 'Defect', 'Unknown') bruges ikke.
    -> [{'navn','operatoer','lat','lon','adresse','evser': [(id, stik, kw, status)]}]"""
    if floor in _Q8TRUCK_LADE_CACHE:
        return _Q8TRUCK_LADE_CACHE[floor]
    if not _robots_tilladt(Q8TRUCK_URL):
        raise RuntimeError('q8truck_ladesteder: robots.txt paa www.q8truck.com forbyder nu /api/ - henter ikke')
    # Ingen Referer-header: API'et svarer det samme uden (efterproevet 13-10-2026), og en Referer
    # fra en side, kaldet ikke kom fra, er forfalsket - det goer vi ikke.
    res = _q8truck_alle({'country': 'DK', 'hasCharging': True, 'minimalPower': floor - 1}, 90)
    if not Q8TRUCK_LADE_SPAEND[0] <= len(res) <= Q8TRUCK_LADE_SPAEND[1]:
        raise RuntimeError(f'q8truck_ladesteder: {len(res)} lokationer (forventet ~490, hoejst '
                           f'{Q8TRUCK_LADE_SPAEND[1]}) - svaret er tomt eller kappet')
    out = []
    for x in res:
        cl = x.get('chargingLos') or {}
        c = x.get('coordinates') or cl.get('coordinates') or {}
        lat, lon = _dk_koord(c.get('latitude'), c.get('longitude'))
        if lat is None or ((x.get('address') or {}).get('country') or 'DK').upper() != 'DK':
            continue
        evser = []
        for dev in cl.get('chargingDevices') or []:
            for e in dev.get('evses') or []:
                t = e.get('chargingConnectorType') or {}
                evser.append(((e.get('id') or '').upper(), t.get('plugType') or '',
                              _f(t.get('maxPower')) or 0, e.get('status') or ''))
        out.append({'navn': _ren(x.get('name')), 'operatoer': cl.get('operator') or '',
                    'lat': lat, 'lon': lon, 'adresse': x.get('address') or {}, 'evser': evser})
    _Q8TRUCK_LADE_CACHE[floor] = out
    return out


def _roaming_udtag(lok, praefikser, floor, loft=ROAMING_LOFT, ubevist_kw=()):
    """EVSE'erne paa en lokation med et af praefikserne og floor-loft kW -> (kw, antal, stik).

    Praefikserne staar i prioriteret orden: har lokationen EVSE'er med det foerste, bruges
    kun de (Stella: DK*STE foer de gamle ViggoEnergy-ID'er DK*VIG*E02*14 for samme udtag).
    Samme EVSE-nummer under flere praefikser er ét udtag: Stellas udtag staar baade som
    DK*STE*E3516355, DK*VIG*E3516355 og DK*MON*E3516355 (Monta er Stellas platform), saa
    Bernstorffsgade har 17 poster, men 14 udtag - det tal Stella selv viser. Et udtag over
    loftet (600 kW, en bilraekke) er MCS eller et kabinettal og taelles ikke."""
    for p in praefikser:
        hurtige = {}
        for eid, stik, kw, _ in lok['evser']:
            if eid.startswith(p) and floor <= kw <= loft and kw not in ubevist_kw:
                hurtige.setdefault(eid.split('*', 2)[-1], (stik, kw))
        if hurtige:
            break
    else:
        return None
    stik = sorted({'CCS' if s.lower() == 'ccs' else 'CHAdeMO' if s.lower() == 'chademo' else s
                   for s, _ in hurtige.values()}, key=lambda s: s != 'CCS')
    return int(max(kw for _, kw in hurtige.values())), len(hurtige), '+'.join(stik)


def q8_ladere(floor=250):
    """Q8's og F24's egne ladeanlaeg med udtag paa >= floor kW (personbiler).

    Kilder, begge Q8's egne:
      1. Stationslisten paa q8.dk og f24.dk (_q8_f24_liste, samme som q8_f24()): tagget
         CHARGE_QUICK_CHARGE_300KW ('Lynladning 300+ kW') viser HVILKE stationer der har
         300+ kW, men ikke antal eller effekt pr. udtag.
      2. Q8Truck's ladekort (_q8truck_ladesteder): Q8 Danmarks egne EVSE'er (praefiks
         DK*Q8E) med maxPower pr. udtag. Ladeanlaeggene drives sammen med Skellefteå Kraft
         (OSM operator=Skellefteå Kraft paa Himmerland Oest), men EVSE-ID'et og maerket er Q8's.
    Raekkerne kommer fra 2.; 1. bruges til navn, maerke (Q8/F24) og som vagt.

    Efterproevet 06-10 og 13-10-2026: 6 stationer har 300+ kW-tagget; 5 af dem har DK*Q8E-
    udtag >= 250 kW paa 0-29 m af Q8's stationspunkt (Himmerland: 121 m, ladeparken ligger for
    sig paa rastepladsen): Himmerland Motorvej Oest (12 x 400; vores 'Q8 Himmerland Øst' passer
    paa 14 m; OSM 10 + 2 CCS, brand=Q8), Tagensvej 90 (6 x 350; kun 300KW-tagget), Søndergade 255
    Frederikshavn, Randersvej 162 Aarhus N og Scheelsmindevej 2 Aalborg SV (hver 2 x 350 + 4 x
    150 kW; baade 150KW- og 300KW-tagget). Electromaps har de tre sidste som 2 x 300 + 4 x 150
    (opdateret 2025). Q8's pressemeddelelser fra 2022-23 (3 lynladere x 2 udtag, 150 kW) og
    OSM (6 x 150 kW) er foraeldede. Alle oevrige DK*Q8E-udtag er 225 kW eller mindre.
    Den 6. station, F24 Padborg, se Q8_LADE_UDEN_EVSE.

    FAELDER:
      * EVSE-praefikset er det samme for Q8 og F24 ('F24 - Nyborg' har DK*Q8E); maerket
        tages fra naermeste station i Q8's liste inden for Q8_LADE_PAR_M. Et F24-anlaeg ville
        blive 'F24' og meldt som ukendt maerke i ladefilen - det er meningen.
      * Q8's 300KW-tag er stationens staerkeste lader, ikke antallet: Søndergade har 2 udtag
        paa 350 kW og 4 paa 150 kW, og kun de 2 taeller.
      * Lastbilanlaeg (Q8 Truck Padborg) leveres ikke herfra; Lastbil er altid ''. Raekken
        'Q8 Truck Padborg' (noegle Q8|lade|lastbil) bliver derfor slet ikke sammenlignet.
      * Vi havde 2 Q8-laderaekker; 4 nye paa én gang afvises af refresh_retail (over 10 %),
        saa de fire skal tilfoejes i haanden foer henteren kobles paa.
      * Er mindre end halvdelen af de taggede stationer genfundet i ladekortet, er det ene
        af de to svar i stykker: RuntimeError.
      * Fra senest 09-11-2026 er ogsaa q8.dk Next.js, og ingen af siderne har de detaljerede tags:
        kun genericTags 'CHARGE' (71 stationer, de fleste med 150 kW). Saa bruges 'CHARGE' til at
        finde stationerne, og vagten om taggede stationer uden udtag i ladekortet springes over
        ('CHARGE' siger intet om 300 kW). Effekt og antal kommer som altid fra ladekortet. De
        ugentlige koersler 09-11 og 16-11-2026 fejlede paa det manglende tag.
    Forventet: 5 (06-10 og 13-10-2026)."""
    stationer = _q8_f24_stationer()

    def tags(x):
        return {s.get('specificTag') for s in x.get('allServices') or [] if isinstance(s, dict)}
    detaljeret = any(Q8_LADE_TAG in tags(x) for x in stationer.values())
    taggede = {}
    for sid, x in stationer.items():
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if lat is not None and (Q8_LADE_TAG in tags(x) if detaljeret else 'CHARGE' in (x.get('genericTags') or [])):
            taggede[sid] = (x, lat, lon)
    if not taggede:
        raise RuntimeError(f'q8_ladere: ingen stationer med {Q8_LADE_TAG} eller CHARGE i Q8\'s liste - siden er lavet om?')
    alle = {}
    for sid, x in stationer.items():
        lat, lon = _dk_koord(x.get('latitude'), x.get('longitude'))
        if lat is not None:
            alle[sid] = (x, lat, lon)
    out, fundet = [], set()
    for lok in _q8truck_ladesteder(floor):
        u = _roaming_udtag(lok, [Q8_LADE_PRAEFIKS], floor)
        if not u:
            continue
        naer = sorted((_afst_m(lok['lat'], lok['lon'], la, lo), sid) for sid, (_, la, lo) in taggede.items())
        sid = naer[0][1] if naer and naer[0][0] <= Q8_LADE_PAR_M else None
        if sid:
            fundet.add(sid)
        else:
            # Ingen station med 300+ kW-tagget naer: maerket afgoeres af naermeste station i HELE Q8/F24-
            # listen, saa et F24-anlaeg bliver 'F24' (UKENDT MÆRKE i ladefilen) og ikke en Q8-raekke
            # (review 13-10-2026). Foer blev alt uden tagget station 'Q8'.
            naer = sorted((_afst_m(lok['lat'], lok['lon'], la, lo), s2) for s2, (_, la, lo) in alle.items())
            sid = naer[0][1] if naer and naer[0][0] <= Q8_LADE_PAR_M else None
        if sid:
            x = alle[sid][0]
            brand = {'F24': 'F24'}.get((x.get('network') or '').strip(), 'Q8')
            navn = _q8_navn(x.get('name'))
            gade = _q8_gade(navn.partition(', ')[2] or _ren(x.get('street')))
            pn, by = _dk_postnr(x.get('postalCode')), _q8_distrikt(_ren(x.get('city')).title())
        else:
            a = lok['adresse']
            brand, navn = 'Q8', re.sub(r'^\*?Q8\s+', '', lok['navn'])
            gade, pn, by = _ren(a.get('street')), _dk_postnr(a.get('zipCode')), _ren(a.get('city'))
        out.append({'brand': brand, 'name': f'{brand} {navn}', 'street': gade, 'postnr': pn, 'by': by,
                    'lat': lok['lat'], 'lon': lok['lon'], 'kw': u[0], 'count': u[1], 'plug': u[2],
                    'lastbil': ''})
    mangler = [taggede[s][0].get('name') for s in taggede if s not in fundet and s not in Q8_LADE_UDEN_EVSE]
    if detaljeret and len(mangler) > len(taggede) / 2:
        raise RuntimeError(f'q8_ladere: {len(mangler)} af {len(taggede)} stationer med 300+ kW-tag '
                           f'har ingen DK*Q8E-udtag i ladekortet (fx {mangler[0]!r}) - et af svarene er i stykker')
    if not Q8_LADE_FORVENTET[0] <= len(out) <= Q8_LADE_FORVENTET[1]:
        raise RuntimeError(f'q8_ladere: {len(out)} anlaeg >= {floor} kW (forventet ~5) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Spirii, EDF og Stella (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; kun rapport)
# ---- Spirii, EDF og Stella via roaming (etape 3c, 06-10-2026: KUN_RAPPORT - ingen egen liste;
#      genkoert og rettet af en skeptiker 13-10-2026)
# Kraever _q8truck_ladesteder og _roaming_udtag fra Q8-lade-blokken.
# Ingen af de tre operatoerer har en offentlig liste: Spirii og EDF power solutions (som koerer
# paa Spirii) findes kun i Spirii Go-appen og i Spiriis API, som kraever en forretningsaftale;
# Stellas hjemmeside viser 3 af 7 hubs. Q8Truck's ladekort har deres EVSE'er med operatoer-
# praefiks, men det er roaming-data og ikke komplet (Stella Tobaksvejen/Strandvejen/Torvestrædet
# mangler), og effekten kan vaere kappet (400 kW-udstyr som 360). Derfor kun rapport
# (refresh_retail.KUN_RAPPORT).
ROAMING_OPERATOERER = {
    # brand: (EVSE-praefikser, forventet antal anlaeg >= 250 kW 13-10-2026)
    'Spirii': (('DK*SPI',), (5, 30)),          # 10
    'EDF': (('DK*EDF',), (5, 30)),             # 10
    'Stella': (('DK*STE', 'DK*VIG'), (2, 15)),  # 4 (DK*VIG = ViggoEnergy, Stellas gamle navn; i prioriteret orden)
    # Trin 1 (17-11-2026): Norlys' bilnet og EWII har ingen liste, vi maa hente (Norlys' kort er map.monta.app med
    # forespoergsel, som robots.txt forbyder; EWII har ingen), saa de foelges her som Spirii og EDF (KUN_RAPPORT).
    'Norlys': (('DK*NOR',), (130, 230)),       # 182 lokationer >= 250 kW, heraf ca. 10 lastbilanlaeg (norlys_bil)
    'EWII': (('DK*EWI',), (20, 60)),           # 36 med udtag >= 250 kW, naar 270 kW-udtagene ikke taelles
}
# Udtag, hvis effekt i roamingkortet ikke er bevist: EWII's EVSE'er med praecis 270 kW (22 lokationer 17-11-2026, fx
# Rødding, Tim, Gram, Holsted, Ringe og Hvide Sande) staar i OSM med 'socket:type2_combo:output=240 kW' paa 6 af de 7,
# hvor OSM har effekten (Vedersø Klit, Birkemosevej Kolding, Åvænget Herning, Godthåbparken Bramming, Horns Bjerge
# Blåvand og Nørregade Hvide Sande); kun Petersmindevej i Vejen siger 300. Under lagets graense paa 250 kW: de taelles
# ikke, foer en anden kilde viser over 250 kW pr. udtag.
ROAMING_UBEVIST_KW = {'EWII': {270}}

# Roaming-lokationer, der er afgjort IKKE at skulle paa kortet (17-11-2026). '_udelad' bruges af roaming_ladere;
# KILDEFEJL UBRUGT melder, naar en lokation forsvinder fra kortet. Kommer en anden kilde (operatoerens egen tekst,
# OSM eller Electromaps med offentlig adgang og >= 250 kW pr. udtag), fjernes posten, og anlaegget tilfoejes.
_ROAMING_UAFKLARET = ('kun i roamingkortet 17-11-2026: hverken i OSM eller i Norlys\' pressemeddelelser; adgangen er '
                      'ukendt (Monta-id\'er som navn peger på firma- og partneranlæg)')
KILDEFEJL.update({
    # Roamingkortet stavede 'Stejlhoj'/'Lykkebaekvej' 17-11-2026 og 'Stejlhøj'/'Lykkebækvej' 24-11-2026 (KILDEFEJL UBRUGT).
    ('Norlys', 'stejlhøj 7a'): {'_udelad': _ROAMING_UAFKLARET},           # 2A-5274439, Kalundborg, 4 x 400
    ('Norlys', 'jenagade 22'): {'_udelad': _ROAMING_UAFKLARET},           # København S, 2 x 300
    ('Norlys', 'viborgvej 155a'): {'_udelad': _ROAMING_UAFKLARET},        # 2A-6020971, Aarhus V, 4 x 300
    ('Norlys', 'klausdalsbrovej 493'): {'_udelad': _ROAMING_UAFKLARET},   # 'KDB Tanken', Herlev, 4 x 400
    ('Norlys', 'amager strandvej 395'): {'_udelad': 'roamingnavnet er "Skanska A/S" (1 x 300): et firmaanlæg (17-11-2026)'},
    ('Norlys', 'fjordvej 15'): {'_udelad': _ROAMING_UAFKLARET},           # 1A-4388030, Nykøbing F, 2 x 300
    ('Norlys', 'lykkebækvej 1'): {'_udelad': _ROAMING_UAFKLARET},        # 1A-4388023, Køge, 2 x 300
    ('Norlys', 'ingerslevs boulevard 3'): {'_udelad': _ROAMING_UAFKLARET},  # 1A-6020933, Aarhus C, 6 x 300
    ('Norlys', 'fælledvej 1'): {'_udelad': _ROAMING_UAFKLARET},           # 1B-4388028, Slagelse, 2 x 300 ('Faelledvej' til 23-11-2026)
    ('Norlys', 'jægergårdsgade 118'): {'_udelad': _ROAMING_UAFKLARET},    # Aarhus C, 4 x 300
    # Randers Storcenter (8 x 300) og Baltivej 12, Nørre Alslev (4 x 300) ligger 120 og 58 m fra Clevers anlaeg samme
    # sted; om det er Norlys-udtag paa samme plads eller roaming-skygger, viser ingen anden kilde.
    ('Norlys', 'merkurvej 55'): {'_udelad': _ROAMING_UAFKLARET + '; 120 m fra Clevers Randers Storcenter'},
    ('Norlys', 'baltivej 12'): {'_udelad': _ROAMING_UAFKLARET + '; Clevers Lynladestation Nørre Alslev har adressen'},
    # 'Ladepark Køge, Dieselvej' (8 x 600 + 7 x 400 kW): 600 kW-udtag er lastbil/MCS-niveau, men stationen er ikke i
    # Norlys' videoer af lastbilstationerne (NORLYS_LASTBIL har Dieselvej 5, 8 x 400) - uafklaret.
    ('Norlys', 'dieselvej 6'): {'_udelad': _ROAMING_UAFKLARET + '; 600 kW-udtag (lastbil?) 95 m fra Dieselvej 5'},
    # Kilden stavede vejen 'Norre Alle 12B' 17-11-2026 og 'Nørre Alle 12B' 24-11-2026 (KILDEFEJL UBRUGT 23-11).
    ('EWII', 'nørre alle 12b'): {'_udelad': "'Oil - Assens': 17-11-2026 2 x CHAdeMO 400 kW og 2 'Unknown', 24-11-2026 "
                                            "4 x CCS 400 kW i roamingkortet - kun roamingkortet; ingen anden kilde"},
    # Kilden skrev 'Lufthavnsboulevarden' 17-11 og 'Lufthavnsboulevarden 0' 01-12-2026 (KILDEFEJL UBRUGT).
    ('EWII', 'lufthavnsboulevarden 0'): {'_udelad': "'Supportbygningen' i Københavns Lufthavn (2 x 400): adgangen er "
                                                  "ukendt; ingen anden kilde (17-11-2026)"},
    ('EWII', 'handlingsvej øst'): {'_udelad': "'C36', Handlingsvej Øst i lufthavnens område (2 x 300): adgangen er "
                                              "ukendt; ingen anden kilde (17-11-2026)"},
})

KILDEFEJL.update({
    # Roaming-kortet kapper effekten: vores raekker staar med operatoerens/Electromaps' tal.
    # IBF Charge: Electromaps 'CCS2 x 2, 400 kW' (opdateret 05-11-2025); kortet 2 x 360.
    ('Spirii', 'erhvervsvej 6'): {'kw': 400},
    # SuperCharger Silkeborg: Electromaps 'CCS2 x 8, 400 kW' (opdateret 22-09-2025); kortet 8 x 360.
    ('Spirii', 'bavnehøjvej 2'): {'kw': 400},
    # EDF Korsør: OSM way/1456997597 (brand=EDF, 19 x CCS 400 kW, 800 V) og Electromaps
    # 'CCS2 x 19, 400 kW' (opdateret 15-07-2026); kortet 19 x 360.
    ('EDF', 'energivej 5'): {'kw': 400},
    # EDF Frederiksberg (Sankt Markus Plads): OSM way/1544736435 (operator EDF, 4 x CCS 400 kW) og
    # Electromaps 'CCS2 x 4, 400 kW'; kortet 4 x 360. Spiriis EDF-historie: Korsørs Kempower-udtag
    # 'up to 400 kW', kortet 19 x 360 - samme kappe (efterproevet 13-10-2026).
    ('EDF', 'julius thomsens plads 1'): {'kw': 400},
    # Stella Landgreven: Stellas egen side 'Landgreven / 2 charge points / 300 kW'; kortet 2 x 350.
    ('Stella', 'landgreven 10'): {'kw': 300},
})


def _roaming_navn(brand, lok):
    """Navn i stil med vores raekker: Spiriis egne stednavne uden ' - 300kW'; EDF som 'EDF <by>';
    Stella som 'Stella <vej>' (Stellas lokationer hedder '02', '04', '12' i roaming-data)."""
    a = lok['adresse']
    vej = re.sub(r'\s*\d.*$', '', _ren(a.get('street'))).strip()
    if brand == 'EDF':
        return f"EDF {_ren(a.get('city'))}".strip()
    if brand == 'Stella':
        return f'Stella {vej}'.strip()
    return re.sub(r'\s*-\s*\d+\s*kW$', '', lok['navn'], flags=re.I) or vej


def roaming_ladere(brand, floor=250):
    """En operatoers anlaeg med >= floor kW i Q8Truck's ladekort, udvalgt paa EVSE-praefiks.

    Kilde og faelder: se _q8truck_ladesteder. Praefikset er operatoerens EVSE-ID, ikke navnet,
    saa roaming-skygger hos andre operatoerer kommer ikke med. KILDEFEJL (ovenfor) retter de
    kendte, kappede effekter, saa rapporten ikke gentager dem hver uge.

    Efterproevet 13-10-2026 mod superladere_dk.csv, 150 m:
      * Spirii: 6 af 9 genfundet. Kun i kilden: 4 anlaeg paa Langeland (Langeland Forsynings
        ladere, EVSE DK*SPI*ELEF002/003/005/008, hver 2 x 300 kW; Electromaps har dem som
        300 kW, oprettet 12-2025/01-2026): Emmerbøllevej 24 Tranekær, Pilestræde 2 Humble,
        Bellevue 3C og Biblioteksgården 12 Rudkøbing - som vores 'Ristingevej 104' (ELEF009).
        Kun hos os: 'Nerve Smart Systems - Roskilde' (intet i ladekortet, OSM eller Electromaps;
        Nerve Smart Systems A/S, CVR 38137271, Langebjergvænget 19A, ophoerte 09-03-2026),
        'DB Kirke Hyllinge Public' (her 4 x 150 kW, DK*SPI*EDBKRHYDC1/2; Electromaps 300 kW -
        uafklaret) og 'Spodsbjergvej 234' (Electromaps: Norlys 2 x 150 kW paa nr. 234 og
        'Spodsbjerg - LEF' 1 x 150 kW; intet i ladekortet). kW: IBF Charge og SuperCharger
        Silkeborg 360 i kortet, men 400 hos Electromaps (= vores; KILDEFEJL); FDM Jyllandsringen
        300 (vi: 280; uafklaret, se refresh_retail.LADER_KENDT). Ændret samme dag: de 4 Langeland-
        anlaeg tilfoejet, Nerve Smart Systems og Spodsbjergvej slettet.
      * EDF: 1 af 1 genfundet (Langeskov: 10 x 300 + 4 x 360 kW = 14; vores 300 rettet til 360).
        Kun i kilden: Korsør, Energivej 5 (19 udtag; EDF/Clever 09-09-2026: '19 lynladepunkter';
        OSM og Electromaps 19 x 400 kW), Frederiksberg, Julius Thomsens Plads 1 (4 x 360; EDF:
        '4 lynudtag'; OSM way/1544736435 og Electromaps 400 kW), Kokkedal, Egevangen 3B (4 x 300 +
        4 x 225; EDF: '8 lynudtag') og seks sygehuse i Region Syddanmark ('RS - EDF - <by> Sygehus
        DC', 2 x 300 hver). Alle ni er tilfoejet 13-10-2026 (efterforsker + skeptiker). Sygehusene
        er offentlige: Region Syddanmarks svar til regionsraadet 26-02-2024 siger, at ladestanderne
        fra regionens udbud (35 lokationer) er 'til offentlig benyttelse' for patienter, besoegende,
        medarbejdere og offentligheden; svaret naevner ikke EDF, saa koblingen hviler paa
        roamingnavnene 'RS - EDF - ...'. OSM har Sønderborg-laderen uden adgangsbegraensning.
      * Stella: 4 af 8 genfundet. Bernstorffsgade 14 udtag (17 poster, se _roaming_udtag),
        Østbanegade 8 (var 2 hos os, rettet; OSM 6; Stellas side '14'), Landgreven 2 x 350 (Stellas side og vi:
        300; KILDEFEJL), Ballerup 4 x 300. Katrinebjergvej 58 (vores 'Stella Aarhus') har 4
        Stella-udtag paa 225 kW - under graensen; OK's kort har samtidig en OK-lokation dér
        (DK*OKO, power 280). Tobaksvejen 4, Strandvejen 235 og Torvestrædet 25 findes
        (Electromaps, opdateret 29/30-07-2026: 8, 6 og 6 x CCS), men mangler i ladekortet.
    -> raekker; RuntimeError hvis antallet er usandsynligt."""
    praefikser, (lav, hoej) = ROAMING_OPERATOERER[brand]
    out = []
    for lok in _q8truck_ladesteder(floor):
        u = _roaming_udtag(lok, praefikser, floor, ubevist_kw=ROAMING_UBEVIST_KW.get(brand, ()))
        if not u:
            continue
        a = lok['adresse']
        out.append({'brand': brand, 'name': _roaming_navn(brand, lok), 'street': _ren(a.get('street')),
                    'postnr': _dk_postnr(a.get('zipCode')), 'by': _ren(a.get('city')),
                    'lat': lok['lat'], 'lon': lok['lon'], 'kw': u[0], 'count': u[1], 'plug': u[2],
                    'lastbil': ''})
    if not lav <= len(out) <= hoej:
        raise RuntimeError(f'roaming_ladere({brand}): {len(out)} anlaeg >= {floor} kW '
                           f'(forventet {lav}-{hoej}) - behandles som en koerselsfejl')
    # En KILDEFEJL-post med '_udelad' holder en roaming-lokation ude (afgjort: ikke paa kortet, se posten); vagten
    # KILDEFEJL UBRUGT melder, naar lokationen forsvinder fra kortet, saa posten kan fjernes.
    return [r for r in _ret_kildefejl(out) if not r.pop('_udelad', None)]


def spirii():
    """Spirii-anlaeg >= 250 kW fra Q8Truck's ladekort (KUN_RAPPORT). Forventet: 10 (13-10-2026)."""
    return roaming_ladere('Spirii')


def edf():
    """EDF power solutions' anlaeg >= 250 kW fra Q8Truck's ladekort (KUN_RAPPORT). Forventet: 10."""
    return roaming_ladere('EDF')


def stella():
    """Stellas anlaeg >= 250 kW fra Q8Truck's ladekort (KUN_RAPPORT). Forventet: 4 (13-10-2026)."""
    return roaming_ladere('Stella')


NORLYS_LASTBIL_NAER_M = 150      # en roaming-lokation saa taet paa en lastbilstation i NORLYS_LASTBIL er lastbilanlaegget


def norlys_bil():
    """Norlys' bilnet (KUN_RAPPORT): Norlys' egne EVSE'er (DK*NOR) >= 250 kW i Q8Truck's ladekort. Roamingkortet
    skelner ikke bil og lastbil, saa for hver lastbilstation i NORLYS_LASTBIL (dem foelger norlys_lastbil) holdes den
    NAERMESTE roaming-lokation inden for NORLYS_LASTBIL_NAER_M ude - kun den: McDonald's Korsør og Ladepark Køge ligger
    selv under 150 m fra en lastbilstation (17-11-2026). 159 af vores 162 bilraekker genfundet inden for 150 m."""
    rows = roaming_ladere('Norlys')
    ude = set()
    for v in NORLYS_LASTBIL.values():
        naer = min(((_afst_m(r['lat'], r['lon'], v[5], v[6]), i) for i, r in enumerate(rows)), default=None)
        if naer and naer[0] < NORLYS_LASTBIL_NAER_M:
            ude.add(naer[1])
    return [r for i, r in enumerate(rows) if i not in ude]


def ewii():
    """EWII (KUN_RAPPORT): EWII's egne EVSE'er (DK*EWI) >= 250 kW i Q8Truck's ladekort; 270 kW-udtagene taelles ikke
    (ROAMING_UBEVIST_KW). 17-11-2026: alle 29 af vores rækker genfundet."""
    return roaming_ladere('EWII')


# ---- Allego (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- Allego (etape 3c, 06-10-2026: superladere >= 250 kW fra Allegos egen stationsliste;
#      genkoert og efterproevet af en skeptiker 13-10-2026)
ALLEGO_GEOJSON = 'https://www.allego.eu/wp-content/cache/1-stations.geojson'
ALLEGO_INFO = 'https://www.allego.eu/wp-admin/admin-ajax.php?action=station_info&post_id=%s&active=false'
ALLEGO_STATUS = 'https://www.allego.eu/wp-content/themes/allego/functions/ajax/station.php?station_id=%s'
ALLEGO_FORVENTET = (8, 25)        # 06-10 og 13-10-2026: 13 danske anlaeg med udtag >= 250 kW
ALLEGO_MIN_FEATURES = 5000        # 13-10-2026: 12.164 stationer i hele Europa
ALLEGO_LOFT = 600                 # validate.py: et CCS-udtag paa en bilraekke er hoejst 600 kW
_ALLEGO_IKKE_AABEN = re.compile(r'(?i)planned|planlagt|coming|construction|soon|closed')


def _allego_stik(noegle):
    """'ccs-power300' -> 'CCS', 'chademo-power50' -> 'CHAdeMO', 'type-2-power22' -> 'Type2'."""
    n = (noegle or '').lower()
    if n.startswith('ccs'):
        return 'CCS'
    if n.startswith('chademo'):
        return 'CHAdeMO'
    return 'Type2' if 'type-2' in n else n


def allego(floor=250):
    """Allegos danske ladeanlaeg med mindst ét udtag paa >= floor kW.

    Kilde: kortet paa www.allego.eu/find-us/ henter HELE stationslisten som GeoJSON
    (wp-content/cache/1-stations.geojson: id, post_id, titel, url med land, speed = staerkeste
    effekt; filen regenereres loebende - Last-Modified var 1 minut gammel 13-10-2026).
    Klikker man paa en station, henter siden adresse, postnr, by og LAND fra
    wp-admin/admin-ajax.php?action=station_info og udtagene fra
    wp-content/themes/allego/functions/ajax/station.php?station_id=<id>, som giver
    {'ccs-power300': {'power': 300, 'total': 4}, 'ccs-power150': {...}, 'type-2-power22': {...}}
    - antal udtag pr. stiktype og effekt. Summen er stationssidens 'offers N charging points'
    (Taastrup 4 x 300 + 2 x 150 + 8 x 22 = 14, Aarup 6, Maribo 8). robots.txt (13-10-2026):
    'User-agent: * / Disallow: /wp-admin/ / Allow: /wp-admin/admin-ajax.php' - laengste match
    tillader admin-ajax.php; resten af stierne er tilladte. Tjekkes ved hver koersel.

    Efterproevet 06-10 og 13-10-2026 mod superladere_dk.csv (14 Allego-raekker), 150 m:
      * 13 af 14 genfundet paa 0 m (Allegos koordinater er vores). Effekten passer paa alle 13.
        Alle 54 danske stationer blev hentet: 'speed' passer med udtagslisten paa alle 54.
      * 'Allego Frederikshavn' (Apholmenvej 3) har kun 150 kW-udtag: Allegos udtagsliste
        (ccs-power150 total 4), stationssiden ('up to 150Kw ... 4 charging points') og Allegos
        egen OCPI-post i Q8Truck's ladekort (DKALLEGO0010241/2, 150 kW). Electromaps viste
        2 x 300 + 2 x 150 i marts 2025 - laderen paa 300 kW er der ikke laengere.
      * Antal_ladere afveg paa 7: vores raekker havde talt 150 kW-udtagene med (Aarup,
        Taastrup, Noerre Alslev, Slagelse og Odense 6 -> 4, Maribo 8 -> 6, Helsingoer 4 -> 2).
        OSM bekraefter Allegos totaler (Taastrup 6 CCS, Aarup 6, Maribo 8, Noerre Alslev
        4 x 300 kW).

    FAELDER:
      * GeoJSON'en har intet landefelt. Kassen om Danmark rummer ogsaa Allego i Sverige
        (Markaryd, Ljungby, Oedeshoeg, Skene) og Tyskland (Schleswig-Busdorf); landet ('DNK')
        kommer fra station_info og er det eneste filter, der bruges.
      * station_info har latitude og longitude BYTTET OM (latitude 12.28, longitude 55.66);
        koordinaten tages fra GeoJSON'en og koeres gennem _dk_koord.
      * 'speed' i GeoJSON'en er den staerkeste effekt paa stationen; antallet SKAL laeses i
        udtagslisten, hvor 150 kW- og 22 kW-udtagene staar for sig.
      * Q8Truck's ladekort (Allego, operatoer DKALL) mangler udtag: det viser kun 2 x 300 kW
        i Taastrup, Noerre Alslev, Tilst og Taulov og 2 x 300 + 2 x 150 i Aarup, Maribo,
        Odense og Slagelse, hvor Allegos egen liste og OSM har flere. Allegos liste er valgt.
      * station_info 'status' er live-belaegning ('Available', 'Partly Occupied', 'Defect');
        kun tekster om planlagt/lukket springes over.
      * Et udtag over ALLEGO_LOFT (600 kW) kan ikke vaere en bilraekke og taelles ikke.
      * Allegos navne er adresser ('Apholmenvej 3 Frederikshavn'); vores raekker hedder
        'Allego <by>' - navnet bygges af station_info's by.
      * Et udfald paa en enkelt station giver RuntimeError - en halv liste ville blive
        meldt som lukninger.
    Forventet: 13 (06-10 og 13-10-2026)."""
    for url in (ALLEGO_GEOJSON, ALLEGO_INFO % 1, ALLEGO_STATUS % 1):
        if not _robots_tilladt(url):
            raise RuntimeError(f'allego: robots.txt forbyder nu {url} - henter ikke')
    feats = (_json(ALLEGO_GEOJSON, 120) or {}).get('features') or []
    if len(feats) < ALLEGO_MIN_FEATURES:
        raise RuntimeError(f'allego: GeoJSON har kun {len(feats)} stationer '
                           f'(forventet > {ALLEGO_MIN_FEATURES}) - kilden er i stykker')
    kandidater = []
    for f in feats:
        p = f.get('properties') or {}
        xy = (f.get('geometry') or {}).get('coordinates') or [None, None]
        lat, lon = _dk_koord(xy[1], xy[0])
        effekter = [int(s) for s in (p.get('speeds') or [p.get('speed')]) if str(s).isdigit()]
        if lat is not None and effekter and max(effekter) >= floor:
            kandidater.append((p, lat, lon))

    def hent(k):
        p, lat, lon = k
        for forsoeg in range(2):              # ét nyt forsoeg ved et forbigaaende udfald
            try:
                info = (_json(ALLEGO_INFO % p['post_id'], 60) or {}).get('station') or {}
                status = _text(ALLEGO_STATUS % p['id'], 60).strip()
                return p, lat, lon, info, (json.loads(status) if status not in ('', '0') else {})
            except Exception:
                if forsoeg:
                    raise
                time.sleep(3)
    out = []
    for p, lat, lon, info, udtag in _map(hent, kandidater, 4):
        if (info.get('country') or '').upper() != 'DNK':
            continue
        if _ALLEGO_IKKE_AABEN.search(info.get('status') or ''):
            continue
        if not isinstance(udtag, dict) or not udtag:
            raise RuntimeError(f"allego: ingen udtagsliste for {p.get('title')} ({p.get('id')}) "
                               f'- afbryder frem for at svare halvt')
        hurtige = [(v.get('power') or 0, v.get('total') or 0, _allego_stik(k))
                   for k, v in udtag.items()
                   if isinstance(v, dict) and floor <= (v.get('power') or 0) <= ALLEGO_LOFT]
        if not hurtige:
            continue
        by = _ren(info.get('city'))
        out.append({'brand': 'Allego', 'name': f'Allego {by}'.strip(),
                    'street': _ren(info.get('address')), 'postnr': _dk_postnr(info.get('postal_code')),
                    'by': by, 'lat': lat, 'lon': lon,
                    'kw': int(max(h[0] for h in hurtige)), 'count': int(sum(h[1] for h in hurtige)),
                    'plug': '+'.join(sorted({h[2] for h in hurtige}, key=lambda s: s != 'CCS')),
                    'lastbil': ''})
    if not ALLEGO_FORVENTET[0] <= len(out) <= ALLEGO_FORVENTET[1]:
        raise RuntimeError(f'allego: {len(out)} danske anlaeg >= {floor} kW (forventet ~13) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Eviny (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- Eviny (etape 3c, 06-10-2026: superladere >= 250 kW fra Evinys eget ladekort;
#      genkoert og efterproevet af en skeptiker 13-10-2026)
EVINY_URL = 'https://www.eviny.dk/api/map/chargingStations'
EVINY_FORVENTET = (6, 25)         # 06-10 og 13-10-2026: 10 danske anlaeg med udtag >= 250 kW
EVINY_MIN_STATIONER = 300         # 13-10-2026: 562 i Norge, Sverige, Tyskland og Danmark
EVINY_LOFT = 600                  # validate.py: et CCS-udtag paa en bilraekke er hoejst 600 kW
_EVINY_VALUTA = re.compile(r'\b(DKK|SEK|EUR|NOK)\b')


def _eviny_valuta(st):
    """Valutaerne i stationens takster: {'DKK'} for danske, {'SEK'} svenske, {'EUR'} tyske.
    Norske takster skrives 'kr 5,89/kWh' uden valutakode; de ligger alle nord for Danmark."""
    v = set()
    for stik in (st.get('connectionsTypes') or {}).values():
        for u in stik or []:
            v.update(_EVINY_VALUTA.findall(str(u.get('tariffDefinition') or '')))
    return v


def eviny(floor=250):
    """Evinys danske ladeanlaeg med mindst ét udtag paa >= floor kW.

    Kilde: kortet 'Vores ladestationer' paa www.eviny.dk henter alle Evinys stationer fra
    /api/map/chargingStations (Next.js-API, ingen noegle): navn, adresse, koordinat og pr.
    udtag id ('HBC3-A'), stiktype, 'effect' (kW), status og takst. Planlagte anlaeg ligger i en
    separat liste ('plannedChargingStations', tom 13-10-2026) og kommer ikke med.
    robots.txt (13-10-2026): 'User-agent: *' uden Disallow. Tjekkes ved hver koersel.

    Efterproevet 06-10 og 13-10-2026 mod superladere_dk.csv (10 Eviny-raekker), 150 m:
      * Alle 10 genfundet paa 0 m. Navnene er Evinys egne.
      * Antal_ladere afveg paa 3, fordi vores raekker havde talt 200 kW-laderne med: Holbaek
        Centrum og Havn 12 -> 8 (GAS1-4 400 kW, GAS5-6 200 kW), Herlev Bymidte Center 8 -> 4
        (HBC1+3 360 kW, HBC2+4 200 kW), Ravnsoevej 8 -> 4 (RAV1-2 360, RAV3-4 200). Evinys egne
        EVSE'er i Q8Truck's ladekort (DK*EVI) har samme deling (de svage som 225 kW).
      * Effekten passer paa alle 10 (Drejebaenken 16 x 400 + 12 x 500 = 28).

    FAELDER:
      * Listen har intet land, og kassen om Danmark rummer ogsaa Eviny i Skaane og Halland
        og i Harrislee og Kappeln (Tyskland). Landet afgoeres af taksten: danske stationer
        staar i 'DKK', svenske i 'SEK', tyske i 'EUR' (alle 32 DKK-stationer ligger i Danmark).
        En station i kassen uden genkendelig valuta, men med udtag >= floor kW, giver
        RuntimeError - den skal vurderes.
      * Status (AVAILABLE/OCCUPIED/FAULTED/UNAVAILABLE) er live-status og bruges ikke.
      * Kun CCS har udtag over 150 kW; CHAdeMO og AC taelles aldrig med (Frihedens FRI1-A og
        FRI2-A er CHAdeMO 50 kW paa samme lader som CCS-udtagene FRI1-B/FRI2-B).
      * Q8Truck's ladekort viser Kronen som 330 og Drejebaenkens 500 kW-udtag som 450;
        Evinys egne tal er valgt.
      * Et udtag over EVINY_LOFT (600 kW) kan ikke vaere en bilraekke og taelles ikke.
      * Eviny-anlaeg ses ogsaa i Clevers app (roaming siden 05-02-2026), men Clevers feed
        har ikke Evinys udtag; 'Veri Centret' (Clever) og 'VERI Center' (Eviny) er to anlaeg.
    Forventet: 10 (06-10 og 13-10-2026)."""
    if not _robots_tilladt(EVINY_URL):
        raise RuntimeError(f'eviny: robots.txt forbyder nu {EVINY_URL} - henter ikke')
    stationer = (_json(EVINY_URL, 90) or {}).get('chargingStations') or []
    if len(stationer) < EVINY_MIN_STATIONER:
        raise RuntimeError(f'eviny: kun {len(stationer)} stationer i svaret '
                           f'(forventet > {EVINY_MIN_STATIONER}) - kilden er i stykker')
    out, uvis = [], []
    for st in stationer:
        loc = st.get('location') or {}
        lat, lon = _dk_koord(loc.get('lat'), loc.get('lng'))
        if lat is None:
            continue
        hurtige = {}
        for stik, udtag in (st.get('connectionsTypes') or {}).items():
            for u in udtag or []:
                if floor <= (u.get('effect') or 0) <= EVINY_LOFT:
                    hurtige.setdefault('CCS' if 'CCS' in stik.upper() else stik, []).append(u['effect'])
        if not hurtige:
            continue
        valuta = _eviny_valuta(st)
        if valuta & {'SEK', 'EUR', 'NOK'} and 'DKK' not in valuta:
            continue                          # Sverige / Tyskland
        if 'DKK' not in valuta:
            uvis.append(st.get('name'))
            continue
        effekter = [e for v in hurtige.values() for e in v]
        out.append({'brand': 'Eviny', 'name': _ren(st.get('name')), 'street': _ren(st.get('address')),
                    'postnr': '', 'by': '', 'lat': lat, 'lon': lon,
                    'kw': int(max(effekter)), 'count': len(effekter),
                    'plug': '+'.join(sorted(hurtige, key=lambda s: s != 'CCS')), 'lastbil': ''})
    if uvis:
        raise RuntimeError(f'eviny: {len(uvis)} station(er) i Danmark-kassen uden kendt valuta '
                           f'(fx {uvis[0]!r}) - land kan ikke afgoeres')
    if not EVINY_FORVENTET[0] <= len(out) <= EVINY_FORVENTET[1]:
        raise RuntimeError(f'eviny: {len(out)} danske anlaeg >= {floor} kW (forventet ~10) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Fastned (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- Fastned (etape 3c, 06-10-2026: superladere >= 250 kW fra Fastneds egen stationsliste;
#      genkoert og rettet af en skeptiker 13-10-2026: Fastneds 'total' er et levende tal)
FASTNED_LISTE = 'https://www.fastnedcharging.com/en/locations'
FASTNED_STATION = 'https://www.fastnedcharging.com/api/v1/automatedstation/%s/en'
FASTNED_FORVENTET = (5, 20)       # 06-10 og 13-10-2026: 7 danske stationer
FASTNED_MIN_STATIONER = 300       # 13-10-2026: 451 i hele Europa
FASTNED_LOFT = 600                # validate.py: et CCS-udtag paa en bilraekke er hoejst 600 kW
# Installeret antal CCS-udtag, hvor Fastneds 'total' svinger. Noegle: Fastneds stations-id.
# Antallet bliver max(Fastneds tal, dette), saa en udvidelse stadig meldes, men et udtag
# ude af drift ikke giver 'LADER AENDRET' hver uge.
FASTNED_INSTALLERET = {
    # Gudenaa Oest og Vest: 'seks 400 kW-ladere og 12 ladepladser' (Oest) og 'Gudenaa Vest vil
    # ligeledes have seks 400 kW-ladere og tolv ladepladser' (Fastneds pressemeddelelse
    # 20-01-2026). Fastneds egne EVSE'er i Q8Truck's ladekort: 12 paa hver (DKFASE45029xx og
    # DKFASE45030xx, 13-10-2026). Fastneds 'total' var 4/8 den 06-10 og 12/6 den 13-10-2026.
    '019bbd0f-929b-767d-a872-0f0d14bca45e': 12,     # Gudenaa Oest
    '019bc15d-065f-752a-9c5a-dc9105015d00': 12,     # Gudenaa Vest
}


def fastned(floor=250):
    """Fastneds danske stationer med CCS-udtag paa >= floor kW.

    Kilde: www.fastnedcharging.com/en/locations. Kortet har HELE stationslisten i
    attributten data-locations (id, status OPEN/CLOSED, koordinat); pr. station henter
    siden /api/v1/automatedstation/<id>/en med navn, adresse, by, land ('DNK') og
    connectors [{'name': 'CCS', 'power': 400, 'total': 16}, {'name': 'CHADEMO', ...}].
    robots.txt (13-10-2026): 'User-agent: * / Allow: /'. Tjekkes ved hver koersel.

    Efterproevet 06-10 og 13-10-2026 mod superladere_dk.csv (7 Fastned-raekker), 150 m:
      * Alle 7 genfundet paa 0 m; navne, effekt (400 kW) og stik passer.
      * Antal: 'total' (= stationssidens 'Number of charging spots') er IKKE det installerede
        antal. Gudenaa Oest/Vest stod med 4/8 den 06-10 og 12/6 den 13-10-2026, mens Fastneds
        pressemeddelelse 20-01-2026 siger 12 pladser paa hver og Fastneds egne EVSE'er i
        Q8Truck's ladekort er 12 paa hver. Vores 12/12 er rigtige; se FASTNED_INSTALLERET.

    FAELDER:
      * Siden svarer ind imellem med data-locations="[]" (server-renderingen fik ingen liste: 2 af
        3 kald 13-10-2026 kl. 11.35, det tredje havde hele listen; Cloudflare 'DYNAMIC', ingen
        cache). Derfor op til tre forsoeg med cache-buster og 15 s pause, foer vagten doemmer.
      * Kassen om Danmark rummer ogsaa Fastned Jalm og Jalmer Moor (Tyskland, ved A7 syd for
        Flensborg). Landet kommer fra stationsdetaljen ('DNK') og er det eneste filter.
      * status 'CLOSED' springes over (13-10-2026: 6 lukkede i NL/GB - ingen planlagte); en
        lukket dansk station meldes saa som mulig lukning, hvilket er rigtigt.
      * 'total' svinger (se ovenfor): antallet er max(total, FASTNED_INSTALLERET[id]). En ny
        station, der aabner trinvis, kan derfor komme ind med for faa udtag - tjek NY-linjen.
      * CHAdeMO (50-60 kW) har sit eget 'total' og taelles ikke med. I roaming-data har
        Fastneds standere ét EVSE med baade CCS og CHAdeMO.
      * Et udtag over FASTNED_LOFT (600 kW) kan ikke vaere en bilraekke og taelles ikke.
      * Fastneds 'address' mangler husnummer for Langeskov ('Hvedetoften'); 'city' er
        'Randers' for Gudenaa (DAR: 8940 Randers SV) - postnr/by tages fra koordinaten.
      * Et udfald paa en station giver RuntimeError - en halv liste ville blive lukninger.
    Forventet: 7 (06-10 og 13-10-2026)."""
    for url in (FASTNED_LISTE, FASTNED_STATION % 'x'):
        if not _robots_tilladt(url):
            raise RuntimeError(f'fastned: robots.txt forbyder nu {url} - henter ikke')
    liste = []
    for forsoeg in range(3):                  # siden svarer ind imellem med en tom liste (FAELDER)
        h = _text(FASTNED_LISTE + (f'?_={int(time.time())}' if forsoeg else ''), 90)
        m = re.search(r'data-locations="([^"]*)"', h)
        if not m:
            raise RuntimeError('fastned: data-locations findes ikke paa /en/locations - siden er lavet om')
        liste = json.loads(_html.unescape(m.group(1)))
        if len(liste) >= FASTNED_MIN_STATIONER:
            break
        if forsoeg < 2:
            time.sleep(15)
    if len(liste) < FASTNED_MIN_STATIONER:
        raise RuntimeError(f'fastned: kun {len(liste)} stationer i listen '
                           f'(forventet > {FASTNED_MIN_STATIONER}) - kilden er i stykker')
    kandidater = []
    for x in liste:
        c = x.get('coordinates') or {}
        lat, lon = _dk_koord(c.get('latitude'), c.get('longitude'))
        if lat is not None and (x.get('status') or '').upper() == 'OPEN' and x.get('id'):
            kandidater.append((x['id'], lat, lon))

    def hent(k):
        for forsoeg in range(2):
            try:
                return k, _json(FASTNED_STATION % k[0], 60)
            except Exception:
                if forsoeg:
                    raise
                time.sleep(3)
    out = []
    for (sid, lat, lon), d in _map(hent, kandidater, 4):
        if (d or {}).get('country') != 'DNK' or (d.get('status') or '').upper() != 'OPEN':
            continue
        ccs = [c for c in d.get('connectors') or []
               if (c.get('name') or '').upper() == 'CCS' and floor <= (c.get('power') or 0) <= FASTNED_LOFT]
        if not ccs:
            continue
        antal = max(int(sum(c.get('total') or 0 for c in ccs)), FASTNED_INSTALLERET.get(sid, 0))
        out.append({'brand': 'Fastned', 'name': _ren(d.get('name')), 'street': _ren(d.get('address')),
                    'postnr': '', 'by': _ren(d.get('city')), 'lat': lat, 'lon': lon,
                    'kw': int(max(c['power'] for c in ccs)), 'count': antal, 'plug': 'CCS', 'lastbil': ''})
    if not FASTNED_FORVENTET[0] <= len(out) <= FASTNED_FORVENTET[1]:
        raise RuntimeError(f'fastned: {len(out)} danske stationer >= {floor} kW (forventet ~7) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- PowerGo (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; kun rapport: antallet er et loft)
# ---- PowerGo (etape 3c, 06-10-2026: superladere >= 250 kW fra PowerGos egen lokationsside;
#      genkoert og rettet af en skeptiker 13-10-2026)
POWERGO_URL = 'https://www.powergo.dk/lokationer-og-priser/'
POWERGO_ROD = 'https://www.powergo.dk'
POWERGO_FORVENTET = (1, 15)       # 06-10 og 13-10-2026: 3 danske lokationer med udtag >= 250 kW
POWERGO_MIN_MARKOERER = 200       # 13-10-2026: 472 markoerer (DK, NL, BE, DE, ES)
POWERGO_LOFT = 600                # validate.py: et CCS-udtag paa en bilraekke er hoejst 600 kW
_PG_DC = ('CCS', 'CHAdeMO', 'CHADEMO')
# PowerGos kendte fejltal: {lokationsside: (PowerGos tal, rigtigt antal CCS-udtag)}. Rettes kun,
# naar PowerGo stadig skriver netop fejltallet; et nyt tal kommer igennem og bliver meldt.
POWERGO_ANTALFEJL = {
    # Lillebaelt Syd: PowerGo skriver 'CCS Ladepunkter: 21'. Vejdirektoratet: 'i alt 30
    # ladepladser' paa Lillebaelt Syd, delt mellem E.ON og PowerGo (udbud marts 2024,
    # fredericiaavisen.dk 22-03-2024); E.ON har 16 (16 CCS-EVSE'er DK*EFC i Q8Truck's ladekort,
    # vores E.ON-raekke 'Lillebælt Syd' 16) - altsaa 14 til PowerGo. OSM way/1208415477
    # (brand=PowerGo): capacity 14. 21 = 7 ladere x 3 stik (2 CCS + CHAdeMO), saa PowerGo
    # taeller CHAdeMO med under 'CCS'.
    '/lokationer/lillebaelt-syd-powergo/': (21, 14),
}


def _powergo_markoerer(h):
    """Kortmarkoererne paa /lokationer-og-priser/ -> [(lat, lon, titel, href, [(stik, antal, kw, pris)])]."""
    out = []
    for b in h.split('<div class="marker" ')[1:]:
        la = re.search(r'data-lat="([^"]+)"', b)
        lo = re.search(r'data-lng="([^"]+)"', b)
        ti = re.search(r'loop-map__title">\s*<p>(.*?)</p>', b, re.S)
        hr = re.search(r'href="(/lokationer/[^"]+)"', b)
        typer = []
        for ul in re.findall(r'<ul>(.*?)</ul>', b, re.S):
            st = re.search(r'<strong>(.*?)</strong>', ul)
            n = re.search(r'Ladepunkter:</label>\s*<span>\s*(\d+)', ul)
            kw = re.search(r'Opladningshastighed:</label>\s*<span>\s*(\d+)', ul)
            pr = re.search(r'Priser:</label>\s*<span>([^<]*)</span>', ul)
            typer.append((_ren(st.group(1)) if st else '', int(n.group(1)) if n else 0,
                          int(kw.group(1)) if kw else 0, _ren(pr.group(1)) if pr else ''))
        if la and lo and ti:
            out.append((_f(la.group(1)), _f(lo.group(1)), _ren(ti.group(1)),
                        hr.group(1) if hr else '', typer))
    return out


def powergo(floor=250):
    """PowerGos danske ladelokationer med DC-udtag paa >= floor kW.

    Kilde: www.powergo.dk/lokationer-og-priser/ (WordPress). Kortet har ALLE PowerGo-
    lokationer server-renderet som <div class="marker" data-lat data-lng>, med titel og pr.
    stiktype 'Ladepunkter', 'Opladningshastighed' (kW) og pris. Adressen staar kun paa
    lokationssiden (/lokationer/<slug>/, 'Paa kortet <vej nr> <by> (lat, lon)'), som hentes
    for de faa lokationer, der er hurtige nok. robots.txt (13-10-2026): Yoast-blokken
    'User-agent: * / Disallow:' (intet forbudt). Tjekkes ved hver koersel, ogsaa pr. side.

    Efterproevet 06-10 og 13-10-2026 mod superladere_dk.csv (1 PowerGo-raekke), 150 m:
      * 'PowerGo Noerre Aaby, Fynske Motorvej' genfundet paa 34 m ('Lillebælt Syd
        (PowerGo)', Fynske Motorvej 571). PowerGo skriver 21 x 400 kW CCS; det rigtige antal
        CCS-udtag er 14 (se POWERGO_ANTALFEJL). PowerGo viser kun CCS: vores 'CCS+CHAdeMO'
        er forkert (CHAdeMO naar aldrig 250 kW) og rettes til 'CCS'.
      * To lokationer manglede hos os: 'Torvet (PowerGo)', Torvet 1, 6830 Noerre Nebel
        (2 x 400 kW CCS; OSM way/1392530201 brand=PowerGo, name 'Torvet (PowerGo)', 2 x 300 kW)
        og 'Blåvand Centrum DC (PowerGo)', Blåvandvej 29A, 6857 Blåvand (2 x 300 kW CCS; OSM
        way/1381718772 brand=Spirii, 2 x 280 kW - maerket paa standeren boer tjekkes).
      * 'Vejdirektoratet - Haderup (PowerGo)' (8 x 240 kW) og 'Favrholm Station' (6 x 200 kW)
        er under graensen. PowerGo findes ikke i Q8Truck's ladekort.

    FAELDER:
      * Siden har ogsaa PowerGos lokationer i Holland, Belgien, Tyskland og Spanien. Kun
        markoerer i Danmark-kassen OG med pris i 'kr' er danske (de udenlandske har euro). En
        markoer i kassen uden 'kr'-pris, men med hurtige udtag, giver RuntimeError.
      * 'Ladepunkter' kan taelle CHAdeMO-stikkene med under 'CCS' (Lillebaelt Syd: 21 for 14
        CCS-udtag). Et nyt anlaeg med et antal, der ikke er deleligt med 2, boer tjekkes.
      * Titlen er '<sted> (PowerGo)' og siger intet om byen; navnet bygges som
        'PowerGo <by>, <vej>' ud fra lokationssidens adresse, som vores raekke.
      * Én stiktype har ét tal for effekt og ét for antal; en lokation med baade 150 og
        400 kW CCS kan ikke skilles ad paa siden. Antallet er derfor et loft.
      * Et udtag over POWERGO_LOFT (600 kW) kan ikke vaere en bilraekke og taelles ikke.
      * Et udfald paa en lokationsside giver RuntimeError.
    KUN_RAPPORT (refresh_retail, fra 13-10-2026): 'Ladepunkter' er et loft, ikke et bevis (se
    FAELDER), saa et nyt anlaeg meldes og tilfoejes i haanden efter PowerGos lokationsside.
    Forventet: 3 (06-10 og 13-10-2026)."""
    if not _robots_tilladt(POWERGO_URL):
        raise RuntimeError(f'powergo: robots.txt forbyder nu {POWERGO_URL} - henter ikke')
    mark = _powergo_markoerer(_text(POWERGO_URL, 90))
    if len(mark) < POWERGO_MIN_MARKOERER:
        raise RuntimeError(f'powergo: kun {len(mark)} markoerer paa siden '
                           f'(forventet > {POWERGO_MIN_MARKOERER}) - siden er lavet om')
    hurtige, uvis = [], []
    for lat, lon, titel, href, typer in mark:
        lat, lon = _dk_koord(lat, lon)
        if lat is None:
            continue
        dc = [(st, n, kw) for st, n, kw, _ in typer
              if st.upper() in _PG_DC and floor <= kw <= POWERGO_LOFT and n > 0]
        if not dc:
            continue
        if not any(re.search(r'\bkr\b', pr, re.I) for *_, pr in typer):
            if any('€' in pr or 'EUR' in pr.upper() for *_, pr in typer):
                continue
            uvis.append(titel)
            continue
        if not href or not _robots_tilladt(POWERGO_ROD + href):
            raise RuntimeError(f'powergo: ingen tilladt lokationsside for {titel!r}')
        hurtige.append((lat, lon, titel, href, dc))
    if uvis:
        raise RuntimeError(f'powergo: {len(uvis)} hurtig(e) lokation(er) i Danmark-kassen uden '
                           f'kr-pris (fx {uvis[0]!r}) - land kan ikke afgoeres')

    def side(k):
        t = _ren(re.sub(r'<[^>]+>', ' ', _text(POWERGO_ROD + k[3], 60)))
        m = re.search(r'På kortet\s+(.+?)\s+\(\s*-?\d+\.\d+', t)
        if not m:
            raise RuntimeError(f'powergo: ingen adresse paa {k[3]} - siden er lavet om')
        return k, m.group(1)
    out = []
    for (lat, lon, titel, href, dc), adr in _map(side, hurtige, 4):
        m = re.match(r'^(.*?\d+\s*[A-Za-zÆØÅæøå]?)\s+(\D.*)$', adr)
        gade, by = (m.group(1), m.group(2)) if m else (adr, '')
        vej = re.sub(r'\s*\d.*$', '', gade).strip() or titel
        stik = sorted({'CHAdeMO' if s.upper() == 'CHADEMO' else 'CCS' for s, _, _ in dc},
                      key=lambda s: s != 'CCS')
        antal = int(sum(n for _, n, _ in dc))
        fejl = POWERGO_ANTALFEJL.get(href)
        if fejl and antal == fejl[0]:
            antal = fejl[1]
        out.append({'brand': 'PowerGo', 'name': f'PowerGo {by}, {vej}' if by else f'PowerGo {vej}',
                    'street': gade, 'postnr': '', 'by': by, 'lat': lat, 'lon': lon,
                    'kw': int(max(kw for _, _, kw in dc)), 'count': antal,
                    'plug': '+'.join(stik), 'lastbil': ''})
    if not POWERGO_FORVENTET[0] <= len(out) <= POWERGO_FORVENTET[1]:
        raise RuntimeError(f'powergo: {len(out)} danske lokationer >= {floor} kW (forventet ~3) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- AmpGo (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og godkendt uaendret af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- AmpGo (etape 3c, 06-10-2026: superladere >= 250 kW fra AmpGos egen hjemmeside)
AMPGO_URL = 'https://ampgo.dk/wp-json/ampgo/v1/monta-public-sites'
AMPGO_FORVENTET = (1, 10)         # 06-10-2026: 1 lokation med DC-udtag >= 250 kW
AMPGO_MIN_SITES = 10              # 06-10-2026: 41 offentlige lokationer (mest AC)
AMPGO_MAX_ALDER = 21              # dage: en liste, der ikke er genereret i tre uger, er ikke levende
AMPGO_LOFT = 600                  # validate.py: et CCS-udtag paa en bilraekke er hoejst 600 kW


def ampgo(floor=250):
    """AmpGos offentlige ladelokationer med DC-udtag paa >= floor kW.

    Kilde: kortet paa ampgo.dk (forsiden og /dc-hurtigladning/) henter AmpGos egne
    offentlige lokationer fra /wp-json/ampgo/v1/monta-public-sites. AmpGo genererer listen
    selv fra Monta ('Monta Partner API /charge-points grouped by siteId (public &&
    showOnMap)', felt 'source') og opdaterer den dagligt ('generatedAt'). Pr. lokation:
    adresse, postnr, by, land, koordinat og hvert ladepunkt med 'maxKW' og 'type' (ac/dc).
    robots.txt (06-10-2026): kun WooCommerce-stier og /wp-admin/ er forbudt.
    Tjekkes ved hver koersel.

    Efterproevet 06-10-2026 mod superladere_dk.csv: 'AmpGo - Monta - Skagensvej 23'
    genfundet paa 18 m med 4 x 300 kW DC - effekt og antal passer. Ingen andre AmpGo-
    lokationer naar 250 kW (de oevrige 40 er AC 22 kW). OSM way/1305151089 siger det samme.

    FAELDER:
      * Monta's egen kortside (maps.monta.app) kraever et gaeste-login (POST
        /api/v1/auth/guest) foer den viser noget, og maa derfor ikke bruges. AmpGos side er
        AmpGos egen offentlige liste.
      * 'generatedAt' er listens alder. Er den over AMPGO_MAX_ALDER dage gammel, er AmpGos
        cache gaaet i staa: RuntimeError i stedet for at melde lukninger.
      * Navnet folger vores raekke ('AmpGo - Monta - <adresse>'), som OSM og Monta skriver det.
      * Et udtag over AMPGO_LOFT (600 kW) kan ikke vaere en bilraekke og taelles ikke.
    Genkoert 13-10-2026 af en skeptiker: 1/1 (19 m), 4 x 300 kW = vores raekke; feedet
    generatedAt 2026-10-12T20:00Z, 41 lokationer.
    Forventet: 1 (06-10-2026)."""
    import datetime as _dt
    if not _robots_tilladt(AMPGO_URL):
        raise RuntimeError(f'ampgo: robots.txt forbyder nu {AMPGO_URL} - henter ikke')
    d = _json(AMPGO_URL, 60) or {}
    sites = d.get('items') or []
    if len(sites) < AMPGO_MIN_SITES:
        raise RuntimeError(f'ampgo: kun {len(sites)} lokationer (forventet > {AMPGO_MIN_SITES}) '
                           f'- kilden er i stykker')
    try:
        alder = (_dt.datetime.now(_dt.timezone.utc)
                 - _dt.datetime.fromisoformat((d.get('generatedAt') or '').replace('Z', '+00:00'))).days
    except ValueError:
        raise RuntimeError(f"ampgo: generatedAt {d.get('generatedAt')!r} kan ikke laeses")
    if alder > AMPGO_MAX_ALDER:
        raise RuntimeError(f'ampgo: listen er {alder} dage gammel - AmpGos cache staar stille')
    out = []
    for s in sites:
        a = s.get('address') or {}
        if (a.get('country') or 'Denmark').strip().lower() not in ('denmark', 'danmark', 'dk'):
            continue
        dc = [c for c in s.get('chargepoints') or []
              if (c.get('type') or '').lower() == 'dc'
              and floor <= (c.get('maxKW') or c.get('maxKw') or 0) <= AMPGO_LOFT]
        if not dc:
            continue
        lat, lon = _dk_koord(s.get('lat'), s.get('lng'))
        if lat is None:
            continue
        gade = _ren(a.get('address1'))
        out.append({'brand': 'AmpGo', 'name': f'AmpGo - Monta - {gade}', 'street': gade,
                    'postnr': _dk_postnr(a.get('zip')), 'by': _ren(a.get('city')), 'lat': lat, 'lon': lon,
                    'kw': int(max(c.get('maxKW') or c.get('maxKw') for c in dc)), 'count': len(dc),
                    'plug': 'CCS', 'lastbil': ''})
    if not AMPGO_FORVENTET[0] <= len(out) <= AMPGO_FORVENTET[1]:
        raise RuntimeError(f'ampgo: {len(out)} lokationer >= {floor} kW (forventet 1) - '
                           f'behandles som en koerselsfejl, ikke som lukninger/aabninger')
    return out


# ---- Uno-X (ladere) (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; godkendt til automatisk tilfoejelse)
# ---- Uno-X ladere (etape 3c, 06-10-2026; genkoert og rettet af skeptiker 13-10-2026)
# Til retail_sources.py EFTER Uno-X-blokken (etape 3): bruger UNOX_URL og _unox_gade derfra, og
# _robots_tilladt, _text, _flight, _balanced, _ren, _dk_koord, _dk_postnr og _afst_m.
#
# Uno-X' stationsliste har ladelokationerne og antal udtag (chargePointPlugs), men INGEN effekt. Effekten
# staar kun i kaedens egne nyheder og pressemeddelelser (for to anlaeg: OSM hhv. fagbladet LTL, der
# citerer Uno-X), saa den holdes her pr. stationsnummer med belaeg.
# Vaerdi: (kW, antal udtag eller None = kildens chargePointPlugs, lastbil, belaeg). kW under 250 = kendt
# og bevidst udeladt (lagets graense). For BILANLAEG er et tal i 2. felt et MINIMUM: viser listen flere
# udtag, bruges listens (Fredericia: nyheden siger 12, listen stadig 6). For truckanlaeg er tallet
# altid tabellens, for listens truckposter siger altid 1/1.
# Belaeg 'vores raekke' = effekten stod i superladere_dk.csv foer 06-10-2026. ADVARSEL: juli-importen
# gav ogsaa Viborg Arnbjerg C 300 kW, selv om Uno-X' egen nyhed siger 400 kW, saa 'vores raekke' er
# IKKE et opslag - kun 'strider ikke mod noget Uno-X skriver' ('Lynladning med op til 300 kW ... paa
# udvalgte lokationer op til 400 kW', unoxmobility.dk/privat/produkter/opladning). Ret posten, naar en
# nyhed eller et andet belaeg dukker op.
UNOX_LADER = {
    # --- bil, Sjaelland og Oeerne
    698: (300, None, '', 'vores raekke'),                                   # København SV Ellebjergvej
    3008: (300, None, '', 'vores raekke'),                                  # Brøndby (El)
    2472: (300, None, '', 'nyhed 20-08-2026: tre lynladestandere, seks udtag, op til 300 kW'),   # Rødovre Roskildevej
    1005: (300, None, '', 'nyhed 22-06-2026: to standere, fire udtag med 300 kW'),        # Kastrup
    799: (300, None, '', 'vores raekke'),                                   # Buddinge
    # Søborg Gladsaxevej: OSM node/11151319561 (2023) siger 4 x CCS 150 kW - formentlig den delte effekt
    # (Uno-X' 300 kW-ladere deler 150/150 med to biler, FDM 27-04-2022); listen har 4 standere/8 udtag.
    1023: (300, None, '', 'vores raekke; OSM (2023) 4 x CCS 150 kW - efterproev'),        # Søborg Gladsaxevej
    3003: (300, None, '', 'vores raekke'),                                  # Buddingevej (El)
    1926: (300, None, '', 'nyhed 24-02-2026: to standere, fire udtag, op til 300 kW'),    # Kokkedal
    1966: (300, None, '', 'vores raekke'),                                  # Store Lyngby
    2431: (300, None, '', 'vores raekke; OSM way/1390549837: 6 x CCS 300 kW'),            # Hillerød Milnersvej
    1817: (300, None, '', 'vores raekke; OSM node/10890093623: 2 x CCS 300 kW'),          # Veksø
    742: (300, None, '', 'vores raekke'),                                   # Roskilde
    1948: (300, None, '', 'vores raekke; OSM way/1192510451: 4 x CCS 300 kW'),            # Kvanløse
    567: (300, None, '', 'nyhed 15-09-2026: 1 lynlader med 300 kW, 2 ladeudtag'),         # Fårevejle
    1975: (300, None, '', 'nyhed 12-12-2025: to standere, op til 300 kW'),                # Nørre Asmindrup
    1959: (300, None, '', 'nyhed 03-02-2026: 4 x 300 kW lynladere'),                      # Næstved
    1946: (300, None, '', 'nyhed 02-06-2026: to lynladestandere, fire udtag, op til 300 kW'),  # Nykøbing F. Nordensvej 1
    1136: (300, None, '', 'nyhed 29-04-2026: lynlader med op til 300 kW'),                # Nakskov Løjtoftevej
    781: (300, None, '', 'vores raekke'),                                   # Svendborg, Odensevej
    3009: (300, 4, '', 'nyhed 06-01-2025: 4 udtag paa Vestergade 100A; roaming 4 x 300 kW (finderen: pladsholder 1/2)'),  # Svendborg (El)
    1940: (300, None, '', 'vores raekke; FDM 27-04-2022: 300 kW-ladere; OSM way/1358180979: 300 kW'),  # Nyborg, Storebæltsvej
    # --- bil, Jylland
    1939: (300, None, '', 'nyhed 26-03-2026: tre 300 kW lynladere, 6 ladeudtag'),         # Kolding, Albuen
    1802: (300, None, '', 'OSM way/1383902120 (operator Uno-X): 4 x CCS 300 kW, 3 m fra pinnen'),  # Vejen Vestermarksvej
    3011: (300, None, '', 'vores raekke'),                                  # Haderslev (El)
    1961: (300, None, '', 'vores raekke; OSM way/1378570805: 8 x CCS 300 kW'),            # Kliplev
    2470: (300, None, '', 'vores raekke; OSM way/1311396616: 6 x CCS 300 kW'),            # Rødekro
    # Fredericia: nyheden 24-06-2026 'fra 3 til 6 lynladestandere - i alt 12 ladeudtag med op til 400 kW'
    # og OSM way/1288913164 (12 x CCS 400 kW) er enige; listen siger stadig 3 standere/6 udtag.
    1943: (400, 12, '', 'nyhed 24-06-2026: 6 standere, 12 udtag, op til 400 kW; OSM 12 x CCS 400 kW'),  # Fredericia
    # Vejle Syd: OSM way/1178560810 (start 2023-05-30) siger 4 x CCS 150 kW, capacity 12 - som Søborg
    # formentlig den delte effekt; listen har 3 standere/6 udtag.
    1958: (300, 12, '', 'nyhed 07-04-2025: fra 6 til 12 udtag (3 nye 300 kW-ladere); roaming 12 x 300; OSM capacity 12'),  # Vejle Syd
    3015: (400, None, '', 'nyhed 22-12-2025: 16 udtag med op til 400 kW'),                # Exxit 59 Vejle (El)
    1963: (300, None, '', 'vores raekke; OSM way/1187901562: 4 x CCS 300 kW'),            # Pårup
    415: (300, None, '', 'nyhed 29-05-2026: ny 300 kW lynlader'),                         # Vildbjerg
    1942: (300, None, '', 'vores raekke; OSM way/1319939118: CCS 300 kW'),                # Holstebro, Lægårdvej
    3000: (300, None, '', 'OSM way/1490339943 (REMA 1000 Tilst): 2 x CCS 300 kW; roaming 2 x 300'),  # Tilst (El), se UNOX_LADER_PIN
    1932: (300, None, '', 'vores raekke; OSM way/1458189212: 4 x CCS 300 kW'),            # Lystrup
    1941: (400, None, '', 'nyhed 01-12-2025: tre splinternye 400kW lynladere; OSM 400 kW'),  # Viborg Arnbjerg C
    2068: (300, None, '', 'vores raekke; OSM way/1432449298: CCS 300 kW'),                # Sdr. Borup
    3010: (300, 4, '', 'NordsøPosten 23-01-2025: to standere, fire stik; roaming 4 x 300 (finderen: pladsholder 1/2)'),  # Hjørring (El)
    3017: (150, None, '', 'nyhed 03-09-2026: 3 ladestandere paa 150 kW, 6 udtag - under 250 kW'),  # Oust (El)
    # Purhus: finderen 4 standere/8 udtag og 8 x 300 kW DK*UNO i Q8Truck's roamingkort (13-10-2026); aabnede
    # med 2 standere/4 udtag og 'op til 300 kW' (iNPUT 07-02-2023); OSM way/1188093201 300 kW. Clevers
    # 'Lynladestation Purhus' (12 udtag) 18 m vaek er et andet anlaeg (to OSM-polygoner, egne EVSE-serier).
    7: (300, None, '', 'finderen 4/8 + roaming 8 x 300 kW 13-10-2026; iNPUT 07-02-2023: op til 300 kW'),  # Purhus
    # --- lastbil (truckstationer med 'Truckladning'); kildens tal for truckposter er ikke udtag
    9545: (400, 2, 'ja', "Uno-X' egne fotos fra Nyborg: skiltet 'Truck Ladning 400 kW', to kabler; roaming 2 x 400; 'Truck Nyborg EL': 1 lader, 2 udtag"),
    9574: (300, 4, 'ja', "vores raekke 'Uno-X EV Truck Horsens' = OSM way/1352491956: 4 x CCS 300 kW, hgv=designated"),
    # Vejen: Uno-X' truckstation (pressemeddelelse 10-03-2024) har én lader med to kabler; roamingenheden 'Uno-X
    # Truck Vejen' 2 x 400 kW staar paa finderens pin, OSM way/1383902122 'Uno-X Truck' capacity 2 (13-10-2026).
    978: (400, 2, 'ja', 'roaming 2 x 400 kW paa finderens pin; OSM capacity 2; pressefoto: Truck Ladning 400 kW'),  # Uno-X Truck Vejen 1
    9568: (400, 2, 'ja', 'nyhed 25-08-2026: én lader med to ladeudtag, op til 400 kW'),   # Uno-X Truck Køge
    158: (400, 4, 'ja', 'nyhed 25-08-2025: to 400 kW ladere med i alt fire ladeudtag'),   # Uno-X Truck Padborg 1
    # Nørresundby: OSM node/13988233570 ('Uno-X Truck') siger 4 x CCS 400 kW; Uno-X' egen nyhed 3 udtag.
    9526: (400, 3, 'ja', 'nyhed 02-04-2025: to 400kW ladestandere og tre ladeudtag'),    # Uno-X Truck Nørresundby
    9535: (400, 2, 'ja', 'LTL (citerer Uno-X Truck): én 400 kW lynlader med to udtag, Merkurvej 23'),  # Uno-X Truck Kolding 2
}
UNOX_LADER_MIN_KW = 250
# Hvor finderens pin ikke staar ved laderne: stationsnummer -> (lat, lon) paa laderne. 'Tilst (El)': finderens
# pin ligger ved Ertebjerg 20B, 196 m fra laderne ved REMA 1000, Havkærvej 79 (OSM way/1490339943 'Uno X',
# capacity 2; roamingpinnen 2 m fra; DAR-punktet for Havkærvej 79 24 m fra) - efterproevet 13-10-2026.
UNOX_LADER_PIN = {3000: (56.185103, 10.123236)}
UNOX_LADER_MAX_UKENDT = 6        # ladelokationer uden kendt effekt, foer henteren giver op
# Seneste koersels ladelokationer i Uno-X' liste, der IKKE blev udsendt, fordi effekten (eller for
# truckanlaeg antallet af udtag) ikke kendes. refresh_retail.py laeser ikke modulets sidelister, saa
# listen skrives OGSAA paa stderr ved hver koersel - den ugentlige Action koerer
# 'refresh_retail.py --apply 2>&1 | tee retail_refresh_report.txt', saa den havner i rapporten.
UNOX_LADER_UKENDT = []


def unox_lader():
    """Uno-X' lynladere >= 250 kW pr. udtag (bil og lastbil) fra kaedens EGEN stationsfinder.

    Kilde: unoxmobility.dk/privat/find-station - samme RSC-payload ("initialStations") som unox()
    (DK, NO og SE, 860 poster 13-10-2026; 374 danske). robots.txt: 'User-Agent: * / Allow: /' og
    ingen Claude-gruppe (laest 06-10 og 13-10-2026); tjekkes ved hver koersel. Ét kald, under 1 s.
    Bil: kortets eget filter 'lynladning' (find-station-JS'en): chargePointCount > 0, ikke truck, maerke
    uden 'Truck', active_el. Antal udtag = chargePointPlugs (Ellebjergvej 4 standere / 8 udtag), dog
    mindst tabellens tal (Fredericia, se FAELDER).
    Lastbil: truckstationer (truck=True, maerke uden 'Truck') med 'Truckladning' i services - de syv
    truck-ladelokationer, Uno-X selv naevner ('vores syvende truck-ladelokation', Køge 25-08-2026:
    Nyborg, Horsens, Vejen, Nørresundby, Kolding, Padborg, Køge). Truckposternes chargePointCount/
    -Plugs er altid 1/1 og er IKKE antal udtag; antallet staar i UNOX_LADER. Ligger en 'El Truck'-post
    (ren ladepost, fx 'Truck Køge EL') inden for 150 m, bruges dens koordinat, for det er laderens.
    EFFEKT: staar IKKE i listen (heller ikke i find-station-JS'en). UNOX_LADER har den pr.
    stationsnummer med belaeg. Lokationer uden post udsendes IKKE, men staar i UNOX_LADER_UKENDT og
    skrives paa stderr til rapporten - 'op til 300 kW' er ikke nok: Oust (Randers Nord, aabnet
    03-09-2026) har 150 kW-ladere. Ny ladelokation i listen -> find Uno-X' nyhed (unoxmobility.dk/
    sitemap.xml, /privat/nyheder og /erhverv/nyheder) og tilfoej posten.

    VERIFIKATION 13-10-2026 (genkoert af skeptiker) mod superladere_dk.csv (Uno-X: 34 bil + 2
    lastbil): 39 bil- og 7 truck-ladelokationer i listen; 43 udsendt (37 bil + 6 lastbil). Alle 34
    bilraekker 0 m fra Uno-X' pin, begge lastbilraekker matchet (0 og 23 m). Afvigelser mod vores
    raekker, efterproevet: Viborg Arnbjerg C 300 -> 400 kW (nyhed 01-12-2025 + OSM node/13675597153
    400 kW) og Fredericia 6 -> 12 udtag (nyhed 24-06-2026 + OSM way/1288913164 12 x CCS 400 kW).
    Nye, efterproevet: Rødovre Roskildevej (nyhed 20-08-2026), Fårevejle (15-09-2026), Vejen
    Vestermarksvej (OSM 4 x CCS 300 kW, 3 m) og truckanlaeggene Køge (25-08-2026), Padborg 1
    (25-08-2025), Nørresundby (02-04-2025; OSM node/13988233570 6 m) og Kolding 2 (LTL). Purhus
    (listen 4 standere/8 udtag) blev efterproevet samme dag af en efterforsker og en skeptiker: Uno-X'
    egne ladere, 300 kW, et andet anlaeg end Clevers 'Lynladestation Purhus' 18 m vaek (se posten).
    Uno-X Truck Vejen 1 (én lader, aabnet 07-03-2024) blev fundet i roamingkortet som 2 x 400 kW paa
    finderens pin (efterproevet af en efterforsker og en skeptiker; nu i UNOX_LADER). Efterproevet samme
    dag mod roamingkortet: Hjørring 4, Svendborg 4 og Vejle Syd 12 udtag (finderen har pladsholdere/
    foraeldede tal), Truck Nyborg 400 kW og Tilst-pinnen (UNOX_LADER_PIN). Udeladt: Oust (150 kW).

    FAELDER
      * Fredericia: Uno-X' nyhed 24-06-2026 og OSM siger 6 standere / 12 udtag, men listen har stadig
        3/6. Tabellens 12 er et minimum for bilanlaeg; vokser listen forbi det, bruges listens tal.
      * 'vores raekke' er ikke et opslag (se kommentaren over UNOX_LADER). Søborg Gladsaxevej og Vejle
        Syd staar i OSM (2023) med 4 x CCS 150 kW - formentlig den delte effekt, men uafklaret.
      * 'El'-poster (rene ladelokationer, fx 'Exxit 59 Vejle', 'Brøndby') har active_tankning=False og
        hoerer KUN hjemme her; unox() frasorterer dem (fuelPointCount=0).
      * 'El Truck'-posterne har active_el=False og vises ikke paa kortet (JS-filteret 'truck' udelukker
        maerker med 'Truck'), men 'Truck Nyborg EL' er vores lastbilraekke - derfor bruges de kun som
        koordinat for truckstationen ved siden af.
      * Truckstationerne i Nyborg og Vejen ligger 97 hhv. 22 m fra en bilstation med egne ladere - to anlaeg
        hvert sted: Nyborg (vores 'Nyborg, Storebæltsvej' 16 udtag + 'Truck Nyborg' 2 udtag) og Vejen
        (OSM: Uno-X-bilanlaeg 4 x CCS 300 kW 3 m fra bilstationen + 'Uno-X Truck', capacity 2, 59 m).
      * 'Uno-X Truck Køge' (Truck Køge EL-posten, DAR: Servicevej 1) staar 33 m fra Clevers
        'Lynladestation Køge' - to operatoerer, ingen dublet.
      * Maerket 'Uno-X' bruges ogsaa i tanklaget: KILDEFEJL for ('Uno-X', gade) er tankrettelser og
        anvendes IKKE her (ingen ladeadresse rammer dem 13-10-2026).
      * Testposter ('Wayne Herning', 'Oberthur') har chargePointCount 0 og falder fra af sig selv.
    INTEGRATION: EJER['unox_lader'] = ['Uno-X'] og 'unox_lader' i LADE_KAEDER. Foerste koersel: de 4
    nye truckanlaeg mod 2 eksisterende (noeglen 'Uno-X|lade|lastbil') rammer MAX_NYE_PR_MAERKE og
    afvises - tilfoej de 7 nye i haanden i samme commit, som koden kobles paa.
    Navn: kaedens stationName som i vores raekker ('København SV Ellebjergvej', 'Exxit 59 Vejle');
    truckanlaeg med truckstationens navn ('Uno-X Truck Køge', som i tanklaget).
    Forventet: 45 (38 bil + 7 lastbil, 13-10-2026)."""
    if not _robots_tilladt(UNOX_URL):
        raise RuntimeError('unox_lader: robots.txt paa unoxmobility.dk forbyder nu /privat/find-station '
                           '- henter ikke')
    raw = _flight(_text(UNOX_URL, 60))
    poster = []
    for m in re.finditer(r'"initialStations"\s*:\s*', raw):
        arr = json.loads(_balanced(raw, raw.index('[', m.end()), '[', ']'))
        if len(arr) > len(poster):        # den foerste forekomst er en tom liste
            poster = arr
    dk = [x for x in poster if x.get('country') == 'DK']
    if not 300 <= len(dk) <= 450:
        raise RuntimeError(f'unox_lader: {len(dk)} danske poster i find-station (13-10-2026: 374) - '
                           f'siden er lagt om; AFBRYDER')

    def koord(x):
        return _dk_koord(x.get('latitude'), x.get('longitude'))

    el_truck = [x for x in dk if 'Truck' in (x.get('brand') or '') and koord(x)[0] is not None]
    bil, truck = [], []
    for x in dk:
        if koord(x)[0] is None or not _dk_postnr(_ren(x.get('stationZipcode'))):
            continue
        maerke = x.get('brand') or ''
        if 'Truck' in maerke:
            continue
        if x.get('truck'):
            if 'Truckladning' in (x.get('services') or []):
                truck.append(x)
        elif (x.get('chargePointCount') or 0) > 0 and x.get('active_el'):
            bil.append(x)
    if not 25 <= len(bil) <= 120 or not 3 <= len(truck) <= 40:
        raise RuntimeError(f'unox_lader: {len(bil)} bil- og {len(truck)} truck-ladelokationer '
                           f'(13-10-2026: 39 og 7) - AFBRYDER frem for falske lukninger/aabninger')

    UNOX_LADER_UKENDT.clear()
    out = []
    for x, lastbil in [(x, '') for x in bil] + [(x, 'ja') for x in truck]:
        nr = x.get('stationNumber')
        navn = _ren(x.get('stationName'))
        post = UNOX_LADER.get(nr)
        if post is None or post[2] != lastbil:
            UNOX_LADER_UKENDT.append(
                f"{navn} (nr. {nr}, {_unox_gade(x.get('stationAddress'))}, {_ren(x.get('stationZipcode'))}): "
                f"{x.get('chargePointCount')} standere / {x.get('chargePointPlugs')} udtag i listen, "
                f"{'lastbil' if lastbil else 'bil'} - effekt ukendt; tilfoej i UNOX_LADER med belaeg")
            continue
        kw, n, _, _ = post
        if kw < UNOX_LADER_MIN_KW:
            continue                      # kendt og under lagets graense (Oust)
        lat, lon = UNOX_LADER_PIN.get(nr) or koord(x)
        if lastbil:
            naer = [(_afst_m(lat, lon, *koord(e)), e) for e in el_truck]
            naer = [t for t in naer if t[0] <= 150]
            if naer:
                lat, lon = koord(min(naer, key=lambda t: t[0])[1])
        else:
            liste = x.get('chargePointPlugs')
            liste = liste if isinstance(liste, int) and liste > 0 else None
            n = liste if n is None else max(n, liste or 0)
        if not isinstance(n, int) or n <= 0:
            UNOX_LADER_UKENDT.append(f'{navn} (nr. {nr}): antal udtag {n!r} - ikke brugbart')
            continue
        out.append({'brand': 'Uno-X', 'name': navn, 'street': _unox_gade(x.get('stationAddress')),
                    'postnr': _dk_postnr(_ren(x.get('stationZipcode'))), 'by': _ren(x.get('stationCity')),
                    'lat': lat, 'lon': lon, 'kw': int(kw), 'plug': 'CCS', 'count': int(n),
                    'lastbil': lastbil})
    if UNOX_LADER_UKENDT:
        import sys as _sys
        print('  unox_lader       UDEN EFFEKT     ' + '\n  unox_lader       UDEN EFFEKT     '.join(UNOX_LADER_UKENDT),
              file=_sys.stderr)
    if len(UNOX_LADER_UKENDT) > UNOX_LADER_MAX_UKENDT:
        raise RuntimeError(f'unox_lader: {len(UNOX_LADER_UKENDT)} ladelokationer uden kendt effekt '
                           f'(fx {UNOX_LADER_UKENDT[0]}) - stationsnumrene er maaske skiftet; AFBRYDER')
    if not 30 <= len(out) <= 120:
        raise RuntimeError(f'unox_lader: {len(out)} ladelokationer >= 250 kW (13-10-2026: 43) - AFBRYDER')
    return out


# ---- Shell Recharge (etape 3c, 13-10-2026: bygget af en efterforsker, genkoert og rettet af en skeptiker; kun rapport: nye anlaeg arver Shells pin)
# ---- Shell Recharge (etape 3c, 06-10-2026; genkoert og rettet af skeptiker 13-10-2026)
# Bruger _shell_crawl og _shell_stort fra Shell-blokken (etape 3) og _ren, _dk_koord, _dk_postnr,
# _afst_m, KILDEFEJL og _ret_kildefejl. Koeres som KUN_RAPPORT (ligesom shell_tank): nye anlaeg arver Shells pin.
SHELL_RECHARGE_MIN_KW = 250            # lagets graense pr. udtag
SHELL_RECHARGE_MAX_KW = 600            # ét CCS-udtag (validate.py); Shell har ingen MCS i DK
SHELL_RECHARGE_FORVENTET = (20, 45)    # 13-10-2026: 28 anlaeg >= 250 kW
SHELL_RECHARGE_ALLE = (195, 240)       # alle anlaeg i finderen (13-10-2026: 215) - som shell_tank
SHELL_RECHARGE_MAX_UKENDT = 3          # anlaeg >= 250 kW uden afgoerligt antal, foer henteren giver op
SHELL_RECHARGE_ANNEKS_M = 60           # 'shell_recharge' uden ladedata saa taet paa et anlaeg MED = samme
# Antal udtag >= 250 kW, hvor Shells egne data IKKE kan afgoere det: anlaeg med AC-ladere, hvor
# 'charging_points' ogsaa taeller AC-udtagene. Noegle: Shells location id. Hver post med belaeg.
SHELL_RECHARGE_ANTAL = {
    # SHELL RECHARGE AALBORG ØST (Universitetsboulevarden 10): charging_points 8 med AC 22 kW, CCS
    # 300 kW og CHAdeMO 60 kW. DCC Energis pressemeddelelse ('Trafikknudepunkt i Aalborg Øst udvides
    # med kraftig lynlader'): én lynlader op til 300 kW ved siden af seks AC-ladestandere, 'plads til,
    # at otte elbiler kan lade paa én og samme tid' -> 8 - 6 = 2 lynladeudtag (06-10-2026; OSM
    # way/1454619373 capacity 8).
    '10123536': 2,
}
# Seneste koersels anlaeg >= 250 kW, som IKKE blev udsendt, fordi antallet ikke kan afgoeres eller
# effekten er urimelig. Hver post: 'navn (id): grund'. Skrives OGSAA paa stderr (havner i
# retail_refresh_report.txt via '2>&1 | tee'), for refresh_retail.py laeser ikke modulets sidelister.
SHELL_RECHARGE_UKENDT = []
# Anlaeg med 'shell_recharge' i fuels, men UDEN ladedata og uden et anlaeg MED ladedata inden for
# SHELL_RECHARGE_ANNEKS_M (13-10-2026: kun SHELL TUELSØ - DCC installerer 'seks nye 400 KW lynladere'
# sammen med Vejdirektoratet, Shells pressemeddelelse 02-12-2025). Kun til rapporten (stderr); taeller
# ikke med i afbrydelsesvagten. (SHELL HEDEHUSENE ROSKILDEVEJ har ogsaa flaget, men Shell har givet den
# HOVEDGADENs pin, og Hovedgaden har ladedata (150 kW) - saa den skjules; se KILDEFEJL for 'Shell'.)
SHELL_RECHARGE_UDEN_DATA = []

# Shells pin for SHELL KILDEBJERG NORDs ladeanlaeg staar paa SYD-siden af E20 (88 m fra Syd-hubben,
# DAR-reverse: Fynske Motorvej 531B). OSM har to Shell Recharge-hubs, hver 8 x CCS 400 kW + 1 CHAdeMO
# 100 kW: way/1508802949 (55.394206, 10.191931; 101 m fra Nord-tankraekken paa 532A, DAR 532B 88 m)
# og way/1508805482 (55.393344, 10.187561; 47 m fra vores Syd-raekke). Koordinaten er Nord-hubbens og
# staar i superladere_dk.csv's raekke 'SHELL KILDEBJERG NORD' (rettet 13-10-2026). Uden posten giver
# navnematchet en KOORD-AFVIGELSE paa 285 m hver uge. (KILDEFEJL for maerket 'Shell' er tanklagets og
# gaelder ikke her.)
KILDEFEJL.update({
    ('Shell Recharge', 'fynske motorvej 532a'): {'lat': 55.394206, 'lon': 10.191931},
})


def shell_recharge():
    """Shell Recharge-lynladere >= 250 kW pr. udtag fra Shells EGEN stationsfinder find.shell.com.

    Kilde: samme sider som shell_tank() - landesiden find.shell.com/dk/fuel/locations/da_DK ->
    169 bysider -> én stationsside pr. anlaeg (data-page="app" -> props.location). DK har kun
    'fuel'-vertikalen; de rene ladeanlaeg (logo destination-charging-ev) staar i samme liste.
    Ladedata ligger i location.ev_charging: connector_data (stiktype + max_power, se FAELDER),
    charging_points (samtidige ladepunkter), ocpi_evse_ids (DK*DCC*...) og operator_name.
    Gennemloebet (~385 kald, ca. 60-70 s med 8 traade, 13-10-2026) deles med shell_tank via
    _shell_crawl, saa find.shell.com kun gennemgaas én gang pr. koersel. robots.txt paa
    find.shell.com er tom (kun en kommentar, laest 06-10 og 13-10-2026) og tjekkes for hver
    URL ved hver koersel. (Shells andre
    kort - shellservice.dk og ui-map.shellrecharge.com - svarer med en Cloudflare-udfordring hhv.
    slet ikke og bruges IKKE.) KUN_RAPPORT: nye anlaeg arver Shells pin (se FAELDER).

    VERIFIKATION 13-10-2026 (genkoert af skeptiker) mod superladere_dk.csv (Shell Recharge: 27):
    215 anlaeg i finderen, 83 med ladedata, 28 med CCS >= 250 kW. Alle 27 raekker 0 m fra Shells pin
    (raekkerne kom herfra), effekt ens paa alle 27. Kun i kilden: 'Express Butik Niels B' (Niels
    Bohrs Allé 148, Odense M; CCS 0 + 300 kW, 2 ladepunkter; operator_name 'DCC'; OSM way/1485490201
    'Shell Recharge' 10 m fra pinnen; Shells pressemeddelelse 14-11-2024 naevner lynladeren paa Niels
    Bohrs Alle). Effekten bekraeftes af DCC's egne tekster de fleste steder ('en 300 kWh-lynlader paa
    Shell Frederikssundsvej 174'), men IKKE Helsingør: pressemeddelelsen fra 2023 siger 'helt op til
    150 kW', Shells data i dag CCS 0 + 300 kW.

    ANTAL UDTAG >= 250 kW (Antal_ladere) - Shell oplyser IKKE antal pr. stik ('total' er null):
      * charging_points = samtidige ladepunkter: Aalborg Øst har 8 = 6 AC + 2 DC (DCC's tekst); et
        CHAdeMO-stik deler side med et CCS-udtag (Esbjerg Ø.: 2 ladepunkter, OSM 2 x CCS + 1 CHAdeMO;
        Kildebjerg: 8 ladepunkter, OSM 8 x CCS + 1 CHAdeMO pr. hub).
      * connector_data er DEDUPLIKERET paa (stiktype, effekt): 11 anlaeg viser kun 'CCS 300' (begge
        udtag 300 kW), 7 viser 'CCS 150 + CCS 300', 5 viser 'CCS 0 + CCS 300'. Kun CCS-effekter >= 250
        kW -> alle ladepunkter taeller. Effekten 0 er en MANGLENDE vaerdi, ikke en klasse (Esbjerg Ø.
        og Viby J: OSM 2 x CCS 300 kW; Niels B: DCC's EVSE'er i Q8Truck's roamingkort 2 x 300 kW).
      * '150 + 300' paa 2 ladepunkter = 1 udtag >= 250 kW: DCC's foerste lynladere (2022: Lyngbyvej/
        KØBENHAVN Ø, BRØNDBY, BRØNSHØJ, KASTRUP) er asymmetriske XCharge-enheder med 300 kW paa den ene
        side og 120 (senere 150) kW paa den anden (FDM ved indvielsen; GoingElectric for Brøndby:
        300 kW/500 A + 120 kW/200 A; OSM ved Kastrup 'output=300 kW;180 kW'). Kalibreret paa 40+
        DCC-anlaeg i finderen 13-10-2026: symmetriske 300 kW-enheder staar som 'CCS 300' alene, 150 kW-
        anlaeg som 'CCS 150' alene - saa '150 + 300' er to forskellige udtag. Efterproevet af en
        efterforsker og en skeptiker; ogsaa EXPRESS RANDERS og EXPRESS HJERTING (samme signatur).
        Q8Truck's roamingkort viser 2 x 300 kW de samme steder - det gentager ladestanderens samlede
        effekt pr. EVSE og maa ikke bruges til antallet her.
      * Andre blandede tilfaelde (EXPRESS VEJLE ØST: 4 punkter med 150 + 300) kan ikke afgoeres fra
        finderen (1-3 udtag >= 250 kW); saa saettes intet antal, og kun effekten sammenlignes.
      * med AC-stik (type_2) taeller charging_points ogsaa AC-udtag: antallet skal staa i
        SHELL_RECHARGE_ANTAL med belaeg, ellers udsendes anlaegget ikke (SHELL_RECHARGE_UKENDT).
      * Fra senest 16-11-2026 har connector_data et 'total' pr. stiktype (4 for type_2_combo), og
        charging_points er 3-4 paa anlaeg, hvor DCC's egne EVSE'er i Q8Truck's roamingkort stadig er
        2 x 300 kW (alle 19, ugekoerslen 16-11-2026 meldte dem som LADER ÆNDRET). Har et stik 'total',
        er antallet derfor ubevist og tomt; kun effekten sammenlignes (SHELL_RECHARGE_ANTAL gaelder stadig).

    FAELDER
      * Egen hardware: operator_name er 'Shell Recharge' eller 'DCC' (DCC Energi driver Shell i DK;
        nyere ladere staar som 'DCC', fx Niels B), og alle EVSE-id'er begynder med 'DK*DCC*'. Et anlaeg
        med EVSE-id'er fra et andet praefiks er en roamingpartner og udelades.
      * KILDEBJERG NORD og SYD har TEGN FOR TEGN samme ladedata (samme ocpi_evse_ids DK*DCC*E001301..
        og samme evse_ids 106754214/-217/-229/-232) og samme laengdegrad - men OSM har to hubs med hver
        8 x CCS 400 kW, én paa hver side af E20 (Shells pressemeddelelse 02-12-2025: nye 400 KW
        lynladere og en ny ladepark ved 'begge Kildebjerg-anlaeg'), saa 8 + 8 er rigtigt. Nords pin staar
        paa Syd-siden og rettes i KILDEFEJL ovenfor (koordinaten staar i CSV'en).
      * Logoet duer IKKE som filter: seks anlaeg med ladedata har logo conventional-fuel-site (ikke
        -with-ev), deriblandt Niels B med 300 kW. Derfor hentes alle stationssider.
      * 'fuels' indeholder ikke altid 'shell_recharge' (Niels B: tom liste) - ladedata afgoer. Omvendt
        har SHELL TUELSØ 'shell_recharge' uden ladedata: rasteplads-ladeparken ('seks nye 400 KW
        lynladere', DCC og Vejdirektoratet, Shells pressemeddelelse 02-12-2025) er derfor IKKE med - den
        staar i SHELL_RECHARGE_UDEN_DATA til rapporten (antal udtag og placering ukendt).
      * Shells pins er ikke altid stationens (se shell_tank: seks KILDEFEJL for maerket 'Shell'). Vores
        ladeposter staar paa Shells RAA pins. Nye anlaeg arver Shells pin, saa shell_recharge skal vaere
        KUN_RAPPORT ligesom shell_tank.
      * ALLE by- og stationssider skal lykkes, og ingen byside maa vise faerre anlaeg end landesidens
        'count' (ellers falske lukninger) - vagterne ligger i _shell_crawl, som shell_tank bruger.
    Navn: Shells stationsnavn som i vores raekker ('SHELL KØBENHAVN Ø', 'EXPRESS ROSKILDE',
    'Shell Express Viborg', 'SHELL RECHARGE AALBORG ØST'). Stik: 'CCS' (CHAdeMO er 60-100 kW).
    Forventet: 28 (13-10-2026)."""
    stationer, st_urls, detaljer = _shell_crawl('shell_recharge')
    lo, hi = SHELL_RECHARGE_ALLE
    if not lo <= len(stationer) <= hi:
        raise RuntimeError(f'shell_recharge: {len(stationer)} anlaeg i finderen, forventet {lo}-{hi} '
                           f'- AFBRYDER')

    SHELL_RECHARGE_UKENDT.clear()
    SHELL_RECHARGE_UDEN_DATA.clear()
    out, med_lad, uden_data, med_data = [], 0, [], []
    for sid, x in stationer.items():
        d = detaljer[st_urls[sid]]
        if (d.get('country_code') or 'DK').upper() != 'DK':
            continue
        if (d.get('site_status') or '').lower() != 'active':
            continue
        ev = d.get('ev_charging') or {}
        stik = ev.get('connector_data') or []
        navn = _ren(x.get('name') or d.get('name'))
        if not stik:
            if any('recharge' in str(f) for f in (d.get('fuels') or [])):
                uden_data.append((navn, sid, _dk_koord(d.get('lat'), d.get('lng'))))
            continue
        med_lad += 1
        med_data.append(_dk_koord(d.get('lat'), d.get('lng')))
        ccs = []
        for c in stik:
            if c.get('type') == 'type_2_combo':
                try:
                    ccs.append(float(c.get('max_power') or 0))
                except (TypeError, ValueError):
                    ccs.append(0.0)
        evse = [str(e) for e in (ev.get('ocpi_evse_ids') or [])]
        ops = {str(o).strip().lower() for o in (ev.get('operator_name') or [])}
        egen = not ((evse and not all(e.upper().startswith('DK*DCC*') for e in evse)) or
                    (ops and not ops & {'shell recharge', 'dcc'}))
        hoej = {p for p in ccs if p >= SHELL_RECHARGE_MIN_KW}
        if not hoej:
            # Alle CCS-stik uden effekt (0/mangler) paa Shells egen lader: effekten er UKENDT, ikke lav. Et 300 kW-
            # anlaeg, der mistede sin effekt i finderen, stod som MULIG LUKNING uden forklaring; nu staar denne
            # linje ved siden af og forklarer den (anlaegget udsendes stadig ikke - effekt og antal er ubeviste).
            # 15-10-2026: 0 saadanne anlaeg; '0 + 150' (7, fx SHELL ASSENS) er tvillingestik paa et 150 kW-anlaeg,
            # ligesom '0 + 300' (5, fx SHELL VIBY J) er et 300 kW-anlaeg - de melder intet.
            if ccs and not any(ccs) and egen:
                SHELL_RECHARGE_UDEN_DATA.append(f'{navn} ({sid}): CCS-stik uden effekt i finderen - '
                                                f'effekt og antal ukendt; udeladt')
            continue                                   # 150/200 kW-anlaeg: ikke dette lag
        kw = int(round(max(hoej)))
        if kw > SHELL_RECHARGE_MAX_KW:
            SHELL_RECHARGE_UKENDT.append(f'{navn} ({sid}): CCS {kw} kW er over {SHELL_RECHARGE_MAX_KW} '
                                         f'kW - kildefejl?')
            continue
        if not egen:
            continue                                   # roamingpartner, ikke Shells egen lader
        typer = {c.get('type') for c in stik}
        try:
            punkter = int(ev.get('charging_points') or 0)
        except (TypeError, ValueError):
            punkter = 0
        if sid in SHELL_RECHARGE_ANTAL:
            n = SHELL_RECHARGE_ANTAL[sid]
        elif any(c.get('total') not in (None, '') for c in stik):
            n = None                                   # Shells nye format (16-11-2026): antallet passer ikke
        elif typer - {'type_2_combo', 'tepco_chademo'} or punkter <= 0:
            SHELL_RECHARGE_UKENDT.append(f'{navn} ({sid}): {kw} kW, men stiktyper {sorted(typer)} og '
                                         f'{punkter} ladepunkter - antal udtag >= 250 kW kan ikke '
                                         f'afgoeres; tilfoej i SHELL_RECHARGE_ANTAL med belaeg')
            continue
        else:
            klasser = {p for p in ccs if p > 0}         # 0 = manglende vaerdi (se docstring)
            if klasser == hoej:
                n = punkter
            elif punkter == 2 and len(ccs) == 2 and len(hoej) == 1 and len(klasser) == 2:
                n = 1                                  # asymmetrisk 300/150-enhed (se docstring): praecis
                                                       # to CCS-stik, ét hoejt og ét lavt; alt andet -> ''
            else:
                n = None                               # fx 4 punkter med 150 + 300: kan ikke afgoeres
        # bysidens format: 'gade[, lokalitet]\npostnr\nby\nDK'
        dele = [p.strip() for p in (x.get('formatted_address') or '').split('\n')]
        pn = next((p for p in dele[1:] if re.fullmatch(r'\d{4}', p)), '')
        i = dele.index(pn) if pn else -1
        lat, lon = _dk_koord(d.get('lat'), d.get('lng'))
        out.append({'brand': 'Shell Recharge', 'name': navn,
                    'street': _shell_stort(dele[0].split(',')[0]) if dele else '',
                    'postnr': _dk_postnr(pn),
                    'by': _shell_stort(dele[i + 1]) if 0 < i < len(dele) - 1 else '',
                    'lat': lat, 'lon': lon, 'kw': kw, 'plug': 'CCS', 'count': int(n) if n else '',
                    'lastbil': ''})
    # 'shell_recharge' uden ladedata ved siden af et anlaeg MED ladedata (uanset effekt) er samme lader
    # (EXPRESS NIELS B ODENSE: ladedataene ligger paa nabo-posten 'Express Butik Niels B', 24 m vaek).
    for navn, sid, (la, lg) in uden_data:
        if la is not None and any(a is not None and _afst_m(la, lg, a, b) <= SHELL_RECHARGE_ANNEKS_M
                                  for a, b in med_data):
            continue
        SHELL_RECHARGE_UDEN_DATA.append(f"{navn} ({sid}): 'shell_recharge' i fuels, men ingen ladedata - "
                                        f"effekt og antal ukendt")
    if SHELL_RECHARGE_UKENDT or SHELL_RECHARGE_UDEN_DATA:
        import sys as _sys
        for s in SHELL_RECHARGE_UKENDT:
            print(f'  shell_recharge   ANTAL UKENDT    {s}', file=_sys.stderr)
        for s in SHELL_RECHARGE_UDEN_DATA:
            print(f'  shell_recharge   UDEN LADEDATA   {s}', file=_sys.stderr)
    if med_lad < 40:
        raise RuntimeError(f'shell_recharge: kun {med_lad} anlaeg med ladedata (13-10-2026: 83) - '
                           f'er ev_charging flyttet? AFBRYDER')
    if len(SHELL_RECHARGE_UKENDT) > SHELL_RECHARGE_MAX_UKENDT:
        raise RuntimeError(f'shell_recharge: {len(SHELL_RECHARGE_UKENDT)} anlaeg >= 250 kW kan ikke '
                           f'afgoeres (fx {SHELL_RECHARGE_UKENDT[0]}) - har Shell lagt ladedata om? '
                           f'AFBRYDER')
    lo, hi = SHELL_RECHARGE_FORVENTET
    if not lo <= len(out) <= hi:
        raise RuntimeError(f'shell_recharge: {len(out)} anlaeg >= 250 kW, forventet {lo}-{hi} - '
                           f'AFBRYDER frem for at melde falske lukninger/aabninger')
    return _ret_kildefejl(out)


# ================================================================ TRIN 1 MOD UGENTLIG DAEKNING (17-11-2026)
# Kaeder, der hidtil kun var efterproevet én gang (koekkenkaederne 15-10-2026, Oles Olie 20-10-2026) eller kom fra OSM
# (Bestseller-maerkerne, Billigblomst), faar her en henter mod kaedens EGEN liste. Hver henter giver poster i samme form
# som de andre: {'brand','name','street','postnr','by','lat','lon'}; refresh_retail tilfoejer nye og melder resten.
# Mangler kilden en koordinat, slaas kildens 'vej nr' + postnr op i DAR (_med_dar_punkt). Hver henter har et forventet
# spaend: et svar uden for det er en kildefejl (siden er lagt om), ikke mange aabninger eller lukninger.

# Kaedernes egne naale, der staar forkert (17-11-2026, foerste koersel mod listerne). I alle seks er kildens ADRESSE den
# samme som vores, og vores koordinat er DAR-adressepunktet for den (0 m); kaedens naal staar 394-3.026 m vaek.
# Designa Esbjerg: 'Gl. Vardevej 239' findes ikke i DAR, men nr. 237 og 241 staar 71 og 55 m fra vores punkt; kaedens
# naal staar ved Gl Vardevej 101 (Psykiatrisk afdeling Esbjerg) 1,5 km vaek.
KILDEFEJL.update({
    ('Designa', 'gl. vardevej 239'): {'lat': 55.506931, 'lon': 8.452882},
    ('Designa', 'højevej 30-32'): {'lat': 54.824636, 'lon': 11.158169},
    ('Designa', 'borgmester nielsens vej 14'): {'lat': 55.099478, 'lon': 14.713580},
    ('Designa', 'ved vesterport 6'): {'lat': 55.674967, 'lon': 12.560679},
    ('AUBO Køkken & Bad', 'ribe landevej 84'): {'lat': 55.016440, 'lon': 8.844203},
    ('AUBO Køkken & Bad', 'ringager 2b'): {'lat': 55.644436, 'lon': 12.396175},
})


def _tekstlinjer(h):
    """HTML -> ikke-tomme tekstlinjer uden kommentarer, scripts og styles. Nettolines oversigt har en udkommenteret
    forhandler (<!-- ... Nettoline Nyborg ... -->); den maa ikke komme med."""
    s = re.sub(r'<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>', ' ', h, flags=re.S | re.I)
    s = re.sub(r'<br\s*/?>|</?(?:p|div|li|h\d|section|address|tr|td|ul)\b[^>]*>', '\n', s, flags=re.I)
    s = _html.unescape(re.sub(r'<[^>]+>', ' ', s))
    return [' '.join(l.split()) for l in s.splitlines() if l.strip()]


_PN_BY = re.compile(r'^(?:DK-?\s*)?(\d{4})\s*,?\s+(.+)$')          # '9200 Aalborg', 'DK-7100, Vejle'
_BY_PN = re.compile(r'^(.+?),\s*(?:DK-?\s*)?(\d{4})$')              # 'Aarhus C, DK-8000'


def _pn_by(linje, kraev_dk=False):
    """'9200 Aalborg' / 'DK-7100, Vejle' / 'Aarhus C, DK-8000' -> (postnr, by), ellers ('', '').
    kraev_dk: kun med 'DK-' foran (Multiform: 'Antwerpen, 2000' er belgisk, 'Aarhus C, DK-8000' dansk)."""
    linje = _ren(linje)
    if kraev_dk and not re.search(r'\bDK-?\s*\d{4}\b', linje):
        return '', ''
    m = _PN_BY.match(linje)
    if m and _dk_postnr(m.group(1)):
        return m.group(1), m.group(2).strip()
    m = _BY_PN.match(linje)
    if m and _dk_postnr(m.group(2)):
        return m.group(2), m.group(1).strip()
    return '', ''


def _vej_nr(s):
    """'Vestervang 7 og 8 - indgang fra Vestergade' -> 'Vestervang 7'; 'Brugsvej 7 - St. Ajstrup' -> 'Brugsvej 7'.
    Kun vejnavn og det foerste husnummer (med bogstav); resten er tekst til kunderne."""
    s = _gade_ren(s)
    m = re.match(r'^(.*?[^\W\d_]\.?\s+\d+(?:\s?[A-Za-zÆØÅ](?![A-Za-zæøåÆØÅ]))?)', s)
    return re.sub(r'(\d)\s+([A-Za-zÆØÅ])$', r'\1\2', m.group(1)) if m else s


_GADE_PN_BY = re.compile(r'^(.*\d.*?)\s+(\d{4})\s+([^\d,].*)$')     # 'Hjørringvej 42 9400 Nørresundby'


def _adresse_efter(linjer, overskrifter, maks=6, kraev_dk=False):
    """Gade og postnr/by i linjerne efter den foerste af overskrifterne ('Adresse', 'Kontakt'): den foerste linje
    med et dansk postnr er postnr/by, og den naermeste linje over den med et husnummer er gaden (butiksnavnet staar
    ofte imellem). Nettoline skriver det hele paa én linje ('Industrivej 1 9690 Fjerritslev'). -> (gade, postnr, by)
    eller None."""
    if isinstance(overskrifter, str):
        overskrifter = (overskrifter,)
    for o in overskrifter:
        for i, l in enumerate(linjer):
            if l.strip().lower() != o.lower():
                continue
            for j in range(i + 1, min(i + 1 + maks, len(linjer))):
                m = _GADE_PN_BY.match(linjer[j])
                if m and _dk_postnr(m.group(2)) and not kraev_dk:
                    return _vej_nr(m.group(1)), m.group(2), m.group(3).strip()
                pn, by = _pn_by(linjer[j], kraev_dk)
                if not pn:
                    continue
                for k in range(j - 1, i, -1):
                    if re.search(r'[^\W\d_]{2,}.*\d', linjer[k]):
                        return _vej_nr(linjer[k]), pn, by
                return None
            break
    return None


def _med_dar_punkt(rows, navn):
    """Poster uden koordinat -> DAR-adressepunktet for kildens 'vej nr' + postnr (samme opslag som oil()). Findes
    adressen ikke, beholder posten lat/lon None, og refresh_retail melder den (INFO: uden brugbar koordinat).
    Mere end en fjerdedel uden punkt er en parserfejl: saa rejses en fejl i stedet for at melde lukninger."""
    mangler = 0
    for r in rows:
        if r.get('lat') is None or r.get('lon') is None:
            la, lo, _ = _dar_adressepunkt(r.get('street') or '', r.get('postnr') or '')
            r['lat'], r['lon'] = la, lo
            mangler += la is None
    if rows and mangler > max(1, len(rows) // 4):
        raise RuntimeError(f'{navn}: {mangler} af {len(rows)} adresser findes ikke i DAR - parseren eller siden er aendret')
    return rows


def _forventet(navn, rows, spaend):
    if not spaend[0] <= len(rows) <= spaend[1]:
        raise RuntimeError(f'{navn}: {len(rows)} butikker (forventet {spaend[0]}-{spaend[1]}) - siden er lagt om eller '
                           f'svaret er kappet')
    return rows


def _idag_iso():
    return _datetime.date.today().isoformat()


# ---- Koekkenkaederne (pladskraevende). Holdt op mod vores raekker 15-10-2026 (EFTERPROEVET i tests/test_kort.py);
#      fra 17-11-2026 hver uge.

KVIK_URL = 'https://www.kvik.dk/find-butik'
KVIK_FORVENTET = (28, 45)          # 17-11-2026: 35 danske (+ Tórshavn, som udelades)


def kvik():
    """Kvik: kaedens butiksfinder (Next.js, props.pageProps.stores) med adresse og koordinat. Udelader butikker
    uden for Danmark (Kvik Thorshavn), digitale butikker, butikker der er skjult paa siden, og butikker med en
    slutdato, der er passeret, eller en startdato i fremtiden."""
    idag = _idag_iso()
    out = []
    for s in _next_data(_text(KVIK_URL))['props']['pageProps']['stores']:
        a = s.get('address') or {}
        if (a.get('country') or '').strip().lower() not in ('denmark', 'danmark'):
            continue
        if s.get('showOnWebsite') is False or s.get('isDigital'):
            continue
        slut, start = str(s.get('endDate') or '')[:10], str(s.get('startDate') or '')[:10]
        if (slut and slut <= idag) or (start and start > idag):
            continue
        lat, lon = _dk_koord(a.get('latitude'), a.get('longitude'))
        out.append({'brand': 'Kvik', 'name': _ren(s.get('name')), 'street': _gade_ren(a.get('streetName')),
                    'postnr': _dk_postnr(a.get('postal')), 'by': _ren(a.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('kvik', out, KVIK_FORVENTET), 'kvik'))


HTH_URL = 'https://www.hth.dk/api/stores/closest?language=da'
HTH_FORVENTET = (24, 40)           # 17-11-2026: 31 danske (+ Grønland og Færøerne, som udelades)


def hth():
    """HTH: kaedens butiks-API (samme som butiksfinderen paa hth.dk). Udelader skjulte butikker og butikker uden
    dansk postnummer og koordinat (HTH Grønland, HTH Færøerne)."""
    out = []
    for s in _json(HTH_URL):
        if s.get('hide') or s.get('hideOnStoreFinderPage'):
            continue
        b = s.get('badaModel') or {}
        lat, lon = _dk_koord(s.get('latitude') or b.get('latitude'), s.get('longitude') or b.get('longitude'))
        pn = _dk_postnr(s.get('zipCode'))
        if lat is None or not pn:
            continue
        out.append({'brand': 'HTH', 'name': _ren(s.get('name')), 'street': _gade_ren(s.get('addressLine1')),
                    'postnr': pn, 'by': _ren(s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_forventet('hth', out, HTH_FORVENTET))


SVANE_URL = 'https://svanekoekkenet.dk/find-butik'
SVANE_ROD = 'https://svanekoekkenet.dk'
SVANE_FORVENTET = (22, 36)         # 17-11-2026: 28


def _tcm_kort(h, brand):
    """TCM Groups butiksoversigt (Svane 23-11-2026, Nettoline 30-11-2026): et kort pr. butik med navn og adresse
    ('Fiskene 29, 9200 Aalborg'; 'Langgade 17, Hollands Gaard, 4800 Nykøbing Falster'). Gaden er det foerste led med
    et husnummer; butikker uden dansk postnummer (Tórshavn '100', Kópavogur '201') udelades. [] uden kort."""
    out = []
    for n, a in re.findall(r'class="ui-store-card__name"[^>]*>(.*?)</span>\s*<span class="ui-store-card__address"[^>]*>'
                           r'(.*?)</span>', h, re.S):
        n, a = _ren(_html.unescape(re.sub(r'<[^>]+>', ' ', n))), _ren(_html.unescape(re.sub(r'<[^>]+>', ' ', a)))
        led = [x.strip() for x in a.split(',') if x.strip()]
        m = re.match(r'^(\d{3,4})\s+(\S.*)$', led[-1]) if len(led) >= 2 else None
        if not m:
            raise ValueError(f'{brand}: adressen {a!r} paa kortet for {n!r} kan ikke laeses')
        if len(m.group(1)) != 4:
            continue                                  # Faeroeerne, Island
        gade = next((x for x in led[:-1] if re.search(r'\d', x)), led[0])
        out.append({'brand': brand, 'name': n, 'street': gade, 'postnr': m.group(1), 'by': m.group(2),
                    'lat': None, 'lon': None})
    return out


def svane():
    """Svane Køkkenet: butikssiderne under /butikker/<landsdel>/<by> (linket fra find-butik). Adressen staar under
    'Adresse' ('Svane Køkkenet Aalborg / Fiskene 29, City Syd / 9200 Aalborg') eller, paa seks sider, under 'Kontakt'
    ('Gl. Kongevej 99, Frederiksberg / 1850 København'); siderne har ingen koordinat, saa adressen slaas op i DAR.
    23-11-2026 var siden bygget om (TCM Group, Nuxt) og gav 0 butikker: linkene til butikssiderne er vaek, men oversigten
    har nu et kort pr. butik med navn og adresse ('Svane Køkkenet Aalborg' / 'Fiskene 29, 9200 Aalborg'; 27 kort
    24-11-2026). Kortene bruges; butikssiderne kun, hvis kortene forsvinder igen."""
    h = _text(SVANE_URL)
    out = _tcm_kort(h, 'Svane Køkkenet')
    if out:
        return _ret_kildefejl(_med_dar_punkt(_forventet('svane', out, SVANE_FORVENTET), 'svane'))
    links = sorted(set(re.findall(r'href="(/butikker/[a-z-]+/[a-z0-9-]+)"', h)))

    def side(h, u):
        adr = _adresse_efter(_tekstlinjer(h), ('Adresse', 'Kontakt'))
        if not adr:
            raise ValueError(f'ingen adresse paa {u}')
        by = u.rstrip('/').rsplit('/', 1)[-1]
        navn = next((l for l in _tekstlinjer(h) if l.startswith('Velkommen til ')), '')[len('Velkommen til '):]
        return {'brand': 'Svane Køkkenet', 'name': navn or f'Svane Køkkenet {by}', 'street': adr[0],
                'postnr': adr[1], 'by': adr[2], 'lat': None, 'lon': None}
    out = _pages([SVANE_ROD + l for l in links], side, workers=4)
    return _ret_kildefejl(_med_dar_punkt(_forventet('svane', out, SVANE_FORVENTET), 'svane'))


NETTOLINE_URL = 'https://www.nettoline.dk/koekkenforhandlere'
NETTOLINE_ROD = 'https://www.nettoline.dk'
NETTOLINE_FORVENTET = (20, 34)     # 17-11-2026: 26 danske (+ Tórshavn og Kópavogur, som udelades)


def nettoline():
    """Nettoline: forhandleroversigten (BUTIKSOVERSIGT) og hver forhandlers side, hvor adressen staar under
    'ADRESSE'. Udkommenterede forhandlere (Nyborg 17-11-2026) og forhandlere uden dansk postnummer (Færøerne,
    Island) kommer ikke med. Ingen koordinater i kilden: DAR-opslag."""
    h = re.sub(r'<!--.*?-->', ' ', _text(NETTOLINE_URL), flags=re.S)
    # 30-11-2026 flyttede Nettoline til TCM Groups platform (som Svane 23-11): kortene paa oversigten har navn og
    # adresse; 29 kort = 27 danske + Tórshavn og Kópavogur, som _tcm_kort udelader. Den gamle side kun som reserve.
    out = _tcm_kort(h, 'Nettoline')
    if out:
        return _ret_kildefejl(_med_dar_punkt(_forventet('nettoline', out, NETTOLINE_FORVENTET), 'nettoline'))
    i, j = h.find('BUTIKSOVERSIGT'), h.find('FIND DIN LOKALE')
    if i < 0 or j < i:
        raise RuntimeError('nettoline: forhandleroversigten er ikke fundet - siden er lagt om')
    links = sorted(set(re.findall(r'<a[^>]*href="(/nettoline-[a-z0-9-]+/)"', h[i:j])))

    def side(t, u):
        linjer = _tekstlinjer(t)
        adr = _adresse_efter(linjer, 'ADRESSE')
        if not adr:
            # Tórshavn ('Fo-100 Tórshavn') og Kópavogur ('201 Kópavogur') har trecifrede postnumre. En dansk side
            # uden laesbar adresse er en parserfejl og maa ikke blive en stille lukning.
            if any(re.match(r'^(?:FO-?\s*)?\d{3}\s+\S', l, re.I) for l in linjer):
                return None
            raise ValueError(f'ingen adresse paa {u}')
        k = next(n for n, l in enumerate(linjer) if l == 'ADRESSE')
        return {'brand': 'Nettoline', 'name': linjer[k + 1] if k + 1 < len(linjer) else '', 'street': adr[0],
                'postnr': adr[1], 'by': adr[2], 'lat': None, 'lon': None}
    out = _pages([NETTOLINE_ROD + l for l in links], side, workers=4)
    return _ret_kildefejl(_med_dar_punkt(_forventet('nettoline', out, NETTOLINE_FORVENTET), 'nettoline'))


VORDINGBORG_URL = 'https://www.vordingborg.com/find-butik'
VORDINGBORG_FORVENTET = (20, 34)   # 17-11-2026: 26 danske butikker
# Ikke butikker: erhvervsafdelingerne (projektsalg til entreprenoerer), webshoppen og butikkerne i Malmø og Tórshavn.
_VORDINGBORG_UDEN = re.compile(r'/butik/(?:erhverv-|onlinesalg|malmo|torshavn)')


def vordingborg():
    """Vordingborg Køkkenet: butikssiderne /butik/<by> fra find-butik. Adresse fra adressefeltets schema.org-
    PostalAddress (streetAddress, postalCode, addressLocality) og koordinat fra kortet (data-lat/data-lng)."""
    links = sorted({l for l in re.findall(r'href="(https://www\.vordingborg\.com/butik/[a-z0-9-]+)"',
                                          _text(VORDINGBORG_URL)) if not _VORDINGBORG_UDEN.search(l)})

    def side(h, u):
        g = re.search(r'itemprop="streetAddress"[^>]*>([^<]+)', h)
        pn = re.search(r'itemprop="postalCode"[^>]*>([^<]+)', h)
        by = re.search(r'itemprop="addressLocality"[^>]*>([^<]+)', h)
        ko = re.search(r'data-lat="([\d.]+)"\s+data-lng="([\d.]+)"', h)
        if not (g and pn):
            raise ValueError(f'ingen adresse paa {u}')
        lat, lon = _dk_koord(*ko.groups()) if ko else (None, None)
        by_ = _ren(by.group(1) if by else '')
        return {'brand': 'Vordingborg Køkkenet', 'name': f'Vordingborg Køkkenet {by_}'.strip(),
                'street': _gade_ren(g.group(1)), 'postnr': _dk_postnr(pn.group(1)), 'by': _ren(by.group(1) if by else ''),
                'lat': lat, 'lon': lon}
    out = [r for r in _pages(links, side, workers=4) if r['postnr']]
    return _ret_kildefejl(_med_dar_punkt(_forventet('vordingborg', out, VORDINGBORG_FORVENTET), 'vordingborg'))


DESIGNA_URL = 'https://designa.dk/butikker/'
DESIGNA_FORVENTET = (18, 32)       # 17-11-2026: 24 danske (+ 3 paa Færøerne og 1 i Grønland, som udelades)


def designa():
    """Designa: window.shopData paa butiksoversigten (navn, adresse, postnr, by og koordinat). Adressefeltet har
    nogle gange postnr og by med ('Maigårdsvej 11 B 9900 Frederikshavn'); de klippes af."""
    h = _text(DESIGNA_URL)
    m = re.search(r'window\.shopData\s*=\s*\[', h)
    if not m:
        raise RuntimeError('designa: window.shopData findes ikke - siden er lagt om')
    out = []
    for s in json.loads(_balanced(h, m.end() - 1, '[', ']')):
        pn = _dk_postnr(s.get('zipCode'))
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        if not pn or lat is None:
            continue
        gade = re.sub(r'\s*\b%s\b.*$' % re.escape(pn), '', _ren(s.get('address')))
        out.append({'brand': 'Designa', 'name': _ren(s.get('name')), 'street': _gade_ren(gade), 'postnr': pn,
                    'by': _ren(s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_forventet('designa', out, DESIGNA_FORVENTET))


AUBO_URL = 'https://aubo.dk/find-forhandler/'
AUBO_FORVENTET = (16, 30)          # 17-11-2026: 22 danske (+ Båstad, Tórshavn og Vágur, som udelades)


def aubo():
    """AUBO Køkken & Bad: kortets markoerer paa find-forhandler (koordinat, by og link) og forhandlersiden, hvor
    adressen staar under 'Adresse' ('Løversysselvej 2E / DK-7100, Vejle'). Markoerer uden for Danmark udelades."""
    mk = []
    for blok in re.findall(r'<div class="marker"(.*?)Se forhandlerside', _text(AUBO_URL), re.S):
        la, lo = re.search(r'data-lat="([^"]+)"', blok), re.search(r'data-lng="([^"]+)"', blok)
        link = re.search(r'href="(https://aubo\.dk/find-forhandler/[a-z0-9-]+/)"', blok)
        lat, lon = _dk_koord(la and la.group(1), lo and lo.group(1))
        if lat is not None and link:
            mk.append((link.group(1), lat, lon))
    pr = dict((u, (la, lo)) for u, la, lo in mk)

    def side(h, u):
        linjer = _tekstlinjer(h)
        adr = _adresse_efter(linjer, 'Adresse')
        if not adr:
            # Båstad ligger inden for DK-boksen (56,4 N, 12,8 Ø), men forhandlersiden siger 'SE-269 36, Båstad'.
            if any(re.search(r'\b(?:SE|FO)-?\s*\d{3}|\bSverige\b|Færøerne|Føroyar', l) for l in linjer):
                return None
            raise ValueError(f'ingen adresse paa {u}')
        t = re.search(r'<h1[^>]*>\s*([^<]+)', h)
        return {'brand': 'AUBO Køkken & Bad', 'name': _ren(t.group(1)) if t else '', 'street': adr[0],
                'postnr': adr[1], 'by': adr[2], 'lat': pr[u][0], 'lon': pr[u][1]}
    out = _pages(list(pr), side, workers=4)
    return _ret_kildefejl(_forventet('aubo', out, AUBO_FORVENTET))


TVIS_URL = 'https://www.tvis.com/find-butik'
TVIS_FORVENTET = (15, 30)          # 17-11-2026: 21 danske (+ Tórshavn, som udelades)
_NUXT3_TYPER = ('Reactive', 'ShallowReactive', 'Ref', 'ShallowRef', 'EmptyRef', 'EmptyShallowRef')


def _nuxt3(h):
    """Nuxt 3: <script id="__NUXT_DATA__"> er en flad liste, hvor objekter peger paa deres vaerdier med indeks.
    -> (liste, opslag), hvor opslag(i) giver vaerdien i plads i med alle henvisninger loest."""
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    if not m:
        raise ValueError('__NUXT_DATA__ ikke fundet')
    d = json.loads(m.group(1))

    def opslag(i, dybde=0):
        if dybde > 40:
            return None
        v = d[i]
        if isinstance(v, dict):
            return {k: opslag(x, dybde + 1) if isinstance(x, int) else x for k, x in v.items()}
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in _NUXT3_TYPER:
                return opslag(v[1], dybde + 1) if len(v) > 1 and isinstance(v[1], int) else None
            return [opslag(x, dybde + 1) if isinstance(x, int) else x for x in v]
        return v
    return d, opslag


def tvis():
    """Tvis Køkken: butiksfinderens Nuxt-data (navn, adresse og koordinat pr. butik). Kun country 'DK'."""
    d, opslag = _nuxt3(_text(TVIS_URL))
    out = []
    for i, v in enumerate(d):
        if not (isinstance(v, dict) and 'latitude' in v and 'address' in v and 'name' in v):
            continue
        s = opslag(i)
        a = s.get('address') or {}
        if not isinstance(a, dict) or (a.get('country') or '').upper() != 'DK':
            continue
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        out.append({'brand': 'Tvis Køkken', 'name': _ren(s.get('name')), 'street': _gade_ren(a.get('street')),
                    'postnr': _dk_postnr(a.get('zip')), 'by': _ren(a.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('tvis', out, TVIS_FORVENTET), 'tvis'))


def _getcloseststores(rod, brand, spaend, navn, i_anden_butik=None):
    """Invita og uno form (samme platform): /stores/getcloseststores, som butiksfinderen kalder. 'Address' er
    fritekst ('<p>Frederiksborggade 33, 1360 København K</p>', 'uno form Lyngby , Lyngby Hovedgade 82 2800
    Lyngby Denmark'); gaden er det sidste led med et husnummer foran postnummeret."""
    out = []
    for s in _json(rod + '/stores/getcloseststores').get('stores') or []:
        if s.get('HideOnStoreFinderPage'):
            continue
        tekst = _ren(re.sub(r'<[^>]+>', ' ', s.get('Address') or ''))
        if i_anden_butik and i_anden_butik.search(tekst):
            continue                      # shop-in-shop: kaeden siger selv, at stedet er en anden kaedes butik
        m = re.search(r'(?:^|[\s,])(\d{4})\s+([^\d,]+?)(?:\s+Denmark)?\s*$', tekst)
        lat, lon = _dk_koord(s.get('Latitude'), s.get('Longitude'))
        if not m or not _dk_postnr(m.group(1)) or lat is None:
            continue
        foer = tekst[:m.start(1)].strip(' ,')
        led = [x.strip() for x in re.split(r',|\s-\s', foer) if re.search(r'[^\W\d_]{2,}.*\d', x)]
        out.append({'brand': brand, 'name': _ren(s.get('StoreName')), 'street': _gade_ren(led[-1] if led else foer),
                    'postnr': m.group(1), 'by': _ren(m.group(2)), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_forventet(navn, out, spaend))


INVITA_ROD = 'https://www.invita.dk'
INVITA_FORVENTET = (14, 26)        # 17-11-2026: 19
UNOFORM_ROD = 'https://www.unoform.dk'
UNOFORM_FORVENTET = (6, 16)        # 17-11-2026: 11, heraf 2 i HTH Køkkenforum (udelades)


def invita():
    """Invita: butiksfinderens API (se _getcloseststores)."""
    return _getcloseststores(INVITA_ROD, 'Invita', INVITA_FORVENTET, 'invita')


# uno forms liste har to showrooms, hvis adresse begynder med 'HTH Køkkenforum Bornholm' og 'HTH Køkkenforum Hjørring':
# udstillinger i HTH's butikker (samme adresse; CVR har kun HTH's enheder dér). Shop-in-shops taelles ikke (brugerens
# valg 17-11-2026), saa de springes over, og raekkerne er slettet.
UNOFORM_I_ANDEN_BUTIK = re.compile(r'^\s*HTH\b', re.I)


def unoform():
    """uno form: butiksfinderens API (se _getcloseststores), uden showrooms i HTH Køkkenforum (UNOFORM_I_ANDEN_BUTIK)."""
    return _getcloseststores(UNOFORM_ROD, 'uno form', UNOFORM_FORVENTET, 'unoform', UNOFORM_I_ANDEN_BUTIK)


JKE_SITEMAP = 'https://jke-design.com/da/sitemap.xml'
JKE_FORVENTET = (12, 24)           # 17-11-2026: 17


def jke():
    """JKE Design: butikssiderne /da/butikker/<slug> fra sitemappet; hver side har en schema.org-LocalBusiness med
    adresse og koordinat."""
    links = [u for u in _sitemap(JKE_SITEMAP) if re.fullmatch(r'https://jke-design\.com/da/butikker/[a-z0-9-]+', u)]
    out = _pages(links, lambda h, u: _ld_store(h, 'JKE Design'), workers=4)
    for r in out:
        r['street'] = _gade_ren(r['street'])
    return _ret_kildefejl(_med_dar_punkt(_forventet('jke', out, JKE_FORVENTET), 'jke'))


MULTIFORM_URL = 'https://multiform.dk/butikker/'
MULTIFORM_FORVENTET = (5, 14)      # 17-11-2026: 9 danske (+ Antwerpen, Bergen, Forus, Oslo og Malmø)


def multiform():
    """Multiform: forhandlersiderne /forhandler/<by>/ fra butiksoversigten. Adressen staar under 'Adresse'
    ('Søren Frichs Vej 23 A / Aarhus C, DK-8000'); udenlandske forhandlere har intet dansk postnummer og udelades.
    Koordinaten er kortets markoer med samme id som siden (data-id), ellers DAR-opslag."""
    h = _text(MULTIFORM_URL)
    links = sorted(set(re.findall(r'href="(https://multiform\.dk/forhandler/[a-z0-9-]+/)"', h)))

    def side(t, u):
        adr = _adresse_efter(_tekstlinjer(t), 'Adresse', kraev_dk=True)
        if not adr:
            if any(re.search(r'\bDK-?\s*\d{4}\b', l) for l in _tekstlinjer(t)):
                raise ValueError(f'dansk forhandler uden laesbar adresse paa {u}')
            return None                   # udenlandsk forhandler ('Antwerpen, 2000', 'Malmö, SV-211 19')
        by = u.rstrip('/').rsplit('/', 1)[-1]
        return {'brand': 'Multiform', 'name': '', 'street': adr[0], 'postnr': adr[1], 'by': adr[2],
                'lat': None, 'lon': None, '_slug': by}
    out = _pages(links, side, workers=4)
    for r in out:
        r['name'] = 'Multiform ' + r['by'].split()[0] if r['by'] else 'Multiform'
        r.pop('_slug', None)
    return _ret_kildefejl(_med_dar_punkt(_forventet('multiform', out, MULTIFORM_FORVENTET), 'multiform'))


# ---- Tank: Oles Olie (Fyn og Langeland)

OLESOLIE_URL = 'https://olesolie.dk/tankstationer.aspx'
OLESOLIE_ROD = 'https://olesolie.dk'
OLESOLIE_FORVENTET = (6, 12)       # 17-11-2026: 8 tankstationer


def _olesolie_naal(h):
    """Pinnen i 'Find vej'-linket: stedets naal er den SIDSTE '!3d..!4d..' i linket, ikke '@' (kortudsnittets midte,
    som vores Håstrup-raekke staar paa). Brenderups link er brudt HTML (attributter delt), saa hele <a>-tagget
    soeges. -> (lat, lon) eller (None, None)."""
    m = re.search(r'<a\b([^>]*)>\s*Find vej', h)
    naale = re.findall(r'!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)', m.group(1)) if m else []
    return _dk_koord(*naale[-1]) if naale else (None, None)


def oles_olie():
    """Oles Olie: tankstationssiderne linket fra tankstationer.aspx. Adressen er overskriften 'Tankstation –
    <vej nr>, <postnr> <by>', koordinaten 'Find vej'-linkets naal (ellers DAR). To sider kan vise samme station
    ('oemosevej-1' og 'oemosevej-4', 'rugaardsvej-198-5464' og '-6535-branderup'); de slaas sammen paa adressen.
    Kildens egne fejl: Håstrup staar som 'Bygade 50, 5662 Håstrup' (vejen hedder Bygaden, postnr 5600), Gudme
    som '5854' - posten bruges paa naalen, og navnet tages fra byen i overskriften."""
    links = sorted(set(re.findall(r'href="(/tankstationer/[a-z0-9-]+\.aspx)"', _text(OLESOLIE_URL))))

    def side(h, u):
        m = re.search(r'Tankstation\s*(?:–|-|&ndash;)\s*(?:<[^>]+>\s*)*([^<]+)', h)
        adr = _ren(m.group(1)) if m else ''
        a = re.match(r'^(.+?),\s*(\d{4})\s+(.+)$', adr)
        if not a:
            raise ValueError(f'ingen adresse paa {u}')
        lat, lon = _olesolie_naal(h)
        return {'brand': 'Oles Olie', 'name': '', 'street': _gade_ren(a.group(1)), 'postnr': a.group(2),
                'by': _ren(a.group(3)), 'lat': lat, 'lon': lon, 'lastbil': ''}
    sete, out = set(), []
    for r in _pages([OLESOLIE_ROD + l for l in links], side, workers=2):
        k = (r['street'].lower(), r['postnr'])
        if k not in sete:
            sete.add(k)
            out.append(r)
    byer = _collections.Counter(r['by'] for r in out)
    for r in out:
        vej = re.sub(r'\s*\d.*$', '', r['street'])
        r['name'] = f"Oles Olie {r['by']}" + (f' ({vej})' if byer[r['by']] > 1 else '')
        if not _dk_postnr(r['postnr']):
            r['postnr'] = ''
    return _ret_kildefejl(_med_dar_punkt(_forventet('oles_olie', out, OLESOLIE_FORVENTET), 'oles_olie'))


# ---- Dagligvarer: Billigblomst

BILLIGBLOMST_URL = 'https://www.billigblomst.dk/find-os-her'
BILLIGBLOMST_FORVENTET = (8, 16)   # 17-11-2026: 11


def billigblomst():
    """Billigblomst: butiksoversigtens __CONTENT_CACHE (page.stores: navn, adresse, postnr, by og 'latlng')."""
    h = _text(BILLIGBLOMST_URL)
    m = re.search(r'"stores"\s*:\s*\[', h)
    if not m:
        raise RuntimeError('billigblomst: "stores" findes ikke paa siden - den er lagt om')
    out = []
    for s in json.loads(_balanced(h, m.end() - 1, '[', ']')):
        ll = [x.strip() for x in str(s.get('latlng') or '').split(',')]
        lat, lon = _dk_koord(*ll) if len(ll) == 2 else (None, None)
        out.append({'brand': 'Billigblomst', 'name': _ren(s.get('name')), 'street': _gade_ren(s.get('address')),
                    'postnr': _dk_postnr(s.get('postalCode')), 'by': _ren(s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('billigblomst', out, BILLIGBLOMST_FORVENTET), 'billigblomst'))


# ---- Udvalgsvarer: Bestseller-maerkerne. Lagene kom fra OSM; maerkernes egne lister havde 17-11-2026 264 butikker mod
#      vores 124. Tre platforme: et JSON-API (ONLY, Vero Moda, Jack & Jones, ONLY & SONS), Salesforce-butiksfinderen
#      med data-locations (PIECES, VILA, NAME IT) og Next.js (SELECTED).

BESTSELLER_API = {   # maerke: (domaene, forventet antal danske butikker; 17-11-2026)
    'ONLY': ('www.only.com', (55, 95)),                 # 73
    'Vero Moda': ('www.veromoda.com', (30, 55)),        # 41
    'Jack & Jones': ('www.jackjones.com', (28, 52)),    # 39
    'ONLY & SONS': ('www.onlyandsons.com', (2, 10)),    # 5
}
BESTSELLER_SFCC = {  # maerke: (butiksfinder, forventet; 17-11-2026)
    'PIECES': ('https://www.pieces.com/da-dk/stores', (18, 40)),      # 28
    'VILA': ('https://www.vila.com/da-dk/stores', (4, 12)),           # 7
    'NAME IT': ('https://www.nameit.com/da-dk/stores', (40, 70)),     # 55
}
SELECTED_URL = 'https://www.selected.com/da-dk/stores'
SELECTED_FORVENTET = (5, 14)       # 17-11-2026: 8 egne butikker (+ 8 shop-in-shops i Magasin og Salling)
# Shop-in-shops i stormagasinerne er ikke selvstaendige butikker og taelles ikke (brugerens valg 17-11-2026: en butik
# inde i en anden kaedes butik er en del af den, og den ville ellers taelle samme forretning to gange i
# omraadeanalysen). Kun SELECTED har dem 17-11-2026.
_SHOP_IN_SHOP = re.compile(r'(?i)^(?:salling|magasin|illum|bilka|føtex|foetex)\b')


def _bestseller_navn(brand, navn):
    """'Aarhus - Bruuns Galleri' -> 'ONLY Aarhus Bruuns Galleri' (vores raekker: '<maerke> <sted>')."""
    navn = re.sub(r'^(?:only ?& ?sons|only|vero moda|jack ?& ?jones|pieces|vila|name it|selected)\b\s*(?:/\s*)?', '',
                  _ren(navn), flags=re.I)
    return f"{brand} {' '.join(navn.replace(' - ', ' ').split())}".strip()


def _bestseller_api(brand):
    """/api/stores/da-dk?allStores=true (maerkets butiksfinder kalder samme adresse): navn, gade, postnr, by og
    koordinat pr. butik."""
    domaene, spaend = BESTSELLER_API[brand]
    out = []
    for s in _json(f'https://{domaene}/api/stores/da-dk?allStores=true'):
        a = s.get('address') or {}
        if (a.get('countryCode') or 'DNK').upper() not in ('DNK', 'DK'):
            continue
        lat, lon = _dk_koord(a.get('latitude'), a.get('longitude'))
        out.append({'brand': brand, 'name': _bestseller_navn(brand, s.get('name')),
                    'street': _gade_ren(a.get('street')), 'postnr': _dk_postnr(a.get('postalCode')),
                    'by': _ren(a.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet(brand, out, spaend), brand))


def _bestseller_sfcc(brand):
    """Butiksfinderens data-locations (navn, koordinat, landekode og en infoboks med adressen:
    'Pieces / København K - Vimmelskaftet | Vimmelskaftet 34 | 1161 | København K | +45 ...')."""
    url, spaend = BESTSELLER_SFCC[brand]
    m = re.search(r'data-locations="([^"]*)"', _text(url))
    if not m:
        raise RuntimeError(f'{brand}: data-locations findes ikke - butiksfinderen er lagt om')
    out = []
    for s in json.loads(_html.unescape(m.group(1))):
        if (s.get('countryCode') or '').upper() != 'DK':
            continue
        felter = [x.strip() for x in re.sub(r'<[^>]+>', '\n', _html.unescape(s.get('infoWindowHtml') or '')).splitlines()
                  if x.strip()]
        i = next((k for k, x in enumerate(felter) if _dk_postnr(x)), None)
        gade = felter[i - 1] if i else ''
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        out.append({'brand': brand, 'name': _bestseller_navn(brand, s.get('name')), 'street': _gade_ren(gade),
                    'postnr': felter[i] if i is not None else '', 'by': felter[i + 1] if i is not None and i + 1 < len(felter) else '',
                    'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet(brand, out, spaend), brand))


def only():
    return _bestseller_api('ONLY')


def veromoda():
    return _bestseller_api('Vero Moda')


def jackjones():
    return _bestseller_api('Jack & Jones')


def onlyandsons():
    return _bestseller_api('ONLY & SONS')


def pieces():
    return _bestseller_sfcc('PIECES')


def vila():
    return _bestseller_sfcc('VILA')


def nameit():
    return _bestseller_sfcc('NAME IT')


def selected():
    """SELECTED: butiksfinderens Next.js-data ("stores": navn, adresse, postnr, by og koordinat). Shop-in-shops i
    Magasin og Salling udelades (se _SHOP_IN_SHOP)."""
    f = _flight(_text(SELECTED_URL))
    m = re.search(r'"stores"\s*:\s*\[', f)
    if not m:
        raise RuntimeError('selected: "stores" findes ikke - siden er lagt om')
    out = []
    for s in json.loads(_balanced(f, m.end() - 1, '[', ']')):
        if _SHOP_IN_SHOP.search(_ren(s.get('name'))):
            continue
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        out.append({'brand': 'SELECTED', 'name': _bestseller_navn('SELECTED', s.get('name')),
                    'street': _gade_ren(s.get('address')), 'postnr': _dk_postnr(s.get('postalCode')),
                    'by': _ren(s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('selected', out, SELECTED_FORVENTET), 'selected'))


# ================================================================ TRIN 2 MOD UGENTLIG DAEKNING (17-11-2026)
# Udvalgsvarekaeder, der hidtil kom fra OSM eller var holdt op mod kaedens liste én gang (ANA_IKKE_AJOUR_LAG i
# kort_soeg.html). Samme form og samme vagter som trin 1 (_forventet, _med_dar_punkt, KILDEFEJL).
#
# IKKE MED (17-11-2026), fordi kaeden ikke lader os hente listen. Robots og spaerrer respekteres; der er ingen omvej:
#   * McDonald's og H&M: Akamai svarer 403 paa alt, ogsaa robots.txt (www.mcdonalds.com, www2.hm.com, www.hm.com,
#     api.storelocator.hmgroup.tech).
#   * Louis Nielsen: Cloudflares browsertjek paa alt undtagen robots.txt; Tjek-listen er foraeldet (se _tjek).
#   * Joe & The Juice: robots.txt tillader kun navngivne soegemaskiner og forbyder anden automatisk adgang uden
#     skriftlig tilladelse (it-support@joejuice.com).
#   * Elgigantens egen side har Vercels browsertjek; kaedens liste hentes i stedet fra Tjek (se elgiganten()).

# Kaedernes egne naale, der staar forkert (17-11-2026, foerste koersel; adressen er afgjort med CVR som anden kilde,
# REFRESH_LOG 17-11-2026 (5)). Elgiganten: Tjek's naal for Vestergårdsvej 26 er en adresse uden butik (CVR: ELGIGANTEN
# Næstved, P 1002906863, paa Vestergårdsvej 58; Teslas proevekoerselsside siger ogsaa 58); for Over Bølgen 23A staar
# naalen 157 m fra adressepunktet; Lygten 2L (flyttet ind i Nørrebro Bycenter 03-07-2026) har stadig naalen paa den gamle
# adresse Nørrebrogade 231. Intersport: finderens tekst er rigtig (CVR), men naalen staar ved den gamle eller en
# nabo-adresse (Kalundborg 2,8 km paa Kordilgade 53, Esbjerg 144 m, Hvide Sande 159 m, Rønne 139 m). Rettet til DAR's punkt.
KILDEFEJL.update({
    ('Elgiganten', 'vestergårdsvej 26'): {'street': 'Vestergårdsvej 58', 'lat': 55.254979, 'lon': 11.796431},
    ('Elgiganten', 'over bølgen 23a'): {'lat': 55.597705, 'lon': 12.330846},
    ('Elgiganten', 'lygten 2l'): {'lat': 55.702796, 'lon': 12.538034},
    ('Intersport', 'stejlhøj 34'): {'lat': 55.676752, 'lon': 11.136638},
    ('Intersport', 'kongensgade 52'): {'lat': 55.466067, 'lon': 8.450735},
    ('Intersport', 'strandgade 7'): {'lat': 55.998961, 'lon': 8.125722},
    ('Intersport', 'snellemark 36'): {'lat': 55.101284, 'lon': 14.698124},
})

SOSTRENEGRENE_URL = 'https://sostrenegrene.com/umbraco/api/store/search?latitude=56.0&longitude=10.5'
SOSTRENEGRENE_FORVENTET = (42, 64)     # 17-11-2026: 52


def sostrenegrene():
    """Søstrene Grenes egen butikssoegning (sidens 'Find butik' kalder /umbraco/api/store/search med brugerens
    position). Svaret har ALLE markedets butikker sorteret efter afstand (52 fra Frederikshavn, Rønne og København,
    17-11-2026). Adressen er '[center, ]gade nr, postnr by'; navnet 'sted, by' ('Bruuns Galleri, Aarhus')."""
    j = _json(SOSTRENEGRENE_URL)
    st = j.get('stores') if isinstance(j, dict) else None
    if not isinstance(st, list):
        raise RuntimeError(f'sostrenegrene: uventet svar {str(j)[:200]}')
    out = []
    for x in st:
        s = (x or {}).get('store') or {}
        if (s.get('country') or '').strip().lower() != 'dk':
            continue
        led = [p.strip() for p in _ren(s.get('address')).split(',') if p.strip()]
        pn, by = _pn_by(led[-1]) if led else ('', '')
        loc = s.get('location') or {}
        lat, lon = _dk_koord(loc.get('latitude'), loc.get('longitude'))
        navn = re.sub(r'(?i)^søstrene grene\s*,?\s*', '', _ren(s.get('name')))
        out.append({'brand': 'Søstrene Grene', 'name': f'Søstrene Grene {navn}'.strip(),
                    'street': _vej_nr(', '.join(led[:-1])), 'postnr': pn, 'by': by, 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('sostrenegrene', out, SOSTRENEGRENE_FORVENTET), 'sostrenegrene'))


LANDOGFRITID_URL = 'https://www.landogfritid.dk/api/v1/salesoffices/get'
LANDOGFRITID_FORVENTET = (30, 46)      # 17-11-2026: 37 (36 Land & Fritid + DLG Landbutik Vaarst)


def landogfritid():
    """Land & Fritids butikskort (alpha.googlemap.js henter window.Locations.GetSaleoffices): titel, adresse, postnr,
    by og koordinat. Titlen er 'Land & Fritid - Fredensborg' eller 'Åkirkeby - Land & Fritid'; Vaarst hedder
    'Vaarst - DLG Landbutik' (landbutik med begraenset sortiment) og staar under sit eget maerke som hos os."""
    j = _json(LANDOGFRITID_URL)
    if not isinstance(j, list):
        raise RuntimeError(f'landogfritid: uventet svar {str(j)[:200]}')
    out = []
    for s in j:
        titel = _ren(s.get('Title'))
        brand = 'DLG Landbutik' if re.search(r'(?i)\bdlg\s+landbutik\b', titel) else 'Land & Fritid'
        sted = re.sub(r'(?i)\s*-?\s*(?:land\s*&\s*fritid|dlg\s+landbutik)\s*-?\s*', ' ', titel)
        sted = re.sub(r'(?i)\s+samt\s+outlet$', '', ' '.join(sted.split()).strip(' -'))
        by = _ren(s.get('City'))
        by = by[:1].upper() + by[1:] if by.islower() else by
        lat, lon = _dk_koord(s.get('Latitude'), s.get('Longitude'))
        out.append({'brand': brand, 'name': f'{brand} {sted}'.strip(), 'street': _vej_nr(s.get('Address')),
                    'postnr': _dk_postnr(s.get('Zipcode')), 'by': by, 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('landogfritid', out, LANDOGFRITID_FORVENTET), 'landogfritid'))


SKECHERS_URL = 'https://stockist.co/api/v1/u14017/locations/all'   # skechers.dk/pages/find-forhandler (Stockist)
SKECHERS_FORVENTET = (26, 42)          # 17-11-2026: 33


def skechers():
    """Skechers' butiksfinder er en Stockist-widget (tag u14017); /locations/all er widgetens egen liste: navn, gade,
    postnr, by og koordinat. Gaden har ofte enhed eller etage efter nummeret ('Skovvangen 42 Lokale 1-017')."""
    j = _json(SKECHERS_URL)
    if not isinstance(j, list):
        raise RuntimeError(f'skechers: uventet svar {str(j)[:200]}')
    out = []
    for s in j:
        if _ren(s.get('country')).lower() not in ('danmark', 'denmark', 'dk'):
            continue
        navn = _ren(s.get('name'))
        navn = navn if navn.lower().startswith('skechers') else f'Skechers {navn}'
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        out.append({'brand': 'Skechers', 'name': navn, 'street': _vej_nr(_gade_ren(s.get('address_line_1'))),
                    'postnr': _dk_postnr(s.get('postal_code')), 'by': _ren(s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('skechers', out, SKECHERS_FORVENTET), 'skechers'))


ELGIGANTEN_TJEK = 'c35es'              # Elgiganten paa Tjek/eTilbudsavis (squid-api.tjek.com/v2/dealers, 17-11-2026)
ELGIGANTEN_FORVENTET = (40, 60)        # 17-11-2026: 49 butikker (+ lageret i Tilst, 'Lukket for kundebesøg')


def elgiganten():
    """Elgiganten fra Tjek, som kaeden selv fodrer (elgiganten.dk har Vercels browsertjek foran alt, ogsaa
    robots.txt). Efterproevet 17-11-2026: 48 af Tjek's 49 butikker staar hos os inden for 160 m (det sidste er
    Naestved, se KILDEFEJL), og listen er ryddet op (lageret i Tilst staar som 'Lukket for kundebesøg' og udelades).
    Tjek kalder butikkerne 'Elgiganten' eller 'Elgiganten DK'; navnet bliver 'Elgiganten <by>'."""
    rows = _tjek(ELGIGANTEN_TJEK, 'Elgiganten', forventet=ELGIGANTEN_FORVENTET, prefiks='Elgiganten',
                 behold=lambda s: not re.search(r'(?i)\blukket\b', (s.get('street') or '') + ' ' + (s.get('name') or '')))
    for r in rows:
        r['name'] = f"Elgiganten {r['by']}".strip()
    return rows


INTERSPORT_FINDER_URL = 'https://intersport.dk/pages/butikker'
INTERSPORT_KAMPAGNE_URL = 'https://intersport.dk/pages/udvalgte-intersport-butikker'
INTERSPORT_FINDER_FORVENTET = (12, 26)     # 17-11-2026: 18
INTERSPORT_KAMPAGNE_FORVENTET = (24, 40)   # 17-11-2026: 32
# Intersport har to butiksgrupper paa egen side (REFRESH_LOG 30-09-2026): finderen med adresse og koordinat og
# kaedens kampagneside, der kun har navne. Kampagnesidens butikker fik deres adresse 30-09-2026 med to kilder hver
# (kampagnelisten + centrets butiksside, kaedens eventkalender eller en aktiv CVR-P-enhed); den staar her. Hver uge
# bekraefter kampagnesiden, at butikken stadig er der. None = butikken staar ogsaa i finderen (med adresse).
# Et navn, der ikke staar her, kommer med uden koordinat og meldes i rapporten (ny butik eller nyt navn).
INTERSPORT_KAMPAGNE = {
    'INTERSPORT Aalborg': ('INTERSPORT Aalborg', 'Vandmanden 5A', '9200', 'Aalborg SV', 57.003511, 9.872792),
    'INTERSPORT Aarhus': ('INTERSPORT Aarhus', 'Ryesgade 25', '8000', 'Aarhus C', 56.151825, 10.205165),
    'INTERSPORT Amagercentret': ('INTERSPORT Amagercentret', 'Reberbanegade 3', '2300', 'København S', 55.662829, 12.603788),
    'INTERSPORT Assens': ('INTERSPORT Assens', 'Østergade 22', '5610', 'Assens', 55.269858, 9.895092),
    'INTERSPORT Ballerup': ('INTERSPORT Ballerup', 'Ballerup-Centret 2', '2750', 'Ballerup', 55.728983, 12.355854),
    'INTERSPORT Birkerød': ('INTERSPORT Birkerød', 'Hovedgaden 30A', '3460', 'Birkerød', 55.841608, 12.431750),
    'INTERSPORT City2 - Taastrup': ('INTERSPORT City2 Taastrup', 'Cityringen 22', '2630', 'Taastrup', 55.643376, 12.275873),
    'INTERSPORT Faaborg': ('INTERSPORT Faaborg', 'Torvegade 12', '5600', 'Faaborg', 55.095456, 10.241531),
    'INTERSPORT Fredericia': ('INTERSPORT Fredericia', 'Vejlevej 108', '7000', 'Fredericia', 55.568240, 9.697851),
    'INTERSPORT Frederiksberg': ('INTERSPORT Frederiksberg', 'Falkoner Alle 21', '2000', 'Frederiksberg', 55.681463, 12.534059),
    'INTERSPORT Frederiksværk': ('INTERSPORT Frederiksværk', 'Nørregade 38', '3300', 'Frederiksværk', 55.975794, 12.019567),
    'INTERSPORT Glostrup': ('INTERSPORT Glostrup', 'Glostrup Shoppingcenter 101', '2600', 'Glostrup', 55.665431, 12.398745),
    'INTERSPORT Greve - Waves': ('INTERSPORT Greve Waves', 'Over Bølgen 10', '2670', 'Greve', 55.597953, 12.328909),
    'INTERSPORT Helsingør': ('INTERSPORT Helsingør', 'Stürups Plads 1', '3000', 'Helsingør', 56.032594, 12.608086),
    'INTERSPORT Herning': ('INTERSPORT Herning', 'Absalonsvej 2', '7400', 'Herning', 56.134026, 8.999686),
    'INTERSPORT Hillerød': ('INTERSPORT Hillerød', 'Slotsarkaderne 55', '3400', 'Hillerød', 55.927969, 12.298664),
    'INTERSPORT Køge': None,
    'INTERSPORT Lyngby': ('INTERSPORT Lyngby', 'Klampenborgvej 232', '2800', 'Kongens Lyngby', 55.771435, 12.506276),
    'INTERSPORT Middelfart': ('INTERSPORT Middelfart', 'Algade 69B', '5500', 'Middelfart', 55.505014, 9.733773),
    'INTERSPORT Næstved City': None,           # = finderens 'Næstved Hjultorv' (CVR: Seiffert Sport ApS, Hjultorv 9)
    'INTERSPORT Næstved Storcenter': None,
    'INTERSPORT Odense C': ('INTERSPORT Odense C', 'Vestergade 71', '5000', 'Odense C', 55.394626, 10.382309),
    'INTERSPORT Otterup': ('INTERSPORT Otterup', 'Søndergade 23', '5450', 'Otterup', 55.513048, 10.398700),
    'INTERSPORT Randers City': ('INTERSPORT Randers City', 'Brødregade 21', '8900', 'Randers C', 56.459010, 10.037902),
    'INTERSPORT Randers Storcenter': ('INTERSPORT Randers Storcenter', 'Merkurvej 55', '8960', 'Randers SØ', 56.429670, 10.063987),
    'INTERSPORT Rosengaardcentret - Odense': ('INTERSPORT Rosengårdcentret', 'Ørbækvej 75', '5220', 'Odense SØ', 55.382488, 10.428085),
    'INTERSPORT Rødovre': ('INTERSPORT Rødovre', 'Rødovre Centrum 1C', '2610', 'Rødovre', 55.679681, 12.454970),
    'INTERSPORT Silkeborg': ('INTERSPORT Silkeborg', 'Viborgvej 19', '8600', 'Silkeborg', 56.184970, 9.541786),
    # 'Slagelse' er finderens 'Vestsjællands Centret' ELLER Seiffert Sports anden butik, Rådhuspladsen 7 (CVR-P
    # 1025751406, aktiv); uafklaret 17-11-2026 (AABNE_PUNKTER). None holder alt som foer: ingen ny raekke, ingen lukning.
    'INTERSPORT Slagelse': None,
    'INTERSPORT Stege': None,
    'INTERSPORT Tarup Centret - Odense': ('INTERSPORT Tarup Centret Odense', 'Rugvang 36', '5210', 'Odense NV', 55.409825, 10.339232),
    'INTERSPORT Thisted': ('INTERSPORT Thisted', 'Vestergade 6A', '7700', 'Thisted', 56.954981, 8.689818),
}


def _intersport_kampagnenavne(h):
    """Navnene under 'Følgende INTERSPORT-butikker er en del af kampagnen.' (én linje pr. butik, til 'Kontakt os')."""
    linjer = _tekstlinjer(h)
    i = next((k for k, l in enumerate(linjer) if re.match(r'(?i)^følgende intersport-butikker\b', l)), None)
    if i is None:
        raise RuntimeError('intersport: kampagnesidens liste findes ikke - siden er lagt om')
    navne = []
    for l in linjer[i + 1:]:
        if not re.match(r'^INTERSPORT\s+\S', l):
            break
        navne.append(l)
    return navne


def intersport():
    """Finderen (Shopify, <script id="map-data">: navn, adresse, postnr, by, koordinat med komma eller punktum) plus
    kampagnesidens navne (INTERSPORT_KAMPAGNE). Begge sider skal svare; ellers rejses en fejl og intet meldes lukket."""
    h = _text(INTERSPORT_FINDER_URL)
    m = re.search(r'<script id="map-data" type="application/json">(.*?)</script>', h, re.S)
    if not m:
        raise RuntimeError('intersport: finderens map-data findes ikke - siden er lagt om')
    out = []
    for s in json.loads(m.group(1)).get('locations') or []:
        if _SHOP_IN_SHOP.search(re.sub(r'(?i)^intersport\s+', '', _ren(s.get('name')))):
            continue                     # 'INTERSPORT Magasin Kongens Nytorv': shop-in-shop (taelles ikke)
        a = s.get('address') or {}
        lat, lon = _dk_koord(str(a.get('latitude') or '').replace(',', '.'), str(a.get('longitude') or '').replace(',', '.'))
        out.append({'brand': 'Intersport', 'name': _ren(s.get('name')), 'street': _vej_nr(_gade_ren(a.get('address1'))),
                    'postnr': _dk_postnr(a.get('postal_code')), 'by': _ren(a.get('city')), 'lat': lat, 'lon': lon})
    _forventet('intersport (finderen)', out, INTERSPORT_FINDER_FORVENTET)
    navne = _forventet('intersport (kampagnesiden)', _intersport_kampagnenavne(_text(INTERSPORT_KAMPAGNE_URL)),
                       INTERSPORT_KAMPAGNE_FORVENTET)
    for n in navne:
        if n in INTERSPORT_KAMPAGNE and INTERSPORT_KAMPAGNE[n] is None:
            continue
        v = INTERSPORT_KAMPAGNE.get(n)
        out.append({'brand': 'Intersport', 'name': v[0] if v else n, 'street': v[1] if v else '',
                    'postnr': v[2] if v else '', 'by': v[3] if v else '',
                    'lat': v[4] if v else None, 'lon': v[5] if v else None})
    return _ret_kildefejl(_med_dar_punkt(_uniq(out), 'intersport'))


# ================================================================ TRIN 2B (18-11-2026)
# Fire kaeder mere fra ANA_IKKE_AJOUR_LAG: Flying Tiger Copenhagen (Tjek), SENG, Biltema og Sports World (egne sider).
# Samme form og vagter som trin 1 og 2. Bynavnet til nye raekker tages fra DAR's postnummerliste, ikke fra kilden
# (SENG skriver 'Glostrup' ved 2605 Brøndby, Biltema 'Randers' ved 8960 Randers SØ, Sports World 'Horsholm').
#
# IKKE MED (18-11-2026):
#   * Ecco: dk.ecco.com svarer 429 allerede paa robots.txt (regnes som forbud); www.ecco.com/dk/da er en 404-side.
#   * Deichmann: butiksfinderen henter listen fra api.deichmann.com, som kraever appens sessionsnoegler (X-Charybdis og
#     Bearer); uden dem svarer API'et 400. Dem efterligner vi ikke. Butikssiderne staar ikke i sitemappet.
#   * Flying Tigers egen butiksfinder (flyingtiger.com/da-dk/pages/store-locator) er en Uberall-widget med en noegle;
#     listen hentes i stedet fra Tjek, som kaeden selv fodrer (efterproevet mod CVR, se flyingtiger()).

# Sports World Holstebro: kaedens tekst er 'Lavhedevej 50' (2 km nord for byen, ingen CVR-enhed dér), men naalen staar
# 4 m fra Nørregade 1, hvor CVR har SPORT MASTER Holstebro (P 1003420915, Sportmaster Danmark ApS). Rettet til
# Nørregade 1 og DAR-punktet (REFRESH_LOG 18-11-2026).
KILDEFEJL.update({
    ('Sports World', 'lavhedevej 50'): {'street': 'Nørregade 1', 'lat': 56.358421, 'lon': 8.616991},
})


def _postnrnavn(pn, kilde_by=''):
    """Postnr -> DAR's navn ('2605' -> 'Brøndby'); kildens bynavn, hvis postnummeret ikke findes."""
    import dawa
    return dawa.postnumre().get(pn) or _ren(kilde_by)


FLYINGTIGER_TJEK = 'jH70PJ'           # Flying Tiger Copenhagen paa Tjek/eTilbudsavis (squid-api.tjek.com/v2/dealers)
FLYINGTIGER_FORVENTET = (26, 42)      # 18-11-2026: 33


def flyingtiger():
    """Flying Tiger Copenhagen fra Tjek, som kaeden selv fodrer. Efterproevet 18-11-2026: Tjek's 33 butikker er de
    samme 33 som Zebra A/S' (CVR 15690488) aktive butiksenheder (foruden hovedkontoret paa Strandgade og lageret i
    Greve), og alle 33 staar hos os paa 0 m. Tjek kalder hver butik 'Flying Tiger Copenhagen'; navnet bliver
    'Flying Tiger Copenhagen <by>' som hos os (Tjek's by er 'København' for alle koebenhavnske postnumre)."""
    rows = _tjek(FLYINGTIGER_TJEK, 'Flying Tiger Copenhagen', forventet=FLYINGTIGER_FORVENTET,
                 prefiks='Flying Tiger Copenhagen')
    for r in rows:
        r['name'] = f"Flying Tiger Copenhagen {r['by']}".strip()
    return rows


SENG_URL = 'https://www.seng.dk/butikker'
SENG_FORVENTET = (22, 34)             # 18-11-2026: 28


def seng():
    """SENG's butiksoversigt: siden har listen som JSON ('"stores":[{"id","name1","address1","city","postalCode",
    ...,"url"}]') uden koordinater; punktet slaas op i DAR. 'Østerbrogade 124-126' -> 'Østerbrogade 124'."""
    h = _text(SENG_URL)
    i = h.find('"stores":[')
    if i < 0:
        raise RuntimeError('seng: butikslisten ("stores":[...]) findes ikke paa siden - siden er lagt om')
    out = []
    for s in json.loads(_balanced(h, i + len('"stores":'), '[', ']')):
        navn = _ren((s or {}).get('name1'))
        pn = _dk_postnr(s.get('postalCode'))
        if not navn.upper().startswith('SENG') or not pn or _ikke_aaben_endnu(navn):
            continue
        out.append({'brand': 'SENG', 'name': navn, 'street': _vej_nr(_gade_ren(s.get('address1'))), 'postnr': pn,
                    'by': _postnrnavn(pn, s.get('city')), 'lat': None, 'lon': None})
    return _ret_kildefejl(_med_dar_punkt(_forventet('seng', _uniq(out), SENG_FORVENTET), 'seng'))


BILTEMA_URL = 'https://www.biltema.dk/varehuse--abningstider/'
BILTEMA_FORVENTET = (15, 26)          # 18-11-2026: 19


def _biltema_aaben(s, idag=None):
    """Et varehus med en aabningsdato i fremtiden eller en 'åbner'-tekst er ikke aabent endnu. En dato vi ikke kan
    laese regnes som 'ikke aabent' (samme forsigtighed som _aabner_senere)."""
    d = _ren(s.get('openDate'))
    if d:
        m = re.match(r'(\d{4})-(\d{2})-(\d{2})', d)
        if not m:
            return False
        if _datetime.date(*map(int, m.groups())) > (idag or _datetime.date.today()):
            return False
    return not _ikke_aaben_endnu(s.get('openingText') or '')


def biltema():
    """Biltemas varehusside: 'window.storeData = ... [{storeId, name, openDate, openingText, latitude, longitude,
    address, zipCode, city}, ...]' med alle danske varehuse og kaedens koordinat."""
    h = _text(BILTEMA_URL)
    i = h.find('window.storeData')
    j = h.find('[', i) if i >= 0 else -1
    if j < 0:
        raise RuntimeError('biltema: window.storeData findes ikke paa siden - siden er lagt om')
    out = []
    for s in json.loads(_balanced(h, j, '[', ']')):
        pn = _dk_postnr((s or {}).get('zipCode'))
        if not pn or not _biltema_aaben(s):
            continue
        lat, lon = _dk_koord(s.get('latitude'), s.get('longitude'))
        out.append({'brand': 'Biltema', 'name': f"Biltema {_ren(s.get('name'))}".strip(),
                    'street': _vej_nr(_gade_ren(s.get('address'))), 'postnr': pn,
                    'by': _postnrnavn(pn, s.get('city')), 'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('biltema', _uniq(out), BILTEMA_FORVENTET), 'biltema'))


SPORTSWORLD_URL = 'https://www.sportsworld.dk'
SPORTSWORLD_FORVENTET = (8, 18)       # 18-11-2026: 11


def _uden_accenter(s):
    s = s.lower().replace('ø', 'o').replace('æ', 'ae').replace('å', 'aa')
    return {s, s.replace('ae', 'a').replace('aa', 'a')}


def _sportsworld_navn(navn, by):
    """'Sports World Ballerup 2 DK' -> 'Sports World Ballerup'; 'Sports World Herlev - Sports World' -> 'Sports World
    Herlev'; 'Sports World Nykobing SM DK' -> 'Sports World Nykøbing' (kaeden skriver ofte uden æøå; et ord, der uden
    accenter er et ord i DAR's bynavn, faar bynavnets stavning)."""
    n = re.sub(r'(?i)\s+-\s+sports\s+world$', '', _ren(navn))
    n = re.sub(r'(?i)\s+(?:\d+\s+)?(?:sm\s+)?dk$', '', n)
    n = re.sub(r'(?i)^sports\s+world\s*', '', n)
    rigtig = {}
    for o in (by or '').split():
        for f in _uden_accenter(o):
            rigtig.setdefault(f, o)
    ord_ = []
    for o in n.split():
        hit = sorted(_uden_accenter(o) & rigtig.keys())
        ord_.append(rigtig[hit[0]] if hit else o)
    return f"Sports World {' '.join(ord_)}".strip()


def _sportsworld_gade(s):
    """'Ballerup Centret, Baltorpvej 2' -> 'Baltorpvej 2'; 'Herlev Hovedgade, 17' -> 'Herlev Hovedgade 17';
    'RO's Torv 1, St 201' -> 'RO's Torv 1'; 'Over Bolgen 2A 2A' -> 'Over Bolgen 2A'."""
    s = re.sub(r'([^\W\d_]{2,})\s*,\s*(\d+[A-Za-z]?)\b', r'\1 \2', _ren(s))
    return _vej_nr(_gade_ren(s))


def sportsworld():
    """Sports World (tidligere Sportmaster; Frasers Group). /stores/az er kaedens liste over aabne butikker; hver
    butiksside har en schema.org LocalBusiness med adresse og koordinat. /api/ og /pages/ er forbudt i robots.txt og
    bruges ikke. Butikker uden aabningstider er lukkede: Odense SV's side staar stadig (18-11-2026), men med 'Lukket'
    alle ugens dage og uden for A-Å-listen."""
    h = _text(f'{SPORTSWORLD_URL}/stores/az')
    links = sorted(set(re.findall(r'href="(/stores/[^"#?/]+)"', h)) - {'/stores/az'})
    _forventet('sportsworld (A-Å-listen)', links, SPORTSWORLD_FORVENTET)
    out = []
    for link in links:
        side = _text(SPORTSWORLD_URL + urllib.parse.quote(link))
        lb = [x for x in _ldjson(side) if x.get('@type') == 'LocalBusiness']
        if len(lb) != 1:
            raise RuntimeError(f'sportsworld: {link} har {len(lb)} LocalBusiness - siden er lagt om')
        s, a = lb[0], lb[0].get('address') or {}
        if not s.get('openingHours'):
            continue
        pn = _dk_postnr(a.get('postalCode'))
        g = s.get('geo') or {}
        lat, lon = _dk_koord(g.get('latitude'), g.get('longitude'))
        by = _postnrnavn(pn, a.get('addressLocality')) if pn else _ren(a.get('addressLocality'))
        out.append({'brand': 'Sports World', 'name': _sportsworld_navn(s.get('name'), by),
                    'street': _sportsworld_gade(a.get('streetAddress')), 'postnr': pn, 'by': by,
                    'lat': lat, 'lon': lon})
    return _ret_kildefejl(_med_dar_punkt(_forventet('sportsworld', _uniq(out), SPORTSWORLD_FORVENTET), 'sportsworld'))


# ================================================================ TRIN 3 BILMÆRKER (18-11-2026)
# Bilmaerkernes egne forhandlerlister. Brugerens valg 18-11-2026: KUN RAPPORT. En forhandler staar hos os under sin
# gruppe, sit eget navn eller maerket (maerkereglen; Škodas 42 salgssteder staar under 12 navne, kun 7 under 'Škoda'),
# saa refresh_retail holder listerne op mod ALLE bilraekker i pladskraevende paa afstand og tilfoejer intet (se
# refresh_retail.BIL_KAEDER og _bil_tjek). Hver post har 'salg': True for et salgssted (nye biler), False for et rent
# vaerksted; kun salgssteder kan melde en NY FORHANDLER eller holde en raekke under maerkets navn i live.
#
# IKKE MED (18-11-2026): VW (forhandlersoegningen er en app paa dcc.feature-app.io med noegle), Kia (bearer-noegle),
# Audi, Peugeot, Citroën, Opel, Fiat, Mercedes-Benz, BMW, Tesla, Maxus og Porsche (robots.txt), Volvo (403),
# Mitsubishi (454), Mazda (anti-forgery). MG, Honda og Nissan bygger adressen i browseren; BYD, Zeekr, Xpeng og KGM
# har ingen fundet liste; Lexus kraever Toyota Europes API (ikke godkendt).


def _bilpost(brand, navn, gade, pn, by, lat, lon, salg):
    la, lo = _dk_koord(lat, lon)
    return {'brand': brand, 'name': _ren(navn), 'street': _vej_nr(_gade_ren(gade)) if gade else '',
            'postnr': _dk_postnr(str(pn or '').strip()), 'by': _ren(by), 'lat': la, 'lon': lo, 'salg': bool(salg)}


def _dealer_map(h, hvem):
    """<dealer-map :dealers="[...]"> (Semler og Suzuki) -> listen."""
    a = re.search(r'<dealer-map\s+[^>]*?:dealers="([^"]*)"', h)
    if not a:
        raise RuntimeError(f'{hvem}: <dealer-map :dealers> findes ikke paa siden - siden er lagt om')
    return json.loads(_html.unescape(a.group(1)))


# ---- Semler (Škoda, CUPRA, SEAT): forhandlere med departments; 'Salgsafdeling' = salg af nye biler
BIL_SEMLER = {'Škoda': ('https://ww4.skoda.dk/find-forhandler/', (45, 80)),         # 18-11-2026: 61 (42 salg)
              'CUPRA': ('https://www.cupra.dk/forhandlere/kort/', (20, 42)),        # 30 (20 salg)
              'SEAT': ('https://www.seat.dk/forhandlere/kort/', (20, 42))}          # 31 (7 salg)


def _bil_semler(brand):
    url, spaend = BIL_SEMLER[brand]
    out = []
    for x in _dealer_map(_text(url), brand):
        deps = [d for d in (x.get('departments') or []) if isinstance(d, dict)]
        salg = [d for d in deps if (d.get('departmentTypeName') or '').strip() == 'Salgsafdeling']
        for d in (salg or deps[:1]):
            out.append(_bilpost(brand, x.get('name'), d.get('address'), d.get('zipcode'), d.get('city'),
                                d.get('latitude'), d.get('longitude'), bool(salg)))
    return _ret_kildefejl(_forventet(f'bil {brand}', _uniq(out), spaend))


def bil_skoda():
    """Škoda (Semler): ww4.skoda.dk/find-forhandler/ UDEN query (med query er den en anden side)."""
    return _bil_semler('Škoda')


def bil_cupra():
    return _bil_semler('CUPRA')


def bil_seat():
    return _bil_semler('SEAT')


# ---- Suzuki: <dealer-map :dealers> med saleAndService (siden: '74 forhandlere og 78 serviceværksteder')
BIL_SUZUKI_URL = 'https://suzuki.dk/find-forhandler'
BIL_SUZUKI_FORVENTET = (60, 100)       # 18-11-2026: 80 (70 salg)


def bil_suzuki():
    out = []
    for x in _dealer_map(_text(BIL_SUZUKI_URL), 'bil Suzuki'):
        pos = x.get('position') or {}
        out.append(_bilpost('Suzuki', x.get('name'), x.get('address'), x.get('postalCode'), x.get('city'),
                            pos.get('lat'), pos.get('lng'), x.get('saleAndService')))
    return _ret_kildefejl(_forventet('bil Suzuki', _uniq(out), BIL_SUZUKI_FORVENTET))


# ---- Renault og Dacia: __NEXT_DATA__ -> ...basicDealers[] med markerType 'sales' / 'service'
BIL_RENAULT = {'Renault': ('https://www.renault.dk/opdag/find-forhandler', (50, 85)),   # 18-11-2026: 66 (35 sales)
               'Dacia': ('https://www.dacia.dk/opdag/find-forhandler', (48, 82))}       # 64 (5 sales - se nedenfor)


def _bil_renault(brand):
    """Dacia markerer kun 5 af 64 som 'sales' (18-11-2026); resten saelges gennem Renault-forhandlerne. Flaget bruges,
    som kaeden saetter det, saa Dacias liste kan kun bekraefte de fem."""
    url, spaend = BIL_RENAULT[brand]
    lister = []

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == 'basicDealers' and isinstance(v, list):
                    lister.append(v)
                else:
                    find(v)
        elif isinstance(o, list):
            for v in o:
                find(v)
    find(_next_data(_text(url)) or {})
    if not lister:
        raise RuntimeError(f'bil {brand}: basicDealers findes ikke i __NEXT_DATA__ - siden er lagt om')
    out = [_bilpost(brand, x.get('name'), x.get('streetAddress'), x.get('zip'), x.get('city'), x.get('latitude'),
                    x.get('longitude'), (x.get('markerType') or '').strip().lower() == 'sales') for x in lister[0]]
    return _ret_kildefejl(_forventet(f'bil {brand}', _uniq(out), spaend))


def bil_renault():
    return _bil_renault('Renault')


def bil_dacia():
    return _bil_renault('Dacia')


# ---- Ford og Hyundai: /find-lokation/<slug> fra sitemappet; AutoDealer = forhandler, AutoRepair = kun vaerksted
BIL_FIND_LOKATION = {'Ford': ('www.ford.dk', (22, 42)),          # 18-11-2026: 64 sider, 31 forhandlere
                     'Hyundai': ('www.hyundai.dk', (16, 32))}    # 51 sider, 23 forhandlere


def _bil_find_lokation(brand):
    vaert, spaend = BIL_FIND_LOKATION[brand]
    sider = sorted({u for u in _sitemap(f'https://{vaert}/sitemap.xml') if '/find-lokation/' in u})

    def parse(h, u):
        for s in _ldjson(h):
            if s.get('@type') in ('AutoDealer', 'AutoRepair'):
                a, g = s.get('address') or {}, s.get('geo') or {}
                return _bilpost(brand, s.get('name'), a.get('streetAddress'), a.get('postalCode'),
                                a.get('addressLocality'), g.get('latitude'), g.get('longitude'),
                                s.get('@type') == 'AutoDealer')
        return None
    out = _uniq(_pages(sider, parse))
    _forventet(f'bil {brand} (forhandlere)', [x for x in out if x['salg']], spaend)
    return _ret_kildefejl(out)


def bil_ford():
    return _bil_find_lokation('Ford')


def bil_hyundai():
    return _bil_find_lokation('Hyundai')


# ---- Toyota: én side med kort; '(Kun værksted)' foran navnet; postnr i data-gt-dealerzipcode; punkt fra DAR
BIL_TOYOTA_URL = 'https://www.toyota.dk/toyota-forhandlere'
BIL_TOYOTA_FORVENTET = (52, 85)        # 18-11-2026: 68 (61 salg)


def bil_toyota():
    h = _text(BIL_TOYOTA_URL)
    out = []
    for b in re.findall(r'<div class="retailer-details" role="listitem">(.*?)<div class="btn-group', h, re.S):
        tekst = lambda m: _ren(_html.unescape(re.sub(r'<[^>]+>', ' ', m.group(1)))) if m else ''
        navn = tekst(re.search(r'<h2[^>]*>(.*?)</h2>', b, re.S))
        adr = tekst(re.search(r'<li class="address">(.*?)</li>', b, re.S))
        pn = (re.search(r'data-gt-dealerzipcode="(\d{4})"', b) or [None, ''])[1]
        by = _html.unescape((re.search(r'data-gt-dealercity="([^"]*)"', b) or [None, ''])[1])
        salg = not re.match(r'(?i)\(kun\s+v[æa]rksted\)', navn)
        navn = re.sub(r'(?i)^\(kun\s+v[æa]rksted\)\s*', '', navn)
        out.append(_bilpost('Toyota', navn, re.split(r'\s+-\s+', adr)[0], pn, by, None, None, salg))
    return _ret_kildefejl(_med_dar_punkt(_forventet('bil Toyota', _uniq(out), BIL_TOYOTA_FORVENTET), 'bil Toyota'))


# ---- Subaru: sidens eget kort henter /api/dealers/subaru/da; hasShowroom = salg. Nuuk og Tórshavn udelades.
BIL_SUBARU_URL = 'https://www.subaru.dk/api/dealers/subaru/da'
BIL_SUBARU_FORVENTET = (12, 24)        # 18-11-2026: 16 danske (+ Nuuk og Tórshavn)


def bil_subaru():
    j = _json(BIL_SUBARU_URL)
    if not isinstance(j, list):
        raise RuntimeError(f'bil Subaru: uventet svar {str(j)[:200]}')
    out = []
    for x in j:
        a = x.get('address') or {}
        p = _bilpost('Subaru', x.get('title'), a.get('street'), a.get('zipCode'), a.get('city'), x.get('lat'),
                     x.get('lng'), x.get('hasShowroom'))
        if p['postnr'] and p['lat'] is not None:
            out.append(p)
    return _ret_kildefejl(_forventet('bil Subaru', _uniq(out), BIL_SUBARU_FORVENTET))


# ---- Isuzu: dealer-card med data-lat/data-lng, titel og 'Gade nr, postnr By, Danmark'; alle er forhandlere
BIL_ISUZU_URL = 'https://isuzu.dk/find-forhandler/'
BIL_ISUZU_FORVENTET = (18, 34)         # 18-11-2026: 26


def bil_isuzu():
    h = _text(BIL_ISUZU_URL)
    out = []
    for m in re.finditer(r'<div class="dealer-card"\s+data-lat="([^"]*)"\s+data-lng="([^"]*)"(.*?)'
                         r'(?=<div class="dealer-card"|$)', h, re.S):
        navn = _ren(_html.unescape(re.sub(r'<[^>]+>', ' ', (re.search(r'dealer-card__title[^>]*>(.*?)</h3>',
                                                                      m.group(3), re.S) or [None, ''])[1])))
        adr = next((l for l in _tekstlinjer(m.group(3)) if re.search(r',\s*\d{4}\s', l)), '')
        mm = re.match(r'(.*?),\s*(\d{4})\s+([^,]+)', adr)
        out.append(_bilpost('Isuzu', navn, mm.group(1) if mm else '', mm.group(2) if mm else '',
                            mm.group(3) if mm else '', m.group(1), m.group(2), True))
    return _ret_kildefejl(_forventet('bil Isuzu', _uniq(out), BIL_ISUZU_FORVENTET))


# ---- Land Rover og Polestar: detaljesider fra sitemappet med AutoDealer / AutomotiveBusiness i ld+json
BIL_LD_SIDER = {'Land Rover': ('https://www.landrover.dk/sitemap.xml', r'/forhandlere/[^/]+/?$', (1, 6)),  # 18-11: 1
                'Polestar': ('https://www.polestar.com/buying-support/sitemap.xml', r'/dk/locations/[^/]+/?$',
                             (5, 14))}                                                                    # 8


def _bil_ld_sider(brand):
    sm, moenster, spaend = BIL_LD_SIDER[brand]
    sider = sorted({u for u in _sitemap(sm) if re.search(moenster, u)})

    def parse(h, u):
        for s in _ldjson(h):
            if s.get('@type') not in ('AutoDealer', 'AutomotiveBusiness'):
                continue
            a = s.get('address') or (s.get('location') or {}).get('address') or {}
            g = s.get('geo') or (s.get('location') or {}).get('geo') or {}
            if isinstance(a, str):                  # Land Rover: 'Dynamovej 12A, 2860 Søborg'
                m = re.match(r'(.*?),\s*(\d{4})\s+(.+)$', a.strip())
                a = {'streetAddress': m.group(1), 'postalCode': m.group(2), 'addressLocality': m.group(3)} if m else {}
            komma = lambda v: str(v).replace(',', '.') if v is not None else None   # Land Rover: '55,734184'
            return _bilpost(brand, _html.unescape(s.get('name') or ''), (a.get('streetAddress') or '').split(',')[0],
                            a.get('postalCode'), a.get('addressLocality'), komma(g.get('latitude')),
                            komma(g.get('longitude')), True)
        return None
    return _ret_kildefejl(_forventet(f'bil {brand}', _uniq(_pages(sider, parse)), spaend))


def bil_landrover():
    return _bil_ld_sider('Land Rover')


def bil_polestar():
    return _bil_ld_sider('Polestar')


if __name__ == '__main__':
    import collections
    import sys
    import time
    kun = set(sys.argv[1:])
    print('%-14s %6s %7s  %s' % ('kilde', 'raekker', 'sek', 'maerker / fejl'))
    print('-' * 96)
    ialt = 0
    for fn in KILDER:
        if kun and fn.__name__ not in kun:
            continue
        t0 = time.time()
        try:
            r = fn()
            ialt += len(r)
            c = collections.Counter(x['brand'] for x in r)
            ukoord = sum(1 for x in r if x['lat'] is None or x['lon'] is None)
            note = ', '.join('%s %d' % (k, v) for k, v in c.most_common(6))
            if ukoord:
                note += '   [%d uden koordinat]' % ukoord
            print('%-14s %6d %7.1f  %s' % (fn.__name__, len(r), time.time() - t0, note))
        except Exception as e:
            print('%-14s %6s %7.1f  FEJL %s: %s'
                  % (fn.__name__, '-', time.time() - t0, type(e).__name__, e))
    print('-' * 96)
    print('%-14s %6d' % ('I ALT', ialt))
