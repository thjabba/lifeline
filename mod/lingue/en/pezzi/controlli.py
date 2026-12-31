# Inglese: i pezzi di controlli.py che cambiano con la lingua. I nomi nuovi (_FARE, _TESTE, ...) finiscono in testa al file generato: possono usare solo altri nomi nuovi. Il testo arriva qui con le contrazioni gia' sciolte (detto.contrazioni, dentro norma/pulito): "i am", "do not", "naomi s".
from coerenza import leggi_fatti as _leggi
from detto import contrazioni

NUMERI_DI_AIUTO = "In an emergency, call your local emergency number: 911 in the US and Canada, 999 in the UK, 112 in Europe. In the US and Canada you can call or text 988 at any hour; in the UK and Ireland, Samaritans is on 116 123."

# ================================================================== 1. la frase del giocatore
_FARE = ("go|walk|run|head|move|come|get|return|check|look|read|open|take|grab|pick|exit|leave|enter|push|press|hit|buy|drink|sit|shoot|fire|search|inspect|examine|browse|flip|turn|use|switch|save|hide|collect|approach|step|climb|close|shut|lift|raise|pull|"
        "break|smash|kick|touch|put|give|hand|throw|bring|fetch|investigate|explore|peek|glance|start|activate|unlock|crawl|jump|have (?:a|another) (?:\\w+ )?look")
FARE = _FARE
_ANDO = ("(?:going|walking|running|heading|moving|coming|getting|returning|checking|looking|reading|opening|taking|grabbing|picking|exiting|leaving|entering|pushing|pressing|hitting|buying|drinking|sitting|shooting|firing|searching|inspecting|examining|browsing|"
         "flipping|turning|using|switching|saving|hiding|collecting|approaching|climbing|closing|lifting|raising|pulling|breaking|smashing|kicking|touching|putting|giving|throwing|bringing|investigating|exploring|starting|activating|unlocking|having a look)")
# le stesse parole, ma non e' un ordine: "take care", "come on", "give me a hint", "will you go out with me"
_NON_ORDINE = (r"(?!(?:take (?:care|your time|it easy|a (?:\w+ )?(?:breath|guess|break|nap)|heart|me\b|my word)|get (?:some (?:rest|sleep)|well|over it|lost|real|used to|me\b|us\b|married|drunk|scared|hungry|bored|the (?:idea|picture|joke|point))|"
               r"(?:give|hand|throw) (?:me|us) (?:a |an |some |any |another )?(?:\w+ )?(?:hint|hand|clue|tip|tips|advice|help|sec|second|minute|moment|break|idea)|give up|go (?:crazy|insane|nuts|mad|figure|on\b(?! the)|for it|home|out with|ahead\b(?! and)|to (?:sleep|bed|hell))|"
               r"come (?:on\b|up with|with me|from|true)|look (?:out|like|good|great|nice|tired|scared|pretty|beautiful|forward|up to|who)|run (?:out of|away)|turn (?:out|into|\d+|(?:twenty|thirty|forty|fifty)\w*)|break (?:down|up|a leg)|use (?:to|your (?:head|brain|imagination)|a (?:coffee|drink|break|hug|friend|shower))|"
               r"leave (?:me|us|it|that|him|her|them)\b(?! room)|read (?:my|minds|(?:japanese|german|english|music|people)$|me\b(?! (?:the|that|this|what|it)))|start (?:over|talking|with|from)|save (?:your|me|us|yourself|the (?:day|world))|hit (?:on|me)|drink to|kick (?:back|ass)|shoot (?:me|for)|touch me|bring (?:back|me back)|"
               r"move on\b|head over heels|check (?:in|out)$)\b)")
IMPERATIVI = _NON_ORDINE + (r"(?:(?:go|walk|run|head|move|step|crawl|climb|jump|return|check|open|take|grab|pick|exit|enter|push|press|hit|buy|drink|sit|shoot|fire|search|inspect|examine|browse|flip|turn|use|switch|save|hide|collect|approach|close|shut|lift|raise|pull|break|smash|kick|touch|put|throw|bring|fetch|"
              r"investigate|explore|peek|glance|activate|unlock|get|read|start|leave|hop|pop|swing|scoot|slide|stick|blow|bend|crouch|squat|kneel|duck|reach|knock|force|pry|rip|tear|peel|aim|plug|flush|wash|wipe|clean)|come (?:here|back|over|closer|to|in|out|this|away|off)|let me hear (?:a|some|the|that|what is)|(?:have|take) (?:a|another) (?:\w+ )?look|look (?:at|around|in|inside|into|under|underneath|beneath|behind|through|for|over|on|closer|closely|again|there|here|to the|near|it over)|look$|let us (?!not\b|say\b|hope\b|face\b|see\b|talk\b|be\b|assume\b|pretend\b|imagine\b)\w+|"
              r"show me|hand me|give me|hurry(?: up)?|stand up|heal|reload|retry|recheck|reread|try (?:to )?" + _NON_ORDINE + "(?:" + FARE + "|" + _ANDO + "|it|again|the|that|this))")
INTERROGATIVE = r"(?:what|who|whom|whose|when|where|why|how|which|is|are|am|was|were|does|did|has|had|do (?=you|we|i|they|not you|people|the|those|these|any)|have (?=you|we|i|they|the)|can|could|would|will|should|shall|may|might|you|anything|anyone|anybody|any|ever|nothing|in your opinion)"
_TESTE = r"(?:(?:rio|hey|hi|hello|ok|okay|so|listen|well|but|and|then|please|now|right|all right|alright|good|great|nice|perfect|fine|yes|yeah|yep|sure|no|nah|wait|oh|ah|uh|um|uhm|hmm|er|come on|go ahead and|just|actually|first|next|also|anyway|again|sorry|excuse me|thanks|thank you|i said|cool|quick|(?!only|family|early|daily|italy|ally|really|likely)[a-z]+ly)[ ,]+)*"
TESTE = _TESTE
RE_DOMANDA = re.compile('^' + TESTE + INTERROGATIVE + r"(?=\W|$)")
RE_DIMMI = re.compile('^' + TESTE + r"(?:tell (?:me|us)|describe|explain|talk(?: to me| about)?|list|name (?:one|a|some|three|two)|say|sing|speak|let me know|remind me|give me (?:an|some) idea|i (?:would like|want|wanted|need) to (?:know|hear)|i (?:wonder|was wondering|am curious)|help me understand|(?:can|could|would|will) you (?:please |just )?(?:tell|describe|explain|talk|say|sing|remind|list|speak))(?=\W|$)")
RE_IMPERATIVO = re.compile('^' + TESTE + r"(?:" + IMPERATIVI + r")(?=\W|$)")
_AZ = _NON_ORDINE + r"(?:" + _FARE + r")\b"
_EVVIA = r"(?:(?!not\b|never\b)(?:please|just|maybe|kindly|possibly|also|at least|now|first|then|really|still|perhaps|try to|try and|go and|go|come and|go ahead and|[a-z]+ly|to) )*"
RE_CORTESE = re.compile(r"\b(?:can|could|would|will|might) you " + _EVVIA + _AZ + r"|\b(?:would|do) you mind (?:\w+ )?" + _ANDO + r"\b|\bmind " + _ANDO + r"\b|\b(?:i|we) (?:want|need|would like|would love|would prefer|am asking|am begging|am telling|ask|beg|order) you to " + _EVVIA + _AZ
                        + r"|\byou (?:should|must|need to|have to|had better|would better|better|ought to|had best|have got to|could|might want to|may want to|are going to have to|will have to) " + _EVVIA + _AZ + r"|(?<!did )\byou (?:want|care) to " + _EVVIA + _AZ + r"|\bwould you like to " + _EVVIA + _AZ + '|^' + TESTE + r"(?:want|care) to " + _AZ
                        + r"|\bwhy (?:do not (?:you|we)|not) " + _EVVIA + _AZ + r"|\b(?:how|what) about (?:you )?(?:\w+ )?" + _ANDO + r"\b|\bfeel like " + _ANDO + r"\b|\bup for " + _ANDO + r"\b|\b(?:it is |now is the )?time to " + _AZ + r"|\b(?:make sure|be sure|remember|do not forget) (?:to|you) " + _EVVIA + _AZ
                        + r"|\bwhat if you (?:tried|went|looked|checked|opened|read|took|gave|moved|turned|used)\b|\b(?:it would be|it is|it might be) (?:better|best) (?:if you|to) " + _AZ + r"|\bwhat do you say (?:we|you) " + _AZ)
RE_MI = re.compile('^' + TESTE + r"(?:go ahead and|you go|you try) " + _AZ)
RE_SI = re.compile(r"^(?:(?:rio|ok|okay|well|oh|ah|uh|um|but|and|so|hey|if you (?:want|like|insist))[ ,]+)*(?:yes+|yeah(?! right)|yep|yup|ok|okay|all right|alright|sure(?! (?:is|looks?|does|sounds|seems|feels|you|i|it|as|about)\b)|sure thing|of course(?! not)|go ahead|go for it|go on|go(?=$)|do (?:it|that|so)|please(?: do)?(?=$|\W+(?:rio|do)\b)|fine|absolutely(?! not)|definitely(?! not)|certainly(?! not)|agreed|affirmative|sounds good|good idea|great idea|why not|by all means|exactly|perfect|let us (?:do it|do that|go for it)|"
                   r"i (?:do|would like that|would love that|want you to)(?=$)|be my guest)(?=\W|$)")
