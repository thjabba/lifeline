# INGLESE. "Ha detto davvero quell'ordine?" Come cervello/detto.py (stesse funzioni, stessi argomenti), con le regole dell'inglese: l'imperativo e' uguale al presente, quindi conta che cosa c'e' DAVANTI al verbo.
# "read the magazine" e' l'ordine; "you read", "I read", "she reads", "to read", "do you read", "never read", "Gino read", "just read" no: li giudica il cervello.
# Lo stesso controllo, riga per riga, e' in ../cpp/spoken_en.cpp: se si cambia uno si cambia l'altro.
import functools, re, unicodedata

# ------------------------------------------------------------------ le contrazioni: si sciolgono PRIMA di ogni controllo
INTERE = {"can't": 'can not', 'cannot': 'can not', "won't": 'will not', "shan't": 'shall not', "ain't": 'is not', "let's": 'let us', 'gonna': 'going to', 'wanna': 'want to', 'gotta': 'got to', 'gimme': 'give me', 'lemme': 'let me',
          'kinda': 'kind of', 'sorta': 'sort of', 'outta': 'out of', 'lotta': 'lot of', 'hafta': 'have to', 'oughta': 'ought to', 'dunno': 'do not know', 'whatcha': 'what are you', "c'mon": 'come on', "y'all": 'you all', "ma'am": 'maam', "o'clock": 'oclock',
          'coulda': 'could have', 'woulda': 'would have', 'shoulda': 'should have', 'cuz': 'because', "'cause": 'because', "'em": 'them', "'bout": 'about', "'til": 'until',
          'dont': 'do not', 'cant': 'can not', 'wont': 'will not', 'didnt': 'did not', 'doesnt': 'does not', 'isnt': 'is not', 'arent': 'are not', 'wasnt': 'was not', 'werent': 'were not', 'havent': 'have not', 'hasnt': 'has not', 'hadnt': 'had not',
          'couldnt': 'could not', 'wouldnt': 'would not', 'shouldnt': 'should not', 'im': 'i am', 'ive': 'i have', 'youre': 'you are', 'youve': 'you have', 'theyre': 'they are', 'thats': 'that is', 'whats': 'what is', 'wheres': 'where is', 'whos': 'who is',
          'hows': 'how is', 'theres': 'there is', 'heres': 'here is', 'lets': 'let us',
          'doin': 'doing', 'goin': 'going', 'lookin': 'looking', 'talkin': 'talking', 'nothin': 'nothing', 'somethin': 'something', 'kiddin': 'kidding', 'feelin': 'feeling', 'thinkin': 'thinking', 'tryin': 'trying', 'comin': 'coming', 'workin': 'working',
          'gettin': 'getting', 'runnin': 'running', 'hidin': 'hiding', 'waitin': 'waiting', 'sayin': 'saying', 'makin': 'making', 'takin': 'taking'}
E_IS = set('what that this it where who how there here he she when why everything something nothing everybody somebody nobody everyone someone'.split())   # dopo questi "'s" e' "is"; dopo gli altri e' il possessivo ("Gino's" -> "Gino s")
CODINE = (("n't", ' not'), ("'m", ' am'), ("'re", ' are'), ("'ll", ' will'), ("'ve", ' have'))
PAROLA = re.compile(r"'?[A-Za-z]+(?:'[A-Za-z]+)*")
DOPO = re.compile(r" *([A-Za-z]*)")


