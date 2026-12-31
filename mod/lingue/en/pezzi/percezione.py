from detto import contrazioni
# ---- INGLESE. Le espressioni vedono solo forme sciolte ("do not", "is"), minuscole, senza apostrofi ("guard s note").
# In inglese il nome vero e' l'ultimo di quelli attaccati ("cell door" e' una porta), e il plurale si vede dalla parola, non dall'articolo: _trova, _radice, _plurale.
PLURALI = {'shelves': 'shelf', 'leaves': 'leaf', 'knives': 'knife', 'loaves': 'loaf', 'men': 'man', 'women': 'woman', 'mice': 'mouse', 'glasses': 'glass', 'dresses': 'dress', 'mattresses': 'mattress', 'sunglasses': 'sunglasses', 'stairs': 'stairs', 'clothes': 'clothes'}
SINONIMI = [set(x.split()) for x in ('sofa couch', 'trash garbage waste rubbish', 'tv television', 'picture painting', 'phone telephone', 'pc computer', 'closet wardrobe', 'rug carpet', 'cup mug', 'lamp light', 'bookshelf bookcase', 'armchair chair', 'corpse body', 'paper document', 'faucet tap', 'fridge refrigerator', 'pouf ottoman', 'nightstand bedside', 'dresser bureau')]   # chi gioca le chiama in tutti e due i modi
VERSO_EN = {'davanti': 'in front', 'dietro': 'behind', 'destra': 'right', 'sinistra': 'left'}
VERBI_EN = {'sali': r"(?:climb|get on|go up)\b", 'spingi': r"(?:push|shove)\b", 'rompi': r"(?:break|smash)\b", 'bussa': r"knock\b", 'sdraiati': r"(?:lie|get in bed)\b", 'lancia': r"throw\b", 'pulisci': r"clean\b", 'chiudi': r"(?:close|shut|put the toilet lid)\b", 'spegni': r"turn off\b", 'mangia': r"eat\b"}   # come sono scritte le mosse FISICHE nelle voci dell'elenco
LO_STESSO = {'bicchiere': ('vetrata', 'finestra', 'roba', 'vetrina'), 'vetrina': ('scatola', 'contenitore'), 'scatola': ('vetrina',), 'pavimento': ('tappeto',), 'tappeto': ('pavimento',), 'schermo': ('schermino',), 'schermino': ('schermo',), 'armadio': ('scaffale', 'cabina'), 'cabina': ('armadio',), 'scaffale': ('tavolo', 'armadio'), 'tavolo': ('scrivania', 'scaffale'), 'foglio': ('scritto', 'cartello', 'rivista'), 'scritto': ('foglio',), 'pannello': ('schermino', 'vetrata'), 'macchina': ('pannello', 'schermo'),
              'griglia': ('macchina', 'cancello'), 'cancello': ('porta', 'serranda'), 'cella': ('cancello',), 'barra': ('cancello',), 'luce': ('interruttore',), 'arma': ('attrezzo',), 'medicina': ('bicchiere',), 'bevanda': ('macchina', 'bicchiere'), 'estintore': ('barra',)}   # la stessa parola inglese copre piu' voci del dizionario ("glass", "case", "cabinet"): se della prima qui non c'e' niente, si prova con queste