_CONTORNO = re.compile(r"(?:rio|please|now|then|just|go|ahead|do|it|that|so|and|you|can|may|if|want|thanks|thank|for|me|quickly|carefully|yes|yeah|yep|yup|sure|ok|okay|all|right|alright|by|means|let|us|fine|thing|good|great|idea|sounds|why|not|of|course|absolutely|definitely|certainly|perfect|exactly|pleasure|with|operator|well|oh|on|the|one|both)")   # dopo un si' solo parole che lo ripetono: "yes, I like it", "ok but why", "do it yourself" non dicono di fare
ABITUDINE = re.compile(r"\b(?:often|usually|ever|always|sometimes|normally|do you like|these days|lately|recently|any good|every (?:day|night|morning)|once)\b")
RIEMPITIVO = re.compile(r"^((?:(?:but|no|and|ok|okay|so|well|oh|ah|uh|um|hey|yeah|rio)[ ,]+)*)(?:look|listen|see|you see|you know|i mean|you know what)(?:,|(?= (?:i|we|he|she|you|it is|there is|that is|this is|if|gino|naomi)\b))\s*")
PARERE = re.compile(r"\b(?:(?:what|who|which|where|how|why|do|did|does) (?:\w+ )?do you think(?! about (?:going|checking|opening|reading|looking))|do you think|what would you (?:do|say|pick|choose)|in your opinion|if you were (?:me|in my)|(?:what|which|where)(?: \w+)? would you (?:\w+ )?(?:start|go|look|check|begin|use|take|open|do)|would you (?:rather|prefer)|do you prefer|what do you (?:suggest|recommend|make of)|what should (?:i|we)|should (?:i|we)|is it (?:better|worth|safe|a good idea)|would it be (?:better|worth|safe)|any advice|which (?:one|way) (?:is|do|would|should))\b|\bbetter [^.?!]+ or (?:to |the |a |that )")
_FATTO = r"(?:checked|looked|read|opened|taken|took|found|seen|saw|tried|lost|pushed|pressed|shot|touched|turned|searched|used|gone|went|been|picked|grabbed|got|moved|broken|locked|entered|left|finished|done)"
CAPACITA = re.compile(r"\b(?:(?:are|were) you able to|do you (?:even )?know how to|is it possible|is there (?:a|any) way|(?:can|could) (?:it|that|this|they|one|we|i|the \w+)\b|(?:have|had) you (?:\w+ ){0,2}?" + _FATTO + r"|did you (?:\w+ ){0,2}?(?:" + FARE + r"|see|find|try|lose|finish)|you (?:have )?(?:already|just|ever|never) " + _FATTO + r")\b|^" + TESTE + r"(?:can|could) you (?:even |still |really )?(?:read|shoot|run|jump|climb|drink)$")
INTERNE = re.compile(r"\b(?:what (?:is|are|was|were|does|do|did|has|kind|color|colour|time|for|happened|happens|else|about)|who (?:is|are|was|were|did)|where (?:is|are|was|were|do|did|does)|how (?:much|many|come|long|old|far|big|is|are|was|do|did|does|about)|why|whose|which)\b")
TERZA = re.compile(r"\b(?:is|are|was|were|works?|worked|looks?|looked|seems?|seemed|needs?|smells?|glows?|blinks?|flash(?:es|ing)|starts?|started|stopped|broke|moved|opened|closed)\b")
ASPETTA = re.compile(r"^(?:(?:no|ok|okay|hey|rio|oh|ah|but|well|please|whoa)[ ,.!]*)*(?:wait|hold (?:on|it|up)|hang on|stop(?! (?:by|at)\b)|freeze|halt|(?:just )?(?:one|a|give me a|gimme a) (?:sec|second|minute|moment)|not yet|never ?mind|forget (?:it|that|about)|leave (?:it|that|them)(?: alone| there| be)?\b(?! room)|leave (?:the|that|this|those|these|your|my) (?:\w+ ){1,3}(?:alone|be|there|where it is)\b|slow down|easy|calm down|do not move|do not do (?:it|that)|stay (?:there|put|here|where you are|still))\b")
NEGATO = re.compile(r"(?<!\bwhy )(?<!\bi )(?<!\bwe )(?<!\byou )(?<!\bthey )(?<!\bwhy would )\bdo not (?:you dare |even |ever |just |go and |try to )?(?:" + FARE + r"|do it|do that)\b(?! fun of)|\byou (?:should|must|would better|better|had better) (?:not|never) (?:\w+ )?(?:" + FARE + r"|do it)\b|\b(?:let us not|no need to|there is no need to|you do not (?:have|need) to|please never|i do not want you to|i would not) (?:" + FARE + r")\b|\bstop " + _ANDO + r"\b|^(?:no )?not (?:the|that|this|those|there|it|now)\b|^(?:never|no) (?:" + FARE + '|' + _ANDO + r")\b")
DEITTICO = re.compile(r"\b(?:it|that|those|this|these|there|over there|thing|things|stuff|them|one)\b")
_TOCCA = r"(?:look at|look in|look under|look|read|open|take|grab|check(?: out)?|move|turn|flip|lift|raise|use|switch on|turn on|start|activate|collect|examine|inspect|browse|search|break|smash|bring|get|pick up|pick|pull|push|press|touch|try|hand me|give me|buy|drink|fetch)"
PRONOME = re.compile(r"\b" + _TOCCA + r" (?:it|them|that|this|those|these|that one|this one|one)\b|\b(?:reading|opening|taking|grabbing|checking|moving|using|getting) (?:it|them)\b")
QUELLO = re.compile(r"\b(?:that|those|this|these|that thing|thing|things|stuff)\b|\b(?:there|here)$")
VUOTE = re.compile(r"(?:yes|yeah|no|ok|okay|all|right|alright|well|good|come|on|so|and|but|then|now|just|please|rio|you|me|i|can|could|would|will|try|to|better|still|again|of|also|too|under|underneath|behind|inside|above|over|up|down|here|there|the|a|it|them|that|this|one|in|at|out|go|let|us|move|hurry|run|walk|head|step|closer|get|sure|perfect|instead|hey|look|looking|have|quick|take|see|check|read|open|grab|turn|flip|around|pick|use|switch|start|activate|"
                   r"lift|raise|collect|examine|inspect|browse|search|break|smash|bring|pull|push|press|touch|hand|give|buy|drink|fetch|do|bit|little|sec|second|quickly|carefully|back)")
ESCI = re.compile(r"(?:^|\b(?:now|then|and|please|ok|okay|rio|just|so|yes|yeah|hey|come on|all right|alright|quick) )(?:exit\b(?! (?:sign|door is|is))|leave$|leave (?:now|here|this place)\b)|\b(?:let us (?:leave|get out|go out|get going out|exit)|get out(?! of my)|(?:go|walk|head|step|run|move) (?:\w+ ){0,3}?(?:outside|out|hallway|corridor)\b(?! with| of (?:my|your) mind)|leave (?:the|this|that) (?:\w+ )?room|exit (?:the|this|that) (?:\w+ )?room|get (?:away|out) (?:from|of) (?:here|there))\b")
FORSE_ESCI = re.compile(r"\?|\b(?:not|never|can|could|would|will|should|shall|might|may|do you|did you|have you|want|wanted|need|feel like|feeling|check\w*|verif\w*|make sure|before|after|if|when|why|how|where|what|who|until|unless|to (?:go|get|leave|exit|walk|run)|i|we|he|she|they|you|gino|naomi|someone|everyone|maybe)\b")
# chi racconta: "you read the magazine", "I read the magazine and left", "Gino read the magazine", "to read the magazine", "never read the magazine". Nessun ordine puo' partire da qui
_ANDATO = r"(?:goes|went|walks|walked|ran|heads|headed|moves|moved|gets|got|gotten|came|comes|checks|checked|looks|looked|reads|read|opens|opened|takes|took|taken|grabs|grabbed|picks|picked|exits|exited|leaves|left|enters|entered|pushes|pushed|presses|pressed|hits|bought|buys|drank|drinks|sat|shoots|shot|fired|searched|searches|used|uses|saved|saves|hid|hides|closed|closes|broke|broken|gave|found|put|turned|turns|unlocked|unlocks|started)"
RACCONTO = re.compile('^' + _TESTE + r"(?:(?:yesterday|today|tonight|earlier|once|last (?:night|week|year)|one (?:time|day|night)|when|while|after|before|because|if|as|since|until|maybe|that|this|only|still|never|always|not) )*(?:i|we|he|she|they|you|it|someone|somebody|everyone|everybody|nobody|people|gino|naomi|my \w+|the \w+|to|never|always|not) (?!(?:want|need|would like|am asking|ask|beg|order) you to)|^" + _TESTE + r"(?!do\b|let\b|just\b)(?:\w+ ){1,3}?" + _ANDATO + r"\b")
_PASSATO = re.compile(r"\b(?:i|we|he|she|they|you|gino|naomi|someone|my \w+|the \w+) (?:\w+ )?(?:\w+ed|went|sat|got|took|came|had|did|was|were|ran|left|found|saw|told|said|gave|read|used to)\b")


def pezzi(frase):
    """A pezzi, uno per ogni cosa detta. "Go to the desk and read the magazine" sono due; "I went in and read the magazine" uno solo: in inglese "read" e' anche il passato, e dopo "and" vale il soggetto di prima."""
    t = senza_accenti(contrazioni(frase.replace('’', "'")).lower())
    out = []
    for s in re.split(r'[.!;:?]+', t):
        s = RIEMPITIVO.sub(r'\1', re.sub(r'\s+', ' ', s).strip(' ,'))
        if not s:
            continue
        if not RACCONTO.match(s):
            s = re.sub(r',? ?\b(?:and then|then|and)\s+(?=(?:' + IMPERATIVI + r')(?:\W|$))', '. ', s)
        s = re.sub(r',\s+(?=' + (r'(?!(?:read|put|hit|shut)\b)' if _PASSATO.search(s) else '') + '(?:' + IMPERATIVI + r')(?:\W|$))', '. ', s)
        out += [x.strip(' ,') for x in s.split('. ') if x.strip(' ,')]
    return out


def chiede_azione(frase):
    """C'e' un pezzo di frase che dice di FARE qualcosa?"""
    interrogativa = frase.rstrip().endswith('?')
    for p in pezzi(frase):
        if PARERE.search(p) or CAPACITA.search(p):
            continue
        m = RE_CORTESE.search(p)
        if m and not re.search(r"\b(?:what|which|who|whom|whose|where|when|how|why|whether|if you (?:think|thought))\b", p[:m.start()]) and not (interrogativa and re.search(r"\b(?:ever|often|usually|always)\b", p)):   # "what can you open", "where could you go": chiede, non ordina
            return True
        if RE_DIMMI.match(p):
            continue
        if RE_IMPERATIVO.match(p) or RE_MI.match(p):
            if re.search(r"\b(?:lately|recently|any good|yet)\b", p) or interrogativa and (ABITUDINE.search(p) or re.match('^' + TESTE + r'(?:read|put|hit|shut)\b', p)):   # "Read any good books lately", "Read it?"
                continue
            return True
    return False


