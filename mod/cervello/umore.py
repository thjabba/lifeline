# L'umore e la confidenza di Rio, che durano (SEN-05), e chi e' vivo, morto o li' ad ascoltare (K6; i dati e le regole delle persone stanno in diario.py).
# Tre contatori da 0 a 100 tenuti dal programma, che calano da soli: tesa (scontri, ferite), offesa (insulti), impaziente (lui tace a lungo senza far niente). E la confidenza, che sale piano.
# I gradini della confidenza li decide la storia (scheda/ANTICIPAZIONI_rapporto.json: da quanto a quanto); come lui la tratta la sposta dentro il gradino, mai fuori.
# Regola: qui si cambiano SOLO il tono (una riga accanto alla frase), la faccia e il gesto. Mai un ordine, un fatto, un permesso; sugli ordini la riga non c'e' nemmeno.
# Tutto sta in rio.moduli['umore'], quindi va con la memoria e con i salvataggi: ricaricato un salvataggio, l'umore e' quello di quel momento.
import functools, json, os, re, time
from diario import parole_di, piatta, nominate, sorte
from percorsi import QUI

ORA = time.time   # nelle prove si cambia
SOGLIA = (('tesa', 50), ('offesa', 40), ('impaziente', 60))   # vale il primo attivo, in quest'ordine
CALA = {'tesa': 1 / 3, 'offesa': 1 / 4, 'impaziente': 0}      # al secondo
VUOTO = {'tesa': 0.0, 'offesa': 0.0, 'impaziente': 0.0, 'fiducia': 20.0, 'ora': 0, 'detta': 0, 'partita': None, 'scontri': 0, 'righe': 0, 'vita': 1000, 'giu': 0, 'vinti': 0, 'torti': 0, 'scuse': 0, 'gentile': 0, 'sue': 0, 'visti': {}, 'facce': [], 'gesti': []}
# un insulto e' un insulto solo se e' per lei: "cazzo, che paura" e "che stupido sono" non lo sono
A_LEI = re.compile(r"\b(?:sei|sembri|eri|resti) (?:\w+ ){0,3}?(?:stupid|scem|idiot|cretin|stronz|deficient|inutil|brutt|tont|imbranat|imbecill|ritardat|un disastro|una frana|una merda|una nullita|una palla|insopportabil|antipatic|patetic|lent[ae])\w*|"
                   r"\bfai (?:schifo|pena|cagare)\b|\bti odio\b|\bvaffa\w*|\bva a (?:quel paese|farti fottere)\b|\bfottiti\b|\bcrepa\b|\b(?:stupida|scema|cretina|stronza|deficiente|imbecille|puttana|troia|tonta|zoccola|idiota)\b|\btesta di \w+|\bpezzo di (?:merda|\w*idiota)\b|\bbrutta (?:strega|vacca|racchia|oca|befana|antipatica|bastarda)\b|\bnon servi a (?:niente|nulla)\b|\bnon (?:capisci|vali) (?:un cazzo|niente|nulla)\b")
