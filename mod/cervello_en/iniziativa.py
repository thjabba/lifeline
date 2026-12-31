# GENERATO da strumenti/lingua.py: si cambia cervello/iniziativa.py o lingue/en/
# Rio parla per prima (SEN-07). Il gioco chiede ogni pochi secondi (POST /iniziativa): qui si decide se c'e' un'occasione e si da' una frase gia' pronta. Se manca, il servizio la fa scrivere in sottofondo (scrivi) e il gioco la trova alla domanda dopo.
# Occasioni, dalla piu' forte: partita ripresa ("dove eravamo rimasti"), scontro appena finito, letta una cosa che parla di lei, una cosa raccontata da lui (richiami.scegli), silenzio lungo.
# Regole: al massimo una ogni due minuti; dopo due lasciate cadere tace finche' non parla lui; mai se lui sta male, se e' offesa, in uno scontro, dopo un filmato.
# Niente indizi: il modello che scrive queste frasi NON riceve la descrizione della stanza, ne' gli ordini, ne' che cosa ha addosso; solo quello che e' gia' successo e quello che sa di lui. Poi si controlla: nessuna cosa della stanza non ancora guardata, nessun ordine, nessuna proposta.
# Se il gioco non chiede, qui non succede niente: nessuna domanda al modello, niente nella memoria. LIFELINE_INIZIATIVA=0 = spenta anche se il gioco chiede.
# rio.moduli['iniziativa'] (va con i salvataggi): ora = ultima frase sua, zitte = ultima detta solo perche' c'era silenzio, giro = spunto, dette = le sue frasi, temi = occasioni gia' usate. Quello che vale solo adesso (frasi pronte, scontro appena visto) sta in rio.sua_parola.
# Di che cosa parla: spunti.py. Lo stesso tema mai due volte, ne' in questa partita ne' in quella dopo; il conto sta in rio.sua_parola['quaderno'] e su disco, fuori dai salvataggi.
import difflib, os, random, re, time
import spunti
from diario import Diario, forma, piatta

ORA = time.time   # nelle prove si cambia
ACCESA = os.environ.get('LIFELINE_INIZIATIVA') != '0'
OGNI, IGNORATE = 120, 2       # secondi fra due frasi sue; quante lasciate cadere prima di smettere
ANTICIPO = 20                 # la frase si scrive quando mancano meno di questi secondi
SOGLIA = {'ripresa': 4, 'scontro': 7, 'letta': 12, 'sua': 45, 'silenzio': 75}   # da quanto si tace
FRESCO = {'scontro': 90, 'letta': 120}   # dopo non e' piu' "appena"
ASSENZA, SILENZI = 1800, 300  # da quanto non si giocava perche' sia un ritorno; fra due frasi dette solo per il silenzio
DOPO = {'filmato': 60, 'morta': 30, 'scena': 15}   # dopo una scena importante sta zitta per un po'
TENUTE, SCORTA = 40, 30       # frasi sue da ricordare per non ripeterle; dopo quante frasi una frase pronta e' vecchia
MEMORIA = {'ora': 0, 'zitte': 0, 'giro': 0, 'dette': [], 'temi': [], 'partita': ''}
_ultima = [0.0]               # l'ultima frase sua in questo programma: caricare un salvataggio non accorcia i due minuti

