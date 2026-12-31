# GENERATO da strumenti/lingua.py: si cambia cervello/percezione.py o lingue/en/
# La percezione dello spazio: che cosa si vede intorno a Rio, dove sta rispetto a lei, che cosa risponde se le si chiede di usarla. Interagibili e sfondo stanno nello stesso elenco: lei non sa quali contano.
#   ../stanze/NNN/spazio.json   le cose della stanza. Se manca, qui non cambia niente: Rio fa come sempre
#   cose_comuni.tsv, generi.json   il dizionario delle cose e i motivi per cui una cosa non si fa (PS5: basi/percezione)
# Prima la classe Spazio, che non sa niente del cervello; in fondo i punti d'aggancio (LEGGIMI.md). Non fa mai partire niente: puo' solo dire "questa frase non e' un ordine".
# Coordinate del gioco: 10 unita' = 1 metro, y in alto. Avanti = (sen r, cos r); la destra di Rio = (-cos r, sen r). Prova: ../prove/occhi.py
import difflib, json, math, os, re, unicodedata, zlib
import scena
from scena import S
from detto import contrazioni
PLURALI = {'shelves': 'shelf', 'leaves': 'leaf', 'knives': 'knife', 'loaves': 'loaf', 'men': 'man', 'women': 'woman', 'mice': 'mouse', 'glasses': 'glass', 'dresses': 'dress', 'mattresses': 'mattress', 'sunglasses': 'sunglasses', 'stairs': 'stairs', 'clothes': 'clothes'}
SINONIMI = [set(x.split()) for x in ('sofa couch', 'trash garbage waste rubbish', 'tv television', 'picture painting', 'phone telephone', 'pc computer', 'closet wardrobe', 'rug carpet', 'cup mug', 'lamp light', 'bookshelf bookcase', 'armchair chair', 'corpse body', 'paper document', 'faucet tap', 'fridge refrigerator', 'pouf ottoman', 'nightstand bedside', 'dresser bureau')]   # chi gioca le chiama in tutti e due i modi
VERSO_EN = {'davanti': 'in front', 'dietro': 'behind', 'destra': 'right', 'sinistra': 'left'}
VERBI_EN = {'sali': r"(?:climb|get on|go up)\b", 'spingi': r"(?:push|shove)\b", 'rompi': r"(?:break|smash)\b", 'bussa': r"knock\b", 'sdraiati': r"(?:lie|get in bed)\b", 'lancia': r"throw\b", 'pulisci': r"clean\b", 'chiudi': r"(?:close|shut|put the toilet lid)\b", 'spegni': r"turn off\b", 'mangia': r"eat\b"}   # come sono scritte le mosse FISICHE nelle voci dell'elenco
LO_STESSO = {'bicchiere': ('vetrata', 'finestra', 'roba', 'vetrina'), 'vetrina': ('scatola', 'contenitore'), 'scatola': ('vetrina',), 'pavimento': ('tappeto',), 'tappeto': ('pavimento',), 'schermo': ('schermino',), 'schermino': ('schermo',), 'armadio': ('scaffale', 'cabina'), 'cabina': ('armadio',), 'scaffale': ('tavolo', 'armadio'), 'tavolo': ('scrivania', 'scaffale'), 'foglio': ('scritto', 'cartello', 'rivista'), 'scritto': ('foglio',), 'pannello': ('schermino', 'vetrata'), 'macchina': ('pannello', 'schermo'),
              'griglia': ('macchina', 'cancello'), 'cancello': ('porta', 'serranda'), 'cella': ('cancello',), 'barra': ('cancello',), 'luce': ('interruttore',), 'arma': ('attrezzo',), 'medicina': ('bicchiere',), 'bevanda': ('macchina', 'bicchiere'), 'estintore': ('barra',)}   # la stessa parola inglese copre piu' voci del dizionario ("glass", "case", "cabinet"): se della prima qui non c'e' niente, si prova con queste
ATTACCATI = {'armadio', 'cassaforte', 'vetrina', 'macchina', 'cassetto', 'cestino', 'scatola'}   # "the locker door" e' l'armadietto
_AGG = r"(?:the|a|an|that|this|those|these|your|my|his|her|its|their|some|any|all|both|one|two|three|four|other|first|second|third|last|left|right|middle|center|far|back|front|big|large|little|small|tiny|round|long|tall|old|new|broken|open|closed|locked|empty|red|green|blue|white|black|gr[ae]y|yellow|brown|orange|pink|glass|metal|wooden|wood|cardboard|sliding)"
_VERBO_CON = re.compile(r"\b(?:turn|switch|power|put|flip|try|get|hop|climb|jump|sit|lie|lay|step|stand|shoot|fire|knock|bang|lean|press|push|pull|hold|come|go|walk|move|take|break|bust|crawl|feel|spray)(?:ing|ting)? (?:on|off|in|into|inside|through|over|by|from|around)\b(?! (?:top|front)\b)|\bsearch through\b|\bin front of you\b|\b(?:right )?next to you\b|\b(?:near|by|behind|around|beside|over) you\b")
_VICINO = re.compile(r"\b(?:next to|close|closer|nearest|near|beside|by|front of|across|opposite|facing|behind|around|between|past|beyond|toward|towards|against|along)\b")
_CORPI = r"(?<!man )(?<!woman )(?<!guy )(?<!person )(?<!guard )(?<!body )(?<!lying )(?<!people )"
_PREMESSA = r"(?:(?:rio|ok|okay|hey|so|and|but|well|now|then|listen|all right|alright|tell me|please|just|can you tell me|look) )*"
_LI_ATTORNO = r"(?:here|there|in here|in there|over there|from here|from there|right now|now|inside|around|around here|around there|around you|nearby|(?:in|inside|of|around) (?:the|this|that|your) (?:room|bedroom|area|place|cell)|where you are|from where you are|from where you are standing|at the moment)"
_FARE = r"(?:use|touch|take|examine|look at|check|check out|operate|open|pick up|grab|inspect|search|handle|get|reach|work with|mess with)"
_POSSO = r"(?:(?:can|could|may|might) (?:you|we|i)(?: actually| really)?|(?:are|am) (?:you|we|i) able to|(?:do|have) (?:you|we) (?:got|have) to|is there to|is there (?:that )?(?:you|we|i) can)"
_USABILI = re.compile(r"\b(?:what|which|anything|something|everything|things?|objects?|items?|stuff)\b(?: \w+){0,6} interact(?:ing|ed|ive)?\b|^" + _PREMESSA + r"can (?:you|we|i) interact(?: with (?:anything|something|things))?(?: " + _LI_ATTORNO + r")*$"
                     r"|\b(?:what|which)(?: else)?(?: (?:things?|objects?|items?|stuff|ones?|of those|of these|of them))?(?: " + _LI_ATTORNO + r")? " + _POSSO + r" (?:actually )?" + _FARE + r"(?: " + _LI_ATTORNO + r")*(?: rio| operator)?$"
                     r"|\bwhat(?: else)? " + _POSSO + r" do (?:\w+ )?" + _LI_ATTORNO + r"\b(?! (?:to|with|about)\b)|\bwhat(?: else)? (?:in )?(?:here|there) (?:can|could) (?:you|we|i) do\b"
                     r"|\b(?:anything|something)(?: (?:else|useful|interesting))*(?: " + _LI_ATTORNO + r")? (?:that )?(?:you|we|i) (?:can|could) (?:actually )?" + _FARE + r"(?: " + _LI_ATTORNO + r")*(?: rio)?$|\bwhat is (?:there )?(?:usable|useful to use)\b|\busable (?:things?|objects?|items?)\b")
_QUALE = r"(?:that|this|those|these|the|the other|that other|the first|the second|the last|the left|the right|the middle|the \w+)"
_UNO = re.compile(r"\b(?:that|this|the|the \w+|the \w+ \w+) ones?\b|\b(?:that|this|those|these)\b(?= (?:on|in|next|near|by|behind|under|over|with|without|from|there|inside|up)\b|$)")   # sta per una cosa: "the one by the door", "what is that on the table"
_UNO_CON = re.compile(r"\bones? (?:with|without|of|on|in|next|near|by|over|under|behind|that|to|from)\b|\b(?:that|this) (?:thing )?(?:with|next|near|by|under|behind)\b")
def _radice(w):
    """"shelves" -> "shelf", "boxes" -> "box": per confrontare una parola con un'altra"""
    if w in PLURALI:
        return PLURALI[w]
    if len(w) > 4 and w.endswith('ies'):
        return w[:-3] + 'y'
    if len(w) > 4 and re.search(r'(?:s|x|z|ch|sh)es$', w) and not w.endswith(('uses', 'ases')):
        return w[:-2]
    return w[:-1] if len(w) > 3 and w[-1] == 's' and w[-2] not in 'sui' else w
def _capo(t):
    """La parola che dice che cosa e': "vending machines" -> "machine" """
    return _radice((t.split() or [''])[-1])
def _plurale(t):
    return bool(t) and _capo(t) != t.split()[-1]
