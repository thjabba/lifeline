# La percezione dello spazio: che cosa si vede intorno a Rio, dove sta rispetto a lei, che cosa risponde se le si chiede di usarla. Interagibili e sfondo stanno nello stesso elenco: lei non sa quali contano.
#   ../stanze/NNN/spazio.json   le cose della stanza. Se manca, qui non cambia niente: Rio fa come sempre
#   cose_comuni.tsv, generi.json   il dizionario delle cose e i motivi per cui una cosa non si fa (PS5: basi/percezione)
# Prima la classe Spazio, che non sa niente del cervello; in fondo i punti d'aggancio (LEGGIMI.md). Non fa mai partire niente: puo' solo dire "questa frase non e' un ordine".
# Coordinate del gioco: 10 unita' = 1 metro, y in alto. Avanti = (sen r, cos r); la destra di Rio = (-cos r, sen r). Prova: ../prove/occhi.py
import difflib, json, math, os, re, unicodedata, zlib
import scena
from scena import S

QUI = os.path.dirname(os.path.abspath(__file__))
SETTORI = ['davanti a te', 'davanti a sinistra', 'a sinistra', 'dietro a sinistra', 'dietro di te', 'dietro a destra', 'a destra', 'davanti a destra']


def piatta(t):
    t = unicodedata.normalize('NFD', t.lower().replace('’', "'"))
    return ' '.join(re.sub(r"[^a-z0-9']+", ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).replace("'", "' ").split())


def _dizionario():
    r = []
    if not os.path.exists(os.path.join(QUI, 'cose_comuni.tsv')) or not os.path.exists(os.path.join(QUI, 'generi.json')):
        return r   # senza dizionario non si riconosce niente: spazio() torna None
    with open(os.path.join(QUI, 'cose_comuni.tsv'), encoding='utf-8') as fh:
        for x in fh:
            if x.strip() and x[0] != '#':
                chiave, genere, gn, parole = x.rstrip('\n').split('\t')
                r.append((chiave, genere, gn, re.compile(r'\b(?:%s)\b' % parole)))
    return r


DIZIONARIO = _dizionario()
_G = {'azioni': {}, 'tratti': {}}
if DIZIONARIO:
    with open(os.path.join(QUI, 'generi.json'), encoding='utf-8') as _fh:
        _G = json.load(_fh)
AZIONI = [(k, re.compile(v)) for k, v in _G['azioni'].items()]
TRATTI = {k: re.compile(v) for k, v in _G['tratti'].items()}
SERI = set(_G.get('seri', ('corpo', 'macchia')))   # niente ironia
SOLO_SE_C_E = set(_G.get('solo_se_c_e', ()))       # nomi che si dicono anche parlando d'altro ("la roba", "il pasto"): contano solo se qui una cosa si chiama proprio cosi'
COME = {'spingi': ('sposta', 'apri'), 'tira': ('sposta', 'apri'), 'entra': ('apri',), 'usa': ('apri',), 'lancia': ('prendi',)}   # se il genere non dice niente di quell'azione, vale il motivo di una vicina
MIE = ('prendi', 'tocca', 'usa', 'sposta', 'apri', 'guarda_dentro', 'indossa', 'lancia', 'rompi')

# "accanto ai distributori", "sopra la porta", "del tavolo": quel nome dice dove, non che cosa
_ART = r"(?:a|al|allo|alla|all'|ai|agli|alle|il|lo|la|l'|i|gli|le|del|dello|della|dell'|dei|degli|delle|di|quel|quella|quello|quei|quelle)"
RIFERIMENTO = re.compile(r"(?:\b(?:accanto|vicino|di fianco|a fianco|affianco|di fronte|davanti|sopra|sotto|dietro|intorno|attorno|oltre|tra|fra|verso)(?: %s)*|\b(?:senza|del|dello|della|dell'|dei|degli|delle|sul|sullo|sulla|sull'|sui|sugli|sulle|nel|nello|nella|nell'|nei|nelle|col|con (?:il|la|le|i|lo|gli)))\s*$" % _ART)
# "porta" verbo e altri tranelli
NON_NOMI = re.compile(r"\bdove port[ai]\b|\bporta(?:mi|lo|la|li|le|ti|telo|tela)\b|^(?:rio |dai |ok )*porta (?:il|lo|la|le|gli|i|via|qui|un|una)\b|\bper terra\b|\ba terra\b|\bsulla terra\b|\b(?:alla|in) luce\b|\bin fondo\b|\bin tutt\w+ \w+\b|\b(?:ho|hai|ha|abbiamo|avete|hanno|aveva|avevi|avevo|gia|mai|ancora|avessi)(?: \w+){0,2}? lett[oi]\b|\blett[oi] (?:il|lo|la|l'|tutto|quello|quella|un|una|qualcosa)\b")
VERSI = [('dietro', r"\bdietro (?:di |a )?te\b|\balle (?:tue )?spalle\b|\bdietro$|^(?:e )?dietro\b|\bdi dietro\b|\bti giri\b"), ('davanti', r"\bdavanti a te\b|\bdi fronte a te\b|\bhai (?:di fronte|davanti)\b|\bdavanti$|\bdi fronte$"),
         ('destra', r"\b(?:alla |sulla |a )(?:tua )?destra\b|^destra$"), ('sinistra', r"\b(?:alla |sulla |a )(?:tua )?sinistra\b|^sinistra$"),
         ('alto', r"\bin alto\b|\b(?:sul|al|dal) soffitto\b|\blassu\b|\bsopra (?:di te|la (?:tua )?testa)\b"), ('terra', r"\bper terra\b|\bsul pavimento\b|\ba terra\b|\bin basso\b"), ('intorno', r"\b(?:intorno|attorno)(?: a te)?\b|\bnei paraggi\b|\bcosa c' e (?:in|nella) (?:questa |quella )?stanza\b|^(?:(?:e|rio|ma|allora|dimmi|ok|senti|quindi|invece) )*(?:che cosa|cosa|che) (?:ci )?ved[ie](?: (?:li|la|adesso|ora|da li|da qui|qui|qua|qui dentro|dentro|(?:nella|dentro la|in questa|in quella|in) (?:stanza|camera)|in giro|rio|io|tu|operatore|di bello|di interessante|di preciso|esattamente|intanto))*$|\bcosa ved[ie] (?:nella|in questa|qui|in giro)\b(?! (?:tasc|bors|man|foto|specchi))|\b(?:che )?cosa c' e (?:qui|qua|li)(?: (?:dentro|intorno|attorno|in giro|rio|adesso))*$|\bdescriv\w+ (?:la |quella |questa )?stanza\b|\bcom' e (?:la|quella|questa) stanza\b|" + r"\binteragi\w*|\bcosa (?:posso|puoi|possiamo) (?:usare|toccare|fare|prendere|esaminare|guardare) (?:qui|in questa (?:stanza|camera)|qui dentro|nella stanza)\b")]
VERSI = [(k, re.compile(v)) for k, v in VERSI]
_CLITICO = re.compile(r"\b\w{3,}(?:lo|la|li|le|ci)\b|\b(?:lo|la|li|le|ci) \w+i\b")
# "quella", "cos'e'?" da soli: non "questa stanza", non "cos'e' successo?"
_NON_COSE = r"(?! (?:altr[aei] )?(?:stanz\w*|gioc\w*|nav[ei]|stazion\w*|post[oi]|ser[ae]|nott[ei]|hotel|albergo|stori[ae]|volt[ae]|punt[oi]|moment\w*|mostr\w*|gente|person\w*|situazion\w*|gener[ei]|tip[oi]|part[ei]|mod[oi]|ragazz\w*|uom\w*|donn\w*|ospit[ei]|fest[ae]|parol[ae]|domand\w*|rispost\w*|lavor[oi]|sezion\w*|pian[oi]|corridoi\w*|mission\w*|partit[ae]|giorn[oi]|or[ae]|ann[oi]|guardi[ae]|vocin?[ae]?|radio|cos[ae]|che (?:hai detto|dici|e success\w*|mi hai|ti (?:ho|dico)))\b)"
DEITTICO = re.compile(r"\bquell[oaie]\b" + _NON_COSE + r"|\bquest[oaie]\b" + _NON_COSE + r"|\bla' in fondo\b|\blaggiu\b|\bl' altr[oa]\b" + _NON_COSE + r"|\bcos' e\b(?! (?:success|accad|capitat|stat[oa]))|\ba (?:che )?cosa serv\w*|\bcom' e\b(?! (?:andat|fuori|che|possibile|finit|success))|\bdove porta\b|\bcosa c' e (?:dietro|dentro|scritto)\b|^(?:e )?perche(?: no)?$")
APPOGGI = {'mobile', 'contenitore', 'letto', 'sedile', 'operatorio', 'sanitario'}   # su questi ci sono altre cose
SU = re.compile(r"\bsu(?:l|llo|lla|ll'|i|gli|lle)? ")
SENZA_ART = re.compile(r"^(?:un'|l'|(?:un|uno|una|il|lo|la|i|gli|le|due|tre)\s)\s*")
PER_CASO = re.compile(r"\b(?:c' ?e|ci sono) (?:per caso|forse|mica)\b")
ALTRO = re.compile(r"\baltr[oa]\b(?! (?:cosa|volta|stanza|parte|camera|modo|che)\b)")   # "l'altro comodino", "c'e' un altro comodino"
VEDE_LUI = re.compile(r"(?<!cosa )(?<!che )(?<!non )\b(?:(?:io )?(?:ci |lo |la |li |le )?vedo|io vedo|mi sembra di vedere)\b|\bnon (?:lo|la|li|le|ci) vedi\b|^(?:(?:ma|e|guarda|rio|scusa|no) )*(?:li |la )?(?:c' e|ci sono)\b(?! (?:qualcuno|qualche|altro|altri|altre)\b)")   # lui racconta che cosa vede sullo schermo
QUALCOSA = re.compile(r"\b(?:qualcosa|una cosa|delle cose|un oggetto|roba)\b")
_PUO = r"(?:posso|puoi|puo|possiamo|potrei|potresti|potremmo|potete|si puo|si possono|riesci a|riusciamo a|sai|c' e da|ci sono da|abbiamo da)"
_QUI = r"(?:qui|qua|li|da qui|qui dentro|adesso|ora|dentro|(?:in|nella|di|in questa|dentro la|della) (?:stanza|camera|posto)|in questo posto|da dove sei|nei paraggi|intorno)"
USABILI = re.compile(r"\b(?:con )?(?:che )?(?:cosa|cose|quali|che|oggett\w*)\b(?: \w+'?){0,6} interagi(?:re|amo|sci|r\w*|bil\w*)\b|^(?:(?:e|rio|ma|allora) )*(?:puo|puoi|possiamo) interagire(?: " + _QUI + r")*$"   # "con cosa puo' interagire nella stanza?"
                     r"|\b(?:che )?cosa(?: altro)? (?:(?:qui|qua|adesso|ora) )?" + _PUO + r" (?:usare|toccare|prendere|esaminare|guardare|controllare|manovrare|aprire|utilizzare|raccogliere|ispezionare)(?: " + _QUI + r")*(?: rio| operatore)?$"
                     r"|\b(?:che )?cosa(?: altro)? (?:(?:qui|qua|adesso|ora) )?" + _PUO + r" fare (?:\w+ )?" + _QUI + r"\b|\b(?:che )?cosa(?: altro)? (?:qui|qua) " + _PUO + r" fare\b"
                     r"|\b(?:quali|che) (?:cose|oggetti|roba)(?: \w+'?){0,3} " + _PUO + r" \w+|\bcosa (?:c' e|ci sta) (?:qui )?(?:di )?(?:utilizzabil\w*|usabil\w*|da (?:usare|toccare|esaminare|prendere))")   # la risposta le dice tutte, senza dire quali contano
# "raccogli la capsula", "prendi quello che c'e' sopra le razioni": un ordine detto a lei, non "hai preso", non "prendo"
RACCOGLI = re.compile(r"^(?:(?:rio|dai|ok|okay|allora|e|ma|si|no|ora|adesso|poi|su|ehi|senti|beh|quindi|bene|intanto|per favore|prima) )*(?:(?:puoi|potresti|riesci a|devi|dovresti|prova a|prova ad|cerca di|vai a|va' a|voglio che tu|vorrei che tu) )?(?:raccogli(?:ere|er|amo)?(?:l[aoei]|ne)?|raccolga|prend(?:i|ere|iamo|a)(?:l[aoei]|ne)?|prenderl[aoei]|pigli(?:a|are|al[aoei]|arl[aoei])|afferr(?:a|are|al[aoei]|arl[aoei])|recuper(?:a|are|al[aoei]|arl[aoei])|raccatt(?:a|are|al[aoei])|tira(?:re|l[aoei])? su)\b")
CURE = re.compile(r"\b(?:capsul\w*|cur[ae]|medicin\w*|medicament\w*|medikit|pillol\w*|fial[ae]|curativ\w*)\b")
DI_SUO = re.compile(r"\b(?:tu[ae]|hai|addosso|zaino|tasc\w*|bors[ae]|con te|per curart\w*|e curat\w*|curati)\b")   # quelle che ha gia': la usa
COSA_LI = re.compile(r"\b(?:quell[oaie]|cio|la cosa|le cose|la roba|l' oggetto|qualcosa) (?:(?:che )?(?:c' e|ci sono|sta|stanno|vedi|si vede|e|sono)\b|(?:li|la|a destra|a sinistra|per terra|a terra|sul|sulla|sopra|sotto|dietro)\b)")
NASCOSTA = re.compile(r"\b(sotto|dietro|dentro|accanto|dall' altra parte|fra|nella|nel)\b|^apri\b")   # prenderla vuol dire prima trovarla
INSISTE = re.compile(r"\b(?:prova(?:ci|re)?|riprova(?:ci)?|fallo|falla|insisti|sforzati|ancora una volta|ti prego|su dai|e dai|dai su)\b")