# una cosa letta che la riguarda: c'e' il suo nome, o lei ha detto "anch'io"
RIGUARDA = re.compile(r"\bRio\b|\b(?:[Mm]e,? too|(?:[Ss]o|as) do I|I do,? too|[Ss]ame here)\b|\b[Ww]aitress(?:es)?\b")
# ordini e proposte: qui il controllo e' largo apposta. Una frase buona buttata costa un secondo, una mossa suggerita rovina il gioco
_CAPO = r"(?:^|[.!?,;:] ?|\b(?:come on|so|now|okay|ok|listen|meanwhile|operator|please|well|hey|just|let us|and then) )"
COMANDA = re.compile('|'.join((
    r"\blet(?: us|['’]?s)\b|\b(?:shall|should|can|could) (?:we|i)\b|\bwe (?:will|are going to|are gonna)\b(?! (?:not )?(?:die|laugh|remember|be okay|be fine|make it))",
    r"\b(?:we|you) (?:really )?(?:should|must|need|have to|ought|could|can(?! not| hear| imagine| tell| laugh)|might|had better|better)\b|\bwe have got to\b|\b(?:do |would )?you (?:want|wanna|would like)(?: me| us)? to\b|\bif you (?:want|like|feel like)\b|\bwould you (?:rather|like|mind)\b|\bup to you\b|\byour (?:call|turn|move)\b|\byou (?:decide|choose|pick)\b",
    r"\bi (?:have to|need to|must|should|ought to|have got to)(?! (?:admit|say|confess|be honest|tell you|thank|laugh|apologize)\b) \w+", r"\bi (?:can|could)(?! not| hear| feel| still| only| imagine| see why| tell| almost| use| sleep| eat| swear| barely| hardly| never| have| do without| picture| smell| finally)\b", r"\b(?:i|we|you) (?:still |only |just )?need(?! to admit| a drink| a coffee| a nap| sleep| your voice)\b|\b(?:would|might|could|may) (?:help|come in handy|be useful|do the trick)\b", r"\b(?:we|i) (?:are|am) (?:still )?missing\b(?! (?:home|you))", r"\b(?:is|are|was) needed\b|\bcomes? in handy\b",
    r"\bwhat (?:do we do|should (?:i|we)|now|next|is next|have you got in mind|do you have in mind|is the plan|am i supposed)\b", r"\b(?:which way|where (?:to|do we (?:go|start)|am i going|are we going|should (?:i|we)|next))\b", r"\b(?:the|a|any|our) (?:\w+ )?plan\b", r"\bnext (?:step|move|stop|room|door|thing)\b", r"\bready (?:to|for|when|if)\b",
    r"\bwe (?:have not|did not|never|have yet to)\b", r"\b(?:it is|it would be|might be|maybe it is|is it|about|high) (?:the |a )?(?:(?:good |right )?(?:time|moment|better|best)|a good idea) (?:to|if|that|we|i|you|for)\b", r"\bbetter (?:if|to|that|get|go|off if)\b", r"\btell me (?:where|if|when|which|what (?:to|i (?:should|have|need|am)|you want|we)|how to)\b", r"\b(?:an|new|some|any|your|more|another|next|give me|the) (?:\w+ )?(?:orders?|instructions?|directions?)\b", r"\b(?:waiting for|await\w*|wait for) (?:\w+ )?(?:orders?|instructions?|you|directions|your)\b",
    _CAPO + r"(?:i (?:will|am going to|am about to|shall) (?!not|never|always|remember|miss|be|sleep|need|admit|take a (?:\w+ )?(?:long )?(?:shower|nap|bath)|drink|paint|tell you|have|say|laugh|dream|get used)\w+|i am (?:just )?(?:opening|taking|reading|checking|looking (?:at|around|in|into|under|behind|through|for)|heading|going (?!crazy|nuts|insane|mad|to be|to need|to miss|to remember|to sleep)|leaving|moving|grabbing|pressing|entering|trying|searching|walking|coming)|off i go|here i go)\b",   # dice che lo fa
    _CAPO + r"(?:look(?! ?,| ?\.| i\b| you\b| who| at (?:me|us|you)| that\b| it\b| what (?:i|you))|check|search|open|take(?! that| my)|grab|get(?! this| it$)|read(?! somewhere)|go(?! figure)|come(?! on\b)|unlock|turn|press|push|pull|try|use|move|hurry|give|send|bring|help|find|shoot|aim|wait(?! ?,| ?\.| till| until|$)|follow|continue|proceed|start|stop|climb|step|keep (?:going|looking|moving|searching|your eyes)|do (?:it|that|something)|make (?:it|sure|your)|watch out|be careful|show me|hand me|pick)\b")))
AL_MASCHILE = re.compile(r"\bi (?:am|was|would be|used to be) (?:\w+ ){0,2}?(?:a|the) (?:\w+ )?(?:guy|man|boy|waiter|gentleman|dude|male|son|brother)\b")
FUORI = re.compile(r"\bgam(?:e|es|er|ers|ing|eplay)\b|\bplay(?:er|ers|through|ing)\b|\bsave (?:file|game|data)\b|\bsaved\b(?! (?:me|my|us|you|your|the day))|\bdiar(?:y|ies)\b|\blevels?\b|\b(?:main|fictional|game|story|playable) characters?\b|\bmissions?\b|\b(?:re)?load(?:ed|ing)\b|\bprogram\w*|\bmicrophones?\b|\bmic\b|\bscreenshot\w*")   # parole di chi sta davanti allo schermo
SUGGERISCE = re.compile(r"\b(?:clues?|hints?|solutions?|(?:pass)?codes?|passwords?|(?:key ?|id )?cards?(?= (?:for|to|that))|key ?cards?|combinations?|keys?|useful|important|hidden|suspicious|(?:weird|strange|odd|funny) (?:that|how)|something (?:strange|weird|odd|useful|off|fishy|under|underneath|inside|behind|we (?:missed|need)|does not add up)|intrigu\w+|makes? me curious|i (?:am )?(?:wonder|wondering|curious) (?:what|if|whether) (?:is|there|that|it)|(?:i|we) (?:have not|never|did not) (?:\w+ )?(?:look|check|open|read|see|seen|touch)\w*|somewhere (?:in |around )?here)\b")