def _azioni_en():
    """generi.json e' tradotto quasi tutto dalla tabella; quello che la tabella non vede (parole tronche, le luci) sta qui"""
    luce = {'[!acceso]non vedi nessun interruttore': "[!acceso]you don't see a switch anywhere",
            'interruttori non ne vedi': "you don't see any switches",
            'stare al buio, qui, non ci pensi nemmeno: il buio ti fa paura': "there's no way you're sitting in the dark here: you're scared of the dark",
            'resteresti al buio, e il buio ti fa paura': "you'd be left in the dark, and you're scared of the dark",
            'con le lampade ci si scotta': 'lamps are how you burn yourself',
            "va bene dov'è: più luce hai intorno, più sei tranquilla": "it's fine where it is: the more light around you, the better you feel",
            '[acceso]è già accesa': "[acceso]it's already on",
            "sparare dove non c'è gravità è pericoloso": "shooting where there's no gravity is dangerous"}

    def giu(o):
        for i, x in (o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ()):
            if isinstance(x, str):
                o[i] = luce.get(x, x)
            else:
                giu(x)
    giu(_G.get('generi', {}).get('luce'))
    mie = {'accendi': r"\b(?:turn|switch|power)(?:ing)? (?:\w+ ){0,3}?on\b|\bput on (?:the|that|a|some) (?:\w+ )?(?:lights?|lamps?|tv)\b|\blight (?:up )?(?:the|a|that|this|those) (?:\w+ )?(?:candles?|fire|match)\b",
           'spegni': r"\b(?:turn|switch|shut|power)(?:ing)? (?:\w+ ){0,3}?off\b|\b(?:put|blow)(?:ing)? (?:\w+ ){0,3}?out\b",
           'bussa': r"\bknock(?:ing)?\b(?! (?:\w+ )?(?:over|down|out|off)\b)|\bbang(?:ing)? on\b",
           'rompi': r"(?<!a )(?<!coffee )\bbreak(?:ing)?\b(?! (?:rooms?|time|in|even)\b)|\bsmash\w*|\bshatter\b|\bdestroy\w*|\bkick(?:ing)?\b|\bbash\b|\bbust(?:ing)?\b|\bwreck\b|\bknock (?:\w+ ){0,2}?down\b",
           'siediti': r"\bsit(?:ting)?\b|\b(?:take|have) a seat\b",
           'nasconditi': r"\bhid(?:e|ing)\b",
           'spingi': r"\bpush(?:ing)?\b(?! (?:\w+ ){0,3}?(?:buttons?|switch(?:es)?|keys?)\b)|\bshov(?:e|ing)\b",
           'tocca': r"\btouch(?:ing)?\b|\bpoke\b"}
    return [(k, re.compile(mie.get(k, v))) for k, v in _G['azioni'].items()]
def _pieno(verso):
    """Il settore che e' proprio quel verso: 'dietro' -> 'behind you'"""
    return {'davanti': SETTORI[0], 'sinistra': SETTORI[2], 'dietro': SETTORI[4], 'destra': SETTORI[6]}.get(verso)
def _zona_nuda(z):
    """"in the upstairs bathroom" -> "upstairs bathroom": come la nomina chi gioca"""
    return re.sub(r"^(?:(?:in front of|in|at|on|by) )?(?:the )?", '', piatta(z))

QUI = os.path.dirname(os.path.abspath(__file__))
SETTORI = ['in front of you', 'in front of you to the left', 'to your left', 'behind you to the left', 'behind you', 'behind you to the right', 'to your right', 'in front of you to the right']


def piatta(t):
    t = unicodedata.normalize('NFD', contrazioni(t.replace('’', "'")).lower())
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).split())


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
AZIONI = _azioni_en()
TRATTI = {k: re.compile({'girevole': r"\bswivel\w*|\brevolving\b|\bspins?\b",
           'chiuso': r"\b(?:closed|shut|locked)\b",
           'saracinesca': r"\bshutters?\b",
           'rotto': r"\b(?:broken|shattered|smashed|cracked|busted)\b",
           'ascensore': r"\belevators?\b",
           'telefono': r"\b(?:tele|cell)?phones?\b|\bintercoms?\b|\breceivers?\b|\bhandsets?\b"}.get(k, v)) for k, v in _G['tratti'].items()}
SERI = set(_G.get('seri', ('corpo', 'macchia')))   # niente ironia
SOLO_SE_C_E = set(_G.get('solo_se_c_e', ()))       # nomi che si dicono anche parlando d'altro ("la roba", "il pasto"): contano solo se qui una cosa si chiama proprio cosi'
COME = {'spingi': ('sposta', 'apri'), 'tira': ('sposta', 'apri'), 'entra': ('apri',), 'usa': ('apri',), 'lancia': ('prendi',)}   # se il genere non dice niente di quell'azione, vale il motivo di una vicina
MIE = ('prendi', 'tocca', 'usa', 'sposta', 'apri', 'guarda_dentro', 'indossa', 'lancia', 'rompi')

# "accanto ai distributori", "sopra la porta", "del tavolo": quel nome dice dove, non che cosa
_ART = r"(?:a|al|allo|alla|all'|ai|agli|alle|il|lo|la|l'|i|gli|le|del|dello|della|dell'|dei|degli|delle|di|quel|quella|quello|quei|quelle)"
RIFERIMENTO = re.compile(r"\b(?:next to|close to|closer to|nearest to|nearest|near|beside|by|in front of|across from|opposite|facing|above|over|below|under|underneath|beneath|behind|around|between|past|beyond|toward|towards|against|along|on top of|on|onto|in|inside|into|inside of|in the (?:middle|back|corner) of|of|with|without|from|off|through)(?: %s)*\s*$" % _AGG)
# "porta" verbo e altri tranelli
NON_NOMI = re.compile(_CORPI + r"\bon (?:the )?(?:floor|ground)\b|\blight (?=(?:it|them|up (?:the|it|that|a)|metal|blue|green|gr[ae]y|brown|yellow|pink|purple|colored|wood|weight|as)\b)|\b(?:in|bring to) (?:the )?light\b|\bin (?:any |that |this |your |my |either )?case\b|\bcase closed\b|\b(?:open|under|cease) fire\b|\bfire away\b|\bwater (?=(?:the|that|those|them)\b)|\b(?:take|have|grab) a seat\b|\bseat of\b|\b(?:take|took|get|getting) (?:a|the|your|my) (?:picture|photo|shower|bath)\b|\bthe big picture\b|\b(?:any |no )?signs? of\b|\blike an? \w+"
                      r"|\b(?:first|second|third|fourth|ground|top|next|upper|lower|which|what|this|that|another|other|same|whole) floor\b|\bfans? of\b|\b(?:go|going|went) to bed\b|\b(?:on|from|in|at)? ?my (?:own )?(?:\w+ )?(?:screens?|monitors?|computers?|cameras?|panels?|console|desk|end)\b|\bin any window\b|\bplant (?=(?:a|it|the)\b)|\b(?:save|write|wrote) (?:the )?date\b|\bbreak ?rooms?\b|\bwash ?rooms?\b|\bshower ?rooms?\b|\bcontrol rooms?\b|\bout of the box\b|\bon the (?:same )?page\b|\bpage (?=(?:me|him|her)\b)|\bbook (?=(?:a|me)\b)|\bbar(?=red\b)|\bcan you box\b|\bfile (?=(?:a|it)\b)")
VERSI = [('dietro', r"\bdietro (?:di |a )?te\b|\balle (?:tue )?spalle\b|\bdietro$|^(?:e )?dietro\b|\bdi dietro\b|\bti giri\b"), ('davanti', r"\bdavanti a te\b|\bdi fronte a te\b|\bhai (?:di fronte|davanti)\b|\bdavanti$|\bdi fronte$"),
         ('destra', r"\b(?:alla |sulla |a )(?:tua )?destra\b|^destra$"), ('sinistra', r"\b(?:alla |sulla |a )(?:tua )?sinistra\b|^sinistra$"),
         ('alto', r"\bin alto\b|\b(?:sul|al|dal) soffitto\b|\blassu\b|\bsopra (?:di te|la (?:tua )?testa)\b"), ('terra', r"\bper terra\b|\bsul pavimento\b|\ba terra\b|\bin basso\b"), ('intorno', r"\b(?:intorno|attorno)(?: a te)?\b|\bnei paraggi\b|\bcosa c' e (?:in|nella) (?:questa |quella )?stanza\b|^(?:(?:e|rio|ma|allora|dimmi|ok|senti|quindi|invece) )*(?:che cosa|cosa|che) (?:ci )?ved[ie](?: (?:li|la|adesso|ora|da li|da qui|qui|qua|qui dentro|dentro|(?:nella|dentro la|in questa|in quella|in) (?:stanza|camera)|in giro|rio|io|tu|operatore|di bello|di interessante|di preciso|esattamente|intanto))*$|\bcosa ved[ie] (?:nella|in questa|qui|in giro)\b(?! (?:tasc|bors|man|foto|specchi))|\b(?:che )?cosa c' e (?:qui|qua|li)(?: (?:dentro|intorno|attorno|in giro|rio|adesso))*$|\bdescriv\w+ (?:la |quella |questa )?stanza\b|\bcom' e (?:la|quella|questa) stanza\b|" + r"\binteragi\w*|\bcosa (?:posso|puoi|possiamo) (?:usare|toccare|fare|prendere|esaminare|guardare) (?:qui|in questa (?:stanza|camera)|qui dentro|nella stanza)\b")]
VERSI = [(k, re.compile(v)) for k, v in (
    ('dietro', r"\bbehind you\b|\bat your back\b|\bbehind$|^(?:and |what about )?behind\b(?! (?:the|that|this|those|a|it)\b)|\b(?:turn|turned|turning) around\b|\bover your shoulder\b"),
    ('davanti', r"\bin front of you\b|(?<!go )(?<!right )\bahead of you\b|\bfacing you\b|\byou (?:are )?facing\b|\bin front$|\bstraight ahead$"),
    ('destra', r"\b(?:to|on|at|from) (?:the|your) (?:far )?right\b(?! (?:time|place|moment|track|way)\b)|\byour right\b(?! mind\b)|\bright (?:hand )?side\b|^(?:and |the )?right$|\b(?:go|turn|look|move) (?:to the )?right$|\bthe one on the right\b"),
    ('sinistra', r"\b(?:to|on|at|from) (?:the|your) (?:far )?left\b|\byour left\b|\bleft (?:hand )?side\b|^(?:and |the )?left$|\b(?:go|turn|look|move) (?:to the )?left$|\bthe one on the left\b"),
    ('alto', r"\bup (?:high|there|above)\b|\bhigh up\b|\b(?:on|at|from) the ceiling\b|\babove you\b|\boverhead\b|\b(?:over|above) your head\b|\blook up\b"),
    ('terra', r"\b(?:on|at) the (?:floor|ground)\b|\bdown (?:low|there)\b|\b(?:at|by|near) your feet\b|\blook down\b"),
    ('intorno', r"\baround (?:you|here|there)\b|\bsurround\w*|\bnearby\b|\blook around\b|\bwhat is (?:in|inside) (?:this|that|the|your) room\b|^" + _PREMESSA + r"what (?:else )?(?:(?:do|can|did) you see|are you seeing|you see|you can see)(?: (?:rio|exactly|so far|around|for me|operator|interesting|in front of you|" + _LI_ATTORNO[3:-1] + r"))*$|\bwhat (?:else )?(?:do|can) you see (?:in (?:the|this|that)|here|around|there)\b(?! (?:\w+ )?(?:pockets?|bags?|hands?|pictures?|photos?|mirrors?|distance)\b)"
                r"|\b(?:do|can) you see anything(?: (?:else|interesting|useful|rio|" + _LI_ATTORNO[3:-1] + r"))*$|\bwhat (?:else )?is (?:there|here|in there|in here|over there|around)(?: (?:rio|inside|around|now|with you))*$|\bdescribe (?:the|this|that|your) (?:\w+ )?(?:room|surroundings|place|area)\b|\bwhat (?:is|does) (?:the|this|that|your) (?:room|place) (?:like|look like)\b|" + _USABILI.pattern))]
