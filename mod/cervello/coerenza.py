# Quello che Rio dice di se' va d'accordo con tutto il gioco? Controllo senza modello, molto meno di un millesimo di secondo.
# Legge fatti_di_rio.jsonl (ANTICIPAZIONI): il testo dei fatti non arriva mai al modello, solo la nota "correggi" quando ha sbagliato.
#   c = Coerenza(percorso_fatti, 'T04')
#   Coerenza(percorso_fatti, 'T07', aperti)   con i momenti: conta quali fatti sono aperti, non la tappa
#   c.problemi(testo)      -> [(codice, nota per farla riprovare)]  come Controlli.problemi
#   c.ricordo_buono(testo) -> False se il ricordo "di te" contraddice il gioco o nomina cose che devono ancora succedere
import json, re, unicodedata


def tappa_n(x):
    return int(x[1:]) if re.fullmatch(r'T\d\d', x or '') else 99   # 'mai' = 99


def pulito(t):
    t = unicodedata.normalize('NFD', t.lower().replace('’', "'"))
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9'.,;:!?]+", ' ', t)).strip()


def leggi_fatti(percorso):
    with open(percorso, encoding='utf-8') as fh:
        return [d for d in map(json.loads, fh) if 'id' in d]


PERSONE = [(re.compile(a), b) for a, b in (
    (r"\b(?:gli )?(?:hai|ha|ho) (?:detto|raccontato|confessato|ammesso) (?:che|di)\b", ' '), (r"\b(?:lei|rio) ", ' '),
    (r"\b(?:hai|ha) (?=\w+ anni\b|un |una |il |due |tre |fratell|sorell)", 'ho '), (r"\b(?:sei|e) (?=\w*(?:nat[ao]|cresciut|laureat|allergic|fidanzat|sposat|astemi|cattolic|cristian|italian|american|frances|ingles)|tutt)", 'sono '),
    (r"\b(?:tuo|suo) ", 'mio '), (r"\b(?:tua|sua) ", 'mia '), (r"\bi (?:tuoi|suoi) ", 'i miei '), (r"\ble (?:tue|sue) ", 'le mie '),
    (r"\b(?:parli|parla) ", 'parlo '), (r"\b(?:vivi|vive) (?=a |ad |in )", 'vivo '), (r"\b(?:abiti|abita) ", 'abito '), (r"\b(?:adori|adora) ", 'adoro '), (r"\bti piac", 'mi piac'),
    (r"\b(?:facevi|faceva) (?=la |l')", 'facevo '), (r"\b(?:lavoravi|lavorava) ", 'lavoravo '), (r"\b(?:pulisci|pulisce)\b", 'pulisco'),
    (r"\bil caffe (?:lo )?(?:prendi|prende|bevi|beve) ", 'il caffe lo prendo '), (r"\b(?:prendi|prende|bevi|beve) il caffe ", 'il caffe lo prendo '), (r"\bnon (?:bevi|beve) ", 'non bevo '))]

NEGA = {'non', 'ne', 'mai', 'mica', 'nessun', 'nessuno', 'nessuna', 'niente', 'nemmeno', 'neanche', 'neppure', 'magari', 'senza'}


BASE = 4   # T04, la prima stanza: i fatti di li' (e di prima) sono sempre aperti


class Aperti:
    """Quali fatti sa, o racconta, Rio adesso. ids = quelli dei momenti gia' passati (campo "apre" di momenti.json); None = i momenti non ci sono, si va a tappe."""
    def __init__(self, tappa, ids=None, da=()):
        self.t, self.ids, self.da = tappa_n(tappa), None if ids is None else set(ids), dict(da)   # da: id -> tappa scritta nel fatto

    def __call__(self, i, da=None):
        n = tappa_n(da or self.da.get(i))
        return self.t >= n if self.ids is None else i in self.ids or n <= BASE

    def nuovo(self, i, da=None):
        """Aperto adesso ma non nella prima stanza."""
        return self(i, da) and tappa_n(da or self.da.get(i)) > BASE


def alternative(reg):
    """'pietra (?:a|b)|kraft' -> ['pietra (?:a|b)', 'kraft']"""
    r, livello, i = [''], 0, 0
    while i < len(reg):
        c = reg[i]
        if c == '\\':
            r[-1] += reg[i:i + 2]; i += 2
            continue
        livello += (c == '(') - (c == ')')
        if c == '|' and not livello:
            r.append('')
        else:
            r[-1] += c
        i += 1
    return r


