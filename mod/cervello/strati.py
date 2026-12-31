# Che cosa della storia e' aperto in questa partita, e che cosa cambia nella scheda di Rio. La scheda e' una sola (scheda/*_T04.*, la parte fissa); qui le si aggiungono gli strati.
#   momenti  scheda/ANTICIPAZIONI_momenti.json: quali fatti si aprono, e con che cosa (battuta sentita, filmato, bandierina). Si leggono nel diario della partita; la tappa vale solo per i salvataggi senza passato.
#   strati   scheda/ANTICIPAZIONI_strati.jsonl: testi brevi, ognuno con i fatti che gli servono ("se") e quelli che lo superano ("fino").
# Li porta qui scheda/porta_dentro.py. Se mancano, o se dopo la prima stanza non si e' aperto niente, la scheda resta quella di T04, identica.
# Formato: piano/ANTICIPAZIONI_FORMATI.md, capitoli 1 e 2. Lo chiamano servizio.py (stato) e cervello.py (testi, vesti, voci, riserva, orecchio), attraverso scena.passa.
import functools, json, os, re
import scena
from coerenza import tappa_n
from percorsi import QUI

CARTELLA = os.environ.get('LIFELINE_STRATI') or os.path.join(QUI, 'scheda')   # un'altra solo per le prove
BASE, TETTO, LETTERE = 'T04', 900, 3.6   # pezzi di testo in piu' nelle istruzioni; un pezzo sono circa 3,6 lettere (misurato: 2.918 lettere, 815 pezzi)
SEZIONI = {'successo': '# DOVE SEI', 'operatore': "# L'OPERATORE", 'chi_sei': '# CHI SEI', 'di_te': '# DI TE', 'non_racconti': '# QUELLO CHE NON RACCONTI'}
FISSO = '# LA STANZA'   # da qui in giu' (come parla, gli ordini, come risponde) nessuno strato tocca niente
SEGNO = re.compile(r' ?\[#[^\]]+\]')
GUAI = []   # strati saltati perche' scritti male: porta_dentro.py e le prove li fanno vedere, il gioco va avanti


# ------------------------------------------------------------------ i dati
def _righe(nome, intero=False):
    try:
        with open(os.path.join(CARTELLA, nome), encoding='utf-8') as fh:
            return json.load(fh) if intero else [json.loads(r) for r in fh if r.strip()]
    except FileNotFoundError:
        return []


@functools.lru_cache(None)
def dati():
    """momenti, strati, che cosa supera che cosa, in quali fatti sta ogni battuta, le finestre del consulto"""
    m, supera, citata = _righe('ANTICIPAZIONI_momenti.json', True), {}, {}
    for f in ('fatti_di_rio.jsonl', 'fatti_mondo.jsonl'):
        for d in _righe(f):
            if 'id' in d:
                for x in d.get('supera', []):
                    supera.setdefault(x, set()).add(d['id'])
                for n in [x.get('n') for x in d.get('battute', []) if isinstance(x, dict)] + d.get('fonte', []):
                    if isinstance(n, int):
                        citata.setdefault(n, set()).add(d['id'])
    return {'momenti': m['momenti'] if m else [], 'strati': _righe('ANTICIPAZIONI_strati.jsonl'), 'supera': supera, 'citata': citata, 'consulto': {x['battuta']: x for x in _righe('ANTICIPAZIONI_consulto.json', True)}}


# ------------------------------------------------------------------ che cosa e' aperto
def _sentito(diario):
    """Che cosa e' successo in questa partita: battute, filmati, bandierine accese almeno una volta, bandierine spente di proposito. Quello che ha saputo una volta lo sa per sempre."""
    voci, film, accese, spente = set(), set(), set(), set()
    for x in diario.righe:
        e = x['e']
        if e == 'voce':
            voci.add(x.get('n'))
        elif e == 'filmato':
            film.add(os.path.splitext(os.path.basename(str(x.get('nome', '')).replace('\\', '/')))[0].lower())
        elif e == 'flag':
            (accese if x.get('x') else spente).add(x.get('n'))
        elif e == 'stato':
            accese |= {y for y in x.get('flag') or [] if isinstance(y, int)}
    return voci, film, accese, spente


