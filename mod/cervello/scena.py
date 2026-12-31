# La stanza in cui si trova Rio. Tutto il cervello fa "from scena import S": S e' sempre lo stesso oggetto, scegli(n) ne cambia il contenuto (da ../stanze/NNN, attraverso come_scena.py).
# Qui si decide anche dove il cervello parla: solo nelle stanze di stanze_attive.json e solo se il momento della storia e' fra quelli pronti ("schede"). Altrimenti tace e il gioco fa come sempre. Le stesse regole, con gli stessi file, le applica il gioco (sorgente/.../app/stanze.cpp).
#   stanza.json    il pacchetto fatto da basi/stanze (non si tocca a mano)
#   innocui.json   gli ordini innocui (la prima stanza usa ordini_innocui.json, qui accanto: vedi innocui.py)
#   cervello.json  facoltativo, a mano: quello che il pacchetto non puo' sapere (frasi, segni, nomi). Chiavi: vedi _completa()
#   commands/      le frasi italiane degli ordini, se il gioco non le ha gia'
import functools, importlib, json, os, re, types
import come_scena, detto
from percorsi import ITALIANO, PROVA

STANZE = os.path.join(PROVA, 'stanze')
S = types.SimpleNamespace()
_pronti, _nomi = {}, set()


# ------------------------------------------------------------------ i moduli facoltativi
# Ognuno sta nel suo file, lo scrive una squadra sola, e si aggancia nei punti elencati in LEGGIMI.md ("I punti d'aggancio"). Se manca il file, o la funzione, tutto resta com'e'.
MODULI = ('percezione', 'noi_due', 'umore', 'richiami', 'tono', 'iniziativa')   # chiamati in quest'ordine; strati.py lavora solo sulle istruzioni fisse


@functools.lru_cache(None)
def gancio(modulo, punto):
    """La funzione 'punto' di quel modulo, o None. Un file che c'e' ma non si legge e' un errore vero: non si nasconde."""
    try:
        m = importlib.import_module(modulo)
    except ModuleNotFoundError as e:
        if e.name != modulo:
            raise
        return None
    return getattr(m, punto, None)


def passa(modulo, punto, valore, *x):
    """Il valore come lo cambia quel modulo, o com'era. Per le istruzioni fisse e la stanza; durante una frase si usa Cervello._aggancio(), che resiste agli errori."""
    f = gancio(modulo, punto)
    y = f(valore, *x) if f else None
    return valore if y is None else y


def _json(*nome):
    with open(os.path.join(STANZE, *nome), encoding='utf-8') as fh:
        return json.load(fh)


def _attive():
    """stanze_attive.json; LIFELINE_STANZE_ATTIVE = un altro file (solo per le prove). Se manca o e' rovinato nessuna stanza e' attiva."""
    try:
        with open(os.environ.get('LIFELINE_STANZE_ATTIVE') or os.path.join(STANZE, 'stanze_attive.json'), encoding='utf-8') as fh:
            d = json.load(fh)
        return {'attive': [int(x) for x in d['attive']], 'schede': [str(x) for x in d['schede']], 'ripiego': d.get('ripiego'), 'dialoghi': d.get('dialoghi') is True}
    except (OSError, ValueError, KeyError, TypeError):
        return {'attive': [], 'schede': [], 'ripiego': None}


ATTIVE, _T = _attive(), _json('tappe.json')
INDICATORI = _T['ordine']
DIALOGHI = os.environ['LIFELINE_DIALOGHI'] == '1' if os.environ.get('LIFELINE_DIALOGHI') else ATTIVE.get('dialoghi', False)   # Rio parla anche nei dialoghi guidati (dialogo.py). Manca = spento
SEGNALI = {t: [tuple(x) for x in l] for t, l in _T.get('segnali', {}).items()}   # T18 e T22 non hanno un indicatore loro: [bandierina, valore]


# ------------------------------------------------------------------ il momento della storia
def tappa(fatti, inizio, n=None):
    """La piu' avanti fra: la tappa dell'ultimo indicatore acceso nell'ordine della storia (se non ce n'e' nessuno, l'inizio scritto nel pacchetto); la prima in cui la stanza n si puo' visitare; quelle con un segnale acceso. La stessa regola e' nel gioco (rooms.cpp)."""
    acceso = next((f for f in reversed(INDICATORI) if f in fatti), None)
    t = next((t for t, l in _T['tappe'].items() if acceso in l), inizio)
    return max([t, _T.get('inizio_stanza', {}).get('%03d' % n, '') if n is not None else ''] + [t for t, l in SEGNALI.items() if any((f in fatti) == bool(v) for f, v in l)])