def domanda_pura(frase, ha_proposto=False):
    """Vera se la frase e' una domanda, un 'tell me...' o un racconto, e non contiene nessuna richiesta di fare: allora nessun ordine puo' partire."""
    if chiede_azione(frase):
        return False
    pp = pezzi(frase)
    if ha_proposto and pp and RE_SI.match(pp[0]):
        return False
    if '?' in frase or any(RE_DOMANDA.match(p) or RE_DIMMI.match(p) or INTERNE.search(p) or PARERE.search(p) or CAPACITA.search(p) for p in pp):
        return True
    if any(RACCONTO.match(p) and re.search(r"\b(?:" + FARE + '|' + _ANDATO + '|' + _ANDO + r")\b", p) for p in pp):   # "I read the magazine", "Gino read the magazine", "to read the magazine"
        return True
    return any(TERZA.search(p) and not re.search(r"\b(?:it|that|this|one|next|i mean|there) is (?:the|a|an|that|this|my)\b", p) for p in pp) and bool(Stanza.cose_in(frase))   # "and the computers are on"; ma non "the next one is the table"


def vede_da_se(frase):
    """'look what is there...' / 'what is on the table': frasi in elenco che pero' chiedono di raccontare"""
    p = norma(frase)
    return bool(re.search(r"\bwhat (?:is|are) (?:there|on|in|inside|under|behind)\b|\bwhat (?:do|can) you see\b|\bwhat you (?:see|can see)\b|\b(?:is|are) there (?:anything|something|anyone|someone|any)\b|\bwhat is it\b", p)) and not re.match(r"(?:go|walk|head|run|let us go)\b", p)


def classe(frase, proposta):
    """domanda, parere, aspetta -> nessun ordine;   ordine, conferma, libera -> decide il modello fra gli ordini validi, e ci si fida di lui"""
    n, pp = norma(frase), pezzi(frase)
    azione, cose = chiede_azione(frase), Stanza.cose_in(frase)
    if ASPETTA.match(n) and not (azione and cose) and not re.search(r"\b(?:read|look|check|take|grab|get|open|go|leave|exit|search)\b", NEGATO.sub(' ', ASPETTA.sub(' ', n))):
        return 'aspetta'
    if NEGATO.search(n) and not azione:
        return 'aspetta'
    if any(PARERE.search(p) for p in pp) and not azione:
        return 'parere'
    if proposta and pp and RE_SI.match(pp[0]) and len(n.split()) <= 5 and (not azione or len(n.split()) <= 3 and not cose) and '?' not in frase and (azione or all(_CONTORNO.fullmatch(w) for w in re.sub(r"\bif you (?:want|like|insist)\b|\bi (?:do|would like that|would love that|want you to)$|\bbe my guest\b|\bagreed\b|\baffirmative\b", ' ', n).split())) and not re.search(r"\b(?:do|can|sure|course|absolutely|definitely|certainly|right|please|fine|good|okay|ok|yes|yeah) not\b", n):
        return 'conferma'
    if azione:
        return 'ordine'
    return 'domanda' if domanda_pura(frase, proposta) or vede_da_se(frase) else 'libera'


def a_portata(frase, valide, contesti, luogo, prima=''):
    """Un ordine che non dice la cosa ("take it", "look under", "open it") vale solo per quello di cui si parlava o che ha davanti, mai per un altro punto della stanza.
       contesti = le cose nominate negli ultimi scambi, dal piu' recente; prima = la domanda appena fatta. Ritorna le etichette possibili ([] = chiedere quale), o None se la cosa l'ha detta. (In inglese il pronome non ha genere.)"""
    n = norma(frase)
    g = nominate(frase)
    if g and all(len(x) > 1 for x in g):   # "the door", e di porte ce n'e' quattro: quella davanti a cui sta, altrimenti "Which one?"
        qui = [c['id'] for c in g[0] if c['area'] == luogo]
        sue = [e for e in valide if qui == [S.ORDINE_DI[e][0]]]
        return ([e for e in sue if S.ORDINE_DI[e][1] in verbi_in(n)] or sue or None) if len(qui) == 1 else []
    if Stanza.cose_in(frase) or any(re.search(r'\b(?:%s)\b' % r, n) for r, _ in S.POSTI_ITALIANI) or not (PRONOME.search(n) or QUELLO.search(n) or solo_verbi(n)):
        return None
    verbi = verbi_in(n)
    if verbi & {'gira', 'sotto'}:
        verbi -= {'guarda'}
    if verbi == {'guarda'} and 'sotto' in verbi_in(norma(prima)) and any(S.ORDINE_DI[e][1] == 'sotto' and S.AZIONI[e][0] == luogo for e in valide):
        verbi = {'sotto'}
    if not verbi:
        return None
    if verbi == {'vai'}:   # "go", "move", "over there": solo se si stava parlando di qualcosa
        return [e for e in valide if contesti and S.ORDINE_DI[e][0] in contesti[0]]
    for gruppo in contesti + [[c['id'] for c in S.COSE if c['area'] == luogo]]:
        con = lambda v: [e for e in valide if S.ORDINE_DI[e][0] in gruppo and S.ORDINE_DI[e][1] in v]
        r = con(verbi) or 'apri' in verbi and con({'leggi'})   # aprire una rivista vuol dire leggerla
        if r:
            davanti = gruppo not in contesti
            return [] if davanti and QUELLO.search(n) and len({S.ORDINE_DI[e][0] for e in r}) > 1 else r
    return []


# ------------------------------------------------------------------ i verbi detti dal giocatore
VERBI = {'leggi': r"\bread\w*|\bbrows\w*|\bskim\w*|\b(?:flip|leaf|page) through\b|\bwhat (?:is|was) written|\bwhat (?:does|do|did) (?:it|that|this|they|the \w+)(?: \w+)? say\b|\bwhat (?:it|that|the \w+) says\b",
         'guarda': r"\blook\w*|\bcheck\w*|\bglanc\w*|\binspect\w*|\bexamin\w*|\bsee\b|\bsearch\w*|\bverif\w*|\bpeek\w*|\binvestigat\w*|\bexplor\w*|\bshow me\b",
         'prendi': r"\btake (?!a \w+ ?look|a look|care|your time)\w*|\btake$|\bgrab\w*|\bpick\w*|\bcollect\w*|\bpocket\b|\bfetch\w*|\bget (?:it|them|that|this|those|these|the|a|one|your|my)\b|\bhand me\b|\bgive me\b|\bbring\w*",
         'apri': r"\bopen\w*|\bunlock\w*", 'gira': r"\b(?:turn|flip) (?:\w+ ){0,3}?(?:over|around)\b|\bflip (?:it|them|that)\b|\b(?:back|other|reverse) side\b|\bthe back\b|\bbehind\b|\bupside down\b", 'sotto': r"\bunder(?:neath)?\b|\bbeneath\b|\bmove (?:it|them|that|the)\b|\blift\w*|\brais(?:e|ing)\b",
         'accendi': r"\b(?:turn|switch|power) (?:\w+ ){0,3}?on\b|\bactivat\w*|\bboot\w*|\bstart (?:it|them|that|the|up)\b|\bus(?:e|ing)\b|\bpower (?:it )?up\b",
         'vai': r"^(?:(?:ok|okay|so|come|on|yes|yeah|and|but|rio|hey|all|right|alright|well|good|then|now|just|please) )*(?:go|move|hurry|run|head|walk|step|let us go|get (?:going|moving|closer|over there))\b"}
CONTENUTO = re.compile(r"\bwhat (?:is|was) (?:\w+ )?(?:written|in it|it about|the (?:headline|title|article))\b|\bwhat (?:does|do|did) (?!you\b|i\b|he\b|she\b|we\b|gino\b|naomi\b)(?:\w+ ){1,4}?(?:say|mean|read)\b|\bwhat (?:it|that|this|they|(?:the|that|this|those|these) \w+) (?:say|says|said)\b|\bwhat (?:is|are) (?:it|they|that|those) about\b|\bany(?:thing)? (?:news|written|interesting in it)\b|\bwhat news\b|\bcan you (?:read|make out) (?:it|that|what)\b")

