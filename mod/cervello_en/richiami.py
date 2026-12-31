# GENERATO da strumenti/lingua.py: si cambia cervello/richiami.py o lingue/en/
# Quello che lui ha raccontato a Rio, per tutta la partita (SEN-06). Tre cose: non si perde piu' niente, ogni tanto e' lei a riprendere una cosa sua, e le cose si chiamano col nome che usa lui.
# Regola: si tengono le PAROLE DI LUI, non un riassunto. Cosi' un richiamo non puo' essere inventato; se la risposta gli mette in bocca una cosa mai detta, 'problemi' la fa rifare.
# Tutto sta in rio.moduli['richiami'], quindi va con la memoria e con i salvataggi: caricato un salvataggio, quello detto dopo non c'e'. Qui non si tiene niente da parte.
#   cose   [{n, ora, g, p, x, v, u, no}]   una confidenza: n = numero della frase, g = genere, p = quanto vale come richiamo (0 = mai di sua iniziativa), x = parole sue, v = volte ripresa, u = quando l'ultima, no = suggerita e lasciata cadere
#   detti  ['n \t ora \t lui \t rio']      gli altri scambi, quando escono dagli ultimi che il modello vede
#   note, te                              ricordi scritti dal modello (di lui, di lei) che non stanno piu' negli ultimi 60
#   liberi = chiacchiere dall'ultimo richiamo; dato = il suggerimento di questa frase; parole = {'stanza:cosa': nome che usa lui}; ritorni = momenti gia' avuti
import functools, re, time
from diario import piatta, quando

_BESTIE = r"(?:dogs?|pupp(?:y|ies)|cats?|kittens?|kitty|rabbits?|bunn(?:y|ies)|hamsters?|parrots?|birds?|turtles?|tortoises?|horses?|pon(?:y|ies)|goldfish|canar(?:y|ies)|guinea pigs?|lizards?|snakes?|ferrets?)"
_PARENTI = r"(?:sisters?|brothers?|siblings?|mother|mom|mommy|mum|father|dad|daddy|parents|folks|grandma\w*|grandmother|grandpa\w*|grandfather|grandparents|nana|aunts?|uncles?|cousins?|sons?|daughters?|kids?|children|wife|husband|family|nephews?|nieces?|twins?)"

ORA = time.time             # nelle prove si cambia
PASSO, PASSO_SUO = 6, 9     # dopo quante chiacchiere un richiamo; se in questa frase sta gia' raccontando qualcosa di se', piu' tardi
LONTANA, ANCORA = 5, (1800, 40)   # una cosa si riprende dopo almeno 5 frasi; una gia' ripresa (al massimo due volte) dopo mezz'ora e 40 frasi
DETTI = 3000                # scambi tenuti; le confidenze tutte
RITORNI = ('T15', 'T18', 'T22')   # momenti in cui una cosa vera detta da lui conta di piu': una volta ciascuno, senza aspettare il turno
RARI = ('T20', 'T21', 'T22')      # qui le chiacchiere sono fuori posto: richiami piu' radi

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
PROMESSA = GENERI[3][2]
PESO = {g: p for g, p, _ in GENERI}
# parla del gioco e non della sua vita: si ricorda, ma non e' una cosa sua da riprendere
STORIA = re.compile(r"\bnaomi\b|\bmonsters?\b|\bcreatur\w*|\bspace station\b|\bhotel\b|\bcells?\b|\blockers?\b|\bguns?\b|\bhandgun\b|\bpistols?\b|\bcapsules?\b|\bcodes?\b|\bmaps?\b|\bcameras?\b|\bmonitors?\b|\b(?:hallway|corridor)\b|\b(?:this|that|the|these) (?:room|game|screen|buttons?|door|table)\b|\bpress (?:the|this|that)\b|\boperators?\b|\bjsl\b|\bthe party\b|\bmy (?:girlfriend|fiancee|boyfriend)\b")
# temi per cui il gioco ha una scena apposta: prima di quel momento Rio non li tira fuori da sola
RISERVATI = ((re.compile(r"\b(?:mom|mommy|mum|mother|father|dad|daddy|parents)\b|\bfairy ?tales?\b|\bbedtime stor\w+|\bfavou?rite word\b"), 'T99'), (re.compile(r"\bearth\b|\bdinner\b|\b(?:a|our|my|first) date\b|\bmarr(?:y|ied|iage)\b|\bwedding\b|\bengaged\b|\bfianc\w+|\b(?:girl|boy)friend\b|\bkiss\w*|\bin love\b|\bmy love\b|\btrue love\b"), 'T19'))
# argomenti della scheda dopo i quali un richiamo stona, e quelli in cui una domanda resta una chiacchiera
NO_ARGOMENTI = {'mostri', 'scontro', 'pistola', 'insulto', 'parolaccia', 'avance', 'lui_giu', 'lui_ferito', 'codici', 'soluzione', 'cosa_facciamo', 'finale', 'rumore', 'istruzioni', 'ia', 'indovina', 'cerchi', 'salvare', 'fretta', 'naomi', 'chi_e_naomi', 'soccorsi', 'andarsene', 'memoria', 'la_sua_voce'}
CHIACCHIERE = {'gusti', 'divagazione', 'parere', 'come_stai', 'complimento', 'grazie', 'ride', 'barzelletta', 'canta', 'cose_piccole', 'saluto', 'lui_famiglia', 'amica', 'moda', 'lingue', 'fantasmi', 'leggende', 'eta', 'qui_dentro', 'aspettare', 'paura_mia', 'hotel', 'lavoro', 'chi_sei', 'terra', 'nome_che_suona'}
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


