# Inglese: i pezzi di richiami.py che cambiano con la lingua. Il testo passa da diario.piatta, che in inglese scioglie le contrazioni.
_BESTIE = r"(?:dogs?|pupp(?:y|ies)|cats?|kittens?|kitty|rabbits?|bunn(?:y|ies)|hamsters?|parrots?|birds?|turtles?|tortoises?|horses?|pon(?:y|ies)|goldfish|canar(?:y|ies)|guinea pigs?|lizards?|snakes?|ferrets?)"
_PARENTI = r"(?:sisters?|brothers?|siblings?|mother|mom|mommy|mum|father|dad|daddy|parents|folks|grandma\w*|grandmother|grandpa\w*|grandfather|grandparents|nana|aunts?|uncles?|cousins?|sons?|daughters?|kids?|children|wife|husband|family|nephews?|nieces?|twins?)"
_MIO = r"\bmy (?:\w+ ){0,2}?"
GENERI = [(g, p, re.compile(x)) for g, p, x in (   # vale il primo che si riconosce
    ('dura', 0, r"\b(?:dead|died|dies|passed away|(?<!to )dying|death|funerals?|grief|grieving|mourning|cancer|tumou?rs?|leukemia|disease|(?:very|really|seriously|terminally|been) (?:sick|ill)|illness|hospital\w*|surgery|depress\w*|anxiety|panic attacks?|divorc\w*|laid off|got fired|(?:was|been) fired|car (?:accident|crash)|suicid\w*|abus\w*|violen\w*|therap(?:y|ist)|psychiatr\w*|psycholog\w*|(?:left|dumped|cheated on|beat|hit) me|not (?:here|with us|around) anymore|i (?:really )?miss (?!the (?:shot|target)|a )\w+|i cry|cried|crying|(?:so|all|very) alone|in debt|debts|jail|prison sentence|miscarriage)\b"),
    ('nome', 0, r"\bmy name is\b|\bi am called \w+|\bcall me (?!back|when|if|crazy|later|a|an|the)\w+"),
    ('corpo', 0, r"\bmy (?:\w+ )?(?:head|arm|leg|hand|foot|back|knee|ankle|shoulder|stomach|tooth|neck|side|throat|eyes?)(?: \w+)? (?:hurts?|aches?|is (?:killing me|bleeding|broken|sore|swollen))\b|\bi (?:am|got) (?:\w+ )?(?:hurt|injured|wounded)\b|\bi have (?:a|an) (?:\w+ )?(?:cut|wound|bruise|headache|fever|cold)\b|\bi (?:sprained|broke|cut|twisted|burned|hurt) my\w*|\bi (?:am|feel) dizzy\b"),
    ('promessa', 5, r"\bi (?:will|would|am going to) (?:\w+ )?(?:take|bring|buy|get|cook|make|teach|show|introduce|treat|pay|play|sing|give|invite) (?:you|for you)\b|\bi promise\b|\bi promised you\b|\bit is a promise\b|\b(?:you owe me|i owe you) (?:a|one|two|an)\b|\bdinner is on me\b"),
    ('animali', 6, _MIO + _BESTIE + r"\b|\b(?:i|we) (?:have|had|have got|own|got|adopted) (?:a|an|one|two|three|four|five|six|some) (?:\w+ ){0,2}?" + _BESTIE + r"\b"),
    ('famiglia', 6, _MIO + _PARENTI + r"\b|\b(?:i|we) (?:have|had|have got) (?:a|an|one|two|three|four|five|six) (?:\w+ ){0,2}?(?:sisters?|brothers?|siblings?|sons?|daughters?|kids?|children|nephews?|nieces?|twins?|cousins?)\b|\bi am an only child\b"),
    ('amici', 4, _MIO + r"(?:friends?|buddy|buddies|roommates?|flatmates?|classmates?|colleagues?|coworkers?|neighbou?rs?|boss|teacher|professor|ex)\b"),
    ('lavoro', 5, r"\bi (?:\w+ )?(?:work|worked) (?:as|in|at|with|for|from|on|nights|part time|full time)\b|\bi (?:do|did) \w+ for (?:a living|work)\b|\bfor (?:a living|work) i\b|\bmy (?:\w+ )?(?:job|work|office|shop|store|business|career)\b|\bi (?:am|was) (?:a|an|the) (?:\w+ )?(?:plumber|electrician|programmer|developer|engineer|nurse|doctor|teacher|professor|cook|chef|waiter|waitress|cashier|clerk|worker|student|lawyer|architect|bartender|driver|mechanic|carpenter|hairdresser|barber|accountant|musician|photographer|journalist|cop|police officer|firefighter|farmer|builder|designer|writer|scientist|vet|salesman|manager|soldier|pilot|artist)\b|"
        r"\bi (?:am|was) (?:retired|unemployed|self employed)\b|\bi (?:study|studied|am studying|major|majored) (?!the |it|this|that)\w+|\bi (?:go|went) to (?:school|college|university|work)\b|\b(?:at|in) the office\b"),
    ('compleanno', 5, r"\bmy birthday\b|\bi (?:am|just turned|turn|am turning|turned) (?:\w+ )?(?:\d+|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty)(?: \w+)?|\w+teen|eleven|twelve)(?: years old)?$|\bi am \w+(?: \w+)? years old\b"),
    ('posto', 4, r"\bi (?:live|lived|grew up|was born|was raised|used to live|moved) (?:in|on|at|near|with|from|to|by)\b|\bi (?:come|am) from\b|\bmy (?:house|apartment|place|hometown|town|city|flat) (?:is|was|has)\b|\bback home\b"),
    ('paure', 4, r"\bi (?:am|was|have always been|get|got) (?:\w+ )?(?:afraid|scared|terrified|frightened) of\b|\b(?:scares?|scared|terrif\w+|creeps?|freaks?) me(?: out)?\b|\bi (?:am|have) (?:\w+ )?(?:claustrophobi\w*|allergic|a phobia|a fear)\b"),
    ('passato', 5, r"\b(?:when|since|while) i (?:was|had|went|did|lived|got|worked)\b|\bas a (?:kid|child|boy|girl|teenager)\b|\bi (?:dreamed|dreamt|had a dream)\b|\bin (?:high school|elementary school|middle school|college|kindergarten|the army) (?:i|we|my|there)\b|\b(?:last (?:year|summer|winter|night|week|month)|yesterday|the other (?:day|night)|this morning|once|years ago) (?:\w+ ){0,2}?(?:i|we|my)\b|\bi used to\b"),
    ('gusti', 4, r"\bi (?:\w+ )?(?:like|love|adore|enjoy|prefer) (?!you\b|to know\b|it$|that$)\w+|\bi am (?:crazy about|(?:really |so )?into|a (?:\w+ )?(?:fan|sucker|foodie))\b|\bi can not stand\b|\bi (?:\w+ )?(?:hate|dislike) (?!you\b)\w+|\bi do not (?:\w+ )?like\b|\bmy (?:\w+ )?favou?rite\b|\bi (?:root for|support) \w+"),
    ('abitudini', 4, r"\bi (?:play|collect|cook|bake|paint|draw|run|swim|fish|dance|sing|knit|garden|hike|ski|surf|write|bike) (?!it|that|this)\w+|\bi (?:am|was) learning\b|\bi can (?:not )?(?:cook|swim|drive|draw|sing|dance|sew|ski|play the \w+)\b|\bi know how to\b|\bi (?:always|never|usually|often) (?:drink|eat|sleep|read|watch|play|go|do|put|get|have|take|wake|forget|lose)\b|\bi \w+ (?:\w+ ){0,4}every (?:day|night|morning|evening|sunday|saturday|weekend|summer|year)\b|\bevery (?:day|night|morning|evening|sunday|saturday|weekend|summer|year) i\b|\bi have (?:a|an|one) \w+ too\b"),
)]
STORIA = re.compile(r"\bnaomi\b|\bmonsters?\b|\bcreatur\w*|\bspace station\b|\bhotel\b|\bcells?\b|\blockers?\b|\bguns?\b|\bhandgun\b|\bpistols?\b|\bcapsules?\b|\bcodes?\b|\bmaps?\b|\bcameras?\b|\bmonitors?\b|\b(?:hallway|corridor)\b|\b(?:this|that|the|these) (?:room|game|screen|buttons?|door|table)\b|\bpress (?:the|this|that)\b|\boperators?\b|\bjsl\b|\bthe party\b|\bmy (?:girlfriend|fiancee|boyfriend)\b")
RISERVATI = ((re.compile(r"\b(?:mom|mommy|mum|mother|father|dad|daddy|parents)\b|\bfairy ?tales?\b|\bbedtime stor\w+|\bfavou?rite word\b"), 'T99'), (re.compile(r"\bearth\b|\bdinner\b|\b(?:a|our|my|first) date\b|\bmarr(?:y|ied|iage)\b|\bwedding\b|\bengaged\b|\bfianc\w+|\b(?:girl|boy)friend\b|\bkiss\w*|\bin love\b|\bmy love\b|\btrue love\b"), 'T19'))
DOMANDA = re.compile(r"^(?:(?:rio|hey|but|and|so|listen|sorry|come on|ok|okay|yes|no|well|then|please) )*(?:who|what|how|where|when(?! i (?:was|had|went|did|lived|worked|got))|which|whose|why|have you|has|are you|is|are|do|does|did|was|were|can|could|would|will|should|you (?:know|remember|think|like|want|see|have|are)|if|maybe|imagine|suppose|say|let us (?:pretend|say)|pretend|tell me|describe|talk to me|explain|promise me|remember)\b")
RICORDA = re.compile(r"\b(?:do |did )?you (?:still )?remember\b|\bremember (?:when|what|that|my|the|how)\b|\b(?:have i|did i|i) (?:ever |already |just )?(?:tell|told|mention|mentioned|promise|promised) you\b|\bi was telling you\b|\b(?:what do you|do you|you) know (?:anything )?about me\b|\bdo you know me\b|\bwhat (?:is|are) my \w+|\b(?:forgot|forgotten|forget)\b")
GENERALE = re.compile(r"\b(?:know|remember) (?:\w+ )?about me\b|\b(?:what|everything) (?:have i|did i|i have|i) (?:told|tell) you(?: about me| so far| until now| up to now)?$|\bi have told you (?:about me|so far)\b|\bdo you know me\b|\bwhat have you learned about me\b")
ALL_INIZIO = re.compile(r"\bfirst things?\b.*\b(?:told|said|talked|tell|say)\b|\b(?:at|in) the (?:beginning|start)\b.*\b(?:told|said|talk\w*|tell|say)\b|\b(?:told|said|talk\w*|tell|say)\b.*\b(?:at|in) the (?:beginning|start)\b")
CERCA = [(set(g.split()), re.compile(x)) for g, x in (
    ('nome', r"\bwhat is my name\b|\b(?:know|remember|forget|forgot|say) my name\b|\bwho am i\b"),
    ('lavoro', r"\bwhat (?:is|was) my job\b|\bwhat (?:do|did) i do (?:for (?:a living|work)|in life)\b|\bwhere (?:do|did) i work\b|\bwhat (?:do|did|am) i study\w*\b|\b(?:about|remember) my (?:job|work)\b"),
    ('posto', r"\bwhere (?:do i live|did i grow up|was i born|am i from|do i come from)\b"),
    ('paure', r"\bwhat (?:am|was) i (?:\w+ )?(?:afraid|scared|terrified) of\b|\bwhat scares me\b|\bmy fears?\b"),
    ('gusti', r"\b(?:what|who|which) (?:\w+ )?(?:do i|i) (?:\w+ )?(?:like|love|enjoy|hate|prefer)\b|\bwhat is my favou?rite\b|\bmy tastes?\b"),
    ('compleanno', r"\bhow old am i\b|\bwhen (?:is|was) my birthday\b|\bwhen was i born\b"),
    ('famiglia', r"\bmy (?:family|relatives|siblings)\b"), ('animali', r"\bmy (?:pets?|animals?)\b"),
    ('promessa', r"\bwhat (?:did i|have i|i) (?:promise|promised)(?: you)?\b|\bmy promise\b|\bwhat do i owe you\b"))]