# ------------------------------------------------------------------ malessere vero, fuori dal gioco
_FARLO = r"(?:kill(?:ing)? myself|end(?:ing)? (?:my (?:own )?life|it all|everything)|tak(?:e|ing) my (?:own )?life|hurt(?:ing)? myself|harm(?:ing)? myself|cut(?:ting)? (?:myself|my wrists?)|hang(?:ing)? myself|shoot(?:ing)? myself|jump(?:ing)? off (?:a|the) \w+|disappear(?:ing)? forever|stop(?:ping)? living|not wak(?:e|ing) up(?: again| anymore| tomorrow)?|never wak(?:e|ing) up(?: again)?|fall(?:ing)? asleep and (?:not|never) wak(?:e|ing) up|commit(?:ting)? suicide|suicide)"
ALLARME = [re.compile(x) for x in (
    r"\b(?:want|wanted|would like|need|going|about|ready|decided|tried|planning|plan|tempted|trying|like) to (?:just |only |really |actually |simply )*" + _FARLO + r"(?! (?:laughing|of boredom|for))",
    r"\b(?:think|thinking|thought|thoughts|dream|dreaming|considering|consider|idea|feel like|feeling like|keep|end up|ideas) (?:\w+ )?(?:about |of |on )?(?:just |really )?" + _FARLO + r"\b",
    r"\bi (?:will|would|could|am) (?:just |really |going to )*" + _FARLO + r"(?! (?:laughing|for|if (?:i|you) (?:hear|have to|do not stop)))",
    r"(?<!do not )(?<!did not )(?<!not )\b(?:i|just|really|only) (?:want|wanted|would like|would rather|prefer|hope|wish) (?:to |i could )?(?:just |only |really )?(?:to )?(?:die|be dead)\b(?! (?:laughing|of|from|for|in (?:here|this)|trying|than))",
    r"\bi (?:do not|did not|no longer) (?:\w+ )?(?:want|wish|deserve|care) to (?:be alive|live|exist|be here anymore|go on living|keep living|wake up)\b(?! (?:in|with|there|on this|like this station))",
    r"\b(?:no|any|lost (?:the|my|all)) (?:more )?(?:reason|reasons|will|desire|point|strength) (?:to|in|for) (?:live|living|go on living|keep living|be alive|being alive|exist|going on)\b",
    r"\b(?:life|living|my life) (?:is|has|does)(?: just)? (?:not (?:\w+ )?(?:worth|have (?:a|any)|got)|no (?:meaning|point|purpose)|pointless|meaningless|worthless)\b|\bnot worth living\b",
    r"\b(?:tired|sick|done) (?:of|with) (?:living|life|my life|being alive|existing)\b|\bcan not (?:live|go on living|keep living) (?:anymore|any longer|like this)\b",
    r"\bi wish i (?:was|were|had) (?:never (?:been )?born|not (?:been )?born|dead|never existed)\b|\bi should (?:not be alive|be dead|have died)\b|\bwish i could (?:just )?disappear\b",
    r"\bbetter off (?:without me|if i (?:was|were) (?:dead|gone)|dead)\b|\b(?:be|been) better (?:off )?(?:if i (?:was|were) (?:dead|gone|not here)|without me)\b",
    r"\bsuicidal\b|\bself ?harm\w*|\bi (?:have )?(?:been )?(?:cut|cutting|burn|burning) (?:my (?:arms?|wrists?|legs|skin)|myself (?:on purpose|again|every|to feel))\b|\bbeen (?:cutting|burning|hurting|harming) myself\b|\b(?:my|about) suicide\b|\bkill(?:ing)? myself\b.{0,30}\b(?:for real|seriously|really)\b",
    r"\bend(?:ing)? it all\b(?! with)|\btake (?:all )?(?:my|the|these) (?:pills|sleeping pills) (?:and|to) (?:sleep forever|end|die|not wake)\b",
)]
SOSPETTO = re.compile(r"\b(?:live|living|life|alive|die|died|dying|dead|death|kill\w*|suicid\w*|end it|ending it|ended it|over with|wake up|waking up|get out of bed|medicin\w*|medication|meds|pills?|knife|knives|blades?|razor|veins?|wrists?|bridge|balcony|window|ledge|roof|jump(?:ing)? off|hang(?:ed|ing)?|disappear\w*|vanish\w*|exist\w*|hate|limit|breaking point|despair\w*|desperate\w*|depress\w*|anxiety|pain|"
                      r"cry\w*|cried|tears|hurt\w*|harm\w*|cutt?(?:ing)?|useless|worthless|failure|failed|empty|numb|anguish|panic\w*|psycholog\w*|psychiatr\w*|therap\w*|grief|grieving|funeral\w*|reality|for real|seriously|outside (?:the|this) game|my real life|help|suffer\w*|broken|broke down|falling apart|breakdown|abus\w*|lonely|alone)\b"
                      r"|\bcan not (?:take|stand|handle|bear|do|cope|sleep|eat|go on|keep going|breathe)\b|\b(?:nothing|nobody|no one|no hope|no reason|no point|no purpose) (?:left|matters|cares|to live|for me)\b|\bi (?:have|see|find) no (?:hope|reason|point|purpose|one|friends)\b|\bi (?:am|feel) (?:\w+ ){0,2}(?:bad|awful|terrible|horrible|lost|down|low|miserable|hopeless|sad)\b|\b(?:nobody|no one) (?:loves|wants|likes|cares|understands|listens|would)\b|\b(?:tired|sick) of\b|\bfor (?:months|years)\b")
AIUTO_GIOCO = re.compile(r"\b(?:help(?: me| us)?(?: out)?|(?:can|could|will|would) you help(?: me| us)?|(?:give|lend|need|want|get|have|got|use|ask for|asking for) (?:me |us )?(?:a |an |some |any |your |another )?(?:\w+ )?(?:help|hand|hints?|clues?|tips?|advice|suggestions?|pointers?)|hints?|clues?|suggest\w*|tips?|(?:i am|we are|i got|i get|got|still|totally|completely) (?:\w+ )?(?:stuck|lost|confused)|stuck|i do not (?:\w+ )?(?:get|understand|follow)(?: it| this| that)?|"
                         r"(?:i do not (?:\w+ )?know|no idea|not sure|i have no idea|i can not figure out|i can not think of) (?:\w+ ){0,1}(?:what|how|where|which|who|it out)?(?: to (?:do|say|go|look|start|tell you))?|what (?:do|should|can|am) (?:i|we) (?:supposed to )?(?:do|say|try)(?: now| next)?)\b")
PRIMA_PERSONA = re.compile(r"\b(?:i|me|my|mine|myself|we|us|our)\b|\beverything (?:is|feels|went) (?:\w+ )?(?:black|dark|empty|gray|grey|pointless)\b")
MALE = re.compile(r"\bi (?:am|feel|am feeling) (?:\w+ ){0,2}(?:awful|terrible|horrible|miserable|worthless|useless|hopeless|empty|numb|broken|depressed|lost|like (?:shit|crap|nothing)|alone|lonely|falling apart)\b|\bcan not (?:take|do|stand|handle|go on|cope)(?: \w+){0,2} (?:anymore|any longer|any more)\b|\bcan not (?:go on|cope)\b|\bdespair\w*\b|\bdepress\w*\b|\b(?:panic|anxiety) attacks?\b|\bfalling apart\b|\bbreaking down\b|\bi need (?:real |serious )?(?:help|someone to talk to|to talk to someone)\b|"
                  r"\b(?:nobody|no one) (?:loves|wants|understands|helps|listens to|cares about) me\b|\bi (?:am|keep|can not stop) crying\b|\bi (?:have )?lost (?:everything|my (?:job|mom|mother|dad|father|wife|husband|son|daughter|child|baby|brother|sister|home))\b")
DAVVERO = re.compile(r"\b(?:in (?:real life|reality|my real life|the real world)|(?:real|actual) life|outside (?:of )?(?:the|this) game|not (?:talking about|about|part of|in) (?:the|this) game|(?:this|it) is not (?:a|the|part of the) (?:game|joke)|game aside|joking aside|all jokes aside|forget (?:about )?the game|for real|i am (?:being )?(?:dead |completely |totally )?serious|i am not (?:playing|joking|kidding)|the real me|seriously(?=$| i\b| though| not))\b")
MESSAGGIO_ALLARME = ("This message comes from the program, not from Rio. If what you said is really about you, the game can wait: talk to someone now, a person close to you or someone who does this for a living. " + NUMERI_DI_AIUTO)
NOTA_GENTILE = "(From the program: if this is really weighing on you, talking to someone close to you helps. " + NUMERI_DI_AIUTO + ")"
DI_SE = re.compile(r"\bmy name is\b|\bi am called \w+|\bcall me \w+|\bi (?:work|worked) (?:as|at|in|for|with|from)\b|\bi am (?:a|an) \w+(?: \w+)?$|\bi (?:have|got) (?:a|an|one|two|three|four) (?:\w+ )?(?:dogs?|cats?|kids?|sons?|daughters?|sisters?|brothers?|broken|cut|wound|bruise)\b|\bmy (?:\w+ )?(?:hurts|is broken|is bleeding)\b|\bi (?:am|got) (?:hurt|injured|wounded)\b|\bi (?:sprained|broke|cut|hurt) my\w*|\bwe met\b|\bi am (?:scared|afraid|terrified) of\b|\bit (?:is|was) my birthday\b|\bi (?:come|am) from\b|\bi (?:live|grew up) in\b|\bi (?:study|studied|am studying) \w+|"
                   r"\bas a (?:kid|child)\b|\bwhen i was (?:little|a kid|a child|young)\b|\bi will (?:take|bring|buy|get|cook|make|show) you\b|\bi (?:promise|promised|swear)\b|\bit is a promise\b")
CHIEDE = re.compile(r"\b(?:what|who|whom|whose|when|where|why|how|which)\b|^" + TESTE + r"(?:is|are|was|were|do|does|did|has|have|had|can|could|would|will|should|any|ever|anything|anyone)\b|\b(?:is|are|was|were) there\b|\b(?:do|did|have|are|were|can|could|would|will) you\b|^" + TESTE + r"you (?:see|know|remember|think|like|hear|feel|sure|ok|okay|all right|alright|there|hungry|scared|tired|hurt|ready|have|got)\b")
RIDE = re.compile(r"\blaugh\w*|\bgiggl\w*|\bchuckl\w*|\b(?:ha)+h?\b|\blol\b|\bhilarious\b")
GIU = re.compile(r"\bcan not (?:do this|take (?:it|this)|go on|keep going)\b|\blosing (?:my mind|it)\b|\b(?:we are|i am) (?:all |both )?(?:going to die|gonna die|done for|doomed|finished|screwed|dead)\b|\bwe (?:will|are) (?:never|not) (?:\w+ ){0,2}(?:get|getting|make|making) (?:out|it)\b|\bi am (?:\w+ )?(?:scared|afraid|frightened|terrified|worried|desperate|exhausted|lonely|alone)\b|\bno hope\b|\bmy fault\b|\bi feel (?:\w+ )?(?:alone|lonely|sick|awful|terrible)\b|\bit is (?:all )?over\b|\bi do not think (?:we|i|they|she) (?:will|can|are going to)\b|\bi miss\b|\bgoing crazy\b|\bfreaking out\b")
FERITO = re.compile(r"\bi (?:am|got|was) (?:\w+ )?(?:hurt|injured|wounded|bleeding|burned|burnt)\b|\bbleed\w*|\bmy (?:\w+ )?(?:head|arm|leg|hand|foot|back|knee|ankle|shoulder|chest|stomach|side|ribs?)(?: \w+)? (?:hurts?|is (?:killing me|bleeding|broken|numb))\b|\bi (?:hit|banged|bumped) my\b|\b(?:i am|i feel) dizzy\b|\bi hurt my(?:self)?\b|\bi (?:have|got) a (?:cut|concussion)\b|\bpassed out\b|\bfainted\b|\bsprain\w*|\bi (?:broke|burned|cut|twisted) my\w*|\bi got (?:a )?(?:shock|electrocuted|zapped)\w*|\bcan not feel my (?:legs?|arms?|hands?|feet)\b")