DICE_COSI = """# HOW YOU TALK RIGHT NOW
This time you speak first: they haven't said anything. Spoken American English, alive, subtitle-sized: one sentence or two, twenty-five words at most in all. Everyday words, no poetry, no complicated comparisons. Just one thought, precise and yours, and then you stop. You talk to them as "you"; "operator" rarely, and never "he", "she", "sir" or "man".
- You don't tell them what to do and you don't propose anything, not to them and not to yourself: no "let's go", "we should", "do you want me to", "what do we do", "look", "help me". You don't say what's missing, what's needed, what you two haven't done yet.
- Where you are and what's around you right now you can NOT describe: never name furniture, doors, objects, writing, noises, smells. The only exceptions are the things written in WHAT HAS ALREADY HAPPENED.
- You don't add facts: only what's written here. You don't say you did, saw or heard anything else. What you don't tell about yourself stays yours, and you don't hint at it.
- You don't scold them for being quiet: you can tease them gently. No "are you still there?" if you've already said it.
- No numbers, no foreign words, no game words. One question at most, and only if you really care about the answer."""


# ==================================================================== quello che vale adesso
def _sua(rio, d):
    s = rio.__dict__.get('sua_parola')
    if s is None:   # prima domanda del gioco da quando questa partita e' aperta
        o = Diario(rio.diario.cartella)   # un lettore a parte: quello di Rio lo muove la frase, e il servizio conta su dove e' arrivato
        s = rio.sua_parola = dict(diario=o, nato=ORA(), nuova=True, lui=0, mosso=0.0, zitta=0.0, scontri=0, in_scontro=False, scontro=None, letta=None, ripresa=None, di_fila=0, quando=-1, pronte={}, vuole=None, riposo=0.0, falliti=0, usciti=set(), saltati=set(),
                                  quaderno=spunti.Quaderno(rio.diario.cartella, d.get('diario'), _mia(rio)['partita']))
    return s


def prima(rio, _, d):
    """Lui ha parlato (anche se poi la frase e' stata annullata). Se il gioco non ha mai chiesto non c'e' niente da segnare."""
    s = rio.__dict__.get('sua_parola')
    if s and d.get('testo') and not d.get('seguito'):
        s['lui'] += 1; s['mosso'] = ORA()


def _mia(rio, scrive=False):
    m = rio.moduli.get('iniziativa')
    m = dict(MEMORIA, **m) if isinstance(m, dict) else dict(MEMORIA)
    if scrive:
        m['dette'], m['temi'] = list(m['dette']), list(m['temi'])
        rio.moduli['iniziativa'] = m
    return m


def _momenti(rio):
    return tuple(getattr(rio.scheda, 'stato', None) or ())


def _fondo(rio):
    try:
        import umore
        return umore.adesso(rio), umore.fondo(rio) or {}
    except (ImportError, AttributeError):
        return None, {}


def _assenza(rio, nome):
    """Secondi da quando non si giocava: l'ultima volta che il gioco ha scritto in un altro diario. None = non e' un ritorno. Il file di questa partita deve essere appena nato, se no e' il servizio che e' ripartito a meta'."""
    altri, qui = [0.0], None
    try:
        for f in os.scandir(rio.diario.cartella):
            if f.name.endswith('.jsonl'):
                x = f.stat()
                if f.name == nome:
                    qui = x.st_ctime
                else:
                    altri.append(x.st_mtime)
    except (OSError, TypeError):
        return None
    return ORA() - max(altri) if max(altri) and qui and ORA() - qui < 600 else None


def _lette(o, righe):
    """Le cose lette in queste righe del diario che parlano di lei: [(chiave, cosa)]"""
    r = []
    for x in righe:
        q = o.RICORDI.get(x.get('s')) or {}
        if x['e'] == 'flag' and x.get('x'):
            segno = x.get('n')
        elif x['e'] == 'ordine' and isinstance(x.get('o'), list) and all(isinstance(y, str) for y in x['o']):
            segno = {forma(k): v for k, v in (q.get('segni') or {}).items()}.get(forma(x['o']))
        else:
            continue
        r += [('letta:%s:%s' % (x.get('s'), segno), c) for c in q.get('cose', ()) if segno is not None and c.get('letto') == segno and c.get('scritto') and RIGUARDA.search(c['scritto'])]
    return r