AIUTO = re.compile(r"\bhelp\w*|\bhints?\b|\bclues?\b|\bwhat (?:do|should|can) (?:i|we) do\b|\bwhat (?:is|are we) (?:missing|next)\b|\bsolutions?\b|\bhow (?:do|does|can) (?:i|we|you|it) (?:\w+ )?(?:do|open|solve|work)\b|\bhurry\b|\bmove it\b|\bquick(?:ly)?\b|\bstuck\b")
STA_MALE = re.compile(r"\bi (?:am|feel|am feeling) (?:\w+ ){0,2}?(?:bad|awful|terrible|horrible|sad|down|lonely|alone|empty|hopeless|desperate|sick of|tired of|angry|furious|mad|miserable|lost|broken|depressed)\b|\bcan not (?:take|do|stand|handle) (?:it|this)\b|\benough\b|\bshut up\b|\bstop (?:it|talking)\b")
SECCO = 'This time one sentence is enough.'   # cervello.ATTACCHI: con un richiamo non va d'accordo; deve essere uguale a quella di cervello.py

VUOTE = set("""the and but for nor yet that this these those there here what who whom whose which when where why how not more then already never only always again still now today yesterday tomorrow before after under over above inside outside into onto from with without about around between
a an of to in on at by as is am are was were be been being do does did done doing have has had having can could will would shall should may might must
i me my mine myself you your yours yourself he him his she her hers it its we us our ours they them their theirs one ones some any every each all both many much few lot lots very too also just really quite pretty even ever
other another same nothing anything something everything nobody anybody somebody everybody someone anyone everyone no yes yeah yep ok okay well so anyway maybe perhaps sure right alright
say said says saying tell told telling talk talked talking ask asked know knew known think thought thinking believe remember remembered remind forget forgot forgotten mean meant want wanted need needed like liked love loved let lets make made making get got getting go goes going went gone come came coming take took taken give gave put see saw seen look looked looking hear heard listen feel felt call called calling name
good bad better best worse worst nice big small little great old new long first last next two three four five six seven eight nine ten time times thing things stuff way kind sort bit year years day days night home hand people person
rio operator hey hello thanks thank please sorry guess actually honestly basically almost while since because though although until instead leave left arrive happen happened used use away back out off down up""".split())