ATTACCATI = {'armadio', 'cassaforte', 'vetrina', 'macchina', 'cassetto', 'cestino', 'scatola'}   # "the locker door" e' l'armadietto
_AGG = r"(?:the|a|an|that|this|those|these|your|my|his|her|its|their|some|any|all|both|one|two|three|four|other|first|second|third|last|left|right|middle|center|far|back|front|big|large|little|small|tiny|round|long|tall|old|new|broken|open|closed|locked|empty|red|green|blue|white|black|gr[ae]y|yellow|brown|orange|pink|glass|metal|wooden|wood|cardboard|sliding)"
# il verbo si porta via la preposizione: "turn on the lamp", "look at the table" non dicono dove
_VERBO_CON = re.compile(r"\b(?:turn|switch|power|put|flip|try|get|hop|climb|jump|sit|lie|lay|step|stand|shoot|fire|knock|bang|lean|press|push|pull|hold|come|go|walk|move|take|break|bust|crawl|feel|spray)(?:ing|ting)? (?:on|off|in|into|inside|through|over|by|from|around)\b(?! (?:top|front)\b)|\bsearch through\b|\bin front of you\b|\b(?:right )?next to you\b|\b(?:near|by|behind|around|beside|over) you\b")
RIFERIMENTO = re.compile(r"\b(?:next to|close to|closer to|nearest to|nearest|near|beside|by|in front of|across from|opposite|facing|above|over|below|under|underneath|beneath|behind|around|between|past|beyond|toward|towards|against|along|on top of|on|onto|in|inside|into|inside of|in the (?:middle|back|corner) of|of|with|without|from|off|through)(?: %s)*\s*$" % _AGG)
_VICINO = re.compile(r"\b(?:next to|close|closer|nearest|near|beside|by|front of|across|opposite|facing|behind|around|between|past|beyond|toward|towards|against|along)\b")
_CORPI = r"(?<!man )(?<!woman )(?<!guy )(?<!person )(?<!guard )(?<!body )(?<!lying )(?<!people )"
# parole che qui non sono cose: "light it", "in case", "the second floor", "on my screen"
NON_NOMI = re.compile(_CORPI + r"\bon (?:the )?(?:floor|ground)\b|\blight (?=(?:it|them|up (?:the|it|that|a)|metal|blue|green|gr[ae]y|brown|yellow|pink|purple|colored|wood|weight|as)\b)|\b(?:in|bring to) (?:the )?light\b|\bin (?:any |that |this |your |my |either )?case\b|\bcase closed\b|\b(?:open|under|cease) fire\b|\bfire away\b|\bwater (?=(?:the|that|those|them)\b)|\b(?:take|have|grab) a seat\b|\bseat of\b|\b(?:take|took|get|getting) (?:a|the|your|my) (?:picture|photo|shower|bath)\b|\bthe big picture\b|\b(?:any |no )?signs? of\b|\blike an? \w+"
                      r"|\b(?:first|second|third|fourth|ground|top|next|upper|lower|which|what|this|that|another|other|same|whole) floor\b|\bfans? of\b|\b(?:go|going|went) to bed\b|\b(?:on|from|in|at)? ?my (?:own )?(?:\w+ )?(?:screens?|monitors?|computers?|cameras?|panels?|console|desk|end)\b|\bin any window\b|\bplant (?=(?:a|it|the)\b)|\b(?:save|write|wrote) (?:the )?date\b|\bbreak ?rooms?\b|\bwash ?rooms?\b|\bshower ?rooms?\b|\bcontrol rooms?\b|\bout of the box\b|\bon the (?:same )?page\b|\bpage (?=(?:me|him|her)\b)|\bbook (?=(?:a|me)\b)|\bbar(?=red\b)|\bcan you box\b|\bfile (?=(?:a|it)\b)")
_PREMESSA = r"(?:(?:rio|ok|okay|hey|so|and|but|well|now|then|listen|all right|alright|tell me|please|just|can you tell me|look) )*"
_LI_ATTORNO = r"(?:here|there|in here|in there|over there|from here|from there|right now|now|inside|around|around here|around there|around you|nearby|(?:in|inside|of|around) (?:the|this|that|your) (?:room|bedroom|area|place|cell)|where you are|from where you are|from where you are standing|at the moment)"
_FARE = r"(?:use|touch|take|examine|look at|check|check out|operate|open|pick up|grab|inspect|search|handle|get|reach|work with|mess with)"
_POSSO = r"(?:(?:can|could|may|might) (?:you|we|i)(?: actually| really)?|(?:are|am) (?:you|we|i) able to|(?:do|have) (?:you|we) (?:got|have) to|is there to|is there (?:that )?(?:you|we|i) can)"
_USABILI = re.compile(r"\b(?:what|which|anything|something|everything|things?|objects?|items?|stuff)\b(?: \w+){0,6} interact(?:ing|ed|ive)?\b|^" + _PREMESSA + r"can (?:you|we|i) interact(?: with (?:anything|something|things))?(?: " + _LI_ATTORNO + r")*$"
                     r"|\b(?:what|which)(?: else)?(?: (?:things?|objects?|items?|stuff|ones?|of those|of these|of them))?(?: " + _LI_ATTORNO + r")? " + _POSSO + r" (?:actually )?" + _FARE + r"(?: " + _LI_ATTORNO + r")*(?: rio| operator)?$"
                     r"|\bwhat(?: else)? " + _POSSO + r" do (?:\w+ )?" + _LI_ATTORNO + r"\b(?! (?:to|with|about)\b)|\bwhat(?: else)? (?:in )?(?:here|there) (?:can|could) (?:you|we|i) do\b"
                     r"|\b(?:anything|something)(?: (?:else|useful|interesting))*(?: " + _LI_ATTORNO + r")? (?:that )?(?:you|we|i) (?:can|could) (?:actually )?" + _FARE + r"(?: " + _LI_ATTORNO + r")*(?: rio)?$|\bwhat is (?:there )?(?:usable|useful to use)\b|\busable (?:things?|objects?|items?)\b")