class Coerenza:
    def __init__(self, percorso, tappa, aperti=None, finiti=(), sa='', solo_se=None):
        """aperti = un Aperti, o gli id, o None (a tappe); finiti = id di fatti che non valgono piu' (tabella dei divieti); sa = il testo dei fatti nuovi che ormai conosce: le parole scritte li' non sono piu' vietate; solo_se = id -> di che cosa si deve parlare perche' la smentita valga"""
        self.solo_se = solo_se or {}
        self.fatti = leggi_fatti(percorso)
        a = aperti if isinstance(aperti, Aperti) else Aperti(tappa, aperti)
        finiti = set(finiti) | {x for d in self.fatti if d.get('supera') and a(d['id'], d['da']) for x in d['supera']}
        # una smentita vale sempre per cio' che e' vero di lei; per quello che crede o nasconde, solo finche' lo crede o lo nasconde
        # (quello che crede finisce quando un fatto lo supera: con i momenti "aperto" vuol dire che lo crede, non che ha smesso)
        crede = lambda d: a.ids is not None or a.t < tappa_n(d['da'])
        vale = lambda d: d['id'] not in finiti and (d['classe'] in ('APERTO', 'NON DETTO') or (crede(d) if d['classe'] == 'CREDE' else not a(d['id'], d['da'])))
        self.regole = [(d['id'], re.compile(d['smentita']), d['correggi'], re.compile(d['salvo']) if d.get('salvo') else None) for d in self.fatti if d.get('smentita') and vale(d)]
        self.finte = [(d['id'], re.compile(d['se_lui']), re.compile(d['finge']), d['finge_nota']) for d in self.fatti if d.get('finge') and vale(d)]   # i segreti non li dice, ma non finge di non saperli
        chiuso = lambda d: d['id'] not in finiti and (tappa_n(d['da']) > BASE if a.ids is not None and d['classe'] in ('CREDE', 'NON DETTO') else not a(d['id'], d['da']))   # di questi "aperto" vuol dire solo che valgono: le parole restano vietate
        sa = pulito(sa)
        parole = [p for d in self.fatti if d.get('parole') and chiuso(d) for p in ([d['parole']] if not sa else alternative(d['parole'])) if not (sa and re.search(r'\b(?:' + p + r')\b', sa))]
        self.vietate = re.compile(r'\b(?:' + '|'.join(parole) + r')\b') if parole else None

    @staticmethod
    def _afferma(reg, n):
        """La frase dice davvero quella cosa? "Non ho un ragazzo", "i bagni non li pulisco io" la negano; "Il mio ragazzo?" ripete la domanda di lui."""
        for m in reg.finditer(n):
            inizio = max(n.rfind(c, 0, m.start()) for c in '.,!?;:') + 1
            prima, dentro = n[inizio:m.start()].split()[-4:], m.group(0).split()
            if set(prima) & NEGA or 'non' in dentro[1:] and 'non ' not in reg.pattern:
                continue
            fine = re.search(r'[.,!?;:]', n[m.end():])
            if fine and fine.group(0) == '?' and len(n[inizio:m.end() + fine.start()].split()) <= 6 and dentro[0] != 'forse':
                continue
            return True
        return False

    def problemi(self, testo, detto_da_lui='', frase=None):
        """detto_da_lui = le sue ultime frasi (parole che lei puo' ripetere); frase = solo quella di adesso"""
        n = pulito(testo)
        lui = pulito(detto_da_lui)
        adesso = lui if frase is None else pulito(frase)
        g = [('contraddice', nota) for i, reg, nota, salvo in self.regole if self._afferma(reg, n) and not (salvo and salvo.search(n)) and (i not in self.solo_se or self.solo_se[i].search(adesso + ' . ' + n))]
        g += [('finge', nota) for _, se_lui, reg, nota in self.finte if se_lui.search(adesso) and reg.search(n)]
        m = self.vietate and self.vietate.search(n)
        if m and m.group(0) not in lui:
            g.append(('spoiler', 'hai nominato una cosa di cui non sai o non vuoi dire niente ("%s"): lasciala fuori.' % m.group(0)))
        return g

    def quali(self, testo):
        n = pulito(testo)
        return [i for i, reg, _, salvo in self.regole if self._afferma(reg, n) and not (salvo and salvo.search(n))]

    @staticmethod
    def in_prima(testo):
        """I ricordi "di te" e la scheda parlano a Rio in seconda persona ("bevi il caffe' nero"): si riportano in prima, per confrontarli come se lo dicesse lei."""
        n = ' ' + pulito(testo) + ' '
        for a, b in PERSONE:
            n = a.sub(b, n)
        return re.sub(r'\s+', ' ', n).strip()

    def ricordo_buono(self, testo):
        """Falso se il ricordo contraddice il gioco o nomina cose che devono ancora succedere."""
        return not self.problemi(testo) and not self.problemi(self.in_prima(testo))