def pronome(n):
    """"aprila", "la vedi", "spostarle": un verbo di quelli che si fanno con le cose. "nulla", "della", "le luci" finiscono uguale ma non lo sono."""
    return any(re.search(r"\bvedi\b", m.group(0)) or any(reg.search(m.group(0)) for _, reg in AZIONI) for m in _CLITICO.finditer(n))


COMUNI = set("un una uno il lo la le i gli l' di a da in con su per tra fra e o che non piu del dello della dei degli delle al allo alla ai agli alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle col quella quello quelle quelli quei quel questa questo c' e' e' sei hai puoi vai vicino accanto fianco davanti dietro sopra sotto sembra forse uno due tre quattro dove cosa come scritto scritti scritta sono sapere sai dimmi guarda vedi".split())


class Capito:
    """voci = quelle giuste (una, o piu' d'una se non si capisce quale); azione = che cosa chiede di farne; sfondo = nessuna ha un ordine nel gioco; ordina = glielo sta dicendo di fare, non solo chiedendo"""
    def __init__(self, **k):
        self.__dict__.update({'voci': [], 'azione': None, 'nome': None, 'verso': None, 'assente': None, 'dubbio': False, 'pronome': False, 'ordina': False, 'id': None, 'usabili': None, 'arredo': (), 'raccogli': None}, **k)   # usabili = i nomi da dire tutti; raccogli = la voce dell'elenco che la prende, '' se da qui non ne vede

    @property
    def sfondo(self):
        return bool(self.voci) and not any(v.get('cosa') for v in self.voci)


