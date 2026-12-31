# GENERATO da strumenti/lingua.py: si cambia cervello/umore.py o lingue/en/
# L'umore e la confidenza di Rio, che durano (SEN-05), e chi e' vivo, morto o li' ad ascoltare (K6; i dati e le regole delle persone stanno in diario.py).
# Tre contatori da 0 a 100 tenuti dal programma, che calano da soli: tesa (scontri, ferite), offesa (insulti), impaziente (lui tace a lungo senza far niente). E la confidenza, che sale piano.
# I gradini della confidenza li decide la storia (scheda/ANTICIPAZIONI_rapporto.json: da quanto a quanto); come lui la tratta la sposta dentro il gradino, mai fuori.
# Regola: qui si cambiano SOLO il tono (una riga accanto alla frase), la faccia e il gesto. Mai un ordine, un fatto, un permesso; sugli ordini la riga non c'e' nemmeno.
# Tutto sta in rio.moduli['umore'], quindi va con la memoria e con i salvataggi: ricaricato un salvataggio, l'umore e' quello di quel momento.
import functools, json, os, re, time
from diario import parole_di, piatta, nominate, sorte
from percorsi import QUI

_BRUTTO = r"(?:stupid|dumb|idiot|moron|useless|ugly|pathetic|worthless|annoying|insufferable|unbearable|obnoxious|a (?:joke|disaster|loser|bitch|pain)|an? (?:\w+ )?(?:idiot|moron|jerk|bitch|loser|cow|witch|brat|imbecile)|dense|slow|clumsy|incompetent|terrible|the worst|retarded|full of shit|crap)"

ORA = time.time   # nelle prove si cambia
SOGLIA = (('tesa', 50), ('offesa', 40), ('impaziente', 60))   # vale il primo attivo, in quest'ordine
CALA = {'tesa': 1 / 3, 'offesa': 1 / 4, 'impaziente': 0}      # al secondo
VUOTO = {'tesa': 0.0, 'offesa': 0.0, 'impaziente': 0.0, 'fiducia': 20.0, 'ora': 0, 'detta': 0, 'partita': None, 'scontri': 0, 'righe': 0, 'vita': 1000, 'giu': 0, 'vinti': 0, 'torti': 0, 'scuse': 0, 'gentile': 0, 'sue': 0, 'visti': {}, 'facce': [], 'gesti': []}
# un insulto e' un insulto solo se e' per lei: "cazzo, che paura" e "che stupido sono" non lo sono
A_LEI = re.compile(r"\byou (?:are|were|look|sound) (?:\w+ ){0,3}?" + _BRUTTO + r"\b|\byou (?:suck|stink|disgust me|make me sick)\b|\bi hate you\b|\b(?:fuck|screw|damn) (?:you|off)\b|\bgo to hell\b|\bget lost\b|\bdrop dead\b|\bpiss off\b|\bbite me\b|\byou (?:\w+ )?(?:idiot|moron|bitch|whore|slut|jerk|loser|imbecile|cow|witch|brat|dumbass)\b|^(?:\w+ )?(?:idiot|moron|bitch|dumbass)$|\b(?:dumb|stupid) (?:bitch|girl|cow|waitress|woman|blonde)\b|\bpiece of (?:shit|crap|garbage|trash)\b|\byou are (?:good for nothing|no (?:use|help))\b|\byou do not (?:know|understand) (?:shit|a damn thing|anything|a thing)\b|\bshut up\b")
NON_A_LEI = re.compile(r"\byou are not\b|\bi (?:am|was|feel) (?:\w+ ){0,3}?(?:stupid|dumb|an? (?:\w+ )?(?:idiot|moron|jerk|loser)|useless|terrible|the worst)\b|\b(?:he|she|it|they|this|that|gino|naomi) (?:is|was|are|were) (?:\w+ ){0,2}?(?:stupid|dumb|an? (?:idiot|moron|jerk)|useless|terrible)\b|\b(?:called|told) me\b|\b(?:stupid|dumb|silly) (?:question|joke|idea|story|cell|door|room|radio|machine|lock|thing|game|computer|locker)\b|\b(?:not|never) (?:\w+ )?(?:stupid|dumb|useless)\b|\bwho (?:called|told)\b")
SCUSE = re.compile(r"\b(?:sorry|i apologi[sz]e|my apolog(?:y|ies)|forgive me|pardon me|did not mean (?:to|it|that)|was (?:just |only )?(?:kidding|joking)|my bad|i was wrong|i went too far|my mistake|i was (?:a jerk|rude|mean|out of line))\b")
FINTE_SCUSE = re.compile(r"^(?:oh )?(?:i am )?(?:sorry|excuse me|pardon(?: me)?)(?: \w+)? (?:but|can you|could you|what|how|where|who|why|when|have you|are you|is|do you|did you|i (?:did|do|could|can) not (?:hear|understand|get|catch)|say that)\b|^(?:sorry|pardon)$")
PREMURA = re.compile(r"\bhow are you\b(?! (?:going|planning|supposed))|\bhow (?:do you|are you) feel\w*\b|\bare you (?:ok|okay|all right|alright|hurt|tired|safe|cold|scared)\b|\bbe careful\b|\btake care\b|\bstay safe\b|\bwatch out\b|\bdo not (?:be (?:afraid|scared)|worry)\b|\bi am (?:right )?(?:here|with you)\b|\bi (?:am worried|worry) about you\b|\b(?:you|we) (?:can|will|are going to) (?:do this|make it|be (?:fine|ok|okay|all right))\b|\byou are not alone\b|\b(?:get some|take a) (?:rest|breath|break)\b|\btake your time\b|\bi (?:have )?got your back\b")
COME_VA = re.compile(r"\b(?:do )?you trust me\b|\bwhat do you think (?:of|about) me\b|\bare we (?:\w+ )?friends\b|\bdo you like me\b|\bdo you (?:hate|dislike) me\b|\bhow (?:have i|did i|do i) (?:been )?treat\w*|\b(?:did|have) i (?:hurt|offend\w*|upset) (?:you|your)\b|\bare you (?:still |\w+ )?(?:mad|angry|upset|pissed)(?: at me| with me)?\b|\bhow am i doing\b|\bam i (?:\w+ )?(?:good|doing (?:well|good|okay|ok))\b|\bwhat (?:am i like|kind of person am i)\b")
VIA = 'This matters more than how you usually take things.'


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
RIGA = {'tesa': 'You\'re still tense from the fight that just ended: short, nervous sentences, few jokes. Still answer what they ask.',
        'giu': 'You\'re tense and in pain: short sentences, few jokes, no heroics. Still answer what they ask.',
        'offesa': 'You\'re hurt: a little while ago they treated you badly. Answer what they ask, but cold and brief, no jokes, and without throwing it in their face.',
        'impaziente': 'They\'ve been silent for a long time: you\'re a touch impatient, and it only shows in your rhythm. No scolding, and don\'t tell them you waited.',
        'scuse': 'You were mad at them, and now they\'re apologizing: you soften, in your own way, without holding a grudge.'}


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
    return 'Underneath, right now, you\'re like this: %s. It comes through in your tone, don\'t say it.' % f['testo'] if f else ''