def _guarda(rio, s, d, ora):
    """Che cosa e' successo nel gioco dall'ultima domanda"""
    o, n = s['diario'], len(s['diario'].righe)
    o.leggi(d['diario']); o.momenti = _momenti(rio)
    if d.get('scena') != s.get('dove'):   # quello che qui non le e' venuto (nominava una cosa della stanza) altrove puo' andare
        s['dove'], s['saltati'] = d.get('scena'), set()
    nuove, prima_volta = o.righe[n:], s['nuova'] or len(o.righe) < n
    scontri = len(o.scontri())
    if prima_volta:   # quello che c'era gia' e' passato, non e' appena successo
        a = _assenza(rio, d['diario']) if s['nuova'] and d['diario'] else None
        s['ripresa'] = a if a and a >= ASSENZA and not d['diario'].startswith('nuova-') and (rio.memoria.scambi or any(x.get('s', 1000) < 1000 for x in o.righe)) else None
        s['nuova'] = False
    else:
        for x in nuove:
            if x['e'] in ('ordine', 'voce'):
                s['mosso'] = ora
            if x['e'] in DOPO:
                s['zitta'] = max(s['zitta'], ora + DOPO[x['e']])
        if scontri > s['scontri']:
            s['scontro'] = {'ora': ora, 'lui': s['lui'], 'k': scontri}
        for chiave, c in _lette(o, nuove):
            s['letta'] = {'ora': ora, 'lui': s['lui'], 'chiave': chiave, 'cosa': c}
    s['scontri'] = scontri
    if nuove or prima_volta:
        s['in_scontro'] = bool(next((x.get('x') for x in reversed(o.righe) if x['e'] == 'scontro' and x.get('s', 0) < 1000), 0))


def _occasione(rio, s, m, ora):
    """La migliore di adesso: {'tipo', 'chiave', ...} o None"""
    umore, _ = _fondo(rio)
    if rio.delicato or umore == 'offesa' or s['in_scontro'] or s['quando'] == s['lui'] and s['di_fila'] >= IGNORATE:
        return None
    if s['ripresa'] and not s['lui']:
        return {'tipo': 'ripresa', 'chiave': 'ripresa', 'manca': s['ripresa']}
    x = s['scontro']
    if x and x['lui'] == s['lui'] and ora - x['ora'] < FRESCO['scontro']:   # se intanto lui ha parlato, ne hanno gia' parlato
        k = s['diario'].scontri()[x['k'] - 1]
        if k['fine'].get('esito') != 'perso' and _temi_liberi(rio, s, ora, spunti.SCONTRI):
            return {'tipo': 'scontro', 'chiave': 'scontro:%s' % k['fine']['t'], 'k': k}
    x = s['letta']
    if x and x['lui'] == s['lui'] and ora - x['ora'] < FRESCO['letta'] and x['chiave'] not in m['temi'] and x['chiave'] not in s['quaderno'].usati(ora):
        return {'tipo': 'letta', 'chiave': x['chiave'], 'cosa': x['cosa']}
    import scena
    if not scena.presenti(rio.stanza.flag, rio.scheda.tappa):   # con qualcuno che ascolta le cose di lui non si dicono
        try:
            import richiami
            gia = s['quaderno'].sue()   # anche quelle riprese prima di ricaricare, o nella partita prima
            i = richiami.scegli(rio, salta=lambda x: any(_simile(x, y) for y in gia))
        except (ImportError, AttributeError):
            i = None
        if i is not None:
            c = rio.moduli['richiami']['cose'][i]
            chiave = 'sua:%d:%d' % (c['n'], c['v'])
            if chiave not in s['usciti']:   # non le e' venuta: si passa al silenzio
                return {'tipo': 'sua', 'chiave': chiave, 'i': i, 'ora': c['ora'], 'x': c['x']}
    if not SILENZI - ANTICIPO > ora - m['zitte'] >= 0 and (s['pronte'].get('silenzio:' + rio.scheda.tappa) or _spunti(rio, s, m, _fondo(rio)[1].get('serio'))):
        return {'tipo': 'silenzio', 'chiave': 'silenzio:' + rio.scheda.tappa}
    return None


# ==================================================================== le cose che non si nominano
_qui = {}
DIMOSTRA = re.compile(r"\b(?:that|this|those|these) (?:\w+ )?$")   # "quella scrivania" dove una scrivania non c'e': se l'e' inventata
LAGGIU = re.compile(r"\b(?:over there|down there|up there|back there|out there|right (?:here|there)|in (?:here|there)|around here|there (?:is|are)|i (?:can )?see|you (?:can )?see|(?:in front of|next to|near|behind|beside|by) me)\b")


def _nominate(t, tutte=False):
    """Le cose della stanza di adesso nominate in un testo: quelle del gioco e lo sfondo. Le altre solo se le indica ("quella..."). tutte = un testo del passato: anche quelle non indicate, per sapere che le conosce"""
    import percezione
    from scena import S
    from stanza_sim import Stanza
    r, s = {'cosa:%s' % c['id'] for c in Stanza.cose_in(t)}, percezione.spazio()
    if s:
        if S.SCENA not in _qui:
            _qui[S.SCENA] = {k for v in s.tutte for k in v['_nomi']}
        r |= {k for k, _ in s._teste(piatta(t))} & _qui[S.SCENA]
    n, qui = piatta(t), _qui.get(S.SCENA, ())
    indica = LAGGIU.search(n)
    return r | {'quella:' + m.group(0)[:5] for k, _, _, reg in percezione.DIZIONARIO if k not in qui for m in reg.finditer(n) if tutte or indica or DIMOSTRA.search(n[:m.start()])}