class Spazio:
    def __init__(self, percorso):
        with open(percorso, encoding='utf-8') as fh:
            d = json.load(fh)
        self.scena, self.tutte, self.posti, self.in_piu, self.tappa = d['scena'], d['voci'], d.get('posti', {}), d.get('in_piu', ''), 'T04'
        for v in self.tutte:
            self._prepara(v)
        self.voci, self._altre, self.zone = self.tutte, {}, [z for z in d.get('zone') or () if z[0]]
        self.ambienti, self.zona_dei_posti, self.y = d.get('ambienti') or [], d.get('zona_dei_posti') or {}, None   # stanze a due piani (strumenti/prepara_ambienti.py): conta anche l'altezza
        if self.ambienti:
            self.zone = [[a[0], *a[3:]] for a in self.ambienti]

    def _prepara(self, v):
        v['_nomi'] = [k for k, _, _, reg in DIZIONARIO if reg.search(piatta(v['nome'] + ' ' + v.get('altri_nomi', '')))]
        v['_testa'] = v['_nomi'] and self._teste(piatta(v['nome'])) or []
        v['_detti'] = piatta(v['nome'] + ' ' + v.get('altri_nomi', ''))
        v['_parole'] = {w for w in piatta(' '.join((v['nome'], v['aspetto'], v.get('altri_nomi', '')))).replace("'", ' ').split() if len(w) > 3 and w not in COMUNI}
        v['_sue'] = {w for w in piatta(v['nome'] + ' ' + v.get('altri_nomi', '')).replace("'", ' ').split() if len(w) > 3 and w not in COMUNI}
        v['_alias'] = {k for k, rif in self._teste(piatta(v.get('altri_nomi', ''))) if not rif}
        v['_tratti'] = {k for k, reg in TRATTI.items() if reg.search(piatta(v['nome'] + ' ' + v['aspetto']))}
        return v

    def adesso(self, flag, accesi, tappa):
        """Le cose come sono in questo momento. "stati": [{"se": {"203": 1}, "accesi": [12], "spenti": [13], "nome"/"aspetto"/"dove"...: ..., "via": true}]: vale il primo con tutte le condizioni vere; "via" = adesso non c'e'"""
        self.tappa, self.voci = tappa, []
        for v in self.tutte:
            for i, x in enumerate(v.get('stati') or ()):
                nodi = accesi is not None and set(x.get('accesi', ())) <= set(accesi) and not set(x.get('spenti', ())) & set(accesi) or not x.get('accesi') and not x.get('spenti')
                if nodi and all((int(f) in flag) == bool(y) for f, y in (x.get('se') or {}).items()):
                    if (v['id'], i) not in self._altre:
                        self._altre[v['id'], i] = self._prepara(dict({k: y for k, y in v.items() if k != 'stati'}, **{k: y for k, y in x.items() if k not in ('se', 'accesi', 'spenti')}))
                    v = self._altre[v['id'], i]
                    break
            if not v.get('via'):
                self.voci.append(v)

    # ---------------------------------------------------------------- dove sta
    def rio(self, luogo, dati):
        """Posizione e direzione: quelle mandate dal gioco, o quelle fisse del mobile davanti a cui sta. Ritorna (x, z, giro) o None."""
        x, z, r = (dati.get(k) for k in ('x', 'z', 'gira'))
        if all(isinstance(q, (int, float)) for q in (x, z, r)):
            return x, z, r
        return tuple(self.posti[luogo]) if luogo in self.posti else None

    @staticmethod
    def _vicino(v, rio):
        (x, y, z), (a, b, c) = v['centro'], v['mezza']
        return min(max(rio[0], x - a), x + a), min(max(rio[1], z - c), z + c)

    def dove(self, v, rio):
        """(verso, metri): il verso si prende dal centro, la distanza dal punto piu' vicino della cosa"""
        px, pz = self._vicino(v, rio)
        m = math.hypot(px - rio[0], pz - rio[1]) / 10
        dx, dz = v['centro'][0] - rio[0], v['centro'][2] - rio[1]
        if v['mezza'][0] + v['mezza'][2] > 40 and m > .3:   # vetrate, pareti: conta il punto piu' vicino
            dx, dz = px - rio[0], pz - rio[1]
        s, c = math.sin(rio[2]), math.cos(rio[2])
        a = math.degrees(math.atan2(dx * c - dz * s, dx * s + dz * c))   # positivo = a sinistra
        return SETTORI[round(a / 45) % 8], m

    # che cosa sta sopra che cosa: "che c'e' sul comodino?"
    def appoggio(self, v):
        """Il mobile su cui sta una cosa, o None. Lo dice il nome ("la lampada sul comodino": quello piu' vicino), se no la posizione"""
        n = piatta(v['nome'])
        su = SU.search(n)
        if v['genere'] in ('parete', 'soffitto', 'pavimento', 'panorama', 'porta', 'finestra', 'macchia') and not su or v['centro'][1] - v['mezza'][1] > 21:
            return None
        altri = [w for w in self.voci if w is not v and w['genere'] in APPOGGI and max(w['mezza'][0], w['mezza'][2]) > max(v['mezza'][0], v['mezza'][2]) * .8 and not SU.search(piatta(w['nome'])) and (w.get('zona') or v.get('zona')) == (v.get('zona') or w.get('zona'))]
        if su:
            chi = n[su.end():].split()[0][:6]
            q = [w for w in altri if chi in w['_detti'] and self._fra(v, w) < 10]
            return min(q, key=lambda w: (not SENZA_ART.sub('', piatta(w['nome'])).startswith(chi), chi not in piatta(w['nome']), self._fra(v, w), math.hypot(v['centro'][0] - w['centro'][0], v['centro'][2] - w['centro'][2])), default=None)
        if any(r == 'di' for _, r in self._teste(n)) or self.quota(v) or v['genere'] in ('sedile', 'letto', 'mobile', 'specchio'):   # "lo specchio della cassettiera" ne fa parte; una sedia non sta sopra un tavolo
            return None
        basso = v['centro'][1] - v['mezza'][1]
        q = [w for w in altri if abs(v['centro'][0] - w['centro'][0]) <= w['mezza'][0] + 1 and abs(v['centro'][2] - w['centro'][2]) <= w['mezza'][2] + 1 and .35 * (w['centro'][1] + w['mezza'][1]) <= basso <= w['centro'][1] + w['mezza'][1] + 3]
        return min(q, key=lambda w: (w['genere'] == 'sedile', w.get('quante', 1) > 1, w['mezza'][0] * w['mezza'][2]), default=None)

    def sopra(self, w):
        """Le cose appoggiate su questo mobile, adesso"""
        return [v for v in self.voci if v is not w and self.appoggio(v) is w] if w['genere'] in APPOGGI else []

    @staticmethod
    def senza_dove(v):
        return re.split(r" su(?:l|llo|lla|ll'|i|gli|lle)?(?<=['a-z]) ?(?=\w)", v['nome'])[0].rstrip(',') if SU.search(piatta(v['nome'])) else v['nome']

    def cose_sopra(self, w):
        """"Sopra: ..." di un mobile, o '' """
        q = self.sopra(w)
        return ' Sopra: %s.' % '; '.join('%s (%s)' % (self.senza_dove(v), v['aspetto'].split(':')[0]) for v in q[:8]) if q else ''

    # stanze con piu' ambienti: "zona" = dove sta la cosa, "visto_da" = da quali zone si vede
    def zona(self, rio):
        """In che ambiente e' Rio: "zone" = [nome, x minimo, x massimo, z minimo, z massimo]; senza, quello della maggior parte delle cose che ha piu' vicine"""
        if self.ambienti:
            return next((a[0] for a in self.ambienti if a[1] <= self.y <= a[2] and a[3] <= rio[0] <= a[4] and a[5] <= rio[1] <= a[6]), None) if rio and self.y is not None else None
        q = next((q[0] for q in self.zone if rio and q[1] <= rio[0] <= q[2] and q[3] <= rio[1] <= q[4]), None)
        if q:
            return q
        q = sorted((self.dove(v, rio)[1], v['zona']) for v in self.tutte if v.get('zona'))[:7] if rio else []
        z = [x for _, x in q]
        return max(z, key=lambda x: (z.count(x), -z.index(x))) if z else None

    def zona_posto(self, luogo):
        """In che ambiente si sta quando si e' davanti a quel posto"""
        return self.zona_dei_posti.get(luogo) or (self.zona(tuple(self.posti[luogo])) if luogo in self.posti and self.zone and not self.ambienti else None)

    @staticmethod
    def si_vede(v, zona):
        return not zona or not v.get('zona') or zona == v['zona'] or zona in v.get('visto_da', ())

    @staticmethod
    def quota(v):
        basso, alto = v['centro'][1] - v['mezza'][1], v['centro'][1] + v['mezza'][1]
        return 'sul soffitto' if basso > 27 else 'in alto' if basso > 21 else 'per terra' if alto < 2.2 else ''

    @staticmethod
    def passi(m):
        return 'a portata di mano' if m < 1 else 'a due passi' if m < 2.5 else 'a qualche passo' if m < 5 else 'dall\'altra parte della stanza' if m < 12 else 'lontano da te'

    @staticmethod
    def inquadrata(v, vista):
        """E' dentro l'inquadratura? vista = {occhio, mira, focale, mezza_larga, mezza_alta} (il gioco li ha gia'). Senza occlusione: basta per scegliere fra due porte."""
        if not vista:
            return False
        e, t = vista['occhio'], vista['mira']
        f = [t[i] - e[i] for i in range(3)]; n = math.sqrt(sum(q * q for q in f)); f = [q / n for q in f]
        r = (-f[2], 0, f[0]); n = math.hypot(r[0], r[2]) or 1; r = (r[0] / n, 0, r[2] / n)
        u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
        d = [v['centro'][i] - e[i] for i in range(3)]
        q = sum(a * b for a, b in zip(d, f))
        if q <= 1:
            return False
        k = vista.get('focale', 544) / q
        return abs(sum(a * b for a, b in zip(d, r))) * k <= vista.get('mezza_larga', 398) and abs(sum(a * b for a, b in zip(d, u))) * k <= vista.get('mezza_alta', 224)

    # ---------------------------------------------------------------- di che cosa parla
    @staticmethod
    def _teste(n):
        """I nomi del dizionario nella frase, nell'ordine in cui compaiono: [(chiave, riferimento)]: None = e' la cosa di cui parla; 'di' (del tavolo, sul tavolo) o 'vicino' (accanto al tavolo) = dice solo dov'e'"""
        pulita = NON_NOMI.sub(lambda m: '#' * len(m.group(0)), n)
        come = lambda m: 'vicino' if re.search(r'accanto|vicino|fianco|fronte|davanti|dietro|intorno|attorno|oltre|verso', m.group(0)) else 'di'
        t = [(m.start(), -len(m.group(0)), k, (lambda x: x and come(x))(RIFERIMENTO.search(pulita[:m.start()]))) for k, _, _, reg in DIZIONARIO for m in reg.finditer(pulita)]
        t.sort()
        r, fine = [], -1
        for i, meno, k, rif in t:   # "sportelli dei distributori" sono due nomi; "luce" dentro "lucina" no
            if i >= fine:
                r.append((k, rif)); fine = i - meno
        return r

    def capisci(self, frase, rio=None, vista=None, ultima=None, voleva=None, appena=None):
        """ultima = le voci di cui si parlava un attimo fa (per "aprila"); voleva = che cosa aveva chiesto di farne, se Rio gli ha appena domandato quale; appena = l'ultima cosa chiesta, per "e dai, provaci"."""
        n = piatta(frase)
        azione = next((k for k, reg in AZIONI if reg.search(n)), None)
        verso = next((k for k, reg in VERSI if reg.search(n)), None)
        if not azione and appena and INSISTE.search(n):
            azione = appena
        nomi = [(k, r) for k, r in self._teste(n) if k not in SOLO_SE_C_E or any(re.search(r'\b%s' % re.escape(self._detto(n, k)[:5]), v['_detti']) for v in self.voci)]
        teste = [k for k, rif in nomi if not rif] or [k for k, _ in nomi[:1]]
        rif = [(k, r) for k, r in nomi if r and k not in teste[:1] and k not in ('soffitto', 'pavimento', 'parete')]   # quelli li dice gia' il verso (in alto, per terra)
        if ultima and nomi and all(r for _, r in nomi) and re.search(r"\bquell[oaie]\b|\bquest[oaie]\b", n):   # "no, quella accanto ai distributori": il nome c'e' solo per dire dove
            teste, rif = [], nomi
        elif nomi and all(r for _, r in nomi) and re.search(r"\bquell[oaie] (?:con|senza|del|dell|sul|nel|accanto|vicino|sopra|sotto|dietro)", n):   # "quello con la luce rossa": quale cosa sia non lo dice il nome
            return Capito(azione=azione, verso=verso)
        if not teste:
            if ultima and len(ultima) == 1 and verso in ('destra', 'sinistra') and '?' not in frase:   # si parlava del comodino: "vai a destra" e' quello a destra (guardando il letto, come lo vede lui)
                w = ultima[0] if ultima[0]['genere'] in APPOGGI else self.appoggio(ultima[0])
                q = [v for v in self.voci if w and re.search(r'\b%s\b' % verso, v['nome']) and (v is w or self._coppia([v, w]))]
                if q:
                    return Capito(voci=q[:1], azione=azione or 'avvicinati', pronome=True)
            if ultima and (pronome(n) or DEITTICO.search(n) or INSISTE.search(n) or len(n.split()) <= 4 and azione):
                scelta = self._scegli(ultima, n, rif, verso, rio, vista) if len(ultima) > 1 else ultima
                return Capito(voci=scelta, azione=azione or voleva, verso=verso, dubbio=len(scelta) > 1, pronome=True)
            if ultima and len(ultima) > 1:   # "Quale?" - "Quella liscia"
                scelta = self._scegli(ultima, n, rif, verso, rio, vista)
                if len(scelta) < len(ultima):
                    return Capito(voci=scelta, azione=azione or voleva, verso=verso, dubbio=len(scelta) > 1, pronome=True)
            return Capito(azione=azione, verso=verso)
        testa = teste[0]
        voci = [v for v in self.voci if v['_testa'] and v['_testa'][0][0] == testa or testa in v['_alias']] or [v for v in self.voci if testa in v['_nomi']]
        if not voci:   # un particolare di qualcos'altro: il bollino sul biglietto, i pulsanti sul pannello
            detto = re.compile(r'\b%s' % re.escape(self._detto(n, testa)[:6]))
            voci = [v for v in self.voci if detto.search(piatta(v['aspetto']))]
        if not voci:   # solo se la cerca davvero: "le piante in questo hotel le curate voi?" non chiede di vederne una
            cerca = azione or verso or re.search(r"\b(?:c' e|ci sono|vedi|vede|hai|quell\w*|quest\w*|dov' e|dove sono|trova\w*|qualche)\b", n)
            return Capito(nome=testa if cerca else None, azione=azione, verso=verso, assente=self._detto(n, testa) if cerca else None)
        if re.search(r"\bquant[ei]\b|\btutt[ei] (?:le|i|gli)\b|\bquali\b|\bche \w+[ei] (?:ci sono|vedi|hai)\b", n):   # "quante porte vedi?": tutte
            return Capito(voci=[v for v in voci if v['_testa'] and v['_testa'][0][0] == testa] or voci, nome=testa, azione=azione, verso=verso)
        if rio:   # nei corridoi lunghi "il vaso" e' uno di quelli che ha intorno
            voci = [v for v in voci if self.dove(v, rio)[1] <= 15] or voci
        altro = ALTRO.search(n) and self._altro(voci, n, rio, ultima, testa)
        scelta = self._scegli(altro or voci, n, rif, verso, rio, vista, testa, ultima)
        if len(scelta) == 2 and self._coppia(scelta) and azione in (None, 'guarda') or len(scelta) == 1 and azione in (None, 'guarda') and not altro and scelta[0]['genere'] in APPOGGI and not verso and (SU.search(n) or not azione or 'descriv' in n):   # "che c'e' sul comodino?" con due comodini: tutti e due, dice lei quale ha che cosa
            due = [v for v in voci if self._coppia([scelta[0], v]) and v is not scelta[0]]
            nette = {w[:6] for w in n.replace("'", ' ').split() if len(w) > 3 and w not in COMUNI} & {w[:6] for v in scelta[:1] for w in v['_parole']} - {w[:6] for v in due for w in v['_parole']}
            if len(due) == 1 and not nette and not (ultima and len(ultima) == 1 and re.search(r"\bquest[oa]\b|\bquell[oa]\b", n)):
                return Capito(voci=[v for v in voci if v in (scelta[0], due[0])], nome=testa, azione=azione, verso=verso)
        return Capito(voci=scelta, nome=testa, azione=azione, verso=verso, dubbio=len(scelta) > 1 and not self._insieme(n, scelta) and (len({v.get('cosa') for v in scelta}) > 1 or not scelta[0].get('cosa')))   # fra due distributori uguali non chiede quale: per il gioco sono la stessa cosa

    @staticmethod
    def _detto(n, testa):
        return next((reg.search(n).group(0) for k, _, _, reg in DIZIONARIO if k == testa and reg.search(n)), testa)

    @staticmethod
    def _insieme(n, voci):
        return bool(re.search(r"\b(?:tutt[eiao]|le|i|gli|quelle|quei|quegli|quante|quanti|ci sono)\b", n)) and len({v['genere'] for v in voci}) == 1 and not re.search(r"\bquell[ao]\b", n)

    def _altro(self, voci, n, rio, ultima, testa):
        """"L'altro comodino": non quello di cui si parlava; se non si parlava di uno solo, non quello che lei ha piu' vicino"""
        detto = self._detto(n, testa)[:6] if testa else ''
        q = [v for v in voci if detto in piatta(v['nome'])] or voci
        if len(q) < 2:
            return voci
        di_che = [v for v in q if ultima and len(ultima) == 1 and (v is ultima[0] or self.appoggio(ultima[0]) is v)]
        via = di_che[0] if di_che else min(q, key=lambda v: self.dove(v, rio)[1]) if rio else None
        return [v for v in q if v is not via]

    def _scegli(self, voci, n, rif, verso, rio, vista, testa=None, ultima=None):
        """Fra piu' cose con lo stesso nome vale, nell'ordine: come e' fatta o dov'e' (parole), da che parte di Rio, che cosa si vede sullo schermo, che cosa e' piu' vicino. A pari merito restano tutte: Rio chiede quale."""
        if len(voci) < 2:
            return voci
        parole = {w for w in n.replace("'", ' ').split() if len(w) > 3 and w not in COMUNI}
        capo = {w for w in (testa[:6], self._detto(n, testa)[:6]) if all(any(x[:6] == w for x in v['_parole']) for v in voci)} if testa else set()   # il nome che hanno tutte non distingue
        una = testa == 'porta' and self._detto(n, testa)[-1] in 'ao' and any(v.get('quante', 1) == 1 and self._detto(n, testa)[:5] in piatta(v['nome']) for v in voci)   # "una porta" non sono "le tre porte delle celle"
        punti, zona, detto = [], self.zona(rio), self._detto(n, testa) if testa else ''
        qualcuna = any(self.si_vede(v, zona) and detto[:5] in v['_detti'] for v in voci) and not any(z[0] in n for z in self.zone if z[0] != zona)
        for v in voci:
            sue = {w[:6] for w in parole} & {w[:6] for w in v['_parole']} - {k[:6] for k in v['_nomi'][:1]} - capo
            p, proprio = 4 * len(sue), len(sue - {detto[:6]})   # proprio = ha detto qualcosa che vale solo per questa
            p += 2 * bool(detto and SENZA_ART.sub('', piatta(v['nome'])).split()[0][:-1] == detto[:-1])   # "che c'e' sul letto?" e' il letto, non i cuscini sul letto; la lampada non e' il lampadario
            p -= 4 * bool(testa and not (v['_testa'] and v['_testa'][0][0] == testa))   # chiamata con un altro dei suoi nomi: vale un po' meno
            p += 4 * bool(testa and self._detto(n, testa) in piatta(v['nome'])) - 3 * bool(una and v.get('quante', 1) > 1)
            for r, come in rif:
                q = [w for w in self.voci if w is not v and w['_testa'] and w['_testa'][0][0] == r]
                if come == 'di' and r in v['_nomi']:   # "la porta delle celle": ce l'ha nel nome
                    p += 8; proprio += 1
                    continue
                if q:
                    d = min(self._fra(v, w) for w in q); proprio += d < 1; p += (8 if d < 1 else 5 if d < 20 else 0) if come == 'di' else 6 * (d < 20 and r not in v['_nomi'])
            if verso and rio:
                s, _ = self.dove(v, rio)
                p += 5 if s in (verso + ' a te', verso + ' di te', 'a ' + verso) or verso == 'alto' and v['centro'][1] > 21 or verso == 'terra' and v['centro'][1] < 2 else 2 if verso in s else 0
            p += 3 * self.inquadrata(v, vista) - 3 * bool(rio and self.dove(v, rio)[1] > 12)   # chi gioca dice "quella porta" di quella che vede sullo schermo; nei corridoi lunghi, di quelle vicine
            p += 4 * bool(v.get('zona') and re.search(r'\b%s\b' % re.escape(v['zona']), n)) + 3 * bool(ultima and len(ultima) == 1 and v is not ultima[0] and self.appoggio(v) in (ultima[0], self.appoggio(ultima[0]) or 0))   # "quello in camera"; la lampada del comodino di cui si parlava
            punti.append(p + (2 if self.si_vede(v, zona) else -12 if qualcuna and not proprio else 0) if zona else p)   # di due tavolini, quello che ha davanti e non quello dietro la porta, se non dice proprio quello ("il quadro sopra il letto")
        alto = max(punti)
        pari = [v for v, p in zip(voci, punti) if p == alto]
        if rio and len(pari) > 1 and len({v['nome'] for v in pari}) == 1 and not self._insieme(n, pari):
            return [min(pari, key=lambda v: self.dove(v, rio)[1])]   # tutte uguali: chiedere quale non ha senso, vale la piu' vicina
        gioco = [v for v in pari if v.get('cosa')]
        return gioco if gioco and voci[0]['genere'] != 'porta' else pari   # a pari merito vale la cosa che il gioco conosce: "i fogli" sono quelli del tavolo

    def _coppia(self, voci):
        """Due mobili uguali vicini, "a destra" e "a sinistra" della stessa cosa"""
        a, b = voci
        return a['genere'] in APPOGGI and re.sub(r'\b(?:destra|sinistra)\b', '', a['nome']) == re.sub(r'\b(?:destra|sinistra)\b', '', b['nome']) != a['nome']

    @staticmethod
    def _fra(a, b):
        return math.hypot(*(max(0, abs(a['centro'][i] - b['centro'][i]) - a['mezza'][i] - b['mezza'][i]) for i in (0, 2)))

    # ---------------------------------------------------------------- il testo per il modello
    def fisso(self, massimo=1100):
        """Le righe per le istruzioni fisse: solo lo sfondo (il resto e' gia' nell'elenco), per nome e posto, le piu' importanti prima, fino a `massimo` caratteri. I particolari arrivano quando servono."""
        r, lungo, gia = [], 0, set()
        for v in sorted((v for v in self.tutte if not v.get('cosa') and not any(x.get('via') for x in v.get('stati') or ())), key=lambda v: -v.get('peso', 1)):
            t = v['nome'] + (', ' + v['dove'] if v.get('dove') else '')
            if t in gia:   # quarantotto colonne si dicono una volta
                continue
            gia.add(t)
            if lungo + len(t) > massimo:
                break
            r.append(t); lungo += len(t) + 2
        return '; '.join(r) + '.' + (' ' + self.in_piu if self.in_piu else '')

    def voce(self, v, rio, asciutta=False, senza=None):
        d = ''
        if rio and not self.si_vede(v, self.zona(rio)):
            d = ' (da dove sei adesso non si vede)'
        elif rio:
            s, m = self.dove(v, rio)
            s = '' if senza and s in (senza + ' di te', senza + ' a te', 'a ' + senza) else s
            d = ' (%s)' % ', '.join(x for x in ((s, self.passi(m), '' if 'soffitto' in v['nome'] or senza in ('alto', 'terra') else self.quota(v)) if m > .3 else ('proprio dove sei',)) if x)
        if asciutta and v['genere'] in APPOGGI and rio and self.si_vede(v, self.zona(rio)):   # nel giro d'orizzonte: "la consolle, con sopra i guanti"
            q = self.sopra(v)[:4]
            return v['nome'] + d + (', con sopra ' + ', '.join(self.senza_dove(x) for x in q) if q else '')
        return v['nome'] + d + ('' if asciutta else ': ' + v['aspetto'] + (', ' + v['dove'] if v.get('dove') else '') + '.' + self.cose_sopra(v))

    def _validi(self, motivi, tratti):
        """Le frasi che valgono adesso: per la tappa ("da", "a") e per com'e' fatta la cosa ([tratto], [!tratto])"""
        r = []
        for x in [motivi] if isinstance(motivi, (str, dict)) else motivi or []:
            if isinstance(x, dict):
                if not x.get('da', 'T00') <= self.tappa <= x.get('a', 'T99'):
                    continue
                x = x['testo']
            m = re.match(r'\[(!?)(\w+)\](.*)', x)
            if m and ((m.group(2) in tratti) == bool(m.group(1)) or m.group(2) == 'verde' and not any('verde' in w['_tratti'] for w in self.voci if w['genere'] == 'porta')):
                continue   # "non ha la lucina verde" vale solo dove le altre porte ce l'hanno
            r.append(m.group(3) if m else x)
        return r

    def motivi(self, v, azione, giro=0):
        """I motivi veri per cui non la fa, dal genere, dalla misura, dall'altezza e dal momento. Mai "non serve", mai "non si puo'": sarebbe un aiuto per contrasto."""
        g, gen = _G['generi'].get(v['genere'], {}), _G['generali']
        grosso = max(v['mezza']) > 4
        ok = lambda m: self._validi(m, v['_tratti'])
        if 'mia' in v['_tratti'] and azione in MIE and 'mia' in gen:
            r = ok(gen['mia'])
        elif v['centro'][1] - v['mezza'][1] > 21 and azione not in ('guarda', 'leggi', 'spara', 'spegni', 'accendi'):
            r = ok(gen['alto'])
        else:
            r = ok(g.get(azione)) or next((x for x in (ok(g.get(k)) for k in COME.get(azione, ())) if x), []) or (ok(g.get('*')) if azione != 'avvicinati' else [])
            if not r and azione in ('sposta', 'spingi', 'prendi', 'lancia', 'tira') and grosso:
                r = ok(gen['grande'])
            r = r or ok(gen.get(azione)) or ok(gen['*'])
        return [r[(giro + i) % len(r)] for i in range(min(2, len(r)))]

    def intorno(self, verso, rio, n=5):
        """"Che c'e' dietro di te?": le cose da quella parte, prima le grandi e vicine. Interagibili e sfondo insieme, nello stesso modo."""
        r, zona = [], self.zona(rio)
        for v in self.voci:
            s, m = self.dove(v, rio)
            if m > 15 or not self.si_vede(v, zona):
                continue
            q = v['centro'][1]
            va = {'alto': q > 21, 'terra': q + v['mezza'][1] < 2.2, 'intorno': True}.get(verso, verso in s and q <= 27 and not (q + v['mezza'][1] < 2.2 and v.get('peso', 1) < 2))
            if va:
                r.append((v.get('peso', 1) * 2 - m / 3 + (s in ('davanti a te', 'dietro di te', 'a destra', 'a sinistra')), v))
        r.sort(key=lambda x: -x[0])
        scelte = []
        for _, v in r:   # al massimo due dello stesso genere, e niente cose che stanno sopra a una gia' scelta (gli schermetti nel tavolo)
            if not any(w['nome'] == v['nome'] for w in scelte) and sum(w['genere'] == v['genere'] for w in scelte) < (1 if v['genere'] == 'cella' else 2) and not any(w['genere'] in ('mobile', 'contenitore') and w is not v and abs(v['centro'][0] - w['centro'][0]) <= w['mezza'][0] and abs(v['centro'][2] - w['centro'][2]) <= w['mezza'][2] and v.get('peso', 1) <= w.get('peso', 1) or self.appoggio(v) is w for w in scelte):
                scelte.append(v)
        return scelte[:n if verso != 'intorno' else 7]

    def righe(self, c, rio, giro=0, ordine=True):
        """(righe da mettere sotto "SU QUELLO DI CUI PARLA, TU SAI", note accanto alla frase). ordine = gli sta dicendo di farlo (e il gioco non lo fa), non solo chiedendo"""
        r, note = [], []
        if c.dubbio:
            r += ['- ' + self.voce(v, rio) for v in c.voci[:4]]
            storto = c.verso in ('davanti', 'dietro', 'destra', 'sinistra') and rio and not any(c.verso in self.dove(v, rio)[0] for v in c.voci)
            note.append(('Da quella parte, per come sei girata tu, non ne hai: lui guarda dalla telecamera. ' if storto else '') + 'Può parlare di più di una di queste cose. Non scegliere tu: chiedigli quale, nominandole tutte per come sono fatte, in una frase, senza fargli notare che è stato vago.')
            return r, note
        if len(c.voci) > 3:
            vicine = sorted((v for v in c.voci if rio and self.dove(v, rio)[1] <= 15 and self.si_vede(v, self.zona(rio))), key=lambda v: self.dove(v, rio)[1])   # nei corridoi lunghi "quante ne vedi?" sono quelle che ha intorno
            quante = lambda q: sum(v.get('quante', 1) for v in q)
            r.append('- %s: %s.' % ('Da dove sei adesso ne vedi %d' % quante(vicine) if vicine and quante(vicine) < quante(c.voci) else 'In tutto %d' % quante(c.voci), '; '.join(dict.fromkeys(self.voce(v, rio, True) for v in (vicine or c.voci)[:6]))))
        else:
            r += ['- ' + self.voce(v, rio) for v in c.voci]
        if c.assente:
            note.append('Parla di "%s": %s. Diglielo a modo tuo, senza inventare niente e senza dire dove potrebbe essere; se qualcosa lì gli somiglia, puoi chiedergli se intende quello.' % (c.assente, _G['assenti'].get(c.nome, 'da dove sei non ne vedi')))
        elif c.voci and c.azione and c.azione != 'guarda' and (c.sfondo or ordine):
            m = self.motivi(c.voci[0], c.azione, giro)
            note.append(('Ti chiede una cosa che adesso non fai. Perché: ' if ordine else 'Se vuole sapere se si può, o perché no: ') + '; '.join(m) + '. Dillo a parole tue, partendo da quello che vedi, ' + ('piano, senza nessuna ironia' if c.voci[0]['genere'] in SERI else 'anche con ironia') + '. Non hai provato e non provi: non dire che l\'hai toccata, spinta o aperta. Non dire che è inutile o che non è importante.')
        elif c.voci and c.sfondo:
            note.append('Rispondi con quello che vedi da qui: un particolare preciso e quello che ne pensi. Quello che non è scritto non lo sai.')
        if any(v['genere'] in SERI for v in c.voci) and not any('senza nessuna ironia' in x for x in note):   # un corpo, il sangue: anche se il gioco li conosce
            note.append('Parlane piano, senza nessuna ironia: qui è morto qualcuno.' if any(v['genere'] == 'corpo' for v in c.voci) else 'Parlane piano, senza nessuna ironia; di chi o di che cosa sia non lo sai.')
        if c.verso and not c.nome and not c.pronome:
            if rio:
                x = self.intorno(c.verso, rio)
                r += ['- %s: %s' % ({'alto': 'In alto', 'terra': 'Per terra', 'intorno': 'Intorno a te', 'dietro': 'Dietro di te', 'davanti': 'Davanti a te', 'destra': 'Alla tua destra', 'sinistra': 'Alla tua sinistra'}[c.verso], '; '.join(self.voce(v, rio, True, c.verso) for v in x) if x else 'niente di particolare')]
                note.append('Dilla come la vedi: due o tre cose, non l\'elenco.')
        return r, note

    # ---------------------------------------------------------------- il controllo dopo
    PROVATO = re.compile(r"\bho (?:gia |appena |pure |anche )?(?:provat|spint|tirat|bussat|toccat|spostat|acces|spent|apert|rott|premut|sollevat)\w*|\b(?:la|lo|li|le|ci) (?:spingo|tiro|provo|apro|sposto|tocco|premo|accendo|spengo|salgo|busso)\b|\bnon si (?:muove|sposta|smuove|apre nemmeno)\b|\bniente da fare\b|\b(?:busso|spingo|tiro|salgo|provo a)\b")
    FUORI = re.compile(r"\binterag\w*|\bnon (?:e|sono) (?:importante|importanti|util[ei])\b|\bnon (?:ci )?serv(?:e|ono) a (?:niente|nulla)\b|\bdecorazion\w*|\bfint[aoei]\b|\bdisegnat\w*|\bdipint[ao] sul\b|\bsfondo\b|\bnon posso (?:usarl|interag)\w*|\bnon c' e niente da fare con\b")
    NEGA = re.compile(r"\bnon (?:la |lo |li |le |ne |ci |mi )?(?:vedo|trovo|risulta|e|sono)\b[^.!?]{0,25}\b(?:nessun\w*|%s)|\bnon c' e (?:nessun\w*|una|un|la|il) (?:\w+ )?(?:%s)\b|\bquale (?:\w+ )?(?:%s)\b|\bche (?:%s)\b")

    INUTILE = re.compile(r"\b(?:niente|nulla|nient' altro) (?:di|d') ?(?:\w+mente |troppo |tanto |molto |cosi |davvero )?(?:util\w*|importante|interessante|rilevante|prezioso)\b|\b(?:niente|nulla|nessun\w* \w+) che (?:\w+ ){0,2}?(?:serv\w+|aiut\w+|util[ei]|usar\w*)\b|\bnon (?:credo|penso|sembra\w*|mi sembra\w*|mi pare|pare)(?: che| proprio)? (?:ci |ti |mi )?serv\w+\b(?! (?:a|per) (?!niente|nulla|molto|granche|qualcosa))|\bnon si apr\w+ (?:mai|per nessuno)\b|\b(?:e|sono|sembra\w*|roba|cos[ae]) (?:\w+ )?inutil[ei]\b(?! che)")
    CHIUSA_DA_LUI = re.compile(r"(?<!non )\bmi (?:ci )?(?:avevi|hai|avresti|avete|avevate) (?:\w+ )?(?:chius|rinchius|imprigion|mess[oa] (?:in cella|dentro|li dentro))\w*|\bdove mi (?:chiudevi|tenevi|chiudesti)\b")

    NIENTE = re.compile(r"\bnon (?:ci |ne |la |lo |li |le |ti )?ved(?:o|e) (?:proprio |davvero )?(?:niente|nulla|nessun\w*|altro)\b|\bnon (?:la|lo|li|le) vedo\b|\bnon c' e (?:proprio |davvero )?(?:niente|nulla|altro|nient' altro)\b|\bti (?:stai sbagliando|sbagli|confondi)\b|\bte lo sei sognat\w*|\bhai le traveggole\b")
    RICORDO = re.compile(r"\bc' er(?:a|ano)\b|\ber(?:a|ano)\b|\bavev(?:a|ano|o|amo)\b|\bricord\w*|\bprima\b|\bho (?:visto|vist[aie]|lasciat\w|trovat\w)\b|\babbiamo (?:visto|vist[aie]|lasciat\w|trovat\w)\b")
    NON_VEDE = re.compile(r"\bnon (?:la|lo|li|le|ne|ci|si)? ?ved\w*|\bnon (?:lo )?so\b|\bnon ci sono (?:ancora |mai )?(?:entrat|stat)\w*")

    def altrove(self, risposta, rio, stata=(), chieste=()):
        """Ha chiesto che cosa vede, e lei descrive una cosa che da li' non si vede: il nome della cosa, o None. stata = ambienti dove e' gia' stata: quelle cose le puo' ricordare ("in camera c'era..."). chieste = ambienti nominati da lui"""
        zona = self.zona(rio)
        for f in re.split(r'(?<=[.!?|])\s+', risposta) if zona else ():
            m = piatta(f)
            for k, r in self._teste(m) if not self.NON_VEDE.search(m) else ():
                q = [v for v in self.voci if re.search(r'\b%s' % re.escape(self._detto(m, k)[:5]), v['_detti'])]   # la parola, non la famiglia: "tazza" e "bottiglia" stanno insieme nel dizionario
                if q and not any(self.si_vede(v, zona) for v in q):
                    dove = {v.get('zona') for v in q}
                    if not (dove & set(stata) and (self.RICORDO.search(m) or dove & set(chieste))):
                        return q[0]['nome']
        return None

    def guai(self, risposta, c):
        """[(codice, nota)] da aggiungere a quelli di controlli.py. Solo quando la frase parla di una cosa della stanza e nessun ordine e' partito."""
        n, r = piatta(risposta).replace("' ", "' "), []
        dette = piatta(' '.join(f for f in re.split(r'(?<=[.!?])\s+', risposta) if not f.endswith('?')))   # "con che cosa la apro?" non dice di averlo fatto
        if c.sfondo and self.PROVATO.search(dette) and not re.search(r"\bnon (?:l' ho|ho|la|lo|ci)\b", dette):
            r.append(('finto', 'non hai provato a fare niente: di\' perché non lo fai, non che l\'hai provato.'))
        if (c.voci or c.assente) and self.FUORI.search(n):
            r.append(('contrasto', 'non dire che una cosa è inutile, finta o non importante: di\' che cosa vedi.'))
        elif self.INUTILE.search(n):   # anche quando non parla di una cosa precisa: "dietro di te?" - "Niente di utile."
            r.append(('contrasto', 'non dire che lì non c\'è niente di utile e che una cosa non serve: che cosa conti non lo sai. Di\' solo che cosa vedi.'))
        if c.dubbio and c.azione and all(v['genere'] == 'porta' for v in c.voci) and any('corridoio' in v['nome'] for v in c.voci) and not re.search(r"\bcorridoi\w*|\busc\w+", n):
            r.append(('quale', 'chiedigli quale porta, e nominale tutte: anche quella del corridoio.'))
        if self.CHIUSA_DA_LUI.search(n):
            r.append(('ruoli', 'in cella ti ha chiusa Gino, non l\'operatore: lui ti ha tirata fuori.'))
        if c.voci and not c.dubbio and c.nome:
            nome = next(reg.pattern for k, _, _, reg in DIZIONARIO if k == c.nome)
            if re.search(self.NEGA.pattern % (nome, nome, nome, nome), n):
                r.append(('nega', 'quella cosa c\'è e la vedi: ' + c.voci[0]['nome'] + '.'))
        if c.assente:
            p = piatta(c.assente)[:5]
            for f in re.split(r'(?<=[.!?])\s+', risposta):
                m = piatta(f)
                if p in m and not re.search(r"\bnon (?:ne |ci |la |lo |li |le |c' |ce n' )?(?:ved|e\b|sono\b|ho\b|trov|risult|so\b)|\bnessun\w*|\bnemmeno\b|\bquale\b|\bmagari\b|\bsenza\b|\?", m + ('?' if f.endswith('?') else '')):
                    r.append(('inventa', 'qui non c\'è niente del genere: non dire che lo vedi.')); break
        return r


