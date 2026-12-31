# "Ha detto davvero quell'ordine?" Il riconoscitore cerca la frase dell'elenco piu' vicina a quello che ha sentito; qui si guarda se il testo scritto a orecchio libero e' proprio quella frase.
# Per gli ordini che fanno avanzare (stretto) il verbo deve essere proprio quello dell'elenco: "legge", "guardi", "aprira'", "poi guarda" sono racconti o domande, e li giudica il cervello.
# Lo stesso controllo, riga per riga, e' in ../sorgente/project/shared/src/app/spoken.cpp: se si cambia uno si cambia l'altro (../regola/prove/uguali.py li confronta su tutte le trascrizioni).
import re, unicodedata

# in testa e in coda non cambiano il senso
TESTA = [t.split() for t in ('per favore', 'per piacere', 'per cortesia', 'va bene', 'rio', 'ehi', 'ok', 'okay', 'allora', 'dai', 'forza', 'adesso', 'ora', 'bene', 'senti', 'ascolta', 'intanto', 'beh', 'su', 'vabbe', 'perfetto', 'scusa', 'eh', 'ehm', 'ah', 'oh', 'e', 'poi', 'si')]
CODA = [t.split() for t in ('per favore', 'per piacere', 'per cortesia', 'rio', 'adesso', 'ora', 'subito', 'dai', 'grazie', 'va bene', 'forza', 'su', 'un attimo', 'un momento')]
# l'elenco ha anche nomi da soli ("il giornale", "la cella"): valgono solo se ha detto quello e basta. "E poi la cella." non e' un ordine
NOMI = set('il lo la l i gli le un una quel quella quello questo al all allo alla ai agli alle a in nel nell nello nella nei negli nelle sul sull sullo sulla sui sugli sulle di da con foglio foglietto biglietto appunto appunti cella celle primo secondo terzo quarto ultimo penultimo prima seconda terza quarta ultima tavolo tavolino scrivania scrivanie armadio armadi armadietto armadietti distributore distributori macchinetta macchinette macchina macchine computer pc monitor schermo schermi terminale terminali tastiera tastiere giornale giornali rivista riviste quotidiano quaderno diario taccuino agenda libro libri carta carte fogli documento documenti rapporto relazione resoconto verbale registro bicchiere bicchierino tazza tazzina sedia sedie sportello sportellino sportelli vano buca buco foro fessura apertura bocchetta gettoniera vaschetta resto bibita bibite bevanda bevande lattina lattine succo succhi caffe corridoio porta fuori salvataggio save punto postazione blocco nota promemoria messaggio pezzo vassoio piatto tablet tavoletta tele televisione televisore tv tasti vending'.split())
TESTA_NOMI = [t for t in TESTA if t[0] in ('per', 'va', 'rio', 'ehi', 'ok', 'okay', 'si')]
CODA_NOMI = [t for t in CODA if t[0] in ('per', 'rio', 'grazie')]
LEGA = set('e ma poi allora o dai beh eh cioe quindi tipo su forza ecco'.split())
# parole che fanno di un ordine una domanda, un divieto, un'ipotesi, un racconto. Se non sono anche nella frase dell'elenco, non e' quell'ordine
CAMBIA = set('non no nono se chi che cosa come dove quando quanto quanta quanti quante quale quali qual perche mai sempre gia hai ho ha abbiamo hanno avete sei sono era eri io lui lei noi loro voi forse magari chissa cioe secondo vuoi vuole potresti puoi posso devo dobbiamo invece prima dopo mentre finche senza'.split())
# parole che dicono QUALE cosa: devono essere le stesse
CHIAVE = set('destra destro sinistra sinistro centro centrale mezzo primo prima secondo seconda terzo terza quarto quarta due tre ultimo ultima penultimo sotto dietro dentro sopra'.split())
VAI = set('mai hai ai ahi bai baia by vi va iy be ma v vay veal vado vari'.split())
VAI_CHIARO = set('bai baia by vi iy v vay veal'.split())   # per gli ordini che fanno avanzare: "mai", "hai", "va", "vado" nella cella uno sono altre frasi
VERSO = set('a ai al alla alle agli nel nella verso'.split())
# un verbo detto in un'altra persona o in un altro tempo ("leggo", "leggevi", "letto", "leggeresti") non e' il comando
ALTRO_VERBO = re.compile(r"(?:[aei]v(?:o|i|a|amo|ano|ate)|[aei]r(?:ei|esti|ebbe|emmo|ebbero|emo|ete|anno)|(?:a|e|i)ss(?:i|e|imo|ero)|[aiu]t[oaie]|[^s]o|ndo)$")
# come il riconoscitore scrive davvero certi verbi: elenco CHIUSO, solo parole che non esistono. "legge", "colpisce", "guardi", "controllai" esistono: li' decide il cervello, che puo' chiedere
STORPI = {'quurati': 'curati', 'leggie': 'leggi', 'bai': 'vai', 'vay': 'vai', 'rcontrolla': 'ricontrolla', 'rontrolla': 'ricontrolla', 'rcontrollare': 'ricontrollare', 'apiamo': 'apriamo', 'perquisis': 'perquisisci'}
PICI = {'pici': 'pc', 'picci': 'pc', 'pci': 'pc'}   # "PC" si dice cosi'
ARTICOLI = set('il lo la l i gli le un uno una quel quella quello quell quei quegli quelle'.split())
# davanti a "guarda", "torna", "apri'" fanno un racconto: "e poi guarda la televisione", "si guarda", "poi apri' l'armadietto"
RACCONTA = {'e', 'poi', 'si'}
CODA_NO = {'e', 'eh', 'o', 'te'}
VIA_DA = set('da dal dallo dalla dai dagli dalle dall'.split())
VERSO_A = set('a al allo alla ai agli alle all verso'.split())
TOGLIERSI = ('spost', 'allontan', 'togli', 'lev', 'muov')
# parole che in questa stanza distinguono una cosa dall'altra (gioco.json, "distinte": [["uno","1","primo"],["due","2"],["a"],["b"]]): quelle della stessa lista valgono uguale, quelle di liste diverse no. Le cambia innocui.scegli()
DISTINTE = []
POSTI = (('tavol', 1), ('scrivani', 2), ('armadi', 3), ('distribut', 4), ('macchinett', 4), ('vending', 4), ('cell', 5), ('corridoi', 6), ('port', 6))