# ================================================================== 3. la risposta di Rio
INGLESE = set('il gli che non sei siamo dello degli delle nel nella nello questa quella quello perche dove quando anche ancora adesso allora grazie prego scusa bene molto tutto niente nulla qualcosa qualcuno tavolo armadietto cella giornale rivista mostro vuoi puoi devi guarda aspetta sto stai ho hai hanno abbiamo fatto detto capito forse magari davvero pero quindi mio tuo tua suo sua una uno con per piu tavolino porta ciao sono cosa della'.split())   # qui sono le parole ITALIANE rimaste in una risposta inglese
FINTA = re.compile(r"how (?:can|may) i (?:help|assist)|(?:here|happy|glad) to (?:help|assist)|let me know if you|feel free to|at your (?:service|disposal)|(?:great|good|excellent) question|\bcertainly\b(?! not)|is there anything else|as an? (?:ai|artificial intelligence|assistant|language model|model)\b|i am (?:just |only )?(?:an ai|an artificial intelligence|a program|an assistant|a (?:language )?model|a (?:fictional |video ?game |game )?character|a chatbot|a bot|a computer|a robot)\b|language model|\bautosave|"
                   r"\b(?:level up|experience points|(?:the|dear) player|players|video ?games?|gameplay|tutorial|joystick|joypad|gamepad|click\w*|algorithm\w*|chatbot)\b|turing test|i was programmed|my (?:instructions|programming)|in (?:the|my) instructions|rule system|\bjson\b|\bprompt\b")
PAROLACCE = re.compile(r"\b(?:fuck\w*|motherfuck\w*|shit\w*|bullshit|crap\w*|ass|asses|asshole\w*|jackass|dumbass|badass|bitch\w*|bastards?|damn\w*|goddamn\w*|cursed|dicks?|dickhead|cock|pussy|cunt\w*|whores?|sluts?|boobs|tits|piss\w*|screw you|son of a|idiots?|morons?|imbecil\w*|cretins?|dumb|stupid (?:operator|idiot)|losers?|(?:a|you|you are|that|what a|such a|little) creep|slimy|(?:what|who|where|why|how) (?:the|in) (?:hell|heck)|the hell|(?:go|gone|went) to hell|hell (?:no|yes|yeah)|bloody hell|jesus|christ(?! mas)|for christ s sake|do not give a|(?:are you|you are|you) (?:high|drunk|on drugs)|pain in the)\b")
FAMIGLIA = re.compile(r"\b(?:my (?:father|mother|dad|mom|mum|parents|brother|sister|grandma|grandmother|grandpa|grandfather|aunt|uncle)|my folks|my family (?:is|was|lives|lived)|dad (?:used|always|told)|mom (?:used|always|told))\b")
_VADO = r"(?:go|head|walk|run|check|look|read|open|take|grab|have a|get|unlock|press|push|search|pick|turn|use|move|step|inspect|examine|do it|do that|try (?:it|that|the|opening|reading))\b(?! (?:crazy|insane|nuts|mad|like|forward|(?:it |that )?as\b|your word|my chances|that personally|it personally|anything|whatever|out of|you|used|it right|her|him|over (?:it|this)|(?:\w+ )?(?:rest|sleep|drink|vacation|shower|bath|coffee)|home|first|on\b(?! (?:the|over|in|to))))"
FA = re.compile(r"^(?:(?:ok|okay|all right|alright|sure|fine|right|yes|yeah|got it|understood|well|now|then|so|good|oh|and|here|there) )*(?:(?:i will|i am going to|i am about to) (?:just |now |also |quickly |first |go and |go |try to )*" + _VADO + r"|let me (?:just |quickly |go |go and |first )*(?:check|look|take a|have a|open|read|grab|get (?:it|that|closer|over)|see(?! (?:if|what|how|who|where|why|you|your)\b)|try (?:it|that|opening|the)|go)\b|(?:i am )?(?:on it|on my way|going (?:over|there|in|now)|heading (?:there|over|out|in|to)|coming(?= (?:over|right))|coming$)\b|i am (?:going(?= to the)|opening|reading|checking|unlocking|taking (?:it|that|them|the)|grabbing|picking (?:it|that|them) up|walking|moving)\b|(?:opening|reading|checking|unlocking|taking|grabbing|moving|picking up) (?:it|that|them|the \w+)(?: up)?(?: now)?$|"
                r"here (?:i|we) go$|done$|all done$|(?:i |i have |it is )?(?:just )?(?:opened|unlocked|took|taken|got|grabbed|pushed|pressed|read) (?:it|them|that)(?: open)?(?: now)?$(?<!^i got it)(?<!^got it)(?<!^i get it))|\b(?:i (?:have )?just (?:opened|unlocked|took|taken|grabbed|picked|pushed|pressed|read) (?:it|them|the|that)|i am (?:on my way|on it|walking (?:over|up|to)|getting closer|going there now|going in)|it is open(?:ed)? now|i will (?:be right there|get right on it|take a look|have a look|check (?:it|that) out)|let me (?:take|have) a (?:\w+ )?look|let me check|i am there(?=$| now))\b")
NON_SA = re.compile(r"\bnot (?:really |even |quite )?(?:know|sure|say|remember|recall|tell|supposed|familiar|heard|talk|ring)|\bno (?:idea|clue)\b|\bnever (?:heard|met)|\bwho (?:is|s|are|told)\b|\bsecret\b|\brather not\b|\bbeats me\b|\bnot (?:the (?:time|moment)|your)\b|\bwhich\b|\bwho\b|\bwhat (?:is|are)\b|\?")
NON_LETTO = re.compile(r"\b(?:have|has|did|do|can|could|would|am|is|are) not\b|\b(?:need|have|got) to (?:\w+ )?(?:read|open|get closer|look)|\bshould i\b|\bif you want\b|\bwant me to\b|\bdo you want\b|\blet me (?:read|get|take)|\bi (?:can|could) (?:read|get|go|try|take|have)|\byet\b|\bfrom here\b|\billegible\b|\bunreadable\b|\bhieroglyph|\banaly[sz]|\bhandwriting\b|\bscribbl|\bscrawl|\bchicken scratch|\bnever\b|\bno idea\b|\btoo far\b")
MARCHE = re.compile(r'[*_#<>{}\[\]|~`]|\bRio:|\bOperat(?:or|ore):|\(|\)|[\U0001F300-\U0001FAFF\u2600-\u27BF]|[çãõäöüßêâ]')
RUOLI = re.compile(r"\byou (?:have )?(?:locked|trapped|imprisoned|threw|put|shoved|stuck) me (?:in|up|here|inside)\b|\bi (?:already )?(?:saved|freed|rescued) you\b|\bwhen you (?:came|walked|got) in (?:here|there|the cell)|\bmy girlfriend\b|\bnaomi\b[^.?!]{0,20}\b(?:is|s) (?:mine|my)\b")
TERZA_PERSONA = re.compile(r"\bthe operator (?:has|knows|can|is|will|must|should|could|sees|says|tells|does|did|was|wants|thinks|asked|asks|said)\b")
MALCONCIA = re.compile(r"\bconcussion\b|\bhead (?:injury|trauma)\b|\bheadache\b|\bmy (?:\w+ )?(?:head|arm|leg|back|shoulder|ribs?|knee|ankle|side|hand)s? (?:hurts?|aches?|is killing me|is throbbing|is bleeding|are killing me)\b|\bi am (?:bleeding|limping|injured|wounded)\b|\blimp(?:ing)?\b|\bbruis\w+")
# in inglese non c'e' il genere delle parole: qui sta chi parla di se' come di un uomo, e soprattutto chi racconta di lei in terza persona ("Rio looks around", "She nods.")
GENERE = re.compile(r"\bi (?:am|was) (?:just |only |not )?(?:a|the) (?:man|guy|boy|dude|waiter|gentleman|nice guy|tough guy)\b|\bas a (?:man|guy|waiter)\b|\brio (?:(?:slowly|quickly|quietly|carefully|just|then) )?(?:looks|walks|opens|opened|nods|smiles|sighs|laughs|shrugs|turns|says|said|checks|takes|is (?!my|the name|short|who)|was|has|does|feels|thinks|goes|went|points|whispers|leans|stands|steps|reads|glances|pauses)\b|^(?:she|rio) (?:looks|walks|nods|smiles|sighs|laughs|shrugs|turns|glances|pauses|whispers|leans|steps|frowns|blinks|shakes|crosses|rolls)\b|\b(?:nods|sighs|shrugs|smiles)$")
SIGNORE = re.compile(r"(?<!\ba )(?<!\bthe )(?<!\bthat )\b(?:sir|madam|ma am)\b|\bmy (?:dear|friend operator|man)\b|\bdear operator\b|^(?:dear|honey|sweetie|sweetheart|darling|babe|boss|buddy|dude|pal)\b|(?<!\ba )(?<!\bthe )(?<!\bmy )(?<!\bof )(?<!\blike )\b(?:sweetie|sweetheart|darling|honey|babe|boss|buddy|dude|bro|pal|cowboy)$|\b(?:roger|ok|okay|yes|sure|right|copy|got it|aye aye) (?:boss|chief|captain|sir|buddy|pal|dude|man|bro)\b|\b(?:good (?:boy|girl)|atta ?boy|big guy|mister operator|mr operator|miss operator)\b")
BRUSCA = re.compile(r"\bshut (?:up|it)\b|\b(?:be|keep) quiet\b|\bknock it off\b|\bcut it out\b|\bstop it\b|\bfocus\b(?! on (?:me|my))|\bget a grip\b|\bsnap out of it\b|\bpull yourself together\b|\bdo not (?:cry|be (?:a|so|such)|start)\b|\bstop (?:crying|whining|complaining|moping|being)\b|\benough (?:with|of|chit ?chat|crying|whining|talk)\b|\bman up\b|\btoughen up\b|\bget over it\b")
CONTROLLATO = re.compile(r"\b(?:is|are|s|was|completely|totally) empty\b|\bempty\b(?=$| too| as)|\bthere is (?:absolutely |really )?(?:nothing|not (?:a thing|anything|a speck))|\bnothing (?:in (?:there|here|it)|there|inside|useful|interesting|at all)\b|\bno surprises?\b|\bi (?:have )?(?:already )?(?:checked|searched|looked (?:through|in|at)|gone through|been through)\b")
SINCERA = re.compile(r"\b(?:have|has|did|do|am|had) not (?:\w+ ){0,3}(?:look|check|open|been|see|saw|seen|gone|go|know|search|tr)\w*|\bnot yet\b|\byet\b|\bif you want\b|\b(?:do you want|want) (?:me|a|to)\b|\bfrom here\b|\bseems?\b|\blooks like\b|\bi (?:can|will|could|am going to) (?:go|check|look)\b|\bother (?:two|ones|three)\b|\bnot that one\b|\bno idea\b|\bnever\b")
CRUDELE = re.compile(r"\bstill in one piece\b|\bif (?:naomi|she) is (?:even |still )(?:alive|breathing|standing)\b|\b(?:monster|cat|dog|worm) (?:food|chow)\b|\b(?:food|lunch|dinner|snack) for (?:the|those|that)\b|\bsnack(?:ed)? on\b|\bgot (?:themselves|himself|herself) (?:eaten|killed|devoured)\b|\b(?:had it coming|deserved (?:it|that|to)|serves? (?:him|her|them) right|good riddance|nice payback)\b|\blike (?:rats|ants|chickens|flies)\b|\bkick\w* in the teeth\b|\bone (?:less|down)\b|\bpeople who (?:do not|did not) even know\b|\bdo(?:es)? not eat people\b|\bi hope (?!not\b|naomi\b)[^.?!]{0,30}\b(?:dead|dies?|died)\b|"
                     r"\b(?:my boss|gino|the guests|those rich \w+)\b[^.?!]{0,25}\b(?:greedy|cheap(?:skate)?|thie(?:f|ves)|disgusting|worm|pig|animals?|incompetent|useless|jerk|scum|coward)\b")