def momenti_aperti(diario, tappa):
    """I momenti gia' passati, senza il primo (quello che Rio sa dalla prima stanza)."""
    voci, film, accese, spente = _sentito(diario)
    senza_passato, t, r = diario.monco or not diario.c_e(), tappa_n(tappa), []
    for m in dati()['momenti']:
        if not m['se']:
            continue
        vale = any(c.get('voce') in voci if 'voce' in c else str(c['filmato']).lower() in film if 'filmato' in c else c['flag'][0] in (accese if c['flag'][1] else spente) for c in m['se'])
        if vale or senza_passato and tappa_n(m.get('riserva')) <= t < 99:   # riserva T99 = cosa facoltativa, mai per tappa
            r.append(m['id'])
    return tuple(r)


def stato(_, rio, n, tappa, d):
    """La chiave con cui il servizio decide se rimontare: i momenti passati. None = prima stanza e niente di nuovo; () = piu' avanti, ma niente di nuovo si sa dal diario."""
    rio.diario.leggi(d['diario'] if isinstance(d.get('diario'), str) else rio.diario.nome)   # senza "diario" (POST /scena vecchio, veglia del servizio) vale quello di prima
    if not dati()['momenti']:
        return None
    return momenti_aperti(rio.diario, tappa) or (None if tappa <= BASE else ())


def fatti(_, tappa, stato):
    """Gli id di tutti i fatti che Rio sa adesso, quelli della prima stanza compresi; None = non si sa, si va a tappe"""
    return None if stato is None else frozenset(f for m in dati()['momenti'] if not m['se'] or m['id'] in stato for f in m['apre'])


def valgono(stato):
    """Gli strati aperti e non superati, in ordine di file"""
    if not stato:
        return []
    a = fatti(None, None, stato)
    return [s for s in dati()['strati'] if s.get('se') and a.issuperset(s['se']) and a.isdisjoint(s.get('fino') or ())]


# ------------------------------------------------------------------ i testi
def togli(t, frase):
    """Toglie da t una frase della scheda, con i suoi segni [#...]. Ritorna None se non c'e'."""
    p = SEGNO.sub('', frase).split()
    if not p:
        return None
    segni = r'(?:\s*\[#[^\]]+\])*'
    m = re.search((segni + r'\s+').join(map(re.escape, p)) + segni, t)
    if not m:
        return None
    prima, dopo = t[:m.start()].rstrip(' '), t[m.end():].lstrip(' ')
    if prima.endswith('\n') and dopo.startswith('\n'):   # la riga era tutta li'
        return prima + dopo[1:]
    return prima + ('' if not dopo or dopo[0] in '\n.,;:!?)' or prima.endswith('\n') else ' ') + dopo


def _con_segni(s):
    return ' '.join(s['sai'].split()) + ' [%s]' % ' '.join('#' + f for f in s['se'])


def _in_fondo(t, titolo, testo):
    """Una riga in piu' in fondo a una sezione"""
    i = t.index(titolo)
    j = t.find('\n#', i + 1)
    j = len(t) if j < 0 else j
    return t[:i] + t[i:j].rstrip('\n') + '\n' + testo + '\n' + t[j:]


def _blocchi(a):
    """argomenti_T04.txt -> (testa, [[nome, righe]])"""
    p = re.split(r'(?m)^\[([^\]\n]+)\][ \t]*\n', a)
    return p[0], [[n, c] for n, c in zip(p[1::2], p[2::2])]


def _campo(corpo, k, v):
    """Mette (o con v vuoto toglie) il campo k in un argomento"""
    riga, reg = '%s: %s\n' % (k, v) if v else '', re.compile(r'(?m)^%s:.*\n?' % k)
    if reg.search(corpo):
        return reg.sub(lambda m: riga, corpo, count=1)
    return corpo.rstrip('\n') + '\n' + riga + '\n' if v else corpo


def scelti(stato):
    """(strati delle sezioni entro il tetto, {argomento: strato})"""
    s = valgono(stato)
    sezioni, argomenti = [x for x in s if x['dove'] in SEZIONI], {x['dove'][10:]: x for x in s if x['dove'].startswith('argomento:')}   # per un argomento vale l'ultimo
    while sum(len(x['sai']) for x in sezioni) > TETTO * LETTERE:   # troppo: si lasciano cadere le cose successe da piu' tempo
        via = next((x for x in sezioni if x['dove'] == 'successo'), sezioni[0])
        sezioni.remove(via)
        GUAI.append('oltre il tetto, lasciato fuori: ' + via['id'])
    return sezioni, argomenti