def norma(t):
    return piatta(t)


@functools.lru_cache(16384)
def radici(t):
    """Le parole che dicono qualcosa, senza la desinenza: 'dogs' e 'dog', 'puppies' e 'puppy', 'painting' e 'paint' sono la stessa"""
    r = set()
    for w in norma(t).replace("'", ' ').split():
        if len(w) > 2 and w not in VUOTE and not w.isdigit():
            w = re.sub(r'(?<=[a-z]{3})(?:ies|ied|ying|ings?|ers?|ed|es|ly|[esy])$', '', w)
            r.add(re.sub(r'([b-df-hj-np-tv-z])\1$', r'\1', w)[:6])
    return frozenset(r)


def _mio(rio):
    m = rio.moduli.get('richiami')
    if m is None:
        m = rio.moduli['richiami'] = {'cose': [], 'detti': [], 'note': [], 'te': [], 'liberi': 0, 'persi': 0, 'dato': None, 'parole': {}, 'ritorni': []}
        for x in rio.memoria.di_lui:   # partita cominciata prima di questo modulo: si parte da quello che c'e'
            q = re.fullmatch(r'they said: "(.+)"', x)
            if q:
                _aggiungi(rio, m, q.group(1))
    return m


# ==================================================================== 1. tenere
def confidenza(frase):
    """(genere, parole di lui) se racconta qualcosa di se', altrimenti None. Frase per frase: "Mia sorella si chiama Anna. E tu?" tiene la prima."""
    import controlli
    tiene, genere = [], None
    for s in re.split(r'(?<=[.!?;])\s+', frase.strip()):
        n = norma(s)
        p = n.split()
        if '?' in s or not 2 <= len(p) <= 34 or DOMANDA.match(n) and not (re.match(r'if |when ', n) and PROMESSA.search(n)) or controlli.PAROLACCE.search(n):
            continue
        g = next((g for g, _, r in GENERI if r.search(n)), None)
        if g is None or g not in ('dura', 'promessa') and controlli.chiede_azione(s) and not re.match(r"(?:my|i|we|when|as a|in|at) ", n):
            continue
        if STORIA.search(n) and g != 'dura':
            g = 'storia'
        if not radici(s):   # "mi piace", "ho paura di te"
            continue
        tiene.append(s.strip())
        genere = 'dura' if 'dura' in (g, genere) else 'storia' if 'storia' in (g, genere) else genere or g
    return (genere, ' '.join(tiene)[:200]) if tiene else None


