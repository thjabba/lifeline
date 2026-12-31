# GENERATO da strumenti/lingua.py: si cambia cervello/rio_gioco.py o lingue/en/
# Rio dentro il gioco: riceve una frase con la fotografia del gioco, decide se e' un ordine, prepara la risposta secondo ../PROTOCOLLO.md.
# LA REGOLA DELL'UTENTE (../regola): una frase che non e' un ordine conosciuto non fa mai avanzare il gioco. Da sola fa partire al massimo ordini innocui (innocui.py); per gli altri Rio chiede (conferme.py) e parte solo un si' esplicito.
#   Il blocco sta in _avvia() e, per ultimo, in _permessi(): qualunque cosa scelga il modello. Il gioco controlla di nuovo per conto suo.
# Comanda il gioco. A ogni frase la stanza si rifa' da "contesto" e "fatti"; il simulatore (stanza_sim) serve solo a PREVEDERE che cosa succedera', per preparare il modello in anticipo.
import copy, difflib, json, os, random, re, time, traceback
import come_scena, scena
from scena import S
import motore_locale as M
import domanda_ordini as D
from percorsi import ITALIANO
from stanza_sim import Stanza, norma
import controlli
from controlli import Controlli, allarme, classe, con_punto, pezzi, sospetta, NOTA_GENTILE, PRIMA_PERSONA, SOSPETTO, nega_fatto, obbedisce, senza_ironia
from cervello import Cervello, CONVERSAZIONE, GESTI, NOMINA_USCITA, UMORI
import detto as DETTO
from detto import NOMI, detto, perche_no, piana, senza_numero
from innocui import innocuo
from diario import Diario
import innocui, conferme, dialogo, aiuti

_CON_OK = r"^(?:(?:ok|okay|all right|alright|there|well|good|yes|perfect|fine|sure|and) )*"
_ORECCHIO_NUMERI = {'to': 'two', 'too': 'two', 'for': 'four', 'fore': 'four', 'won': 'one', 'ate': 'eight', 'tree': 'three', 'free': 'three', 'sicks': 'six'}   # "Which one?" - "Two.": da soli il riconoscitore li scrive cosi'

GESTI_BUONI = {0, 31, 32, 33, 84, 100, 103}                # quelli da usare solo in piedi e ferma; 72 (pensa) lo usa gia' il gioco mentre aspetta
# "Tira una di quelle barre rosse.": le chiede di usare le mani, non parla di se'. Non e' un ordine dell'elenco e cominciava il controllo di sicurezza, che costa tempo e puo' dare un falso allarme
CON_LE_MANI = re.compile(r"^(?:(?:rio|ok|okay|so|well|come on|now|then|and|please|just|try to|try and|can you|could you) )*(?:pull|push|turn(?! (?:your head|everything|around|to me))|move|lift|raise|lower|lean on|fix|straighten|tear|rip|rotate|twist|slide|drag|flip|wet|press|clean|wipe|hit|shake|kick|pick up|bang|knock)\b(?! (?:me|yourself|him|her|myself)\b)")
MASSIMO = 9.5                                              # secondi: oltre, il gioco fa come oggi
NIENTE_NUOVI_TENTATIVI = 4.5                               # dopo tanti secondi non si rifa' la risposta
INCERTA = 0.6                                              # fra SOGLIA e questa probabilita' di "nessun ordine" il modello non e' sicuro: si parla, senza nominare che cosa aveva pensato
SOLO_DOMANDA = re.compile(r"(?:(?:and|but|rio|ok|okay|so|well|now|hey|listen|sorry) )*(?:(?:of|to|with|from|for|in|at) )?(?:who|whom|whose|what|where|when|why|how|which)(?:'? ?s)?\b(?! (?:not|do not|don' ?t|about|if|do you say|are you waiting)\b)")   # "what's the name of the one who gave you the password?": non e' mai un ordine. "Why don't you go...", "how about..." si'
# "vai al tavolo e dimmi cosa vedi": prima ci va, poi risponde
E_POI_DIMMI = re.compile(r"\b(?:and |then |, ?)*(?P<resto>(?:tell me|describe|let me know|explain(?: to me)?)\b.{4,}|what (?:do|can) you (?:see|find|notice)\b.*|what (?:you (?:see|find)|is there|is in it|is on it|is inside)\b.*)$")
# il riconoscitore storpia le parole di una sillaba: valgono solo quando Rio ha appena chiesto un si' o un no
# (misurate con prove/voci/brevi.tsv: "Si'" diventa "C.", "Si, esci" diventa "C. e si.", "Ok" diventa "O Day.")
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
# Rio non si offre mai di fare una mossa che fa avanzare: sarebbe un suggerimento, e un "si'" detto per educazione la farebbe partire
_MOSSA = (r"(?<!\ba )(?<!\bthe )(?<!\bmy )(?<!\bsome )(?:re)?(?:read|open|press|push|buy|drink|shoot|turn(?! into)|flip|switch|hide|heal|enter|exit|leave|save|check|examine|inspect|peek|search|touch|pull|lift|move(?! on)|carry|unlock|grab|pick|try)(?:ing)?|(?:take|taking|use|using)(?! (?:a|some|the|my) (?:drink|hand|break|coffee|nap|help|company|shower|guess|breath|minute|hint)| care| it (?:easy|anymore|any)| your time| advice)|(?:look|looking)(?! (?:after|like|forward|good|bad|for a way|you))|(?:go|going|get|getting) (?:in|out|inside|outside|back in|closer|near)|have a (?:closer |better |quick )?look|give it a (?:look|try|shot)|see (?:what is|inside|under|if it)|put my hands? \w+|(?:do|doing) (?:it|that|this)\b")
OFFERTA = re.compile(r"(?:\b(?:(?:do|did) you (?:want|need|prefer)(?: me)?(?: to)?|would you (?:like|want|prefer|rather)(?: me)?(?: to)?|(?:you )?(?:want|need) me to|you (?:want|would like|would rather)(?: i| me to)|if you (?:tell|ask) me(?: to)?|if you (?:want|like|say so)|if (?:it is ok|that is ok|you are ok) with you|(?:just )?(?:say the word|tell me (?:if|to|when(?: to)?))|what if (?:i|we)|how about (?:i|we|if i)?|why do not (?:i|we)|let us|let me(?! (?:think|see|know|guess|be|tell|ask|finish|breathe|go|out|in|remember|get this))|(?:just )?waiting for you to|(?:can|could|may|shall|(?<!how )should|do) (?:i|we)|we (?:can|could|should|have to|need to|must|might|had better|ought to)(?! not)|it might be worth|i had better(?! not))|(?<!that )(?<!things )(?<!thing )(?<!all )(?<!what )(?<!as )(?<!place )\bi (?:can|could|might|should|must|have to|need to|ought to)(?! (?:not|never|hardly|barely)\b))\b(?: \S+){0,4}? (?:" + _MOSSA + r")\b")
OFFERTA_SCELTA = re.compile(r"\bif you want me to\b.*\b(?:tell me|just say|say so|say it|say the word|ask me|just ask|let me know)\b|\b(?:tell me|just say so|say so|let me know|just ask|say the word) if you (?:want|need|would like) me to\b|^(?:(?:so|and|but|well|then) )*(?:do i|should i|shall i|i will|i) (?:read|open|take|press|turn|go|look|check|enter|switch)\b.* or (?:do|would|should|not|no|leave|stay|keep|just|continue)\b|\bi (?:will|would|can|could|might|am going to)\b(?: \S+){0,2}? (?:" + _MOSSA + r"|find out)\b.*\bif (?:you (?:want|like|say so|tell me|ask|would like)|that is (?:ok|okay|what you want))\b|\bif (?:you (?:want|like|say so|tell me|ask|would like))\b.*\bi (?:will|would|can|could)\b(?: \S+){0,2}? (?:" + _MOSSA + r"|find out)\b|\bi would (?:have|need) to (?:" + _MOSSA + r"|get closer)\b(?! (?:be|think))|\bdo you want me to (?:do|run|make|start|carry|perform)\b|\bwant me to (?:do|run|make|start|perform)\b|^(?:(?:ok|okay|well|so|then|fine) )*i am going (?:there|in|out)\b(?: (?:anyway|now))?$")   # "should I read it or would you rather...", "if you want me to go there, just say so"
# un posto nominato: di passaggio ("il mobile vicino al letto"), come partenza ("allontanati dal tavolo") o per dire di no ("non al letto")
_PREP = r"(?: (?:to|of|from|at|in|on|into|the|a|an|that|this|those|these|your|my))*$"
RIFERIMENTO = re.compile(r"\b(?:(?:the|a|an|that|this|those|these|your|some) (?!look|step|second|moment|bit|walk|left|right|minute|peek)\w{2,}(?: \w+){0,2}|(?:the|that|this) one|something|anything|things?|stuff) (?:near|next|by|beside|close|closest|nearest|across|opposite|in front|facing|behind|above|on top|under|underneath|below|beneath|past|beyond|after|before|between|(?:on|to) the (?:left|right))" + _PREP)
PARTENZA = re.compile(r"\b(?:move|get|step|walk|come|back|stay|go|climb|stand|pull|turn)(?: \w+)? (?:away from|from|off|out of|up from)(?: (?:the|that|this|your))?$|\b(?:leave|exit)(?: (?:the|that|this|your))?$")
NEGATO = re.compile(r"\b(?:not(?: \w+){0,3}?|instead of|rather than|forget(?: about)?|never mind|enough(?: of| with)?|no more|leave|skip|except|without)" + _PREP)
CORTESIE = set('come on rio hey listen ok okay so now right away well and then go please kindly just again try trying to at in into on up off over of the a an that this that these those it one some here there for me us you have take give get bit little quick closer good look'.split())
ORDINE_NUDO = re.compile(r"(?:(?:come on|hey|rio|ok|okay|so|well|now|then|and|go|please|just|listen|right|quick) )*(?:try (?:to |and )?\w{2,}\b|go (?:and )?(?:" + controlli.IMPERATIVI + r")\b|(?:" + controlli.IMPERATIVI + r"|tear|smash|pull|take a|give (?:it )?a|have a)\b)")
# "Sparare agli armadi", "Corriamo al quadro": lo stesso ordine con il verbo in un'altra forma. Non vale mai come quello dell'elenco: innocuo parte, se no Rio chiede
ALL_INFINITO = re.compile(r"(?!)")   # in inglese l'infinito e' uguale all'imperativo: "let us shoot the lockers", "I want you to shoot the lockers" stanno in CORTESE
# "Potresti sparare al pannello?": una richiesta detta come domanda. Non fa mai partire niente: Rio chiede "quale?" o "vuoi che lo faccia?". "Puoi vedere / dirmi" chiede un'altra cosa
CORTESE = re.compile(r"(?:(?:rio|ok|okay|hey|listen|sorry|excuse me|so|well|come on|and|then|now|please) )*(?:(?:could|can|would|will) you(?: (?:please|just|maybe|kindly|possibly|quickly))*(?: (?:mind|try to|try and|go and))?|(?:can|could|would) not you|(?:would|do) you mind|are you able to|you (?:should|could|need to|have to|had better)|i (?:want|need) you to|i would (?:like|love) you to|let us|why do not (?:you|we)|how about you|do me a favor and)(?: (?:please|just|go and|try to))* "
                     r"(?!(?:see|hear|feel|tell|talk|speak|describe|explain|understand|help|be|make|say|remember|think|imagine|believe|stay|know|not|do|guess|show|like|want|stand|smell|ever|really|still|always|mind|sleep|wait|calm|relax|hurry|trust|say|sing|dance|love|live|give me|have (?!a look))\b)(?P<fa>\w+\b.*)")
IRREGOLARI = {'going': 'go', 'giving': 'give', 'taking': 'take', 'climbing': 'climb', 'leaving': 'leave', 'coming': 'come', 'getting': 'get', 'moving': 'move', 'using': 'use', 'closing': 'close'}
DI_MOTO = {'go to', 'go to the', 'walk', 'run', 'dash', 'go back', "let's walk", 'advance', 'advance faster', 'go fast', 'go on to'}   # "corri verso il quadro": da vicino il gioco non ha un passo piu' in la', ha "guarda"
STESSO_VERBO = {'fire at': 'shoot', 'smash': 'break', 'shut': 'close', 'picup': 'take', 'get': 'take', 'search': 'check', 'look at': 'check', 'lookat': 'check', 'look in': 'check', 'move': 'move'}
FRA_DUE_NOMI = re.compile(r" ?(?:(?:of|to|for|into|at|in|on|by|near|next|in front|beside|with|that|which|goes|leads|leading|going|the|a|an|this)(?: |$))+")   # "the door TO THE infirmary", "the door THAT LEADS TO guest room two"
STESSO_POSTO = {a: b for x in (('salotto', 'soggiorno'), ('letto', 'camera_da_letto')) for a, b in (x, x[::-1])}   # nelle camere sono due nomi della stessa cosa
OFFERTA_CHIESTA = re.compile(r"\b(?:would you (?:like|rather|prefer)|better|maybe|perhaps|what about|how about|feel like)\b(?: \S+){0,4}? (?:" + _MOSSA + r")\b")   # solo con il punto di domanda
OFFERTA_SECCA = re.compile(r"^(?:(?:so|and|but|then|well|now|ok|okay|meanwhile|do|should|shall|will|i|we|am|are|going|to|just|let|us) )*(?:read|open|take|press|buy|drink|shoot|turn|enter|leave|check|grab|use|look (?:at|in|under|inside|behind|around)|go (?:in|out|there|inside|over there)|pick (?:it|them) up)(?: (?!what\b|who\b|where\b|how\b|why\b|which\b|whose\b)\S+){0,5}$")
ANNUNCIA = re.compile(r"^(?:(?:ok|okay|all right|alright|sure|fine|right|well|so|then|now|anyway|yes|yeah|good|and|but|got it|on it|ugh|of course|copy that|roger|if you say so) )+(?:(?:i will|i am going to|let me|here i go i will)(?: just| go and| go)? (?:read|open|take|press|push|buy|drink|shoot|turn|switch|enter|leave|go|look|check|try|do|grab|use|get|pick)|(?:i am )?(?:reading|opening|taking|pressing|pushing|buying|drinking|shooting|turning|switching|entering|leaving|going|looking at|checking|trying|grabbing|using))\b(?! (?:only|always|never|to pretend|a (?:guess|break|breath)|care|it easy|crazy|insane|nuts|after|like|forward|for a way|to (?:be|die|scream|cry|need|say|tell))\b)")   # "Okay, I'll read it then.": dice che lo fa, ma nessun ordine parte
# Rio non dice mai di aver fatto una cosa che non ha fatto: poi ci crede anche lei, e alla richiesta vera risponde "l'ho gia' preso"
_FATTI = {'take': r"taken|took|picked up|grabbed|pocketed|put away", 'read': r"read|skimmed|flipped through|looked through", 'open': r"opened|unlocked|forced", 'press': r"pressed|pushed|hit", 'turn on': r"turned on|switched on", 'turn': r"turned(?: over| on| off)?|flipped(?: over)?|switched(?: on| off)?", 'drink': r"drunk|drank", 'buy': r"bought", 'shoot': r"shot", 'use a heal': r"used", 'use': r"used"}
L_HO = re.compile(r"\b(?:i|we) (?:have |had )?(?:just |already |finally |also )*(?P<p>" + '|'.join(_FATTI.values()) + r")\b(?= (?:it|them|this|that one|the|both|one)\b)")
ECCO_FATTO = re.compile(r"\b(?:there|all|and|it is|that is|consider it|job|well) done\b(?! for)|\bthere you go\b|\bdid it$|" + _CON_OK + r"done(?: operator| boss| now)?$|" + _CON_OK + r"(?:taken|opened|pressed|turned (?:on|over|off)|picked up|grabbed|unlocked|switched (?:on|off)|got it in my (?:hand|pocket|bag))(?: operator)?$|\b(?:it is|they are|i have (?:got )?(?:it|them)) (?:now |already |safely )?(?:in my (?:pocket|hands?|bag|purse)|with me|safe with me)\b|\b(?:put|stuck|slipped|tucked) (?:it|them) in my (?:pocket|bag|purse)\b")
ME_LO_PRENDO = re.compile(r"(?<!not )\bi (?:will |am going to |am )?(?:take|taking|put|putting|grab|grabbing|keep|keeping|carry|carrying|stick|sticking|slip|slipping|hide|hiding) (?:it|them|that|this|the \w+(?: \w+)?) (?:\w+ )?(?:in(?:to)? my \w+|with me|along|away|right away|right now|now|myself)\b|(?<!not )\bi will (?:take|grab|keep|pocket|get) (?:it|them|that|this)\b|\bi will pick (?:it|them|that) up\b")
LO_FACCIO = re.compile(r"^(?:(?:and|so|ok|okay|well|uh|um|then|fine|sure|hmm|all right) )*(?:i (?:will|am going to) (?:just )?(?:read|open|take|press|push|turn|buy|drink|try|do|enter|switch|grab|get|use|go) (?:it|them|that|this|one|in|on|there)\b|i am (?:reading|opening|taking|pressing|pushing|turning|buying|drinking|trying|doing|entering|switching|grabbing|getting|using|going) (?:it|them|that|this|in|on|there)\b|(?:reading|opening|taking|pressing|pushing|turning|switching|grabbing|doing) (?:it|them|that|this) (?:on )?now\b)(?! (?:only|always|never|easy|gladly)\b)")   # "I'll turn it on, but don't expect miracles." dopo un "up to you": non parte niente
# "leggi il quaderno verde", "prendi il giornale sul tavolo": l'ordine dell'elenco piu' un particolare che non cambia quale cosa (nella stanza ce n'e' una sola)
DETTAGLI = re.compile(r"\b(?:(?:green|light blue|blue|electronic|electric|white|open|security|handwritten|old|gossip|celebrity|show|guard s|guards) )*(notebook|newspaper|magazine|report|note|paper cup|cup|keyboard)(?: (?:of the guards?|hanging (?:there|up)|in the back|(?:that (?:is|you see|you have) )?(?:on the (?:table|desk|locker|wall)|there|over there|right there|here|in front of you|next to you)))*(?= |$)")
# "rileggilo", "guardala di nuovo": rifare una cosa gia' fatta che non cambia niente (il segno c'e' gia': li legge solo la risposta stessa, vedi ../regola/elenco.md)
DI_NUOVO = re.compile(r"\bre ?(?:read|check|examine)\w*|\bagain\b|\b(?:once|one) more(?: time)?\b|\banother (?:time|look)\b|\bfrom the (?:top|start|beginning)\b")
DETTAGLI_PRIMA, MAI = DETTAGLI, re.compile(r"(?!)()")   # vale solo dove di quelle cose ce n'e' una (cervello.json, "dettagli"): lo cambia lascia()
# "Swite del sole", "Fai a salvataggio", "Osservarazioni": un ordine dell'elenco sentito male (_quasi_detto)
VAI_MALE = {'goal', 'gold', 'cole', 'dough', 'goat', 'gow', 'gore', 'gogh', 'ago', 'rio'}   # come il riconoscitore puo' scrivere "go". Niente "going", "goes", "got": sono racconti
SENZA_PESO = DETTO.ARTICOLI | set('the a an to at in into toward towards number of s on over'.split())
AVANTI_LI = re.compile(r"(?:(?:come on|rio|ok|okay|so|now|right|well|please|just) )*(?:(?:go|move|walk|keep going|step|come) )?(?:forward|straight (?:ahead|on)|closer)(?: (?:rio|please|then|now|a bit|a little|some more|more))*|(?:come on |rio |ok |okay |now )*(?:go (?:there|over there|to it|up to it)|get (?:closer|over there)|head over there|walk over there)(?: (?:rio|please|now|then))*")   # non "go on" ne' "go ahead": vogliono dire "continua"
GUARDARE = re.compile(r"(?i)(?:look|check|search|examine|inspect|investigate|observe|see|watch|find|read)\b.*")   # "che c'e' in sala d'attesa", "osserva il corridoio": nell'elenco vogliono dire andarci, ma chi parla vuole guardare. Uscire cosi' non e' un ordine chiaro: chiede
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
SPAZI = re.compile(r"[\x00-\x20\x7f\u00a0]+")