VERSI = [(k, re.compile(v)) for k, v in (
    ('dietro', r"\bbehind you\b|\bat your back\b|\bbehind$|^(?:and |what about )?behind\b(?! (?:the|that|this|those|a|it)\b)|\b(?:turn|turned|turning) around\b|\bover your shoulder\b"),
    ('davanti', r"\bin front of you\b|(?<!go )(?<!right )\bahead of you\b|\bfacing you\b|\byou (?:are )?facing\b|\bin front$|\bstraight ahead$"),
    ('destra', r"\b(?:to|on|at|from) (?:the|your) (?:far )?right\b(?! (?:time|place|moment|track|way)\b)|\byour right\b(?! mind\b)|\bright (?:hand )?side\b|^(?:and |the )?right$|\b(?:go|turn|look|move) (?:to the )?right$|\bthe one on the right\b"),
    ('sinistra', r"\b(?:to|on|at|from) (?:the|your) (?:far )?left\b|\byour left\b|\bleft (?:hand )?side\b|^(?:and |the )?left$|\b(?:go|turn|look|move) (?:to the )?left$|\bthe one on the left\b"),
    ('alto', r"\bup (?:high|there|above)\b|\bhigh up\b|\b(?:on|at|from) the ceiling\b|\babove you\b|\boverhead\b|\b(?:over|above) your head\b|\blook up\b"),
    ('terra', r"\b(?:on|at) the (?:floor|ground)\b|\bdown (?:low|there)\b|\b(?:at|by|near) your feet\b|\blook down\b"),
    ('intorno', r"\baround (?:you|here|there)\b|\bsurround\w*|\bnearby\b|\blook around\b|\bwhat is (?:in|inside) (?:this|that|the|your) room\b|^" + _PREMESSA + r"what (?:else )?(?:(?:do|can|did) you see|are you seeing|you see|you can see)(?: (?:rio|exactly|so far|around|for me|operator|interesting|in front of you|" + _LI_ATTORNO[3:-1] + r"))*$|\bwhat (?:else )?(?:do|can) you see (?:in (?:the|this|that)|here|around|there)\b(?! (?:\w+ )?(?:pockets?|bags?|hands?|pictures?|photos?|mirrors?|distance)\b)"
                r"|\b(?:do|can) you see anything(?: (?:else|interesting|useful|rio|" + _LI_ATTORNO[3:-1] + r"))*$|\bwhat (?:else )?is (?:there|here|in there|in here|over there|around)(?: (?:rio|inside|around|now|with you))*$|\bdescribe (?:the|this|that|your) (?:\w+ )?(?:room|surroundings|place|area)\b|\bwhat (?:is|does) (?:the|this|that|your) (?:room|place) (?:like|look like)\b|" + _USABILI.pattern))]