def contrazioni(testo):
    """"Don't, I'm busy" -> "Do not, I am busy". Punteggiatura, "?" e maiuscole restano; chi normalizza la chiama per prima."""
    testo = re.sub('[\u2018\u2019\u02bc`\u00b4]', "'", testo)

    def sciogli(m):
        x = m.group(0); b = x.lower()
        if b not in INTERE and b[0] == "'":   # una virgoletta aperta
            return "'" + PAROLA.sub(sciogli_nudo(m), x[1:])
        return una(x, b, m.end())

    def sciogli_nudo(m):
        return lambda k: una(k.group(0), k.group(0).lower(), m.end())

    def una(x, b, fine):
        if b in INTERE:
            y = INTERE[b]; return y[0].upper() + y[1:] if x[0].isupper() or b in ('im', 'ive') else y
        for c, y in CODINE:
            if b.endswith(c) and len(b) > len(c):
                return x[:-len(c)] + y
        dopo = DOPO.match(testo, fine).group(1).lower()
        if b.endswith("'d") and len(b) > 2:
            return x[:-2] + (' had' if dopo == 'better' else ' would')
        if b.endswith("'s") and len(b) > 2:
            return x[:-2] + (' s' if b[:-2] not in E_IS else ' has' if dopo in ('got', 'been') else ' is')
        return x
    return PAROLA.sub(sciogli, testo)


# ------------------------------------------------------------------ gli elenchi
_f = lambda *l: [t.split() for t in l]
# in testa e in coda non cambiano il senso
TESTA = _f('please', 'rio', 'hey', 'ok', 'okay', 'all right', 'alright', 'come on', 'now', 'well', 'so', 'then', 'and', 'listen', 'good', 'great', 'perfect', 'fine', 'sorry', 'excuse me', 'oh', 'ah', 'uh', 'um', 'er', 'eh', 'hm', 'hmm', 'yeah', 'yes', 'yep', 'just', 'quick',
           'quickly', 'for now', 'meanwhile', 'go ahead and', 'go ahead', 'go and', 'let us')
CODA = _f('please', 'rio', 'right now', 'right away', 'now', 'then', 'thanks', 'thank you', 'ok', 'okay', 'all right', 'alright', 'come on', 'quick', 'quickly', 'real quick', 'for me', 'for a second', 'for a sec', 'for a moment', 'for a minute', 'a second', 'a sec', 'a moment', 'a minute')
# l'elenco ha anche nomi da soli ("the magazine", "the cell"): valgono solo se ha detto quello e basta. "And then the cell." non e' un ordine
# verbi con cui comincia un ordine: scena.py aggiunge a NOMI le prime parole dei posti detti senza verbo, e "head to the desk" ci metterebbe "head"
VERBI = set('go head walk run get move hurry rush dash sprint return advance proceed approach step come take check look search examine inspect investigate observe see watch peek use open close shut read shoot fire blast push pull shift slide turn switch press operate activate pick grab fetch break smash destroy bash hide sit stand '
            'stop wait leave exit enter climb jump dodge drink eat heal recover save talk speak ask tell give put drop throw clean wash wipe flush touch knock kick reload start continue have make let try keep stay hold help follow'.split())


class _Nomi(set):
    def update(self, *altri):
        for x in altri:
            super().update(set(x) - VERBI)


NOMI = set('the a an that this those these at in inside on under behind of with to toward towards from into my your his her magazine magazines newspaper newspapers paper papers page pages book books notebook diary journal note notes memo message card cards report document documents file files sheet record '
           'cup glass mug computer computers pc monitor monitors screen screens terminal terminals keyboard keyboards locker lockers cabinet cabinets closet closets drawer drawers desk desks table tables chair chairs shelf shelves bookshelf machine machines vending dispenser dispensers slot hole gap opening '
           'compartment tray can cans soda juice juices coffee drinks door doors hallway corridor hall outside cell cells holding save saving savepoint point spot station tv television tablet button buttons panel panels control controls box boxes case bed beds picture pictures poster painting plate piece '
           'one two three four five six seven eight nine ten first second third fourth fifth last left right middle center centre bottom top red blue green white black yellow number guest security equipment emergency sofa couch wall floor window mirror toilet stall stalls sink bathroom bedroom candy shutter hatch camera storage elevator elevators section vip experiment inner tongue mouth body stomach chest eye '
           'tail hind horn receiving area living shower suite seat launcher room corpse kitchen infirmary galley cargo gate doorway sheet sheets dresser vines branches root leaf ladies men'.split())