def scheda_per(t):
    """La scheda con cui Rio parla in quel momento della storia, o None. 'ripiego' (solo nelle prove) = quale usare quando manca."""
    return t if t in ATTIVE['schede'] else ATTIVE['ripiego']


def pronta(n, contesto, fatti):
    """Il cervello deve rispondere qui? Ritorna la scheda da usare, o None. Un vocabolario che il pacchetto non descrive (dialoghi guidati, azioni a tempo) resta sempre al gioco."""
    if n not in ATTIVE['attive']:
        return None
    try:
        p = pacchetto(n)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None
    return scheda_per(tappa(fatti, p.TAPPA, n)) if contesto is None or contesto in p.CONTESTI or dialogo(n, contesto) else None


@functools.lru_cache(None)
def dialoghi(n):
    """I dialoghi guidati di quella stanza: vocabolario -> scheda (gioco.json). Un file che manca o e' rovinato = nessuno."""
    try:
        d = _json('%03d' % n, 'gioco.json').get('dialoghi')
        return {k: x for k, x in d.items() if isinstance(x, dict)} if isinstance(d, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def dialogo(n, contesto):
    """La scheda del dialogo guidato in cui Rio puo' parlare, o None: novita' spenta, secondi contati (classe E), o chi aspetta la risposta non e' Rio ("parla")."""
    x = dialoghi(n).get(contesto) if DIALOGHI and contesto else None
    return x if x and x.get('classe') in ('A', 'B', 'C', 'D') and not x.get('parla') else None


# ------------------------------------------------------------------ la stanza
def lista(n, vocabolario):
    """Il file delle frasi italiane di un vocabolario. Lo stesso nome puo' voler dire cose diverse in due stanze (os_077): prima quello della stanza, poi quello con il numero davanti, poi quello comune."""
    for f in (os.path.join(STANZE, '%03d' % n, 'commands', vocabolario + '.tsv'), os.path.join(ITALIANO, 'commands', '%03d-%s.tsv' % (n, vocabolario))):
        if os.path.exists(f):
            return f
    f = os.path.join(ITALIANO, 'commands', vocabolario + '.tsv')
    return f if os.path.exists(f) else os.devnull   # la 014 non ha ordini da stanza libera (nel gioco ai_014 non esiste): elenco vuoto, non un errore


def _articolo(vai):
    """'vai alle scrivanie' -> 'guarda le scrivanie'"""
    for a, b in (("all'", "l'"), ('allo ', 'lo '), ('alla ', 'la '), ('alle ', 'le '), ('agli ', 'gli '), ('ai ', 'i '), ('al ', 'il ')):
        if vai.startswith('vai ' + a):
            return 'guarda ' + b + vai[4 + len(a):]
    return None


def _completa(s, x):
    """I nomi che servono al cervello e che scena_013.py non aveva, dal pacchetto e da cervello.json (x)."""
    J, P = s.PACCHETTO, s.PACCHETTO['posti']
    if x.get('ordine_posti'):   # l'ordine in cui si provano i vocabolari
        s.VOCABOLARI = {k: s.VOCABOLARI[k] for k in x['ordine_posti']}
    s.POSTI.update(x.get('posti_in_piu', {}))
    s.LIBERO = s.VOCABOLARI['libera']
    s.CONTESTI = {v: k for k, v in s.VOCABOLARI.items()} | s.ALTRI_VOCABOLARI   # 'os_604' -> 'tavolo'
    s.TITOLO_STANZA = x.get('titolo', s.NOME)
    # "vai in mezzo alla stanza" e non "torna...": con "torna" il modello che comincia "torna verso il tavolo" finisce li' per forza (domanda_ordini.py)
    s.AZIONI = {('vai in mezzo alla stanza' if o == 'Go back' and p is None else e): (p, o) for e, (p, o) in s.AZIONI.items()}
    s.ORDINE_DI = {('vai in mezzo alla stanza' if e == 'torna in mezzo alla stanza' else e): v for e, v in s.ORDINE_DI.items()}
    # uscire: un posto che porta fuori sempre (ESCONO), oppure un ordine che porta fuori detto davanti a una porta (ORDINI_USCITA: vocabolario -> ordine -> con quali flag porta davvero fuori; una porta chiusa no)
    s.ESCONO = {p['chiave'] for p in P.values() if p['tipo'] == 'uscita'}
    s.SALVANO = {p['chiave'] for p in P.values() if p['tipo'] == 'salvataggio'}
    s.ORDINI_USCITA = {}
    moto = [v for v in s.VERBI_ANDARE if v not in ('check', 'look at', 'lookat', 'search', 'move')]
    for o in J['ordini'] + J['ordini_liberi']:
        if o['classe'] == 'uscita':
            forme = {(v + ' + ' + g if v else g) for v in o.get('verbi') or moto for g in o.get('nomi') or ['']} | set(o.get('frasi', []))
            quando = [c.get('se', {}) for c in o['casi'] if 'scena' in c] + [c.get('se', {}) | a.get('se', {}) for c in o['casi'] if c.get('va') in P for a in P[c['va']].get('arrivo', []) if 'scena' in a]
            s.ORDINI_USCITA.setdefault(o['vocabolario'], {}).update({f.lower().removesuffix(' + '): quando or [{}] for f in forme if f})
    s.PORTE = {p['chiave'] for p in P.values() if p.get('classe') == 'uscita'}   # tutti i posti che possono portare fuori, porte comprese
    s.VOCI_USCITA = [e for e, (p, o) in s.AZIONI.items() if p is None and s.POSTI.get(o.lower()) in s.PORTE]
    una = len(s.PORTE) == 1 and len(s.VOCI_USCITA) == 1
    s.VOCE_USCITA = s.VOCI_USCITA[0] if una else None       # la stanza ha una porta sola: Rio puo' chiedere "Esco?"
    s.ORDINE_USCITA = s.AZIONI[s.VOCE_USCITA][1] if una else None
    if una:   # la cosa che e' quella porta nel cervello si chiama sempre 'porta', in tutte le stanze che ne hanno una sola
        vera = s.ORDINE_DI[s.VOCE_USCITA][0]
        s.COSE = [dict(c, id='porta') if c['id'] == vera else c for c in s.COSE]
        s.ORDINE_DI = {e: ('porta' if c == vera else c, v) for e, (c, v) in s.ORDINE_DI.items()}
        s.FEMMINILI = s.FEMMINILI | {'porta'}
    # come si chiama nell'elenco andare a un mobile e guardarlo
    s.VAI_A = {s.POSTI[o.lower()]: e for e, (p, o) in reversed(s.AZIONI.items()) if p is None and s.POSTI.get(o.lower()) in s.POSTO_ORDINE}
    s.GUARDA_POSTO = {k: g for k, e in s.VAI_A.items() if (g := _articolo(e))}
    r = J.get('posizione_senza_vocabolario') or {}
    s.POSIZIONE = [(re.fullmatch(r'([xz])([<>])(-?\d+)', q['se']), P[q['posto']]['chiave']) for q in r.get('regole', [])]
    s.USCITA_TESTO = J.get('uscita_testo') or 'Sei appena uscita da qui. Che cosa ci sia più avanti non lo sai.'
    s.ADDOSSO = J.get('addosso') or {'sempre': 'la divisa da cameriera, la pistola', 'se': []}   # vestita() ci mette quello che ha adesso
    s.PRESENTI = x.get('presenti') or J.get('presenti') or []   # chi altro c'e': [{"chi": "Allen", "se": {"208": 1}, "da": "T08", "a": "T08", "nota": "fa il morto"}], tutto facoltativo tranne "chi"
    s.AIUTI = [dict(a, parole=re.compile(a['parole'])) for a in (J.get('aiuti') or []) + ((J.get('mai_dire') or {}).get('aiuti_ammessi') or []) if isinstance(a, dict) and a.get('parole')]   # rio_gioco.py, aiuto(). Le voci scritte a parole sono appunti per chi prepara la stanza
    # quello che si scrive a mano, stanza per stanza (tutto facoltativo)
    s.FRASETTE = x.get('frasette', {})                       # voce -> che cosa dice Rio quando il gioco non le fa dire niente
    s.GIA_FATTE = x.get('gia_fatte', {})                     # voce -> segno "l'ha gia' fatto, e rifarlo non cambia niente"
    s.DETTAGLI = bool(x.get('dettagli'))                     # vale l'elenco DETTAGLI di rio_gioco.py
    s.PAROLE_CHE_DIPENDONO = [(l, re.compile(p), c) for l, p, c in x.get('parole_che_dipendono', [])]   # "i fogli" al tavolo sono il rapporto
    s.ILLEGGIBILI = set(x.get('illeggibili', []))
    s.SCOPERTE = [(f, re.compile(p)) for f, p in x['scoperte']] if 'scoperte' in x else None   # None = valgono i divieti del pacchetto (come_scena.vietato)
    s.SEGNO_DOPO = {int(k): v for k, v in x.get('segno_dopo', {}).items()}
    s.SBLOCCO = {k: set(v) if isinstance(v, list) else v for k, v in x['sblocco'].items()} if x.get('sblocco') else None
    s.IN_TASCA = x.get('in_tasca')
    s.NOMI_COSE = {} if x.get('nomi_di_sempre') else _nomi_cose(s)   # {} = i nomi scritti in conferme.py
    testo = ' '.join(c['nome'] + ' ' + c['sempre'] + ' ' + c.get('vicino', '') for c in s.COSE)
    s.PAROLE_LECITE = x['parole_lecite'] if 'parole_lecite' in x else {come_scena.piatta(w)[:5] for w in re.findall(r"[^\W\d_]{4,}", testo)}   # parole della stanza che altrove Rio inventerebbe (lavandino, coperte)
    s.PAROLE_LECITE = passa('percezione', 'parole', s.PAROLE_LECITE, s)
    s.FLAG_IN_PIU = x.get('flag', [])
    s.PAROLE_USCITA = sorted({n.strip().lower() for p in P.values() if p['tipo'] == 'uscita' for n in p.get('nomi_inglesi', [])} | {k for k, v in s.POSTI.items() if v in s.ESCONO})
    s.NOMI = set() if x.get('nomi_di_sempre') else _parole_nomi(s)
    return s


def _nomi_cose(s):
    """cosa -> ('la rivista', 'fs'), per le domande di conferma"""
    art = {'ms': 'il ', 'fs': 'la ', 'mp': 'i ', 'fp': 'le '}
    r = {}
    for i, c in s.PACCHETTO['cose'].items():
        n, g = c.get('nome'), c.get('gn')
        if not n or g not in art:
            continue
        a = art[g]
        if re.match(r'(?i)[aeiou]', n) and g in ('ms', 'fs'):
            a = "l'"
        elif re.match(r'(?i)(?:s[^aeiou]|z|gn|ps|x|y)', n) or re.match(r'(?i)[aeiou]', n):
            a = {'ms': 'lo ', 'mp': 'gli '}.get(g, a)
        r[c.get('chiave', i)] = (a + n, g)
    return r


def _parole_nomi(s):
    """Le prime parole dei nomi che nelle liste di questa stanza stanno da sole ("saracinesca nove"): per detto.py non sono verbi, e valgono solo dette cosi' e basta. Le stesse le riceve il gioco (gioco.json, "nomi")."""
    r = set()
    for v in s.CONTESTI:
        try:
            with open(lista(s.SCENA, v), encoding='utf-8') as fh:
                righe = [x.rstrip('\n').split('\t') for x in fh if x.startswith('F\t')]
        except OSError:
            continue
        for c in righe:
            if len(c) > 7 and '|' not in c[6] and c[6].strip().lower() in s.POSTI:   # un posto detto senza verbo
                r.add(detto.piana(c[7]).split()[0])
    verbi = {detto.piana(e).split()[0] for e in s.AZIONI} | {'andiamo', 'esci', 'usciamo', 'torna', 'andare', 'avvicinati'}
    return r - verbi


def pacchetto(n):
    """Il pacchetto della stanza n, gia' completo. Si legge una volta sola."""
    if n not in _pronti:
        try:
            x = _json('%03d' % n, 'cervello.json')
        except FileNotFoundError:
            x = {}
        _pronti[n] = _completa(come_scena.carica(n), x)
    return _pronti[n]


def scegli(n):
    """Da qui in poi S e' la stanza n. Chi tiene qualcosa calcolato da S lo rifa' (RioNelGioco.cambia_stanza)."""
    global _nomi
    if getattr(S, 'SCENA', None) != n:
        p = pacchetto(n)
        S.__dict__.clear(); S.__dict__.update(p.__dict__)
        detto.NOMI.difference_update(_nomi)
        _nomi = p.NOMI - detto.NOMI
        detto.NOMI.update(_nomi)
    return S


def esce(vocabolario, ordine, flag):
    """L'ordine ('Go to + Infirmary'), detto davanti a quel vocabolario e con quei flag, porta fuori dalla stanza?"""
    return any(all((int(k) in flag) == bool(v) for k, v in se.items()) for se in S.ORDINI_USCITA.get(vocabolario, {}).get(ordine.lower(), ()))


def presenti(flag, tappa):
    """La riga su chi altro c'e' nella stanza, se il pacchetto lo dice"""
    ci = [p for p in S.PRESENTI if all((int(f) in flag) == bool(v) for f, v in (p.get('se') or {}).items()) and p.get('da', '') <= tappa <= p.get('a', 'T99')]
    if not ci:
        return []
    chi = ', '.join(p['chi'] + (' (%s)' % p['nota'] if p.get('nota') else '') for p in ci)
    sentono = [p for p in ci if p.get('sente') is not False]   # chi e' svenuto non sente
    return ['Non sei sola: qui con te c\'è %s. %s' % (chi, ('%s sentire: le cose private tue e di lui non le dici, e delle persone non parli come se fossero oggetti.' % ('Può' if len(ci) == 1 else 'Possono' if len(sentono) == len(ci) else 'Qualcuno può') if sentono else 'Non ti può sentire, ma delle persone non parli come se fossero oggetti.' if len(ci) == 1 else 'Non ti possono sentire, ma delle persone non parli come se fossero oggetti.'))]


# Quello che ha con se', con le parole di Rio: numero dell'oggetto nel gioco (gioco/data/game/inventory/item.tsv). Quelli che non sono qui non li nomina: il 40, un disco video, per il gioco e' suo dall'inizio. Le capsule le conta gia' stanza_sim; pistola e mitra vanno con i vestiti.
OGGETTI = {4: ('una granata', '%d granate'), 7: ('un chip', '%d chip'), 11: 'il propulsore ad aria', 16: 'il disco di Joseph', 17: 'la chiave della sala mostre', 18: 'il disco di Allen', 20: 'l\'appunto del direttore', 21: 'la chiave dell\'ufficio del direttore',
           22: 'il foglio per l\'ascensore', 23: 'la chiave del ristorante', 24: 'un DVD', 25: 'la tessera del magazzino', 26: 'un documento sulle telecamere', 27: 'un foglietto pieno di formule', 28: 'il tesserino di Jonathan', 29: 'il tesserino di Gustav',
           30: 'una bottiglia incendiaria', 31: 'un pezzetto di magnesio', 32: 'una chiave delle saracinesche', 33: 'il tesserino del medico', 34: 'gli appunti di Allen', 35: 'un foglio con dei versi', 36: 'un altro foglio con dei versi', 37: 'un foglietto con dei numeri', 38: 'un foglietto di appunti',
           39: 'il disco dell\'intervista'}


def vestita(vesti, inventario):
    """Mette in S.ADDOSSO quello che ha adesso e ritorna gli altri oggetti che ha con se'. vesti = dagli strati (None = la divisa); inventario = quello vero del gioco, {numero: quanti} (None = non lo manda: come una volta)."""
    a = pacchetto(S.SCENA).ADDOSSO
    sempre, inv = vesti or a['sempre'], inventario or {}
    if 2 in inv or 6 in inv:   # le armi le dice il gioco
        sempre = re.sub(r', (?:la pistola|il mitra)\b', '', sempre) + ''.join(', ' + n for i, n in ((2, 'la pistola'), (6, 'il mitra')) if inv.get(i, 0) > 0)
    S.ADDOSSO = a if sempre == a['sempre'] and inventario is None else {'sempre': sempre, 'se': a['se'] if inventario is None else [x for x in a['se'] if not re.search(r'\bchip\b', x['testo'])]}
    return [n if isinstance(n, str) else n[0] if inv[i] == 1 else n[1] % inv[i] for i, n in OGGETTI.items() if inv.get(i, 0) > 0]


def visibile(voce, flag):
    """La voce dell'elenco si puo' far leggere al modello adesso? No finche' rivelerebbe una cosa che non si sa ancora che esiste."""
    return all((f in flag) == bool(v) for f, v in S.VISIBILE_SE.get(voce, {}).items())


scegli(ATTIVE['attive'][0] if ATTIVE['attive'] else 13)