_CLITICO = re.compile(r"\b\w{3,}(?:lo|la|li|le|ci)\b|\b(?:lo|la|li|le|ci) \w+i\b")
# "quella", "cos'e'?" da soli: non "questa stanza", non "cos'e' successo?"
_NON_COSE = r"(?! (?:altr[aei] )?(?:stanz\w*|gioc\w*|nav[ei]|stazion\w*|post[oi]|ser[ae]|nott[ei]|hotel|albergo|stori[ae]|volt[ae]|punt[oi]|moment\w*|mostr\w*|gente|person\w*|situazion\w*|gener[ei]|tip[oi]|part[ei]|mod[oi]|ragazz\w*|uom\w*|donn\w*|ospit[ei]|fest[ae]|parol[ae]|domand\w*|rispost\w*|lavor[oi]|sezion\w*|pian[oi]|corridoi\w*|mission\w*|partit[ae]|giorn[oi]|or[ae]|ann[oi]|guardi[ae]|vocin?[ae]?|radio|cos[ae]|che (?:hai detto|dici|e success\w*|mi hai|ti (?:ho|dico)))\b)"
DEITTICO = re.compile(r"\b" + _QUALE + r" ones?\b(?! (?:time|day|who|thing)\b)|\b(?:that|this|those|these) (?:thing|things|stuff)\b(?! (?:you said|about)\b)|\bwhat (?:is|are) (?:that|this|those|these|it|they)\b(?= (?:thing|one|over|on|in|next|there|by|near|for|behind|under|like|made|stuff|rio|then|exactly)\b|$)|\b(?:what|how) about (?:that|this|it|them|those|these)\b(?: one)?$|\b(?:look at|see|check|describe|and) (?:that|this|those|these)\b(?: there| over there)?$|\bback there$|\bwhere (?:does|do) (?:it|that|this|they) (?:lead|go)\b|\bwhat (?:does|do) (?:it|that|this|they) (?:say|do|look like)\b|\bwhat is (?:it|that|this) (?:for|like|made of)\b|\bwhat is (?:behind|inside|in|on|under|written on) (?:it|that|them|there)\b|\bwhat is (?:inside|written)$|\bthe other$|^(?:and |but )?why(?: not)?$")
APPOGGI = {'mobile', 'contenitore', 'letto', 'sedile', 'operatorio', 'sanitario'}   # su questi ci sono altre cose
SU = re.compile(r"\bon (?:top of )?(?!(?:the |your |its )?(?:left|right|far|other|floor|ground|side|sides|top|bottom|way|end|and|but|or|it|them)\b)")
SENZA_ART = re.compile(r"^(?:(?:the|a|an|one|two|three|four|some|your|that|this)\s+)+")
PER_CASO = re.compile(r"\b(?:is|are) there\b|\bby any chance\b")
ALTRO = re.compile(r"\b(?:an)?other\b(?! (?:thing|things|time|times|day|night|rooms?|side|way|ways|people|than|half|end|words?|hand|question)\b)")   # "the other nightstand", "there is another nightstand"
VEDE_LUI = re.compile(r"(?<!what )(?<!as )(?<!not )\bi (?:can |could |do |clearly |still |also |think i |just )*(?:see|saw)\b(?= \w)(?! (?:what|why|how|where|that you|your point|you are|you have)\b)|\bi am (?:seeing|looking at)\b|\b(?:do|can) not you see\b|\byou (?:do|can) not see (?:it|that|them|him|her)\b|^(?:(?:but|and|look|rio|sorry|no|hey|wait|yes) )*(?:over there |right there )?there (?:is|are)\b(?! (?:someone|somebody|some|another|other|others|no|nothing|nobody|not|only|a way)\b)")   # racconta che cosa vede sullo schermo. "I see." vuol dire ho capito
QUALCOSA = re.compile(r"\b(?:something|some things?|some stuff|an object|stuff|a thing|things)\b")
_PUO = r"(?:posso|puoi|puo|possiamo|potrei|potresti|potremmo|potete|si puo|si possono|riesci a|riusciamo a|sai|c' e da|ci sono da|abbiamo da)"
_QUI = r"(?:qui|qua|li|da qui|qui dentro|adesso|ora|dentro|(?:in|nella|di|in questa|dentro la|della) (?:stanza|camera|posto)|in questo posto|da dove sei|nei paraggi|intorno)"
USABILI = _USABILI
# "raccogli la capsula", "prendi quello che c'e' sopra le razioni": un ordine detto a lei, non "hai preso", non "prendo"
RACCOGLI = re.compile(r"^(?:(?:rio|come on|ok|okay|all right|alright|so|and|but|yes|yeah|no|now|then|hey|listen|well|good|please|first|just|quick|quickly|let us|meanwhile) )*(?:(?:(?:can|could|would|will) you|you (?:can|could|should|must|have to|need to|got to|have got to)|try to|try and|go|go and|go ahead and|go over and|i (?:want|need) you to|i would like you to) (?:please |just |go |go and |also )*)?(?:pick (?:\w+ ){0,5}?up|pull out|pull (?:\w+ ){1,4}?out|(?:take|grab|collect|gather|fetch|snatch|recover(?= (?:the|that|those)\b)|get(?! it$))\b(?! (?:a (?:look|seat|break|nap|peek|second|minute|moment|walk|guess|breath|rest|shower|bath|step|picture|glance|grip|left|right)|back|out|up|in|into|inside|on|off|down|over|away|to|going|moving|ready|dressed|undressed|closer|near|some rest|some sleep|care|it easy|cover|your time|rid|well|better|lost|used|hurt)\b))")
CURE = re.compile(r"\b(?:capsules?|heal(?:ing|s)?|cures?|medicines?|meds|medications?|med ?kits?|pills?|vials?|first aid kits?)\b")
DI_SUO = re.compile(r"\byour\b(?! (?:left|right|feet|side)\b)|\byours\b|\byou (?:have|got|are carrying|carry)\b|\bon you\b|\bwith you\b|\b(?:backpack|pockets?|(?<!coffee )(?<!tea )(?<!trash )bag)\b|\bto heal\b|\bheal (?:yourself|up)\b|\band heal\b|\bfor your (?:wounds?|health)\b")   # quelle che ha gia': la usa
COSA_LI = re.compile(r"\b(?:that|this|what|whatever|(?:the|that|this|those|these) (?:thing|things|stuff|object|objects|item|items)|something|it) (?:(?:that |which )?(?:is|are|you see|you can see|you found)\b|(?:there|over there|on|in|under|behind|to the|next to|near|by)\b)")
NASCOSTA = re.compile(r"\b(under|behind|inside|next to|other side|between|in)\b|^open\b")
INSISTE = re.compile(r"\b(?:just )?try (?:it|again|anyway|harder|once more|one more time)\b|^(?:(?:just|please|then|so|come on|oh) )*try$|\bgive it a (?:try|shot|go)\b|\bjust do it$|^do it$|^(?:(?:oh|please|rio) )*come on(?: (?:please|rio))*$|\bone more time\b|\bi (?:beg|am begging) you\b|\bpretty please\b|^please(?: rio)?$")


def pronome(n):
    """"open it", "you see it", "move them": un verbo di quelli che si fanno con le cose"""
    return bool(re.search(r"\b(?:it|them)\b", n)) and (bool(re.search(r"\bsee (?:it|them)\b", n)) or any(reg.search(n) for _, reg in AZIONI))