NON_A_LEI = re.compile(r"\bnon sei\b|\b(?:sono|ero|mi sento|sarei) (?:\w+ ){0,3}?(?:stupid|scem|idiot|cretin|stronz|deficient|imbecill|tont)\w*|\bche (?:\w+ )?(?:sono|che sono)\b|\b(?:lui|quello|quella|il|lo|la|quel|quei|gli) (?:\w+ )?(?:e|era|sono|sta) (?:\w+ )?(?:stupid|scem|idiot|cretin|stronz|deficient)|\bmi (?:hanno|ha|avevano) (?:dett|chiamat)|\bdomanda (?:stupida|scema|idiota)\b|\b(?:cosa|battuta|idea|storia|cella|porta|stanza|radio|macchina|serratura) (?:\w+ )?(?:stupida|scema|cretina|idiota|deficiente|tonta)\b")
SCUSE = re.compile(r"\b(?:scusa(?:mi)?|scusami|chiedo scusa|perdon\w*|mi dispiace|non volevo|scherzavo|mi scuso|le mie scuse|ho sbagliato|ho esagerato)\b")
FINTE_SCUSE = re.compile(r"^(?:scusa|scusami|perdono)(?: \w+)? (?:ma|pero|puoi|potresti|cosa|che|come|dove|chi|perche|quando|hai|sei|c' e|non (?:ho|si) (?:capit|sentit))\b")   # "scusa, puoi ripetere?" e' solo buona educazione
PREMURA = re.compile(r"\bcome (?:stai|ti senti)\b|\bstai (?:bene|attenta)\b|\btutto bene\b|\bsta(?:i)? attenta\b|\bfa(?:i)? attenzione\b|\bnon (?:avere|aver) paura\b|\bci sono io\b|\bsono (?:qui )?con te\b|\bmi preoccupo\b|\bsei (?:ferita|stanca)\b|\bce la (?:fai|facciamo)\b|\bnon sei sola\b|\briposati\b|\bprenditi (?:un attimo|il tuo tempo)\b")
COME_VA = re.compile(r"\bti fidi (?:di|anche di) me\b|\bdi me ti fidi\b|\b(?:cosa|che) (?:ne )?pensi di me\b|\bche ne pensi di me\b|\bsiamo (?:\w+ )?amici\b|\bti sto (?:simpatic|antipatic)\w+|\b(?:ti ho|ti sto) tratta\w+|\bti ho (?:offesa|ferita)\b|\bce l' hai con me\b|\bsei (?:ancora )?(?:arrabbiata|offesa|incazzata)\b|\bcome me la (?:sto cavando|cavo)\b|\bsono (?:un )?bravo\b|\bti piaccio\b|\bche tipo sono\b")
VIA = 'Questo conta più di come la prendi di solito.'