def _passato(rio, s, fatti=()):
    """(righe del passato, quella con le cose fatte in questa stanza)"""
    from scena import S
    r = s['diario'].passato(S.SCENA, set(fatti) | rio.stanza.flag)
    return r, ' '.join(x for x in r if x.startswith('In this room, in order'))


def _ammesse(rio, s, o, righe, qui):
    from scena import S
    r, t, quali = _nominate(qui), rio.scheda.testo, lambda x: {y for y in _nominate(x, True) if y.startswith('quella:')}
    if s.get('noto', (0,))[0] != (S.SCENA, t):   # le istruzioni sono lunghe: una volta per stanza
        s['noto'] = (S.SCENA, t), quali(t[:t.index('# THE ROOM')])
    r |= s['noto'][1] | quali(' '.join(righe))
    if o['tipo'] == 'letta':
        r |= _nominate(o['cosa']['nome'].split(',')[0])
    elif o['tipo'] == 'sua':   # "lavoro al computer": e' il suo, non quello della stanza
        r |= _nominate(o['x'])
    return r


# ==================================================================== il controllo
def _simile(a, b):
    import richiami
    x, y = richiami.radici(a), richiami.radici(b)
    return difflib.SequenceMatcher(None, piatta(a), piatta(b)).ratio() > 0.62 or len(x & y) >= 3 and len(x & y) > 0.6 * min(len(x), len(y))


def guai(rio, o, dice, ammesse, sue, tema=None, usati=()):
    """Che cosa non va in questa frase: [(codice, detto al modello)]. sue = le frasi gia' dette per prima, la piu' recente in fondo; tema = quello chiesto; usati = quelli che non devono tornare"""
    n, r = piatta(dice), []
    x = (spunti.temi_di(n, o['tipo'] == 'scontro') - {tema}) & (set(usati) | {'compagnia'} if tema else set(usati))   # la compagnia solo se era quello lo spunto
    if x:
        r.append(('tema', 'you\'ve already talked about this (%s): something else.' % ', '.join(sorted(y.split(':')[-1].replace('_', ' ') for y in x))))
    grezza = re.sub(r"\s+", ' ', dice.lower())
    if not 3 <= len(n.split()) <= 34 or dice.count('?') > 1:
        r.append(('misura', 'one or two sentences, twenty-five words at most and one question.'))
    x = COMANDA.search(n) or COMANDA.search(''.join({'à': 'a', 'è': 'e', 'é': 'e', 'ì': 'i', 'ò': 'o', 'ù': 'u'}.get(c, c) for c in grezza))   # la seconda con la punteggiatura: "Dai, vai"
    if x:
        r.append(('comanda', '"%s" is an order or a proposal: don\'t say what to do, not to them and not to yourself.' % x.group(0).strip(' .,;:!?')))
    x = SUGGERISCE.search(n)
    if x:
        r.append(('indizio', 'no "%s": it sounds like a hint.' % x.group(0)))
    if AL_MASCHILE.search(n):
        r.append(('genere', 'you\'re a young woman: talk about yourself as one.'))
    if re.search(r'\d', dice) or FUORI.search(n):
        r.append(('mondo', 'no numbers and no game words: to you it\'s all real.'))
    x = _nominate(dice) - ammesse
    if x:
        r.append(('cosa', 'you named something that\'s around you (%s): leave it out, talk about something else.' % ', '.join(sorted(y.split(':')[-1].replace('_', ' ') for y in x))[:80]))
    attacco = n.split()[:3]
    if any(_simile(dice, y) for y in sue + rio.memoria.dette(20)) or any(piatta(y).split()[:3] == attacco for y in sue[-6:]):
        r.append(('ripete', 'you\'ve already said that: something else, with another opening.'))
    if o['tipo'] == 'sua':
        import richiami
        if not richiami._ripresa(o['x'], dice, ''):
            r.append(('altro', 'it isn\'t clear that you\'re talking about that thing they told you: name it.'))
    if rio.offre(dice) or rio.finge(dice):
        r.append(('offre', 'don\'t offer to do anything and don\'t say you\'re doing it.'))
    y = {'dico': dice, 'ordini': [], 'coda': [], 'battuta': 0, 'atto': 'racconta', 'sai': 'so', 'umore': 'neutra', 'gesto': 'nessuno', 'ricorda': ''}
    r += rio.controlli.problemi(y, '', rio.stanza, rio.memoria.dette(), [z for z in rio.memoria.frasi_sue() if z], False, [], [], False)   # gli stessi di ogni sua frase: segreti, futuro, codici, italiano
    return r