def note(rio, righe, frase, k):
    r = [x for x in (riga(rio, frase, k), _ascolta(rio, frase)) if x]
    return righe + r if r else None


def ricordi(rio, righe, frase, fuoco):
    m, r = _mio(rio), parole_di(rio.diario, frase)
    if COME_VA.search(piatta(frase)) and not rio.delicato:   # "ti fidi di me?": i fatti, non un'opinione inventata
        x = []
        if m['vinti']:
            x.append('they guided you through %s, and you\'re alive' % ('a fight' if m['vinti'] == 1 else '%d fights' % m['vinti']))
        if m['torti']:
            x.append('they treated you badly %s%s' % ('once' if m['torti'] == 1 else '%d times' % m['torti'], ', and apologized' if m['scuse'] >= m['torti'] else ''))
        elif rio.n > 12:
            x.append('they never treated you badly')
        if m['gentile']:
            x.append('they were kind to you')
        if m['sue']:
            x.append('they told you things about themselves')
        if x:
            r.append('How it\'s gone between you two so far: ' + '; '.join(x) + '.')
    return righe + r if r else None


# ==================================================================== chi c'e' e la sente, chi e' vivo e chi no
MALE_DI = re.compile(r"\b(?:liars?|creepy|weirdo|weird|crazy|insane|nuts|unpleasant|coward\w*|thie(?:f|ves)|traitors?|slimy|sleazy|ridiculous|insufferable|unbearable|annoying|shady|suspicious|sketchy|disturbing|jerk|idiot|fishy)\b|\b(?:is|was) lying\b|\b(?:lies|lied) to\b|\btell\w* (?:lies|stories)\b|\bnot (?:trust|like|buy|convinced)\b|\bgives? me the creeps\b|\bmakes? me (?:uneasy|uncomfortable)\b|\bhiding something\b|\bsomething(?: is)? off about\b")