def _aggiungi(rio, m, frase, peso=None):
    c = confidenza(frase)
    if not c:
        return
    g, x = c
    r = radici(x)
    if g != 'nome' and (not r or any(r <= radici(y['x']) for y in m['cose'])):   # niente di nuovo
        return
    if re.search(r"\blike th(?:at|is|ese|ose)(?: one)?\b|\bth(?:is|ese|ose) (?:one|ones|thing|things|here|there)\b|\bthis$", norma(x)) or any(len(w) > 3 and w.islower() and not rio.controlli._esiste(norma(w)) for w in re.findall(r"[^\W\d_]+", x)):
        peso = 0   # parla di una cosa che ha davanti, o il riconoscitore ha storpiato qualcosa: ripetuta da lei suonerebbe storta
    m['cose'].append({'n': rio.n, 'ora': int(ORA()), 'g': g, 'p': PESO.get(g, 0) if peso is None else peso, 'x': x, 'v': 0, 'u': 0, 'un': 0, 'no': 0})


def conserva(rio, _, che, voci):
    """Un attimo prima di dimenticare"""
    m = _mio(rio)
    if che == 'scambi':
        for s in voci:
            lui, lei = (' '.join(s[k].split()) for k in ('op', 'rio'))
            if s['tipo'] != 'ordine' and not s['gioco'] and len(norma(lui).split()) > 3 and s['tipo'] != 'malessere':
                m['detti'].append('%d\t%d\t%s\t%s' % (rio.n, ORA(), lui[:200], lei[:160]))
        del m['detti'][:-DETTI]
    elif che == 'di_lui':   # quelle fra virgolette sono gia' fra le cose
        m['note'] += [x for x in voci if x not in m['note'] and not any(radici(x) <= radici(c['x']) for c in m['cose'])]
    elif che == 'di_te':
        m['te'] += [x for x in voci if x not in m['te']]


# ==================================================================== 2. ritrovare, quando la frase le tocca
def _quando(ora):
    s = ORA() - ora
    return 'the last time you two talked' if s > 6 * 3600 else quando(s)


def _dice(c):
    return 'They told you (%s): "%s"%s' % (_quando(c['ora']), c['x'].rstrip(' .'), '. It weighs on them: be gentle, and no jokes' if c['g'] == 'dura' else '') + '.'


def _sue(rio, m):
    """Tutte le parole che ha detto lui, per sapere se una cosa l'ha mai nominata"""
    mem = rio.memoria
    testi = [c['x'] for c in m['cose']] + [d.split('\t')[2] for d in m['detti']] + m['note'] + mem.di_lui + [mem.riassunto] + [s['op'] for s in mem.scambi]
    return frozenset().union(*map(radici, testi))


def ricordi(rio, righe, frase, fuoco):
    m, n, cerca = _mio(rio), norma(frase), radici(frase)
    if ALL_INIZIO.search(n):
        prime = sorted([(c['n'], 'They told you: "%s".' % c['x'].rstrip(' .')) for c in m['cose']] + [(int(a), 'Them: "%s" - you: "%s"' % (l, t)) for a, _, l, t in (d.split('\t') for d in m['detti'][:6])])[:5]
        return righe + (['The first things you two said to each other, in order: ' + ' / '.join(x for _, x in prime)] if prime else [])
    if GENERALE.search(n):   # "che cosa sai di me?"
        scelte = sorted(sorted(m['cose'], key=lambda c: (c['g'] not in ('nome', 'dura'), c['p']), reverse=True)[:9], key=lambda c: c['n'])
        return righe + [_dice(c) for c in scelte] + ['You also remember: %s.' % x for x in m['note'][:4]] + ['All you know about them is what they told you: pick two or three things, without adding anything.']
    generi = set().union(*(g for g, r in CERCA if r.search(n)), ())
    chiede = bool(generi or RICORDA.search(n))
    trovate = []
    for c in m['cose']:
        comuni = cerca & radici(c['x'])
        if c['g'] in generi or comuni:
            trovate.append((3 * (c['g'] in generi) + 2 * len(comuni), c['n'], _dice(c)))
    if 'nome' in generi and not any(c['g'] == 'nome' for c in m['cose']) and rio.memoria.nome:
        trovate.append((9, 0, 'Their name is %s, they told you.' % rio.memoria.nome))
    trovate = [x for _, _, x in sorted(sorted(trovate, key=lambda x: x[:2], reverse=True)[:4], key=lambda x: x[1])]
    visti = {radici(s['op']) for s in rio.memoria.scambi}
    if cerca:
        vecchi = []
        for i, d in enumerate(m['detti']):
            _, ora, lui, lei = d.split('\t')
            r = radici(lui)
            q = len(cerca & r) + (len(cerca & radici(lei)) / 2 if chiede else 0)
            if (q >= 2 or chiede and q >= 1) and r not in visti and not any(lui[:60] in t for t in trovate):
                vecchi.append((q, i, 'Once (%s) they told you "%s" and you answered "%s".' % (_quando(int(ora)), lui, lei)))
        trovate += [x for _, _, x in sorted(vecchi, reverse=True)[:2]]
        trovate += ['You also remember this about them: %s.' % x.rstrip(' .') for x in m['note'] if cerca & radici(x)][:2]
        trovate += ['A while ago you told them this about yourself: %s.' % x.rstrip(' .') for x in m['te'] if len(cerca & radici(x)) > (not chiede) and rio.controlli.coerenza.ricordo_buono(x)][:2]
    if chiede and not trovate and (generi or re.search(r"\b(?:my|mine|i (?:have |had )?(?:told|tell|mentioned)|did i|have i)\b", n)) and not cerca & frozenset().union(*visti, ()):
        trovate = ['If this isn\'t among the things you remember about them, they never told you: admit it and ask them, without guessing.']
    return righe + trovate