COMUNI = set("the and for you your yours with that this those these there here are was were what how who where when why which can could would will should not but from into onto over under next near front behind beside above below around about look see tell say have has had does did get got like just maybe please rio now then too very one two three four all any some other its his her him she they them our out off down thing things side made both seems looks open opening close closing read reading take turn pick move push pull press use walk run break check grab sit drink eat throw touch climb knock stand inside again still hey yes yeah okay come".split())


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
        nome, altri = piatta(v['nome']), piatta(v.get('altri_nomi', ''))
        v['_nomi'] = [k for k, _, _, reg in DIZIONARIO if reg.search(piatta(v['nome'] + ' ' + v.get('altri_nomi', '')))]
        t = self._trova(nome) if v['_nomi'] else []
        v['_testa'] = [(k, rif) for k, rif, _ in sorted(t, key=lambda x: bool(x[1]))]   # "the cell door": prima la porta
        v['_capo'] = next((_capo(x) for _, rif, x in t if not rif), _capo(t[0][2]) if t else '')
        detti = dict.fromkeys(w for x in (nome + ' ' + altri).split() for w in (x, _radice(x)))
        v['_detti'] = ' '.join([*detti, *(w for g in SINONIMI if g & set(detti) for w in sorted(g - set(detti)))])
        v['_parole'] = {w for x in piatta(' '.join((v['nome'], v['aspetto'], v.get('altri_nomi', '')))).split() for w in (x, _radice(x)) if len(w) > 2 and w not in COMUNI}
        v['_sue'] = {w for x in (nome + ' ' + altri).split() for w in (x, _radice(x)) if len(w) > 2 and w not in COMUNI}
        v['_alias'] = {k for k, rif, _ in self._trova(altri) if not rif}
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
        """Il mobile su cui sta una cosa, o None. Lo dice il nome ("the lamp on the nightstand": quello piu' vicino), se no la posizione"""
        n = piatta(v['nome'])
        su = SU.search(n)
        if v['genere'] in ('parete', 'soffitto', 'pavimento', 'panorama', 'porta', 'finestra', 'macchia') and not su or v['centro'][1] - v['mezza'][1] > 21:
            return None
        altri = [w for w in self.voci if w is not v and w['genere'] in APPOGGI and max(w['mezza'][0], w['mezza'][2]) > max(v['mezza'][0], v['mezza'][2]) * .8 and not SU.search(piatta(w['nome'])) and (w.get('zona') or v.get('zona')) == (v.get('zona') or w.get('zona'))]
        if su:
            t = self._trova(n[su.end():])
            chi = _capo(t[0][2] if t else n[su.end():])
            q = [w for w in altri if re.search(r'\b%s\b' % re.escape(chi), w['_detti']) and self._fra(v, w) < 10]
            return min(q, key=lambda w: (w['_capo'] != chi, not re.search(r'\b%s' % re.escape(chi), piatta(w['nome'])), self._fra(v, w), math.hypot(v['centro'][0] - w['centro'][0], v['centro'][2] - w['centro'][2])), default=None)
        if re.search(r"\bof (?:the|your) ", n) or v['_testa'][:1] == [('cassetto', None)] and len(v['_testa']) > 1 or self.quota(v) or v['genere'] in ('sedile', 'letto', 'mobile', 'specchio'):   # "the mirror of the dresser", "the nightstand drawer" ne fanno parte ("the glass of wine", "the table lamp" no); una sedia non sta sopra un tavolo
            return None
        basso = v['centro'][1] - v['mezza'][1]
        q = [w for w in altri if abs(v['centro'][0] - w['centro'][0]) <= w['mezza'][0] + 1 and abs(v['centro'][2] - w['centro'][2]) <= w['mezza'][2] + 1 and .35 * (w['centro'][1] + w['mezza'][1]) <= basso <= w['centro'][1] + w['mezza'][1] + 3]
        return min(q, key=lambda w: (w['genere'] == 'sedile', w.get('quante', 1) > 1, w['mezza'][0] * w['mezza'][2]), default=None)

    def sopra(self, w):
        """Le cose appoggiate su questo mobile, adesso"""
        return [v for v in self.voci if v is not w and self.appoggio(v) is w] if w['genere'] in APPOGGI else []

    @staticmethod
    def senza_dove(v):
        return SU.split(v['nome'])[0].rstrip(' ,') or v['nome']

    def cose_sopra(self, w):
        """"Sopra: ..." di un mobile, o '' """
        q = self.sopra(w)
        return ' On it: %s.' % '; '.join('%s (%s)' % (self.senza_dove(v), v['aspetto'].split(':')[0]) for v in q[:8]) if q else ''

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
        return 'on the ceiling' if basso > 27 else 'up high' if basso > 21 else 'on the floor' if alto < 2.2 else ''

    @staticmethod
    def passi(m):
        return 'within reach' if m < 1 else 'a couple of steps away' if m < 2.5 else 'a few steps away' if m < 5 else 'across the room' if m < 12 else 'far from you'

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
        """[(chiave, riferimento)]: vedi _trova"""
        return [(k, rif) for k, rif, _ in Spazio._trova(n)]

    def capisci(self, frase, rio=None, vista=None, ultima=None, voleva=None, appena=None):
        """ultima = le voci di cui si parlava un attimo fa (per "open it"); voleva = che cosa aveva chiesto di farne, se Rio gli ha appena domandato quale; appena = l'ultima cosa chiesta, per "come on, try it"."""
        n = piatta(frase)
        azione = next((k for k, reg in AZIONI if reg.search(n)), None)
        verso = next((k for k, reg in VERSI if reg.search(n)), None)
        if not azione and appena and INSISTE.search(n):
            azione = appena
        nomi = [(k, r) for k, r, d in self._trova(n) if k not in SOLO_SE_C_E or any(re.search(r'\b%s(?!room|side|ide)' % re.escape(_capo(d)[:5]), v['_detti']) for v in self.voci)]
        teste = [k for k, rif in nomi if not rif] or [k for k, _ in nomi[:1]]
        rif = [(k, r) for k, r in nomi if r and k not in teste[:1] and k not in ('soffitto', 'pavimento', 'parete')]   # quelli li dice gia' il verso
        if ultima and nomi and all(r for _, r in nomi) and _UNO.search(n):   # "no, the one next to the vending machines": il nome c'e' solo per dire dove
            teste, rif = [], nomi
        elif nomi and all(r for _, r in nomi) and _UNO_CON.search(n):   # "the one with the red light": quale cosa sia non lo dice il nome
            return Capito(azione=azione, verso=verso)
        if not teste:
            if ultima and len(ultima) == 1 and verso in ('destra', 'sinistra') and '?' not in frase:   # si parlava del comodino: "go to the right" e' quello a destra
                w = ultima[0] if ultima[0]['genere'] in APPOGGI else self.appoggio(ultima[0])
                q = [v for v in self.voci if w and re.search(r'\b%s\b' % VERSO_EN[verso], v['nome']) and (v is w or self._coppia([v, w]))]
                if q:
                    return Capito(voci=q[:1], azione=azione or 'avvicinati', pronome=True)
            if ultima and (pronome(n) or DEITTICO.search(n) or _UNO.search(n) or INSISTE.search(n) or len(n.split()) <= 4 and azione):
                scelta = self._scegli(ultima, n, rif, verso, rio, vista) if len(ultima) > 1 else ultima
                return Capito(voci=scelta, azione=azione or voleva, verso=verso, dubbio=len(scelta) > 1, pronome=True)
            if ultima and len(ultima) > 1:   # "Which one?" - "The smooth one"
                scelta = self._scegli(ultima, n, rif, verso, rio, vista)
                if len(scelta) < len(ultima):
                    return Capito(voci=scelta, azione=azione or voleva, verso=verso, dubbio=len(scelta) > 1, pronome=True)
            return Capito(azione=azione, verso=verso)
        testa = teste[0]
        detta = self._detto(n, testa)
        sue = lambda k: [v for v in self.voci if v['_testa'] and v['_testa'][0][0] == k or k in v['_alias']] or [v for v in self.voci if k in v['_nomi']]
        parola = lambda k: [v for v in sue(k) if re.search(r'\b%s' % re.escape(_capo(detta)[:6]), v['_detti'])]
        voci = sue(testa)
        if not parola(testa):   # la stessa parola inglese puo' essere un'altra voce del dizionario: "the glass" senza bicchieri e' la vetrata, "the cabinet" il mobiletto
            altra = next((k for k in LO_STESSO.get(testa, ()) if parola(k)), None) or (next((k for k in LO_STESSO.get(testa, ()) if sue(k)), None) if not voci else None)
            if altra:
                rif = [x for x in rif if x[0] != altra]; voci = parola(altra) or sue(altra)
                for v in voci[:1]:
                    testa = altra
        if not voci:   # un particolare di qualcos'altro: il bollino sul biglietto, i pulsanti sul pannello
            detto = re.compile(r'\b%s' % re.escape(_capo(detta)[:6]))
            voci = [v for v in self.voci if detto.search(piatta(v['aspetto']))]
        if not voci:   # solo se la cerca davvero: "do you take care of the plants in hotels like these?" non chiede di vederne una
            cerca = azione or verso or re.search(r"\b(?:is there|are there|there is|there are|sees?|have|where (?:is|are)|find|found|any|(?:that|this|those|these|some) (?:\w+ )?%s)\b" % re.escape(detta), n)
            return Capito(nome=testa if cerca else None, azione=azione, verso=verso, assente=detta if cerca else None)
        if re.search(r"\bhow many\b|\ball (?:of )?(?:the|those|these|your)\b|\bwhich \w+s\b(?! (?:the|it)\b)|\bwhat (?:\w+ )?\w+[a-rt-z]s (?:are there|do you|can you|are in|are on|are around|have you)\b", n):   # "how many doors do you see?": tutte
            return Capito(voci=[v for v in voci if v['_testa'] and v['_testa'][0][0] == testa] or voci, nome=testa, azione=azione, verso=verso)
        if rio:   # nei corridoi lunghi "the vase" e' uno di quelli che ha intorno
            voci = [v for v in voci if self.dove(v, rio)[1] <= 15] or voci
        altro = ALTRO.search(n) and self._altro(voci, n, rio, ultima, testa)
        scelta = self._scegli(altro or voci, n, rif, verso, rio, vista, testa, ultima)
        if len(scelta) == 2 and self._coppia(scelta) and azione in (None, 'guarda') or len(scelta) == 1 and azione in (None, 'guarda') and not altro and scelta[0]['genere'] in APPOGGI and not verso and (SU.search(n) or not azione or 'descri' in n):   # "what is on the nightstand?" con due comodini: tutti e due, dice lei quale ha che cosa
            due = [v for v in voci if self._coppia([scelta[0], v]) and v is not scelta[0]]
            nette = {_radice(w)[:6] for w in n.split() if len(w) > 2 and w not in COMUNI} & {_radice(w)[:6] for v in scelta[:1] for w in v['_parole']} - {_radice(w)[:6] for v in due for w in v['_parole']}
            if len(due) == 1 and not nette and not (ultima and len(ultima) == 1 and re.search(r"\bth(?:at|is)\b", n)):
                return Capito(voci=[v for v in voci if v in (scelta[0], due[0])], nome=testa, azione=azione, verso=verso)
        return Capito(voci=scelta, nome=testa, azione=azione, verso=verso, dubbio=len(scelta) > 1 and not self._insieme(n, scelta) and (len({v.get('cosa') for v in scelta}) > 1 or not scelta[0].get('cosa')))   # fra due distributori uguali non chiede quale: per il gioco sono la stessa cosa

    @staticmethod
    def _detto(n, testa):
        """Le parole con cui l'ha chiamata. Se e' stata trovata con un'altra voce del dizionario ("glass"), quelle"""
        t = Spazio._trova(n)
        return next((d for k, rif, d in t if k == testa and not rif), None) or next((d for k, _, d in t if k == testa), None) or next((d for k, _, d in t if testa in LO_STESSO.get(k, ())), None) or next((reg.search(n).group(0) for k, _, _, reg in DIZIONARIO if k == testa and reg.search(n)), testa)

    @staticmethod
    def _insieme(n, voci):
        if len({v['genere'] for v in voci}) != 1 or re.search(r"\b(?:that|this) (?!room|place)\w+|\bone of\b|\beither\b", n):
            return False
        return bool(re.search(r"\b(?:all|both|those|these|how many|are there|there are|every|each)\b", n)) or any(_plurale(d) for k, rif, d in Spazio._trova(n) if not rif)

    def _altro(self, voci, n, rio, ultima, testa):
        """"The other nightstand": non quello di cui si parlava; se non si parlava di uno solo, non quello che lei ha piu' vicino"""
        detto = _capo(self._detto(n, testa))[:6] if testa else ''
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
        parole = {_radice(w)[:6] for w in n.split() if len(w) > 2 and w not in COMUNI}
        detto = self._detto(n, testa) if testa else ''
        base = _capo(detto) if testa else ''
        stesso = {base}.union(*(g for g in SINONIMI if base in g)) if base else set()
        ha = lambda v, w: bool(w) and bool(re.search(r'\b%s\b' % re.escape(w), v['_detti']))
        di = {id(v): {_radice(w)[:6] for w in v['_parole']} for v in voci}
        capo = {base[:6]} if testa and all(base[:6] in di[id(v)] for v in voci) else set()   # il nome che hanno tutte non distingue
        una = testa == 'porta' and not _plurale(detto) and any(v.get('quante', 1) == 1 and base in piatta(v['nome']) for v in voci)   # "the door" non sono "the three cell doors"
        punti, zona = [], self.zona(rio)
        qualcuna = any(self.si_vede(v, zona) and ha(v, base) for v in voci) and not any(_zona_nuda(z[0]) in n for z in self.zone if z[0] != zona)
        for v in voci:
            sue = (parole & di[id(v)]) - {v['_capo'][:6]} - ({base[:6]} if any(x['_capo'] == base for x in voci) else set()) - capo
            p, proprio = 4 * len(sue), len(sue)   # proprio = ha detto qualcosa che vale solo per questa
            p += 2 if base and v['_capo'] == base else 1 if v['_capo'] in stesso else 0   # "what is on the bed?" e' il letto, non i cuscini sul letto
            p -= 4 * bool(testa and not (v['_testa'] and v['_testa'][0][0] == testa))   # chiamata con un altro dei suoi nomi: vale un po' meno
            p += 4 * bool(base and any(re.search(r'\b%s' % re.escape(x), piatta(v['nome'])) for x in stesso)) - 3 * bool(una and v.get('quante', 1) > 1)
            for r, come in rif:
                q = [w for w in self.voci if w is not v and w['_testa'] and w['_testa'][0][0] == r]
                if come == 'di' and r in v['_nomi']:   # "the door to the cells": ce l'ha nel nome
                    p += 8; proprio += 1
                    continue
                if q:
                    d = min(self._fra(v, w) for w in q); proprio += d < 1; p += (8 if d < 1 else 5 if d < 20 else 0) if come == 'di' else 6 * (d < 20 and r not in v['_nomi'])
            if verso and rio:
                s, _ = self.dove(v, rio)
                p += 5 if s == _pieno(verso) or verso == 'alto' and v['centro'][1] > 21 or verso == 'terra' and v['centro'][1] < 2 else 2 if verso in VERSO_EN and VERSO_EN[verso] in s else 0
            p += 3 * self.inquadrata(v, vista) - 3 * bool(rio and self.dove(v, rio)[1] > 12)   # chi gioca dice "that door" di quella che vede sullo schermo; nei corridoi lunghi, di quelle vicine
            p += 4 * bool(v.get('zona') and re.search(r'\b%s\b' % re.escape(_zona_nuda(v['zona'])), n)) + 3 * bool(ultima and len(ultima) == 1 and v is not ultima[0] and self.appoggio(v) in (ultima[0], self.appoggio(ultima[0]) or 0))
            punti.append(p + (2 if self.si_vede(v, zona) else -12 if qualcuna and not proprio else 0) if zona else p)   # di due tavolini, quello che ha davanti e non quello dietro la porta, se non dice proprio quello
        alto = max(punti)
        pari = [v for v, p in zip(voci, punti) if p == alto]
        if rio and len(pari) > 1 and len({v['nome'] for v in pari}) == 1 and not self._insieme(n, pari):
            return [min(pari, key=lambda v: self.dove(v, rio)[1])]   # tutte uguali: chiedere quale non ha senso, vale la piu' vicina
        gioco = [v for v in pari if v.get('cosa')]
        return gioco if gioco and voci[0]['genere'] != 'porta' else pari   # a pari merito vale la cosa che il gioco conosce: "the papers" sono quelli del tavolo

    def _coppia(self, voci):
        """Due mobili uguali vicini, "on the right" e "on the left" della stessa cosa"""
        a, b = voci
        senza = lambda v: re.sub(r'\b(?:right|left)\b', '', v['nome'])
        return a['genere'] in APPOGGI and senza(a) == senza(b) != a['nome']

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
            d = ' (can\'t be seen from where you are now)'
        elif rio:
            s, m = self.dove(v, rio)
            s = '' if senza and s == _pieno(senza) else s
            d = ' (%s)' % ', '.join(x for x in ((s, self.passi(m), '' if 'ceiling' in v['nome'] or senza in ('alto', 'terra') else self.quota(v)) if m > .3 else ('right where you are',)) if x)
            d = '' if d == ' ()' else d
        if asciutta and v['genere'] in APPOGGI and rio and self.si_vede(v, self.zona(rio)):   # nel giro d'orizzonte: "the console table, with the gloves on it"
            q = self.sopra(v)[:4]
            return v['nome'] + d + (', with ' + ', '.join(self.senza_dove(x) for x in q) + ' on it' if q else '')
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
        """"What is behind you?": le cose da quella parte, prima le grandi e vicine. Interagibili e sfondo insieme, nello stesso modo."""
        r, zona = [], self.zona(rio)
        for v in self.voci:
            s, m = self.dove(v, rio)
            if m > 15 or not self.si_vede(v, zona):
                continue
            q = v['centro'][1]
            va = {'alto': q > 21, 'terra': q + v['mezza'][1] < 2.2, 'intorno': True}.get(verso, VERSO_EN.get(verso, verso) in s and q <= 27 and not (q + v['mezza'][1] < 2.2 and v.get('peso', 1) < 2))
            if va:
                r.append((v.get('peso', 1) * 2 - m / 3 + (s in SETTORI[::2]), v))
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
            note.append(('''There aren't any on that side, the way you're facing: they're looking through the camera. ''' if storto else '') + '''They could mean more than one of these things. Don't pick one yourself: ask them which, naming all of them by what they look like, in one sentence, without pointing out that they were vague.''')
            return r, note
        if len(c.voci) > 3:
            vicine = sorted((v for v in c.voci if rio and self.dove(v, rio)[1] <= 15 and self.si_vede(v, self.zona(rio))), key=lambda v: self.dove(v, rio)[1])   # nei corridoi lunghi "quante ne vedi?" sono quelle che ha intorno
            quante = lambda q: sum(v.get('quante', 1) for v in q)
            r.append('- %s: %s.' % ('From where you are now you see %d' % quante(vicine) if vicine and quante(vicine) < quante(c.voci) else '%d in all' % quante(c.voci), '; '.join(dict.fromkeys(self.voce(v, rio, True) for v in (vicine or c.voci)[:6]))))
        else:
            r += ['- ' + self.voce(v, rio) for v in c.voci]
        if c.assente:
            note.append('''They mention "%s": %s. Tell them so in your own way, without making anything up and without saying where it might be; if something there looks a bit like it, you can ask if that's what they mean.''' % (c.assente, _G['assenti'].get(c.nome, '''you don't see any from where you are''')))
        elif c.voci and c.azione and c.azione != 'guarda' and (c.sfondo or ordine):
            m = self.motivi(c.voci[0], c.azione, giro)
            note.append(('''They're asking for something you won't do right now. Why: ''' if ordine else 'If they want to know whether it can be done, or why not: ') + '; '.join(m) + '. Say it in your own words, starting from what you see, ' + ('gently, with no irony at all' if c.voci[0]['genere'] in SERI else 'irony is fine too') + '''. You haven't tried and you won't try: don't say you touched it, pushed it or opened it. Don't say it's useless or that it doesn't matter.''')
        elif c.voci and c.sfondo:
            note.append('''Answer with what you see from here: one specific detail and what you think of it. What isn't written you don't know.''')
        if any(v['genere'] in SERI for v in c.voci) and not any('with no irony at all' in x for x in note):   # un corpo, il sangue: anche se il gioco li conosce
            note.append('Talk about it gently, with no irony at all: someone died here.' if any(v['genere'] == 'corpo' for v in c.voci) else '''Talk about it gently, with no irony at all; who or what it came from you don't know.''')
        if c.verso and not c.nome and not c.pronome:
            if rio:
                x = self.intorno(c.verso, rio)
                r += ['- %s: %s' % ({'alto': 'Up high', 'terra': 'On the floor', 'intorno': 'Around you', 'dietro': 'Behind you', 'davanti': 'In front of you', 'destra': 'To your right', 'sinistra': 'To your left'}[c.verso], '; '.join(self.voce(v, rio, True, c.verso) for v in x) if x else 'nothing special')]
                note.append('''Say it the way you see it: two or three things, not the whole list.''')
        return r, note

    # ---------------------------------------------------------------- il controllo dopo
    PROVATO = re.compile(r"(?<!if )(?<!when )(?<!what )(?<!before )\bi (?:have |had |already |just |even |also |did |do )*(?:tried|pushed|pulled|tugged|knocked|touched|moved|shoved|opened|broke|kicked|pressed|lifted|turned (?:it |them |the \w+ )?(?:on|off))\b|(?<!if )(?<!when )\bi (?:am )?(?:pushing|pulling|trying|opening|moving|touching|pressing|climbing|knocking|turning) (?:it|them|on|to|the|at)\b|(?<!if )(?<!when )(?<!should )(?<!can )\bi (?:just )?(?:push|pull|open|move|touch|press|try|climb|knock|turn)(?: (?:on|up|onto))? (?:it|them|the|this|that|to|on)\b|\b(?:it|they|this|that) (?:will|do|does|did|would) not (?:move|budge|even open|give)\b|\bno (?:luck|dice)\b|\bnothing happen(?:s|ed)\b")
    FUORI = re.compile(r"\binteract\w*|\b(?:is|are) not (?:(?:that|very|really|so|even|all that) )?(?:important|useful)\b|\b(?:is|are) (?:unimportant|just for show|only for show)\b|\b(?:is|are|does|do) (?:no good|good for nothing|of no use|not (?:good for|do) anything)\b|\bserves? no purpose\b|\bdecorat(?:ion|ions|ive)\b|\bfake\b|\bnot (?:a )?real\b|\b(?:drawn|painted) on\b|\bbackground\b|\bnothing (?:i|you|we) can do with\b")
    NEGA = re.compile(r"\bi (?:do|can|did) not (?:\w+ )?(?:see|spot|find|have)\b(?! (?:what|where|how|if|anything|inside|behind|through|past|much|who|why|from|well)\b)[^.!?]{0,25}\b(?:%s)\b|\b(?:there|here) (?:is|are) (?:no|not (?:a|an|any)) (?:\w+ )?(?:%s)\b|\bwhich (?:\w+ )?(?:%s)\b|\bwhat (?:%s)\b")

    INUTILE = re.compile(r"\bnothing (?:here |there |in here |in there |else )?(?:\w+ly |too |very |all that |that |so )?(?:useful|important|interesting|relevant|valuable|helpful|worthwhile|worth \w+)\b|\bnothing (?:here |there |in here |in there |else )?(?:that |which )?(?:(?:i|you|we) (?:can|could|would|might) (?:\w+ )?use|(?:i|you|we) (?:\w+ )?need|(?:would|will|could|can|might|is going to) (?:\w+ )?(?:help|be (?:useful|of use|any use|any help))|helps|of (?:any )?use)\b|\b(?:do|does) not (?:think|look|seem|believe)(?: like)?(?: (?:it|that|this|they|these|those))? (?:(?:is|are|will be|would be|to be) )?(?:\w+ )?(?:useful|any use|much use|any help|much help|help(?:s|ful)?)\b|\bnot (?:much|any|of any) (?:use|help)\b|\bnever opens?\b|\bdo(?:es)? not open for any(?:one|body)\b|(?<!i am )(?<!you are )\buseless\b(?! (?:if|unless|with|at)\b)")
    CHIUSA_DA_LUI = re.compile(r"(?<!not )(?<!never )\byou (?:had |have |would have |guys )?(?:locked|shut|trapped|kept|imprisoned|jailed|were keeping|were holding) me\b(?! (?:out|company|waiting|safe|alive|going|posted|busy))|\byou (?:had |have )?put me in (?:a|the|that|this|there)(?: \w+)? ?(?:cell|there|cage|jail)?\b|\bwhere you (?:locked|kept|were keeping|put|held|had) me\b")

    NIENTE = re.compile(r"\bi (?:do|can) not (?:\w+ )?see (?:\w+ )?(?:anything|any|one|it|them|that|a thing)\b|\bi (?:do not )?see nothing\b|\bthere is (?:really |absolutely )?nothing\b|\bthere is not (?:anything|one|any)\b|\bnothing(?: (?:there|here|at all|on it|else))?(?:$| but\b)|\byou are (?:wrong|mistaken|confused|imagining|seeing things|dreaming)\b|\byou (?:must have |have )?(?:dreamed|dreamt|imagined|made)(?: it| that)?(?: up)?\b")
    RICORDO = re.compile(r"\b(?:was|were|had|used to)\b|\bremember\w*|\brecall\b|\bbefore\b|\bearlier\b|\b(?:i|we) (?:have )?(?:saw|seen|left|found)\b")
    NON_VEDE = re.compile(r"\b(?:do|can|could) not (?:\w+ )?(?:see|tell)\b|\b(?:do|would) not (?:even |really )?know\b|\b(?:have|had) not (?:\w+ )?(?:been|gone|set foot|gotten)\b|\bnever (?:been|gone|set foot)\b")

    def altrove(self, risposta, rio, stata=(), chieste=()):
        """Ha chiesto che cosa vede, e lei descrive una cosa che da li' non si vede: il nome della cosa, o None. stata = ambienti dove e' gia' stata: quelle cose le puo' ricordare ("in camera c'era..."). chieste = ambienti nominati da lui"""
        zona = self.zona(rio)
        for f in re.split(r'(?<=[.!?|])\s+', risposta) if zona else ():
            m = piatta(f)
            for k, r in self._teste(m) if not self.NON_VEDE.search(m) else ():
                q = [v for v in self.voci if re.search(r'\b%s(?!room|side|ide)' % re.escape(self._detto(m, k)[:5]), v['_detti'])]   # la parola, non la famiglia: "tazza" e "bottiglia" stanno insieme nel dizionario
                if q and not any(self.si_vede(v, zona) for v in q):
                    dove = {v.get('zona') for v in q}
                    if not (dove & set(stata) and (self.RICORDO.search(m) or dove & set(chieste))):
                        return q[0]['nome']
        return None

    def guai(self, risposta, c):
        """[(codice, nota)] da aggiungere a quelli di controlli.py. Solo quando la frase parla di una cosa della stanza e nessun ordine e' partito."""
        n, r = piatta(risposta).replace("' ", "' "), []
        dette = piatta(' '.join(f for f in re.split(r'(?<=[.!?])\s+', risposta) if not f.endswith('?')))   # "con che cosa la apro?" non dice di averlo fatto
        if c.sfondo and self.PROVATO.search(dette) and not re.search(r"\bi (?:have|did|do|will|am|can|would) not\b|\bi am not\b", dette):
            r.append(('finto', '''you haven't tried to do anything: say why you don't do it, not that you tried it.'''))
        if (c.voci or c.assente) and self.FUORI.search(n):
            r.append(('contrasto', '''don't say a thing is useless, fake or unimportant: say what you see.'''))
        elif self.INUTILE.search(n):   # anche quando non parla di una cosa precisa: "dietro di te?" - "Niente di utile."
            r.append(('contrasto', '''don't say there's nothing useful there or that something is no use: you don't know what matters. Just say what you see.'''))
        if c.dubbio and c.azione and all(v['genere'] == 'porta' for v in c.voci) and any('hallway' in v['nome'] for v in c.voci) and not re.search(r"\bcorridors?\b|\bhallways?\b|\bhall\b|\bexits?\b|\boutside\b|\bway out\b|\bout\b", n):
            r.append(('quale', 'ask them which door, and name all of them: the hallway one too.'))
        if self.CHIUSA_DA_LUI.search(n):
            r.append(('ruoli', '''it was Gino who locked you in the cell, not the operator: they got you out.'''))
        if c.voci and not c.dubbio and c.nome:
            nome = next(reg.pattern for k, _, _, reg in DIZIONARIO if k == c.nome)
            if re.search(self.NEGA.pattern % (nome, nome, nome, nome), n):
                r.append(('nega', 'that thing is there and you see it: ' + c.voci[0]['nome'] + '.'))
        if c.assente:
            p = piatta(c.assente)[:5]
            for f in re.split(r'(?<=[.!?])\s+', risposta):
                m = piatta(f)
                if p in m and not re.search(r"\b(?:do|does|did|can|could|is|are|have|would) not\b|\bnone\b|\bneither\b|\bnot even\b|\bany\b|\bwhich\b|\bwhat\b|\bmaybe\b|\bi wish\b|\bif only\b|\bwithout\b|\bnever\b|\bnowhere\b|\?|\bno (?:\w+ )?" + p, m + ('?' if f.endswith('?') else '')):
                    r.append(('inventa', '''there's nothing like that here: don't say you see it.''')); break
        return r
    @staticmethod
    def _trova(n):
        """I nomi del dizionario nella frase, nell'ordine in cui compaiono: [(chiave, riferimento, parole dette)]. Riferimento: None = e' la cosa di cui parla; 'di' (on the table, cell door) o 'vicino' (next to the table) = dice solo dov'e' o di che e'"""
        via = lambda m: '#' * len(m.group(0))
        pulita = NON_NOMI.sub(via, n)
        dove = _VERBO_CON.sub(via, pulita)
        t = sorted((m.start(), -len(m.group(0)), k, m.group(0)) for k, _, _, reg in DIZIONARIO for m in reg.finditer(pulita) if m.group(0))
        r, fine, da = [], -1, 0
        for i, meno, k, detta in t:
            if i < fine:   # "phone" dentro "cell phone" no
                continue
            m = RIFERIMENTO.search(dove[:i])
            rif = m and ('vicino' if _VICINO.search(m.group(0)) else 'di')
            in_mezzo = n[fine:i] if r else None
            if r and re.fullmatch(r"(?: s)? ", in_mezzo):   # attaccati: "cell door", "the bed s pillow"
                if k == 'porta' and r[-1][0] in ATTACCATI:
                    fine = i - meno
                    continue
                k0, rif0, d0 = r[-1]
                r[-1] = (k0, 'di', d0); rif = rif0
            elif r and not rif and re.fullmatch(r" (?:leading |that leads |going |that goes )?(?:to|at|for)(?: %s)* " % _AGG, in_mezzo) and not re.search(r"\bfrom\b[^#]*$", n[:da]):   # "the door to the cells"
                rif = 'di'
            r.append((k, rif or None, detta)); fine, da = i - meno, i
        return r