# ==================================================================== i punti d'aggancio (LEGGIMI.md). controlli, conferme, stanza_sim si importano dentro le funzioni: scena carica questo file mentre si sta ancora leggendo
_stanze = {}
CURVE, RAGGIO = {61, 62, 68, 77, 78, 79, 80, 88}, 729.5   # i corridoi lungo l'anello: spazio.json e la posizione di Rio sono raddrizzati (z = quanto si e' avanti nel corridoio), telecamera e "guarda" no. Stessa formula di basi/percezione/dati3d/pezzi.py
FISICHE = {'sali', 'spingi', 'rompi', 'bussa', 'sdraiati', 'lancia', 'pulisci', 'chiudi', 'spegni', 'mangia'}   # mosse che il gioco ha solo dove l'elenco della stanza le nomina
REGOLE = (("Se non è scritta, non c'è: non inventare oggetti",
           "Una cosa che non è scritta da nessuna parte non la vedi: di' che non la vedi, non dire che non c'è. Non inventare oggetti"),
          ("Se quello che chiede non è nell'elenco, o è stupido o pericoloso, di' a parole tue perché non lo fai.",
           "Se quello che chiede non è nell'elenco, o è stupido o pericoloso, non lo fai: di' il motivo vero, quello che darebbe una persona in quella stanza (com'è fatta la cosa, che cosa sai fare tu, che cosa rischi), mai \"non posso\" e basta. E non far capire se una cosa conta oppure no: per te sono tutte cose vere."))
