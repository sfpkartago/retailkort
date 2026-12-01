import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hjaelp  # repo-roden paa sys.path og nettet spaerret (tests/hjaelp.py)

import ast
import hashlib
import re
import unittest
import urllib.parse

ROD = hjaelp.ROD

# Engangsscripts, der ligger i repoet som dokumentation, men aldrig koeres. De er undtaget
# reglerne for netkald, fordi de ikke kan koere: de kaldte DAWA, som lukkede 1/10-2026 (HTTP 410).
HISTORISK = {'apply_audit_fixes.py': 'QA-auditten 08-07-2026; kaldte DAWA, som er lukket'}
PROD = sorted(f for f in os.listdir(ROD) if f.endswith('.py') and f not in HISTORISK)

# Hvert netkald i repoet gaar gennem en af disse funktioner, og de spoerger robots.txt foerst
# (14-10-2026 tjekkede 38 af 75 ugentlige hentere det ikke selv).
NETKALD = {('retail_sources.py', '_raw'), ('sources.py', '_raw'), ('sources.py', '_post'),
           ('sources.py', 'osm_brand'), ('dawa.py', '_get'), ('dawa.py', '_gql'),
           ('refresh_data.py', 'get')}
UDEN_ROBOTS = {('dawa.py', '_gql'): 'Datafordelerens GraphQL: vores egen noegle og vilkaar; vaerten '
                                    'svarer 401 paa alle stier uden noeglen, ogsaa /robots.txt (14-10-2026)'}
ROBOTS_KALD = {'_tjek_robots', '_robots_tilladt'}

# Vaerter, der aldrig maa kaldes (brugerens regler og vaerternes robots.txt). Teksten er grunden.
FORBUDTE_VAERTER = {
    'krak.dk': 'udelukket af brugeren',
    'degulesider.dk': 'udelukket af brugeren',
    'overpass-api.de': "robots.txt 'Disallow: /api/' - brug overpass.kumi.systems / overpass.private.coffee",
    'api.openstreetmap.org': "robots.txt 'Disallow: /api/'",
    'tile.openstreetmap.org': 'robots.txt forbyder /12/-/23/',
    'api.monta.app': 'kraever et bearer-token; tokens hentes ikke ud af apps',
    'map-prod-public.evmaps-prod.alpaque.net': 'udelukket af brugeren',
    'businessservice.dataudveksler.app.vd.dk': 'udelukket af brugeren',
    'kartago.dk': 'brugerens egen side - roeres aldrig',
}
FORBUDTE_STIER = [('coop.dk', '/umbraco/', 'robots.txt forbyder /umbraco/'),
                  ('geo-emobility.okcloud.dk', '/api/manual/', 'brugerens regel: aldrig /api/manual/*')]
# Brugerens adresse som SHA-256 - selve adressen maa ikke staa i repoet (heller ikke her).
BRUGER_SHA256 = 'bc5cf6f693f154af5fb7e5ee536bbf67309edba518d1569971dfec0f38af4c34'
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
# Ikke-personlige adresser, der maa staa i kode: bot-identiteten i workflowet.
EMAIL_TILLADT = {'actions@users.noreply.github.com'}


def _traeer():
    ud = {}
    for f in PROD:
        with open(os.path.join(ROD, f), encoding='utf-8') as fh:
            ud[f] = ast.parse(fh.read(), filename=f)
    return ud


TRAEER = _traeer()


def _forfaedre(tree):
    far = {}
    for n in ast.walk(tree):
        for b in ast.iter_child_nodes(n):
            far[b] = n
    return far


def _doc_ider(tree):
    """id() paa strenge, der staar som et udtryk for sig selv (docstrings og 'kommentar-strenge')."""
    return {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)}