@functools.lru_cache(16384)
def radici(t):
    """Le parole che dicono qualcosa, senza la desinenza: 'dogs' e 'dog', 'puppies' e 'puppy', 'painting' e 'paint' sono la stessa"""
    r = set()
    for w in norma(t).replace("'", ' ').split():
        if len(w) > 2 and w not in VUOTE and not w.isdigit():
            w = re.sub(r'(?<=[a-z]{3})(?:ies|ied|ying|ings?|ers?|ed|es|ly|[esy])$', '', w)
            r.add(re.sub(r'([b-df-hj-np-tv-z])\1$', r'\1', w)[:6])
    return frozenset(r)


ATTRIBUISCE = re.compile(r"(?<!not )(?<!never )\b(?:you (?:have |had )?(?:already |just |once |also |even )?(?:told me|mentioned|promised(?: me)?|confessed)|(?:like|as) you (?:said|were saying|told me)|you were (?:telling me|saying)|you said (?=you|your))\b(?P<resto>.*)")
SUOI = re.compile(r"\byour (?:\w+ )?(?P<chi>sisters?|brothers?|sons?|daughters?|kids?|wife|husband|grandma\w*|grandmother|grandpa\w*|grandfather|aunts?|uncles?|cousins?|cats?|kittens?|dogs?|pupp(?:y|ies))\b")
IPOTESI = re.compile(r"\bif (?:you|you had|you have)\b|\bmaybe\b|\bperhaps\b|\bprobably\b|\bnot even\b|\bnot (?:tell|told|mention\w*|say)\b|\bnever\b|\bi bet\b|\bwonder\b")
SINONIMI = [radici(x) for x in ("vending machine dispenser", "locker cabinet cupboard closet", "nightstand drawers dresser cabinet", "screen monitor computer pc terminal television tv display", "notebook diary journal notepad planner",
    "paper note sheet slip memo", "newspaper paper", "magazine", "cell cells prison cage jail", "sofa couch armchair", "trash garbage bin wastebasket", "box crate carton package", "lamp light bulb spotlight",
    "camera videocamera", "bed cot bunk mattress", "desk counter workstation table", "pillar column kiosk totem gadget", "pipe duct tube vent", "safe strongbox vault", "elevator lift", "bag suitcase briefcase purse handbag", "glass cup mug tumbler", "chair stool seat armchair",
    "button switch key lever", "statue figurine sculpture", "painting picture portrait", "sign poster placard", "carpet rug", "microphone speaker loudspeaker", "card badge id pass")]


def _impara_nome(rio, m, frase):
    """"The coffee machine" per la vending machine: solo un altro nome della stessa cosa, mai quello che c'e' dentro o accanto."""
    voci = _voci(rio)
    if len(voci) != 1:
        return
    from scena import S
    n, v = norma(frase), voci[0]
    sue, chiave = radici(v['nome']), '%s:%s' % (S.SCENA, v['id'])
    for w in n.split():
        r = radici(w)
        if not r or not any(r <= s and s & sue for s in SINONIMI):
            continue
        m['parole'].pop(chiave, None)   # vale l'ultimo nome che ha usato
        if not r <= sue:
            q = re.search(r'(?:\b(?:coffee|soda|snack|drinks?|water) )?\b%s\b' % w, n)
            m['parole'][chiave] = [q.group(0), v['nome']]
            for x in list(m['parole'])[:-40]:
                del m['parole'][x]
        return