PAROLE_DOPO = (   # parole di un argomento di T04 che dopo la prima stanza prendono la cosa sbagliata: la sala mostre, "sulla terra"
    ('mostri', r'\bmostr\w*', r'\bmostr(?:o|i|ic\w*|uos\w*)\b'),
    ('terra', r'\bterra\b', r'\bterra\b|\bsulla terra\b'))


def testi(ta, tappa, stato):
    """(istruzioni, argomenti) di T04 -> gli stessi con gli strati di adesso. None = come sono"""
    if not stato and tappa <= BASE:
        return None
    (t, a), a_posto, tolte = ta, set(), set()
    i = t.index(FISSO)
    t, fisso = t[:i], t[i:]
    sezioni, argomenti = scelti(stato)
    for s in valgono(stato):
        if s.get('togli') and s['togli'] not in tolte and (s['dove'] in SEZIONI or s['dove'] == 'vesti' or argomenti.get(s['dove'][10:]) is s):
            # anche se il testo e' caduto per il tetto la frase falsa va via lo stesso
            tolte.add(s['togli'])   # due strati di fila possono togliere la stessa frase
            x = togli(t, s['togli'])
            y = togli(a, s['togli']) if x is None else None
            if x is None and y is None:
                GUAI.append('%s: la frase da togliere non c\'e\'' % s['id'])
            t, a = t if x is None else x, a if y is None else y
    for dove, titolo in SEZIONI.items():
        x = ' '.join(_con_segni(s) for s in sezioni if s['dove'] == dove)
        if x:
            t = _in_fondo(t, titolo, x)
    testa, blocchi = _blocchi(a)
    for b in blocchi:
        s = argomenti.get(b[0])
        for k, prima, dopo in PAROLE_DOPO:
            if b[0] == k:
                b[1] = re.sub(r'(?m)^se: .*$', lambda m: m.group(0).replace(prima, dopo, 1), b[1], count=1)
        if s:
            a_posto.add(b[0])
            b[1] = _campo(_campo(b[1], 'sai', _con_segni(s)), 'modi', s.get('modi'))
            if s.get('parole'):
                b[1] = re.sub(r'(?m)^se: (?!@)(.*)$', lambda m: 'se: ' + m.group(1) + '|' + s['parole'], b[1], count=1)
        voce = re.search(r'(?m)^voce: *(\d+)', b[1])
        if voce:   # la battuta registrata che risponde da sola: solo finche' e' vera
            n = _voce(int(voce.group(1)), b[0], tappa, stato, bool(s))
            b[1] = _campo(b[1], 'voce', str(n)) if n else _campo(_campo(b[1], 'voce', ''), 'subito', '')
    nuovi = []
    for k, s in argomenti.items():
        if k not in a_posto:
            parole = s.get('parole') or next((x['parole'] for x in reversed(dati()['strati']) if x['dove'] == s['dove'] and x.get('parole')), None)   # quelle del testo che vale adesso
            if parole:
                nuovi.append([k, 'se: %s\nsai: %s\n%sstrato: %s\n\n' % (parole, _con_segni(s), 'modi: %s\n' % s['modi'] if s.get('modi') else '', s['id'])])
            else:
                GUAI.append('%s: argomento nuovo senza "parole"' % s['id'])
    return t + fisso, testa + ''.join('[%s]\n%s' % (k, c) for k, c in nuovi + blocchi)   # i nuovi davanti: al modello ne arrivano tre, e i vecchi sono piu' generici


ESEMPI = (   # esempi di tono legati alla prima stanza: fatto che li rende vecchi, come cominciano, che cosa mettere al loro posto
    ('STA-011', 'Operatore: ci sono piante lì?', 'Operatore: a me manca il mare\nPiatto: Anche a me manca il mare.\nRio: Il mare? Qui fuori c\'è solo il vuoto. Un filo meno balneabile.\n'),
    ('R176', 'Operatore: ma le guardie dove sono finite', ''))