RITOCCHI = (('; la porta per andarci è aperta', '; la porta per andarci scorre da sola quando arrivi'), (' A occhio, niente che ti serva davvero.', ''), (' Normali, si spostano; spostarle non serve a niente.', ' Normali, si spostano.'), (': niente di utile.', '.'), (': solo arredamento.', '.'))   # frasi dei pacchetti scritte a mano: una sbagliata, le altre dicono che cosa non conta, e il controllo dopo le butterebbe


def spazio(n=None):
    """Le cose della stanza n (senza numero: quella di adesso), o None se la stanza non ha ancora il suo elenco"""
    f = os.path.join(scena.STANZE, '%03d' % (S.SCENA if n is None else n), 'spazio.json')
    if f not in _stanze:
        _stanze[f] = Spazio(f) if DIZIONARIO and os.path.exists(f) else None
    return _stanze[f]


def di_la(flag, luogo=None):
    """La camera e' dietro una porta che si apre quando ci entra (spazio.json lo sa dallo stato della porta): prima, se di la' ci sia qualcuno lei non lo sa. Uguale in tutte le camere."""
    s = spazio()
    if not s or luogo in s.posti and s.zona_posto(luogo) not in ('soggiorno', 'ingresso'):
        return ''
    for v in s.tutte:
        if v['genere'] == 'porta' and 'fra il soggiorno e la camera' in v['nome']:
            for x in v.get('stati') or ():
                f = [int(k) for k in (x.get('se') or {})]
                if len(f) == 1 and f[0] not in flag:
                    return 'In camera da letto e in bagno non ci sei ancora entrata: se di là ci sia qualcuno, o qualcosa per terra, non lo sai, e non dici che non c\'è nessuno.'
    return ''


def _nel(z):
    return z if re.match(r"(?:nel|nella|nelle|nello|al|alla)\b|nell'|all'|davanti", z) else 'in ' + z if z in ('soggiorno', 'camera', 'bagno') else "nell'" + z if z[:1] in 'aeiou' else 'nel ' + z


def _zona(stanza, s=None):
    """L'ambiente dov'e' adesso: quello della posizione mandata dal gioco, se no quello del posto davanti a cui sta"""
    s = s or spazio()
    if not s or not s.zone:
        return None
    qui, posto = getattr(stanza, 'ambiente', None), s.zona_posto(stanza.luogo)
    return qui or posto if getattr(stanza, 'ambiente_a', None) == stanza.luogo else posto or qui   # la situazione preparata prima che arrivi: vale il posto dove sta andando


def _passata(s, flag):
    """La porta fra soggiorno e camera e' gia' stata aperta: di la' c'e' stata"""
    return {'camera', 'soggiorno'} if 'camera' in {z[0] for z in s.zone} and any('fra il soggiorno e la camera' in v['nome'] and v.get('stati') for v in s.tutte) and not di_la(flag) else set()


def _stata(stanza, s):
    """Gli ambienti di questa stanza dove e' gia' stata"""
    return set(getattr(stanza, 'stata', ())) | {s.zona_posto(stanza.luogo)} - {None} | _passata(s, stanza.flag)


def _luogo_di(c):
    """Il nome del posto dove sta una cosa del pacchetto, o che la cosa stessa e' ("bedroom" -> camera_da_letto)"""
    if c['id'] == 'porta':
        return 'ingresso'
    o = S.PACCHETTO.get('posti', {}).get(c['id'], {}).get('ordine')
    return c['area'] or (S.POSTI.get(o[0].lower()) if o else None)


def da_qui(stanza, c):
    """Una cosa del pacchetto si vede da dove sta? E se no, c'e' gia' stata? Ritorna 'vede', 'ricorda' o ''"""
    s = spazio()
    zona = _zona(stanza, s)
    if not zona:
        return 'vede'
    if 'sopra' in zona and 'di sotto' in c['nome'] or 'sotto' in zona and 'di sopra' in c['nome']:
        return 'ricorda' if any(('sotto' in zona) == ('sopra' in z) for z in _stata(stanza, s) if 'sopra' in z or 'sotto' in z) else ''
    voci = [v for v in s.voci if _chiave(v) == c['id']]
    posto = s.zona_posto(_luogo_di(c))   # le cose che l'elenco non ha (il coperchio, un pannello): dove si sta per guardarle
    if any(s.si_vede(v, zona) for v in voci) if voci else posto in (None, zona):
        return 'vede'
    return 'ricorda' if ({v.get('zona') for v in voci} | {posto}) & _stata(stanza, s) else ''


def ambienti(stanza):
    """Stanze con pareti, porte o piani in mezzo: che cosa da qui NON vede. La riga cambia solo quando cambia ambiente."""
    s = spazio()
    zona = _zona(stanza, s)
    if not zona or stanza.finita:
        return ''
    stata, chiuse = _stata(stanza, s), {}
    for v in s.voci:
        if v.get('zona') and not s.si_vede(v, zona):
            chiuse.setdefault(v['zona'], []).append(v)
    quante = {z: sum(v.get('zona') == z for v in s.voci) for z in chiuse}
    chiuse = {z: v for z, v in chiuse.items() if len(v) > 3 and len(v) * 2 > quante[z]}   # il lavandino visto dalla porta aperta non basta a dire che vede il bagno; l'ingresso da solo non conta
    if not chiuse:
        return ''
    r = ['Adesso sei %s: vedi solo quello che c\'è qui.' % _nel(zona)]
    prima = [z for z in chiuse if z in stata]
    mai = [z for z in chiuse if z not in stata and not (z in ('camera', 'bagno') and di_la(stanza.flag, stanza.luogo))]   # di quelle lo dice gia' di_la()
    if prima:
        r.append('Quello che c\'è %s da qui non lo vedi, di mezzo c\'è una parete o una porta: ci sei già stata, quindi puoi solo ricordarlo, e lo dici come un ricordo ("%s c\'era...").' % (' e '.join(map(_nel, prima)), _nel(prima[0])))
    if mai:
        r.append('Non ci sei ancora stata, e da qui non vedi che cosa c\'è: %s. Di quello che c\'è là non parli.' % ', '.join(map(_nel, mai)))
    if len(r) == 1:
        r[0] = r[0][:-1] + ', perché la porta è chiusa. Di quello che c\'è di là non parli.'
    return ' '.join(r)