# ==================================================================== i punti d'aggancio (LEGGIMI.md). controlli, conferme, stanza_sim si importano dentro le funzioni: scena carica questo file mentre si sta ancora leggendo
_stanze = {}
CURVE, RAGGIO = {61, 62, 68, 77, 78, 79, 80, 88}, 729.5   # i corridoi lungo l'anello: spazio.json e la posizione di Rio sono raddrizzati (z = quanto si e' avanti nel corridoio), telecamera e "guarda" no. Stessa formula di basi/percezione/dati3d/pezzi.py
FISICHE = {'sali', 'spingi', 'rompi', 'bussa', 'sdraiati', 'lancia', 'pulisci', 'chiudi', 'spegni', 'mangia'}   # mosse che il gioco ha solo dove l'elenco della stanza le nomina
REGOLE = (("If it isn't written, it isn't there: don't make up objects",
           "If something isn't written anywhere, you don't see it: say you don't see it, don't say it isn't there. Don't make up objects"),
          ("If what they ask isn't on the list, or it's silly or dangerous, say in your own words why you won't.",
           "If what they ask isn't on the list, or it's silly or dangerous, you don't do it: give the real reason, the one a person in that room would give (what the thing is like, what you know how to do, what you'd be risking), never just \"I can't\". And don't let on whether something matters or not: to you they're all real things."))