USABILI = _USABILI
_QUALE = r"(?:that|this|those|these|the|the other|that other|the first|the second|the last|the left|the right|the middle|the \w+)"
_UNO = re.compile(r"\b(?:that|this|the|the \w+|the \w+ \w+) ones?\b|\b(?:that|this|those|these)\b(?= (?:on|in|next|near|by|behind|under|over|with|without|from|there|inside|up)\b|$)")   # sta per una cosa: "the one by the door", "what is that on the table"
_UNO_CON = re.compile(r"\bones? (?:with|without|of|on|in|next|near|by|over|under|behind|that|to|from)\b|\b(?:that|this) (?:thing )?(?:with|next|near|by|under|behind)\b")
DEITTICO = re.compile(r"\b" + _QUALE + r" ones?\b(?! (?:time|day|who|thing)\b)|\b(?:that|this|those|these) (?:thing|things|stuff)\b(?! (?:you said|about)\b)|\bwhat (?:is|are) (?:that|this|those|these|it|they)\b(?= (?:thing|one|over|on|in|next|there|by|near|for|behind|under|like|made|stuff|rio|then|exactly)\b|$)|\b(?:what|how) about (?:that|this|it|them|those|these)\b(?: one)?$|\b(?:look at|see|check|describe|and) (?:that|this|those|these)\b(?: there| over there)?$|\bback there$|\bwhere (?:does|do) (?:it|that|this|they) (?:lead|go)\b|\bwhat (?:does|do) (?:it|that|this|they) (?:say|do|look like)\b|\bwhat is (?:it|that|this) (?:for|like|made of)\b|\bwhat is (?:behind|inside|in|on|under|written on) (?:it|that|them|there)\b|\bwhat is (?:inside|written)$|\bthe other$|^(?:and |but )?why(?: not)?$")
SU = re.compile(r"\bon (?:top of )?(?!(?:the |your |its )?(?:left|right|far|other|floor|ground|side|sides|top|bottom|way|end|and|but|or|it|them)\b)")
SENZA_ART = re.compile(r"^(?:(?:the|a|an|one|two|three|four|some|your|that|this)\s+)+")
PER_CASO = re.compile(r"\b(?:is|are) there\b|\bby any chance\b")
ALTRO = re.compile(r"\b(?:an)?other\b(?! (?:thing|things|time|times|day|night|rooms?|side|way|ways|people|than|half|end|words?|hand|question)\b)")   # "the other nightstand", "there is another nightstand"
VEDE_LUI = re.compile(r"(?<!what )(?<!as )(?<!not )\bi (?:can |could |do |clearly |still |also |think i |just )*(?:see|saw)\b(?= \w)(?! (?:what|why|how|where|that you|your point|you are|you have)\b)|\bi am (?:seeing|looking at)\b|\b(?:do|can) not you see\b|\byou (?:do|can) not see (?:it|that|them|him|her)\b|^(?:(?:but|and|look|rio|sorry|no|hey|wait|yes) )*(?:over there |right there )?there (?:is|are)\b(?! (?:someone|somebody|some|another|other|others|no|nothing|nobody|not|only|a way)\b)")   # racconta che cosa vede sullo schermo. "I see." vuol dire ho capito
QUALCOSA = re.compile(r"\b(?:something|some things?|some stuff|an object|stuff|a thing|things)\b")
# "pick up the capsule", "take what is on the rations": un ordine detto a lei, non "you took", non "I take"
RACCOGLI = re.compile(r"^(?:(?:rio|come on|ok|okay|all right|alright|so|and|but|yes|yeah|no|now|then|hey|listen|well|good|please|first|just|quick|quickly|let us|meanwhile) )*(?:(?:(?:can|could|would|will) you|you (?:can|could|should|must|have to|need to|got to|have got to)|try to|try and|go|go and|go ahead and|go over and|i (?:want|need) you to|i would like you to) (?:please |just |go |go and |also )*)?(?:pick (?:\w+ ){0,5}?up|pull out|pull (?:\w+ ){1,4}?out|(?:take|grab|collect|gather|fetch|snatch|recover(?= (?:the|that|those)\b)|get(?! it$))\b(?! (?:a (?:look|seat|break|nap|peek|second|minute|moment|walk|guess|breath|rest|shower|bath|step|picture|glance|grip|left|right)|back|out|up|in|into|inside|on|off|down|over|away|to|going|moving|ready|dressed|undressed|closer|near|some rest|some sleep|care|it easy|cover|your time|rid|well|better|lost|used|hurt)\b))")
CURE = re.compile(r"\b(?:capsules?|heal(?:ing|s)?|cures?|medicines?|meds|medications?|med ?kits?|pills?|vials?|first aid kits?)\b")
DI_SUO = re.compile(r"\byour\b(?! (?:left|right|feet|side)\b)|\byours\b|\byou (?:have|got|are carrying|carry)\b|\bon you\b|\bwith you\b|\b(?:backpack|pockets?|(?<!coffee )(?<!tea )(?<!trash )bag)\b|\bto heal\b|\bheal (?:yourself|up)\b|\band heal\b|\bfor your (?:wounds?|health)\b")   # quelle che ha gia': la usa
COSA_LI = re.compile(r"\b(?:that|this|what|whatever|(?:the|that|this|those|these) (?:thing|things|stuff|object|objects|item|items)|something|it) (?:(?:that |which )?(?:is|are|you see|you can see|you found)\b|(?:there|over there|on|in|under|behind|to the|next to|near|by)\b)")
NASCOSTA = re.compile(r"\b(under|behind|inside|next to|other side|between|in)\b|^open\b")
INSISTE = re.compile(r"\b(?:just )?try (?:it|again|anyway|harder|once more|one more time)\b|^(?:(?:just|please|then|so|come on|oh) )*try$|\bgive it a (?:try|shot|go)\b|\bjust do it$|^do it$|^(?:(?:oh|please|rio) )*come on(?: (?:please|rio))*$|\bone more time\b|\bi (?:beg|am begging) you\b|\bpretty please\b|^please(?: rio)?$")
COMUNI = set("the and for you your yours with that this those these there here are was were what how who where when why which can could would will should not but from into onto over under next near front behind beside above below around about look see tell say have has had does did get got like just maybe please rio now then too very one two three four all any some other its his her him she they them our out off down thing things side made both seems looks open opening close closing read reading take turn pick move push pull press use walk run break check grab sit drink eat throw touch climb knock stand inside again still hey yes yeah okay come".split())
COMANDO = re.compile(r"(?:(?:rio|ok|okay|so|and|but|come on|now|then|well|all right|alright|please|just|try to|try and|go ahead and|(?:can|could|would|will) you) )*(?:go|walk|run|head|move|step|come|get|approach|stand|look at yourself)\b")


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