# ==================================================================== la storia: gradini della confidenza e umore di fondo
@functools.lru_cache(None)
def rapporto():
    try:
        with open(os.path.join(QUI, 'scheda', 'ANTICIPAZIONI_rapporto.json'), encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {'gradini': [['T04', 0, 40]], 'vicina': [], 'lontana': [], 'fondo': []}


def _di(elenco, tappa):
    r = [x for x in elenco if x[0] <= tappa]
    return r[-1] if r else None


def _momenti(rio):
    return tuple(getattr(rio.scheda, 'stato', None) or ())


def confidenza(rio):
    """(quanta, da, a): quanta sta sempre dentro il gradino di questo momento della storia"""
    _, da, a = _di(rapporto()['gradini'], rio.scheda.tappa) or ('T04', 0, 40)
    return max(da, min(a, _mio(rio)['fiducia'])), da, a


def fondo(rio):
    """L'umore di fondo di questo momento della storia: {'testo', 'serio'}, o None nella prima stanza"""
    m = _momenti(rio)
    return next((x for x in reversed(rapporto()['fondo']) if x['da'] in m), None)


def _dura(frase):
    """Racconta un lutto, una malattia, un dolore: non e' il momento di tenergli il muso"""
    try:
        import richiami
        x = richiami.confidenza(frase)
    except (ImportError, AttributeError):
        return False
    return bool(x) and x[0] == 'dura'


def adesso(rio):
    """L'umore attivo ('tesa', 'offesa', 'impaziente') o None. Serve anche agli altri moduli."""
    m = _mio(rio)
    if rio.delicato:
        return None
    return next((k for k, s in SOGLIA if m[k] >= s and not (k == 'impaziente' and (fondo(rio) or {}).get('serio'))), None)


# ==================================================================== i contatori
def _mio(rio):
    m = rio.moduli.get('umore')
    if not isinstance(m, dict):
        m = rio.moduli['umore'] = {}
    for k, v in VUOTO.items():
        if type(m.get(k)) is not type(v) and not (isinstance(v, (int, float)) and isinstance(m.get(k), (int, float))) and not (k == 'partita' and isinstance(m.get(k), str)):
            m[k] = type(v)(v) if isinstance(v, (dict, list)) else v
    return m


def _su(m, k, quanto):
    m[k] = round(max(0.0, min(100.0, m[k] + quanto)), 1)


def _tocca(rio, nome, n):
    return any(a['nome'] == nome and a['se'] and a['se'].search(n) for a in rio.scheda.argomenti)


def insulto(n):
    """n gia' piatta: e' un insulto, ed e' per lei"""
    return bool(A_LEI.search(n)) and not NON_A_LEI.search(n)


def prima(rio, _, d):
    """Che cosa e' successo da quando si sono parlati l'ultima volta: il tempo passato, gli scontri, la vita. Vale anche se la frase viene annullata, perche' e' successo davvero."""
    m, ora, o = _mio(rio), ORA(), rio.diario
    o.momenti = _momenti(rio)
    s = ora - m['ora'] if m['ora'] and m['partita'] == d.get('diario') else 0   # caricato un salvataggio il diario cambia nome: il tempo del mondo non conta, i contatori restano quelli
    m['ora'], m['partita'], fermo = round(ora, 1), d.get('diario'), s > 0
    s = max(0, s)
    for k, q in CALA.items():
        _su(m, k, -q * s)
    # gli scontri nuovi
    f = o.scontri() if o.c_e() else []
    nuovi, m['scontri'] = f[m['scontri']:] if len(f) >= m['scontri'] else [], len(f)
    for x in nuovi:
        q, durante = x['fine'], max(0, o.adesso - x['fine']['t'])
        male = isinstance(q.get('min'), (int, float)) and q['min'] <= 400 or isinstance(q.get('ferite'), (int, float)) and q['ferite'] >= 3
        m['tesa'] = max(m['tesa'], round(max(0, 80 + 15 * male - durante / 3), 1))
        if q.get('esito') == 'vinto':
            m['vinti'] += 1; _su(m, 'fiducia', 4)
    # la vita: colpi presi fuori da uno scontro, e quando sta male davvero non le passa
    if not nuovi and m['vita'] - d['vita'] >= 80:
        m['tesa'] = max(m['tesa'], 65.0)
    m['vita'], m['giu'] = d['vita'], int(d['vita'] < 350)
    if m['giu']:
        m['tesa'] = max(m['tesa'], 50.0)
    # lui ha taciuto a lungo e non le ha nemmeno dato un ordine: un filo di impazienza. Chi sta giocando non la fa aspettare
    if d.get('testo'):
        r = [x for x in o.righe[m['righe']:] if x['e'] in ('ordine', 'scena', 'scontro', 'voce', 'filmato', 'flag')] if len(o.righe) >= m['righe'] else []
        if fermo and m['detta'] and not r and not d.get('eseguiti') and not d.get('interrotta'):
            m['impaziente'] = round(max(m['impaziente'], min(85.0, ora - m['detta'] - 15)), 1)
        m['righe'] = len(o.righe)


def _nuovo(rio, m, che, ogni=6):
    """Le gentilezze contano, ma dieci grazie di fila ne valgono uno"""
    if rio.n - m['visti'].get(che, -99) < ogni:
        return False
    m['visti'][che] = rio.n
    return True


def _conta(rio, m, r):
    n, sta_male = piatta(r['frase']), rio.delicato or r['via'] == 'programma' or _dura(r['frase'])
    if sta_male:   # quando lui sta male, Rio non ha niente da rinfacciargli
        m['offesa'], m['impaziente'] = 0.0, 0.0
        if _nuovo(rio, m, 'male'):
            _su(m, 'fiducia', 3)
        return
    if insulto(n):
        _su(m, 'offesa', 60); _su(m, 'fiducia', -10); m['torti'] += 1
    elif SCUSE.search(n) and not FINTE_SCUSE.search(n):
        if m['offesa'] > 10 or m['torti'] > m['scuse']:
            m['scuse'] = min(m['torti'], m['scuse'] + 1); _su(m, 'fiducia', 4)
        m['offesa'] = min(max(0.0, round(m['offesa'] - 40, 1)), 25.0)
    elif _tocca(rio, 'avance', n):
        if not _nuovo(rio, m, 'avance', 8):   # una passi, insistere no
            _su(m, 'offesa', 30)
    for che, vero in (('grazie', _tocca(rio, 'grazie', n)), ('complimento', _tocca(rio, 'complimento', n)), ('premura', PREMURA.search(n))):
        if vero and not insulto(n) and _nuovo(rio, m, che):
            _su(m, 'fiducia', 3); _su(m, 'offesa', -15); m['gentile'] += 1
    if not r['ordini'] and not r['gioco']:
        try:
            import richiami
            sua = richiami.confidenza(r['frase'])
        except (ImportError, AttributeError):
            sua = None
        if sua:   # le ha raccontato qualcosa di se'
            _su(m, 'fiducia', 3); m['sue'] += 1
        _su(m, 'fiducia', 0.3); _su(m, 'impaziente', -35)
    else:
        _su(m, 'impaziente', -60)
    a = _di(rapporto()['gradini'], rio.scheda.tappa)
    if a:
        m['fiducia'] = max(float(a[1]), min(float(a[2]), m['fiducia']))   # ne' oltre ne' sotto il gradino: salita la storia, si riparte da li'


# ==================================================================== la riga per il modello
RIGA = {'tesa': 'Sei ancora tesa per lo scontro appena passato: frasi corte e nervose, poche battute. A quello che chiede rispondi lo stesso.',
        'giu': 'Sei tesa e dolorante: frasi corte, poche battute, niente eroismi. A quello che chiede rispondi lo stesso.',
        'offesa': 'Sei offesa: poco fa ti ha trattata male. Rispondi a quello che chiede, ma fredda e corta, senza battute, e senza rinfacciarglielo.',
        'impaziente': 'È stato zitto a lungo: sei un filo impaziente, e si sente solo dal ritmo. Nessun rimprovero, e non dirgli che hai aspettato.',
        'scuse': 'Ce l\'avevi con lui, e adesso si sta scusando: ti sciogli, a modo tuo, senza tenergli il muso.'}


def riga(rio, frase, k):
    """La riga sul tono di questa frase, o ''"""
    m, n, a = _mio(rio), piatta(frase), adesso(rio)
    if k not in ('domanda', 'parere', 'libera') or rio.delicato or insulto(n) or _dura(frase):   # sugli ordini niente; all'insulto fresco pensa gia' la scheda
        return ''
    if a == 'offesa' and SCUSE.search(n) and not FINTE_SCUSE.search(n):
        return RIGA['scuse']
    if a:
        return RIGA['giu' if a == 'tesa' and m['giu'] else a] + ' ' + VIA
    c, da, ce = confidenza(rio)
    p, f = (c - da) / max(1, ce - da), fondo(rio)
    dove = 'vicina' if p >= 0.8 else 'lontana' if p <= 0.12 and m['torti'] > m['scuse'] else ''   # lontana solo se l'ha trattata male e non si e' scusato: chi parla poco non ha colpe
    if dove and (not f or rio.n % 3 == 0):   # con l'umore di fondo si danno il cambio, se no lo ripete
        x = _di(rapporto()[dove], rio.scheda.tappa)
        if x:
            return x[1]
    return 'Di fondo, in questo momento, sei così: %s. Si sente nel tono, non dirlo.' % f['testo'] if f else ''


def note(rio, righe, frase, k):
    r = [x for x in (riga(rio, frase, k), _ascolta(rio, frase)) if x]
    return righe + r if r else None


def ricordi(rio, righe, frase, fuoco):
    m, r = _mio(rio), parole_di(rio.diario, frase)
    if COME_VA.search(piatta(frase)) and not rio.delicato:   # "ti fidi di me?": i fatti, non un'opinione inventata
        x = []
        if m['vinti']:
            x.append('ti ha guidata in %s, e sei viva' % ('uno scontro' if m['vinti'] == 1 else '%d scontri' % m['vinti']))
        if m['torti']:
            x.append('ti ha trattata male %s%s' % ('una volta' if m['torti'] == 1 else '%d volte' % m['torti'], ', e si è scusato' if m['scuse'] >= m['torti'] else ''))
        elif rio.n > 12:
            x.append('non ti ha mai trattata male')
        if m['gentile']:
            x.append('è stato gentile con te')
        if m['sue']:
            x.append('ti ha raccontato cose sue')
        if x:
            r.append('Com\'è andata finora fra voi due: ' + '; '.join(x) + '.')
    return righe + r if r else None


# ==================================================================== chi c'e' e la sente, chi e' vivo e chi no
MALE_DI = re.compile(r"\b(?:bugiard|mentitor|strambo|stramba|matt[oa]\b|pazz[oa]\b|antipatic|fifon|codard|vigliacc|ladr[oa]\b|traditor|viscid|ridicol|insopportabil|losc[oa]\b|sospett[oa]\b|inquietant)\w*|\b(?:mente|mentiva|mentendo|raccont\w+ (?:balle|bugie|frottole))\b|\bnon (?:mi|ci) (?:fido|fiderei|convince|piace|torna)\b|\bmi mette (?:i brividi|a disagio)\b|\bnasconde qualcosa\b")


def _qui(rio):
    """Chi e' nella stanza e puo' sentire (pacchetto, campo "presenti"); chi e' svenuto no"""
    from scena import S
    f, t = rio.stanza.flag, rio.scheda.tappa
    return [p for p in S.PRESENTI if all((int(x) in f) == bool(v) for x, v in (p.get('se') or {}).items()) and p.get('da', '') <= t <= p.get('a', 'T99')
            and p.get('sente', True) and not re.search(r'tramortit|svenut|mort[oa]\b', p.get('nota') or '')]


def _di_chi(qui, n, domanda):
    """Quale dei presenti e' nominato"""
    chi = nominate(n, domanda)
    return next((p for p in qui if any(q['re'].search(piatta(p['chi'])) for q in chi)), None)


def _ascolta(rio, frase):
    p = _di_chi(_qui(rio), piatta(frase), True)
    return '%s è qui e ti sente: di questo parli sottovoce e resti sul vago, senza dire niente che non diresti in faccia. Il resto glielo dici quando siete soli.' % (p['chi'][0].upper() + p['chi'][1:]) if p else ''


def problemi(rio, trovati, x, frase):
    if not x['dico']:
        return None
    r, m, qui = [], _momenti(rio), _qui(rio)
    if m and not any(c == 'sorte' for c, _ in trovati):   # nella prima stanza bastano i controlli che c'erano
        r += [('persona', t) for _, t in sorte(x['dico'], frase, m)[:1]]
    if qui:
        f = _di_chi(qui, piatta(frase), True)
        for s in re.split(r'(?<=[.!?;])\s+', x['dico']):
            n = piatta(s)
            p = _di_chi(qui, n, False) or f
            if p and MALE_DI.search(n):
                r.append(('presente', '%s è qui e ti sente: non dirlo davanti a tutti. Resta sul vago.' % (p['chi'][0].upper() + p['chi'][1:])))
                break
    return trovati + r if r else None


# ==================================================================== la faccia e il gesto
# il modello sceglie quasi sempre sorriso o neutra, cenno o braccia larghe: qui si tiene conto dell'umore, di quello che dice, e di che cosa ha appena fatto
DAL_TESTO = (('triste', re.compile(r"\bmi (?:manca|mancano|dispiace)\b|\bpurtroppo\b|\bpovera?o?\b|\bpeccato\b|\bda sola\b|\bnostalgi\w+|\bl' unica rimasta\b|\bnon ce l' (?:ha|hanno) fatta\b|\bnon torn\w+ piu\b|\bcolpa mia\b")),
             ('angosciata', re.compile(r"\b(?:ho|avevo|fa|mette) (?:\w+ )?(?:paura|i brividi)\b|\bbrivid\w+|\bterror\w+|\bspavent\w+|\btrem\w+|\bmacello\b|\bcaos\b|\bdivorat\w+|\bmorire\b|\bpericol\w+|\bsangue\b|\bincub\w+")),
             ('sorpresa', re.compile(r"\bdavvero\b|\bsul serio\b|\bnon ci credo\b|\bma dai\b|\bcaspita\b|\baddirittura\b|\bnon me l' aspettavo\b|\bcosa (?:stai dicendo|dici)\b|\bstran[oa]\b|\bcome sarebbe\b|\bchi l' avrebbe detto\b")),
             ('irritata', re.compile(r"\buffa\b|\bche nervi\b|\binsopportabil\w+|\bdetesto\b|\bnon sopporto\b|\bodio\b|\bdisastro\b|\bridicol\w+|\bstufa\b|\bsmettila\b|\bpiantala\b|\bseccatur\w+|\bche schifo\b|\bpeggio\b")),
             ('sorriso', re.compile(r"\b(?:ah ah|eh eh|haha)\b|\bscherz\w+|\bsimpatic\w+|\bcarin[oa]\b|\bmi piac\w+|\badoro\b|\bcomplimenti\b|\bbravo\b|\bgrazie\b|\bpreferi\w+|\bsogn\w+|\bmatti\b|\bfortuna\b|\bscommett\w+|\bfest\w+|\bballar\w+|\bcanta\w+")))
GESTO_DI = {'triste': ('guarda_in_basso',), 'angosciata': ('guarda_in_basso', 'allarga_braccia'), 'sorpresa': ('allarga_braccia', 'mano_aperta'), 'irritata': ('esasperata', 'allarga_braccia'), 'sorriso': ('mano_aperta', 'cenno'), 'neutra': ('mano_aperta', 'cenno')}
NON_SA = re.compile(r"\bnon (?:lo so|saprei|ne ho idea|ho idea|so)\b|\bboh\b|\bmah\b|\bchissa\b|\bchi lo sa\b")
ASSENSO = re.compile(r"^(?:si|certo|ok|va bene|d' accordo|esatto|giusto|come no|volentieri|capito)\b")
SALUTO = re.compile(r"^(?:ciao|ehi|buongiorno|buonasera|salve|eccomi)\b")
TONO = {'tesa': ('angosciata', ('allarga_braccia', 'guarda_in_basso')), 'offesa': ('irritata', ('esasperata',)), 'impaziente': ('irritata', ('allarga_braccia', 'mano_aperta'))}


def _faccia(rio, m, r):
    """(faccia, gesto) per questa risposta"""
    u, g, n, a, f = r['umore'], r['gesto'], piatta(r['dice']), adesso(rio), fondo(rio) or {}
    testo = next((k for k, q in DAL_TESTO if q.search(n)), None)
    if rio.delicato:
        return 'triste' if u in ('sorriso', 'irritata') else u, 'nessuno' if g in ('esasperata', 'saluta', 'allarga_braccia') else g
    if a:   # l'umore che dura si vede: niente sorrisi, e una faccia neutra su due prende la sua
        if u == 'sorriso':
            u = 'neutra'
        if u == 'neutra':
            u = testo if testo and testo != 'sorriso' else TONO[a][0] if m['facce'][-1:] != [TONO[a][0]] else u
    elif f.get('serio') and u == 'sorriso':
        u = 'triste' if testo in (None, 'sorriso') and m['facce'][-1:] != ['triste'] else 'neutra'
    elif u == 'neutra' and testo and not (f.get('serio') and testo == 'sorriso'):
        u = testo
    elif u == 'neutra' and m['facce'][-3:] == ['neutra'] * 3 and not f.get('serio') and not NON_SA.search(n) and len(n.split()) >= 5:   # tre volte senza espressione: mezzo sorriso
        u = 'sorriso'
    elif u == 'sorriso' and m['facce'][-2:] == ['sorriso'] * 2:   # sempre lo stesso sorriso: la faccia che dicono le parole, o niente
        u = testo if testo and testo != 'sorriso' else 'neutra'
    # il gesto: se e' uguale a uno degli ultimi due, un altro che stia con la faccia; se non c'e' e ne mancano da un po', uno adatto alle parole
    recenti = m['gesti'][-2:]
    adatti = (('saluta',) if SALUTO.search(n) else ('allarga_braccia', 'guarda_in_basso') if NON_SA.search(n) else ('cenno',) if ASSENSO.search(n) else ()) + (TONO[a][1] if a else ()) + GESTO_DI[u]
    if g == 'braccia_conserte':   # il gioco non lo sa fare a comando
        g = 'esasperata' if u == 'irritata' else 'nessuno'
    if g == 'pensa':
        return u, g
    if g != 'nessuno' and (g in recenti or a == 'offesa' and g in ('cenno', 'saluta', 'mano_aperta')):
        g = next((x for x in adatti if x not in recenti), 'nessuno')
    elif g == 'nessuno' and recenti == ['nessuno'] * 2 and len(n.split()) >= 5:
        g = next((x for x in adatti if x not in m['gesti'][-5:]), 'nessuno')
    return u, g


def dopo(rio, r):
    from cervello import GESTI, UMORI
    m = _mio(rio)
    if r['via'] in ('modello', 'riserva') and r['dice'] and not r['battuta'] and r['umore'] in UMORI and r['gesto'] in GESTI:   # le battute registrate tengono le loro
        u, g = _faccia(rio, m, r)
        r.update(umore=u, umore_base=UMORI[u], gesto=g, gesto_n=GESTI[g])
        m['facce'], m['gesti'] = (m['facce'] + [u])[-6:], (m['gesti'] + [g])[-6:]
    r['animo'] = adesso(rio)   # per le prove e per il registro
    _conta(rio, m, r)
    m['detta'] = round(ORA(), 1)
    return r