RITOCCHI = (('; the door to them is open', '; the door to them slides open by itself when you get there'), (' At a glance, nothing you really need.', ''), (' Ordinary, they can be moved; moving them does no good.', ' Ordinary, they can be moved.'), (': nothing useful.', '.'), (': just furniture.', '.'))   # frasi dei pacchetti scritte a mano: una sbagliata, le altre dicono che cosa non conta, e il controllo dopo le butterebbe


def spazio(n=None):
    """Le cose della stanza n (senza numero: quella di adesso), o None se la stanza non ha ancora il suo elenco"""
    f = os.path.join(scena.STANZE, '%03d' % (S.SCENA if n is None else n), 'spazio.json')
    if f not in _stanze:
        _stanze[f] = Spazio(f) if DIZIONARIO and os.path.exists(f) else None
    return _stanze[f]


def di_la(flag, luogo=None):
    """La camera e' dietro una porta che si apre quando ci entra (spazio.json lo sa dallo stato della porta): prima, se di la' ci sia qualcuno lei non lo sa. Uguale in tutte le camere."""
    s = spazio()
    if not s or luogo in s.posti and s.zona_posto(luogo) not in ('living room', 'entrance'):
        return ''
    for v in s.tutte:
        if v['genere'] == 'porta' and 'between the living room and the bedroom' in v['nome']:
            for x in v.get('stati') or ():
                f = [int(k) for k in (x.get('se') or {})]
                if len(f) == 1 and f[0] not in flag:
                    return '''You haven't been in the bedroom or the bathroom yet: whether there's anyone in there, or anything on the floor, you don't know, and you don't say that nobody's there.'''
    return ''