# ==================================================================== parlare
def parla(rio, _, d):
    """La domanda del gioco. Subito: o una frase gia' pronta e ricontrollata, o niente (e in vuole() che cosa scrivere). Senza risposta la memoria torna com'era: ci pensa rio_gioco."""
    if not ACCESA or not isinstance(d, dict):
        return None
    s, m, ora = _sua(rio, d), _mia(rio), ORA()
    _guarda(rio, s, d, ora)
    s['vuole'], s['fatti'] = None, sorted(d['fatti'])
    if d['rio']['cammina'] or d['esce']:
        return None
    o = _occasione(rio, s, m, ora)
    if not o:
        return None
    zitti = min([ora - max(s['mosso'], s['nato'] if d['silenzio'] is None else 0)] + ([d['silenzio']] if d['silenzio'] is not None else []))
    manca = max(SOGLIA[o['tipo']] - zitti, max(m['ora'] if m['ora'] <= ora else 0, _ultima[0]) + OGNI - ora, s['zitta'] - ora, (m['zitte'] if m['zitte'] <= ora else 0) + SILENZI - ora if o['tipo'] == 'silenzio' else 0)
    if manca > ANTICIPO:
        return None
    pronte = s['pronte'].get(o['chiave']) or []
    if pronte:   # intanto puo' essersi spostata, o averlo gia' detto: si ricontrolla
        ammesse = pronte[0].get('finta') or _ammesse(rio, s, o, *_passato(rio, s, d['fatti']))   # anche se e' presto: il conto lungo si fa adesso, non quando deve parlare
        while pronte and manca <= 0:
            x = pronte.pop(0)
            if s['lui'] - x['lui'] <= SCORTA and (x.get('finta') or not guai(rio, o, x['dice'], ammesse, s['quaderno'].dette() + m['dette'], x.get('tema'), s['quaderno'].usati(ora)) and x.get('tema') not in s['quaderno'].usati(ora)):
                return _detta(rio, s, o, x, ora)
    if not pronte and ora >= s['riposo']:
        s['vuole'] = o
    return None


def _detta(rio, s, o, x, ora):
    m = _mia(rio, True)
    s['di_fila'] = s['di_fila'] + 1 if s['quando'] == s['lui'] else 1
    s['quando'], _ultima[0], m['ora'] = s['lui'], ora, int(ora)
    m['dette'], q = (m['dette'] + [x['dice']])[-TENUTE:], s['quaderno']
    m['partita'] = q.id
    if not x.get('finta'):
        q.segna(({x['tema']} if x.get('tema') else set()) | spunti.temi_di(piatta(x['dice']), o['tipo'] == 'scontro'), x['dice'], ora, o['x'] if o['tipo'] == 'sua' else None)
    if o['tipo'] == 'silenzio':
        m['giro'], m['zitte'] = m['giro'] + 1, int(ora)
    elif o['tipo'] == 'sua':
        import richiami
        richiami.segna(rio, o['i'])
    elif o['tipo'] == 'letta':
        m['temi'] = (m['temi'] + [o['chiave']])[-60:]
    s['ripresa'], s['tipo'] = None, o['tipo']   # detta, o passata; il tipo per le prove
    if o['tipo'] in ('scontro', 'letta'):
        s[o['tipo']] = None
    return {'dice': x['dice'], 'umore': x['umore'], 'gesto': x['gesto'], 'battuta': None}


# ==================================================================== scrivere, in sottofondo
def vuole(rio):
    """C'e' un'occasione e mancano le parole? Con un posto solo nel modello no: riscriverci sopra farebbe aspettare parecchi secondi la prossima frase di lui."""
    import motore_locale as M
    s = vars(rio.__dict__.get('rio', rio)).get('sua_parola')
    return s['vuole'] if s and M.POSTI > 1 else None


def _temi_liberi(rio, s, ora, gruppo, serio=False):
    return spunti.liberi(gruppo, rio.scheda.testo, s['quaderno'].usati(ora) | s['saltati'], serio)


def _spunti(rio, s, m, serio):
    """Fino a tre temi mai usati: una cosa di se', una domanda a lui (o un posto dove sono passati, o come sta), un'altra cosa di se'. In ogni partita in un ordine diverso; [] = non ne restano."""
    from scena import S
    ora, caso = ORA(), random.Random(s['quaderno'].id)
    stanze = list(dict.fromkeys(x['s'] for x in s['diario'].righe if x['e'] == 'scena' and isinstance(x.get('s'), int) and x['s'] < 1000 and x['s'] != S.SCENA))
    posti = [('stanza:%d' % n, 0, '', 'A place you two have already been through comes back to you (%s): what it did to you, in half a sentence. Only what\'s written above.' % nome, None) for n in stanze for nome in [s['diario'].nome_stanza(n)] if nome]
    gruppi = []
    for g in (spunti.FATTI, spunti.DOMANDE, tuple(posti) + spunti.STATI) if not s['quaderno'].finiti() else ((), (), tuple(posti)):
        g = _temi_liberi(rio, s, ora, g, serio); caso.shuffle(g); gruppi.append(g)
    di_se, chiede, altro = gruppi
    if m['giro'] // 3 % 2:
        chiede, altro = altro, chiede
    r = di_se[:1] + (chiede or altro)[:1] + di_se[1:2]
    return (r + [x for x in di_se[2:] + chiede[1:] + altro if x not in r])[:3]