def piatta(t):
    t = unicodedata.normalize('NFD', contrazioni(t.replace('’', "'")).lower())
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).split())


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


AZIONI = _azioni_en()
TRATTI = {k: re.compile({'girevole': r"\bswivel\w*|\brevolving\b|\bspins?\b",
           'chiuso': r"\b(?:closed|shut|locked)\b",
           'saracinesca': r"\bshutters?\b",
           'rotto': r"\b(?:broken|shattered|smashed|cracked|busted)\b",
           'ascensore': r"\belevators?\b",
           'telefono': r"\b(?:tele|cell)?phones?\b|\bintercoms?\b|\breceivers?\b|\bhandsets?\b"}.get(k, v)) for k, v in _G['tratti'].items()}


def pronome(n):
    """"open it", "you see it", "move them": un verbo di quelli che si fanno con le cose"""
    return bool(re.search(r"\b(?:it|them)\b", n)) and (bool(re.search(r"\bsee (?:it|them)\b", n)) or any(reg.search(n) for _, reg in AZIONI))


class Spazio:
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

    @staticmethod
    def senza_dove(v):
        return SU.split(v['nome'])[0].rstrip(' ,') or v['nome']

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


def _pieno(verso):
    """Il settore che e' proprio quel verso: 'dietro' -> 'behind you'"""
    return {'davanti': SETTORI[0], 'sinistra': SETTORI[2], 'dietro': SETTORI[4], 'destra': SETTORI[6]}.get(verso)


def _zona_nuda(z):
    """"in the upstairs bathroom" -> "upstairs bathroom": come la nomina chi gioca"""
    return re.sub(r"^(?:(?:in front of|in|at|on|by) )?(?:the )?", '', piatta(z))


def _nel(z):
    return z if re.match(r"(?:in|at|on|by|near|outside|inside|upstairs|downstairs)\b", z) else 'at the ' + z if z.endswith('entrance') else 'in the ' + z


def _porta_e_basta(n):
    """"Open the door", "go to the door", "no, open the door": senza dire quale"""
    return not re.search(r"\b(?:that|this|those|these|other|another)\b", n) and not (set(n.split()) - set("open opening try trying to can could would will you go going walk run get come head check look at the a an toward towards over near by up come on ok okay all right alright yes yeah no rio door doors and but so well then now please just use for me let us it".split()))


def _nome(c):
    """"The chair, by the table" -> "the chair" """
    t = c['nome'].split(',')[0].split(' (')[0]
    return t[0].lower() + t[1:] if re.match(r"(?:The|An?|Your|Some|One|Two|Three|Four|Five|Six|First|Second|Third|Last)\b", t) else t


def _gioco_lo_fa(v, azione):
    x = _chiave(v)
    return any(c == x and (q == azione or azione[:6] == 'guarda' and q in ('guarda', 'sotto', 'dentro')) for c, q in S.ORDINE_DI.values())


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


# ---- intere (le stringhe di queste stanno in "a if x else b")


def _passata(s, flag):
    """La porta fra soggiorno e camera e' gia' stata aperta: di la' c'e' stata"""
    return {'bedroom', 'living room'} if 'bedroom' in {z[0] for z in s.zone} and any('between the living room and the bedroom' in v['nome'] and v.get('stati') for v in s.tutte) and not di_la(flag) else set()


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