def esempi(t, tappa, stato):
    a = fatti(None, tappa, stato) if stato else ()
    for f, inizio, nuovo in ESEMPI:
        if f in a:
            t = re.sub(r'(?m)^%s\nPiatto:.*\nRio:.*\n?' % re.escape(inizio), lambda m: nuovo, t)
    return t


def vesti(_, tappa, stato):
    """Che cosa ha addosso, al posto della divisa; None = la divisa"""
    return next((s['sai'].strip().rstrip('.') for s in reversed(valgono(stato)) if s['dove'] == 'vesti'), 'la tuta corazzata da combattimento, la pistola, il mitra' if stato and 'OGG-005' in fatti(None, tappa, stato) else None)


# ------------------------------------------------------------------ le battute registrate
SERIE = {'monitor_room': (8551, 8552, 8553), 'cerchi': (8567, 8569, 8570, 8571, 8572), 'mostri': (8573, 8574, 8575, 8576, 8577, 8578, 8579)}   # domande a cui il gioco risponde ogni volta con la battuta di quel momento (la 8568 parla d'altro)


def _finestra(n, tappa):
    """La risposta del consulto n vale in questa tappa? None = non e' del consulto"""
    c = dati()['consulto'].get(n)
    if not c:
        return None
    di = lambda f: tappa_n(next((t for t, l in scena._T['tappe'].items() if f in l), None))
    prima = lambda f: scena._T['tappe'].get('T%02d' % di(f), [f])[0] == f   # la bandierina che apre la tappa: la seconda (602, 198, 724, 47) si accende piu' avanti
    t = tappa_n(tappa)
    return (di(c['da']) < t or di(c['da']) == t and prima(c['da'])) and (c['fino_a'] is None or t < di(c['fino_a'])) and not (c['spenta_da_47'] and t >= di(47))


def vale(n, tappa, stato):
    """Una battuta registrata dice ancora il vero? No se e' fuori dal suo momento, o se un fatto che la cita e' stato superato."""
    f = _finestra(n, tappa)
    if f is not None or not stato:
        return f is not False
    d, a = dati(), fatti(None, tappa, stato)
    return not any(d['supera'].get(x, set()) & a for x in d['citata'].get(n, ()))


def _voce(n, argomento, tappa, stato, cambiato):
    """La battuta che risponde a quell'argomento adesso, o 0. cambiato = uno strato ha riscritto l'argomento: restano solo le battute con un momento loro."""
    if argomento in SERIE:
        return next((x for x in SERIE[argomento] if _finestra(x, tappa)), 0 if dati()['consulto'] else n)
    return n if vale(n, tappa, stato) and not (cambiato and _finestra(n, tappa) is None) else 0


def voci(battute, tappa, stato):
    """Le battute con la sua voce da proporre al modello: via quelle che non sono piu' vere"""
    return None if tappa <= BASE and not stato else {n: x for n, x in battute.items() if vale(n, tappa, stato)}


def riserva(r, tappa, stato):
    """Le battute di riserva. Quella del segreto cambia con la storia, e quando non c'e' ne resta una che va sempre bene."""
    if tappa <= BASE and not stato:
        return None
    r = {k: [n for n in l if vale(n, tappa, stato)] or [8538] for k, l in r.items()}
    if _finestra(8569, tappa):
        r['segreto'] = [8569] + r['segreto']
    return r


# ------------------------------------------------------------------ l'orecchio
def orecchio(righe, tappa, stato):
    """I nomi che il riconoscitore storpia: quelli delle persone incontrate dopo la prima stanza si correggono solo da quando Rio li sa.
       scheda/ANTICIPAZIONI_orecchio.tsv: espressione, nome vero, sicuro|forse, fatti che servono, fatti che lo tolgono"""
    if not stato:
        return None
    a = fatti(None, tappa, stato)
    try:
        with open(os.path.join(CARTELLA, 'ANTICIPAZIONI_orecchio.tsv'), encoding='utf-8') as fh:
            nuove = [(r.rstrip('\n').split('\t') + ['', ''])[:5] for r in fh if r.strip() and r[0] != '#']
    except FileNotFoundError:
        return None
    return righe + [r[:3] for r in nuove if r[3] and a.issuperset(r[3].split()) and a.isdisjoint(r[4].split())]