# ==================================================================== 3. riprendere una cosa sua
def _permessa(rio, x):
    n = norma(x)
    return not any(r.search(n) and rio.scheda.tappa < da for r, da in RISERVATI)


def scegli(rio, frase='', ritorno=False, salta=None):
    """La cosa detta da lui che adesso vale di piu' riprendere: posizione in 'cose', o None. La usa anche chi fa parlare Rio per prima (iniziativa.py): poi segna(rio, i). salta = quelle da lasciare stare (testo -> vero)."""
    m, cerca, n = _mio(rio), radici(frase), norma(frase)
    vicine = {radici(s['op']) for s in rio.memoria.scambi[-4:]}
    r = []
    for i, c in enumerate(m['cose']):
        nuova = c['v'] == 0 or c['v'] == 1 and ORA() - c['u'] >= (600 if ritorno else ANCORA[0]) and rio.n - c['un'] >= (0 if ritorno else ANCORA[1])
        if not c['p'] or not nuova or rio.n - c['n'] < LONTANA or radici(c['x']) in vicine or not _permessa(rio, c['x']) or salta and salta(c['x']):
            continue
        tema = any(c['g'] in g and q.search(n) for g, q in CERCA) or c['g'] == 'gusti' and 'gusti' in rio.ultimi_argomenti
        r.append((c['p'] + 3 * len(cerca & radici(c['x'])) + 3 * tema + 5 * (c['v'] == 0) + min((rio.n - c['n']) / 20, 2) - 3 * c['no'], -i))
    return -max(r)[1] if r else None


def segna(rio, i):
    """Rio l'ha ripresa: per un pezzo basta"""
    m = _mio(rio)
    m['liberi'] = m['persi'] = 0
    m['cose'][i].update(v=m['cose'][i]['v'] + 1, u=int(ORA()), un=rio.n, no=0)


def _momento(rio, m, frase, k):
    """Adesso un richiamo ci sta? Mai se lui sta male, se vuole che si faccia qualcosa, se si parla di una cosa della stanza, se c'e' qualcun altro ad ascoltare."""
    import scena
    from stanza_sim import Stanza
    n, c, o, d = norma(frase), rio.capita or {}, getattr(rio, 'occhi', None), rio.richiesta or {}
    if k not in ('libera', 'parere', 'domanda') or rio.delicato or rio.esce or c.get('incerta') or c.get('k') in ('ordine', 'conferma', 'vago', 'aspetta') or d.get('interrotta'):
        return False
    if o and (o.voci or o.assente or o.verso) or Stanza.cose_in(frase) or RICORDA.search(n) or AIUTO.search(n) or any(r.search(n) for _, r in CERCA) or GENERI[0][2].search(n) or STA_MALE.search(n):
        return False
    a = set(rio.ultimi_argomenti) | {x['nome'] for x in rio.scheda.argomenti if x['nome'] in ('insulto', 'parolaccia', 'fretta') and x['se'] and x['se'].search(n)}
    if a & NO_ARGOMENTI or k == 'domanda' and a - CHIACCHIERE or STORIA.search(n):
        return False
    return not scena.presenti(rio.stanza.flag, rio.scheda.tappa)