def _chiede(rio, s, o, m, fondo, temi):
    if o['tipo'] == 'ripresa':
        return ('They\'ve been quiet for %s, and now they\'re back on the radio. Pick up the thread: a light tease because they kept you waiting, or the relief of hearing them again, and in half a sentence where you two left off, meaning the last thing you had done or said. '
                'Only what\'s written above. You don\'t say exactly how much time has passed, and you don\'t talk about days.' % ('quite a while' if o['manca'] < 3 * 3600 else 'ages'))
    if o['tipo'] == 'scontro':
        return 'A fight just ended: %s You\'re still out of breath. Say one thing only, this one: %s. Don\'t describe the monster, don\'t tell the fight over again and don\'t say where you aimed.' % (s['diario'].scontro(o['k']), temi[0][3])
    if o['tipo'] == 'letta':
        c = o['cosa']
        return 'A little while ago you read this: %s. %s. Part of it is about you, or hits close to home: comment only on that, on how it made you feel. Leave everything else written there alone.' % (c['nome'], c['scritto'])
    if o['tipo'] == 'sua':
        import richiami
        return 'It\'s quiet, and something they told you came back to your mind (%s): "%s". You bring it up, naming it: what it makes you think, or a question to find out more. Only what they said, without adding facts.' % (richiami._quando(o['ora']), o['x'].rstrip(' .'))
    return 'It\'s been quiet for a while. Write three sentences, different from one another, to be said at different times, one for each of these ideas, in the same order. Each one is only about its own idea%s:\n' % ('' if any(t[0] == 'compagnia' for t in temi) else ', and none of them says that you feel less alone or that you like hearing them') + '\n'.join('%d. %s' % (i + 1, spunti.testo(temi[i % len(temi)])) for i in range(3))


def _messaggi(rio, s, o, m, righe, ammesse, correzione='', temi=()):
    """Che cosa vede il modello. Le istruzioni sono quelle di Rio fino a LA STANZA, esclusa. Dalla conversazione cade ogni riga che nomina una cosa di qui non ancora guardata: non puo' suggerire quello che non legge."""
    from cervello import Memoria
    umore, fondo = _fondo(rio)
    pulite = lambda x: [y for y in x if not _nominate(y) - ammesse]
    k, r = rio.memoria, ['# WHAT HAS ALREADY HAPPENED (you lived it)'] + ['- ' + x for x in righe or ['What\'s written above.']]
    noi = ['Earlier you two talked about this: ' + ' '.join(pulite(rio.controlli.frasi(k.riassunto)))] if k.riassunto else []
    noi += ['- ' + x for x in pulite(k.di_lui)[-25:]] + ['- about yourself you told them: ' + x for x in pulite(k.di_te)[-12:]]
    if noi:
        r += ['\n# WHAT YOU REMEMBER ABOUT THEM AND THE TWO OF YOU'] + noi
    scambi = [x for x in k.scambi[-6:] if not x['gioco'] and x['op'] and not _nominate(x['op'] + ' . ' + x['rio']) - ammesse]
    if scambi:
        r += ['\n# THE LAST EXCHANGES', Memoria.testo(scambi)]
    if s['quaderno'].dette() or m['dette']:
        r += ['\n# WHAT YOU\'VE ALREADY SAID WHEN SPEAKING FIRST (don\'t repeat it: not the idea, not the opening)'] + ['- ' + x for x in (s['quaderno'].dette() or m['dette'])[-12:]]
    r += ['\n# RIGHT NOW', _chiede(rio, s, o, m, fondo, temi)]
    if fondo.get('testo'):
        r.append('Underneath, right now, this is how you feel: %s. It comes through in your tone, don\'t say it.' % fondo['testo'])
    elif umore == 'tesa':
        r.append('You\'re still shaken: it shows.')
    r.append('Answer with a JSON object: "dico" (only the words that come out of your mouth, in English), "umore", "gesto".' if o['tipo'] != 'silenzio' else 'Answer with a JSON object: "frasi", three entries with "dico" (only the words that come out of your mouth, in English), "umore", "gesto".')
    t = rio.scheda.testo
    return [{'role': 'system', 'content': t[:t.index('# THE ROOM')].rstrip() + '\n\n' + DICE_COSI}, {'role': 'user', 'content': '\n'.join(r) + correzione}]