def _nel(z):
    return z if re.match(r"(?:in|at|on|by|near|outside|inside|upstairs|downstairs)\b", z) else 'at the ' + z if z.endswith('entrance') else 'in the ' + z


def _zona(stanza, s=None):
    """L'ambiente dov'e' adesso: quello della posizione mandata dal gioco, se no quello del posto davanti a cui sta"""
    s = s or spazio()
    if not s or not s.zone:
        return None
    qui, posto = getattr(stanza, 'ambiente', None), s.zona_posto(stanza.luogo)
    return qui or posto if getattr(stanza, 'ambiente_a', None) == stanza.luogo else posto or qui   # la situazione preparata prima che arrivi: vale il posto dove sta andando


def _passata(s, flag):
    """La porta fra soggiorno e camera e' gia' stata aperta: di la' c'e' stata"""
    return {'bedroom', 'living room'} if 'bedroom' in {z[0] for z in s.zone} and any('between the living room and the bedroom' in v['nome'] and v.get('stati') for v in s.tutte) and not di_la(flag) else set()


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
    if 'upstairs' in zona and 'downstairs' in c['nome'] or 'downstairs' in zona and 'upstairs' in c['nome']:
        return 'ricorda' if any(('downstairs' in zona) == ('upstairs' in z) for z in _stata(stanza, s) if 'upstairs' in z or 'downstairs' in z) else ''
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
    r = ['''Right now you're %s: you only see what's here.''' % _nel(zona)]
    prima = [z for z in chiuse if z in stata]
    mai = [z for z in chiuse if z not in stata and not (z in ('bedroom', 'bathroom') and di_la(stanza.flag, stanza.luogo))]   # di quelle lo dice gia' di_la()
    if prima:
        r.append('''What's %s you can't see from here, there's a wall or a door in between: you've already been there, so you can only remember it, and you say it as a memory ("%s there was...").''' % (' and '.join(map(_nel, prima)), _nel(prima[0])))
    if mai:
        r.append('''You haven't been there yet, and from here you can't see what's there: %s. Don't talk about what's in there.''' % ', '.join(map(_nel, mai)))
    if len(r) == 1:
        r[0] = r[0][:-1] + ''', because the door is closed. Don't talk about what's on the other side.'''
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
    return testo + '\n- The rest: ' + s.fisso() if s else None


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
    if puntate and re.search(r"\b(?:this|these)\b", n):   # "e questo?": la indica adesso, qualunque cosa si dicesse prima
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
    """"Open the door", "go to the door", "no, open the door": senza dire quale"""
    return not re.search(r"\b(?:that|this|those|these|other|another)\b", n) and not (set(n.split()) - set("open opening try trying to can could would will you go going walk run get come head check look at the a an toward towards over near by up come on ok okay all right alright yes yeah no rio door doors and but so well then now please just use for me let us it".split()))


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
    return any(c == x and (q == azione or azione[:6] == 'guarda' and q in ('guarda', 'sotto', 'dentro')) for c, q in S.ORDINE_DI.values())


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
    if aspetta and conferme.risposta(frase, rio.conferma['unita'][0]['voce'] if rio.conferma else 'go out to the hallway', bool(rio.chiesta_uscita), rio.sicurezza) in ('si', 'dubbio'):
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
        if altre and fuori and qui and not any(s.inquadrata(v, vista) or s.dove(v, qui)[0].startswith('in front') for v in fuori):   # sullo schermo ci sono altre porte e quella per uscire no: chiede quale, uscita compresa
            c = Capito(voci=altre + fuori, nome='porta', azione=c.azione, dubbio=True)
        else:   # e' li' davanti, o non se ne vedono altre, o non si sa: come sempre, "Esco?"
            c = Capito()
    elif c.dubbio and c.azione and all(v['genere'] == 'porta' for v in c.voci) and controlli.uscita_chiara(intesa):   # "apri la porta ed esci": quale lo dice gia', e' quella per uscire. "Esco?"
        c = Capito()
    if c.pronome and c.voci and all(v['genere'] == 'porta' for v in c.voci) and re.search(r"\bcorridors?\b|\bhallways?\b|\bhall\b|\bexits?\b|\boutside\b|\bway out\b|\b(?:go|goes|get|gets|lead|leads|going|leading) out\b|\bleave\b", n):   # "Quale?" - "Quella del corridoio."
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
    """"The chair, by the table" -> "the chair" """
    t = c['nome'].split(',')[0].split(' (')[0]
    return t[0].lower() + t[1:] if re.match(r"(?:The|An?|Your|Some|One|Two|Three|Four|Five|Six|First|Second|Third|Last)\b", t) else t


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
        if posti.get(c['id'], {}).get('tipo') == 'passaggio' and zona in ('living room', 'entrance', 'bedroom', 'in front of the bathroom', 'bathroom'):
            if s.zona_posto(_luogo_di(c)) == ('living room' if zona == 'entrance' else 'bedroom' if zona != 'living room' else zona) or c['id'] == 'the_next_room':
                continue   # il soggiorno, quando e' in soggiorno
            r.append((c, 'the door to ' + re.sub(r'(?!)', "dell'", re.sub(r'(?!)', 'del ', re.sub(r'(?!)', 'della ', _nome(c))))))
        elif da_qui(st, c) != 'vede':
            continue
        else:
            r.append((c, {'piani': 'the stairs to the other floor'}.get(c['id'], _nome(c))))
    r = [x for x in r if not x[1].startswith('the door to the living room') or zona != 'living room']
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
                if e.startswith('go to '):
                    visti.add(o)
    return r


def da_prendere(rio, s, n, frase, qui):
    """"Raccogli la capsula": la voce che la prende; '' se da qui non ne vede nessuna (e allora chiede dove); None = non parla di questo."""
    m = next((q for q in re.split(r'[,.;:!]+', rio._orecchio(frase)[0]) if RACCOGLI.match(piatta(q))), None)
    if not m or re.search(r"\bnot\b|\bnever\b", n) or DI_SUO.search(n) or '?' in frase and not re.match(r"(?:(?:rio|and|but|ok|okay|hey|so) )*(?:can|could|would|will) you\b", piatta(m)):
        return None
    import controlli
    cura = bool(CURE.search(n))
    if controlli.classe(rio._orecchio(frase)[0], False) == 'racconta':
        return None
    if not cura and not COSA_LI.search(n):
        # "raccogli le razioni": per il gioco si dice "prendi le razioni"
        q = [] if re.search(r"\btake\b|\bget\b", piatta(m)) or rio.in_lista else [e for e, (c, v) in S.ORDINE_DI.items() if v == 'prendi' and any(x['id'] == c and rio.stanza.visibile(x) and re.search(x['parole'], piatta(m)) for x in S.COSE)]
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
        if d <= (4 if e.startswith('go to ') else 9):
            viste.append((d, e))
    if viste and not (altra and not cura):
        return min(viste)[1]
    if not cura:
        return None
    if re.match(r"(?:(?:rio|come on|ok|okay|so|please|now) )*(?:take|use|have|get) (?:an?|one|another) (?:heal(?:ing)? )?(?:capsules?|cure|medicine|meds|pill)(?: please| rio| now)*$", piatta(m)) and not dette:
        return None   # "prendi una capsula", e intorno non ce n'e': vuol dire curarsi, come prima
    return ''