def _propone(rio, m, frase, k):
    t = rio.scheda.tappa
    ritorno = t in RITORNI and t not in m['ritorni'] and m['liberi'] >= 2
    if not ritorno and m['liberi'] < (2 * PASSO if t in RARI else PASSO_SUO if confidenza(frase) else PASSO) or not _momento(rio, m, frase, k):
        return None
    i = scegli(rio, frase, ritorno)
    if i is not None:
        return {'n': rio.n, 'i': i, 'x': m['cose'][i]['x'], 'ritorno': t if ritorno else None}
    if ritorno and rio.diario.scontri():   # non le ha mai raccontato niente: una cosa passata insieme, dal diario
        return {'n': rio.n, 'i': None, 'x': rio.diario.scontro(rio.diario.scontri()[-1], True), 'ritorno': t}
    return None


def note(rio, righe, frase, k):
    m = _mio(rio)
    righe = righe + _nomi_suoi(rio, m, frase)
    if not m['dato'] or m['dato']['n'] != rio.n:   # la stessa frase puo' passare di qui due volte
        m['dato'] = _propone(rio, m, frase, k)
    d = m['dato']
    if not d:
        return righe
    x = d['x'].rstrip(' .')
    if d['i'] is None:
        t = 'While you answer, remind them in a few words of something you two went through together: %s. Just this, without adding facts.' % x
    elif d['ritorno']:
        t = 'Answer, and then bring back, seriously and in a few words, something they told you (%s): "%s". Let them feel you kept it with you. Only what they said, without adding facts.' % (_quando(m['cose'][d['i']]['ora']), x)
    elif m['cose'][d['i']]['no']:
        t = 'Your answer must show that you remember when they told you (%s): "%s". Name exactly that thing, in half a sentence, without adding facts.' % (_quando(m['cose'][d['i']]['ora']), x)
    else:
        t = 'First answer what they say. Then, in half a sentence, bring back something they told you (%s): "%s". In your own words, as if it just came back to you, without adding facts they didn\'t say.' % (_quando(m['cose'][d['i']]['ora']), x)
    return [y for y in righe if y != SECCO] + [t]


def _ripresa(x, dice, frase):
    """Nella risposta c'e' quella cosa, e non perche' l'ha appena nominata lui"""
    return bool((radici(x) - radici(frase)) & radici(dice))


def dopo(rio, r):
    m = _mio(rio)
    if r['via'] == 'programma':   # sta male davvero: niente di tutto questo
        return None
    frase, dice, d, scambio = r['frase'], r['dice'], m['dato'], not r['ordini'] and not r['gioco']
    if d and d['n'] == rio.n and scambio:
        if _ripresa(d['x'], dice, frase):
            if d['i'] is None:
                m['liberi'] = -1
            else:
                segna(rio, d['i']); m['liberi'] = -1
            r['richiamo'] = d['x']   # per le prove e per il registro
            if d['ritorno']:
                m['ritorni'].append(d['ritorno'])
        elif r['via'] == 'modello':   # una riserva non l'ha scelta lei
            m['persi'] += 1
            if d['i'] is not None:
                m['cose'][d['i']]['no'] += 1
            if m['persi'] > 2:   # tre volte di fila non le e' venuto: si lascia passare un altro giro
                m['liberi'], m['persi'] = 0, 0
    elif dice and scambio:   # l'ha ripresa da se', o gliel'ha chiesta lui: e' ripresa lo stesso
        for i, c in enumerate(m['cose']):
            if c['v'] == 0 and rio.n - c['n'] >= LONTANA and len((radici(c['x'])) & radici(dice)) >= min(2, len(radici(c['x']))):
                c.update(v=1, u=int(ORA()), un=rio.n)
    if scambio:
        m['liberi'] += 1
        _aggiungi(rio, m, frase, 0 if rio.delicato or rio.sicurezza < 0.6 else None)   # detta in un momento brutto, o sentita male: si ricorda, ma non la tira fuori lei
        _impara_nome(rio, m, frase)
    return r