NOMI = _Nomi(NOMI)
TESTA_NOMI = [t for t in TESTA if t[0] in ('please', 'rio', 'hey', 'ok', 'okay', 'alright', 'yes', 'yeah') or t == ['all', 'right']]
CODA_NOMI = [t for t in CODA if t[0] in ('please', 'rio', 'thanks', 'thank')]
LEGA = set('and but then so or oh well like just also plus maybe'.split())
# parole che fanno di un ordine una domanda, un divieto, un'ipotesi, un racconto. Se non sono anche nella frase dell'elenco, non e' quell'ordine
CAMBIA = set('no not nope never none who what which where when why how whose if whether maybe perhaps possibly i he she we they you do does did done have has had having is are was were be been being am can could would will shall should may might must ought want wants wanted need needs needed going '
             'already ever always still yet before after while until unless because since though although instead except without than or but think thinks thought say says said tell tells told wonder guess suppose supposed bet hope wish heard someone somebody anyone anybody everyone everybody nobody people hell'.split())
# parole che dicono QUALE cosa: devono essere le stesse
CHIAVE = set('right left center centre middle first second third fourth fifth two three four five six seven eight nine ten last top bottom front under underneath behind inside other another next red blue green white black yellow orange purple pink gray grey brown'.split())
VAI = {'goat'}
VAI_CHIARO = {'goat'}
VERSO = set('to toward towards into in'.split())
# un verbo in un'altra persona o in un altro tempo ("reads", "opened", "taking") non e' il comando
ALTRO_VERBO = re.compile(r"(?:ing|ed|[^s]s)$")
PASSATI = {'took': 'take', 'taken': 'take', 'went': 'go', 'gone': 'go', 'ran': 'run', 'broke': 'break', 'broken': 'break', 'shot': 'shoot', 'hid': 'hide', 'hidden': 'hide', 'sat': 'sit', 'got': 'get', 'gotten': 'get', 'drank': 'drink', 'drunk': 'drink', 'ate': 'eat', 'eaten': 'eat', 'stood': 'stand', 'came': 'come',
           'spoke': 'speak', 'spoken': 'speak', 'gave': 'give', 'given': 'give', 'threw': 'throw', 'thrown': 'throw', 'spun': 'spin', 'found': 'find', 'told': 'tell', 'said': 'say', 'saw': 'see', 'seen': 'see', 'woke': 'wake', 'slept': 'sleep', 'chose': 'choose', 'kept': 'keep', 'made': 'make', 'left': 'leave'}
