# Le regole di rio_gioco.py in inglese. Le frasi arrivano minuscole, senza apostrofi e con le contrazioni sciolte ("don't" = "do not", "I'll" = "i will").
# "Pull one of those red bars.": le chiede di usare le mani, non parla di se'
CON_LE_MANI = re.compile(r"^(?:(?:rio|ok|okay|so|well|come on|now|then|and|please|just|try to|try and|can you|could you) )*(?:pull|push|turn(?! (?:your head|everything|around|to me))|move|lift|raise|lower|lean on|fix|straighten|tear|rip|rotate|twist|slide|drag|flip|wet|press|clean|wipe|hit|shake|kick|pick up|bang|knock)\b(?! (?:me|yourself|him|her|myself)\b)")
# "go to the table and tell me what you see": prima ci va, poi risponde
E_POI_DIMMI = re.compile(r"\b(?:and |then |, ?)*(?P<resto>(?:tell me|describe|let me know|explain(?: to me)?)\b.{4,}|what (?:do|can) you (?:see|find|notice)\b.*|what (?:you (?:see|find)|is there|is in it|is on it|is inside)\b.*)$")
SI_STORPIATO = re.compile(r"^(?:(?:and |eh |ah |oh |uh |um )?(?:yes|yeah|yep|yup|ya|yah|yea|yeh|yas|yess|yeas|ye|jes|es)(?: (?:yes|yeah|it is|do it|do|go|please)){0,3}|o ?(?:key|kay|k|day)|okey|okay|okie|mhm|mm hmm|uh huh)$")
NO_STORPIATO = re.compile(r"^(?:n|know|nah|nope|nou|noh|nau|nuh|naw|nor|non|not|ne|mo)$")   # "now" no: puo' voler dire "adesso, fallo"
CHE_DICE = re.compile(r"^(?:(?:and|but|so|well|then|ok|okay) )*(?:what (?:does|did|do) (?:it|they|that|this) (?:say|read)|what (?:is|was) (?:written|on it|in it)(?: (?:there|down|on it|in it))?|what did (?:you (?:read|find out)|they write)|what (?:it|that|this) says|what says)(?: (?:that is )?(?:interesting|useful|good|exactly))?$")
# mentre sta uscendo dalla stanza (non si puo' disfare): queste parole la fermano davvero, senza chiedere niente al modello
RESTA = re.compile(r"^(?:(?:eh|but|ah|oh|hey|uh|rio|yes|ok|okay) )*no\b|\b(?:wait\w*|stop\w*|hold (?:on|it|up)|hang on|halt|freeze|stay|remain|(?:come|go|get|turn|step|walk) back|back (?:up|off|inside|in here)|turn around|return|(?:do|must|should) not (?:go|leave|exit|walk|move|do (?:it|that)|open|want|get out)|not (?:yet|now)|i do not want|never mind|nevermind|forget (?:it|about it|that)|leave it|changed my mind|on second thought|actually|(?:one|a|just a) (?:moment|second|sec|minute)|slow(?: down)?|easy|come here)\b|^(?:do not|back)$")
AVANTI = re.compile(r"\bdo not (?:stop|wait)\b|\b(?:go ahead|go on|keep (?:going|walking)|carry on|continue|just go|leave anyway|no stopping)\b")
ESCI_STORPIATO = {'leaf', 'leafs', 'live', 'exits', 'eggs it', 'exit it', 'axit', 'exec it', 'get outs', 'gate out'}   # "Leave.", "Exit.", "Get out." detti da soli e sentiti male: chiede "Did you say to leave?". Da rimisurare con le voci vere
PROMETTE_RESTA = re.compile(r"\bi am (?:not (?:leaving|going)|stopping|staying|waiting|(?:coming|going|heading|turning) back)\b|\bi (?:will |can |am going to )?(?:just )?(?:stop|stay|wait|come back|go back|turn back|head back)\b|\bi will not (?:leave|go)\b|^(?:(?:ok|okay|all right|fine|sure) )*(?:staying|stopping|waiting|coming back|heading back)\b")
TORNA_VIA = re.compile(r"\b(?:(?:come|go|get|step|turn) back|(?:come|get|step|move) away|back (?:off|up)|get out of (?:there|that))\b")
DA_CHE_PARTE = re.compile(r"\bbehind (?:you|your back)\b|\b(?:on|to) your (?:left|right)\b|\b(?:have|see|is|are|there) (?:\w+ )?(?:on|to) the (?:left|right)\b|\b(?:in front|ahead) of you\b|\bacross from you\b|\bopposite you\b")
# Rio non si offre mai di fare una mossa che fa avanzare: sarebbe un suggerimento, e un "yes" detto per educazione la farebbe partire
_MOSSA = (r"(?<!\ba )(?<!\bthe )(?<!\bmy )(?<!\bsome )(?:re)?(?:read|open|press|push|buy|drink|shoot|turn(?! into)|flip|switch|hide|heal|enter|exit|leave|save|check|examine|inspect|peek|search|touch|pull|lift|move(?! on)|carry|unlock|grab|pick|try)(?:ing)?|(?:take|taking|use|using)(?! (?:a|some|the|my) (?:drink|hand|break|coffee|nap|help|company|shower|guess|breath|minute|hint)| care| it (?:easy|anymore|any)| your time| advice)|(?:look|looking)(?! (?:after|like|forward|good|bad|for a way|you))|(?:go|going|get|getting) (?:in|out|inside|outside|back in|closer|near)|have a (?:closer |better |quick )?look|give it a (?:look|try|shot)|see (?:what is|inside|under|if it)|put my hands? \w+|(?:do|doing) (?:it|that|this)\b")
OFFERTA = re.compile(r"(?:\b(?:(?:do|did) you (?:want|need|prefer)(?: me)?(?: to)?|would you (?:like|want|prefer|rather)(?: me)?(?: to)?|(?:you )?(?:want|need) me to|you (?:want|would like|would rather)(?: i| me to)|if you (?:tell|ask) me(?: to)?|if you (?:want|like|say so)|if (?:it is ok|that is ok|you are ok) with you|(?:just )?(?:say the word|tell me (?:if|to|when(?: to)?))|what if (?:i|we)|how about (?:i|we|if i)?|why do not (?:i|we)|let us|let me(?! (?:think|see|know|guess|be|tell|ask|finish|breathe|go|out|in|remember|get this))|(?:just )?waiting for you to|(?:can|could|may|shall|(?<!how )should|do) (?:i|we)|we (?:can|could|should|have to|need to|must|might|had better|ought to)(?! not)|it might be worth|i had better(?! not))|(?<!that )(?<!things )(?<!thing )(?<!all )(?<!what )(?<!as )(?<!place )\bi (?:can|could|might|should|must|have to|need to|ought to)(?! (?:not|never|hardly|barely)\b))\b(?: \S+){0,4}? (?:" + _MOSSA + r")\b")
OFFERTA_SCELTA = re.compile(r"\bif you want me to\b.*\b(?:tell me|just say|say so|say it|say the word|ask me|just ask|let me know)\b|\b(?:tell me|just say so|say so|let me know|just ask|say the word) if you (?:want|need|would like) me to\b|^(?:(?:so|and|but|well|then) )*(?:do i|should i|shall i|i will|i) (?:read|open|take|press|turn|go|look|check|enter|switch)\b.* or (?:do|would|should|not|no|leave|stay|keep|just|continue)\b|\bi (?:will|would|can|could|might|am going to)\b(?: \S+){0,2}? (?:" + _MOSSA + r"|find out)\b.*\bif (?:you (?:want|like|say so|tell me|ask|would like)|that is (?:ok|okay|what you want))\b|\bif (?:you (?:want|like|say so|tell me|ask|would like))\b.*\bi (?:will|would|can|could)\b(?: \S+){0,2}? (?:" + _MOSSA + r"|find out)\b|\bi would (?:have|need) to (?:" + _MOSSA + r"|get closer)\b(?! (?:be|think))|\bdo you want me to (?:do|run|make|start|carry|perform)\b|\bwant me to (?:do|run|make|start|perform)\b|^(?:(?:ok|okay|well|so|then|fine) )*i am going (?:there|in|out)\b(?: (?:anyway|now))?$")   # "should I read it or would you rather...", "if you want me to go there, just say so"
# un posto nominato: di passaggio ("the cabinet next to the bed"), come partenza ("get away from the table") o per dire di no ("not the bed")
_PREP = r"(?: (?:to|of|from|at|in|on|into|the|a|an|that|this|those|these|your|my))*$"
RIFERIMENTO = re.compile(r"\b(?:(?:the|a|an|that|this|those|these|your|some) (?!look|step|second|moment|bit|walk|left|right|minute|peek)\w{2,}(?: \w+){0,2}|(?:the|that|this) one|something|anything|things?|stuff) (?:near|next|by|beside|close|closest|nearest|across|opposite|in front|facing|behind|above|on top|under|underneath|below|beneath|past|beyond|after|before|between|(?:on|to) the (?:left|right))" + _PREP)
PARTENZA = re.compile(r"\b(?:move|get|step|walk|come|back|stay|go|climb|stand|pull|turn)(?: \w+)? (?:away from|from|off|out of|up from)(?: (?:the|that|this|your))?$|\b(?:leave|exit)(?: (?:the|that|this|your))?$")
NEGATO = re.compile(r"\b(?:not(?: \w+){0,3}?|instead of|rather than|forget(?: about)?|never mind|enough(?: of| with)?|no more|leave|skip|except|without)" + _PREP)
CORTESIE = set('come on rio hey listen ok okay so now right away well and then go please kindly just again try trying to at in into on up off over of the a an that this that these those it one some here there for me us you have take give get bit little quick closer good look'.split())
ORDINE_NUDO = re.compile(r"(?:(?:come on|hey|rio|ok|okay|so|well|now|then|and|go|please|just|listen|right|quick) )*(?:try (?:to |and )?\w{2,}\b|go (?:and )?(?:" + controlli.IMPERATIVI + r")\b|(?:" + controlli.IMPERATIVI + r"|tear|smash|pull|take a|give (?:it )?a|have a)\b)")
ALL_INFINITO = re.compile(r"(?!)")   # in inglese l'infinito e' uguale all'imperativo: "let us shoot the lockers", "I want you to shoot the lockers" stanno in CORTESE
# "Could you shoot the panel?": una richiesta detta come domanda. Non fa mai partire niente: Rio chiede "which one?" o "want me to?". "Can you see / tell me" chiede un'altra cosa
CORTESE = re.compile(r"(?:(?:rio|ok|okay|hey|listen|sorry|excuse me|so|well|come on|and|then|now|please) )*(?:(?:could|can|would|will) you(?: (?:please|just|maybe|kindly|possibly|quickly))*(?: (?:mind|try to|try and|go and))?|(?:can|could|would) not you|(?:would|do) you mind|are you able to|you (?:should|could|need to|have to|had better)|i (?:want|need) you to|i would (?:like|love) you to|let us|why do not (?:you|we)|how about you|do me a favor and)(?: (?:please|just|go and|try to))* "
                     r"(?!(?:see|hear|feel|tell|talk|speak|describe|explain|understand|help|be|make|say|remember|think|imagine|believe|stay|know|not|do|guess|show|like|want|stand|smell|ever|really|still|always|mind|sleep|wait|calm|relax|hurry|trust|say|sing|dance|love|live|give me|have (?!a look))\b)(?P<fa>\w+\b.*)")