COMANDO = re.compile(r"(?:(?:rio|ok|okay|so|and|but|come on|now|then|well|all right|alright|please|just|try to|try and|go ahead and|(?:can|could|would|will) you) )*(?:go|walk|run|head|move|step|come|get|approach|stand|look at yourself)\b")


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
    if not comanda or re.search(r"\bnot\b|\bnever\b", n) or not (c.azione == 'avvicinati' or re.search(r"\blook at yourself\b", n) or scelta and c.azione == 'guarda'):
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
            davanti = ['Right in front of you: %s.' % ', '.join(mie)]
            return davanti + (righe if cose else [x[2:] for x in s.righe(c, qui)[0]] + righe)
    if cose and not c.sfondo and not _misto(c):   # la cosa interagibile ha gia' la sua scheda: qui si aggiunge solo dove sta
        n = piatta(frase)
        piu = ['%s.%s' % (v['nome'], s.cose_sopra(v)) for v in c.voci[:2] if s.sopra(v)] if c.azione in (None, 'guarda', 'avvicinati') else []   # che cosa c'e' sopra lo dicono i dati, non la scheda scritta a mano
        piu += [s.voce(v, qui) for v in c.voci[:2] if not any(re.search(q['parole'], piatta(v['nome'].split(' on ')[0])) for q in cose)]   # il biglietto che per il gioco e' "il comodino"
        piu += [x[2:] for x in _che_vede_lui(s, c, n, qui)[0]]
        if not qui or not re.search(r"\bwhere\w*|\bhow far\b|\bfar\b|\bnear\w*|\bclose\w*|\bwhich (?:side|way)\b", n):
            return piu + righe if piu else None
        return piu + ['''%s: right now it's %s.''' % (v['nome'], ', '.join((lambda x: (x[0], s.passi(x[1])))(s.dove(v, qui)))) for v in c.voci[:2]] + righe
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
    if QUALCOSA.search(n) and (lui or re.search(r"\b(?:on|on top of|under|underneath|behind|inside|in|next to|beside|by)\b", n)):
        if not s.sopra(w) or re.search(r"\b(?:under|underneath|behind|inside|in)\b", n):
            for x in s.voci:
                if x is not w and x['genere'] == w['genere'] and x['genere'] in APPOGGI and s.si_vede(x, zona) and s._fra(x, w) < 45 and s.sopra(x):
                    righe.append('- Close by: %s.%s' % (x['nome'], s.cose_sopra(x)))
            note.append('''On the screen they can see something right there. Don't tell them there's nothing and they're wrong: say what you see around there, or that you can't see that spot well from where you are.''')
        else:
            note.append('''They see something on it, and it's there: tell them what.''')
    elif lui and not PER_CASO.search(n):   # "c'e' per caso un tesserino?" e' una domanda, non dice che lo vede
        note.append('''They say they see it, and they're right: it's there and you see it too. Say so, with one detail.''')
    elif SU.search(n) and any(map(s.sopra, c.voci)):
        note.append('''What's on it is what's written after "On it": name all of it, saying where if there are two pieces of furniture. Don't add anything else.''')
    return righe, note


def note(rio, righe, frase, k):
    c, s = _occhi(rio), spazio()
    if not s:
        return None
    if c.raccogli == '':
        return ['''They want you to pick up a capsule or some medicine that's lying around. You don't see any from where you are: tell them you don't see it and ask them where they see it, on what or near what. Don't use one of yours, don't say you're healing yourself and don't say there aren't any here.'''] + righe
    if c.usabili:
        rio.controlli.elenco = True
        return ['''They're asking what the two of you can do something with here. Around you, from where you are now, you can get to: %s. Say ALL of them, calling them that, in one or two casual sentences, mixed however they come to you%s. Which of these things matter you don't know and you don't say. Never "I don't know", never just "yes".''' % ('; '.join(c.usabili), ', and you can throw in ' + ' or '.join(c.arredo) if c.arredo else '')] + [x for x in righe if not x.startswith(('What exactly is behind you', '''You can't tell which thing'''))]
    qui = _dove(rio, s)
    if qui:
        righe = [x for x in righe if not x.startswith('What exactly is behind you')]   # adesso si sa
    if not (c.voci or c.assente or c.verso):
        return righe
    righe = [x for x in righe if not x.startswith(('''You can't tell which thing they mean''', 'Here you can tell a story') if c.dubbio else '''You can't tell which thing they mean''')]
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
        piu.append('''You're already right next to it: you don't need to move. Tell them so in a few words and say what you see there.''')
    if c.verso and qui:
        piu.append('''Only talk about what's written in that line: you can't see the rest of the place from here.''' if s.zone else '')
    n_ = piatta(frase).replace("'", ' ')   # "quello con i guanti": la cosa sopra il mobile l'ha detta lui per nome, si parla di quella e non di un'altra li' vicino
    detta = [(v, w) for w in c.voci[:2] for v in s.sopra(w) if (q := SENZA_ART.sub('', piatta(s.senza_dove(v))).split()) and len(q[0]) > 3 and re.search(r'\b%s' % re.escape(q[0][:max(4, len(q[0]) - 1)]), n_)] if not c.dubbio and not c.assente else []
    if len(detta) == 1:
        piu = piu + ['''They named exactly this: %s (%s), on %s. Talk about that, name it, and don't mix it up with other things around there.''' % (s.senza_dove(detta[0][0]), detta[0][0]['aspetto'].split(':')[0], detta[0][1]['nome'])]
    return [x for x in s.righe(Capito(**dict(c.__dict__, azione=None)) if vicina_ else c, qui, volte, c.ordina)[1] + piu if x] + righe


def problemi(rio, trovati, x, frase):
    s = spazio()
    if x['dico'] and not x.get('ordini') and getattr(rio, 'diario', None):
        import diario
        if diario.NEGA_DETTO.search(piatta(x['dico'])) and (q := rio.diario.detto_prima(frase)):
            trovati = trovati + [('nega', 'you really did say those words, a little while ago: reread the memories above and answer with those.')]
    if not s or x.get('ordini') or not x['dico']:
        return trovati
    gia = {c for c, _ in trovati}
    c, qui, n, r = _occhi(rio), _dove(rio, s), piatta(frase), []
    if c.voci and not c.dubbio and (not qui or s.si_vede(c.voci[0], s.zona(qui))) and s.NIENTE.search(piatta(x['dico'])) and (VEDE_LUI.search(n) or not c.azione and SU.search(n) and any(map(s.sopra, c.voci))):
        sotto = QUALCOSA.search(n) and not s.sopra(c.voci[0])
        r.append(('nega', '''they see something there: don't tell them there's nothing. Say what you see around it, or that you can't see it well from where you are.''' if sotto else 'that thing is there and you see it: %s.%s' % (c.voci[0]['nome'], s.cose_sopra(c.voci[0]))))
    if c.usabili:
        manca = mancano(c.usabili, x['dico'])
        return [q for q in trovati if q[0] != 'indizio' or s.INUTILE.search(piatta(x['dico']))] + ([('elenco', 'these are missing, say them along with the others: %s.' % ', '.join(manca))] if manca else [])
    if c.raccogli == '' and re.search(r"\bi (?:am|will|just)? ?(?:heal|healing|healed|patch|patching|patched)\b|\b(?:i will|i am going to|let me) (?:use|take) (?:it|one)\b|\bi (?:have |just )?(?:used|took|taken|grabbed|picked|got)\b|\bthere (?:is|are) (?:no|not|none)\b", piatta(x['dico'])):
        r.append(('finto', '''you didn't heal yourself and you didn't pick anything up: just say you don't see it from here and ask where it is.'''))
    if not c.voci and not c.assente and qui and s.zone and (c.verso or re.search(r"\bsee\w*|\brooms?\b|\bhere\b|\baround\b|\bthere (?:is|are)\b|\b(?:is|are) there\b", n)):
        q = s.altrove(x['dico'], qui, _stata(rio.stanza, s), [z[0] for z in s.zone if re.search(r'\b' + _zona_nuda(z[0]) + r'\b|\0%s' % re.escape(piatta(z[0]).split()[-1]), n) and z[0] != s.zona(qui)])
        if q:
            r.append(('altrove', '''it can't be seen from where you are now (%s): only talk about what's around you, written next to what they said.''' % q))
    return trovati + [q for q in r + s.guai(x['dico'], c) if q[0] not in gia]


def mancano(nomi, detto):
    """Quali di quelle cose non ha nominato. Con lo stesso nome ("case one", "case two") basta il nome"""
    n, r = piatta(detto), []
    nudo = lambda t: re.sub(r" (?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)$", '', SENZA_ART.sub('', piatta(t)))
    capo = lambda t: next((_capo(d) for _, rif, d in Spazio._trova(nudo(t)) if not rif), '') or _capo(re.split(r" (?:on|in|to|of|by|at|for|with|from|under|next|near|behind) ", nudo(t))[0])
    for t in nomi:
        w = capo(t)
        k = w[:max(3, len(w) - 1)] if len(w) > 4 else w
        propria = [x for x in nudo(t).split() if len(x) > 2 and x not in COMUNI and _radice(x) != w] if sum(capo(y) == w for y in nomi) == 2 else []   # "the hallway door" e "the door to the bedroom": tutte e due
        if not re.search(r"\b%s" % re.escape(k), n) or propria and not any(x[:5] in n for x in propria):
            r.append(t)
    return r


def riserva(rio, testo):
    """Il modello non e' riuscito a chiedere quale porta: lo chiede il programma, nominandole tutte. Lo stesso per l'elenco delle cose che si possono usare"""
    c = _occhi(rio)
    if c.usabili:
        q = list(c.usabili)
        q[1:1] = c.arredo[:1]   # in mezzo
        t = ', '.join(q[:-1]) + ' and ' + q[-1] if len(q) > 1 else q[0]
        return rio.caso.choice(('''Okay, within reach I've got %s. You tell me where to start.''', '''Let's see: %s. You pick.''', '''There's %s here. You tell me.''')) % t
    if c.raccogli == '':
        return '''I don't see it from here. Where do you see it? Near what?'''
    if not (c.dubbio and c.azione and c.voci and all(v['genere'] == 'porta' for v in c.voci)):
        return None
    q = list(dict.fromkeys(re.sub(r'(?!)', 'the one', v['nome']) for v in c.voci))[:4]
    return 'Which door? ' + (', '.join(q[:-1]) + ' or ' + q[-1]).capitalize() + '?' if len(q) > 1 else None


def dopo(rio, r):
    """Vale piu' quello che ha detto lui, poi quello che ha nominato lei"""
    c, s = _occhi(rio), spazio()
    if not s:
        return None
    from stanza_sim import Stanza
    r['occhi'] = {'voci': [v['id'] for v in c.voci], 'azione': c.azione, 'sfondo': c.sfondo, 'dubbio': c.dubbio, 'assente': c.assente, 'verso': c.verso}   # per le prove
    x = None
    if c.raccogli and not c.raccogli.startswith('take') and rio.conferma and not r['ordini']:   # l'ordine del gioco e' "guarda le razioni", lui ha detto "prendi la capsula"
        r['dice'] = rio.caso.choice(('So, should I take it?', 'Want me to go get it?', 'Should I pick it up?'))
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
    return (_curvo(p) if s.scena in CURVE else p) if qui and s.si_vede(c.voci[0], s.zona(qui)) and s.dove(c.voci[0], qui)[0] != 'behind you' else None