PASSATO_UGUALE = {'read', 'hit', 'cut', 'shut', 'put', 'set', 'let'}   # "just read the magazine", "then shut the door": forse racconta
RACCONTA = {'just', 'then', 'and', 'so'}
# come il riconoscitore puo' scrivere certi verbi: elenco CHIUSO. "red", "opens", "shut" per "shoot" no: sono altre frasi
STORPI = {'reed': 'read', 'reid': 'read', 'chek': 'check', 'czech': 'check', 'cheque': 'check', 'clothes': 'close', 'goat': 'go', 'opin': 'open', 'serch': 'search'}
PICI = {'0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '10': 'ten', '1st': 'first', '2nd': 'second', '3rd': 'third', '4th': 'fourth'}
UNISCI = {('p', 'c'): ('pc',), ('t', 'v'): ('tv',), ('goto',): ('go', 'to'), ('pickup',): ('pick', 'up')}
OMOFONI = {'to': 'two', 'for': 'four', 'won': 'one', 'ate': 'eight'}   # "shutter to": solo in fondo e solo se nell'elenco li' c'e' il numero. "too" solo per andarci ("go to guest room too"): "look at the camera too" vuol dire "anche"
ANDARE_LI = {'go', 'walk', 'run', 'head', 'dash', 'return'}
ARTICOLI = set('the a an that this those these my your his her some'.split())
# modi piu' lunghi di dire lo stesso verbo
SOSTITUISCI = tuple((a.split(), b.split()) for a, b in (('take a look inside', 'look inside'), ('have a look inside', 'look inside'), ('take a look in', 'look in'), ('have a look in', 'look in'), ('take a look under', 'look under'), ('take a look behind', 'look behind'), ('take a look around', 'look around'), ('have a look around', 'look around'),
                    ('take a look at', 'look at'), ('have a look at', 'look at'), ('get a look at', 'look at'), ('lock at', 'look at'), ('luck at', 'look at'), ('check out', 'check'), ('open up', 'open'), ('search through', 'search'), ('look inside', 'look in'), ('look into', 'look in'),
                    ('go over to', 'go to'), ('go up to', 'go to'), ('walk over to', 'walk to'), ('walk up to', 'walk to'), ('run over to', 'run to'), ('go on back', 'go back'), ('go on', 'go')))
PARTICELLE = set('on off up down out over away back around through'.split())   # "turn on" e "turn off", "pick up" e "put down"
STACCABILI = set('on off up down out over away back'.split())   # "turn the TV on" = "turn on the TV"
CONTRARI = (('on', 'off'), ('up', 'down'), ('in', 'out'), ('inside', 'outside'), ('left', 'right'), ('front', 'back'), ('forward', 'back'), ('forward', 'backward'), ('forward', 'backwards'), ('top', 'bottom'), ('open', 'close'), ('open', 'shut'), ('men', 'ladies'), ('men', 'women'), ('upper', 'lower'), ('possible', 'impossible'))
CODA_NO = set('huh eh right and either'.split())
VIA_DA = {'from', 'off', 'away'}
VERSO_A = {'to', 'toward', 'towards', 'into'}
TOGLIERSI = ('move', 'step', 'get', 'back', 'walk', 'go', 'run')
ABITUDINE = {'drink', 'eat', 'read', 'watch', 'play', 'smoke', 'use'}   # "drink coffee", "read magazines", "watch TV" senza articolo: forse chiede i suoi gusti
SENZA_ARTICOLO = set('coffee juice water tea beer soda milk wine food candy tv television music'.split())
DETTI = {tuple(t.split()) for t in ('go to bed', 'break a leg', 'take a hike', 'take a seat', 'hit the road', 'hit the sack', 'take it easy', 'take a break', 'take care', 'open your eyes', 'open your heart', 'open your mind', 'move your body', 'check your head', 'use your head', 'close your eyes', 'shut your mouth', 'read my mind', 'read my lips')}   # modi di dire
LETTERE = set('a b c d e f'.split())
NUMERI = set('one two three four five six seven eight nine ten'.split())
FUNZIONE = set('to too on of or no in at for so do go from out is it by and then them they there these those here her him me not off up one'.split())
# parole che in questa stanza distinguono una cosa dall'altra (gioco.json, "distinte": [["one","1","first"],["two","2"],["a"],["b"]]): quelle della stessa lista valgono uguale, quelle di liste diverse no. Le cambia innocui.scegli()
DISTINTE = []
POSTI = {x: n for n, l in enumerate(('table tables', 'desk desks', 'locker lockers cabinet cabinets closet closets', 'dispenser dispensers vending machine machines', 'cell cells', 'corridor hall hallway door doors', 'sofa couch', 'bed beds', 'shelf shelves bookshelf', 'chair chairs stool', 'window windows'), 1) for x in l.split()}


@functools.lru_cache(50000)
def piana(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', contrazioni(t).lower()) if unicodedata.category(c) != 'Mn')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', t).split())


def distanza(a, b):
    r = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q, r[0] = r[0], i
        for j, y in enumerate(b, 1):
            q, r[j] = r[j], min(r[j] + 1, r[j - 1] + 1, q + (x != y))
    return r[-1]


def _numeri():
    return {x for l in DISTINTE if any(y.isdigit() for y in l) for x in l}