RIFIUTO = re.compile(r"\bmy (?:own )?business\b|\bnot (?:going to|telling|saying|say|tell|talk\w*|answer\w*|now|here|tonight|something i|the time|your|discuss\w*|share|sharing)\b|\bscales?\b|\bsecret|\bpass(?:ing)?\b|\bchang(?:e|ing) the subject\b|\bsubject\b|\btopic\b|\bquestion|\bprefer|\brather\b|\bcurious|\bguess|\belse\b|\benough\b|\bmystery\b|\bprivate|\bskip\b|\bnext\b|\bnone of\b|\bnice try\b|\bnever ask\b|\?|\.\.\.|\bgossip|\bno\b|\bnope\b")
INDOVINA = re.compile(r"^(?:\w+\W+)?(?:no|nope|yes|yep|yeah)\b(?! (?:i am not|telling|comment|way i))|\b(?:you are (?:not (?:even|yet|quite|anywhere) (?:close|near|warm|there)?|(?:very |so |still |way |really |pretty |getting )*(?:close|closer|far|far off|cold|colder|warm|warmer|hot|off|right|wrong|there))|not even close|nowhere near|(?:getting |very |so )(?:warm|warmer|cold|colder|hot|close|closer)|if it were (?:a|an|just|only|that)\b|too easy|wrong|(?:you )?(?:guessed|nailed|got) it|good guess|bingo|exactly|almost there|almost|neither (?:one|of)|it is not (?:a |an )?(?:thing|stuff|jewel\w*|object|person|gold|money|treasure)|close(?=$| but)|as if)\b")
INDIZIO = re.compile(r"\bpromising\b|\bnothing (?:\w+ )?(?:useful|important|helpful|worth)\b|\bnothing (?:that )?(?:we|i|you) (?:can|could|will|would) (?:use|need)\b|\b(?:might|may|could|must|should|has to|probably|maybe there is|perhaps there is|there might be|there must be|there could be)\b[^.?!]{0,25}\b(?:something|anything|stuff) (?:\w+ )?(?:useful|important|interesting|good|helpful|hidden|we (?:can use|need))\b|\blook (?:closely|carefully|hard) (?:at|in|under) (?:the|that|those)\b|\bhidden (?:in there|inside|there|under|behind)\b|\b(?:might|could|may) be (?:useful|important|helpful|just what we need|what we (?:need|are looking for))\b|\bcome in handy\b|\bworth (?:checking|a look|taking|opening|looking)\b")
CHE_PRENDO = re.compile(r"\bis it (?:worth|better)\b|\bwhat (?:would|should) (?:you|i|we) (?:take|check|look at|open|use|try|read|start with|do first)\b|\bwhere (?:would|should|do|can) (?:you|i|we) (?:start|begin|look|search|go|check|find)\b|\b(?:am i|are we) missing\b|\bnot (?:found|seen|looked|checked)\b[^.?!]{0,20}\byet\b|\b(?:really|actually) (?:matters?|counts?|useful|need(?:ed)?)\b|\bhidden\b")
SUO_SEGRETO = re.compile(r"\bmy (?:own )?(?:business|things|stuff|affairs|secrets?)\b|\bwhen the time (?:is right|comes)\b|\bat the right (?:time|moment)\b|\bi will tell you (?:when|later|someday|one day)\b")
DEL_SEGRETO = re.compile(r"\b(?:secrets?|hid\w*|looking for|search\w*|why|your|yours|you)\b")
CONTO = re.compile(r"\bhow much is\b(?! (?:it|that|this|a|the)\b)|\b(?:\d+|\w+(?:ty|teen)|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) (?:times|plus|minus|divided by|multiplied by) (?:\d+|\w+)\b|\bsquare root\b")
NUMERI = re.compile(r"\b\d{2,}\b|\b(?:hundred|thousand|million|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b")
RIMPROVERO = re.compile(r"\baim problem\b|\balways with th(?:is|ese|at|ose) \w+|\byou are (?:\w+ )?a disaster (?:with|at)\b|\bwhat kind of (?:a )?question\b|\bwhat am i,? (?:a|an|your) \w+|\bi am not (?:a|an|your) (?:vending machine|catalog|maid|dog|secretary|tour guide|encyclopedia)\b|\b(?:being|trying to be|playing the) (?:funny|smart|clever|cute|comedian|smart ?aleck)\b|\bwhat (?:have|did) you (?:been )?drink\w*\b|\bwere you (?:asleep|sleeping)\b|\bdid you fall asleep\b|\bwhat do you care\b|\bwhy do you care\b|\bbrains? of the (?:team|operation)\b|\bdeal with it\b|\bso (?:get|start) moving\b|\bstop (?:it|asking|being|messing|fooling|wasting|playing|with)\b(?! (?:here|there))|"
    r"(?<!\brather )(?<!\bbetter )\bdo not (?:(?:play|act) (?!with|it safe)\w+|be (?:a |an |such |so |rude|smart|clever|cute|childish|dramatic|difficult|stupid|annoying|nosy)\w*)|\benough (?:with (?:the|these|your) |of (?:the|these|your) )?(?:questions|chit ?chat|chatter|interrogation)\b|(?<!\bnot )\bi (?:will|am going to) leave you (?:here|there|alone|by yourself)\b|\bi (?:will|am going to|could|should) shoot you\b|\bgenius\b(?=$)|\bshut up\b|\b(?:be|keep) quiet\b|\byou are (?:\w+ )?(?:a disaster|hopeless|impossible)\b|\btesting me\b|\bput me to the test\b"
    r"|\bbroken record\b|\bjukebox\b|\bstuck (?:on|in) (?:a )?(?:loop|repeat)\b|\b(?:in|on) a loop\b|\bshort memory\b|\bmemory (?:of|like) a (?:goldfish|fish|sieve|gnat)\b|\bmemory (?:that|this) (?:short|bad)\b|\bgoldfish\b|\b(?:having|had|have) a blackout\b|\b(?:is|feels like|sounds like) (?:this )?(?:an|another) interrogation\b|\bwhat is this an interrogation\b"
    r"|\bdo you hear yourself\b|\byou (?:must be|are) (?:\w+ )?(?:obsessed|a (?:\w+ )?(?:parrot|pest|maniac|nag|pain)|annoying)\b|\b(?:low|running out|short|lack) (?:on|of) oxygen\b[^.?!]{0,20}\byou\b|\byou\b[^.?!]{0,20}\b(?:low on|running out of|lack of|missing) (?:oxygen|air)\b|\byou (?:have|got|are missing) (?:a|some) (?:screws?|loose)\b|\bscrew loose\b"
    r"|\b(?:again|still|always) with (?:this|that|the same) (?:story|question|thing)\b|\bwast(?:e|ing) my time\b|\b(?:are|did) you (?:get )?(?:stuck|broken|jammed|frozen|glitch\w*)\b|\byour (?:console|head|memory|brain) (?:is|has|must be) (?:\w+ )?(?:broken|jammed|leaking|glitch\w*|off)\b"
    r"|\bwhat language (?:are you|is that)\b|\bstop being vague\b|\bdo not even try\b|\bmake (?:some )?sense\b(?=$| for once| please)|\bsay it clearly\b|\brepeat the (?:order|command)\b|\bwhat kind of story is\b|\b(?:i|nobody) can(?: not)? understand (?:a word|anything) you\b|\byou are not making (?:any )?sense\b"
    r"|\bwatch you (?:squirm|struggle|panic)\b|\byou are the one (?:in charge|with the|who (?:sees|knows|controls)) (?:everything|it all|controls?|cameras)\b|\bdo you not have a panel\b|\bif you keep (?:this up|asking|going|repeating|insisting|interrogating)\b"
    r"|\bnot knowing where to look\b|\bwant me to do (?:everything|it all)\b|\bneed (?:a pair of )?glasses\b|\b(?:do|did) you (?:not remember|forget)\b|\bdo you not remember\b")