def _kodestrenge(tree):
    """(linje, tekst) for alle strengkonstanter i KODEN - ikke i docstrings."""
    doc = _doc_ider(tree)
    return [(n.lineno, n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc]


def _funktion(node, far):
    while node in far:
        node = far[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    return None


def _tekst(*sti):
    with open(os.path.join(ROD, *sti), encoding='utf-8') as fh:
        return fh.read()


def _kaldnavn(call):
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None


class Netkald(unittest.TestCase):
    def test_hvert_netkald_gaar_gennem_en_robots_tjekket_hjaelper(self):
        """14-10-2026: 38 af 75 ugentlige hentere spurgte ikke selv robots.txt. Nu ligger
        tjekket i hjaelperne; et nyt urlopen et andet sted ville gaa uden om det."""
        fejl = []
        for f, tree in TRAEER.items():
            far = _forfaedre(tree)
            for n in ast.walk(tree):
                if not (isinstance(n, ast.Call) and _kaldnavn(n) == 'urlopen'):
                    continue
                fn = _funktion(n, far)
                navn = fn.name if fn else '<modul>'
                if (f, navn) not in NETKALD:
                    fejl.append(f'{f}:{n.lineno} urlopen i {navn}() - kald via en robots-tjekket hjaelper')
                    continue
                if (f, navn) in UDEN_ROBOTS:
                    continue
                tjek = [c.lineno for c in ast.walk(fn) if isinstance(c, ast.Call) and _kaldnavn(c) in ROBOTS_KALD]
                if not any(l < n.lineno for l in tjek):
                    fejl.append(f'{f}:{n.lineno} {navn}() kalder urlopen uden robots-tjek foerst')
        self.assertEqual(fejl, [])

    def test_ingen_reference_til_urlopen_uden_for_hjaelperne(self):
        """Review 14-10-2026: reglen saa kun KALD til urlopen, saa 'hent = urllib.request.urlopen; hent(req)'
        eller functools.partial(urllib.request.urlopen) gik uden om robots-tjekket. Nu maa urlopen slet ikke
        naevnes uden for de godkendte hjaelpere."""
        fejl = []
        for f, tree in TRAEER.items():
            far = _forfaedre(tree)
            for n in ast.walk(tree):
                navn = n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else None
                if navn != 'urlopen':
                    continue
                fn = _funktion(n, far)
                if (f, fn.name if fn else '<modul>') not in NETKALD:
                    fejl.append(f'{f}:{n.lineno} urlopen naevnt i {fn.name if fn else "<modul>"}()')
        self.assertEqual(fejl, [])

    def test_ingen_andre_netveje(self):
        """Ingen genveje uden om hjaelperne: http.client-forbindelser, sockets, urlretrieve,
        egne openers, requests eller curl/wget i en subprocess - heller ikke via 'from ... import
        urlopen as x' eller getattr(modul, 'urlopen') (review 14-10-2026). Den eneste opener er
        retail_sources' globale, der tjekker robots.txt ved omdirigeringer."""
        forbudt = {'HTTPConnection', 'HTTPSConnection', 'create_connection', 'urlretrieve',
                   'build_opener', 'OpenerDirector', 'install_opener', 'urlopen'}
        fejl = []
        for f, tree in TRAEER.items():
            far = _forfaedre(tree)
            for n in ast.walk(tree):
                if isinstance(n, ast.Attribute) and n.attr in forbudt - {'urlopen'}:
                    if f == 'retail_sources.py' and n.attr in ('build_opener', 'install_opener') \
                            and _funktion(n, far) is None:
                        continue                  # den globale opener med _RobotsOmdirigering
                    fejl.append(f'{f}:{n.lineno} {n.attr}')
                if isinstance(n, ast.ImportFrom) and n.module in ('urllib.request', 'http.client', 'urllib'):
                    navne = {a.name for a in n.names}
                    if navne & forbudt or (n.module == 'urllib' and 'request' in navne):
                        fejl.append(f'{f}:{n.lineno} from {n.module} import {sorted(navne)}')
                if isinstance(n, ast.Call) and _kaldnavn(n) == 'getattr' and len(n.args) > 1 \
                        and isinstance(n.args[1], ast.Constant) and n.args[1].value in forbudt:
                    fejl.append(f'{f}:{n.lineno} getattr(..., {n.args[1].value!r})')
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    mods = [a.name for a in n.names] + ([n.module] if isinstance(n, ast.ImportFrom) and n.module else [])
                    if any(m.split('.')[0] in ('requests', 'httpx', 'aiohttp', 'socket') for m in mods):
                        fejl.append(f'{f}:{n.lineno} import {mods}')
            for linje, s in _kodestrenge(tree):
                if re.search(r'(?<![\w-])(curl|wget)(?![\w-])', s) and len(s) < 40:
                    fejl.append(f'{f}:{linje} {s!r}')
        self.assertEqual(fejl, [])

    def test_omdirigeringer_tjekkes(self):
        """urlopen foelger omdirigeringer uden om _raw; den globale opener i retail_sources skal derfor
        have en omdirigerings-handler, der kalder _tjek_robots paa det nye maal (review 14-10-2026)."""
        tree = TRAEER['retail_sources.py']
        klasser = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
        self.assertIn('_RobotsOmdirigering', klasser)
        metode = next(m for m in klasser['_RobotsOmdirigering'].body
                      if isinstance(m, ast.FunctionDef) and m.name == 'redirect_request')
        self.assertTrue(any(isinstance(c, ast.Call) and _kaldnavn(c) == '_tjek_robots' for c in ast.walk(metode)))
        installeret = [n for n in tree.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                       and _kaldnavn(n.value) == 'install_opener']
        self.assertEqual(len(installeret), 1)
        self.assertIn('_RobotsOmdirigering', ast.dump(installeret[0]))

    def test_ingen_forbudte_vaerter(self):
        """Vaerter, som brugerens regler eller deres robots.txt udelukker, maa ikke staa i koden."""
        fejl = []
        for f, tree in TRAEER.items():
            for linje, s in _kodestrenge(tree):
                lav = s.lower()
                for vaert, grund in FORBUDTE_VAERTER.items():
                    if re.search(r'(?<![a-z0-9.-])(?:[a-z0-9-]+\.)*' + re.escape(vaert) + r'(?![a-z0-9-])', lav):
                        fejl.append(f'{f}:{linje} {vaert}: {grund}')
                for vaert, sti, grund in FORBUDTE_STIER:
                    if vaert in lav and sti in lav:
                        fejl.append(f'{f}:{linje} {vaert}{sti}: {grund}')
                if 'maps.monta.app' in lav and '?' in lav:
                    fejl.append(f'{f}:{linje} maps.monta.app med query-streng: udelukket af brugeren')
        self.assertEqual(fejl, [])


class Headers(unittest.TestCase):
    def test_ingen_forfalskede_referer_eller_origin(self):
        """Review 13-10-2026: et kald til q8truck.com sendte en Referer, kopieret fra gammel kode.
        En kilde skal svare os som os selv - ingen Referer/Origin, der foregiver en anden side."""
        navne = {'referer', 'referrer', 'origin'}
        fejl = []
        for f, tree in TRAEER.items():
            for n in ast.walk(tree):
                if isinstance(n, ast.Dict):
                    for k in n.keys:
                        if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.lower() in navne:
                            fejl.append(f'{f}:{k.lineno} {k.value!r} i en dict')
                elif isinstance(n, ast.Call) and any(k.arg and k.arg.lower() in navne for k in n.keywords):
                    fejl.append(f'{f}:{n.lineno} {_kaldnavn(n)}(..., Referer/Origin=...)')
                elif isinstance(n, ast.Call) and _kaldnavn(n) in ('add_header', 'putheader', 'add_unredirected_header') and n.args:
                    a = n.args[0]
                    if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.lower() in navne:
                        fejl.append(f'{f}:{n.lineno} {_kaldnavn(n)}({a.value!r})')
                elif isinstance(n, ast.Assign):
                    for t in n.targets:
                        if (isinstance(t, ast.Subscript) and isinstance(getattr(t, 'slice', None), ast.Constant)
                                and isinstance(t.slice.value, str) and t.slice.value.lower() in navne):
                            fejl.append(f'{f}:{n.lineno} [{t.slice.value!r}] = ...')
        self.assertEqual(fejl, [])


class Emailadresser(unittest.TestCase):
    TEKSTFILER = ('.py', '.yml', '.yaml', '.md', '.txt', '.json', '.html', '.csv', '.js')

    def _filer(self):
        for d, dirs, fs in os.walk(ROD):
            dirs[:] = [x for x in dirs if x not in ('.git', '__pycache__')]
            for f in fs:
                if f.endswith(self.TEKSTFILER):
                    yield os.path.join(d, f)

    def test_brugerens_adresse_staar_ingen_steder(self):
        """Brugerens e-mail stod i en User-Agent (06-10-2026, stadig i git-historikken). Den maa
        aldrig staa i en fil igen - heller ikke URL-kodet eller med et tegn foran ('(+adresse)',
        '%2Badresse', '_adresse'; review 14-10-2026). Testen kender kun dens SHA-256."""
        fundet = []
        for p in self._filer():
            with open(p, encoding='utf-8', errors='replace') as fh:
                t = urllib.parse.unquote(urllib.parse.unquote(fh.read()))
            for m in EMAIL.finditer(t):
                a = m.group(0).lower()
                lokal = a.split('@')[0]
                kandidater = [a] + [a[i:] for i in range(1, len(lokal)) if a[i - 1] in '._%+-']
                if any(hashlib.sha256(k.encode()).hexdigest() == BRUGER_SHA256 for k in kandidater):
                    fundet.append(os.path.relpath(p, ROD))
        self.assertEqual(fundet, [])

    def test_ingen_emailadresser_i_koden(self):
        """Ingen e-mailadresse i kodens strenge (User-Agents, headers, URL'er, payloads).
        Docstrings maa citere en kildes egne adresser (fx normal.dk's butiksmails)."""
        fejl = []
        for f, tree in TRAEER.items():
            for linje, s in _kodestrenge(tree):
                for m in EMAIL.finditer(s.replace('%40', '@')):
                    if m.group(0).lower() not in EMAIL_TILLADT:
                        fejl.append(f'{f}:{linje} {m.group(0)}')
        for m in EMAIL.finditer(_tekst('.github', 'workflows', 'weekly-refresh.yml')):
            if m.group(0).lower() not in EMAIL_TILLADT:
                fejl.append(f'weekly-refresh.yml: {m.group(0)}')
        self.assertEqual(fejl, [])


class DarLaas(unittest.TestCase):
    def test_de_fire_dar_tunge_skripter_tager_laasen(self):
        """testene goer dawa.tag_dar_laas til en no-op (hjaelp.py), saa uden denne test kunne et kald
        forsvinde uden at noget fejlede (review 14-10-2026). Hver DAR-tung indgang skal tage laasen:
        refresh_retail.main, refresh_data's __main__, validate.py's topniveau og cvr_tjek.main."""
        def kalder(knude):
            return any(isinstance(c, ast.Call) and _kaldnavn(c) == 'tag_dar_laas' for c in ast.walk(knude))

        def funktion(f, navn):
            return next(n for n in TRAEER[f].body if isinstance(n, ast.FunctionDef) and n.name == navn)
        self.assertTrue(kalder(funktion('refresh_retail.py', 'main')))
        self.assertTrue(kalder(funktion('cvr_tjek.py', 'main')))
        main_blok = [s for s in TRAEER['refresh_data.py'].body if isinstance(s, ast.If)
                     and isinstance(s.test, ast.Compare) and getattr(s.test.left, 'id', '') == '__name__']
        self.assertTrue(main_blok and kalder(main_blok[0]))
        topniveau = [s for s in TRAEER['validate.py'].body if isinstance(s, ast.Expr)]
        self.assertTrue(any(kalder(s) for s in topniveau))


class Modulstruktur(unittest.TestCase):
    def test_ingen_indsat_hoved_eller_testblok(self):
        """01-10-2026 kom en builder-agents Uno-X-blok ind i retail_sources.py med eget hoved
        (sys.path.insert, selvimport) og egen __main__-blok; 'python3 retail_sources.py netto'
        ville skrive Uno-X' JSON til en fil ved navn 'netto'. Kun ét __main__, og det staar sidst."""
        fejl = []
        for f, tree in TRAEER.items():
            mod = f[:-3]
            for n in ast.walk(tree):
                if (isinstance(n, ast.Attribute) and n.attr in ('insert', 'append')
                        and isinstance(n.value, ast.Attribute) and n.value.attr == 'path'
                        and isinstance(n.value.value, ast.Name) and n.value.value.id == 'sys'):
                    fejl.append(f'{f}:{n.lineno} sys.path.{n.attr}')
                if isinstance(n, ast.Import) and any(a.name == mod for a in n.names):
                    fejl.append(f'{f}:{n.lineno} importerer sig selv')
                if isinstance(n, ast.ImportFrom) and n.module == mod:
                    fejl.append(f'{f}:{n.lineno} importerer fra sig selv')
            main = [i for i, s in enumerate(tree.body)
                    if isinstance(s, ast.If) and isinstance(s.test, ast.Compare)
                    and isinstance(s.test.left, ast.Name) and s.test.left.id == '__name__']
            if len(main) > 1:
                fejl.append(f'{f}: {len(main)} __main__-blokke')
            if main and main[-1] != len(tree.body) - 1:
                fejl.append(f'{f}: kode efter __main__-blokken (linje {tree.body[main[-1] + 1].lineno})')
        self.assertEqual(fejl, [])


class Registre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import csv
        import refresh_retail as R
        import retail_sources as RS
        cls.R, cls.RS = R, RS
        cls.navne = [n for n, _ in R.KAEDER]
        cls.raekker = {}
        for fn in R.FILER:
            with open(os.path.join(ROD, fn), encoding='utf-8-sig', newline='') as fh:
                cls.raekker[fn] = list(csv.reader(fh))[1:]
        cls.dato = re.compile(r'\b\d{2}-\d{2}-\d{4}\b|\b\d{4}-\d{2}-\d{2}\b')

    def test_kaeder_er_entydige_og_kaldbare(self):
        self.assertEqual(len(self.navne), len(set(self.navne)))
        self.assertTrue(all(callable(f) for _, f in self.R.KAEDER))

    def test_delmaengder_af_kaeder(self):
        """LADE_KAEDER, KUN_RAPPORT og EN_HALVDEL maa kun naevne hentere, der koeres; ellers er
        en stavefejl en tavs regel, der aldrig gaelder."""
        R, alle = self.R, set(self.navne)
        self.assertEqual(R.LADE_KAEDER - alle, set())
        self.assertEqual(R.KUN_RAPPORT - alle, set())
        self.assertEqual(set(R.EN_HALVDEL) - R.LADE_KAEDER, set())
        self.assertTrue(set(R.EN_HALVDEL.values()) <= {'bil', 'lastbil'}, R.EN_HALVDEL)

    def test_hver_henter_har_ejer(self):
        """17-09-2026: et maerke, som ingen henter er ansvarlig for, forsvinder tavst ud af
        overvaagningen (Brugsen: 265 butikker). Hver henter skal naevne sine maerker i EJER."""
        R = self.R
        # Bilmaerkernes hentere (trin 3, 18-11-2026) er KUN RAPPORT og tilfoejer intet; de staar i BIL_KAEDER med de
        # maerkenavne, hvis raekker de kan melde som mulige lukninger, i stedet for i EJER.
        self.assertEqual(set(self.navne) - set(R.EJER) - set(R.BIL_KAEDER), set())
        self.assertEqual(set(R.BIL_KAEDER) & set(R.EJER), set())
        self.assertEqual(set(R.BIL_KAEDER) - set(self.navne), set())
        # Et maerkenavn i BIL_KAEDER skal enten have raekker i pladskraevende eller staa i kortets liste over bilmaerker
        # (ANA_GENERISK_LAG.plads), saa en stavefejl fanges. 'Ford' har ingen raekker efter 18-11-2026 (alle seks var
        # servicepartnere eller gruppers og staar under eget navn), men en ny Ford-raekke skal stadig tjekkes.
        plads = {r[0] for r in self.raekker[R.BIL_FIL]}
        kort = _tekst('kort_soeg.html')
        i = kort.index('const ANA_GENERISK_LAG')
        bilmaerker = {m.lower() for m in re.findall(r"'([^']+)'", kort[i:kort.index('};', i)])}
        for k, ms in R.BIL_KAEDER.items():
            self.assertEqual([m for m in ms if m not in plads and m.lower() not in bilmaerker], [],
                             f'{k}: maerke findes hverken i {R.BIL_FIL} eller blandt kortets bilmaerker')
        # sport24 var taget ud af KAEDER 30-09-2026 (sport24.dk svarer 403 paa alt) og bevaret i EJER.
        # stella er taget ud 04-11-2026 (Stellas ladere er vaek fra roamingkortet) og bevaret paa samme maade.
        # sport24 er med igen fra 18-11-2026 (fra Tjek).
        self.assertEqual(set(R.EJER) - set(self.navne), {'stella'})
        alle_maerker = {r[0] for rs in self.raekker.values() for r in rs}
        for k, ms in R.EJER.items():
            self.assertTrue(ms, k)
            if k in self.navne:
                self.assertEqual([m for m in ms if m not in alle_maerker], [], f'{k}: maerke findes ikke i data')

    def test_kendt_uden_kilde_peger_paa_rigtige_raekker_med_belaeg(self):
        """En KENDT-post for en raekke, der ikke findes (omdoebt/slettet), er en tavs, doed regel.
        Hver grund skal have en dato, saa man kan se hvor gammelt belaegget er."""
        par = {(r[0], r[1]) for rs in self.raekker.values() for r in rs}
        self.assertEqual([k for k in self.R.KENDT_UDEN_KILDE if k not in par], [])
        self.assertEqual([k for k, v in self.R.KENDT_UDEN_KILDE.items() if not self.dato.search(v)], [])

    def test_operatoerskifte_peger_paa_rigtige_raekker_med_belaeg(self):
        """Hver post i OPERATOERSKIFTE peger paa en eksisterende laderaekke, den nye operatoer har en henter (ellers
        holder reglen intet tilbage), og grunden har en dato (D1 15-10-2026)."""
        R = self.R
        lade = {(r[0], r[1]) for r in self.raekker[R.LADE]}
        ladehentes = {m for k in R.LADE_KAEDER for m in R.EJER.get(k, [])}
        for (op, navn), (ny, grund) in R.OPERATOERSKIFTE.items():
            with self.subTest(navn=navn):
                self.assertIn((op, navn), lade)
                self.assertNotEqual(op, ny)
                self.assertIn(ny, ladehentes)
                self.assertRegex(grund, self.dato)

    def test_validate_kalder_navnetjekket_for_ladefilen(self):
        """validate.py kan ikke importeres i en test (DAR paa topniveau), saa ledningen tjekkes i kilden: TJEK'et for
        ladenavne med en anden operatoer kalder refresh_retail.laderaekker_med_anden_operatoer med raekkerne og
        kolonnerne for maerke og navn, i grenen for ladefilen (review 16-10-2026: byttede argumenter bestod alt)."""
        t = _tekst('validate.py')
        m = re.search(r"if fn == 'superladere_dk\.csv':\n(.*?)\n    if mvar:", t, re.S)
        self.assertIsNotNone(m)
        self.assertIn('navn_op = laderaekker_med_anden_operatoer(rows, mc, nc)', m.group(1))
        self.assertIn('CHK += len(navn_op)', m.group(1))

    def test_lader_kendt(self):
        lade = {(r[0], r[1]) for r in self.raekker[self.R.LADE]}
        for (b, navn, felt, vaerdi), grund in self.R.LADER_KENDT.items():
            self.assertIn((b, navn), lade)
            self.assertIn(felt, ('kW', 'ladepunkter'))
            self.assertTrue(vaerdi.isdigit(), vaerdi)
            self.assertRegex(grund, self.dato)

    def test_halvdel_ikke_i_kilden(self):
        """Undtagelser fra HALVDEL MANGLER: henteren koeres, maerket er dens, halvdelen er bil/lastbil,
        og grunden har en dato - ellers er det en tavs regel, der skjuler raekker fra overvaagningen."""
        R = self.R
        for (k, b, h), grund in R.HALVDEL_IKKE_I_KILDEN.items():
            self.assertIn(k, self.navne)
            self.assertIn(b, R.EJER.get(k, ()))
            self.assertIn(h, ('bil', 'lastbil'))
            self.assertRegex(grund, self.dato)

    def test_udeladt(self):
        for (b, gade), grund in self.R.UDELADT.items():
            self.assertEqual(gade, ' '.join(gade.lower().split()), 'noeglen er gadeteksten i lowercase')
            self.assertTrue(grund.strip(), (b, gade))
        # UDELADT_NAVN (18-11-2026): kildens navn praecis som kilden skriver det, et maerke en henter ejer, og en dato
        maerker = {m for ms in self.R.EJER.values() for m in ms}
        for (b, navn), grund in self.R.UDELADT_NAVN.items():
            self.assertIn(b, maerker, (b, navn))
            self.assertEqual(navn, navn.strip(), (b, navn))
            self.assertRegex(grund, r'\d{2}-\d{2}-\d{4}', (b, navn))

    def test_kildefejl(self):
        """KILDEFEJL rettes ind i kildeposterne foer sammenligningen; en forkert noegle eller en
        koordinat uden for Danmark ville give en tavs fejl eller en falsk ny butik."""
        felter = {'name', 'street', 'postnr', 'by', 'lat', 'lon', 'lastbil', 'kw', 'count', 'plug'}
        for (b, gade), v in self.RS.KILDEFEJL.items():
            self.assertEqual(gade, ' '.join(gade.lower().split()), (b, gade))
            # '_udelad' (17-11-2026) holder en roaming-lokation ude; kun roaming_ladere laeser feltet, saa det maa kun
            # staa paa et maerke i ROAMING_OPERATOERER - og grunden skal have en dato.
            if '_udelad' in v:
                self.assertEqual(set(v), {'_udelad'}, (b, gade))
                self.assertIn(b, self.RS.ROAMING_OPERATOERER, (b, gade))
                self.assertRegex(v['_udelad'], self.dato, (b, gade))
                continue
            self.assertTrue(v and set(v) <= felter, ((b, gade), v))
            # KILDEFEJL UBRUGT springer et maerke over, naar en henter, der ejer det, fejlede; uden en ejer i EJER
            # kunne en fejlet henter give en falsk linje (20-10-2026).
            self.assertTrue(any(b in ms for ms in self.R.EJER.values()), f'{b}: ingen henter ejer maerket i EJER')
            if 'lat' in v or 'lon' in v:
                self.assertTrue(54.4 < v['lat'] < 57.9 and 7.8 < v['lon'] < 15.3, (b, gade))
            if 'postnr' in v:
                self.assertRegex(v['postnr'], r'^\d{4}$')
            if 'kw' in v:
                self.assertTrue(250 <= int(v['kw']) <= 1200, (b, gade))

    def test_kildefejl_anvendes_af_en_henter_der_ejer_maerket(self):
        """En post i KILDEFEJL virker kun, hvis en henter, der ejer maerket, sender sine poster gennem _ret_kildefejl
        (sources.lagkagehuset() goer det foerst fra 16-10-2026). KILDEFEJL UBRUGT kan ikke se en doed post, for maerket
        kommer aldrig i kf_kaldt (review 20-10-2026: 38 af 75 hentere kalder den ikke, og et tabt kald i dagrofa(),
        _tjek() eller unox() bestod alle tests). Kaldgrafen er statisk og gaar gennem hjaelperne i begge moduler."""
        moduler = {'retail_sources': ast.parse(_tekst('retail_sources.py')), 'sources': ast.parse(_tekst('sources.py'))}
        alias = {'RS': 'retail_sources', '_RS': 'retail_sources', 'retail_sources': 'retail_sources',
                 'S': 'sources', 'sources': 'sources'}
        defs = {(m, n.name): n for m, t in moduler.items() for n in t.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

        def kaldte(m, fn):
            # Et bart navn, der er bundet i funktionen selv (indlejret def, argument, tildeling), er ikke modulets
            # funktion: _shell_crawl har en indlejret def _tjek(u), som ellers blev til Tjek-hjaelperen _tjek og en
            # falsk vej til _ret_kildefejl for Shell og Shell Recharge (efterreview 20-10-2026). Importerede navne
            # taeller ikke som lokale.
            lokale = {n.name for n in ast.walk(fn) if n is not fn and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            for n in ast.walk(fn):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    a = n.args
                    lokale |= {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg] if x}
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    lokale.add(n.id)
            for c in ast.walk(fn):
                f = c.func if isinstance(c, ast.Call) else None
                if isinstance(f, ast.Name) and f.id not in lokale:
                    anden = 'sources' if m == 'retail_sources' else 'retail_sources'
                    yield (m, f.id) if (m, f.id) in defs else (anden, f.id)
                elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in alias:
                    yield (alias[f.value.id], f.attr)

        def naar(k, set_=None):
            set_ = set() if set_ is None else set_
            if k in set_ or k not in defs:
                return False
            set_.add(k)
            return any(c[1] == '_ret_kildefejl' or naar(c, set_) for c in kaldte(k[0], defs[k]))

        parkeret = set(self.R.EJER) - {h for h, _ in self.R.KAEDER}      # stella: bevaret, koeres ikke
        for b in sorted({b for b, _ in self.RS.KILDEFEJL}):
            ejere = [(fn.__module__, fn.__name__) for h, fn in self.R.KAEDER if b in self.R.EJER.get(h, ())]
            if not ejere and any(b in self.R.EJER[h] for h in parkeret):
                continue                      # posten venter paa, at den parkerede henter kommer tilbage
            self.assertTrue(any(naar(k) for k in ejere),
                            f'{b}: ingen henter, der ejer maerket, kalder _ret_kildefejl - posterne virker ikke')


class Dokumentation(unittest.TestCase):
    def test_antal_kilder_i_workflow_og_auto_update(self):
        """Tal i docs skrives aldrig fra hukommelsen (13-10-2026: '78 raekker' i et udkast)."""
        import refresh_retail as R
        n, nl, nb = len(R.KAEDER), len(R.LADE_KAEDER), len(R.BIL_KAEDER)
        for fn in ('AUTO_UPDATE.md', os.path.join('.github', 'workflows', 'weekly-refresh.yml')):
            t = _tekst(fn)
            tal = [int(x) for x in re.findall(r'(\d+) kilder', t)]
            self.assertTrue(tal, fn)
            self.assertEqual(set(tal), {n}, fn)
            fordeling = re.findall(r'(\d+) (?:kaeder|kæder),? (?:\+ |og )?(\d+) (?:bilmaerker|bilmærker),? (?:\+|og) '
                                   r'(\d+) (?:ladeoperatoerer|ladeoperatørers?)', t)
            self.assertTrue(fordeling, f'{fn}: fordelingen (kaeder, bilmaerker, ladeoperatoerer) staar ikke der')
            for a, b, c in fordeling:
                self.assertEqual((int(a), int(b), int(c)), (n - nl - nb, nb, nl), fn)

    def test_workflow_byggeklodser_koerer_paa_node24(self):
        """GitHub tvang 23-11-2026 checkout@v4 og setup-python@v5 (Node 20) over paa Node 24 med en advarsel. De
        mindste versioner med Node 24 i action.yml (24-11-2026): checkout@v5 og setup-python@v6. Ingen Node 20-version
        maa komme tilbage, og hver byggeklods skal have en fast hovedversion."""
        t = _tekst('.github', 'workflows', 'weekly-refresh.yml')
        brugt = dict(re.findall(r'uses:\s*([\w.-]+/[\w.-]+)@(\S+)', t))
        self.assertEqual(brugt, {'actions/checkout': 'v5', 'actions/setup-python': 'v6'})

    def test_workflow_koerer_paa_en_fast_ubuntu_version(self):
        """'ubuntu-latest' flytter til Ubuntu 26 fra 19-10-2026 (GitHubs meddelelse i kørslen 16-11-2026). Den
        ugentlige kørsel skal have en fast version, saa styresystemet kun skifter, naar vi har proevet det."""
        t = _tekst('.github', 'workflows', 'weekly-refresh.yml')
        runs = re.findall(r'runs-on:\s*(\S+)', t)
        self.assertTrue(runs)
        for r in runs:
            self.assertRegex(r, r'^ubuntu-\d{2}\.\d{2}$', 'runs-on skal være en fast version, fx ubuntu-24.04')

    def test_workflow_tester_og_committer_readme(self):
        """Selvtesten koerer foer hentningen (uden test_data, som jobbets rebuild selv kan rette),
        data-testene efter genopbygningen og foer commit, ingen af de to testtrin kan slaas fra med
        continue-on-error eller if:, og README.md (med tallene fra readme_tal.py) er med i committen."""
        t = _tekst('.github', 'workflows', 'weekly-refresh.yml')
        trin = {}
        for blok in re.split(r'\n(?=      - name:)', t):
            m = re.match(r'      - name: (.*)', blok)
            if m:
                trin[m.group(1).strip()] = blok
        test_trin = [b for n, b in trin.items() if 'unittest' in b and '(blokerer)' in n]
        self.assertEqual(len(test_trin), 2, list(trin))
        for b in test_trin:
            self.assertNotIn('continue-on-error', b)
            self.assertNotRegex(b, r'\n\s+if:')
        self.assertIn("-p 'test_[!d]*.py'", test_trin[0])
        for klasse in ('CsvFormat', 'Ladere', 'FeedOgKort'):
            self.assertIn('tests.test_data.' + klasse, test_trin[1])
        # README-trinnet maa ikke blokere (en markoerfejl maa ikke stoppe ugens data), men skal findes.
        readme_trin = [b for b in trin.values() if 'tests.test_data.Readme' in b]
        self.assertEqual(len(readme_trin), 1)
        self.assertIn('continue-on-error: true', readme_trin[0])
        # Kort-roegtesten (browser) skal findes og maa ikke blokere (15-10-2026)
        e2e_trin = [b for b in trin.values() if 'tests/e2e_kort.py' in b]
        self.assertEqual(len(e2e_trin), 1)
        self.assertIn('continue-on-error: true', e2e_trin[0])
        # Moensteret i foerste trin skal fange hver testfil undtagen test_data.py (en ny tests/test_dawa.py
        # ville ellers aldrig koere; review 14-10-2026).
        import fnmatch
        filer = sorted(f for f in os.listdir(os.path.join(ROD, 'tests')) if f.startswith('test_') and f.endswith('.py'))
        self.assertEqual([f for f in filer if (f == 'test_data.py') == fnmatch.fnmatch(f, 'test_[!d]*.py')], [])
        i_test = t.find('unittest discover -s tests')
        i_data = t.find('python3 refresh_data.py')
        i_rebuild = t.find('python3 rebuild.py')
        i_datatest = t.find('tests.test_data')
        i_commit = t.find('git commit')
        self.assertTrue(0 <= i_test < i_data, 'selvtest foer refresh_data.py')
        self.assertTrue(0 <= i_rebuild < i_datatest < i_commit, 'data-test efter rebuild og foer commit')
        liste = t[t.find('for f in retailkort_data.json'):i_commit]
        # Robots-stop for OK/Tesla: rapporten committes, og et trin EFTER commit lyser roedt (slutreview 14-10-2026)
        i_varsel = t.find('ROBOTS-STOP" refresh_data_report.txt')
        self.assertGreater(i_varsel, i_commit, 'varslet om robots-stop skal komme efter commit')
        for f in ('README.md', 'refresh_data_report.txt', 'retailkort_data.json', 'kort_soeg.html', 'kaede_adresser.xlsx',
                  'superladere_dk.csv', 'tankstationer_dk.csv', 'dagligvarer_dk.csv', 'udvalgsvarer_dk.csv',
                  'pladskraevende_dk.csv', 'fastfood_kaeder_dk.csv'):
            self.assertIn(f, liste)



class UgensVarsel(unittest.TestCase):
    """04-11-2026: kilder fejlede 26-10 og 02-11 (syv af 75 begge uger), men jobbet stod groent og sendte ingen fejlmail,
    fordi trinnene har continue-on-error. Trinnet 'Varsel om fejl i ugens kørsel' koerer sidst (if: always()) og lyser
    roedt. Her koeres dets bash-script for alvor mod eksempler paa rapporter."""

    @classmethod
    def setUpClass(cls):
        t = _tekst('.github', 'workflows', 'weekly-refresh.yml')
        cls.wf = t
        cls.trin = {}
        for blok in re.split(r'\n(?=      - name:)', t):
            m = re.match(r'      - name: (.*)', blok)
            if m:
                cls.trin[m.group(1).strip()] = blok
        cls.varsel = cls.trin.get('Varsel om fejl i ugens kørsel', '')

    def test_varslet_findes_efter_commit_og_koerer_altid(self):
        self.assertTrue(self.varsel, list(self.trin))
        self.assertIn('if: always()', self.varsel)
        self.assertGreater(self.wf.find('- name: Varsel om fejl i ugens kørsel'), self.wf.find('git commit'))

    def test_hvert_ikke_blokerende_trin_har_et_id_som_varslet_laeser(self):
        for navn, blok in self.trin.items():
            if 'continue-on-error: true' not in blok:
                continue
            m = re.search(r'\n\s+id: (\w+)', blok)
            with self.subTest(navn):
                self.assertTrue(m, f'{navn}: intet id - varslet kan ikke se, om trinnet fejlede')
                self.assertIn(f'steps.{m.group(1)}.outcome', self.varsel)

    def test_varslet_kender_alle_statusser_som_refresh_retail_taeller_som_fejl(self):
        """Statusserne paa linjer med 'n_fejl += 1' i refresh_retail.py skal staa i varslets moenster - ellers bliver
        en ny slags fejl groen igen."""
        rr = _tekst('refresh_retail.py').splitlines()
        statusser = set()
        for i, l in enumerate(rr):
            if 'n_fejl += 1' not in l:
                continue
            # Den naermeste rapportlinje over taelleren; statusfeltet er 16 tegn bredt ('FORKERT HALVDEL ').
            for k in reversed(rr[max(0, i - 10):i + 1]):
                j = k.find('{navn:16} ')
                if j >= 0:
                    statusser.add(k[j + len('{navn:16} '):][:16].strip())
                    break
        self.assertGreaterEqual(len(statusser), 6, statusser)
        moenster = re.search(r"grep -E '\^  \[a-z_0-9\]\+ \+\(([^)]*)\)'", self.varsel)
        self.assertTrue(moenster, 'grep-moensteret i varslet er aendret - ret testen')
        self.assertEqual(sorted(statusser - set(moenster.group(1).split('|'))), [])
        self.assertIn('KILDEFEJL UBRUGT', moenster.group(1))
        self.assertIn('KILDEFEJL TVETYDIG', moenster.group(1))

    def _koer(self, udfald, retail='', reconcile=''):
        import shutil, subprocess, tempfile
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash mangler')
        script = re.search(r'\n        run: \|\n(.*)', self.varsel, re.S).group(1)
        script = '\n'.join(l[10:] if l.startswith(' ' * 10) else l for l in script.splitlines())
        with tempfile.TemporaryDirectory() as d:
            for fn, tekst in (('retail_refresh_report.txt', retail), ('reconcile_report.txt', reconcile)):
                with open(os.path.join(d, fn), 'w', encoding='utf-8') as f:
                    f.write(tekst)
            p = subprocess.run([bash, '-e', '-o', 'pipefail', '-c', script], cwd=d, capture_output=True, text=True,
                               env=dict(os.environ, UDFALD=udfald), timeout=60)
        return p.returncode, p.stdout + p.stderr

    ALT_OK = 'retail=success readme=success e2e=success validate=success reconcile=success cvr=success'
    REN = '  netto            MULIG LUKNING   Netto: Netto X · Testvej 1, 1000 København K — kilden har den ikke\n'

    def test_ren_uge_er_groen(self):
        rc, ud = self._koer(self.ALT_OK, retail=self.REN, reconcile='GO\'ON: TILGANG 0  AFGANG 0\n')
        self.assertEqual(rc, 0, ud)
        self.assertNotIn('::error::', ud)

    def test_fejlet_kilde_er_roed(self):
        rc, ud = self._koer(self.ALT_OK, retail=self.REN + '  normal           HENTER FEJLEDE  RuntimeError: robots.txt\n'
                                                       '  matas            KILDEFEJL UBRUGT Matas: \'testvej 1\' — ingen\n')
        self.assertEqual(rc, 1, ud)
        self.assertIn('::error::  normal           HENTER FEJLEDE', ud)
        self.assertIn('KILDEFEJL UBRUGT', ud)
        self.assertNotIn('MULIG LUKNING', ud)
        rc, ud = self._koer(self.ALT_OK, retail=self.REN + "  coop             KILDEFEJL TVETYDIG SuperBrugsen: 'bredgade 5' — noeglen\n")
        self.assertEqual(rc, 1, ud)
        self.assertIn('KILDEFEJL TVETYDIG', ud)

    def test_fejlet_trin_er_roedt(self):
        rc, ud = self._koer(self.ALT_OK.replace('validate=success', 'validate=failure'), retail=self.REN)
        self.assertEqual(rc, 1, ud)
        self.assertIn("Trinnet 'validate' fejlede", ud)

    def test_reconciles_kildefejl_er_roed(self):
        rc, ud = self._koer(self.ALT_OK, retail=self.REN, reconcile='  KILDE-FEJL (goon): JSONDecodeError: Extra data\n')
        self.assertEqual(rc, 1, ud)
        self.assertIn('reconcile:   KILDE-FEJL (goon)', ud)

    def test_fejler_igen_staar_foerst(self):
        """01-12-2026: en henter, der fejler anden uge i traek (refresh_retail.HENTER_HISTORIK), staar oeverst."""
        rc, ud = self._koer(self.ALT_OK, retail=self.REN +
                            '  normal           HENTER FEJLEDE  (2 forsøg) RuntimeError: x\n'
                            '  q8_ladere        HENTER FEJLEDE  (2 forsøg) RuntimeError: y\n'
                            '  q8_ladere        FEJLER IGEN     4. uge i træk (første fejl 26-10-2026): kædens rækker\n')
        self.assertEqual(rc, 1, ud)
        fejl = [l for l in ud.splitlines() if l.startswith('::error::')]
        self.assertIn('FEJLER IGEN', fejl[0], ud)
        self.assertEqual(sum('FEJLER IGEN' in l for l in fejl), 1, ud)
        self.assertEqual(len(fejl), 3, ud)

    def test_job_loftet_rummer_trinnenes_lofter(self):
        """Jobbet doer midt i et trin, hvis dets loft er mindre end summen af trinnenes (135 mod 165 fra 18-11 til
        01-12-2026, da registertjekket og gennemgangen var kommet til)."""
        job = int(re.search(r'\n    timeout-minutes: (\d+)', self.wf).group(1))
        trin = [int(m) for m in re.findall(r'\n        timeout-minutes: (\d+)', self.wf)]
        self.assertGreaterEqual(len(trin), 10)
        self.assertGreaterEqual(job, sum(trin) + 5, (job, trin))

    def test_henter_historikken_committes(self):
        import refresh_retail
        commit = self.trin.get('Commit frisk feed', '')
        self.assertIn(refresh_retail.HENTER_HISTORIK, commit)

    def test_sidste_uges_rapport_laeses_ikke(self):
        """Stoppede jobbet foer refresh_retail (fx selvtesten), er rapporten den committede fra sidste uge."""
        rc, ud = self._koer('retail= readme= e2e= validate= reconcile= cvr=',
                            retail='  normal           HENTER FEJLEDE  RuntimeError: gammel\n')
        self.assertEqual(rc, 0, ud)


class OkVarsel(unittest.TestCase):
    """Trinnet efter commit, der laeser refresh_data_report.txt: et robots-stop og (24-11-2026) en ubrugt rettelse i
    refresh_data.OK_KILDEFEJL lyser roedt; en ren rapport gaar igennem."""

    def koer(self, rapport):
        import shutil, subprocess, tempfile
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash mangler')
        t = _tekst('.github', 'workflows', 'weekly-refresh.yml')
        trin = t[t.index('- name: Varsel om robots-stop i OK/Tesla'):]
        script = re.search(r'\n        run: \|\n(.*?)(?=\n\n|\n      [-#])', trin, re.S).group(1)
        script = '\n'.join(l[10:] if l.startswith(' ' * 10) else l for l in script.splitlines())
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'refresh_data_report.txt'), 'w', encoding='utf-8') as f:
                f.write(rapport)
            p = subprocess.run([bash, '-e', '-o', 'pipefail', '-c', script], cwd=d, capture_output=True, text=True,
                               timeout=60)
        return p.returncode, p.stdout + p.stderr

    def test_ren_rapport_er_groen(self):
        self.assertEqual(self.koer('OK: 690 rækker hentet\nTesla: 34 rækker hentet\n')[0], 0)

    def test_ubrugt_ok_rettelse_er_roed(self):
        rc, ud = self.koer("OK: 690 rækker hentet\nOK_KILDEFEJL UBRUGT: 'Linde Allé 9', 2720 — OK's API\n")
        self.assertEqual(rc, 1, ud)
        self.assertIn('::error::OK_KILDEFEJL UBRUGT', ud)

    def test_robots_stop_er_stadig_roedt(self):
        rc, ud = self.koer('OK: ROBOTS-STOP - robots.txt forbyder - sidste uges rækker bliver stående\n')
        self.assertEqual(rc, 1, ud)
        self.assertIn('ROBOTS-STOP', ud)


class MaerkeFarver(unittest.TestCase):
    """rebuild.farver (24-11-2026): en fast farve pr. maerke. Foer fulgte farven rangen, og Normal og 7-Eleven byttede
    farve, da de byttede plads 19-10-2026. rebuild.py bygger ved import, saa funktionen og PALETTE hentes ud af kilden."""

    def setUp(self):
        import zlib
        ns = {'zlib': zlib}
        for node in ast.parse(_tekst('rebuild.py')).body:
            if (isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'PALETTE' for t in node.targets)) or \
                    (isinstance(node, ast.FunctionDef) and node.name == 'farver'):
                exec(compile(ast.Module([node], []), 'rebuild.py', 'exec'), ns)
        self.farver, self.palette = ns['farver'], ns['PALETTE']

    def test_farven_foelger_maerket_ikke_rangen(self):
        foer = self.farver(['Normal', '7-Eleven', 'Netto', 'REMA 1000'])
        efter = self.farver(['7-Eleven', 'Normal', 'REMA 1000', 'Netto'])
        self.assertEqual(foer, efter)
        self.assertEqual(len(set(foer.values())), 4)

    def test_de_stoerste_faar_hver_sin_farve(self):
        navne = [f'Kæde {i}' for i in range(60)]
        f = self.farver(navne)
        n = len(self.palette)
        self.assertEqual(len({f[x] for x in navne[:n]}), n)
        self.assertTrue(set(f.values()) <= set(self.palette))


if __name__ == '__main__':
    unittest.main()