def _parole(t):
    """Le parole, con le cifre scritte in lettere e "P C" = "pc" """
    return list(_parole_di(t))


@functools.lru_cache(50000)
def _parole_di(t):
    r = []
    for x in piana(t).split():
        x = PICI.get(x, x)
        if r and (r[-1], x) in UNISCI:
            r[-1:] = UNISCI[r[-1], x]
        else:
            r += UNISCI.get((x,), (x,))
    return r


def _stacca(w, f):
    """"shutterthree": a volte il numero e' attaccato. "shutter to": "two" in fondo. Solo se le due parole sono in fila nella frase dell'elenco."""
    r, numeri = [], _numeri()
    for x in w:
        k = next((i for i in range(len(f) - 1) if len(f[i]) >= 4 and f[i + 1] in numeri and x == f[i] + f[i + 1]), None)
        r += [x] if k is None else f[k:k + 2]
    if len(r) > 1 and len(f) > 1 and r[-2] == f[-2] and (OMOFONI.get(r[-1]) == f[-1] or r[-1] == 'too' and f[-1] == 'two' and (f[0] in ANDARE_LI or f[0] in NOMI)):
        r[-1] = f[-1]
    return r


def _sbuccia(w, f):
    """Toglie le parole di contorno, ma non quelle con cui comincia o finisce la frase dell'elenco. Ritorna (parole rimaste, la parola tolta subito prima)."""
    cambiato, prima = True, ''
    while cambiato:
        cambiato = False
        for t in TESTA_NOMI if f and f[0] in NOMI else TESTA:
            if w[:len(t)] == t and len(w) > len(t) and f[:len(t)] != t:
                prima = t[0] if len(t) == 1 else ''; w = w[len(t):]; cambiato = True
        for t in CODA_NOMI if f and f[0] in NOMI else CODA:
            if w[-len(t):] == t and len(w) > len(t) and f[-len(t):] != t:
                w = w[:-len(t)]; cambiato = True
    if len(w) > 1 and w[0] == 'go' and f and f[0] != 'go' and f[0] not in NOMI and w[1] == f[0]:   # "go check the table"
        w = w[1:]
    return w, prima


def _stessa_forma(w, f):
    """Riporta "take a look at", "check out", "turn the TV on" alla forma della frase dell'elenco"""
    for a, b in SOSTITUISCI:
        if w[:len(a)] == a and f[:len(a)] != a:
            w = b + w[len(a):]
        elif f[:len(a)] == a and w[:len(a)] != a and w[:len(b)] == b:
            f = b + f[len(a):]
    if len(w) > 2 and len(f) > 2:
        if w[-1] in STACCABILI and f[1] == w[-1] and f[-1] != w[-1]:
            w = [w[0], w[-1]] + w[1:-1]
        elif f[-1] in STACCABILI and w[1] == f[-1] and w[-1] != f[-1]:
            w = [w[0]] + w[2:] + [w[1]]
    return w, f


def _accento(testo, parola):
    """In inglese non serve: resta perche' la forma e' quella italiana"""
    return False


def _altra_forma(x, v):
    """x e' il verbo v in un'altra persona o in un altro tempo? ("opens", "opened", "taking", "took")"""
    if x == v or len(v) < 2:
        return False
    e = v[:-1] if v[-1] in 'ey' else v
    return PASSATI.get(x) == v or x in (v + 's', v + 'es', v + 'ed', v + 'd', v + 'ing', v + v[-1] + 'ed', v + v[-1] + 'ing') or e != v and x in (e + 'ing', e + 'ies', e + 'ied')


def _verbo(x, v):
    """x e' proprio il verbo v, a parte un errore d'orecchio che non ne cambia la persona o il tempo?"""
    if x == v or STORPI.get(x) == v:
        return True
    return len(v) >= 6 and not _altra_forma(x, v) and x[0] == v[0] and x[-2:] == v[-2:] and distanza(x, v) <= 1