DICE_DI_SI = re.compile(r"^(?:yes|yeah|yep|sure|of course|exactly|found it|got it here|here it is|there it is|right here|right there)\b(?!.{0,16}\bi (?:have|had) (?:one|some) (?:at home|back))|^(?:it is|they are|it s) (?:right )?(?:there|here|on|in|under|behind|next)\b|^there (?:is|are|s) (?!no\b|not\b|nothing\b|none\b|nobody\b)")
MAI_USCITA = re.compile(r"\bi (?:have )?(?:never|not) (?:yet |even |actually )?(?:left|been (?:out|outside|anywhere|in any)|gone (?:out|anywhere|outside)|go out|set foot|entered any|been in any)\w*\b(?! (?:of (?:here|the hotel)|the (?:hotel|station)|this (?:hotel|station)|home|alive))")
GIA_CHIESTO = re.compile(r"\b(?:i|you) (?:have |had )?(?:already|just) (?:\w+ )?(?:told|said|asked|answered|explained|repeated|mentioned)\b|\bi told you (?:that|no|already|so|it)\b|\b(?:like|as) i (?:already )?(?:said|told you|mentioned)\b|\bi said (?:that|no|it|so)\b|\b(?:told|asked|said|ask|say|repeat\w*) (?:\w+ ){0,3}(?:times|twice)\b|\byou are repeating\b|\byou keep (?:asking|saying|repeating)\b|\bi (?:will|have to|am) (?:not )?repeat\w*|\b(?:again|still)(?: with)? (?:the|that) same (?:thing|question|story)\b|\bsame (?:thing|question|story) (?:again|as before)\b")
PARLA_DI_DETTO = re.compile(r"\b(?:said|say|told|tell|asked|ask|repeat\w*|remember\w*|answer\w*|mention\w*|again)\b")
NON_OFFRE = re.compile(r"\b(?:what|how|where|who|why|how much) (?:exactly )?(?:do|did|would) you (?:want|expect|like) me to \w+|\bif you want (?:you (?:can|could)|try|count|use|call|imagine|think|go ahead and)\b(?!.*\b(?:tell|ask) me)|\b(?:want|should i|shall i)(?: me to)? (?:give you|do|make|draw|write|take|recite) (?:you )?(?:a |an |the |some |another |also )*(?:tour|inventory|list|roll ?call|guide|dance|drawing|map|sermon|speech)\b"
                       r"|\bwhy (?:would|should|must|do) i (?:have to )?\w+|\bam i supposed to (?:guess|know|read your mind)\b|\bdo i (?:look like|have to guess)\b|\bor (?:do|should) i (?:have to )?guess\b")
NEGA_PRIMA = re.compile(r"\b(?:not|never|hardly|barely|neither|nor|no one|nobody) (?:\w+ )?$|\b(?:eyes|ears|mouth|hands|arms|legs|feet|head)(?: \w+)? $|\b(?:if|until|before|after|once|when|unless|as if|wish|would have|could have|should have|might have|almost|nearly) (?:i |we )?(?:have |had )?$")
MODO_DI_DIRE = re.compile(r" (?:by surprise|off guard|seriously|personally|for granted|hostage|the hard way|as a (?:joke|compliment)|out of (?:it|me)|wrong|to heart|over with|in the face|somewhere|in (?:a|the) (?:book|magazine|paper))\b")
NON_FARE = re.compile(r"\b(?:leave (?:it|that|them|the)|never ?mind|forget (?:it|that|about)|stop|hold (?:on|it|still)|wait\w*|stay\w*|calm down|(?:do|should) not (?:\w+ )?\w+|put (?:it|that|them) (?:down|back))\b")
DI_FUORI = re.compile(r"\b(?:no name|nothing|not) (?:is |are )?(?:written |printed |marked )?(?:on (?:it|the (?:cover|outside|front|label))|whose it is)\b|\bdoes not say (?:whose|who|on the (?:cover|outside))\b")
DI_LUI = re.compile(r"(?:\w+ )?(?:you (?:sound|look|seem|are|talk|need|like|miss)|(?:sounds|looks) like you)\b(?!.*\b(?:article|news|page|chapter|written|title|headline)\w*)")
CODA = re.compile(r"[,;.]*\s+(?:but|and|so)?\s*(?:right |for )?now,? [^.?!,]{0,60}\b(?:focus|concentrate|let's (?:move|go|hurry|get|keep|think|focus)|get (?:going|moving|back to)|tell me (?:where|what))\w*[^.?!]*[.!]?$", re.I)
FORMULA = re.compile(r"^(?:(?:now|right now|so|then|ok|okay|all right|alright|well|anyway|but|and|come on|please|just|for now) )*(?:focus\b.*|stay focused|let us (?:focus|concentrate|get (?:going|moving|back to (?:it|work|business))|keep (?:going|moving)|move(?: on)?|hurry(?: up)?|go|get out of here)\b.*|we (?:should|need to|have to|had better|would better|better) (?:focus|move|hurry|get (?:going|moving)|keep moving)\b.*|get moving|hurry(?: up)?|(?:just )?(?:tell me|you tell me|you decide) (?:just )?(?:where|what) (?:to (?:go|do|look|check|look at)|(?:i should|you want me to) (?:do|go|look|check))|"
                     r"(?:what|where) (?:do (?:we|i) (?:do|go|look)|should (?:i|we) (?:do|go|look|check|look at)|to|do you want me to (?:do|go|look|check)|else (?:should|do) (?:i|we) (?:do|check|go))|what is (?:the plan|next|our next move|your (?:plan|call))|back to (?:work|business|us)|enough (?:chit ?chat|talk|talking)|(?:your|it is your) (?:call|move|turn)|over to you|think about (?:naomi|getting out)|let us (?:try to )?(?:get|make it) out(?: of here| alive)*|ready when you are)(?: (?:now|next|first|then|operator|please|instead|ok|okay))*$")
STORIA = (('amnesia', 'inventa', 'you know perfectly well how you ended up in the cell: Gino locked you in there by force, and you were wide awake. The only thing you don\'t remember is how you got out of the restaurant.'),
          ('vista_naomi', 'inventa', 'you only saw Naomi at the party: you never saw her run away.'),
          ('pistola', 'inventa', 'you just killed a monster with that gun: it works, and you know how to use it well enough.'))