def _qui(rio):
    """Chi e' nella stanza e puo' sentire (pacchetto, campo "presenti"); chi e' svenuto no"""
    from scena import S
    f, t = rio.stanza.flag, rio.scheda.tappa
    return [p for p in S.PRESENTI if all((int(x) in f) == bool(v) for x, v in (p.get('se') or {}).items()) and p.get('da', '') <= t <= p.get('a', 'T99')
            and p.get('sente', True) and not re.search(r'tramortit|svenut|mort[oa]\b|unconscious|knocked out|passed out|dead\b', p.get('nota') or '')]


def _di_chi(qui, n, domanda):
    """Quale dei presenti e' nominato"""
    chi = nominate(n, domanda)
    return next((p for p in qui if any(q['re'].search(piatta(p['chi'])) for q in chi)), None)


def _ascolta(rio, frase):
    p = _di_chi(_qui(rio), piatta(frase), True)
    return '%s is here and can hear you: about this you keep your voice down and stay vague, and you say nothing you wouldn\'t say to their face. You\'ll tell the rest when the two of you are alone.' % (p['chi'][0].upper() + p['chi'][1:]) if p else ''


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
                r.append(('presente', '%s is here and can hear you: don\'t say it in front of everyone. Stay vague.' % (p['chi'][0].upper() + p['chi'][1:])))
                break
    return trovati + r if r else None


# ==================================================================== la faccia e il gesto
# il modello sceglie quasi sempre sorriso o neutra, cenno o braccia larghe: qui si tiene conto dell'umore, di quello che dice, e di che cosa ha appena fatto
DAL_TESTO = (('triste', re.compile(r"\bi miss\b|\bi am sorry\b|\bunfortunately\b|\bsadly\b|\bpoor (?:thing|\w+)\b|\btoo bad\b|\ball alone\b|\bby myself\b|\bnostalgi\w+|\bthe only one left\b|\bdid not make it\b|\bnever (?:coming|came|come) back\b|\bmy fault\b|\bheartbreaking\b")),
             ('angosciata', re.compile(r"\b(?:scared|afraid|terrif\w+|terror|frighten\w*|shaking|trembl\w+|shiver\w*|creepy|creeps|goosebumps|chaos|slaughter|massacre|devour\w+|danger\w*|blood|nightmare\w*|to die)\b")),
             ('sorpresa', re.compile(r"\breally$|^really\b|\bseriously\b|\bno way\b|\bi can not believe\b|\bwow\b|\bwhoa\b|\bdid not (?:expect|see) that\b|\bwhat are you (?:saying|talking about)\b|\bstrange\b|\bweird\b|\bwhat do you mean\b|\bwho would have thought\b|\bhuh$|^huh\b")),
             ('irritata', re.compile(r"\bugh\b|\bannoying\b|\binsufferable\b|\bi (?:hate|can not stand)\b|\bdisaster\b|\bridiculous\b|\bfed up\b|\bsick of\b|\bstop it\b|\bcut it out\b|\bnuisance\b|\bgross\b|\bdisgusting\b|\bworse\b|\bgive me a break\b")),
             ('sorriso', re.compile(r"\b(?:ha(?: ha)+|haha\w*|heh|hehe)\b|\b(?:joking|kidding|joke)\b|\bfunny\b|\bcute\b|\bi (?:like|love|adore)\b|\bcongratulations\b|\bgood job\b|\bnice (?:one|try|work)\b|\bwell done\b|\bthank(?:s| you)\b|\bfavou?rite\b|\bdream\w*|\blucky\b|\bi bet\b|\bpart(?:y|ies)\b|\bdanc\w+|\bsing\w*")))
GESTO_DI = {'triste': ('guarda_in_basso',), 'angosciata': ('guarda_in_basso', 'allarga_braccia'), 'sorpresa': ('allarga_braccia', 'mano_aperta'), 'irritata': ('esasperata', 'allarga_braccia'), 'sorriso': ('mano_aperta', 'cenno'), 'neutra': ('mano_aperta', 'cenno')}
NON_SA = re.compile(r"\b(?:do not|would not) (?:really |even )?know\b|\bno (?:idea|clue)\b|\bdunno\b|\bnot sure\b|\bwho knows\b|\bbeats me\b|\bhard to say\b|\bcan not say\b|\bcould not tell you\b")
ASSENSO = re.compile(r"^(?:yes|yeah|yep|sure|ok|okay|all right|alright|of course|exactly|right|got it|fine|absolutely|understood|agreed|good idea)\b")
SALUTO = re.compile(r"^(?:hi|hey|hello|good (?:morning|evening)|bye|goodbye|see you|here i am)\b")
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