def _posti(w):
    return {POSTI[x] for x in w if x in POSTI}


def _altrove(w, f):
    """Ha detto un altro posto, o "to the desks" invece di "from the desk"?"""
    a, b = _posti(w), _posti(f)
    if a and b and not a & b:
        return True
    va_w, va_f, via_w, via_f = (any(x in s for x in q) for s in (VERSO_A, VIA_DA) for q in (w, f))
    return via_f and va_w and not via_w or f[0] in TOGLIERSI and va_f and via_w and not va_w


def _altra(w, f):
    """Ha detto "shutter one" e l'elenco "shutter seven"? Sono diversi se ognuna ha una parola che distingue e che l'altra non ha; se manca a una delle due non si puo' dire (uguale a spoken_en.cpp)."""
    a, b = ({i for i, l in enumerate(DISTINTE) for x in q if x in l} for q in (w, f))
    return bool(a - b and b - a)


def _contrario(w, f):
    """"turn off" per "turn on", "left" per "right": l'opposto di quello che c'e' nell'elenco"""
    return any(x in w and x not in f and y in f and y not in w for a, b in CONTRARI for x, y in ((a, b), (b, a)))


def _lettere(w):
    """"area b", "c one": le lettere che sono un nome. "a" lo e' solo in fondo o davanti a un numero, se no e' l'articolo"""
    return {x for i, x in enumerate(w) if x in LETTERE and (x != 'a' or i and i == len(w) - 1 or i + 1 < len(w) and w[i + 1] in NUMERI)}


def _vicine(a, b):
    """Le parole dopo il verbo (senza articoli): le stesse, a parte un errore d'orecchio. Parola per parola se sono tante uguali ("tea cup" non e' "tea mug"), se no tutte attaccate ("news paper"). Ritorna '' o il motivo."""
    x, y = ''.join(a), ''.join(b)
    if x == y or x == y + 's' or y == x + 's':
        return ''
    if len(a) == len(b) and all(p == q or p == q + 's' or q == p + 's' or distanza(p, q) <= (0 if len(q) < 5 else 1 if len(q) < 9 else 2) for p, q in zip(a, b)):
        return ''
    d = distanza(x, y)
    return '' if len(a) != len(b) and d <= (0 if len(y) < 5 else 1 if len(y) < 9 else 2) else 'diversa: %d su %d' % (d, len(y))


def _senza_numero(w, f):
    """Ha detto "the guest room" e l'elenco "guest room one"? Nell'elenco c'e' un numero e lui non ne ha detto nessuno, nemmeno storpiato."""
    numeri = [l for l in DISTINTE if any(x.isdigit() for x in l)]
    y = [x for x in f if any(x in l for l in numeri)]
    return bool(y) and not any(x in l for x in w for l in numeri) and not any(distanza(x, k) <= (1 if len(k) < 5 else 2) for x in w if x not in ARTICOLI and x not in FUNZIONE and x not in f and len(x) > 1 for k in y)


def senza_numero(testo, frase):
    """Come sopra, sulle frasi intere."""
    f = _parole(frase)
    return _senza_numero(_sbuccia(_stacca(_parole(testo), f), f)[0], f)


def _nome(w, f):
    """Un nome da solo ("the magazine", "in the cell") vale solo se ha detto proprio quello; "the" puo' mancare, perche' il riconoscitore lo perde."""
    w, f = (x[1:] if x[0] == 'the' and len(x) > 1 else x for x in (w, f))
    return ''.join(w) == ''.join(f) or len(w) == len(f) and all(x == y or len(y) >= 6 and x[0] == y[0] and distanza(x, y) <= 1 for x, y in zip(w, f))