def piana(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', t).split())


def distanza(a, b):
    r = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q, r[0] = r[0], i
        for j, y in enumerate(b, 1):
            q, r[j] = r[j], min(r[j] + 1, r[j - 1] + 1, q + (x != y))
    return r[-1]


def _stacca(w, f):
    """"saracinescatre": il riconoscitore a volte attacca il numero. Si stacca solo se le due parole sono in fila nella frase dell'elenco."""
    r, numeri = [], {x for l in DISTINTE if any(y.isdigit() for y in l) for x in l}
    for x in w:
        k = next((i for i in range(len(f) - 1) if len(f[i]) >= 5 and f[i + 1] in numeri and x == f[i] + f[i + 1]), None)
        r += [x] if k is None else f[k:k + 2]
    return r


def _sbuccia(w, f):
    """Toglie le parole di contorno, ma non quelle con cui comincia o finisce la frase dell'elenco. Ritorna (parole rimaste, la parola tolta subito prima)."""
    cambiato, prima = True, ''
    while cambiato:
        cambiato = False
        for t in TESTA_NOMI if f and f[0] in NOMI else TESTA:
            if w[:len(t)] == t and len(w) > len(t) and f[:len(t)] != t:
                prima = w[len(t) - 1]; w = w[len(t):]; cambiato = True
        for t in CODA_NOMI if f and f[0] in NOMI else CODA:
            if w[-len(t):] == t and len(w) > len(t) and f[-len(t):] != t:
                w = w[:-len(t)]; cambiato = True
    return w, prima


def _accento(testo, parola):
    """Nel testo grezzo la parola finisce con l'accento? ("apri'" non e' "apri", "si'" non e' "si")"""
    t = testo.lower()
    return bool(parola) and any(parola[:-1] + x in t for x in {'a': 'àá', 'e': 'èé', 'i': 'ìí', 'o': 'òó', 'u': 'ùú'}.get(parola[-1], ''))


def _verbo(x, v):
    """x e' proprio il verbo v, a parte un errore d'orecchio che non ne cambia la persona o il tempo?"""
    if x == v or STORPI.get(x) == v or x == v + v[-1]:   # "aprii". Non "entr", "apr": poteva essere "entri", "apre"
        return True
    if v[-2:] == 're':   # "aprre il primo armadietto" era "apre", non "aprire"
        return False
    return len(v) >= 5 and x[-2:] == v[-2:] and distanza(x, v) <= (1 if len(v) < 9 else 2)


def _posti(w):
    return {n for x in w for r, n in POSTI if x.startswith(r)}


def _altrove(w, f):
    """Ha detto un altro posto, o "alle scrivanie" invece di "dalla scrivania"?"""
    a, b = _posti(w), _posti(f)
    if a and b and not a & b:
        return True
    va_w, va_f, via_w, via_f = (any(x in s for x in q) for s in (VERSO_A, VIA_DA) for q in (w, f))
    return via_f and va_w and not via_w or f[0].startswith(TOGLIERSI) and va_f and via_w and not va_w


def _altra(w, f):
    """Ha detto "saracinesca uno" e l'elenco "saracinesca sette"? Sono diversi se ognuna ha una parola che distingue e che l'altra non ha; se manca a una delle due non si puo' dire (uguale a spoken.cpp)."""
    a, b = ({i for i, l in enumerate(DISTINTE) for x in q if x in l} for q in (w, f))
    return bool(a - b and b - a)


def _senza_numero(w, f):
    """Ha detto "la camera" e l'elenco "la camera uno"? Nell'elenco c'e' un numero e lui non ne ha detto nessuno, nemmeno storpiato."""
    numeri = [l for l in DISTINTE if any(x.isdigit() for x in l)]
    y = [x for x in f if any(x in l for l in numeri)]
    return bool(y) and not any(x in l for x in w for l in numeri) and not any(distanza(x, k) <= (1 if len(k) < 5 else 2) for x in w if x not in ARTICOLI and x not in f and len(x) > 1 for k in y)   # "cerca" e' gia' nella frase: non e' un "terza" storpiato


def senza_numero(testo, frase):
    """Come sopra, sulle frasi intere. NON sta in perche_no(): il gioco (spoken.cpp) oggi la prende per buona, e i due devono restare uguali. La riga per tutti e due e' in ../../piano/consegne/RIT1.md."""
    f = piana(frase).split()
    return _senza_numero(_sbuccia(_stacca(piana(testo).split(), f), f)[0], f)


def _nome(w, f):
    """Un nome da solo ("il giornale", "nella cella") vale solo se ha detto proprio quello, articolo compreso."""
    return ''.join(w) == ''.join(f) or len(w) == len(f) and all(x == y or len(y) >= 6 and x[0] == y[0] and distanza(x, y) <= 1 for x, y in zip(w, f))


def perche_no(testo, frase, stretto=True):
    """Vuoto = il testo e' proprio quella frase dell'elenco, a parte gli errori d'orecchio; altrimenti il motivo.
       stretto=False (ordini innocui): basta che non sia una domanda, un divieto, un racconto, un altro posto."""
    f = piana(frase).split()
    w, prima = _sbuccia(_stacca([PICI.get(x, x) for x in piana(testo).split()], f), f)
    if '?' in testo:
        return 'domanda'
    if not w or not f:
        return 'vuota'
    if f[0] == 'vai' and len(w) > 1 and w[0] in (VAI_CHIARO if stretto else VAI) and w[1] in VERSO:   # "Mai alla scrivania": il riconoscitore storpia spesso "vai"
        w = ['vai'] + w[1:]
    for x in w:
        if (x in CAMBIA or f[0] in NOMI and x in LEGA) and x not in f:
            return 'parola: ' + x
    if w[0] != f[0] and w[0] not in STORPI and ALTRO_VERBO.search(w[0]) and not ALTRO_VERBO.search(f[0]) and w[0][:3] == f[0][:3]:
        return 'verbo: ' + w[0]
    if _altrove(w, f):
        return 'posto'
    if _altra(w, f):
        return 'distinta'
    if _senza_numero(w, f):
        return 'quale'
    if not stretto:
        return ''
    for x in w:
        if x in CHIAVE and x not in f:
            return 'parola: ' + x
    for x in f:
        if x in CHIAVE and x not in w and min(distanza(x, y) for y in w) > 2:
            return 'manca: ' + x
    if f[0] in NOMI:
        return '' if _nome(w, f) else 'nome'
    if prima in RACCONTA and not (prima == 'si' and _accento(testo, 'si')) and (w[0] != f[0] or f[0][-1] == 'a' or f[0][-2:] == 're' or _accento(testo, f[0])):
        return 'racconto: ' + prima
    if not _verbo(w[0], f[0]):
        if len(w) < 2 or len(w[0]) > 2 or not _verbo(w[0] + w[1], f[0]):   # "ri controlla"
            return 'inizio: ' + w[0]
        w = [f[0]] + w[2:]
    if len(f) == 1:   # una parola sola: quella e basta
        return '' if len(w) == 1 and (w[0] == f[0] or STORPI.get(w[0]) == f[0] or w[0] == f[0] + f[0][-1]) else 'diversa'
    if w[-1] in CODA_NO and f[-1] != w[-1] or 'tu' in w and 'tu' not in f:   # "leggi il giornale, eh?", "leggi tu il giornale"
        return 'coda: ' + w[-1]
    a, b = ''.join(w[1:]), ''.join(f[1:])
    if w[1:] == ['pc'] == f[2:]:   # "accendi PC"
        return ''
    if len(w) < len(f) and f[1] in ARTICOLI and w[1:] == f[2:]:   # "bevi caffe'", "leggi riviste": senza l'articolo e' una domanda sui suoi gusti
        return 'articolo'
    d = distanza(a, b)
    return '' if d <= (1 if f[0][-2:] == 're' else min(5, max(1, len(b) // 4))) else 'diversa: %d su %d' % (d, len(b))


def detto(testo, frase, stretto=True):
    return not perche_no(testo, frase, stretto)