# ==================================================================== 4. non mettergli in bocca cose che non ha detto
ATTRIBUISCE = re.compile(r"(?<!not )(?<!never )\b(?:you (?:have |had )?(?:already |just |once |also |even )?(?:told me|mentioned|promised(?: me)?|confessed)|(?:like|as) you (?:said|were saying|told me)|you were (?:telling me|saying)|you said (?=you|your))\b(?P<resto>.*)")
SUOI = re.compile(r"\byour (?:\w+ )?(?P<chi>sisters?|brothers?|sons?|daughters?|kids?|wife|husband|grandma\w*|grandmother|grandpa\w*|grandfather|aunts?|uncles?|cousins?|cats?|kittens?|dogs?|pupp(?:y|ies))\b")
IPOTESI = re.compile(r"\bif (?:you|you had|you have)\b|\bmaybe\b|\bperhaps\b|\bprobably\b|\bnot even\b|\bnot (?:tell|told|mention\w*|say)\b|\bnever\b|\bi bet\b|\bwonder\b")


def problemi(rio, trovati, x, frase):
    if not x['dico'] or not re.search(r"\b(?:you|your|yours)\b", x['dico'].lower()):
        return None
    m, sue = _mio(rio), None
    for s in re.split(r'(?<=[.!?;])\s+', x['dico']):
        n = norma(s)
        if '?' in s or IPOTESI.search(n):
            continue
        a, b = ATTRIBUISCE.search(n), SUOI.search(n)
        if not a and not b:
            continue
        if sue is None:
            ordini = ' '.join(g[0] for q in rio.memoria.scambi for g in q['gioco'])
            sue = _sue(rio, m) | radici(frase) | radici(ordini) | radici(' '.join(rio.memoria.fatte)) | (radici(rio.memoria.nome) if rio.memoria.nome else frozenset())
            storia = radici(' '.join(rio.passato()) + ' ' + rio.scheda.testo + ' ' + rio.scheda.noto)   # quello che si sono detti nei dialoghi del gioco
        dette = radici(a.group('resto')) if a else ()
        if a and len(dette) > 1 and not dette & (sue | storia) or b and not radici(b.group('chi')) & sue:
            return trovati + [('ricordo_falso', 'They never told you this: don\'t put words in their mouth, and don\'t make up relatives or pets for them.')]
    return None


# ==================================================================== 5. i nomi che usa lui
SINONIMI = [radici(x) for x in ("vending machine dispenser", "locker cabinet cupboard closet", "nightstand drawers dresser cabinet", "screen monitor computer pc terminal television tv display", "notebook diary journal notepad planner",
    "paper note sheet slip memo", "newspaper paper", "magazine", "cell cells prison cage jail", "sofa couch armchair", "trash garbage bin wastebasket", "box crate carton package", "lamp light bulb spotlight",
    "camera videocamera", "bed cot bunk mattress", "desk counter workstation table", "pillar column kiosk totem gadget", "pipe duct tube vent", "safe strongbox vault", "elevator lift", "bag suitcase briefcase purse handbag", "glass cup mug tumbler", "chair stool seat armchair",
    "button switch key lever", "statue figurine sculpture", "painting picture portrait", "sign poster placard", "carpet rug", "microphone speaker loudspeaker", "card badge id pass")]


def _voci(rio):
    o = getattr(rio, 'occhi', None)
    return o.voci if o and o.voci and not o.dubbio else []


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


def _nomi_suoi(rio, m, frase):
    from scena import S
    if not m['parole']:
        return []
    qui = [m['parole'][k] for k in ('%s:%s' % (S.SCENA, v['id']) for v in _voci(rio)) if k in m['parole']]
    if not qui and re.search(r"\bwhat (?:do|can) you see\b|\bwhat is (?:there|in there|around)\b|\bdescrib\w*|\blook around\b", norma(frase)):
        qui = [x for k, x in m['parole'].items() if k.startswith('%s:' % S.SCENA)][-3:]
    return ['Call things what they call them: ' + ', '.join('"%s" per %s' % (a, b) for a, b in qui[:3]) + '.'] if qui else []