IRREGOLARI = {'going': 'go', 'giving': 'give', 'taking': 'take', 'climbing': 'climb', 'leaving': 'leave', 'coming': 'come', 'getting': 'get', 'moving': 'move', 'using': 'use', 'closing': 'close'}
FRA_DUE_NOMI = re.compile(r" ?(?:(?:of|to|for|into|at|in|on|by|near|next|in front|beside|with|that|which|goes|leads|leading|going|the|a|an|this)(?: |$))+")   # "the door TO THE infirmary", "the door THAT LEADS TO guest room two"
OFFERTA_CHIESTA = re.compile(r"\b(?:would you (?:like|rather|prefer)|better|maybe|perhaps|what about|how about|feel like)\b(?: \S+){0,4}? (?:" + _MOSSA + r")\b")   # solo con il punto di domanda
OFFERTA_SECCA = re.compile(r"^(?:(?:so|and|but|then|well|now|ok|okay|meanwhile|do|should|shall|will|i|we|am|are|going|to|just|let|us) )*(?:read|open|take|press|buy|drink|shoot|turn|enter|leave|check|grab|use|look (?:at|in|under|inside|behind|around)|go (?:in|out|there|inside|over there)|pick (?:it|them) up)(?: (?!what\b|who\b|where\b|how\b|why\b|which\b|whose\b)\S+){0,5}$")
ANNUNCIA = re.compile(r"^(?:(?:ok|okay|all right|alright|sure|fine|right|well|so|then|now|anyway|yes|yeah|good|and|but|got it|on it|ugh|of course|copy that|roger|if you say so) )+(?:(?:i will|i am going to|let me|here i go i will)(?: just| go and| go)? (?:read|open|take|press|push|buy|drink|shoot|turn|switch|enter|leave|go|look|check|try|do|grab|use|get|pick)|(?:i am )?(?:reading|opening|taking|pressing|pushing|buying|drinking|shooting|turning|switching|entering|leaving|going|looking at|checking|trying|grabbing|using))\b(?! (?:only|always|never|to pretend|a (?:guess|break|breath)|care|it easy|crazy|insane|nuts|after|like|forward|for a way|to (?:be|die|scream|cry|need|say|tell))\b)")   # "Okay, I'll read it then.": dice che lo fa, ma nessun ordine parte
# Rio non dice mai di aver fatto una cosa che non ha fatto: poi ci crede anche lei, e alla richiesta vera risponde "I already took it". Le chiavi sono l'inizio delle voci dell'elenco
_FATTI = {'take': r"taken|took|picked up|grabbed|pocketed|put away", 'read': r"read|skimmed|flipped through|looked through", 'open': r"opened|unlocked|forced", 'press': r"pressed|pushed|hit", 'turn on': r"turned on|switched on", 'turn': r"turned(?: over| on| off)?|flipped(?: over)?|switched(?: on| off)?", 'drink': r"drunk|drank", 'buy': r"bought", 'shoot': r"shot", 'use a heal': r"used", 'use': r"used"}
L_HO = re.compile(r"\b(?:i|we) (?:have |had )?(?:just |already |finally |also )*(?P<p>" + '|'.join(_FATTI.values()) + r")\b(?= (?:it|them|this|that one|the|both|one)\b)")
_CON_OK = r"^(?:(?:ok|okay|all right|alright|there|well|good|yes|perfect|fine|sure|and) )*"
ECCO_FATTO = re.compile(r"\b(?:there|all|and|it is|that is|consider it|job|well) done\b(?! for)|\bthere you go\b|\bdid it$|" + _CON_OK + r"done(?: operator| boss| now)?$|" + _CON_OK + r"(?:taken|opened|pressed|turned (?:on|over|off)|picked up|grabbed|unlocked|switched (?:on|off)|got it in my (?:hand|pocket|bag))(?: operator)?$|\b(?:it is|they are|i have (?:got )?(?:it|them)) (?:now |already |safely )?(?:in my (?:pocket|hands?|bag|purse)|with me|safe with me)\b|\b(?:put|stuck|slipped|tucked) (?:it|them) in my (?:pocket|bag|purse)\b")
ME_LO_PRENDO = re.compile(r"(?<!not )\bi (?:will |am going to |am )?(?:take|taking|put|putting|grab|grabbing|keep|keeping|carry|carrying|stick|sticking|slip|slipping|hide|hiding) (?:it|them|that|this|the \w+(?: \w+)?) (?:\w+ )?(?:in(?:to)? my \w+|with me|along|away|right away|right now|now|myself)\b|(?<!not )\bi will (?:take|grab|keep|pocket|get) (?:it|them|that|this)\b|\bi will pick (?:it|them|that) up\b")
LO_FACCIO = re.compile(r"^(?:(?:and|so|ok|okay|well|uh|um|then|fine|sure|hmm|all right) )*(?:i (?:will|am going to) (?:just )?(?:read|open|take|press|push|turn|buy|drink|try|do|enter|switch|grab|get|use|go) (?:it|them|that|this|one|in|on|there)\b|i am (?:reading|opening|taking|pressing|pushing|turning|buying|drinking|trying|doing|entering|switching|grabbing|getting|using|going) (?:it|them|that|this|in|on|there)\b|(?:reading|opening|taking|pressing|pushing|turning|switching|grabbing|doing) (?:it|them|that|this) (?:on )?now\b)(?! (?:only|always|never|easy|gladly)\b)")   # "I'll turn it on, but don't expect miracles." dopo un "up to you": non parte niente
# "read the green notebook", "take the newspaper on the table": l'ordine dell'elenco piu' un particolare che non cambia quale cosa (nella stanza ce n'e' una sola)
DETTAGLI = re.compile(r"\b(?:(?:green|light blue|blue|electronic|electric|white|open|security|handwritten|old|gossip|celebrity|show|guard s|guards) )*(notebook|newspaper|magazine|report|note|paper cup|cup|keyboard)(?: (?:of the guards?|hanging (?:there|up)|in the back|(?:that (?:is|you see|you have) )?(?:on the (?:table|desk|locker|wall)|there|over there|right there|here|in front of you|next to you)))*(?= |$)")
# "read it again", "take another look": rifare una cosa gia' fatta che non cambia niente
DI_NUOVO = re.compile(r"\bre ?(?:read|check|examine)\w*|\bagain\b|\b(?:once|one) more(?: time)?\b|\banother (?:time|look)\b|\bfrom the (?:top|start|beginning)\b")
VAI_MALE = {'goal', 'gold', 'cole', 'dough', 'goat', 'gow', 'gore', 'gogh', 'ago', 'rio'}   # come il riconoscitore puo' scrivere "go". Niente "going", "goes", "got": sono racconti
SENZA_PESO = DETTO.ARTICOLI | set('the a an to at in into toward towards number of s on over'.split())
AVANTI_LI = re.compile(r"(?:(?:come on|rio|ok|okay|so|now|right|well|please|just) )*(?:(?:go|move|walk|keep going|step|come) )?(?:forward|straight (?:ahead|on)|closer)(?: (?:rio|please|then|now|a bit|a little|some more|more))*|(?:come on |rio |ok |okay |now )*(?:go (?:there|over there|to it|up to it)|get (?:closer|over there)|head over there|walk over there)(?: (?:rio|please|now|then))*")   # non "go on" ne' "go ahead": vogliono dire "continua"
SOLO_DOMANDA = re.compile(r"(?:(?:and|but|rio|ok|okay|so|well|now|hey|listen|sorry) )*(?:(?:of|to|with|from|for|in|at) )?(?:who|whom|whose|what|where|when|why|how|which)(?:'? ?s)?\b(?! (?:not|do not|don' ?t|about|if|do you say|are you waiting)\b)")   # "what's the name of the one who gave you the password?": non e' mai un ordine. "Why don't you go...", "how about..." si'
GUSTI = ('drink', 'read', 'eat', 'buy')   # "read magazines", senza articolo, e' una domanda
APRILA = re.compile(r"(?:(?:and|ok|okay|so|come on|well|rio|yes|now|please|just|then|go ahead) )*(?:open it(?: up)?|let us open it|try (?:to open|opening) it|(?:can|could|would) you open it|you (?:should|have to) open it)(?: (?:come on|then|a bit|now|please|rio|up))*")
OCCHIATA = ('Want me to take a look?', 'Should I take a closer look?', 'So, should I take a look?', 'You want me to check it out?')
CI_VADO = ('Should I go?', 'So, should I go there?', 'Want me to go there?', 'You want me to go?')
ARTICOLI_E_NUMERO = {'the', 'that', 'number', 'to', 'go', 'at', 'in', 'a', 'please', 'one'}   # "Which one?" - "Number two."
PEZZI_DI_FILA = re.compile(r"\s*(?:,\s*(?:and\s+)?(?:(?:then|after that|afterwards|finally|next)\s+)?|\.\s+|\s+and\s+(?:then|after that|afterwards|finally|next)\s+|\s+(?:then|after that|finally)\s+|\s+and\s+)", re.I)
NON_OLTRE = re.compile(r"(?:do not|not|enough|hurry(?: up)?|be (?:careful|quick|quiet)|move it|watch (?:out|yourself|your)|will|would|can|could|do(?= (?:you|we|i|they))|does|did|is|are|am|was|were|has|have|had|should|shall|may|might|i|you|he|she|it|they|we|there|that|this|what|who|whose|which|where|when|why|how|if|because|but|or|run|bye|goodbye|thanks|thank you|stay (?:safe|alert|calm)|good luck|let me know|tell me)\b")   # "leave and be careful": dopo la porta non c'e' niente da fare
IN_PRIMA = {x: x for x in 'go read take open look enter return search check use press run get sit stop pick push turn grab close walk examine drink move'.split()}   # in inglese la prima persona e' uguale all'ordine: "Should I leave and then read the magazine?"
IN_MEZZO = re.compile(r"(?:go|come|get|move|step|return|walk|head)(?: back)?(?: (?:to|in|into))? the (?:middle|center)(?: of the room)?")
DECIDI_TU = ('What do you say?', 'Your call, operator.', 'Beats me. You decide.', "I don't know, honestly.")
NON_CAPITO = ("I didn't quite catch that. Say again?", "What was that? The radio's crackling.", "I didn't get any of that. Can you repeat it?")
_ORECCHIO_NUMERI = {'to': 'two', 'too': 'two', 'for': 'four', 'fore': 'four', 'won': 'one', 'ate': 'eight', 'tree': 'three', 'free': 'three', 'sicks': 'six'}   # "Which one?" - "Two.": da soli il riconoscitore li scrive cosi'