def _schema(tre):
    from cervello import GESTI, UMORI
    una = {'type': 'object', 'properties': {'dico': {'type': 'string'}, 'umore': {'type': 'string', 'enum': list(UMORI)}, 'gesto': {'type': 'string', 'enum': list(GESTI)}}, 'required': ['dico', 'umore', 'gesto'], 'additionalProperties': False}
    return {'type': 'object', 'properties': {'frasi': {'type': 'array', 'items': una, 'minItems': 3, 'maxItems': 3}}, 'required': ['frasi'], 'additionalProperties': False} if tre else una


def scrivi(rio, lavoro, finta=False):
    """Fa scrivere al modello la frase che manca, nel secondo posto, e poi gli fa rileggere le regole degli ordini: la prossima frase di lui non deve aspettare. Si puo' interrompere in ogni momento. Ritorna che cosa e' successo, per il registro."""
    import json
    import motore_locale as M
    rio = rio.__dict__.get('rio', rio)
    s, m = rio.sua_parola, _mia(rio)
    o, s['vuole'] = s['vuole'], None
    if not o:
        return None
    if finta:   # servizio con --finto: serve al gioco per provare, senza modello
        s['pronte'][o['chiave']] = [{'dice': 'This is a test: I\'m the one speaking first (%s).' % o['tipo'], 'umore': 'sorriso', 'gesto': 'nessuno', 'lui': s['lui'], 'finta': True}]
        return {'tipo': o['tipo'], 'buone': 1, 'scarti': [], 'ms': 0, 'riletta': 0}
    M.lavora_per(lavoro)
    (righe, qui), tre, serio = _passato(rio, s, s['fatti']), o['tipo'] == 'silenzio', _fondo(rio)[1].get('serio')
    ammesse, buone, scarti, ms, correzione = _ammesse(rio, s, o, righe, qui), [], [], 0, ''
    ora = ORA(); usati = s['quaderno'].usati(ora)
    temi = _spunti(rio, s, m, serio) if tre else random.Random('%s%d' % (s['quaderno'].id, len(s['quaderno'].dette()))).sample(_temi_liberi(rio, s, ora, spunti.SCONTRI), 1) if o['tipo'] == 'scontro' else []
    if tre and not temi:
        return None
    prima = rio.capita, rio.nomina_lui
    rio.capita, rio.nomina_lui = None, ''   # i controlli non devono pensare all'ultima frase di lui
    try:
        for giro in range(3):
            opz = dict(rio.campionamento, max_tokens=260 if tre else 110, **M.posto(1))   # il posto 0 e' di Rio che risponde: non si tocca
            if rio.seme is not None:
                opz['seed'] = rio.seme + 7919 * (m['giro'] + len(s['saltati']) + 1) + 101 * len(m['dette']) + giro
            g = M.chiedi(rio.porta, _messaggi(rio, s, o, m, righe, ammesse, correzione, temi), _schema(tre), **opz)
            ms += g['totale']
            try:
                x = json.loads(g['testo'])
                voci = x['frasi'] if tre else [x]
            except (ValueError, KeyError, TypeError):
                voci = []
            male = []
            for i, v in enumerate(voci):
                tema = temi[i % len(temi)][0] if temi else o['chiave'] if o['tipo'] == 'letta' else None
                dice = rio._senza_nome(rio.controlli.accorcia(rio.controlli.pulisci(v['dico']), False), '')
                q = guai(rio, o, dice, ammesse, s['quaderno'].dette() + m['dette'] + [b['dice'] for b in buone], tema, usati | {b['tema'] for b in buone})
                if tema and any(b['tema'] == tema for b in buone):   # meno temi che frasi
                    continue
                if q:
                    male += q; scarti.append('%s: %s' % (q[0][0], dice))
                else:
                    buone.append({'dice': dice, 'umore': 'neutra' if serio and v['umore'] == 'sorriso' else v['umore'], 'gesto': v['gesto'], 'lui': s['lui'], 'tema': tema})
            if buone:
                break
            correzione = '\n(What you were about to say won\'t do. %s)' % ' '.join(dict.fromkeys(t for _, t in male)) if male else '\n(Write it shorter.)'
    finally:
        rio.capita, rio.nomina_lui = prima
    if buone:
        s['pronte'] = {o['chiave']: buone, **({k: v for k, v in s['pronte'].items() if k.startswith('silenzio')} if not tre else {})}   # la scorta per i silenzi resta; il resto e' passato
        s['falliti'] = 0
    else:   # non le e' venuta: si lascia passare un po', e dopo tre volte di fila di piu'
        s['falliti'] += 1; s['saltati'] |= {x[0] for x in temi}; s['riposo'] = ORA() + OGNI * (5 if s['falliti'] > 2 else 1)
        if o['tipo'] == 'sua':
            s['usciti'].add(o['chiave']); s['riposo'] = 0.0
    return {'tipo': o['tipo'], 'buone': len(buone), 'scarti': scarti, 'ms': ms, 'riletta': rio.prepara()}