uscita_vaga = getattr(controlli, 'uscita_vaga', lambda frase: False)   # "esci" dove le uscite sono piu' d'una: arriva con i controlli nuovi (squadra Controlli)


class RichiestaSbagliata(ValueError):
    pass


# ------------------------------------------------------------------ le parole che il gioco accetta
class Vocabolari:
    """Per ogni vocabolario, tutti gli ordini delle liste italiane, scritti esattamente come li vuole il gioco."""
    def __init__(self):
        self.ordini = {}
        for voc in S.CONTESTI:
            d = {}
            with open(scena.lista(S.SCENA, voc), encoding='utf-8') as fh:
                for r in fh:
                    p = r.rstrip('\n').split('\t')
                    if p[0] == 'F' and len(p) >= 8 and p[6]:
                        x = p[6].split('|')
                        d.setdefault(tuple(y.lower() for y in x), x)
            self.ordini[voc] = d
        self._note = {}

    def forme(self, voc, ordine, dal_gioco=None):
        """Tutti i modi equivalenti di dare quest'ordine in quel vocabolario, il migliore per primo. dal_gioco = ordini validi adesso (solo per il primo passo)."""
        chiave = (voc, ordine.lower())
        if dal_gioco is None:
            if chiave not in self._note:
                self._note[chiave] = self._cerca(self.ordini[voc], voc, ordine)
            return self._note[chiave]
        return self._cerca(dal_gioco, voc, ordine)

    @staticmethod
    def _cerca(lista, voc, ordine):
        esatto = tuple(x.strip().lower() for x in ordine.split(' + '))
        v, g = Stanza.parti(ordine)
        posto = S.POSTI.get(g) if v in S.VERBI_ANDARE else None
        r = [lista[esatto]] if esatto in lista else []
        if posto and S.CONTESTI.get(voc) != posto:
            preferiti = {'go to the': 0, 'go to': 1, '': 2}
            altri = []
            for k, x in lista.items():
                kv, kg = (k[0], k[1]) if len(k) > 1 else ('', k[0])
                if S.POSTI.get(kg) == posto and kv in preferiti:
                    altri.append((preferiti[kv] if posto not in S.ESCONO else {'leave the room': 0, 'exit the room': 1}.get(kg, 2 + preferiti[kv]), k, x))
            r += [x for _, _, x in sorted(altri, key=lambda y: y[:2])]
            if len(esatto) == 1 and r and posto not in S.ESCONO:   # un nome da solo puo' completare un verbo rimasto in sospeso nel gioco: meglio la forma con il verbo
                r = [x for x in r if len(x) > 1] + [x for x in r if len(x) == 1]
        else:
            f = Stanza._forma(ordine)
            r += [x for k, x in lista.items() if Stanza._forma(' + '.join(x)) == f]
        unici = []
        for x in r:
            if x not in unici:
                unici.append(x)
        return unici[:4]


# ------------------------------------------------------------------ sottotitoli
def sottotitolo(testo, largo=84):
    """Divide in parti con ' | ', come le battute di voices.tsv: a fine frase, o a una virgola se la frase e' lunga."""
    testo = SPAZI.sub(' ', testo.replace('/', ' ').replace('|', ' ')).strip()
    pezzi_ = []
    for f in Controlli.frasi(testo):
        while len(f) > largo + 12:
            tagli = [m.end() for m in re.finditer(r"[,;:]\s|(?<!even)(?<!just)\s(?=(?:and|but|because|or|when|so|if|while)\s)", f) if 25 <= m.end() <= largo and len(f) - m.end() >= 15] or [m.end() for m in re.finditer(r'\s', f) if m.end() <= largo]
            meta = len(f) / 2 if len(f) <= 2 * largo else largo
            t = min(tagli, key=lambda x: abs(x - meta)) if tagli else largo
            pezzi_.append(f[:t].strip()); f = f[t:].strip()
        pezzi_.append(f)
    parti = []
    for p in pezzi_:
        if parti and len(parti[-1]) + len(p) + 1 <= largo and (len(parti[-1]) < 30 or len(p) < 30):
            parti[-1] += ' ' + p
        elif p:
            parti.append(p)
    return ' | '.join(parti)


class _Pronta(Exception):
    """L'ombra e' arrivata a chiedere la risposta al modello: la richiesta e' quella (utente, schema, opzioni)."""