def perche_no(testo, frase, stretto=True):
    """Vuoto = il testo e' proprio quella frase dell'elenco, a parte gli errori d'orecchio; altrimenti il motivo.
       stretto=False (ordini innocui): basta che non sia una domanda, un divieto, un racconto, un altro posto."""
    f = _parole(frase)
    w = _stacca(_parole(testo), f)
    if '?' in testo:
        return 'domanda'
    if not w or not f:
        return 'vuota'
    w, prima = _sbuccia(w, f)
    if tuple(w) in DETTI and w != f:
        return 'detto'
    w, f = _stessa_forma(w, f)
    if f[0] == 'go' and len(w) > 1 and w[0] in (VAI_CHIARO if stretto else VAI) and w[1] in VERSO:
        w = ['go'] + w[1:]
    nome = f[0] in NOMI
    for x in w:
        if (x in CAMBIA or nome and x in LEGA) and x not in f:
            return 'parola: ' + x
    if not nome and w[0] != f[0]:   # chi c'e' davanti al verbo? "Gino opens", "to open", "stop reading"
        if _altra_forma(w[0], f[0]):
            return 'verbo: ' + w[0]
        if any(x == f[0] or _altra_forma(x, f[0]) and x != 'left' for x in w[1:]) and not (len(w[0]) <= 2 and w[0] + w[1] == f[0]):
            return 'racconto: ' + w[0]
    if prima in RACCONTA and f[0] in PASSATO_UGUALE and w[0] == f[0]:   # "just read the magazine": l'ha appena letto lui?
        return 'racconto: ' + prima
    if _altrove(w, f):
        return 'posto'
    if _altra(w, f):
        return 'distinta'
    if _contrario(w, f):
        return 'contrario'
    if _lettere(w) != _lettere(f):
        return 'lettera'
    if _senza_numero(w, f):
        return 'quale'
    if not stretto:
        return ''
    for x in w:
        if x in CHIAVE and x not in f:
            return 'parola: ' + x
    for x in f:
        if x in CHIAVE and x not in w and not any(y not in f and distanza(x, y) <= (1 if len(x) < 5 else 2) for y in w):
            return 'manca: ' + x
    if nome:
        return '' if _nome(w, f) else 'nome'
    if not _verbo(w[0], f[0]):
        if len(w) < 2 or len(w[0]) > 2 or w[0] + w[1] != f[0]:   # "re load"
            return 'inizio: ' + w[0]
        w = [f[0]] + w[2:]
    if len(f) == 1:   # una parola sola: quella e basta
        return '' if len(w) == 1 else 'diversa'
    if w[-1] in CODA_NO and f[-1] != w[-1]:   # "read the magazine, huh"
        return 'coda: ' + w[-1]
    if {x for x in w if x in PARTICELLE} != {x for x in f if x in PARTICELLE}:
        return 'particella'
    if len(w) > 1 and w[1] != f[1] and (w[1] in ('to', 'like', 'enough', 'about') or f[0] == 'look' and w[1] in ('at', 'in', 'for', 'under', 'behind', 'on')):   # "close to the door", "look like", "read about", "look for"
        return 'particella: ' + w[1]
    if f[0] == 'get' and ('to' in w) != ('to' in f):   # "get to the panel", "get the panel"
        return 'particella: to'
    if len(w) > 2 and w[-1] == 'one' and 'one' not in f and w[-2] in f and w[-2] not in ARTICOLI:   # "take rack one"
        return 'parola: one'
    a, b = [x for x in w[1:] if x not in ARTICOLI], [x for x in f[1:] if x not in ARTICOLI]
    if not b or not a:
        return '' if w == f else 'diversa'
    if (a == b or a == b[:-1] + [b[-1] + 's']) and len(w) < len(f) and f[1] in ARTICOLI and f[0] in ABITUDINE and (w[-1] in SENZA_ARTICOLO or w[-1][-1] == 's' and w[-1][-2:] != 'ss'):   # "drink coffee", "read magazines": forse una domanda sui suoi gusti
        return 'articolo'
    return _vicine(a, b)


def detto(testo, frase, stretto=True):
    return not perche_no(testo, frase, stretto)