def fra_le_altre(manca, stanza=None):
    """L'elenco delle cose non ancora guardate, da solo, sarebbe quello delle cose che contano: ci si mescolano due o tre mobili qualunque della stanza."""
    s, r, generi = spazio(), [], {}
    zona = _zona(stanza, s) if stanza else None
    prese = {k for x in manca for k, _ in Spazio._teste(piatta(x))[:1]}
    for v in sorted((v for v in s.voci if not v.get('cosa') and s.si_vede(v, zona) and v['genere'] in ('mobile', 'sedile', 'contenitore', 'decorazione', 'sanitario') and ',' not in v['nome']), key=lambda v: -v.get('peso', 1)) if s else ():
        if len(r) < min(4, max(2, 1 + len(manca) // 2)) and v['nome'] not in r and generi.get(v['genere'], 0) < 2 and not {k for k, _ in v['_testa'][:1]} & prese:
            r.append(v['nome']); generi[v['genere']] = generi.get(v['genere'], 0) + 1
    return sorted(manca + r, key=lambda x: zlib.crc32(x.encode())) if r else manca


def _dritto(p):
    r = math.hypot(RAGGIO - p[1], p[2])
    return [p[0], RAGGIO - r, RAGGIO * math.atan2(p[2], RAGGIO - p[1])]


def _curvo(p):
    r, a = RAGGIO - p[1], p[2] / RAGGIO
    return [p[0], RAGGIO - r * math.cos(a), r * math.sin(a)]


def _vista(rio, s):
    v = (rio.richiesta or {}).get('vista')
    return dict(v, occhio=_dritto(v['occhio']), mira=_dritto(v['mira'])) if v and s.scena in CURVE else v


# ---------------------------------------------------------------- le istruzioni fisse
def parole(lecite, s):
    """Le parole dell'inventario sono lecite, altrimenti "sangue", "coperte", "lavandino" farebbero buttare la risposta. Via "Il resto" scritto a mano: al suo posto c'e' l'elenco (stanza)."""
    q = spazio(s.SCENA)
    if not q:
        return None
    def ritocca(t):
        for a, b in RITOCCHI:
            t = t.replace(a, b)
        return t
    s.COSE = [dict(c, sempre=ritocca(c['sempre'])) for c in s.COSE if c['id'] != 'resto']
    for c in s.COSE:
        if c.get('dopo'):
            c['dopo'] = [type(x)(ritocca(y) if isinstance(y, str) and ' ' in y else y for y in x) for x in c['dopo']]
    return set(lecite) | {w[:5] for v in q.tutte for w in v['_parole']}


def stanza(testo):
    s = spazio()
    return testo + '\n- Il resto: ' + s.fisso() if s else None


def scheda(x):
    """Cambiano due regole di rio_TNN.txt, solo dove c'e' l'elenco delle cose. Se la frase non c'e' piu' resta quella che c'e' (occhi.py se ne accorge)."""
    s = spazio()
    if s:
        for a, b in REGOLE:
            x.testo = x.testo.replace(a, b)
        x.noto += ' ' + ' '.join(v['nome'] + ' ' + v['aspetto'] for v in s.tutte)


# ---------------------------------------------------------------- una frase
def prima(rio, _, d):
    rio.occhi, s = Capito(id=d['id']), spazio()
    if s:
        s.adesso(d['fatti'], d['accesi'], rio.scheda.tappa)
    if hasattr(rio, 'controlli'):
        rio.controlli.elenco, rio.controlli.gia_dette = False, rio.diario.dette_da_lei() if getattr(rio, 'diario', None) else ()
    if s and s.zone and hasattr(rio, 'stanza'):
        _dove_e(rio, s, d)


def _dove_e(rio, s, d):
    """In che ambiente e', e in quali e' gia' stata: lo dicono la posizione, i posti dove l'ha mandata (diario) e la porta della camera. Va con i salvataggi."""
    st, y = rio.stanza, (d.get('rio') or {}).get('y')
    if s.ambienti and d.get('vista') and not isinstance(y, (int, float)):
        y = d['vista']['mira'][1] - 9   # la telecamera guarda lei
    s.y = y
    qui = s.rio(st.luogo, d.get('rio') or {})
    st.ambiente = s.zona_posto(st.luogo) if s.ambienti and y is None else s.zona(qui) if qui else None
    st.ambiente_a = st.luogo
    x = rio.moduli.setdefault('percezione', {}).setdefault('stata', {}).setdefault(str(s.scena), [])
    nuove = {st.ambiente, s.zona_posto(st.luogo)}
    if getattr(rio, 'diario', None) and rio.diario.c_e():
        nuove |= {s.zona_posto(S.POSTI.get(o[-1].lower())) for _, _, _, o in rio.diario.ordini(s.scena) if S.POSTI.get(o[-1].lower())}
    nuove |= _passata(s, st.flag)
    x += sorted(z for z in nuove if z and z not in x)
    st.stata = tuple(x)


def _occhi(rio):
    return getattr(rio, 'occhi', None) or Capito()


def _dove(rio, s):
    return s.rio(rio.stanza.luogo, (rio.richiesta or {}).get('rio') or {})


def _puntate(rio, s):
    """Le voci della cosa sotto il puntatore. Il gioco ne dice il nome inglese ("Night stand"), l'elenco ha quello del pacchetto ("nightstand@2002"): vale quella del mobile che Rio ha davanti"""
    d = rio.richiesta or {}
    i, qui = re.sub(r'[\W_]', '', (d.get('indicato') or '').lower()), re.sub(r'\D', '', d.get('contesto') or '')

    def quanto(v):
        c, _, dove = (v.get('cosa') or '').partition('@')
        c = re.sub(r'[\W_]', '', c)
        if len(c) < 3:
            return 0
        return (1 if c == i else .95 if i in c or c in i else difflib.SequenceMatcher(None, c, i).ratio()) - .1 * bool(dove and qui and int(dove) != int(qui))
    if len(i) < 3:
        return []
    voti = [(quanto(v), v) for v in s.voci]
    alto = max((q for q, _ in voti), default=0)
    return [v for q, v in voti if q == alto and q >= .8]


def _di_che(rio, s, n=''):
    """Di che cosa si parlava: per "aprila", "e quella?". Ritorna (voci di cui si e' parlato nelle ultime due frasi, che cosa voleva farne se Rio ha chiesto quale, l'ultima cosa chiesta)"""
    x = rio.moduli.get('percezione', {}).get('di_che')
    puntate = _puntate(rio, s)
    if puntate and re.search(r"\bquest[oaie]\b", n):   # "e questo?": la indica adesso, qualunque cosa si dicesse prima
        return puntate, None, None
    if x and x['scena'] == s.scena and 0 <= rio.n - x['n'] <= 2:
        voci = [v for v in s.voci if v['id'] in x['voci']]
        return voci or None, x['voleva'], x['azione']
    return puntate or None, None, None   # non si parlava di niente: "che cos'e' quello?" e' la cosa sotto il puntatore


def _chiave(v):
    """L'id con cui la cosa sta nel cervello (S.COSE), o None se il gioco non ci fa niente"""
    c = v.get('cosa')
    return None if not c else 'porta' if S.VOCE_USCITA and _uscita(v) else S.PACCHETTO['cose'].get(c, {}).get('chiave', c)


def _uscita(v):
    fuori = {i for i, p in S.PACCHETTO['posti'].items() if p['tipo'] == 'uscita' or p.get('classe') == 'uscita'}
    return v['genere'] == 'porta' and (v.get('cosa') in fuori or S.PACCHETTO['cose'].get(v.get('cosa') or '', {}).get('posto') in fuori)


def _porta_e_basta(n):
    """"Apri la porta", "vai alla porta", "no, apri la porta": senza dire quale"""
    return not re.search(r"\b(?:quell|quest|altr)\w*", n) and not (set(n.replace("'", ' ').split()) - set("apri aprire apriamo prova provi riesci puoi potresti vai va andiamo torna avvicinati controlla guarda alla verso vicino fino dai su ok si no rio ad a la una porta e ma allora adesso ora per favore usa".split()))


def _proprio_quella(s, c, n, nominate):
    """La frase ha una parola che appartiene solo alla cosa di sfondo ("i fogli PER TERRA"), o nomina quelle del gioco solo per dire dove"""
    teste, dov = s._teste(n), n.find(s._detto(n, c.nome) if c.nome else '\0')
    if teste and all(rif for _, rif in teste[1:]) and not any(m and m.start() <= dov for m in (re.search(q['parole'], n) for q in nominate)):
        return True
    ids = {q['id'] for q in nominate}
    altre = {w[:4] for v in s.voci if _chiave(v) in ids for w in v['_parole']}   # quattro lettere: "sedia" e "sedie" sono la stessa parola
    return any(w[:4] in {x[:4] for v in c.voci for x in v['_sue']} - altre for w in n.split() if len(w) > 3)


def _gioco_lo_fa(v, azione):
    x = _chiave(v)
    return any(c == x and piatta(e).startswith(azione[:5]) for e, (c, _) in S.ORDINE_DI.items())


def _misto(c):
    """Piu' cose, sfondo e interagibili insieme ("quante porte vedi?", "quale?"): tutte con la stessa riga, nessuna con la scheda lunga"""
    return c.dubbio or len({v.get('cosa') for v in c.voci}) > 1


def capisci(rio, falso, frase):
    """Prima di tutto il resto: di che cosa parla? Una cosa di sfondo non puo' diventare un ordine, e "la porta" non e' sempre quella per uscire. True = non e' un ordine. None = decide il cervello, come sempre: un ordine vero non lo ferma mai."""
    s = spazio()
    if not s:
        return None
    import conferme, controlli
    from stanza_sim import Stanza
    aspetta = rio.conferma or rio.chiesta_uscita
    if aspetta and conferme.risposta(frase, rio.conferma['unita'][0]['voce'] if rio.conferma else 'esci nel corridoio', bool(rio.chiesta_uscita), rio.sicurezza) in ('si', 'dubbio'):
        return None   # "Esco?" - "Si', apri la porta."
    intesa, note = rio._orecchio(frase)
    n, qui, vista = piatta(intesa), _dove(rio, s), _vista(rio, s)
    c, basta = s.capisci(intesa, qui, vista, *_di_che(rio, s, n)), _porta_e_basta(n)
    if c.dubbio and not c.verso and not c.pronome and not ALTRO.search(n):   # davanti allo scaffale "lo scaffale" e' quello: non chiede quale
        mie = {x['id'] for x in S.COSE if x['area'] == rio.stanza.luogo and re.search(x['parole'], n)}
        sue = [v for v in c.voci if v.get('cosa') in mie or set(v.get('altre_cose') or ()) & mie]
        if len(sue) == 1:
            c = Capito(voci=sue, nome=c.nome, azione=c.azione)
    if c.nome == 'porta' and not c.pronome and not c.verso and basta:
        fuori = [v for v in s.voci if _uscita(v)]
        altre = [v for v in c.voci if v not in fuori and s.inquadrata(v, vista)]
        if altre and fuori and qui and not any(s.inquadrata(v, vista) or s.dove(v, qui)[0].startswith('davanti') for v in fuori):   # sullo schermo ci sono altre porte e quella per uscire no: chiede quale, uscita compresa
            c = Capito(voci=altre + fuori, nome='porta', azione=c.azione, dubbio=True)
        else:   # e' li' davanti, o non se ne vedono altre, o non si sa: come sempre, "Esco?"
            c = Capito()
    elif c.dubbio and c.azione and all(v['genere'] == 'porta' for v in c.voci) and controlli.uscita_chiara(intesa):   # "apri la porta ed esci": quale lo dice gia', e' quella per uscire. "Esco?"
        c = Capito()
    if c.pronome and c.voci and all(v['genere'] == 'porta' for v in c.voci) and re.search(r"\bcorridoi\w*|\busc\w*|\besc[aio]\w*|\bfuori\b", n):   # "Quale?" - "Quella del corridoio."
        fuori = [v for v in s.voci if _uscita(v)]
        c = Capito(voci=fuori, azione=c.azione, dubbio=len(fuori) > 1, pronome=True)
    porte = c.dubbio and all(v['genere'] == 'porta' for v in c.voci)   # "la porta", o "aprila" quando si parlava di porte
    if porte and not qui and not vista and any(map(_uscita, c.voci)):
        c = Capito()   # il gioco non dice da che parte guarda: come prima, "la porta" e' quella per uscire
    fuori = [v for v in s.voci if _uscita(v)]
    if c.dubbio and porte and c.azione and not c.pronome and len(fuori) == 1 and fuori[0] not in c.voci:   # se deve chiedere quale, quella per uscire c'e' sempre. "Aprila" no: e' una di quelle di cui si parlava
        c = Capito(voci=c.voci[:3] + fuori, nome=c.nome, azione=c.azione, verso=c.verso, dubbio=True, pronome=c.pronome)
    if not aspetta:
        x = da_prendere(rio, s, n, frase, qui)
        if x is not None:   # "raccogli la capsula": prenderla, non usarne una delle sue
            rio.occhi = c = Capito(id=(rio.richiesta or {}).get('id'), azione='prendi', raccogli=x)
            rio.conferma, rio.chiesta_uscita, rio.vicino = None, False, None
            rio.capita = {'intesa': intesa, 'note': note, 'k': 'libera', 'incerta': False}
            return True
    if USABILI.search(n) and not c.voci and not c.assente:
        c.verso, c.usabili = 'intorno', usabili(rio, s, qui)
        c.arredo = _arredo(rio, s, c.usabili, qui) if c.usabili else []
    rio.occhi = c
    c.id = (rio.richiesta or {}).get('id')
    if not c.voci and not c.assente and not c.verso:
        return None

    def non_e_un_ordine(k):
        if aspetta:
            rio.lasciata = rio.n   # un "va bene" detto dopo non vale piu' per la domanda di prima
        rio.conferma, rio.chiesta_uscita, rio.vicino = None, False, None
        rio.capita = {'intesa': intesa, 'note': note, 'k': k, 'incerta': False}
        return True
    if rio.in_lista and not basta:
        return None   # e' proprio una frase dell'elenco: decide il cervello, le righe sulla cosa restano
    vere = [v for v in c.voci if v.get('cosa')]
    domanda = controlli.classe(intesa, False) == 'domanda'
    # LA PRECEDENZA: se la frase nomina una cosa che il gioco conosce, lo sfondo non gliela porta via, a meno che le parole non dicano proprio quella e non si tratti di un'occhiata
    nominate = [q for q in Stanza.cose_in(intesa) if q['id'] != 'porta']
    if c.sfondo and nominate and not c.pronome:
        proprio = _proprio_quella(s, c, n, nominate)
        ids = {q['id'] for q in nominate}
        sue, zona = [v for v in s.voci if _chiave(v) in ids], s.zona(qui) if qui else None
        if not proprio and zona and sue and not any(s.si_vede(v, zona) for v in sue) and all(s.si_vede(v, zona) for v in c.voci):   # "guarda il tavolino" nel soggiorno: quello che ha davanti, non quello dietro la porta della camera
            if not di_la((rio.richiesta or {}).get('fatti') or (), rio.stanza.luogo):   # l'altro lo conosce: chiede quale
                rio.occhi = c = Capito(voci=c.voci[:2] + sue[:1], nome=c.nome, azione=c.azione, dubbio=True, id=c.id)
            return non_e_un_ordine('vago' if c.dubbio else 'domanda' if c.azione is None else 'libera')
        if not proprio:
            rio.occhi = Capito()
        porte = False
        if not proprio or c.azione in ('guarda', 'guarda_dentro', 'guarda_dietro', None) and not domanda:
            return None
    if porte and nominate:   # "la porta dell'infermeria": il gioco sa qual e'
        ids = {q['id'] for q in nominate}
        rio.occhi = Capito(voci=[v for v in c.voci if _chiave(v) in ids], azione=c.azione, nome=c.nome, id=c.id)
        return None
    if c.voci and not (c.pronome and any(x['gioco'] for x in rio.memoria.scambi[-1:])) and (c.sfondo or porte) and not (aspetta and len(n.split()) <= 3):
        return non_e_un_ordine('vago' if c.dubbio else 'domanda' if c.azione is None else 'libera')   # niente domanda al modello sugli ordini: mezzo secondo in meno, e nessun ordine che non c'entra
    # altre tre frasi che non possono essere un ordine del gioco: una cosa che qui non c'e'; una mossa che il gioco non ha con quella cosa ("sali sul tavolo"); "che c'e' dietro di te?"
    if c.assente:
        dov = n.find(c.assente)
        sua = next((q for q in nominate if any(m.start() <= dov < m.end() for m in re.finditer(q['parole'], n))), None)
        if sua:   # l'elenco delle cose non la nomina apposta (si raccoglie, o e' nascosta), ma il gioco la conosce
            if rio.stanza.visibile(sua):
                rio.occhi = Capito(id=c.id)
            return None
    niente = c.assente and not (nominate and not all(rif for _, rif in s._teste(n)[1:]))
    impossibile = vere and not c.dubbio and c.azione in FISICHE and not any(re.search(r'\b' + c.azione[:5], piatta(e)) for e in (*S.ORDINE_DI, *S.AZIONI))   # se qui un ordine con quel verbo c'e', decide la domanda sugli ordini
    da_che_parte = c.verso and not c.nome and not c.pronome and (domanda or bool(c.usabili))
    if (niente or impossibile or da_che_parte) and not aspetta and not rio.in_lista:
        return non_e_un_ordine('ordine' if impossibile else 'domanda' if da_che_parte or c.azione is None else 'libera')
    return None


def _nome(c):
    """"La sedia, vicino al tavolo" -> "la sedia" """
    t = c['nome'].split(',')[0].split(' (')[0]
    return t[0].lower() + t[1:] if re.match(r"(?:Il|Lo|La|I|Gli|Le|Un|Una|Uno)\b|L'", t) else t


def usabili(rio, s, qui):
    """Tutte le cose che da dove sta il gioco le lascia usare o guardare da vicino: i nomi, mescolati sempre allo stesso modo. Quelle non ancora trovate non ci sono."""
    st, posti = rio.stanza, S.PACCHETTO.get('posti', {})
    con_ordini = {c for e, (c, _) in S.ORDINE_DI.items() if scena.visibile(e, st.flag)}
    cose, zona = [c for c in S.COSE if c['id'] in con_ordini and st.visibile(c)], _zona(st, s)
    if not st.in_piedi:
        r = [c for c in cose if c['area'] == st.luogo]
        piu = [c for c in r if S.POSTO_ORDINE.get(st.luogo) and re.search(c['parole'], piatta(S.NOMI_LUOGO.get(st.luogo, '')))]   # il mobile stesso per ultimo
        if len(r) - len(piu[:1]) >= 1:
            return list(dict.fromkeys(_nome(c) for c in sorted((c for c in r if c not in piu[:1]), key=lambda c: zlib.crc32(c['id'].encode())) + piu[:1]))
    r = []
    for c in cose:
        if posti.get(c['id'], {}).get('tipo') == 'passaggio' and zona in ('soggiorno', 'ingresso', 'camera', 'davanti al bagno', 'bagno'):
            if s.zona_posto(_luogo_di(c)) == ('soggiorno' if zona == 'ingresso' else 'camera' if zona != 'soggiorno' else zona) or c['id'] == 'the_next_room':
                continue   # il soggiorno, quando e' in soggiorno
            r.append((c, 'la porta ' + re.sub(r"^l'", "dell'", re.sub(r"^il ", 'del ', re.sub(r"^la ", 'della ', _nome(c))))))
        elif da_qui(st, c) != 'vede':
            continue
        else:
            r.append((c, {'piani': 'le scale per l\'altro piano'}.get(c['id'], _nome(c))))
    r = [x for x in r if not x[1].startswith('la porta del soggiorno') or zona != 'soggiorno']
    if s.scena in CURVE and qui:   # nei corridoi lunghi, quelle che ha intorno
        d = {id(c): min((s.dove(v, qui)[1] for v in s.voci if _chiave(v) == c['id']), default=math.hypot(s.posti[c['id']][0] - qui[0], s.posti[c['id']][1] - qui[1]) / 10 if c['id'] in s.posti else 99) for c, _ in r}
        r = sorted(r, key=lambda x: d[id(x[0])]); r = [x for x in r if d[id(x[0])] <= 25][:8] or r[:4]
    if len(r) > 14:   # prima i mobili e i posti; quello che c'e' sopra lo dice da vicino
        r = [x for x in r if x[0]['area'] is None or x[0]['id'] in {c for c, v in S.ORDINE_DI.values() if v == 'vai'} or x[0]['id'] in posti] or r
    return list(dict.fromkeys(t for _, t in sorted(r, key=lambda x: zlib.crc32(x[0]['id'].encode()))))


def _arredo(rio, s, nomi, qui):
    """Una o due cose qualunque li' intorno, da mettere in mezzo alle altre: un elenco delle sole cose che il gioco conosce direbbe quali contano"""
    zona, r = _zona(rio.stanza, s), []
    prese = {k for x in nomi for k, _ in Spazio._teste(piatta(x))[:1]}
    capi = {(SENZA_ART.sub('', piatta(x)).split() or [''])[0][:5] for x in nomi}
    mobile = next((v for v in s.voci if not rio.stanza.in_piedi and _chiave(v) and _luogo_di(next((c for c in S.COSE if c['id'] == _chiave(v)), {'id': '', 'area': None})) == rio.stanza.luogo and s.sopra(v)), None)
    for v in sorted(s.sopra(mobile) if mobile else s.voci if rio.stanza.in_piedi else (), key=lambda v: (-v.get('peso', 1), zlib.crc32(v['id'].encode()))):
        k = {k for k, _ in v['_testa'][:1]}
        if v.get('cosa') or v['genere'] not in ('mobile', 'sedile', 'contenitore', 'decorazione', 'sanitario', 'luce') or ',' in v['nome'] or not s.si_vede(v, zona) or k & prese or SENZA_ART.sub('', piatta(v['nome'])).split()[0][:5] in capi or qui and s.dove(v, qui)[1] > 12:
            continue
        prese |= k; r.append(s.senza_dove(v))
        if len(r) == (1 if mobile else 2):
            break
    return r


def _capsule_qui(rio):
    """Gli ordini che adesso fanno trovare una capsula, come li conosce il gioco: [voce dell'elenco]. Se basta andarci, solo quello."""
    r, visti = [], set()
    for e in S.AZIONI:
        coda = rio.stanza.coda(e)
        if not coda or any(o.lower() in S.CURA for o in coda) or coda[0] in visti or not scena.visibile(e, rio.stanza.flag):
            continue
        p = rio._copia()
        for o in coda:
            prima_ = p.capsule
            if rio._esce([o], p) or not p.esegui(o)['valido']:
                break
            if p.capsule > prima_:
                if o != coda[-1]:
                    break
                r.append(e)
                if e.startswith('vai '):
                    visti.add(o)
    return r


def da_prendere(rio, s, n, frase, qui):
    """"Raccogli la capsula": la voce che la prende; '' se da qui non ne vede nessuna (e allora chiede dove); None = non parla di questo."""
    m = next((q for q in re.split(r'[,.;:!]+', rio._orecchio(frase)[0]) if RACCOGLI.match(piatta(q))), None)
    if not m or re.search(r"\bnon\b", n) or DI_SUO.search(n) or '?' in frase and not re.match(r"(?:(?:rio|e|ma|ok) )*(?:puoi|potresti|riesci)\b", piatta(m)):
        return None
    import controlli
    cura = bool(CURE.search(n))
    if controlli.classe(rio._orecchio(frase)[0], False) == 'racconta':
        return None
    if not cura and not COSA_LI.search(n):
        # "raccogli le razioni": per il gioco si dice "prendi le razioni"
        q = [] if re.search(r"\bprend\w+|\bpigli\w+", piatta(m)) or rio.in_lista else [e for e, (c, v) in S.ORDINE_DI.items() if v == 'prendi' and any(x['id'] == c and rio.stanza.visibile(x) and re.search(x['parole'], piatta(m)) for x in S.COSE)]
        q = [e for e in q if scena.visibile(e, rio.stanza.flag) and rio.stanza.coda(e)]
        return min(q, key=lambda e: len(rio.stanza.coda(e))) if q else None
    voci = _capsule_qui(rio)
    if not voci and not cura:
        return None
    c_di = {q['id']: q for q in S.COSE}
    def cosa(e):
        c = c_di.get(S.ORDINE_DI.get(e, (None,))[0])
        return c or next((q for q in S.COSE if S.POSTO_ORDINE.get(q['id']) == S.AZIONI[e][1]), None)
    def nomina(e):
        c = cosa(e)
        return bool(c and re.search(c['parole'], n)) or any(w[:5] in n for w in piatta(e).split()[2:] if len(w) > 4 and w not in COMUNI)
    dette = [e for e in voci if nomina(e)]
    for e in dette:
        x = NASCOSTA.search(piatta(e))
        if not x or x.group(1) and re.search(r'\b%s\b' % x.group(1), n):   # "la capsula sotto la cassettiera": dove sta lo dice lui
            return e
    if dette and not cura:
        return None
    altra = [q for q in S.COSE if rio.stanza.visibile(q) and re.search(q['parole'], n)]
    viste = []
    for e in voci:
        c = cosa(e)
        if NASCOSTA.search(piatta(e)) or c and da_qui(rio.stanza, c) != 'vede':
            continue
        d = min((s.dove(v, qui)[1] for v in s.voci if c and _chiave(v) == c['id']), default=9) if qui else 0
        if d <= (4 if e.startswith('vai ') else 9):
            viste.append((d, e))
    if viste and not (altra and not cura):
        return min(viste)[1]
    if not cura:
        return None
    if re.match(r"(?:(?:rio|dai|ok|allora|su) )*prend(?:i|ere|iamo) una? (?:capsul\w*|cura|medicin\w*)(?: curativ\w*| di cura)?$", piatta(m)) and not dette:
        return None   # "prendi una capsula", e intorno non ce n'e': vuol dire curarsi, come prima
    return ''


COMANDO = re.compile(r"(?:(?:rio|ok|okay|allora|e|ma|dai|su|adesso|ora|poi|ecco|bene|quindi|prova a|prova ad|puoi) )*(?:va'?|vai|andare|avvicinat[ie]|avvicinarti|vieni|raggiungi|spostati|mettiti|accostati|guardati|guardarti)\b")


def _guarda_di(chiave):
    return next((e for e, (c, v) in S.ORDINE_DI.items() if c == chiave and v == 'guarda'), None)


def vicina(rio, _, frase):
    """"Vai li'", "vai vicino alla lampada" quando ci e' gia' davanti: il gioco non ha un passo piu' in la', ha "guarda". Verso una cosa di sfondo che sta su un mobile del gioco: "vai" a quel mobile. "Guardati allo specchio" = lo specchio. E la scelta dopo "quale?".
    Ritorna la voce dell'elenco, o None. Da qui non parte niente: se fa avanzare il gioco, Rio prima chiede."""
    c, s = _occhi(rio), spazio()
    if c.raccogli:
        return c.raccogli
    if not s or len(c.voci) != 1 or c.dubbio or '?' in frase or rio.in_lista or rio.conferma or rio.chiesta_uscita:
        return None
    n, v = piatta(rio._orecchio(frase)[0]), c.voci[0]
    x = rio.moduli.get('percezione', {}).get('di_che') or {}
    scelta = c.pronome and x.get('voleva') and len(x['voci']) > 1 and rio.n - x['n'] <= 2
    comanda = any(COMANDO.match(piatta(q)) for q in re.split(r'[,.;:!]+', rio._orecchio(frase)[0])) or c.pronome and len(n.split()) <= 4   # "se vai vicino alla lampada ti scotti" non e' un ordine
    if not comanda or re.search(r"\bnon\b", n) or not (c.azione == 'avvicinati' or re.search(r"\bguardati\b", n) or scelta and c.azione == 'guarda'):
        return None
    aree, w = {q['id']: q['area'] for q in S.COSE}, s.appoggio(v)
    mie = [q for q in (v, w) if q and q.get('cosa')]
    attorno = mie or w and s.sopra(w) or s.sopra(v) or [q for q in s.voci if q['genere'] == 'letto' and s._fra(q, v) < 3]
    k = next((_chiave(q) for q in attorno if q.get('cosa')), None)
    luogo, posti = aree.get(k), {q['id'] for q in S.COSE if q['id'] in S.PACCHETTO['posti']}
    if not luogo:
        return None
    if luogo == rio.stanza.luogo or scelta and c.azione == 'guarda':
        e = _guarda_di(k) if mie and (k not in posti or scelta) else None
    else:
        e = next((e for e, (p, o) in S.AZIONI.items() if p is None and o == S.POSTO_ORDINE.get(luogo)), None) if c.sfondo or scelta else None
    return e if e in rio.possibili() else None


def quella_che_vede(rio, unita, frase):
    """"Guarda il vestito" nel soggiorno, con un vestito li' e uno in camera: l'elenco ha la stessa frase per tutti e due, vale quello che ha davanti"""
    c, s = _occhi(rio), spazio()
    qui = s and _dove(rio, s)
    if not unita or not qui or len(c.voci) != 1 or not c.voci[0].get('cosa') or not s.zone:
        return None
    zona, k, aree, r = s.zona(qui), _chiave(c.voci[0]), {q['id']: q['area'] for q in S.COSE}, []
    if not aree.get(k) or not s.si_vede(c.voci[0], zona):
        return None
    vista = lambda i: any(_chiave(v) == i and s.si_vede(v, zona) for v in s.voci)
    for u in unita:
        va, n = S.POSTI.get(u['ordini'][0].lower().split(' + ')[-1]) if len(u['ordini']) > 1 else None, piatta(frase)
        altra = next((q['id'] for q in S.COSE if q['area'] == va and (q['id'] == S.ORDINE_DI.get(u['voce'], (None,))[0] or re.search(q['parole'], n))), None)
        if altra and altra != k and va != aree[k] and not vista(altra):
            o = rio._esatta(frase, aree[k])
            e = o and next((e for e, (p, x) in S.AZIONI.items() if p == aree[k] and x == o[-1]), None)
            u = dict(u, voce=e, ordini=rio.stanza.coda(e)) if e else dict(u, voce=_guarda_di(k), ordini=rio.stanza.coda(_guarda_di(k)), via=None) if _guarda_di(k) else u   # "prendi il biglietto" con un biglietto sul comodino: non quello, mai visto, dentro il catalogo. Chiede
        r.append(u)
    return r


def fuoco(rio, cose):
    """Le schede lunghe delle cose nominate: "la porta" non porta piu' dentro quella del corridoio se si parla di un'altra"""
    c = _occhi(rio)
    if not c.voci and not c.assente:
        return None
    mie = {_chiave(v) for v in c.voci}
    return [] if _misto(c) else [q for q in cose if q['id'] in mie or q['id'] != 'porta' and not c.sfondo and not c.assente]


def registrate(rio, numeri):
    c = _occhi(rio)
    return [] if c.dubbio or c.voci and c.sfondo else None   # niente "Detto cosi', non capisco" se deve chiedere quale


def ricordi(rio, righe, frase, cose):
    c, s = _occhi(rio), spazio()
    if not s:
        return None
    qui = _dove(rio, s)
    if c.usabili:
        return righe   # l'elenco sta accanto alla frase
    if c.verso and not c.voci and not rio.stanza.in_piedi and qui:   # davanti a un mobile "che cosa vedi?" e' prima di tutto quello che ci sta sopra
        mie = [_nome(q) for q in S.COSE if q['area'] == rio.stanza.luogo and rio.stanza.visibile(q)]
        if len(mie) > 1 and c.verso in ('intorno', 'davanti'):
            davanti = ['Proprio davanti a te: %s.' % ', '.join(mie)]
            return davanti + (righe if cose else [x[2:] for x in s.righe(c, qui)[0]] + righe)
    if cose and not c.sfondo and not _misto(c):   # la cosa interagibile ha gia' la sua scheda: qui si aggiunge solo dove sta
        n = piatta(frase)
        piu = ['%s.%s' % (v['nome'], s.cose_sopra(v)) for v in c.voci[:2] if s.sopra(v)] if c.azione in (None, 'guarda', 'avvicinati') else []   # che cosa c'e' sopra lo dicono i dati, non la scheda scritta a mano
        piu += [s.voce(v, qui) for v in c.voci[:2] if not any(re.search(q['parole'], piatta(v['nome'].split(' su')[0])) for q in cose)]   # il biglietto che per il gioco e' "il comodino"
        piu += [x[2:] for x in _che_vede_lui(s, c, n, qui)[0]]
        if not qui or not re.search(r"\bdov\w*|\blontan\w*|\bvicin\w*|\bda che parte\b", n):
            return piu + righe if piu else None
        return piu + ['%s: adesso è %s.' % (v['nome'], ', '.join((lambda x: (x[0], s.passi(x[1])))(s.dove(v, qui)))) for v in c.voci[:2]] + righe
    return [x[2:] for x in s.righe(c, qui)[0] + _che_vede_lui(s, c, piatta(frase), qui)[0]] + righe


def tipo(rio, k, frase, intesa, incerta):
    """"Sembra che ti chieda di fare qualcosa, ma non e' una cosa che da qui puoi fare" diventa il motivo vero, anche per le cose interagibili (sali sul tavolo, spingi il distributore)"""
    c = _occhi(rio)
    if not c.voci:
        return None
    import controlli
    inizio = ' '.join(piatta(intesa).split()[:4])
    c.ordina = bool(c.azione) and not incerta and '?' not in frase and (controlli.chiede_azione(intesa) or c.pronome or not any(controlli.RE_DOMANDA.match(q) for q in controlli.pezzi(intesa)[:1]) and any(reg.search(inizio) for a, reg in AZIONI if a == c.azione))   # anche i verbi che controlli.py non conosce come ordini
    if k == 'ordine' and not incerta and c.azione and not c.dubbio and not _gioco_lo_fa(c.voci[0], c.azione):
        return 'libera'
    c.ordina = c.ordina and c.sfondo
    return None


def _che_vede_lui(s, c, n, qui):
    """(righe, note) quando lui dice che cosa vede, o chiede che cosa c'e' sopra una cosa. Una cosa vera non si nega: se li' non c'e' ma ce n'e' una uguale accanto, si dice quella"""
    righe, note = [], []
    zona = s.zona(qui) if qui else None
    lui, w = VEDE_LUI.search(n), c.voci[0] if c.voci else None
    if not w or c.dubbio or not s.si_vede(w, zona):
        return righe, note
    if QUALCOSA.search(n) and (lui or re.search(r"\b(?:sopra|sotto|dietro|dentro|accanto)\b", n)):
        if not s.sopra(w) or re.search(r"\b(?:sotto|dietro|dentro)\b", n):
            for x in s.voci:
                if x is not w and x['genere'] == w['genere'] and x['genere'] in APPOGGI and s.si_vede(x, zona) and s._fra(x, w) < 45 and s.sopra(x):
                    righe.append('- Lì vicino: %s.%s' % (x['nome'], s.cose_sopra(x)))
            note.append('Lui dallo schermo vede qualcosa in quel punto. Non dirgli che non c\'è niente e che si sbaglia: di\' che cosa vedi lì intorno, o che da dove sei quel punto non lo vedi bene.')
        else:
            note.append('Lui vede qualcosa lì sopra, e c\'è: digli che cosa.')
    elif lui and not PER_CASO.search(n):   # "c'e' per caso un tesserino?" e' una domanda, non dice che lo vede
        note.append('Lui dice che la vede, e ha ragione: c\'è e la vedi anche tu. Dillo, con un particolare.')
    elif SU.search(n) and any(map(s.sopra, c.voci)):
        note.append('Sopra ci sono le cose scritte dopo "Sopra": nominale tutte, dicendo dove se i mobili sono due. Non aggiungerne altre.')
    return righe, note


def note(rio, righe, frase, k):
    c, s = _occhi(rio), spazio()
    if not s:
        return None
    if c.raccogli == '':
        return ['Vuole che raccogli una capsula o una cura che c\'è in giro. Da dove sei non ne vedi: digli che non la vedi e chiedigli dove la vede lui, sopra o vicino a che cosa. Non usare una delle tue, non dire che ti curi e non dire che qui non ce ne sono.'] + righe
    if c.usabili:
        rio.controlli.elenco = True
        return ['Ti chiede con che cosa potete fare qualcosa qui. Intorno a te, da dove sei adesso, ci arrivi a: %s. Dille TUTTE, chiamandole così, in una o due frasi alla buona, mescolate come ti vengono%s. Quali di queste cose contino non lo sai e non lo dici. Mai "non lo so", mai "sì" e basta.' % ('; '.join(c.usabili), ', e in mezzo puoi metterci anche ' + ' o '.join(c.arredo) if c.arredo else '')] + [x for x in righe if not x.startswith(('Che cosa hai esattamente dietro', 'Non si capisce quale cosa'))]
    qui = _dove(rio, s)
    if qui:
        righe = [x for x in righe if not x.startswith('Che cosa hai esattamente dietro')]   # adesso si sa
    if not (c.voci or c.assente or c.verso):
        return righe
    righe = [x for x in righe if not x.startswith(('Non si capisce quale cosa intende', 'Qui puoi raccontare') if c.dubbio else 'Non si capisce quale cosa intende')]
    volte = 0
    if c.azione:   # se insiste, ogni volta un altro motivo. Una frase conta una volta sola, anche se la risposta si rifa'
        giri = rio.moduli.setdefault('percezione', {}).setdefault('giri', {})
        chi = '%s|%s|%s' % (s.scena, c.voci[0]['id'] if c.voci else c.nome, c.azione)
        volte, ultima = giri.get(chi, [-1, None])
        if ultima != rio.n:
            volte += 1
        giri[chi] = [volte, rio.n]
        for x in list(giri)[:-40]:
            del giri[x]
    n, vicina_ = piatta(rio._orecchio(frase)[0]), c.azione == 'avvicinati' and len(c.voci) == 1 and qui and s.si_vede(c.voci[0], s.zona(qui)) and s.dove(c.voci[0], qui)[1] < 1.5
    piu = _che_vede_lui(s, c, n, qui)[1]
    if vicina_:
        piu.append('Ci sei già accanto: non ti serve muoverti. Diglielo in poche parole e di\' che cosa vedi lì.')
    if c.verso and qui:
        piu.append('Parla solo di quello che è scritto in quella riga: il resto della casa da qui non lo vedi.' if s.zone else '')
    n_ = piatta(frase).replace("'", ' ')   # "quello con i guanti": la cosa sopra il mobile l'ha detta lui per nome, si parla di quella e non di un'altra li' vicino
    detta = [(v, w) for w in c.voci[:2] for v in s.sopra(w) if (q := SENZA_ART.sub('', piatta(s.senza_dove(v))).split()) and len(q[0]) > 3 and re.search(r'\b%s' % re.escape(q[0][:max(4, len(q[0]) - 1)]), n_)] if not c.dubbio and not c.assente else []
    if len(detta) == 1:
        piu = piu + ['Ha nominato proprio questo: %s (%s), sopra %s. Parla di quello, nominalo, e non scambiarlo con altre cose lì intorno.' % (s.senza_dove(detta[0][0]), detta[0][0]['aspetto'].split(':')[0], detta[0][1]['nome'])]
    return [x for x in s.righe(Capito(**dict(c.__dict__, azione=None)) if vicina_ else c, qui, volte, c.ordina)[1] + piu if x] + righe


def problemi(rio, trovati, x, frase):
    s = spazio()
    if x['dico'] and not x.get('ordini') and getattr(rio, 'diario', None):
        import diario
        if diario.NEGA_DETTO.search(piatta(x['dico'])) and (q := rio.diario.detto_prima(frase)):
            trovati = trovati + [('nega', 'quelle parole le hai dette davvero, poco fa: rileggi i ricordi qui sopra e rispondi con quelle.')]
    if not s or x.get('ordini') or not x['dico']:
        return trovati
    gia = {c for c, _ in trovati}
    c, qui, n, r = _occhi(rio), _dove(rio, s), piatta(frase), []
    if c.voci and not c.dubbio and (not qui or s.si_vede(c.voci[0], s.zona(qui))) and s.NIENTE.search(piatta(x['dico'])) and (VEDE_LUI.search(n) or not c.azione and SU.search(n) and any(map(s.sopra, c.voci))):
        sotto = QUALCOSA.search(n) and not s.sopra(c.voci[0])
        r.append(('nega', 'lui vede qualcosa lì: non dirgli che non c\'è niente. Di\' che cosa vedi intorno, o che da dove sei non lo vedi bene.' if sotto else 'quella cosa c\'è e la vedi: %s.%s' % (c.voci[0]['nome'], s.cose_sopra(c.voci[0]))))
    if c.usabili:
        manca = mancano(c.usabili, x['dico'])
        return [q for q in trovati if q[0] != 'indizio' or s.INUTILE.search(piatta(x['dico']))] + ([('elenco', 'mancano queste, dille insieme alle altre: %s.' % ', '.join(manca))] if manca else [])
    if c.raccogli == '' and re.search(r"\bmi curo\b|\bla uso\b|\bho (?:usato|preso|raccolt)\w*|\bnon (?:c' e|ci sono|ce n')", piatta(x['dico'])):
        r.append(('finto', 'non ti sei curata e non hai raccolto niente: di\' solo che da qui non la vedi e chiedi dove.'))
    if not c.voci and not c.assente and qui and s.zone and (c.verso or re.search(r"\bved\w+|\bstanza\b|\bqui\b|\bintorno\b|\bc' e\b|\bci sono\b", n)):
        q = s.altrove(x['dico'], qui, _stata(rio.stanza, s), [z[0] for z in s.zone if re.search(r'\b%s\b' % re.escape(piatta(z[0]).split()[-1]), n) and z[0] != s.zona(qui)])
        if q:
            r.append(('altrove', 'da dove sei adesso non si vede (%s): parla solo di quello che hai intorno, scritto accanto alla sua frase.' % q))
    return trovati + [q for q in r + s.guai(x['dico'], c) if q[0] not in gia]


def mancano(nomi, detto):
    """Quali di quelle cose non ha nominato. Con lo stesso nome ("la vetrina uno", "la vetrina due") basta il nome"""
    n = piatta(detto)
    capo = lambda t: (SENZA_ART.sub('', piatta(t)).split() or [''])[0]
    r = []
    for t in nomi:
        w = capo(t)
        k = w[:max(4, len(w) - 2)] if len(w) > 4 else w[:max(2, len(w) - 1)]
        propria = [x for x in SENZA_ART.sub('', piatta(t)).split()[1:] if len(x) > 4] if sum(capo(y) == w for y in nomi) == 2 else []   # "la porta del corridoio" e "la porta della camera": tutte e due
        if not re.search(r"\b%s" % re.escape(k), n) or propria and not any(x[:5] in n for x in propria):
            r.append(t)
    return r


def riserva(rio, testo):
    """Il modello non e' riuscito a chiedere quale porta: lo chiede il programma, nominandole tutte. Lo stesso per l'elenco delle cose che si possono usare"""
    c = _occhi(rio)
    if c.usabili:
        q = list(c.usabili)
        q[1:1] = c.arredo[:1]   # in mezzo
        t = ', '.join(q[:-1]) + ' e ' + q[-1] if len(q) > 1 else q[0]
        return rio.caso.choice(('Allora, a portata ho %s. Da dove comincio lo dici tu.', 'Vediamo: %s. Scegli tu.', 'Qui ci sono %s. Dimmi tu.')) % t
    if c.raccogli == '':
        return 'Da qui non la vedo. Tu dove la vedi, vicino a che cosa?'
    if not (c.dubbio and c.azione and c.voci and all(v['genere'] == 'porta' for v in c.voci)):
        return None
    q = list(dict.fromkeys(re.sub(r'^(?:la|una) porta\b', 'quella', v['nome']) for v in c.voci))[:4]
    return 'Quale porta? ' + (', '.join(q[:-1]) + ' o ' + q[-1]).capitalize() + '?' if len(q) > 1 else None


def dopo(rio, r):
    """Vale piu' quello che ha detto lui, poi quello che ha nominato lei"""
    c, s = _occhi(rio), spazio()
    if not s:
        return None
    from stanza_sim import Stanza
    r['occhi'] = {'voci': [v['id'] for v in c.voci], 'azione': c.azione, 'sfondo': c.sfondo, 'dubbio': c.dubbio, 'assente': c.assente, 'verso': c.verso}   # per le prove
    x = None
    if c.raccogli and not c.raccogli.startswith('prendi') and rio.conferma and not r['ordini']:   # l'ordine del gioco e' "guarda le razioni", lui ha detto "prendi la capsula"
        r['dice'] = rio.caso.choice(('Allora, la prendo?', 'Vado a prenderla?', 'La raccolgo?'))
        if rio.memoria.scambi:
            rio.memoria.scambi[-1]['rio'] = r['dice']
    if c.voci:
        x = {'voci': c.voci, 'voleva': c.azione if c.dubbio else None, 'azione': c.azione}
    elif r['via'] == 'modello' and not r['gioco'] and not Stanza.cose_in(r['frase']):
        q = s.capisci(r['dice'])
        if q.voci and q.sfondo and not q.dubbio:
            x = {'voci': q.voci, 'voleva': None, 'azione': None}
    if x:
        rio.moduli.setdefault('percezione', {})['di_che'] = dict(x, voci=[v['id'] for v in x['voci']], n=rio.n, scena=s.scena)
    return r


def guarda(rio, _, x):
    """Dove girare gli occhi mentre parla: solo se parla di una cosa sola, da ferma, e non e' alle sue spalle"""
    c, s = _occhi(rio), spazio()
    if not s or c.id != x['id'] or len(c.voci) != 1 or x['ordini'] or x['programma'] or (rio.richiesta or {}).get('rio', {}).get('cammina'):
        return None
    qui = _dove(rio, s)
    p = c.voci[0]['centro']
    return (_curvo(p) if s.scena in CURVE else p) if qui and s.si_vede(c.voci[0], s.zona(qui)) and s.dove(c.voci[0], qui)[0] != 'dietro di te' else None