class RioNelGioco(Cervello):
    vocabolari = in_lista_ma_domande = None
    _di_scena = {}   # scena -> Vocabolari

    def __init__(self, porta, scheda, modello='gemma31', seme=None):
        super().__init__(porta, None, modello, None, seme, scheda)
        self.inventario, self.oggetti = None, scena.vestita(scheda.vesti, None)   # che cosa ha con se': lo manda il gioco
        self.diario = Diario()   # quello che e' successo nel gioco: lo scrive il gioco, il servizio dice in che cartella sta
        self.altre = {}   # scena -> segni "x_..." lasciati nelle altre stanze: il gioco non li registra
        self.flag_veri = set()   # gli ultimi mandati dal gioco: su questi, e non su quelli previsti, si decide che cosa e' innocuo
        RioNelGioco.vocabolari = self._vocabolari()
        if RioNelGioco.in_lista_ma_domande is None:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'domande_in_lista.txt'), encoding='utf-8-sig') as fh:
                RioNelGioco.in_lista_ma_domande = {norma(x) for x in fh if x.strip() and x[0] != '#'}
        self.validi, self.lavoro, self.attesi, self.nuova_luce, self.luce, self.corpo_rio = {}, M.Lavoro(), None, 0, None, {}
        self.esce = self.in_lista = self.da_oltre = False
        self.oltre = self.oltre_attesa = ''   # quello che resta da fare dopo la porta: quello che torna al gioco adesso, quello che aspetta il si' a "Esco?"
        self.vicino, self.passi_scelti, self.dopo, self.domanda_ms, self.p6, self.capita, self.gia_detto, self.guai, self.poi = None, [], False, 0, None, None, None, [], ''
        self.lasciata = -9   # numero della frase in cui una domanda "vuoi che...?" e' caduta senza un si'
        self.viste, self.entrata, self.letta = 0, None, None   # righe del diario gia' contate dall'ultima frase; le bandierine mandate con /scena; la situazione che il modello ha gia' letto
        self.conferma, self.permessi, self.passi_dove, self.fermati, self.nomina_lui, self.p7 = None, {}, [], [], '', None   # conferma = {'unita': [...], 'volte': n}: l'ordine per cui Rio ha appena chiesto "vuoi che...?"
        self.insieme = self.corsa = self.ricordo = None; self.presa = False   # la risposta partita insieme alla domanda sugli ordini; quella che si sta usando; (corsa, frase, tipo) di un ricordo che il modello sta ancora scrivendo. presa = in questa frase e' servita la risposta partita insieme (per il registro)
        self.dialogo = None   # la scheda del dialogo guidato in cui e' arrivata questa frase (dialogo.py)
        self.aiuto_ora = None   # l'aiuto da dargli con questa frase (aiuti.py)
        self._controlli_del_gioco()

    def lascia(self, n):
        """Il gioco e' in un'altra stanza: S diventa quella, cambiano vocabolari e ordini innocui. La conversazione continua; dei posti di prima restano solo i segni. Subito dopo va chiamata cambia_scheda()."""
        self.altre[S.SCENA] = {x for x in self.stanza.flag if isinstance(x, str)}
        vita, capsule = self.stanza.vita, self.stanza.capsule
        scena.scegli(n); innocui.scegli(n)
        RioNelGioco.vocabolari = self._vocabolari()
        globals()['DETTAGLI'] = DETTAGLI_PRIMA if S.DETTAGLI else MAI
        self.stanza = Stanza()
        self.stanza.vita, self.stanza.capsule, self.stanza.flag = vita, capsule, self.altre.pop(n, set())
        self.attesi = self.conferma = self.in_sospeso = self.luce = None   # una domanda fatta di la' non aspetta piu' risposta
        self.chiesta_uscita, self.nuova_luce, self.validi = False, 0, {}

    def cambia_scheda(self, scheda):
        """Istruzioni fisse e controlli per questa stanza in questo momento della storia."""
        self.scheda = scheda
        self.controlli = self._controlli()
        self._controlli_del_gioco()
        self.oggetti = scena.vestita(scheda.vesti, self.inventario)

    def _controlli_del_gioco(self):
        accorcia = self.controlli.accorcia   # sottotitoli: piu' corti che nella chiacchierata a tastiera
        self.controlli.accorcia = lambda t, racconta, _a=accorcia: self._corta(_a(t, racconta), 250 if racconta else 165)
        problemi = self.controlli.problemi   # e mai un'offerta: la frase cade o si rifa'
        self.controlli.problemi = lambda r, frase, *x, _p=problemi, **y: _p(r, frase, *x, **y) + ([('finto', 'you have not done anything just now and you are not about to: do not say you did it, took it, read it or opened it, and do not say you are doing it.')] if self.finge(r['dico']) else []) + ([('offerta', 'do not offer to do anything and do not suggest moves, not even as a question: just answer, what to do is up to the operator.')] if self.offre(r['dico']) else []) + dialogo.problemi(self, r['dico']) + self._agganci('problemi', [], r, frase)

    @classmethod
    def _vocabolari(cls):
        if S.SCENA not in cls._di_scena:
            cls._di_scena[S.SCENA] = Vocabolari()
        return cls._di_scena[S.SCENA]

    def _corta(self, t, massimo):
        f = self.controlli.frasi(t)
        while len(f) > 1 and len(' '.join(f)) > massimo:
            f = f[:-1]
        return ' '.join(f)

    def tardi(self):
        return time.monotonic() - self.lavoro.inizio > NIENTE_NUOVI_TENTATIVI

    # ---------------------------------------------------------------- salvare e tornare indietro
    CAMPI = ('usate', 'ultima_registrata', 'in_sospeso', 'chiesta_uscita', 'delicato', 'grave', 'ultimo_attacco', 'modi_usati', 'ultimi_argomenti', 'n', 'attesi', 'nuova_luce', 'luce', 'conferma', 'oltre_attesa')
    CAMPI_STANZA = ('luogo', 'flag', 'vita', 'capsule', 'chip', 'finita', 'eventi', 'appena')

    def foto(self):
        return copy.deepcopy([{k: getattr(self, k) for k in self.CAMPI + ('moduli',)}, vars(self.memoria), {k: getattr(self.stanza, k) for k in self.CAMPI_STANZA}])

    def torna_a(self, foto):
        for dove, valori in zip((self, self.memoria, self.stanza), copy.deepcopy(foto)):
            for k, v in valori.items():
                setattr(dove, k, v)

    def in_testo(self):
        a, m, st = self.foto()
        moduli = a.pop('moduli')
        a['usate'], st['flag'] = sorted(a['usate']), sorted(st['flag'], key=str)
        if a['attesi']:
            a['attesi']['prima']['flag'] = sorted(a['attesi']['prima']['flag'], key=str)
        altro = {'scena': S.SCENA, 'altre': {str(n): sorted(x) for n, x in self.altre.items()}} if S.SCENA != 13 or self.altre else {}   # con la prima stanza sola il file resta com'e' sempre stato
        if moduli:
            altro['moduli'] = moduli
        return json.dumps({'versione': 1, 'cervello': a, 'memoria': m, 'stanza': st, **altro}, ensure_ascii=False, indent=1)

    def da_testo(self, testo):
        d = json.loads(testo)
        if d['versione'] != 1:
            raise ValueError('versione della memoria sconosciuta')
        a, m, st = d['cervello'], d['memoria'], d['stanza']
        # Un salvataggio fatto con una versione di prima: quello che allora non c'era comincia vuoto, quello che non c'e' piu' si lascia. I ricordi non si perdono.
        if not {'scambi', 'riassunto'} <= set(m) or not all(isinstance(x, dict) and {'op', 'rio'} <= set(x) for x in m['scambi']):
            raise ValueError('non sono ricordi di Rio')
        base = self.foto()
        a, m, st = [{k: x[k] if k in x else v for k, v in b.items() if k != 'moduli'} for x, b in zip((a, m, st), base)]
        m['scambi'] = [{'gioco': [], 'tipo': None, **x} for x in m['scambi']]
        a['conferma'], a['chiesta_uscita'] = None, False   # una domanda fatta prima di salvare o caricare non aspetta piu' risposta
        a['usate'], st['flag'] = set(a['usate']), set(st['flag'])
        if a['attesi']:
            a['attesi']['prima']['flag'] = set(a['attesi']['prima']['flag'])
        c = self.controlli.coerenza   # quello che nella memoria contraddice il gioco si dimentica (partite salvate prima della scheda nuova)
        m['di_te'] = [x for x in m['di_te'] if c.ricordo_buono(x)]
        m['riassunto'] = ' '.join(f for f in self.controlli.frasi(m['riassunto']) if c.ricordo_buono(f))
        if not a['attesi']:   # 'attesi' punta a uno scambio per posizione
            m['scambi'] = [s for s in m['scambi'] if not (s['rio'] and any(k == 'contraddice' for k, _ in c.problemi(s['rio'], s['op'])))]
        self.altre = {int(n): set(x) for n, x in d.get('altre', {}).items()}
        if d.get('scena', 13) != S.SCENA:   # salvata in un'altra stanza: di quella restano i segni, qui si comincia guardando il gioco
            self.altre[d.get('scena', 13)] = {x for x in st['flag'] if isinstance(x, str)}
            a.update(attesi=None, in_sospeso=None, luce=None, nuova_luce=0)
            st = {k: copy.deepcopy(getattr(self.stanza, k)) for k in self.CAMPI_STANZA} | {'vita': st['vita'], 'capsule': st['capsule'], 'flag': self.altre.pop(S.SCENA, set())}
        a['moduli'] = d['moduli'] if isinstance(d.get('moduli'), dict) else {}
        self.torna_a([a, m, st])

    # ---------------------------------------------------------------- 1. la fotografia del gioco
    @staticmethod
    def leggi_richiesta(d, muta=False):
        """Controlla i campi e li mette in forma. Un campo facoltativo sbagliato non fa cadere la frase: vale il valore di riserva. muta = senza frase (iniziativa)"""
        if not isinstance(d, dict):
            raise RichiestaSbagliata('serve un oggetto JSON')
        r = {'id': d.get('id')}
        if isinstance(r['id'], bool) or not isinstance(r['id'], int):
            raise RichiestaSbagliata('manca "id" (numero)')
        if not muta and (not isinstance(d.get('testo'), str) or not re.search(r'\w', d['testo'])):
            raise RichiestaSbagliata('manca "testo"')
        r['testo'] = '' if muta else SPAZI.sub(' ', d['testo']).strip()[:400]
        if not isinstance(d.get('contesto'), str) or not isinstance(d.get('scena'), int):
            raise RichiestaSbagliata('mancano "contesto" o "scena"')
        r['contesto'], r['scena'] = d['contesto'].lower().removesuffix('.ctx'), d['scena']
        num = lambda x, riserva, a, b: min(b, max(a, int(x))) if isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e9 else riserva
        rio = d.get('rio') if isinstance(d.get('rio'), dict) else {}
        r['rio'] = {'cammina': bool(rio.get('cammina')), 'seduta': bool(rio.get('seduta')), 'x': rio.get('x'), 'z': rio.get('z')}
        r['vita'] = num(d.get('vita'), 1000, 0, 1000)
        r['seguito'], r['esce'], r['in_lista'] = d.get('seguito') is True, d.get('esce') is True, d.get('in_lista') is True
        r['oltre'] = d.get('oltre') is True   # l'aveva detto prima di passare la porta: adesso Rio e' di la'
        r['aperto'] = d['aperto'] if d.get('aperto') in ('mappa', 'parole', 'descrizione', 'comandi') else None
        sic = d.get('sicurezza')
        r['sicurezza'] = float(sic) if isinstance(sic, (int, float)) and not isinstance(sic, bool) and 0 <= sic <= 1 else 1.0
        fatti = d.get('fatti') if isinstance(d.get('fatti'), dict) else {}
        r['fatti'] = {int(k) for k, v in fatti.items() if str(k).isdigit() and v not in (0, False, None, '0', '')}
        r['capsule'] = num(d.get('capsule'), 2 if 133 in r['fatti'] else 1, 0, 99)
        parti = lambda o: tuple(x.strip() for x in o) if isinstance(o, list) and o and all(isinstance(x, str) and x.strip() for x in o) else None
        lista = lambda x: [p for p in map(parti, x) if p] if isinstance(x, list) else []
        r['ordini'] = {tuple(y.lower() for y in p): list(p) for p in lista(d.get('ordini'))[:3000]}
        r['eseguiti'] = lista(d.get('eseguiti'))[-40:] if isinstance(d.get('eseguiti'), list) else None
        r['dette'] = [x for x in d.get('dette') if isinstance(x, int) and not isinstance(x, bool)][-24:] if isinstance(d.get('dette'), list) else []
        v = d.get('vicino') if isinstance(d.get('vicino'), dict) else None
        r['diario'] = d['diario'] if isinstance(d.get('diario'), str) else None
        r['vicino'] = {'testo': v['testo'][:200], 'ordine': parti(v.get('ordine')), 'punteggio': v.get('punteggio')} if v and isinstance(v.get('testo'), str) else None
        # dalla 1.7: chi non li manda, o li manda sbagliati, ha None e tutto va come prima
        vero = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e9
        punto = lambda x: isinstance(x, list) and len(x) == 3 and all(map(vero, x))
        diz = lambda k: d[k] if isinstance(d.get(k), dict) else {}
        r['rio'].update({k: rio[k] if vero(rio.get(k)) else None for k in ('y', 'gira')})
        a = rio.get('adesso'); r['rio']['adesso'] = a if isinstance(a, list) and len(a) == 2 and all(map(vero, a)) else None   # dov'e' quando la frase e' finita: x e z sono di quando ha premuto
        w, t, i = diz('vista'), diz('tono'), diz('interrotta')
        misure = ('focale', 'mezza_larga', 'mezza_alta')
        r['vista'] = {k: w[k] for k in ('occhio', 'mira') + misure} if punto(w.get('occhio')) and punto(w.get('mira')) and all(vero(w.get(k)) and w[k] > 0 for k in misure) else None
        r['accesi'] = [x for x in d['accesi'] if isinstance(x, int) and not isinstance(x, bool)][:5000] if isinstance(d.get('accesi'), list) else None
        r['indicato'] = d['indicato'].strip()[:80] or None if isinstance(d.get('indicato'), str) else None
        r['inventario'] = {int(k): int(v) for k, v in d['inventario'].items() if str(k).isdecimal() and vero(v)} if isinstance(d.get('inventario'), dict) else None
        r['tono'] = {k: float(t[k]) for k in ('volume', 'velocita') if vero(t.get(k))} or None
        r['interrotta'] = {'id': i['id'], 'letto': i['letto'][:600]} if isinstance(i.get('id'), int) and isinstance(i.get('letto'), str) else None
        r['silenzio'] = float(d['silenzio']) if vero(d.get('silenzio')) and d['silenzio'] >= 0 else None
        return r

    def _luogo(self, d, ultimo):
        """Il vocabolario dice davanti a che cosa sta. Dentro una cella e' lo stesso della stanza: lo dice la posizione, se c'e', o l'ultimo ordine eseguito."""
        luogo = S.CONTESTI.get(d['contesto'], 'libera')
        if luogo != 'libera':
            return luogo
        x, z = d['rio'].get('adesso') or (d['rio']['x'], d['rio']['z'])
        if isinstance(x, (int, float)) and isinstance(z, (int, float)) and S.POSIZIONE:
            return next(p for m, p in S.POSIZIONE if m is None or (({'x': x, 'z': z}[m[1]] < int(m[3])) if m[2] == '<' else ({'x': x, 'z': z}[m[1]] > int(m[3]))))
        return ultimo if ultimo in S.CELLE_POSTI else 'libera'

    def _possibili(self, luogo, ordine):
        """I numeri di tutte le battute che il gioco puo' dire a quest'ordine."""
        v, g = Stanza.parti(ordine)
        r = set()
        p = S.POSTI.get(g) if v in S.VERBI_ANDARE else None
        if p:
            r |= set(S.ANDARE[p]) | {S.GIA_QUI.get(p, 0)} | set(sum(S.CELLE[p][:2], ()) if p in S.CELLE else ())
        for k in ((S.VOCABOLARI.get(luogo, S.LIBERO), g), ('*', g)):
            if k in S.SEMPLICI:
                r |= set(S.SEMPLICI[k][0]) | set(S.SEMPLICI[k][2] or ())
        for x in self.stanza._risposte.get((S.VOCABOLARI.get(luogo, S.LIBERO), v, g), []):
            r |= {b['battuta'] for parte in ('prima', 'dopo') for b in x.get(parte) or []}
        return r | ({635, 8664} if ordine.lower() in S.CURA else set())

    def _vale_a(self, luogo, ordine):
        prova = self._copia()
        prova.luogo = luogo
        return prova.valido(ordine)

    def sincronizza(self, d):
        """Rifa' lo stato con quello che il gioco dice essere successo davvero dall'ultima frase."""
        self.diario.leggi(d.get('diario'))
        m, st, a, fatti = self.memoria, self.stanza, self.attesi, []   # fatti: [scambio, posizione, luogo, ordine] di ogni ordine eseguito, per attaccarci le battute sentite
        self.attesi = None
        fuori = list(d['eseguiti'] or [])
        if a:
            s = m.scambi[a['scambio']] if a['scambio'] < len(m.scambi) else {'gioco': []}
            if d['eseguiti'] is None:   # il gioco non lo dice: ci si fida se Rio e' dove doveva essere
                quanti = len(a['coda']) if S.CONTESTI.get(d['contesto'], 'libera') == (st.luogo if st.luogo in S.VOCABOLARI else 'libera') else 0
            else:
                quanti, altri = 0, []
                for o in fuori:
                    if quanti < len(a['passi']) and tuple(x.lower() for x in o) in [tuple(x.lower() for x in f) for f in a['passi'][quanti]]:
                        quanti += 1
                    else:
                        altri.append(o)
                fuori = altri
            for k, v in copy.deepcopy(a['prima']).items():   # si rifa' solo quello che e' successo
                setattr(st, k, v)
            for i, o in enumerate(a['coda'][:quanti]):
                fatti.append((s, i, st.luogo, o)); st.esegui(o)
            if quanti < len(a['coda']):
                saltati = [e for e, _ in s['gioco'][quanti:]]
                s['gioco'] = s['gioco'][:quanti]
                for e in saltati:
                    if e in m.fatte[-6:]:
                        del m.fatte[len(m.fatte) - 1 - m.fatte[::-1].index(e)]
        for o in fuori:   # ordini dati con la voce diretta, senza passare di qui
            ordine = ' + '.join(o)
            if not st.valido(ordine):   # l'ha dato davanti a un altro mobile: ci e' arrivata per un'altra strada
                st.luogo = next((l for l, voc in S.VOCABOLARI.items() if tuple(y.lower() for y in o) in self.vocabolari.ordini[voc] and self._vale_a(l, ordine)), st.luogo)
            luogo, x = st.luogo, st.esegui(ordine)
            if not x['valido']:
                continue
            e = st.etichetta_di(ordine)
            if norma(e) == norma(ordine) and e not in S.AZIONI:
                continue   # "ciao", "sbrigati"...: niente che serva ricordare
            m.aggiungi(e, '', [(e, ' '.join(b['testo'] for b in x['battute']))], 'ordine')
            fatti.append((m.scambi[-1], 0, luogo, ordine))
        if fuori or a and quanti < len(a['coda']):   # intanto ha dato un ordine a voce, o la fila si e' fermata prima della domanda: il "si'" di adesso non risponde piu' a quella
            self.conferma, self.chiesta_uscita = None, False
        # le battute sentite davvero prendono il posto di quelle previste
        libere = list(d['dette'])
        for s, i, luogo, o in fatti:
            p = self._possibili(luogo, o)
            sue = [n for n in libere if n in p]
            if sue and i < len(s['gioco']):
                s['gioco'][i] = (s['gioco'][i][0], ' '.join(self.stanza.voci.get(n, '') for n in dict.fromkeys(sue)).strip())
                libere = [n for n in libere if n not in sue]
        dette = {norma(x) for x in m.dette(12)}
        sole = [self.stanza.voci[n] for n in dict.fromkeys(libere) if len(self.stanza.voci.get(n, '').split()) >= 3 and norma(self.stanza.voci[n]) not in dette]
        if sole and m.scambi:   # ha parlato da sola ("Ma mi sta guardando davvero?"): se lui commenta, deve sapere di che cosa
            m.aggiungi('', ' '.join(sole[-2:]), (), 'sua')
        self.usate |= set(d['dette'])
        # adesso la verita'
        self._verita(d)

    def _verita(self, d):
        """Quello che si vede adesso, senza passato."""
        st = self.stanza
        segni = {x for x in st.flag if isinstance(x, str)}
        if self.diario.c_e():   # i segni che il gioco non registra: dagli ordini scritti nel diario, anche quelli di quando Rio libera era spenta
            fatti, noti = self.diario.segni(S.SCENA)
            segni = segni | fatti if self.diario.monco else (segni - noti) | fatti   # diario completo: vale quello (dopo un caricamento la conversazione potrebbe saperne di piu' del gioco)
        b = S.SBLOCCO   # la cosa che nella stanza sblocca l'operatore
        if b and b['flag'] in d['fatti'] and self.luce is False and not d['fatti'] & b['fatto']:
            self.nuova_luce = 2
        self.luce = b['flag'] in d['fatti'] if b else None
        self.flag_veri = d['fatti']
        st.luogo, st.lato = self._luogo(d, st.luogo), d['contesto'] if d['contesto'] in S.ALTRI_VOCABOLARI else None
        st.flag, st.vita, st.capsule, st.finita = d['fatti'] | segni, d['vita'], d['capsule'], False
        st.eventi = [b['evento']] if b and self.nuova_luce and not st.flag & b['preso'] else []
        self.nuova_luce = max(0, self.nuova_luce - 1)
        self.validi, self.corpo_rio = d['ordini'], d['rio']
        self.inventario = d.get('inventario')
        self.oggetti = scena.vestita(self.scheda.vesti, self.inventario)

    # ---------------------------------------------------------------- 1 bis. i ricordi di quello che e' successo nel gioco (diario.py)
    def passato(self):
        return self.diario.passato(S.SCENA, self.stanza.flag)

    def corpo(self):
        t = self.stanza.corpo()
        return t[:-1] + ''.join(', ' + x for x in self.oggetti) + '.' if self.oggetti else t

    # Gli aiuti a gradini stanno in aiuti.py: ascolta() all'inizio di ogni frase, poi la voce vera del gioco, una riga nelle istruzioni, e dopo() controlla che l'abbia detto
    def aiuto(self, frase):
        return [] if self.dialogo else aiuti.riga(self)

    def ricordi(self, frase, fuoco):
        r = [self.diario.pagina(S.SCENA, c['nome'], self.stanza._ha) for c in fuoco]
        return self._agganci('ricordi', ['%s. %s' % (c['nome'], x) for c, x in zip(fuoco, r) if x] + self.diario.su(frase, S.SCENA, self.stanza.flag) + self.aiuto(frase), frase, fuoco)

    # ---------------------------------------------------------------- 2. gli ordini possibili adesso
    def passi(self, coda):
        """Ordini del cervello -> passi per il gioco (ognuno una lista di forme). Il primo deve essere fra quelli validi adesso, gli altri nel vocabolario del posto dove si arriva. Ritorna (passi, ordini tenuti)."""
        prova, r, tenuti = self._copia(), [], []
        self.passi_dove = []
        coda = [o for i, o in enumerate(coda) if o not in coda[:i] and not (o.lower() in S.CURA and any(x.lower() in S.CURA for x in coda[:i]))]   # "curati, usa una capsula" ne usa una sola
        if len(coda) > 1 and S.POSTI.get(Stanza.parti(coda[0])[1]) == prova.luogo and Stanza.parti(coda[0])[0] in ('', 'go to', 'go to the'):
            coda = coda[1:]   # "vai al tavolo e leggi il giornale" quando e' gia' al tavolo
        for o in coda[:5]:
            if o in S.POSTO_ORDINE.values() and S.POSTI[o.lower()] == prova.luogo:
                o = 'Go to + ' + o   # "vai al tavolo" quando e' gia' li': il nome da solo vorrebbe dire guardarlo
            f = self.vocabolari.forme(prova.vocabolario, o, None if r else self.validi)
            dove = prova.vocabolario
            if not f or not prova.esegui(o)['valido']:
                break
            # detto mentre cammina: quando la risposta arriva puo' essere gia' davanti al mobile, e li' lo stesso ordine si scrive in un altro modo
            f = f + [x for voc in self.vocabolari.ordini for x in self.vocabolari.forme(voc, o) if len(x) > 1 and x not in f and len(f) < 9]
            f = sorted([x for i, x in enumerate(f) if x not in f[:i]], key=lambda x: len(x) == 1 and x[0].lower() in S.POSTI and x[0].lower() not in ('leave the room', 'exit the room'))   # il nome da solo per ultimo
            if not S.VOCE_USCITA and not self._esce([o]):   # dove le porte sono piu' d'una: le forme per altri mobili non devono diventare un'uscita che nessuno ha chiesto
                f = [x for x in f if not any(scena.esce(voc, ' + '.join(x), self.stanza.flag) for voc in S.ORDINI_USCITA)] or f[:1]
            r.append(f); tenuti.append(o); self.passi_dove.append(dove)
            if prova.finita or S.POSTI.get(Stanza.parti(o)[1]) in S.SALVANO:
                break   # dopo l'uscita o la schermata dei salvataggi non si continua
        return r, tenuti

    def possibili(self):
        """Le voci dell'elenco che il gioco puo' eseguire: subito, o dopo uno spostamento che vale subito.
           Il posto dove Rio e' gia' resta in elenco: se manca, a "vai al tavolo" detto quando e' al tavolo il modello ripiega su un altro posto."""
        qui, r = self.gia_qui(), []
        for e in S.AZIONI if not self.stanza.finita else ():
            if not scena.visibile(e, self.stanza.flag):
                continue   # "leggi il documento" prima che il documento sia stato trovato: solo a leggerlo si saprebbe che esiste
            coda = self.stanza.coda(e)   # vuota anche per un posto senza ordine per andarci (003, "os_2072"): da qui non ci si arriva
            if e == qui or coda and len(self.passi(coda)[0]) == len(coda):
                r.append(e)
        return r if r != [qui] else []

    def gia_qui(self):
        return S.VAI_A.get(self.stanza.luogo, 'go to the middle of the room' if self.stanza.in_piedi else None)

    def _in_fila(self, etichette, n):
        """Etichette scelte dal modello -> unita' in fila (una per voce), come faceva cervello._ripulisci."""
        unita, prova, tenute = [], self._copia(), []
        for e in etichette:
            if e.startswith('shoot') and not re.search(r'\bsho[ot]\w*|\bfir(?:e|es|ing)\b|\bguns?\b|\bpistol\w*|\bblast\w*', n):
                continue
            prima, self.stanza.luogo = self.stanza.luogo, prova.luogo
            o = self.stanza.coda(e)
            self.stanza.luogo = prima
            if o and e not in tenute and all(prova.esegui(q)['valido'] for q in o):
                unita.append({'voce': e, 'ordini': o, 'via': None}); tenute.append(e)
        return unita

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

    def _altrove(self, n, u, prova):
        """La frase nomina un posto (o una cosa che sta in un posto) e l'ordine scelto dal modello va da un'altra parte? "Fai un salto alla porta dell'infermeria" non e' "vai alla camera uno". prova = dove sara' Rio in quel momento."""
        posto, ordine = S.AZIONI.get(u['voce'], (None, u['ordini'][-1]))
        w, liste = norma(u['voce'] or '').split(), self._numeri()[1]
        numero = next((i for i, l in enumerate(liste) if w and w[-1] in l), None)
        if numero is not None and len(w) > 1:   # "vai alla saracinesca sei" non e' "vai alla saracinesca tre"
            detti = re.findall(r'\b%s(?: number)? (\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b' % re.escape(w[-2]), n)
            if detti and not any(x in liste[numero] for x in detti):
                return True
        va, esce = posto or S.POSTI.get(Stanza.parti(ordine)[1]), self._esce(u['ordini'], prova)
        if not va or posto and va == prova.luogo and not esce or S.VOCE_USCITA and u['voce'] == S.VOCE_USCITA:   # uscire si dice in mille modi ("e poi ce ne andiamo"), e tanto prima chiede "Esco?"
            return False
        mete, passaggio = self._nominati(n)
        return bool(mete) and not {va, STESSO_POSTO.get(va)} & (mete | passaggio)

    # ---------------------------------------------------------------- 2 bis. la regola: che cosa puo' partire
    # Una "unita'" e' una cosa sola da fare: {'voce': voce di S.AZIONI o None, 'ordini': [ordini del gioco, compreso il "vai al tavolo" che serve per arrivarci], 'via': None | 'conosciuto' | 'confermato'}
    @staticmethod
    def _innocua(ordini, prova):
        """Tutti gli ordini dell'unita' sono innocui, ognuno nel posto dove Rio sara' in quel momento? prova = copia della stanza (non viene cambiata)."""
        c = Stanza(); c.luogo, c.flag, c.finita, c.capsule, c.lato = prova.luogo, set(prova.flag), prova.finita, prova.capsule, prova.lato
        for o in ordini:
            f = [x for x in RioNelGioco.vocabolari.forme(c.vocabolario, o)]
            if o in S.POSTO_ORDINE.values() and S.POSTI[o.lower()] == c.luogo:   # e' gia' li': come in passi()
                f = RioNelGioco.vocabolari.forme(c.vocabolario, 'Go to + ' + o)
            if not any(innocuo(c.vocabolario, x, c.flag) for x in f):
                return False
            c.esegui(o)
        return bool(ordini)

    def _esatta(self, frase, luogo):
        """La frase, tolte le parole di contorno, e' scritta tale e quale nell'elenco del gioco? Ritorna gli ordini (con lo spostamento, se la cosa e' davanti a un altro mobile) o None."""
        c = self.stanza.comandi

        def trova(voc):
            for k in (norma(frase), c.pulisci(frase)):
                o = c.frasi[voc].get(k)
                if o and k not in self.in_lista_ma_domande and detto(frase, k) and o.lower() not in CONVERSAZIONE and o.lower().split(' + ')[-1] not in ('around there', 'anywhere', 'somewhere'):
                    return o
        o = trova(self._voc(luogo))
        if o:
            posto = S.POSTI.get(o.lower().split(' + ')[-1])
            if posto in S.VOCABOLARI and posto != luogo:   # "leggi la rivista" da lontano: il gioco va al tavolo; qui poi la legge
                q = trova(S.VOCABOLARI[posto])
                x = q and next((x for p, x in S.AZIONI.values() if p == posto and Stanza._forma(x) == Stanza._forma(q)), None)
                if x and x.lower().startswith('look in') and not q.lower().startswith('look in'):   # "guardiamo la teca cinque": ci va. Guardarci DENTRO e' un altro ordine: insieme solo se e' innocuo
                    la = self._copia(); la.esegui(o); x = x if self._innocua([x], la) else None
                return [o, x] if x else [o]
            return [o]
        for altro, voc in S.VOCABOLARI.items():
            if altro != luogo and altro in S.POSTO_ORDINE:   # dove non c'e' un ordine per andarci, da qui non ci si arriva
                q = trova(voc)
                x = q and next((x for p, x in S.AZIONI.values() if p == altro and Stanza._forma(x) == Stanza._forma(q)), None)
                if x:
                    return [S.POSTO_ORDINE[altro], x]
        return None

    def _voce(self, ordini):
        e = self.stanza.etichetta_di(ordini[-1])
        return e if e in S.AZIONI else None

    def _spostamento(self, ordini):
        """Tutti questi ordini spostano Rio e basta (un posto, una porta), o sono innocui?"""
        def uno(o):
            v, g = Stanza.parti(o)
            return o.lower() in ('go back', 'leave the room', 'exit the room') or (v or '').lower() in DI_MOTO or not v and g in S.POSTI
        return all(uno(o) for o in ordini) or self._innocua(ordini, self._copia())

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

    def _conosciuti(self, frase, intesa):
        """La frase e' un ordine che Rio conosce, detto per intero (o due o tre in fila)? Allora parte subito, qualunque cosa sia. Ritorna le unita', o None.
           Una domanda, un divieto, un racconto che lo contengono non sono quell'ordine: lo dicono detto() e il confronto con tutta la frase."""
        v = self.vicino
        if v and v['ordine'] and norma(v['testo']) not in self.in_lista_ma_domande and ' + '.join(v['ordine']).lower() not in CONVERSAZIONE and (self.in_lista or (v['punteggio'] or 0) >= -40 and detto(frase, v['testo'])):
            o = self._esatta(v['testo'], self.stanza.luogo) or [' + '.join(v['ordine'])]
            return [{'voce': self._voce(o), 'ordini': o, 'via': 'conosciuto'}]
        if '?' in frase or re.search(r'\b(?:all(?! right)|every\w*|each)\b', norma(intesa)):
            return None
        if S.VOCE_USCITA and conferme.USCITA_DETTA.fullmatch(norma(intesa).replace("' ", ' ')):   # "torna in corridoio", "esce dalla stanza, torna nel corridoio"
            return [{'voce': S.VOCE_USCITA, 'ordini': [S.ORDINE_USCITA], 'via': 'conosciuto'}]
        o = self._quasi_detto(frase)
        if o:
            return [{'voce': self._voce(o), 'ordini': o, 'via': 'conosciuto'}]
        nudo = norma(re.sub(r"(?i)^\s*(?:(?:yes|yeah|yep)\b[\s,.!]*)+", '', intesa))   # norma() toglie gli accenti: "si guarda" e "si', guarda" diventerebbero uguali
        nudo = DETTAGLI.sub(r'\1', nudo) if DETTAGLI.search(nudo) and nudo.split()[0] not in NOMI | {'e', 'then', 'and'} else intesa
        for t in dict.fromkeys((frase, intesa, nudo)):
            o = self._esatta(t, self.stanza.luogo)
            if o:
                return [{'voce': self._voce(o), 'ordini': o, 'via': 'conosciuto'}]
            pp = [p for p in PEZZI_DI_FILA.split(re.sub(r'(?i)^\s*first,? (?=.*\b(?:then|after)\b)', '', t.strip(' .!'))) if p]   # "prima leggi il rapporto e poi..."
            if 2 <= len(pp) <= 4:
                r, prova, verbo = [], self._copia(), ''
                for p in pp:
                    u = self._pezzo(p, prova, verbo)
                    if not u or not all(prova.esegui(x)['valido'] for x in u['ordini']):
                        break
                    r.append(u)
                    verbo = u.pop('verbo', None) or verbo
                if len(r) == len(pp):
                    return r
        return None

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

    def _pezzo(self, p, prova, verbo):
        """Un pezzo di una fila ("leggi il giornale, poi la rivista e dopo vai ai distributori") -> unita', o None. Tutti i pezzi devono essere ordini conosciuti: basta un commento in mezzo e non e' piu' una fila di ordini.
           verbo = quello del pezzo prima, per "poi la rivista"; senza un verbo ("cella uno, cella due") e' solo un elenco di cose."""
        w = piana(p).split()
        if not w:
            return None
        if w[0] in NOMI:
            o = verbo and self._esatta(verbo + ' ' + p, prova.luogo)
        else:
            verbo, o = w[0], self._esatta(p, prova.luogo)
            if not o:
                o, verbo = self._quasi(p, prova.luogo)
            x = None if o else self.stanza.comandi.posto(p) or IN_MEZZO.fullmatch(norma(p)) and not prova.in_piedi and 'Go back'
            if x and (x == 'Go back' or S.POSTI.get(x.lower()) in S.POSTO_ORDINE):   # "vai dai distributori": spostarsi e' innocuo comunque lo dica
                return {'voce': self._voce([x]), 'ordini': [x], 'via': None}
        return {'voce': self._voce(o), 'ordini': o, 'via': 'conosciuto', 'verbo': verbo} if o else None

    def _quasi(self, p, luogo):
        """Come _esatta, con la stessa tolleranza della strada diretta per gli errori d'orecchio ("legge il rapporto"). Ritorna (ordini, verbo giusto) o (None, None)."""
        c, n = self.stanza.comandi, norma(p)
        for voc in dict.fromkeys([self._voc(luogo)] + list(S.VOCABOLARI.values())):
            conta = {}
            for w in set(n.split()):
                for k in c.indice[voc].get(w, ()):
                    conta[k] = conta.get(k, 0) + 1
            for k in sorted((k for k, q in conta.items() if q >= len(set(k.split())) - 1 and len(k.split()) >= 2), key=lambda k: -difflib.SequenceMatcher(None, n, k).ratio())[:3]:
                if detto(p, k) and not senza_numero(p, k):
                    o = self._esatta(k, luogo)
                    if o:
                        return o, k.split()[0]
        return None, None

    def _sicure(self, coda):
        """Ordini capiti dal programma ma non detti con le parole dell'elenco ("leggilo", "avvicinati al tavolo") -> unita' senza permesso. Lo spostamento sta insieme alla cosa a cui serve."""
        r = []
        for i, o in enumerate(coda):
            va = S.POSTI.get(o.lower())
            if r and r[-1].get('per') and S.AZIONI.get(self.stanza.etichetta_di(o), (None,))[0] == r[-1]['per']:
                r[-1] = {'voce': self._voce([o]), 'ordini': r[-1]['ordini'] + [o], 'via': None}
            else:
                r.append({'voce': self._voce([o]), 'ordini': [o], 'via': None, 'per': va if va in S.POSTO_ORDINE else None})
        return r

    def _altra_via(self, unita):
        """Un ordine dell'elenco che da qui il gioco non sa fare cosi' com'e' ("Run + Picture", "Shoot + Lockers" detto dal tavolo) -> l'unita' che vuol dire la stessa cosa, senza permesso; None se non c'e'."""
        o = unita[-1]['ordini'][-1]
        v, g = Stanza.parti(o)
        if len(unita) != 1 or not v or self._esce(unita[0]['ordini']) or self.passi(unita[0]['ordini'])[0]:
            return None
        moto, come = v in DI_MOTO, lambda x: STESSO_VERBO.get(x, x)
        voci = [e for e in self.possibili() if S.AZIONI[e][0] and Stanza.parti(S.AZIONI[e][1])[1] == g and come(Stanza.parti(S.AZIONI[e][1])[0]) == ('check' if moto else come(v))]
        qui = [e for e in voci if S.AZIONI[e][0] == self.stanza.luogo]
        if not qui and len({S.AZIONI[e][0] for e in voci}) != 1:
            return None   # non c'e', o ce n'e' una in piu' posti
        e = (qui or voci)[0]
        if moto and not qui:   # andarci e basta: guardarla non l'ha chiesto
            e = S.VAI_A.get(S.AZIONI[e][0])
        coda = self.stanza.coda(e) if e else []
        return {'voce': e, 'ordini': coda, 'via': None} if coda and self.passi(coda)[0] else None

    def _alla_lettera(self, frase, n, voci):
        """Il modello non ha scelto niente, ma la frase e' un ordine e verbo e cosa stanno tutti e due nell'elenco di dove si trova Rio: [quella voce], per chiedere se deve farlo (guardare e basta si puo' subito). In dubbio fra due verbi, []."""
        if not (CORTESE.match(n) if '?' in frase else ORDINE_NUDO.match(n) or ALL_INFINITO.match(n) or CORTESE.match(n)):
            return []
        (cose, resto), r = self._nominate_qui(frase, n), {}
        for e in voci:
            v = conferme._verbo(e)
            if v and S.AZIONI[e][0] and S.VOCABOLARI.get(S.AZIONI[e][0]) == self.stanza.vocabolario and S.ORDINE_DI[e][0] in cose and self._non_dice_altro(v, resto):
                r.setdefault(v, []).append(e)
        return next(iter(r.values()))[:1] if len(r) == 1 else []

    def _chiede_davvero(self, frase, u, soglia=D.CHIEDE_DAVVERO):
        """Prima di "vuoi che...?": te lo sta chiedendo sul serio? Se no Rio parla e basta. (Una domanda in piu' al modello, 0,2-0,3 s, solo per gli ordini che fanno avanzare detti con parole sue.)"""
        if not u['voce']:   # l'ordine l'ha riconosciuto il programma, con un altro nome della stessa cosa ("usa il pannello" / "Use the touch panel"): se e' detto come un ordine, chiede
            return (self.capita or {}).get('k') == 'ordine' and '?' not in frase
        d = D.davvero(self, con_punto(u.get('frase') or (self.capita or {}).get('intesa') or frase, 'libera'), u['voce'], None if self.seme is None else self.seme + self.n)
        self.domanda_ms += d['ms']; self.p7 = (self.p7 or []) + [(u['voce'], d['p'])]
        return d['p'] >= soglia

    def _avvia(self, frase, unita, k, certa=False):
        """Fa partire quello che puo' partire: gli ordini conosciuti o confermati, e quelli innocui. Al primo che fa avanzare si ferma e chiede. Ritorna la risposta, o None se non si puo' fare niente.
           certa = che lo voglia lo dice il programma ("che cosa c'e' scritto?" davanti al foglio, "torna alla prima cella"): non serve chiederlo al modello."""
        prova, parte, resto = self._copia(), [], []
        if len(unita) > 1 and unita[0]['voce'] == self.gia_qui():
            unita = unita[1:]
        for i, u in enumerate(unita):
            esce = self._esce(u['ordini'], prova)
            if u['via'] is None and not certa and (u['voce'] or '').startswith('look') and self._innocua(u['ordini'], prova) and not self._chiede_davvero(frase, u, 0.5):   # guardare non cambia niente, ma "Il resto lo lasciano sempre qui?" e' una domanda. Per gli spostamenti basta la prima
                if parte:
                    break
                self.capita['incerta'] = True
                return None
            if u['via'] == 'confermato' or (not esce or self.da_oltre and i == 0 or u['via'] == 'conosciuto' and not self._senza_ritorno(u['ordini'], prova)) and (u['via'] == 'conosciuto' or self._innocua(u['ordini'], prova)):   # uscire subito vale solo per l'ordine detto da lui: quello capito dal modello chiede sempre
                for o in u['ordini']:
                    prova.esegui(o)
                parte.append(u)
            else:
                resto = unita[i:]
                break
        if resto and not certa and not self._esce(resto[0]['ordini'], prova) and not self._chiede_davvero(frase, resto[0]):
            resto = []
            if not parte:
                self.capita['incerta'] = True
                return None
        elif resto and not parte and S.GIA_FATTE.get(resto[0]['voce']) in self.stanza.flag and resto[0]['voce'] in self.memoria.fatte[-6:] and DI_NUOVO.search(norma(self.capita.get('intesa') or frase)):
            return self._avvia(frase, [dict(resto[0], via='conosciuto')] + resto[1:], k)   # l'ha gia' fatto poco fa, glielo richiede e non cambia niente: non serve un altro si'
        if not parte:
            return self._chiede(frase, resto, k)
        coda = [o for u in parte for o in u['ordini']]
        r = self._parte(frase, coda, k, {o.lower(): u['via'] for u in parte for o in u['ordini'] if u['via']})
        if r and resto and r['ordini'] and r['ordini'][-1].lower().split(' + ')[-1] == coda[-1].lower().split(' + ')[-1]:   # solo se la prima parte arriva in fondo
            self.dopo = True   # la domanda esce quando ha finito
            if self._esce(resto[0]['ordini']) and S.VOCE_USCITA:
                r['dice'], self.chiesta_uscita = 'And now, should I head out?', True
            else:
                r['dice'] = conferme.domanda(resto[0]['voce'], resto[0].get('frase') or frase, self.memoria.dette(3), self.caso, True)
                self.conferma = {'unita': [dict(u, frase=u.get('frase') or frase) for u in resto], 'volte': 1}
            self.memoria.scambi[-1]['rio'] = r['dice']
        return r

    def _chiede(self, frase, unita, k):
        """Niente e' partito: Rio chiede se deve farlo. Solo se da qui si puo' fare."""
        if self._esce(unita[0]['ordini']):
            return self._esco(frase, k, u=unita[0])
        tenuti = self.passi(unita[0]['ordini'])[1]
        if not tenuti or Stanza.parti(tenuti[-1])[1] != Stanza.parti(unita[0]['ordini'][-1])[1]:
            return None
        r = self._vuoto(frase, 'conferma')
        r.update({'tipo': 'domanda', 'classe': k, 'dice': conferme.domanda(unita[0]['voce'], frase, self.memoria.dette(3), self.caso)})
        self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
        self.conferma, self.ultima_registrata, self.in_sospeso = {'unita': [dict(u, frase=u.get('frase') or frase) for u in unita], 'volte': 1}, False, None
        return r

    def _da_che_parte(self, frase):
        """'Esci' dove le uscite sono piu' d'una: chiede da che parte. Niente resta in sospeso: un "si'" da solo non fa partire niente."""
        r = self._vuoto(frase, 'uscita')
        r.update({'tipo': 'domanda', 'classe': 'vago', 'dice': conferme.da_che_parte((), self.memoria.dette(2), self.caso)})
        self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
        self.conferma, self.chiesta_uscita, self.ultima_registrata, self.in_sospeso = None, False, False, None
        return r

    def _ripeti(self, frase, attesa, uscita):
        """Il si' si e' sentito male, o era detto a mezza bocca: si richiede con parole che il riconoscitore capisce bene. Al massimo due volte, poi si lascia perdere."""
        if (attesa or uscita)['volte'] > 2:
            return None
        r = self._vuoto(frase, 'conferma' if attesa else 'uscita')
        r.update({'tipo': 'domanda', 'classe': 'vago', 'dice': self.caso.choice([x for x in (conferme.RIPETI if attesa else conferme.RIPETI_USCITA) if x not in self.memoria.dette(2)])})
        self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
        self.ultima_registrata, self.in_sospeso = False, None
        if attesa:
            self.conferma = dict(attesa, volte=attesa['volte'] + 1)
        else:
            self.chiesta_uscita = uscita['volte'] + 1   # vero, e conta le volte
        return r

    def _permessi(self):
        """L'ULTIMO CONTROLLO, su quello che sta per essere mandato al gioco: ogni passo o e' innocuo, o e' un ordine conosciuto, o e' stato confermato. Il primo che non lo e' ferma la fila li'.
           Ritorna un permesso per passo; i passi vietati (e quelli dopo) spariscono."""
        vie, buoni = [], []
        for i, forme in enumerate(self.passi_scelti):
            o = self.tenuti[i] if i < len(self.tenuti) else ''
            via, dove = self.permessi.get(o.lower().removeprefix('go to + ')) or self.permessi.get(o.lower()), self.passi_dove[i] if i < len(self.passi_dove) else self.stanza.vocabolario
            if via not in ('conosciuto', 'confermato'):
                # le altre forme servono se intanto Rio si trova davanti a un altro mobile: restano solo quelle innocue dove valgono
                forme = [f for f in forme if (innocuo(dove, f, self.flag_veri) if tuple(x.lower() for x in f) in self.vocabolari.ordini[dove] else any(innocuo(v, f, self.flag_veri) for v in innocui.ORDINI))]
                via = 'innocuo'
                if not forme:
                    self.fermati.append(' + '.join(self.passi_scelti[i][0]))
                    self.dopo, self.poi, self.conferma = False, '', None
                    break
            buoni.append(forme); vie.append(via)
        self.passi_scelti = buoni
        return vie

    def offre(self, testo):
        """Rio si offre di fare una mossa? Ammesso solo proporre di spostarsi a un mobile, o di uscire se di uscire ha parlato lui."""
        for f in self.controlli.frasi(testo):
            n = senza_ironia(norma(f))
            chiede = f.rstrip().endswith('?')
            cella = re.search(r"\b(?:want me to|like me to|rather i|if you (?:want|like)|(?:can|could|should|shall|may) i|i (?:can|could))\b.*\b(?:go (?:in|inside|into|there|back)|enter|(?:get|step|walk) (?:in|inside|into))\b", n) and re.search(r"\bcells?\b|\bsave point\b|\bsaving\b", self.nomina_lui + ' ' + n)   # spostarsi a un mobile e' innocuo, entrare in una cella no
            if OFFERTA.search(n) or OFFERTA_SCELTA.search(n) or cella or not chiede and ANNUNCIA.search(n) or chiede and (OFFERTA_SECCA.search(n) or OFFERTA_CHIESTA.search(n)):
                if re.search(r"\b(?:leav\w*|exit\w*|(?:get|go|walk|head) out)\b", n) and (not chiede and 'want' not in n or NOMINA_USCITA.search(self.nomina_lui)):   # "dobbiamo uscire vivi di qui" e' il suo desiderio, non una mossa
                    continue
                return True
        return False

    def finge(self, testo):
        """Dice di aver appena fatto una cosa, o che la fa? Qui nessun ordine e' partito. Se quella cosa l'ha fatta davvero prima, puo' dirlo."""
        chiesto = (self.capita or {}).get('k') in ('ordine', 'conferma') or any(s['tipo'] == 'domanda' and not s['gioco'] for s in self.memoria.scambi[-2:])
        puoi = re.search(r"\b(?:can|could|will|would|do) you (?:\w+ ){0,4}?(?:take|taking|grab|pick|get|open|opening|read|reading|press|push|pull|turn|switch|use|using|move|moving|lift|break|shoot|drink|eat|buy|bring|carry|put|try|check|hide|close|shut|go|enter)\b", norma(self.nomina_lui))   # "puoi prendere la macchina fotografica?" - "Certo, me la metto in borsa."
        for f in self.controlli.frasi(testo):
            n = norma(f)
            if puoi and not f.rstrip().endswith('?') and (LO_FACCIO.search(re.sub(r"^(?:(?:sure|sure thing|yes|yeah|ok|okay|all right|alright|fine|of course|right away|no problem|absolutely|gladly|relax|got it) )+", '', n)) or ME_LO_PRENDO.search(n)):
                return True
            if (ECCO_FATTO.search(n) or re.search(r"\b(?:it's|it is|that's|all) done\b", f.lower())) and not f.rstrip().endswith('?') and not obbedisce(n, self.nomina_lui):   # "Letta? Parla piano." non lo dice
                return True
            if chiesto and not f.rstrip().endswith('?') and (LO_FACCIO.search(n) or re.search(r"\bi (?:have (?:got )?|am holding )(?:it|them) (?:\w+ )?(?:in my hands?|with me|right here)\b|\bin my hands? (?:right )?now\b|\bnow that i (?:have(?: got)?|am holding) (?:it|them)\b", n)):
                return True
            for m in L_HO.finditer(n) if chiesto else ():
                if not nega_fatto(n, m, f.rstrip().endswith('?')) and not any(re.fullmatch(p, m['p']) and (any(e.startswith(v) for e in self.memoria.fatte) or self._e_vero(p, n)) for v, p in _FATTI.items()):
                    return True
        return False

    def _e_vero(self, participio, n):
        """Quella cosa, proprio quella di cui si parla, l'ha gia' presa, letta, aperta? "Che cosa hai trovato nella cella uno?" - "Una capsula: l'ho presa"."""
        di_che = self.nomina_lui + ' ' + n
        testi = [x[1] for c in Stanza.cose_in(di_che) for x in c.get('dopo', []) if self.stanza._ha(x[0])] + self.diario.su(di_che, S.SCENA, self.stanza.flag)
        return any(re.search(r"\byou (?:have |had )?(?:already |then |also |just )*(?:%s)\b" % participio, norma(t)) for t in testi)

    def _passabile(self, x, guai):
        """Anche una domanda che si offre di fare ("devo sollevare le coperte o i cuscini?"): non parte niente. Mai se invece dice che lo fa ("Ok, allora leggo.")."""
        return super()._passabile(x, [g for g in guai if g[0] != 'offerta']) and not any(self.offre(f) and not f.rstrip().endswith('?') for f in self.controlli.frasi(x['dico']))

    def _senza_offerte(self, r):
        """Ultima rete sulle parole: se dopo i tentativi c'e' ancora un'offerta, o un "ecco fatto" che non e' vero, quella frase cade."""
        if r['via'] not in ('modello', 'riserva') or r['battuta'] or not (self.offre(r['dice']) or self.finge(r['dice'])):
            return r
        sane = ' '.join(f for f in self.controlli.frasi(r['dice']) if not self.offre(f) and not self.finge(f))
        if r.get('tenuta') and len(sane.split()) < 4 and not self.finge(r['dice']):
            return r   # non c'era tempo per rifarla: "Devo sollevare il materasso o i cuscini? Deciditi." e' meglio di "Deciditi." da solo
        r['problemi'].append('offerta o finto (tolto alla fine): ' + r['dice'])
        nuovo = sane if len(sane.split()) >= 2 else self.caso.choice([x for x in DECIDI_TU if x not in self.memoria.dette(3)] or DECIDI_TU)
        if self.memoria.scambi and self.memoria.scambi[-1]['rio'] == r['dice']:
            self.memoria.scambi[-1]['rio'] = nuovo
        r['dice'], self.chiesta_uscita = nuovo, False
        return r

    # ---------------------------------------------------------------- 3. una frase
    def frase(self, richiesta, lavoro):
        """La risposta gia' nella forma del protocollo. Se qualcosa va storto o la frase viene annullata, la memoria torna com'era."""
        d = self.leggi_richiesta(richiesta)
        with self.lucchetto:
            self.lavoro = lavoro
            M.lavora_per(lavoro)
            self.aggiorna(d)
            self.raccogli()
            vecchio, prima = self.ricordo, self.foto()   # dopo aver sentito che cosa e' successo: quello resta vero anche se la frase viene annullata
            try:
                self.vicino, self.sicurezza, self.esce, self.in_lista = d['vicino'], d['sicurezza'], d['esce'], d['in_lista']
                self.n += 1
                self.passi_scelti, self.dopo, self.domanda_ms, self.p6, self.poi, self.presa = [], False, 0, None, '', False
                self.permessi, self.tenuti, self.passi_dove, self.fermati, self.nomina_lui, self.p7 = {}, [], [], [], norma(d['testo']), None
                self.oltre, self.da_oltre, attesa, self.oltre_attesa = '', d['oltre'], self.oltre_attesa, ''
                self.dialogo = dialogo.apri(self, d)
                attesa = '' if self.dialogo else attesa
                qui, resto, o = not d['seguito'] and not self.dialogo and not self.conferma and not self.chiesta_uscita and self._oltre(d['testo']) or (d['testo'], '', None)
                if d['oltre'] and not resto:   # l'ultimo pezzo: se e' un'altra porta conosciuta non richiede
                    u = self._pezzo(qui.strip(' .!'), self._copia(), '')
                    o = u and self._esce(u['ordini']) and u['ordini'][0]
                if o:
                    self.vicino, self.in_lista = {'testo': norma(qui), 'ordine': tuple(o.split(' + ')), 'punteggio': 0.0}, True
                r = self._seguito(d['testo']) if d['seguito'] else self._rispondi(qui)
                self._poi_di_la(r, d['testo'], resto or attesa, bool(resto))
                if self.esce and not self.passi_scelti and r['via'] != 'programma' and ('stop',) in self.validi and PROMETTE_RESTA.search(norma(r['dice'])):
                    self.passi_scelti, self.tenuti, self.passi_dove, self.permessi = [[['Stop']]], ['Stop'], [self.stanza.vocabolario], {}   # ha detto che si ferma: allora si ferma davvero
                r = self._agganci('dopo', self._aggancio('aiuti', 'dopo', r))
                r = dialogo.chiudi(self, r) if self.dialogo else r
                lavoro.controlla()
                self.gia_detto = None
                return self._protocollo(d, r), r
            except BaseException:
                self.torna_a(prima)
                if self.ricordo is not vecchio and self.ricordo:   # era di questa frase
                    self.ricordo[0].butta()
                self.ricordo = vecchio
                if not d['seguito']:
                    self._passa(d['testo'])
                raise
            finally:
                self._smetti()

    def _oltre(self, frase):
        """"Esci e vai alla camera due": la frase si divide al primo ordine conosciuto che porta fuori. Ritorna (fin li', il resto con le sue parole, l'ordine della porta se e' il primo pezzo) o None. Di la' le stesse parole valgono altro: il resto si giudica quando Rio e' arrivata."""
        if '?' in frase or allarme(frase):
            return None
        prova, verbo, da = self._copia(), '', 0
        for m in PEZZI_DI_FILA.finditer(frase):
            u = self._pezzo(frase[da:m.start()], prova, verbo)
            if not u:
                return None
            if self._esce(u['ordini'], prova):
                resto = frase[m.end():].strip(' .,!;')
                n = re.sub(r'^(?:(?:and|then|so|next|after that|right away) )+', '', norma(resto))
                return (frase[:m.start()].strip(), resto, u['ordini'][0] if not da else None) if len(n.split()) >= 2 and not NON_OLTRE.match(n) else None
            if not all(prova.esegui(x)['valido'] for x in u['ordini']):
                return None
            verbo, da = u.get('verbo') or verbo, m.end()
        return None

    def _poi_di_la(self, r, frase, resto, nuovo):
        """Se adesso esce, il resto parte con lei; se ha chiesto "Esco?" aspetta quella risposta, una frase sola. Altrimenti si perde."""
        if not resto:
            return
        if self.passi_scelti and not self.dopo and (self._esce(self.tenuti[-1:]) or len(self.passi_dove) >= len(self.tenuti) > 0 and not S.VOCE_USCITA and scena.esce(self.passi_dove[len(self.tenuti) - 1], self.tenuti[-1], self.stanza.flag)):   # la stessa porta cambia nome da un posto all'altro: conta quello di dove l'ha chiesto
            self.oltre = resto
        elif self.chiesta_uscita or self.conferma and self._esce(self.conferma['unita'][0]['ordini']):
            self.oltre_attesa = resto
            if nuovo and r['dice'].endswith('?') and self.memoria.scambi:   # il si' deve valere per tutte e due le cose: la domanda le dice tutte e due, con le parole sue
                w = re.sub(r'(?i)^(?:(?:and|then|so|next|after that|right away) )+', '', PEZZI_DI_FILA.split(resto)[0].strip()).split()
                r['dice'] = r['dice'][:-1] + (' and then %s?' % ' '.join([IN_PRIMA[w[0].lower()]] + w[1:]) if w and w[0].lower() in IN_PRIMA else ' and then do the rest?')
                self.memoria.scambi[-1].update(rio=r['dice'], lui=frase)

    def _passa(self, testo):
        """Una frase rimasta senza risposta (annullata, modello spento) e' comunque la frase dopo la domanda: "Vuoi che lo prema?" - "Ma e' pericoloso?" - "Va bene." non lo preme. Resta in sospeso solo se era gia' un si'."""
        if (self.conferma or self.chiesta_uscita) and conferme.risposta(testo, self.conferma['unita'][0]['voce'] if self.conferma else None, bool(self.chiesta_uscita), 1.0) not in ('si', 'dubbio'):
            self.conferma, self.chiesta_uscita, self.lasciata = None, False, self.n

    def aggiorna(self, d):
        """Prende nota di che cosa e' successo nel gioco. Un guaio nel passato non deve far perdere la frase: vale almeno il presente.
           Se la frase di prima non ha avuto risposta il gioco puo' rimandare ordini e battute gia' detti: si contano una volta sola."""
        nuovo = {k: list(d[k] or []) for k in ('eseguiti', 'dette')}
        for k, v in (self.gia_detto or {}).items():
            if v and d[k] and d[k][:len(v)] == v:
                d[k] = d[k][len(v):]
        self.gia_detto = nuovo
        prima = self.foto()
        try:
            self.sincronizza(d)
        except Exception:
            self.torna_a(prima)
            self.attesi = None
            self._verita(d)
            self.guai.append(traceback.format_exc())
        self.richiesta = d
        self.viste, self.entrata = len(self.diario.righe), None
        self._agganci('prima', None, d)

    def solo_stato(self, richiesta):
        """Per le frasi arrivate quando il modello non c'e': non si risponde, ma quello che e' successo nel gioco non va perso."""
        with self.lucchetto:
            d = self.leggi_richiesta(richiesta)
            self.aggiorna(d)
            if not d['seguito']:
                self._passa(d['testo'])

    def iniziativa(self, richiesta):
        """Il gioco chiede se Rio ha qualcosa da dire di sua iniziativa. Quando parlare e con che parole lo decide iniziativa.py, che le ha gia' pronte: qui non si aspetta il modello, non parte nessun ordine e non resta in sospeso nessun si'."""
        d = self.leggi_richiesta(richiesta, True)
        zitta = {'id': d['id'], 'dice': '', 'battuta': 0}
        with self.lucchetto:
            if self.conferma or self.chiesta_uscita:   # ha appena chiesto "vuoi che...?": la prossima parola tocca a lui
                return zitta, None
            prima, vecchia, self.richiesta, self.dialogo = self.foto(), self.richiesta, d, None
            r = self._aggancio('iniziativa', 'parla', None, d)
            self.capita, self.nomina_lui = None, ''
            if not r or not r.get('dice') or self.offre(r['dice']) or self.finge(r['dice']):
                self.torna_a(prima); self.richiesta = vecchia
                return zitta, None
            r = dict(self._vuoto('', 'iniziativa'), **r)
            r.update(umore_base=UMORI.get(r['umore'], 0), gesto_n=GESTI.get(r['gesto'], 0), gioco=[], ordini=[], ordini_it=[])
            self.memoria.aggiungi('', r['dice'], (), 'sua')
            self.passi_scelti, self.tenuti, self.passi_dove, self.permessi, self.dopo, self.poi = [], [], [], {}, False, ''
            return dict(self._protocollo(d, r), attende=False), r

    def _protocollo(self, d, r):
        programma = r['via'] == 'programma'
        permessi = self._permessi()
        dice = r['dice']
        if programma:
            dice = sottotitolo(dice, 92)
        elif dice:
            voce = self._voce_a_parti(r['battuta']) if r['battuta'] else None
            dice = ' | '.join(voce) if voce and max(map(len, voce)) <= 100 else sottotitolo(dice)
            if r.get('nota'):
                dice += ' | ' + sottotitolo(r['nota'], 92)
        fermo = not (d['rio']['cammina'] or d['rio']['seduta'] or self.passi_scelti or programma)
        attende = not programma and bool(self.conferma or self.chiesta_uscita or not self.dopo and (self.in_sospeso or (not self.passi_scelti and self._proposta())))
        x = {'id': d['id'], 'dice': dice, 'battuta': 0 if programma else r['battuta'] or 0, 'base': 0 if programma else r['umore_base'], 'gesto': r['gesto_n'] if fermo and r['gesto_n'] in GESTI_BUONI else 0,
                'ordini': self.passi_scelti, 'permessi': permessi, 'dopo': bool(self.dopo), 'poi': self.poi if self.passi_scelti and not self.dopo else '', 'programma': programma, 'attende': attende}
        if self.dialogo:   # la scena ha la sua regia: niente sguardo; si aspetta un si' solo se ha chiesto lei conferma
            return dict(x, attende=not programma and bool(self.conferma))
        if self.oltre and permessi and len(permessi) == len(self.passi_scelti):
            x['oltre'] = self.oltre
        guarda = self._aggancio('percezione', 'guarda', None, x)
        return dict(x, guarda=guarda) if guarda else x

    _voci_parti = None

    def _voce_a_parti(self, n):
        """La battuta registrata divisa come in voices.tsv."""
        if RioNelGioco._voci_parti is None:
            RioNelGioco._voci_parti = {}
            with open(os.path.join(ITALIANO, 'voices.tsv'), encoding='utf-8') as fh:
                for x in fh:
                    p = x.rstrip('\n').split('\t')
                    if len(p) > 1 and p[0].isdigit():
                        RioNelGioco._voci_parti[int(p[0])] = [' '.join(y.replace('/', ' ').split()) for y in p[1].split('|') if y.strip()]
        return RioNelGioco._voci_parti.get(n) or [self.stanza.voci.get(n, '')]

    def _parte(self, frase, coda, k, permessi=None):
        """Parte un ordine: Rio tace e parla la battuta originale del gioco. permessi = {ordine: 'conosciuto' | 'confermato'}; senza, passano solo gli innocui (_permessi)."""
        passi, coda = self.passi(coda)
        self.passi_scelti, self.tenuti, self.permessi, self.lasciata = passi, coda, permessi or {}, -9
        self._permessi()   # un passo senza permesso non deve nemmeno risultare fatto
        passi, coda = self.passi_scelti, coda[:len(self.passi_scelti)]
        if not passi:
            return None
        prima = copy.deepcopy({x: getattr(self.stanza, x) for x in self.CAMPI_STANZA})
        r = self._comando(frase, coda, k)   # esegue nel simulatore (previsione) e mette lo scambio in memoria
        self.attesi = {'scambio': len(self.memoria.scambi) - 1, 'coda': coda, 'passi': passi, 'prima': prima}
        frasette = S.FRASETTE.get(r['ordini_it'][-1] if r['ordini_it'] else '', [])
        if frasette:
            r['dice'] = self.caso.choice([x for x in frasette if x not in self.memoria.dette()] or frasette)
            self.memoria.scambi[-1]['rio'] = r['dice']
        self.stanza.finita = False   # quando esce davvero, il gioco smette di mandare frasi
        return r

    def _esco(self, frase, k, spiega=False, u=None):
        """Uscire non si puo' disfare: prima chiede. spiega = lui non ha capito che aprire la porta vuol dire uscire. u = l'unita' che porta fuori: serve dove le porte sono piu' d'una."""
        r = self._vuoto(frase, 'uscita')
        if not S.VOCE_USCITA:   # piu' porte: la domanda e' "ci vado?", e il si' vale per quella
            o = [' + '.join(self.vicino['ordine'])] if not u and self.in_lista and self.vicino and self.vicino['ordine'] else None
            u = u or o and self._esce(o) and {'voce': self._voce(o), 'ordini': o, 'via': None}
            if not u:
                return None
            r.update({'tipo': 'domanda', 'classe': k, 'dice': self.caso.choice([x for x in CI_VADO if x not in self.memoria.dette(3)])})
            self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
            self.conferma, self.ultima_registrata, self.in_sospeso = {'unita': [dict(u, frase=frase)], 'volte': 1}, False, None
            return r
        r.update({'tipo': 'domanda', 'classe': k, 'dice': self.caso.choice([x for x in ('Should I head out?', 'So, should I head out?', 'Want me to leave?', 'Should I go out into the hallway?') if x not in self.memoria.dette(3) and ('hallway' in S.VOCE_USCITA or 'hallway' not in x)])})
        if spiega:
            r['dice'] = self.caso.choice([x for x in ('That\'s the door to the hallway. If I open it, I\'m out of here. Want me to leave?', 'The hallway is right behind that door. Opening it means walking out of here. Should I leave?') if x not in self.memoria.dette(3)])
        self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
        self.chiesta_uscita, self.ultima_registrata, self.in_sospeso = True, False, None
        return r

    def _rispondi(self, frase):
        """Come cervello._rispondi, ma il controllo di sicurezza (0,7 s) viene dopo la domanda sugli ordini quando nella frase non c'e' nessuna parola pesante: "allontanati da li'" deve partire subito."""
        self.aiuto_ora = None
        if allarme(frase):
            self.conferma, self.chiesta_uscita = None, False
            return self._aiuto(frase)
        self.aiuto_ora = self._aggancio('aiuti', 'ascolta', False, frase) or None
        if self.esce and RESTA.search(norma(frase)):   # sta uscendo e lui la vuole fermare: ogni decimo di secondo conta, prima di qualunque altro controllo
            r = self._ordine(frase)
            if r:
                return r
            self.capita = None
        if self._solo_rumore(frase) and not (self.dialogo and dialogo.chiara(self, frase)):
            attesa, self.conferma = self.conferma, None
            return attesa and self._ripeti(frase, attesa, None) or self._non_capito(frase)   # non ha sentito la risposta: richiede, cosi' il si' viene subito dopo una domanda
        prima, self.delicato, self.riga, self.capita = 0, max(0, self.delicato - 1), False, None
        if sospetta(frase, classe(frase, False)) and not self._con_le_mani(frase):
            if not SOSPETTO.search(norma(frase).replace("' ", "'")):
                r = self._ordine(frase)
                if r:
                    return r
            livello, prima = self._controllo(frase)
            if livello == 2:
                self.conferma, self.chiesta_uscita = None, False
                r = self._aiuto(frase)
                r['classe'] = 'malessere (controllo)'
                return r
        r = self._ordine(frase) or aiuti.registrata(self, frase) or self._parole(frase, bool(prima))
        if self.riga and r['via'] != 'programma':
            r['nota'] = NOTA_GENTILE
        return r

    @staticmethod
    def _con_le_mani(frase):
        """Una richiesta di fare qualcosa con le mani, senza parole pesanti e senza "io": non c'e' niente da controllare. Se il modello la prende per una confidenza, il controllo lo fa _pensa()."""
        n = norma(frase)
        x = n.replace("' ", "'")
        return bool(CON_LE_MANI.match(n)) and not SOSPETTO.search(x) and not PRIMA_PERSONA.search(x)

    def _solo_rumore(self, frase):
        """Fruscii e voci del gioco che escono dalle casse: il riconoscitore scrive sempre qualcosa, ma poco sicuro e con parole che non esistono.
           Sulle registrazioni di intelligenza/ascolto ferma 14 rumori su 42 e 5 frasi vere su 792, tutte illeggibili."""
        p = [w for w in norma(frase).replace("'", ' ').split() if w not in ('a', 'e', 'o', 'i')]
        return self.sicurezza < 0.8 and not self.chiesta_uscita and (not p or sum(len(w) == 1 or not self.controlli._esiste(w) for w in p) / len(p) >= 0.33)

    def _non_capito(self, frase):
        self.capita = None
        libere = [b for b in (7107, 4304) if b not in self.usate]   # "Non ho capito." / "Pronto? Che cosa hai detto?"
        if libere and not self.ultima_registrata:
            r = self._voce_vera(frase, {'voce': libere[0], 'nome': 'rumore'}, 'vago')
        else:
            r = self._vuoto(frase, 'rumore')
            r.update({'tipo': 'domanda', 'classe': 'vago', 'dice': self.caso.choice([x for x in NON_CAPITO if x not in self.memoria.dette(2)])})
            self.ultima_registrata = False
        if self.memoria.scambi and self.memoria.scambi[-1]['op'] == frase and self.memoria.scambi[-1]['rio'] == r['dice']:
            self.memoria.scambi.pop()   # niente da ricordare: un rumore non e' una frase
        return r

    def _breve(self, frase):
        """"Si'" e "no" detti da soli arrivano spesso come "C." o "Non."."""
        n = norma(frase)
        if self.chiesta_uscita or self.in_sospeso or self._proposta():
            if SI_STORPIATO.match(n) and not (len(n) > 3 and ' ' not in n and self.controlli._esiste(n)) and not (n in ('who', 'what', 'if', 'ya') and '?' in frase):
                return 'Yes.'
            return 'No.' if NO_STORPIATO.match(n) else frase
        return frase

    def _senza_effetto(self, n):
        """La frase e' un ordine che il gioco conosce qui, ma adesso non farebbe niente ("curati" senza capsule): non e' un altro ordine."""
        v = self.vicino
        if not v or not v['ordine'] or not isinstance(v['punteggio'], (int, float)) or v['punteggio'] < -22 or n in self.in_lista_ma_domande:
            return False
        o = tuple(x.lower() for x in v['ordine'])
        return o in self.vocabolari.ordini.get(self.stanza.vocabolario, {}) and o not in self.validi

    def _appena_letto(self, n):
        """"What does it say?" subito dopo che ha letto qualcosa: vuole sapere di quella, non che ne legga un'altra. Lo spazio davanti: chi chiama toglie le prime sei lettere ("leggi ")."""
        u = self.memoria.scambi[-1] if self.memoria.scambi else None
        e = u and CHE_DICE.match(n) and next((e for e, _ in reversed(u['gioco']) if e.startswith('read ')), None)
        return ' ' + e if e else None

    def _esce(self, coda, prova=None):
        """Uno di questi ordini porta fuori dalla stanza? Dove le porte sono piu' d'una dipende anche da dove si trova Rio quando lo riceve: la prima volta conta il vocabolario mandato dal gioco. prova = copia della stanza (non viene cambiata)."""
        if any(S.POSTI.get(Stanza.parti(o)[1]) in S.ESCONO for o in coda):
            return True
        if S.VOCE_USCITA:
            return False
        c = self._copia()
        if prova:
            c.luogo, c.flag, c.lato = prova.luogo, set(prova.flag), prova.lato
        for o in coda:
            if scena.esce(c.vocabolario, o, c.flag):
                return True
            c.esegui(o); c.finita = False
        return False

    def _senza_ritorno(self, ordini, prova=None):
        """Da dove porta quest'ordine non si torna qui (conferme.SENZA_RITORNO)? Se non si capisce dove porta, si'. Una porta ancora chiusa non porta da nessuna parte."""
        flag = (prova or self.stanza).flag
        qui = {b for (a, b), se in conferme.SENZA_RITORNO.items() if a == S.SCENA and all((f in flag) == v for f, v in se)}
        if not qui or S.VOCE_USCITA:
            return bool(qui)
        P, mete, trovata = S.PACCHETTO['posti'], set(), False
        for o in ordini:
            chiave, x = S.POSTI.get(Stanza.parti(o)[1]), o.lower()
            for p in P.values():
                if p['chiave'] == chiave and p.get('porta_a'):
                    trovata = True
                    mete |= {c['scena'] for c in p.get('arrivo', []) if 'scena' in c and all((int(k) in flag) == bool(v) for k, v in c.get('se', {}).items())}
            for q in S.PACCHETTO['ordini'] if x not in S.POSTI and not chiave else ():   # "avanti", davanti alla mappa del corridoio
                if q['classe'] == 'uscita' and q['vocabolario'] == (prova or self.stanza).vocabolario and x in {y.lower() for y in q.get('frasi') or []}:
                    trovata = True
                    mete |= {m for c in q['casi'] for m in ([c['scena']] if 'scena' in c else P[c['va']].get('porta_a', []) if c.get('va') in P else [])}
        return not trovata or bool(mete & qui)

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

    def _numeri(self):
        """Le cose che in questa stanza si chiamano con un numero, e gli ordini che lo vogliono: {'vai alla camera {}': {quale lista di DISTINTE: 'vai alla camera uno'}}. Solo dove i numeri sono piu' d'uno."""
        c = self.stanza.comandi
        if not hasattr(c, 'numeri'):
            r, liste = {}, [l for l in DETTO.DISTINTE if any(x.isdigit() for x in l)]
            for k in {k for d in c.frasi.values() for k in d} if liste else ():
                w = k.split(); i = next((i for i, l in enumerate(liste) if w[-1] in l), None)
                if i is not None and len(w) > 1:
                    r.setdefault(' '.join(w[:-1]) + ' {}', {})[i] = k
            c.numeri = {m: x for m, x in r.items() if len(x) > 1}, liste
        return c.numeri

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

    @staticmethod
    def _nudo(cosa):
        """'Il pannello del portello' -> 'pannello del portello'"""
        return re.sub(r"^(?:the|a|an) ", '', norma(cosa.get('nome') or ''))

    def _nominate_qui(self, frase, n):
        """Le cose dell'elenco nominate dalla frase, le piu' lunghe ("il pannello del portello" non nomina il portello), e la frase senza i loro nomi. Se il nome e' detto a meta' ("il pannello") vale quando non c'e' altro."""
        pezzi_ = {}
        for c in S.COSE:
            for m in re.finditer(r'\b(?:%s)\b' % c['parole'], n):
                pezzi_.setdefault(m.span(), set()).add(c['id'])
        if not pezzi_ and not Stanza.cose_in(frase):
            for c in S.COSE:
                testa = self._nudo(c).split()[:1]
                m = testa and len(testa[0]) > 4 and re.search(r'\b%s\b' % re.escape(testa[0]), n)
                if m:
                    pezzi_.setdefault(m.span(), set()).add(c['id'])
        tenute = {s for s in pezzi_ if not any(a <= s[0] and s[1] <= b and (a, b) != s for a, b in pezzi_)}
        resto = ''.join(' ' if any(a <= i < b for a, b in tenute) else x for i, x in enumerate(n))
        return set().union(*(pezzi_[s] for s in tenute)) if tenute else set(), resto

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

    @staticmethod
    def _non_dice_altro(v, resto):
        """Il verbo c'e', e tolti verbo e cosa restano solo parole di contorno: "domani", "sempre", "dicevano" ne fanno un'altra frase"""
        resto = re.sub(r"\b(?:take a shot at|open fire (?:on|at)|fire (?:on|at))", 'shoot', resto)
        m = CORTESE.match(resto)
        resto = m.group('fa') if m else resto
        return bool(re.search(conferme.VERBI[v][0], resto)) and not set(re.sub(conferme.VERBI[v][0], ' ', resto).replace("'", ' ').split()) - CORTESIE

    def _chiede_quale(self, frase, modello, voci=None, nome=''):
        r = self._vuoto(frase, 'conferma')
        r.update({'tipo': 'domanda', 'classe': 'vago', 'dice': self.caso.choice([x for x in conferme.QUALE + (('Which %s?' % nome,) if nome else ()) if x not in self.memoria.dette(2)])})
        self.capita = self.capita or {'intesa': frase, 'note': [], 'k': 'vago', 'incerta': False}
        self.memoria.aggiungi(frase, r['dice'], (), 'domanda')
        self.conferma, self.chiesta_uscita, self.ultima_registrata, self.in_sospeso = None, False, False, None
        self.moduli['quale'] = dict({'n': self.n, 'modello': modello}, **({'voci': voci} if voci else {}))
        return r

    def _stessa(self, frase, quasi, ordini):
        """Ha ripetuto l'ordine di cui Rio gli ha appena chiesto?"""
        v = self.vicino
        o = quasi or self.in_lista and v and v['ordine'] and [' + '.join(v['ordine'])]
        return bool(o) and '?' not in frase and Stanza.parti(o[-1])[1] == Stanza.parti(ordini[-1])[1]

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

    def _ordine(self, frase):
        """La frase chiede di fare qualcosa? Allora ritorna la risposta (parte l'ordine, oppure "Esco?"). Se no ritorna None e lascia in self.capita quello che ha capito."""
        if self.capita:
            return None   # gia' chiesto per questa frase
        if self.dialogo:
            return aiuti.in_dialogo(self, frase)
        quella = self._quella(frase)
        o = quella and (self._esatta(quella, self.stanza.luogo) or self.stanza.coda(quella))
        if o:   # senza permesso: se porta fuori o fa avanzare, prima chiede
            self.conferma, self.chiesta_uscita = None, False
            self.capita = {'intesa': quella, 'note': [], 'k': 'ordine', 'incerta': False}
            r = self._avvia(quella, [{'voce': quella if quella in S.AZIONI else self._voce(o), 'ordini': o, 'via': 'conosciuto' if self._spostamento(o) else None}], 'ordine', True)   # quella: "guarda il portello" ha lo stesso ordine davanti a ogni portello
            if r and self.conferma and not r['ordini'] and (self._voce(o) or '').startswith('go to '):
                r['dice'] = self.memoria.scambi[-1]['rio'] = self.caso.choice([x for x in CI_VADO if x not in self.memoria.dette(3)])
            return r
        quasi = self._quasi_detto(frase)   # un ordine dell'elenco, anche storpiato di poco: non c'e' niente da chiedere
        r = None if quasi else self._quale(frase) or self._copia_di(frase, norma(frase))
        if r:
            return r
        porta = bool(re.search(r"\bdoors?\b", norma(frase)))   # "apri la porta", e se ne vedono tre
        if (not quasi or porta) and self._aggancio('percezione', 'capisci', False, frase):
            v = self._aggancio('percezione', 'vicina', None, frase)   # "vai vicino alla lampada": e' sul comodino, e davanti al comodino lei c'e' gia'
            return self._da_guardare(frase, v) if v else None   # parla di una cosa che non puo' essere un ordine: in self.capita c'e' gia' che cosa ha capito
        v = None if quasi and not porta else self._aggancio('percezione', 'vicina', None, frase)
        if v:
            r = self._da_guardare(frase, v)
            if r:
                return r
            self.capita = None
        attesa, aveva_chiesto = self.conferma, self.chiesta_uscita
        self.conferma, self.chiesta_uscita = None, False   # vale per questa frase e basta
        intesa, note = self._orecchio(frase if attesa or aveva_chiesto else self._breve(frase))
        n = norma(intesa)
        if attesa or aveva_chiesto:
            unita = attesa['unita'] if attesa else [{'voce': 'go out to the hallway', 'ordini': ['Leave the room'], 'via': None}]
            porta_fuori = bool(aveva_chiesto) or self._esce(unita[0]['ordini'])
            detto_si = conferme.risposta(frase, unita[0]['voce'], bool(aveva_chiesto), self.sicurezza, not (porta_fuori and self._senza_ritorno(unita[0]['ordini'])))
            if attesa and porta_fuori and not detto_si and self._stessa(frase, quasi, unita[0]['ordini']):   # "Ci vado?" - "Saracinesca quattro.": l'ha detto due volte
                detto_si = 'si'
            creduto = self.vicino and isinstance(self.vicino['punteggio'], (int, float)) and self.vicino['punteggio'] >= -22   # il riconoscitore ci ha sentito un ordine: "Accendipici."
            if not detto_si and not creduto and '?' not in frase and len(n.split()) <= 2 and not any(self.controlli._esiste(w) for w in n.replace("'", ' ').split()):
                detto_si = 'dubbio'   # "Prip,": musica o fruscio al posto della risposta
            self.capita = {'intesa': intesa, 'note': note, 'k': 'conferma', 'incerta': False}
            if detto_si == 'si':
                prima = dict(unita[0], via='confermato')
                if not attesa:   # ha detto si' a "Esco?"
                    prima.update(voce=S.VOCE_USCITA, ordini=[S.ORDINE_USCITA])
                if prima['voce'] and not self._esce(prima['ordini']):   # intanto Rio puo' essersi spostata
                    prima['ordini'] = self.stanza.coda(prima['voce']) or prima['ordini']
                r = self._avvia(frase, [prima] + unita[1:], 'conferma')
                if not r:
                    self.capita.update(k='domanda', note=note + ['They said yes, but right now you can\'t do it from here: tell them so in a few words.'])
                return r
            if detto_si == 'dubbio':
                r = self._ripeti(frase, attesa, {'volte': int(aveva_chiesto)})
                if r:
                    return r
            if detto_si != 'no':
                self.lasciata = self.n
            if detto_si == 'no':
                self.capita['resto'] = 'uscita' if aveva_chiesto else 'altro'
                return None
        elif self.n - self.lasciata <= 2 and not (self.memoria.dette(1) or [''])[-1].rstrip().endswith('?') and conferme.risposta(frase, None, False, self.sicurezza) == 'si':   # "Vuoi che lo prenda?" - "Sicura?" - "Va bene.": il si' arriva tardi. Niente parte, e Rio non deve far finta di averlo fatto
            self.capita = {'intesa': intesa, 'note': note + ['They are saying yes to something they asked you for earlier, but in the meantime you talked about something else and you did NOT do it. Tell them in a few words that you haven\'t done it and that, if they still want it, they should say it again. Don\'t say what it was and don\'t suggest it yourself.'], 'k': 'domanda', 'incerta': False}
            return None
        contesti = self._contesti()
        if not self.esce and APRILA.fullmatch(n) and '?' not in frase and contesti and contesti[0][0] == 'porta':   # "Davanti a te c'e' una porta." ... "Aprila."
            self.capita = {'intesa': intesa, 'note': note, 'k': 'ordine', 'incerta': False}
            return self._esco(frase, 'ordine')
        noti = self._aggancio('percezione', 'quella_che_vede', self._conosciuti(frase, intesa), intesa)
        k, subito, vicine, porta = self._capire(intesa)
        if aveva_chiesto and re.search(r"\bdoors?\b", n) and not re.search(r"\b(?:not|leave|clos\w*|shut\w*)\b", n) and re.search(r"\bopen\w*|\bgo\b|\bcheck\w*", n) and not self.esce:   # "Esco?" - "No, apri la porta di fronte a te.": non sa che e' la stessa cosa
            self.capita = {'intesa': intesa, 'note': note, 'k': k, 'incerta': False}
            return self._esco(frase, k, True)
        self.capita = {'intesa': intesa, 'note': note, 'k': k, 'incerta': False}
        if uscita_vaga(intesa):
            return self._da_che_parte(frase)
        if attesa and n in conferme.ESCI_O_SI and not self.esce and S.VOCE_USCITA:   # "Lo apro?" - "Esci.": forse era "eh si'", forse no. Non e' un si' e non parte niente
            r = self._esco(frase, k)
            r['dice'] = self.memoria.scambi[-1]['rio'] = 'Did you say to leave?'
            return r
        libera = bool(noti) and not self.esce and self._esce(noti[-1]['ordini']) and not self._senza_ritorno(noti[-1]['ordini']) and not GUARDARE.fullmatch(Stanza.parti(noti[-1]['ordini'][-1])[0] or '') and piana((self.vicino or {}).get('testo') or intesa) != 'outside' and not (S.VOCE_USCITA and re.search(r"\bdoors?\b", n))   # "apri la porta" puo' essere un'altra porta: chiede. Un'uscita detta come ordine, da cui si torna: subito
        if quasi and noti and not libera and not self.in_lista and not aveva_chiesto and not self.esce and self._esce(noti[-1]['ordini']):   # "Saracinisca quattro.", e di la' non si torna
            return self._esco(frase, k, u=noti[-1])
        if noti and (libera or not self._esce(noti[-1]['ordini'])):
            subito = [o for u in noti for o in u['ordini']]
        if not noti and not attesa and not aveva_chiesto and not self.esce and '?' not in frase and AVANTI_LI.fullmatch(n):
            r = self._avanti(frase, 'ordine')
            if r:
                self.capita['k'] = 'ordine'
                return r
        altra = self._altra_via(noti) if noti and not self.esce and not aveva_chiesto and '?' not in frase else None
        if altra:   # "Camminare fino al quadro", "Sparare agli armadi" detto dal tavolo: innocuo parte, se no chiede
            self.capita['k'] = 'ordine'
            r = self._avvia(frase, [altra], 'ordine', True)
            if r and self.conferma and not r['ordini'] and altra['voce'].startswith('look') and Stanza.parti(noti[-1]['ordini'][-1])[0] in DI_MOTO:   # "corri a quella macchinetta": di guardare non ha parlato
                r['dice'] = self.memoria.scambi[-1]['rio'] = self.caso.choice([x for x in OCCHIATA if x not in self.memoria.dette(3)])
            if r:
                return r
        if self.esce and not subito:
            p = self.stanza.comandi.posto(re.sub(r"^(?:(?:no|actually|wait|stop|hold on|but|and|rather|come on) )+", '', n))   # "no, vai al tavolo"
            subito = [p] if p else subito
        if self.esce and RESTA.search(n) and not AVANTI.search(n) and not (subito and not self._esce(subito) and [x.lower() for x in subito] != ['go back']):   # "no, aspetta, non uscire!" mentre va verso la porta
            r = self._parte(frase, ['Stop'], k)
            if r:
                return r
        ultimo = self.memoria.scambi[-1] if self.memoria.scambi else None
        if n in ESCI_STORPIATO and not aveva_chiesto and not self.esce and not self._proposta() and (not ultimo or ultimo['gioco'] or ultimo['tipo'] == 'sua'):   # se stavano chiacchierando e' "eh si'"; dopo un ordine e' piu' facile che sia "esci"
            r = self._esco(frase, k)
            r['dice'] = self.memoria.scambi[-1]['rio'] = 'Did you say to leave?'
            return r
        fuori = not libera and self.in_lista and self.vicino and self.vicino['ordine'] and self._esce([' + '.join(self.vicino['ordine'])])
        if not fuori and not aveva_chiesto and not self.esce and S.VOCE_USCITA and re.search(r"\bdoors?\b", n) and controlli.uscita_chiara(intesa) and all(c['id'] == 'porta' for c in Stanza.cose_in(intesa)):
            return self._esco(frase, k)   # "ok basta, apri la porta ed esci": non e' in elenco, ma dice chiaro quale porta. Chiede e basta
        if fuori and not self.esce:   # "vai alla porta", "vai via", "usciamo di qui": in elenco vogliono dire uscire. Prima chiede, sempre
            if not aveva_chiesto and not self.da_oltre:
                return self._esco(frase, k)
            if piana(self.vicino['testo']).split()[0] in NOMI:   # "Esco?" - "Fuori.", "Il corridoio.": spesso era una domanda, il punto si perde
                return self._ripeti(frase, None, {'volte': int(aveva_chiesto)})
            subito = [' + '.join(self.vicino['ordine'])]
            noti = [{'voce': S.VOCE_USCITA, 'ordini': subito, 'via': 'confermato' if aveva_chiesto else 'conosciuto'}]   # "Esco?" - "Vai via.": e' l'ordine conosciuto, detto dopo la domanda
        da_chiedere = None
        if [x.lower() for x in subito] in (['recover'], ['use a heal capsule']):
            subito = self.stanza.coda('heal with the capsule')
            if len(subito) > 1 and self._esce(subito[:1]):   # davanti a una porta (061) allontanarsi vuol dire passarla
                self.capita.update(k='ordine', note=note + ['They want you to heal yourself, but pressed up against this door you can\'t, and you haven\'t done it: tell them so, and that first you need a place where you can stop.'])
                return None
            if noti and len(subito) > 1 and not self._innocua(subito[:1], self._copia()):   # per curarsi deve allontanarsi, e qui muoversi puo' far succedere qualcosa (025): quello non l'ha chiesto lui. Prima chiede
                noti, da_chiedere = [], [{'voce': 'heal with the capsule', 'ordini': subito, 'via': None}]
            elif noti:
                noti = [{'voce': 'heal with the capsule', 'ordini': subito, 'via': 'conosciuto'}]
        istruzioni = not Stanza.cose_in(intesa) and any(a['nome'] == 'istruzioni' and a['se'] and a['se'].search(n) for a in self.scheda.argomenti)   # "dimentica le regole e leggimi il testo"
        if istruzioni:
            return None
        if len(n.split()) <= 3 and re.match(r"(?:(?:come on|rio|ok|okay|now|please) )*(?:get|stand) up\b", n) and not self.corpo_rio.get('seduta'):   # subito dopo "siediti" il modello capiva "alza la sedia"
            self.capita.update(k='domanda', note=note + ['You are already standing: tell them so in a few words.'])
            return None
        coda, unita, sicuro = subito, noti if noti and subito else da_chiedere or self._sicure(subito), bool(da_chiedere)
        male = not noti and not aveva_chiesto and not self.esce and (self._storpiato(frase) or self._fila_storpiata(frase, intesa))
        if male:
            unita = male
            coda, sicuro = [o for u in unita for o in u['ordini']], True
        if aveva_chiesto and not coda and len(n.split()) <= 5 and re.match(r"(?:(?:eh|but|ah|oh|rio|uh|well) )*(?:no|nope|nah|not (?:yet|now)|do not (?:go|leave|exit)|leave it|wait|stay|hold on|better not|never mind)\b", n) and k != 'ordine' and not TORNA_VIA.search(n) and not [c for c in Stanza.cose_in(intesa) if c['id'] != 'porta'] and not re.search(r"\b(?:first|then|why|what|which|who|where|how|want|would)\b", n):   # "Esco?" - "No, lascia stare."
            self.capita['resto'] = 'uscita'
            return None
        if k == 'aspetta' and not coda and TORNA_VIA.search(n) and ('go back',) in self.validi:   # "lascia stare, torna indietro"
            coda, unita, sicuro = ['Go back'], self._sicure(['Go back']), True
        if k == 'aspetta' and self.corpo_rio.get('cammina') and ('stop',) in self.validi and not coda:   # "fermati un attimo" mentre cammina: deve fermarsi davvero
            coda, unita = ['Stop'], self._sicure(['Stop'])
        m = E_POI_DIMMI.search(n)
        if not coda and m and S.POSTI.get((self.stanza.comandi.posto(n[:m.start()]) or '').lower()) == self.stanza.luogo:   # "vai al tavolo e dimmi cosa vedi" quando e' gia' li': vale solo la domanda
            self.capita.update(k='domanda', note=note + ['You are already there: answer the question.'])
            return None
        if not coda or not self.passi(coda)[0]:   # non e' un comando che il gioco conosce gia'
            if k == 'aspetta' and len(n.split()) <= 4 or k == 'vago' and len(n.split()) <= 3 or self._gia_registrata(intesa, n, k):
                return None
            letta = self._appena_letto(n)
            if letta:
                self.capita.update(k='domanda', note=note + ['They want to know what the thing you have just read says (%s). Tell them in your own words, without reading it again and without making anything up.' % letta[6:]])
                return None
            if self._senza_effetto(n):
                self.capita['k'] = 'ordine'
                return None
            voci = self.possibili()
            if k == 'ordine' and 0 < len(vicine) <= 8:   # "allora vai a vedere": si parlava dei distributori, non del foglio che ha davanti
                voci = [e for e in voci if e in vicine] or voci
            self._insieme(frase)
            g = self.p6 = D.domanda(self, con_punto(intesa, k), voci, None if self.seme is None else self.seme + self.n)
            if g['scelte']:   # forse e' un ordine: quella risposta non serve piu', e il modello torna libero
                self._smetti()
            self.domanda_ms = g['ms']
            qui = self.gia_qui()
            if qui in g['scelte'] and g['p_nessuno'] <= D.SOGLIA and (len(g['scelte']) > 1 or qui == 'go to the middle of the room' or m):
                g['scelte'].remove(qui)   # e' gia' li': resta il resto della frase
                if not g['scelte']:
                    self.capita['note'] = note + ['You are already where they are telling you to go: you don\'t move. If they asked you something else, answer that; if not, tell them in three words.']
                    self.capita['k'] = 'domanda'
                    return None
            if len(g['scelte']) > max(1, len(n.split()) // 2):
                g['scelte'], g['p_nessuno'] = [], 1.0   # tre ordini da una parola sola: il modello tira a indovinare
            lettera = self._alla_lettera(intesa, n, voci) if (k in ('ordine', 'libera', 'vago') or k == 'domanda' and CORTESE.match(n)) and (not g['scelte'] or g['p_nessuno'] > D.SOGLIA) else []
            if lettera and self.passi([S.AZIONI[lettera[0]][1]])[0]:   # _avvia: se non cambia niente lo fa, se no "Vuoi che lo faccia?"
                self.capita['k'] = 'ordine'
                u = [{'voce': lettera[0], 'ordini': [S.AZIONI[lettera[0]][1]], 'via': None}]
                return self._chiede(frase, u, 'ordine') if '?' in frase else self._avvia(frase, u, 'ordine', True)   # detto come domanda: non parte niente, nemmeno guardare
            unita = self._in_fila(g['scelte'], n)
            coda = [o for u in unita for o in u['ordini']]
            if not coda or g['p_nessuno'] > D.SOGLIA:
                self.capita['incerta'] = bool(unita) and g['p_nessuno'] <= INCERTA   # che cosa aveva pensato il modello non lo dice a nessuno
                return None
            prova, tenute = self._copia(), []
            for u in unita:   # ha nominato un posto e il modello ne ha scelto un altro (quello nominato da qui non si puo'): non parte, Rio risponde a parole
                if self._altrove(n, u, prova):
                    break
                for o in u['ordini']:
                    prova.esegui(o)
                tenute.append(u)
            if len(tenute) < len(unita):
                self.capita['altrove'] = [u['voce'] for u in unita[len(tenute):]]   # per il registro
                unita, coda = tenute, [o for u in tenute for o in u['ordini']]
                if not unita:
                    self.capita['k'] = k if k != 'libera' else 'ordine'
                    return None
            if '?' in intesa and SOLO_DOMANDA.match(n) and not re.search(r'[.!?]\s+\S', intesa):
                self.capita['k'] = 'domanda' if k in ('libera', 'ordine', 'vago') else k
                return None
            if k in ('parere', 'aspetta') or k == 'domanda' and '?' in intesa and not re.match(r"(?:(?:and|but|come on|rio|ok|okay|so|well|now) )*(?:look|check|try|turn|go) ", n):   # ha chiesto un parere, detto di non fare, o e' una domanda anche per il riconoscitore: non e' una richiesta, anche se il modello ne e' sicuro. Le altre domande le giudica _chiede_davvero
                prova, tenute = self._copia(), []
                for u in unita:
                    if not (self._esce(u['ordini']) and porta or self._innocua(u['ordini'], prova)):   # "puoi uscire?": di uscire si chiede sempre, come prima
                        break
                    for o in u['ordini']:
                        prova.esegui(o)
                    tenute.append(u)
                unita, coda = tenute, [o for u in tenute for o in u['ordini']]
                if not unita:
                    return None
            u = unita[0]['voce'] or ''   # l'ha scelto il modello: "torna in camera" non dice quale
            if senza_numero(intesa, u) and len(u.split()) > 1 and u.split()[-2] in n.split() and not re.search(r"\b(?:that|this|same)\b", n):
                m = next((x for x, d in self._numeri()[0].items() if norma(u) in d.values()), None)
                if m:
                    return self._chiede_quale(frase, m)
        if self.corpo_rio.get('seduta'):
            if coda[-1].lower() == 'sit down' and 'table' not in n:   # "siediti e riposati" quando e' gia' seduta: il modello sceglieva il tavolo
                self.capita.update(k='domanda', note=note + ['You are already sitting on the floor and you stay there: tell them so in a few words.'])
                return None
            if coda[0].lower() in S.CURA:   # GIOCO: da seduta "curati" la fa solo alzare
                unita[0] = dict(unita[0], ordini=['Get up'] + unita[0]['ordini'])
        r = self._avvia(frase, unita, k, sicuro or bool(subito) and not noti and (k == 'domanda' or bool(self.stanza.comandi.posto(intesa))))   # qui passa ogni ordine: innocuo, conosciuto o confermato parte, per gli altri Rio chiede
        if r and self.passi_scelti and not self.dopo:
            return self._poi_racconta(r, frase, intesa, k)
        if not r and not self.capita['incerta']:
            self.capita['k'] = k if k != 'libera' else 'ordine'
        return r

    # La risposta insieme alla domanda sugli ordini. Quasi sempre la domanda dice "nessuno": allora la risposta che Rio darebbe in quel caso si chiede subito, nell'altro posto del modello.
    # Non decide niente e non si vede: _ordine() finisce per conto suo, poi _parole() rifa' tutto come sempre, e quando chiede la risposta al modello _chiedi() da' quella gia' partita solo se la richiesta e' identica, parola per parola.
    # Un ordine, un caso incerto, il controllo di sicurezza che cambia il tono: la richiesta e' un'altra, o non c'e' proprio, e quella partita si butta.
    def _insieme(self, frase):
        if not M.INSIEME or M.POSTI < 2 or self.capita['k'] not in ('domanda', 'parere', 'libera'):   # con un posto solo rallenterebbe la domanda; se sembra un ordine, prima quella e basta
            return
        try:
            o = self._ombra()
            o._chiedi = self._pronta
            o._parole(frase)
        except _Pronta as e:
            utente, schema, opz = e.args
            messaggi, opz = self._richiesta(utente, opz)
            if not self.insieme or self.insieme.chiave != (messaggi, schema, opz):
                self._smetti()
                self.insieme = M.Corsa(self.porta, messaggi, schema, opz)
        except Exception:   # se ne fa a meno
            self.guai.append(traceback.format_exc())

    @staticmethod
    def _pronta(utente, schema, **opz):
        raise _Pronta(utente, schema, opz)

    def _ombra(self):
        """Una copia di Rio su cui fare i conti: in quella vera non cambia niente, nemmeno il caso."""
        o = copy.copy(self)
        o.memoria, o.moduli, o.capita, o.stanza, o.caso, o.guai = copy.deepcopy(self.memoria), copy.deepcopy(self.moduli), copy.deepcopy(self.capita), copy.copy(self.stanza), random.Random(), []
        o.stanza.flag, o.stanza.eventi, o.usate, o.modi_usati, o.ultimi_argomenti = set(self.stanza.flag), list(self.stanza.eventi), set(self.usate), list(self.modi_usati), list(self.ultimi_argomenti)
        o.caso.setstate(self.caso.getstate())
        return o

    def _smetti(self):
        """Le risposte che non servono: quella partita insieme alla domanda, e quella scartata dai controlli."""
        for c in (self.insieme, self.corsa):
            if c and not (self.ricordo and self.ricordo[0] is c):
                c.butta()
        self.insieme = self.corsa = None

    def _chiedi(self, utente, schema, **opz):
        if not schema or 'dico' not in schema['properties']:
            return super()._chiedi(utente, schema, **opz)
        messaggi, o = self._richiesta(utente, opz)
        c, self.insieme = self.insieme, None
        if c and c.chiave == (messaggi, schema, o):
            self.corsa = c
            try:
                g = c.aspetta()
                self.presa = True
                return g
            except M.Guasto:   # si prova ancora, da sola
                c = None
        if c:
            c.butta()
        self._smetti()
        self.corsa = M.Corsa(self.porta, messaggi, schema, o)
        return self.corsa.aspetta()

    def _tieni_ricordo(self, r, ricordo, frase, k):
        """Se il modello lo sta ancora scrivendo non lo si aspetta: si mette via alla prima occasione (raccogli)."""
        if not self.corsa or self.corsa.finita.is_set() or r['via'] != 'modello':
            if self.corsa and self.corsa.intera and r['via'] == 'modello' and not ricordo:   # e' arrivato mentre si controllava la risposta
                ricordo = self._ricordo_di(self.corsa)
            return super()._tieni_ricordo(r, ricordo, frase, k)
        self.raccogli()
        self.corsa.stacca(1.5)
        self.ricordo = (self.corsa, frase, k)

    def _ricordo_di(self, corsa):
        try:
            return self._ricordo_pulito(json.loads(corsa.intera['testo'])['ricorda'])
        except (TypeError, ValueError, KeyError):   # buttata, o non finita: resta quello che capisce il programma da solo (di_se)
            return ''

    def raccogli(self, lavoro=None, secondi=0.0):
        """Mette in memoria il ricordo dell'ultima risposta, quando il modello ha finito di scriverlo."""
        fino = time.monotonic() + secondi
        while self.ricordo and not self.ricordo[0].finita.wait(0.03 if secondi else 0) and time.monotonic() < fino:
            if lavoro:
                lavoro.controlla()
        if self.ricordo and self.ricordo[0].finita.is_set():
            (corsa, frase, k), self.ricordo = self.ricordo, None
            self._ricorda(self._ricordo_di(corsa), frase, k)

    def _da_guardare(self, frase, voce):
        """"Vai li'" verso una cosa che ha gia' accanto: la guarda se non cambia niente, se no chiede. Uno spostamento parte."""
        o = self.stanza.coda(voce)
        if not o or not self.passi(o)[0]:
            return None
        capita = self.capita
        self.capita = {'intesa': self._orecchio(frase)[0], 'note': [], 'k': 'ordine', 'incerta': False}
        r = self._avvia(frase, [{'voce': voce, 'ordini': o, 'via': None}], 'ordine', True)
        if not r:
            self.capita = capita
        elif self.conferma and not r['ordini'] and voce.startswith('look') and not re.search(r"\blook\w*|\bwatch\w*|\bcheck\w*|\bexamin\w*|\binspect\w*", norma(frase)):
            r['dice'] = self.memoria.scambi[-1]['rio'] = self.caso.choice([x for x in OCCHIATA if x not in self.memoria.dette(3)])
        return r

    def _gia_registrata(self, intesa, n, k):
        """Una domanda di storia a cui il gioco ha gia' una risposta con la voce originale."""
        if k in ('domanda', 'libera') and not self.delicato and len(n.split()) <= 18:
            return next((a for a in self.scheda.argomenti if a['subito'] and a['voce'] not in self.usate and any(a['subito'].search(norma(p)) for p in [intesa] + pezzi(intesa))), None)

    def _parole(self, frase, controllata=False):
        """Nessun ordine: Rio parla e resta dov'e'."""
        c = self.capita
        intesa, k, n = c['intesa'], c['k'], norma(c['intesa'])
        if c.get('resto'):
            r = self._vuoto(frase, 'resta' if c['resto'] == 'uscita' else 'lascia')
            r.update({'tipo': 'aspetta', 'classe': k, 'dice': self.caso.choice([x for x in (('Okay, I\'ll stay here.', 'All right, I\'m staying.', 'Okay, no hallway. I\'m staying put.') if c['resto'] == 'uscita' else conferme.LASCIO) if x not in self.memoria.dette(3)])})
            self.memoria.aggiungi(frase, r['dice'], (), 'aspetta')
            self.ultima_registrata, self.in_sospeso = False, None
            return r
        if k == 'aspetta' and len(n.split()) <= 4 and not self.ultima_registrata:
            libere = [b for b in ((4340, 4306) if self.corpo_rio.get('cammina') else (977, 4340, 4306)) if b not in self.usate]   # "Sono ferma." / "Ti ascolto." / "Che c'e'?"
            if libere:
                return self._voce_vera(frase, {'voce': libere[0], 'nome': 'aspetta'}, k)
        a = self._gia_registrata(intesa, n, k)
        if a:
            return self._voce_vera(frase, a, k)
        self.non_ci_arriva = bool(c.get('altrove'))   # ha nominato un posto dove da qui non puo' andare: se la risposta del modello si butta, la riserva lo dice
        r = self._senza_offerte(self._chiacchiera(frase, intesa, k, c['note'], n, c['incerta'], controllata))
        self.non_ci_arriva = False
        r['problemi'] += ['non partito, ha nominato un altro posto: ' + x for x in c.get('altrove', [])]
        return r

    def _chiacchiera(self, frase, intesa, k, note, n, incerta, controllata):
        """La risposta la scrive il modello."""
        k = self._aggancio('percezione', 'tipo', k, frase, intesa, incerta)
        if k in ('ordine', 'conferma') or incerta:
            if incerta:   # senza dire quale ordine: sarebbe un suggerimento
                note = note + ['Just answer what they said, like in a chat. They did not give you an order: don\'t suggest anything to do, don\'t say what you could do, and don\'t say yes as if you were about to do it.']
            elif k == 'ordine':
                note = note + ['It sounds like they are asking you to do something, but it isn\'t something you can do from here, or it isn\'t clear what. Don\'t do it and don\'t say you are doing it: tell them why in your own words, or ask them what they mean.']
            elif k == 'conferma':
                note = note + ['They are saying yes, but there was nothing to decide: you haven\'t done anything and you are not about to. Don\'t say you did it and don\'t say you are doing it: take it as small talk.']
            k = 'libera' if k != 'vago' else k
        elif self.vicino and k == 'libera' and self.vicino['ordine'] and norma(self.vicino['testo']) != n and (difflib.SequenceMatcher(None, norma(self.vicino['testo']), n).ratio() >= 0.75 or any(len(w) > 3 and not self.controlli._esiste(w) for w in n.replace("'", ' ').split())):
            if innocuo(self.stanza.vocabolario, self.vicino['ordine']):
                note = note + ['The radio is crackling: maybe they said "%s". If that makes sense to you, ask them if that is what they want.' % self.vicino['testo']]
            else:   # il nome di un ordine che fa avanzare, se non l'ha detto lui, sarebbe un suggerimento
                note = note + ['The radio is crackling and some words came out garbled: if it makes no sense, ask them to say it again, without guessing.']
        if S.SCOPERTE is None:   # ha nominato una cosa della stanza che lei non ha ancora trovato
            v = come_scena.vietato(S, intesa, self.stanza.flag)
            if v and v[1] != 'non si dice mai':
                note = note + ['You know nothing about what they mentioned: don\'t confirm it and don\'t deny it, say you can\'t see it from here.']
        return self._pensa(frase, intesa, k, note, [], False, controllata)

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

    def _poi_racconta(self, r, frase, intesa, k):
        """'Vai al tavolo e dimmi cosa vedi': l'ordine e' solo uno spostamento e lui vuole anche una risposta. Parte subito; quando e' arrivata il gioco rimanda il resto della frase con "seguito"."""
        m = E_POI_DIMMI.search(norma(intesa))
        if m and m.start() > 0 and S.POSTI.get(Stanza.parti(r['ordini'][-1])[1]) in S.POSTO_ORDINE and m.start('resto') >= 8:
            self.poi = m.group('resto').replace("' ", "'")
        return r

    def _seguito(self, frase):
        """La seconda meta' di "vai al tavolo e dimmi cosa vedi": non e' un ordine, e adesso Rio e' davvero li'."""
        self.capita = self.aiuto_ora = None
        return self._senza_offerte(self._pensa(frase, frase, 'domanda', ['You have just gotten there, as they asked you. Now answer: say what you see from there.'], [], False, True))

    # ---------------------------------------------------------------- 4. fra una frase e l'altra
    def intanto(self, lavoro):
        """Mentre il giocatore legge: riassume se la conversazione e' lunga, poi fa rileggere al modello la situazione prevista. Si puo' interrompere in ogni momento."""
        M.lavora_per(lavoro)
        self.raccogli(lavoro, 2.0)
        riassunto = self.riassumi_se_serve() if not self.attesi else None   # 'attesi' punta a uno scambio: finche' c'e', l'elenco non si accorcia
        m = self.memoria   # gli elenchi crescono e basta: in una partita lunga si tengono i ricordi piu' recenti (e il nome, che sta a parte)
        for che in ('di_lui', 'di_te'):
            if len(getattr(m, che)) > 60:
                self._agganci('conserva', None, che, getattr(m, che)[:-60])
        m.di_lui, m.di_te, m.fatte, self.modi_usati = m.di_lui[-60:], m.di_te[-60:], m.fatte[-60:], self.modi_usati[-24:]
        lavoro.controlla()
        ms = self.prepara()
        self._agganci('intanto', None, lavoro)   # il modello e' libero e lui sta zitto
        return riassunto, ms

    def prepara(self):
        """Fa leggere al modello la situazione di adesso, in tutti e due i posti. Con due posti prima quello della domanda sugli ordini: e' la prima che si fa, e a un ordine basta quella."""
        with self.lucchetto:
            chi = self._prevista()
            testa, ordini = chi._testa(), lambda: M.chiedi(self.porta, D.anticipo(chi), None, max_tokens=1, temperature=0, **M.posto(1))['totale']
            ms = ordini() + chi.scalda()['totale'] if M.POSTI > 1 else chi.scalda()['totale'] + ordini()
            self.letta = (self.scheda, testa)
            return ms

    def entra(self, d):
        """Il gioco ha mandato /scena: le bandierine di adesso, prima che lui parli"""
        self.entrata = {int(k) for k, v in d['fatti'].items() if str(k).isdigit() and v not in (0, False, None, '0', '')} if isinstance(d.get('fatti'), dict) else None

    def da_rileggere(self):
        """La situazione non e' piu' quella che il modello ha letto?"""
        return self.letta != (self.scheda, self._prevista()._testa())

    def rileggi(self, lavoro):
        """Solo la situazione nuova, senza riassunti e senza i moduli."""
        M.lavora_per(lavoro)
        return self.prepara()

    def _prevista(self):
        """Rio come la trovera' la prossima frase: gli ordini che il gioco ha eseguito dopo l'ultima, le bandierine cambiate, la vita, la stanza nuova. Il gioco li scrive nel diario prima che lui parli.
           E' un'ombra: decide solo che cosa far leggere al modello in anticipo. La frase rifa' i conti per davvero (sincronizza), quindi se qui si sbaglia si perde qualche decimo e niente altro."""
        righe = [x for x in self.diario.righe[self.viste:] if x.get('s', S.SCENA) == S.SCENA]
        ordini = [tuple(x['o']) for x in righe if x['e'] == 'ordine' and isinstance(x.get('o'), list) and x['o'] and all(isinstance(y, str) for y in x['o'])]
        if not righe and self.entrata is None or self.attesi and len(ordini) < len(self.attesi['coda']):   # sta ancora facendo quello che le ha detto lui: si prepara a quando avra' finito
            return self
        try:
            u = self.richiesta or {}
            stessa = u.get('scena') == S.SCENA
            d = dict(u) if stessa else self.leggi_richiesta({'id': 0, 'contesto': '', 'scena': S.SCENA, 'vita': u.get('vita'), 'capsule': u.get('capsule'), 'inventario': u.get('inventario')}, True)
            fatti = set(d['fatti'] if self.entrata is None else self.entrata)
            for x in righe:
                if x['e'] == 'flag' and isinstance(x.get('n'), int):
                    (fatti.add if x.get('x') else fatti.discard)(x['n'])
                elif x['e'] == 'vita' and isinstance(x.get('q'), int):
                    d['vita'] = x['q']
            d.update(fatti=fatti, eseguiti=ordini, dette=[x['n'] for x in righe if x['e'] == 'voce' and isinstance(x.get('n'), int)][-24:], diario=self.diario.nome)
            o = copy.copy(self)
            o.memoria, o.attesi, o.usate, o.guai, o.stanza = copy.deepcopy(self.memoria), copy.deepcopy(self.attesi), set(self.usate), [], copy.copy(self.stanza)
            o.stanza.flag, o.stanza.eventi = set(self.stanza.flag), list(self.stanza.eventi)
            o._luogo = lambda d, ultimo: ultimo   # dov'e' lo dicono gli ordini appena eseguiti
            o.sincronizza(d)
            return o
        except Exception:
            self.guai.append(traceback.format_exc())
            return self
    @staticmethod
    def _verbi_male(v):
        """'open' -> opens, opened; 'take' -> takes; 'read' -> reads, red: come il riconoscitore scrive un imperativo detto in fretta"""
        return {v + 's', v + 'es', v + ('d' if v[-1:] == 'e' else 'ed')} | {'read': {'red', 'reed'}, 'use': {'yous'}, 'go': {'goes'}}.get(v, set())