class RioNelGioco:
    def _quasi_detto(self, frase):
        """La frase e' un ordine dell'elenco, o il solo nome di una cosa dell'elenco, storpiato di poco? Conta il suono (il punteggio) e quante lettere cambiano. Ritorna gli ordini, o None.
           Per spostarsi si perdona di piu'; per un ordine che fa avanzare il verbo dev'essere giusto e le lettere quasi tutte."""
        v = self.vicino
        if not v or not v['ordine'] or not isinstance(v['punteggio'], (int, float)) or v['punteggio'] < -30 or '?' in frase or self.dialogo or norma(v['testo']) in self.in_lista_ma_domande or ' + '.join(v['ordine']).lower() in CONVERSAZIONE or norma(frase) in ESCI_STORPIATO:   # "E sci." suona come "eh si'": quello si chiede
            return None
        f, punti = piana(v['testo']).split(), v['punteggio']
        w, prima = DETTO._sbuccia(DETTO._stacca(re.sub(r'\b(?:ri o|ree o|reo|ryo)\b', 'rio', piana(frase)).split(), f), f)
        if not w or not f:
            return None
        if perche_no(frase, v['testo']).startswith(('verbo:', 'racconto:')):   # "Went to the table.", "Leaves the room.", "To go back to the beds.": in inglese un'altra forma del verbo non e' una lettera sentita male
            return None
        o = self._esatta(v['testo'], self.stanza.luogo) or [' + '.join(v['ordine'])]
        muove, nome = self._spostamento(o), f[0] in NOMI
        if muove and w[0] == 'go' and nome and len(w) > 1:   # "vai alimentari"
            w = w[1:]
        if muove and w[0] == 'and' and f[0] != 'and' and len(w) > 1:   # "E alla suite del Sole."
            w = w[1:]
        if muove and f[0] == 'go' and w[0] in VAI_MALE:
            w = ['go'] + w[1:]
        if any((x in DETTO.CAMBIA or nome and x in DETTO.LEGA) and x not in f for x in w) or DETTO._altra(w, f) or DETTO._altrove(w, f):   # "spostati alle scrivanie" non e' "spostati dalla scrivania"
            return None
        if DETTO._senza_numero(w, f):   # "Teca U": una lettera sola, e un numero solo che comincia cosi'
            numeri = [l for l in DETTO.DISTINTE if any(x.isdigit() for x in l)]
            if not muove or punti < -7 or len(w) < 2 or len(w[-1]) != 1 or [l for l in numeri if any(k.startswith(w[-1]) for k in l)] != [l for l in numeri if f[-1] in l] :
                return None
            w = w[:-1] + [f[-1]]
        corto = lambda q: ''.join(x for x in q if x not in SENZA_PESO) or ''.join(q)
        a, b = corto(w), corto(f)
        d = min(DETTO.distanza(a, b), DETTO.distanza(''.join(w), ''.join(f)))
        if not muove:
            no = perche_no(frase, v['testo'])
            if no.split(':')[0] not in ('', 'articolo', 'diversa', 'inizio', 'nome') or f[0].startswith(GUSTI) and no == 'articolo' or prima in DETTO.RACCONTA:
                return None
            if nome and no:   # "That note.", "Red the magazine.": un nome da solo che fa avanzare vale solo se e' proprio quello
                return None
            return o if (nome or ''.join(w).startswith(f[0])) and (d == 0 and punti >= -15 or d == 1 and len(b) >= 8 and punti >= -10) else None
        estranee = [x for x in w if len(x) > 2 and x not in f and x not in VAI_MALE and x not in SENZA_PESO and self.controlli._esiste(x)]   # "stai nel corridoio" non e' "vai nel corridoio"; "go to the guest room" non e' "go to the rest room": in inglese due parole vere sono spesso a due lettere, basta meno
        if estranee and punti < -6 or punti < -3 and any(min(DETTO.distanza(x, y) for y in f) > 1 for x in estranee) or punti < -6 and w[0] == 'leaves' and f[0] != 'leaves':
            return None
        return o if d == 0 and punti >= -22 or d <= max(1, len(b) // (3 if punti >= -18 else 4)) and punti >= -22 or d * 8 <= len(b) else None

    def _avanti(self, frase, k):
        """"Sotto la cassettiera c'e' qualcosa." ... "Avanti.": va dove ha detto lui poco fa, se il posto e' uno solo. Uscire no."""
        for s in reversed(self.memoria.scambi[-3:]):
            if s['gioco']:
                return None   # nel frattempo si e' gia' mossa
            n = norma(self._orecchio(s['op'])[0])
            nomi = {w for e in S.VAI_A.values() for w in norma(e).split()[1:] if len(w) > 5}
            n = ' '.join(next((x for x in nomi if DETTO.distanza(w, x) == 1), w) if len(w) > 5 and w not in nomi and not self.controlli._esiste(w) else w for w in n.split())   # "la cassettera"
            mete = self._nominati(n)[0] or self._nominati(n)[1]   # "there's something under the dresser": detto di passaggio, ma e' li'
            if mete:
                e = S.VAI_A.get(next(iter(mete))) if len(mete) == 1 and self.stanza.luogo not in mete else None
                o = self.stanza.coda(e) if e else []
                return self._avvia(frase, [{'voce': e, 'ordini': o, 'via': 'conosciuto'}], k, True) if o and self._spostamento(o) and not self._esce(o) and self.passi(o)[0] else None
        return None

    def _nominati(self, n):
        """I posti che la frase nomina, o di cui nomina una cosa. Ritorna (dove puo' voler andare, posti detti solo di passaggio). Una parola che vale per piu' posti ("the door", nel corridoio) li vale tutti, se non e' detto di quale."""
        pezzi_ = {}   # (inizio, fine) -> posti
        di_cosa = {c: S.POSTI.get(S.AZIONI[e][1].lower()) for e, (c, _) in S.ORDINE_DI.items() if e in S.AZIONI and e.startswith('go to ')}   # le cose che sono anche un posto
        for reg, posto in [(r'\b(?:%s)\b' % reg, S.POSTI.get(o.lower())) for reg, o in S.POSTI_ITALIANI] + [(c['parole'], c['area'] or di_cosa.get(c['id'])) for c in S.COSE]:
            for m in re.finditer(reg, n):
                pezzi_.setdefault(m.span(), set()).update({posto} - {None})
        pezzi_ = sorted((x for x in pezzi_.items() if not any(a <= x[0][0] and x[0][1] <= b and (a, b) != x[0] for a, b in pezzi_)), key=lambda x: x[0])   # "shutter three" vale piu' di "shutter"
        mete, passaggio = set(), set()
        for i, ((a, b), posti) in enumerate(pezzi_):
            prima, vicino_ = n[:a].rstrip(), n[pezzi_[i - 1][0][1] if i else 0:a].strip()   # vicino_ = dopo il posto nominato prima: "not the bed, go to the table"
            if len(posti) > 1 and i + 1 < len(pezzi_) and len(pezzi_[i + 1][1]) == 1 and FRA_DUE_NOMI.fullmatch(n[b:pezzi_[i + 1][0][0]].lstrip()):
                continue   # "the door to the infirmary": conta l'infermeria
            if len(posti) > 1 and i and len(pezzi_[i - 1][1]) == 1 and n[pezzi_[i - 1][0][1]:a].strip() in ('', 's'):
                continue   # "the infirmary door", "Gustav's door": in inglese il nome sta davanti
            if NEGATO.search(vicino_) or PARTENZA.search(vicino_):
                continue
            (passaggio if RIFERIMENTO.search(prima) else mete).update(posti)
        return mete, passaggio

    def _storpiato(self, frase):
        """Un ordine conosciuto arrivato male: non parte, ma invece di "non ho capito" Rio chiede, con le parole di lui. Il riconoscitore ci deve aver creduto. Due casi:
           il verbo e' giusto e il resto e' storpiato ("Read the magasin"); oppure e' tutto giusto e il verbo ha una lettera in piu' ("Reads the newspaper.", "Opened the first locker.")."""
        v = self.vicino
        if not v or not v['ordine'] or not isinstance(v['punteggio'], (int, float)) or v['punteggio'] < -20 or '?' in frase or norma(v['testo']) in self.in_lista_ma_domande or ' + '.join(v['ordine']).lower() in CONVERSAZIONE:
            return []
        no, w, f = perche_no(frase, v['testo']), piana(frase).split(), piana(v['testo']).split()
        if no.startswith('diversa: '):
            d, su = map(int, re.findall(r'\d+', no))
            if d > 5 or d * 2 > su or abs(len(w) - len(f)) > 1:
                return []
        elif no.startswith(('inizio: ', 'verbo: ')):
            if len(w) < 2 or w[0] not in self._verbi_male(f[0]) or not detto(' '.join([f[0]] + w[1:]), v['testo']):
                return []
        else:
            return []
        o = self._esatta(v['testo'], self.stanza.luogo) or [' + '.join(v['ordine'])]
        return [{'voce': self._voce(o), 'ordini': o, 'via': None}] if not self._esce(o) else []

    @staticmethod
    def _verbi_male(v):
        """'open' -> opens, opened; 'take' -> takes; 'read' -> reads, red: come il riconoscitore scrive un imperativo detto in fretta"""
        return {v + 's', v + 'es', v + ('d' if v[-1:] == 'e' else 'ed')} | {'read': {'red', 'reed'}, 'use': {'yous'}, 'go': {'goes'}}.get(v, set())

    def _fila_storpiata(self, frase, intesa):
        """"Reads the report and go back to the middle of the room": una fila di ordini conosciuti in cui un verbo e' arrivato male. Quel pezzo resta senza permesso: Rio chiede. Se i verbi sono TUTTI in terza persona e' un racconto."""
        pp = [p for p in PEZZI_DI_FILA.split(intesa.strip(' .!')) if p]
        if '?' in frase or not 2 <= len(pp) <= 4:
            return []
        r, prova, giusti, verbo = [], self._copia(), 0, ''
        for p in pp:
            u = self._pezzo(p, prova, verbo)
            giusti += bool(u)
            if not u:
                w = piana(p).split()
                if len(w) < 2 or not re.search(r's$|ed$', w[0]):
                    return []
                u = next((x for x in (self._pezzo(' '.join([v] + w[1:]), prova, '') for v in dict.fromkeys((w[0][:-1], w[0][:-2])) if len(v) > 1 and w[0] in self._verbi_male(v)) if x), None)
                if not u:
                    return []
                u = dict(u, via=None)
            if not all(prova.esegui(x)['valido'] for x in u['ordini']):
                return []
            verbo = u.pop('verbo', None) or verbo
            r.append(u)
        return r if 0 < giusti < len(pp) else []

    def _appena_letto(self, n):
        """"What does it say?" subito dopo che ha letto qualcosa: vuole sapere di quella, non che ne legga un'altra. Lo spazio davanti: chi chiama toglie le prime sei lettere ("leggi ")."""
        u = self.memoria.scambi[-1] if self.memoria.scambi else None
        e = u and CHE_DICE.match(n) and next((e for e, _ in reversed(u['gioco']) if e.startswith('read ')), None)
        return ' ' + e if e else None

    def _quale(self, frase):
        """"Go to the guest room", e ce ne sono quattro: chiede quale, invece di prendere la prima. Ritorna la risposta, o None."""
        modelli, liste = self._numeri()
        if not modelli or '?' in frase and not CORTESE.match(norma(frase)):
            return None
        c, v, m, dette = self.stanza.comandi, self.vicino, None, set()   # dette = "go to shutter two and then break the shutter": la seconda volta si sa quale
        qui = c.frasi[self.stanza.vocabolario]
        senza = lambda w: [x for x in w if x not in ('the', 'a')]
        for p in [frase] + PEZZI_DI_FILA.split(frase.strip(' .!')):
            k = self._all_imperativo(c.pulisci(p or ''), modelli)
            if not k or k in qui:
                continue
            t = k.split()[0] not in NOMI and c.MOTO.match(k); t = t and senza(t.group(1).split())
            m = None if k.split()[0] in NOMI else next((x for x in modelli if senza(x.split()[:-1]) == senza(k.split())), None) or (next((x for x in modelli if x.startswith('go to ') and (senza(x.split()[2:-1]) == t or len(t) == 1 and x.split()[-2] == t[-1])), None) if t else None)
            if m and m.split()[-2] not in dette:
                break
            m, w = None, k.split()
            dette |= {a for a, b in zip(w, w[1:]) if any(b in l for l in liste)}
        if not m and v and v['ordine'] and senza_numero(frase, v['testo']) and (self.in_lista or (v['punteggio'] or 0) >= -40 and perche_no(frase, v['testo']) in ('', 'quale')):
            m = ' '.join(norma(v['testo']).split()[:-1]) + ' {}'
        if m not in modelli:
            return None
        return self._chiede_quale(frase, m)

    @staticmethod
    def _all_imperativo(k, modelli):
        """"can you go to the hatch", "would you mind opening the hatch" -> come sta nell'elenco dei modelli con il numero. Serve solo per chiedere quale."""
        m = CORTESE.match(k)
        x = m.group('fa') if m else k
        w = x.split()
        if not m or not w or not w[0].endswith('ing'):
            return x
        prove = [IRREGOLARI.get(w[0], ''), w[0][:-3], w[0][:-3] + 'e', w[0][:-4]]
        return next((y for y in (' '.join([q] + w[1:]) for q in prove if q) if y + ' {}' in modelli), x)

    def _copia_di(self, frase, n):
        """La cosa nominata esiste in piu' copie ("dai un'occhiata al portello", e ce ne sono sei): chiede quale, invece di dire che non capisce o di prenderne una a caso. Solo se la frase e' un ordine o una richiesta e non dice altro; davanti a una delle copie vale quella.
           Ritorna la risposta, o None. Da qui non parte mai niente."""
        liste = [l for l in DETTO.DISTINTE if any(x.isdigit() for x in l)]
        if not liste or not (CORTESE.match(n) if '?' in frase else ORDINE_NUDO.match(n) or ALL_INFINITO.match(n) or CORTESE.match(n)):
            return None
        cose, resto = self._nominate_qui(frase, n)
        if not cose or self.stanza.comandi.pulisci(frase) in self.stanza.comandi.frasi[self.stanza.vocabolario]:   # questa da qui il gioco la capisce da solo
            return None
        r = {}
        for e in self.possibili():
            v = conferme._verbo(e)
            if v and S.AZIONI[e][0] and S.ORDINE_DI[e][0] in cose and self._non_dice_altro(v, resto):
                if S.AZIONI[e][0] == self.stanza.luogo:
                    return None   # e' quella che ha davanti
                w = norma(S.VAI_A.get(S.AZIONI[e][0]) or '').split()
                i = next((i for i, l in enumerate(liste) if w and w[-1] in l), None)
                if i is not None:
                    r.setdefault(v, {}).setdefault(i, e)
        r = {v: x for v, x in r.items() if len(x) > 1}
        if len(r) != 1:
            return None
        voci = next(iter(r.values()))
        nome = next((self._nudo(c) for c in S.COSE if c['id'] == S.ORDINE_DI[next(iter(voci.values()))][0]), '').split()
        nome = ' '.join(nome[:-1] if nome and any(nome[-1] in l for l in liste) else nome)
        if nome and re.search(r'\b%s (?:number )?(?:%s)\b' % (re.escape(nome), '|'.join(sorted({re.escape(x) for l in liste for x in l}))), n):
            return None   # "go to shutter two and then break the shutter": il numero l'ha detto
        return self._chiede_quale(frase, None, {str(i): e for i, e in voci.items()}, nome)

    def _quella(self, frase):
        """"Which one?" - "Number two.": l'ordine intero, o None. Vale solo la frase subito dopo, fatta solo del numero."""
        q = self.moduli.pop('quale', None)
        if not q or q['n'] != self.n - 1 or '?' in frase or q['modello'] not in self._numeri()[0] and not q.get('voci'):
            return None
        modelli, liste = self._numeri()
        w = self.stanza.comandi.pulisci(frase).split()
        numero = lambda x: any(x in l for l in liste)
        if len(w) > 1 and w[-1] == 'one' and (numero(w[-2]) or w[-2] in ('this', 'that', 'other', 'the', 'last')):   # "the second one", "that one": quel "one" non e' il numero
            w = w[:-1]
        if len(w) <= 2 and not any(map(numero, w)):   # "Two." scritto "To."
            w = w[:-1] + [_ORECCHIO_NUMERI.get(w[-1], w[-1])] if w else w
        n = {i for x in w for i, l in enumerate(liste) if x in l}
        noti = (q['modello'] or ' '.join(q['voci'].values())).split()
        if len(n) != 1 or any(x not in ARTICOLI_E_NUMERO and x not in noti and not numero(x) for x in w):
            return None
        return q['voci'].get(str(n.pop())) if q.get('voci') else modelli[q['modello']].get(n.pop())

    def _note(self, frase, k, argomenti, uscita=False):
        r = [re.sub(r' If (?:it|this|that|they)\b[^.]*\border\b.*$', '', x) for x in super()._note(frase, k, argomenti, uscita)]
        if self.corpo_rio.get('seduta'):
            r.append('Right now, though, you are sitting on the floor.')
        if self.corpo_rio.get('cammina'):
            r.append('You are walking.')
        d = self.richiesta or {}
        if d.get('aperto') in ('mappa', 'parole'):
            r.append('The operator has opened %s: they see it on their screen, you don\'t.' % {'mappa': 'the map of the place', 'parole': 'the list of the words they have found'}[d['aperto']])
        if d.get('indicato') and re.search(r"\b(?:this|these|that|those)\b", norma(frase)) and not getattr(getattr(self, 'occhi', None), 'voci', None):
            r.append('They are pointing at something with the cursor. Its name: "%s".' % d['indicato'])
        if self.esce:
            r.append('You are walking out of the room, as they told you, and you are not stopping: don\'t say that you are stopping, waiting or coming back.')
        n = norma(frase)
        if DA_CHE_PARTE.search(n):
            r.append('What exactly is behind you, in front of you, on your right or on your left depends on which way you are facing, and right now you couldn\'t say: stay vague, without naming a specific piece of furniture on that side.')
        if self.delicato and self.grave and self.grave != frase and (k == 'ordine' or k == 'domanda' and Stanza.cose_in(frase)) and not sospetta(frase, classe(frase, False)):
            r = ['A moment ago they told you something that weighs on them. Now, though, they are asking you something else: answer that, calmly and without irony, without saying again that you are sorry.' if x.startswith(("They're telling you", 'They are telling you')) else x for x in r]
        return self._agganci('note', r, frase, k)