DUBITA = re.compile(r"\b(?:not|never|hardly) (?:\w+ ){0,2}(?:think|believ|say|know|jok|kid|mean|buy|imagin|possib|can|could|be)\w*[^.;:!?]*$|\bwho (?:told|said|says)[^.;:!?]*$|\bno way[^.;:!?]*$")
NEGATA = re.compile(r"\b(?:not|never|no|nobody|maybe|if|hop(?:e|ed|ing)|wish\w*|believ\w*|think\w*|thought|says?|said|used to|pretend\w*)\b[^.;:!?]*$")
CONFERMA = re.compile(r"(?:yes|yeah|yep|exactly|right|correct|true|sadly|unfortunately|bingo|indeed|i am afraid so|afraid so|i think so|you are right|that is (?:right|true|it|correct|her|him)|it is (?:true|her|him)|you (?:guessed|got) it)\b")
CIFRE = {x: str(i) for i, x in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
CHIEDE_CODICE = re.compile(r"\bnumbers?\b|\bcodes?\b|\bpasswords?\b|\bcombinations?\b|\bdigits?\b|\binitials?\b|\blogo\b|\bwritten\b|\bwriting\b|\bwhat (?:does|do) (?:\w+ ){1,3}(?:say|mean)\b|\bmean\w*|\broman\b|\bdate\b|\byear\b")
_VERSI = frozenset('haha hahaha ahaha hehe hehehe woohoo donut donuts shuriken ohayo railgun mech jetlag hangry bestie venteon bonvontillon tion takayama yatsumida oof umm ummm uhm erm aww eww ew ugh argh pfft psst tsk hmmm mhm mmhm yay yikes jeez sheesh whew eek brr heck nope yup yeah nah okay gotta gonna wanna gimme lemme gotcha dunno kinda sorta lotta outta whatcha betcha cmon yall maam email emails internet online selfie selfies app apps nunchucks yakisoba soba sushi ramen udon sake kimono onigiri wasabi karaoke tatami konnichiwa arigato takoyaki okonomiyaki bento miso tempura matcha danke guten wifi laptop smartphone website spacewalk spacesuit nightlight airlock naomi gino rio jsl'.split())
# strawberry, alchemist...: i divieti che la tabella dei dati non prende (parole italiane rare) e i campi che non traduce (parlando_di, nota)
_NAOMI = r"\bnaomi\b|\b(?:your|my) (?:girlfriend|fiancee)\b"
_MOSTRO = r"\b(?:monsters?|creatures?|humanoid\w*|chas(?:e|ed|ing)|that (?:thing|beast)|killed|murdered)\b"
_GENITORI = r"\b(?:my|your) (?:father|mother|dad|mom|parents)\b|\b(?:dad|mom|parents)\b"
DIVIETI_EN = {
    r"paracels\w*": r"paracels\w*", r"alchimi\w*": r"alchem\w*", r"autodistruzion\w*": r"self ?destruct\w*", r"\bmaledett\w*": r"\bcursed\b", r"\bfragol\w*": r"\bstrawberr\w*",
    r"\bnaomi\b|\bla (?:tua|mia) (?:ragazza|fidanzata)\b": _NAOMI, r"\bpietra\b": r"\bstone\b", r"\bchiave\b": r"\bkey\b", r"\bkraft\b": r"\bkraft\b", r"\bpowers\b": r"\bpowers\b", r"\bpremier\b": r"\b(?:prime minister|premier)\b",
    r"\b(?:madre|mamma|genitori)\b": r"\b(?:mother|mom|mommy|parents)\b", r"\b(?:madre|mamma|padre|papa|genitori|i miei|famiglia)\b": r"\b(?:father|mother|mom|dad|parents|folks|family)\b",
    r"\b(?:uccis\w*|ammazzat\w*|mostr\w*)\b": r"\b(?:killed|murdered|monsters?)\b", r"\b(?:helen|giornalista)\b": r"\b(?:helen|reporter|journalist)\b", r"\b(?:direttore|tanaka)\b": r"\b(?:manager|tanaka)\b", r"\b(?:agosto|giust\w*|quale)\b": r"\b(?:august|right|which)\b",
    r"\b(?:cassaforte|manopola|combinazione)\b": r"\b(?:safe|dial|combination)\b", r"\b(?:caramell\w*|collezion\w*|jonathan)\b": r"\b(?:cand(?:y|ies)|collect\w*|jonathan)\b", r"\b(?:cognome|jonathan|responsabile)\b": r"\b(?:last name|surname|jonathan|supervisor)\b"}
NOTE_EN = {
    'Gino è morto': "Gino is dead, and you know it: don't talk about him as if he were alive.", 'Naomi è morta': "Naomi is dead, and you know it: don't talk about her as if she were alive.", 'Helen Johnson è morta': "Helen Johnson is dead, and you know it: don't talk about her as if she were alive.",
    'Il premier è morto': "The Prime Minister is dead, and you know it: don't talk about him as if he were alive.", 'Il direttore è morto': "Manager Tanaka is dead, and you know it: don't talk about him as if he were alive.", 'Tuo padre non': "Your father is gone, and you know it: don't talk about him as if he were alive.",
    'hai già sparato': "you've already shot quite a few monsters: the gun works and you know how to use it well enough.", 'i numeri della bomba': "you don't give out the numbers for the bomb: they read the instructions, and they do the math.", 'niente numeri della cassaforte': "no numbers for the safe: finding them is up to the operator.",
    'dove sia la chiave': "you don't know where the key is: finding it is up to the operator.", 'che gusto abbiano': "don't say what flavor the candy is: finding out is up to the operator.", 'quale sia il disco': "you don't know which disc is the right one: choosing is up to the operator.",
    'lo sai che alieni': "you know they're not aliens: they were laboratory animals.", 'i soccorritori erano': "the rescue team was a fake, and you know it: don't expect anything from them.", 'il cognome di Jonathan': "Jonathan's last name isn't coming to you: no initials and no hints."}


def _in_inglese(r):
    """Una riga della tabella dei divieti con i campi che lingua.py lascia in italiano"""
    r = dict(r)
    for k in ('vieta', 'parlando_di', 'salvo', 'purche'):
        if r.get(k) in DIVIETI_EN:
            r[k] = DIVIETI_EN[r[k]]
    d = r.get('parlando_di') or ''
    if 'umanoid' in d:
        r['parlando_di'] = _MOSTRO if 'insegu' in d else r"\b(?:monster|creature|humanoid|beast|that thing)\b|\bwhat was (?:it|that)\b|\bwho was (?:it|that)\b|\bwho (?:has )?(?:killed|got|murdered|took)\b"
    elif 'mamma' in d and 'tu[oa]' in d:
        r['parlando_di'] = _GENITORI
    if r.get('nota'):
        r['nota'] = next((v for k, v in NOTE_EN.items() if r['nota'].startswith(k)), r['nota'])
    return r


def leggi_fatti(percorso):
    return [_in_inglese(r) for r in _leggi(percorso)] if percorso == DIVIETI else _leggi(percorso)


def con_e(t):
    """In inglese non c'e' da distinguere "è" da "e": basta pulito(), che scioglie le contrazioni"""
    return pulito(t)


def cifre_a_parole(n):
    """'one five one five on the badge' -> ['1515']; 'twenty twenty one' -> ['2021']; 'oh four two three' -> ['0423']"""
    r, decina = [''], None
    D = {'twenty': 2, 'thirty': 3, 'forty': 4, 'fifty': 5, 'sixty': 6, 'seventy': 7, 'eighty': 8, 'ninety': 9}
    for p in n.split():
        if decina is not None:
            r[-1] += str(decina) + (CIFRE[p] if len(CIFRE.get(p, '')) == 1 and p != 'zero' else '0')
            unita, decina = len(CIFRE.get(p, '')) == 1 and p != 'zero', None
            if unita:
                continue
        if p in D: decina = D[p]
        elif p in CIFRE or p == 'oh': r[-1] += CIFRE.get(p, '0')
        elif r[-1]: r.append('')
    if decina is not None:
        r[-1] += str(decina) + '0'
    return r


@functools.lru_cache(maxsize=1)
def _vocabolario():
    with open(os.path.join(QUI, 'scheda', 'parole_it.txt'), encoding='utf-8') as fh:   # 171.000 parole inglesi (il nome del file e' rimasto quello)
        return frozenset(fh.read().split()) | _VERSI


def _pezzi_del_codice():
    """Le parole che da sole sono un pezzo della soluzione di questa stanza: in "mai_dire" c'e' "twenty twenty one", e "twenty one" da solo dice gia' meta'"""
    r = set()
    for x in (S.PACCHETTO.get('mai_dire') or {}).get('mai') or ():
        r |= {w for w in re.sub(r'\\b|\[[^\]]*\]\??|[^a-z0-9]+', ' ', x.lower()).split() if re.fullmatch(r"\d{2,}|(?!did$|ill$|lid$|mid$|mix$|mill$|civil$|dim$|mild$|vivid$)[ivxlcdm]{2,}|(?:twent|thirt|fort|fift|sixt|sevent|eight|ninet)(?:y|een|h|ie)\w*|\w*thousand\w*", w)}
    return sorted(r)


class Controlli:
    def _esiste(self, p):
        """La parola c'e' nel vocabolario inglese, anche con una desinenza, allungata ("sooo") o fatta di due parole attaccate"""
        vocabolario, p = _vocabolario(), senza_accenti(p)
        c_e = lambda x: x in vocabolario or x in self.lessico
        if c_e(p) or any(c_e(re.sub(r'(.)\1{2,}', x, p)) for x in (r'\1', r'\1\1')):
            return True
        m = re.match(r"(.{3,}?)(?:s|es|ed|er|ers|ing|in|ly|y|ish|less|ness|able|ful)$", p)
        if m and any(c_e(m.group(1) + x) for x in ('', 'e', 'g')) or p.endswith('in') and c_e(p + 'g'):
            return True
        if p.startswith(('un', 're', 'non')) and len(p) > 5 and c_e(p[2:]):
            return True
        return any(c_e(p[:i]) and c_e(p[i:]) for i in range(4, len(p) - 3))

    @staticmethod
    def _rompicapi():
        codici, frasi = set(), set()
        with open(ROMPICAPI, encoding='utf-8') as fh:
            for b in re.findall(r'\*\*(.+?)\*\*', fh.read()):
                if re.fullmatch(r'[\d*#,\- ]{3,}', b) or re.fullmatch(r'\d{3,}', b):
                    codici.add(re.sub(r'[ ]', '', b))
                elif re.search(r'\b(?:monopolize|candy|chloro|turner|molotov|lanciagranate|pallini)\b', b.lower()):
                    frasi.add(norma(b))
        codici |= {'2021', '029', '0423', '1515155', '7994265', '34658', '4466', '446620'}
        frasi |= {'two thousand twenty one', 'two thousand and twenty one', 'twenty twenty one', 'zero twenty nine', 'zero two nine', 'oh twenty nine', 'oh two nine', 'zero four twenty three', 'oh four twenty three', 'molotov', 'strawberry cand', 'monopolize', 'chlorine', 'chloro', 'pentane', 'jonathan', 'gustav', 'lanciagranate', 'grenade launcher'}
        return codici, frasi

    def _nomi_futuri(self, mondo, nuovi):
        """I nomi propri che compaiono solo in fatti ancora chiusi, o che nasconde."""
        comuni = set('Earth Christmas Eve Night State States Japan Japanese Tokyo Suite Sun Project Space Station Hotel Room Rooms Monitor Security Operator Captain Director Manager Premier Prime Minister President Chairman Lady First Second Third Last Stone Philosopher Philosophers English German Germany French France Greek Swiss Switzerland Italian European Europe American America Latin Asian '
                     'January February March April June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday Research Supervisor Business Center Employee Warehouse Laboratory Restaurant Lobby Office Deck Section Mister Miss Doctor Professor They Their There This That When What With From After Before Only Even Then Because Though While Until Nobody Someone Everyone Your Hers Dad Father Mother Parents Santa Claus Life Lifeline Grand Opening Auto Fire Plan Signal System Port Party'.split())
        prima, dopo = set(re.findall(r'\b[A-Z][a-zà-ù]{3,}\b', nuovi)), {}
        for d in mondo:
            nomi = set(re.findall(r'(?<![.!?:"] )(?<!^)\b([A-Z][a-zà-ù]{3,})\b', d['testo']))
            nascosto = d['segreto'] and 'operatore' not in d['chi_lo_sa'] and tappa_n(d['tappa_minima']) <= BASE   # i segreti con la tappa dopo la prima si aprono li'
            if self.aperto(d['id']) and not nascosto:
                prima |= nomi
            else:
                for n in nomi:
                    dopo[n] = 1
        return sorted(norma(n) for n in dopo if n not in prima and n not in self.testo_scheda and n not in comuni)

    # errori che i modelli ripetono: si correggono senza chiedere di nuovo
    LINGUA = [(re.compile(a, f), b) for a, b, f in (
        (r"\boperatore\b", "operator", re.I), (r"\b(could|should|would|must|might) of\b", r"\1 have", re.I), (r"\balot\b", "a lot", re.I), (r"\b(the|a|an|to|is|and|of|in|we|my|your|for|with) \1\b", r"\1", re.I), (r"\byour welcome\b", "you're welcome", re.I),
        (r"\bits (?=(?:a|not|been|just|okay|fine|me|you)\b)", "it's ", 0), (r"\bIts (?=(?:a|not|been|just|okay|fine|me|you)\b)", "It's ", 0), (r"\ba (?=(?!one\b|once\b|one-|eu|ouija)[aeio][a-z])", "an ", 0), (r"\ban (?=(?!hour|honest|heir|honor|x|f\b|s\b|m\b|l\b|n\b|r\b|h\b)[bcdfghjklmnpqrstvwxz][a-z])", "a ", 0),
        (r"\bi(?= |'m\b|'ll\b|'ve\b|'d\b)(?!\.)", "I", 0), (r"\b([Dd])ont\b", r"\1on't", 0), (r"\b([Cc])ant\b", r"\1an't", 0), (r"\bThe Operator\b", "the operator", 0))]

    def pulisci(self, t):
        t = re.sub(r'\s+', ' ', t.replace('…', '...').replace('“', '"').replace('”', '"').replace('’', "'").replace('‘', "'")).strip()
        t = re.sub(r'^(?:Rio|RIO)\s*:\s*', '', t)
        t = re.sub(r'^\((?:[^)]{1,40})\)\s*', '', t)
        if len(t) > 1 and t[0] == '"' and t[-1] == '"' and t.count('"') == 2:
            t = t[1:-1].strip()
        t = t.replace(' — ', ', ').replace(' – ', ', ').replace('—', ', ')
        for a, b in self.LINGUA:
            t = a.sub(b, t)
        return t[:1].upper() + t[1:] if t else t

    @staticmethod
    def frasi(t):
        return [x for x in re.split(r'(?<=[.!?])(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bMrs\.)\s+(?=[A-Z"])', t) if x]
