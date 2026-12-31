# GENERATO da strumenti/lingua.py: si cambia cervello/controlli.py o lingue/en/
# Controlli fatti dal programma, non dal modello (versione 3):
#   1. che tipo di frase ha detto il giocatore (domanda, ordine, "aspetta", frase vaga, malessere vero)  -> classe(), allarme()
#   2. un ordine senza il nome della cosa ('prendilo') a che cosa si riferisce; uscire e' chiaro?       -> a_portata(), uscita_chiara()
#   3. la risposta di Rio si puo' mostrare?                                                            -> Controlli.problemi()
#   4. piccole correzioni di lingua e di stile                                                         -> Controlli.pulisci(), lima()
# La lista nera dei codici viene letta da ../stanza_013/rompicapi.md SOLO qui: non entra mai nelle istruzioni del modello.
import difflib, functools, os, re, unicodedata
import come_scena
from scena import S
from coerenza import Aperti, BASE, Coerenza, leggi_fatti, pulito, tappa_n

# ================== I NUMERI DI TELEFONO DEL MESSAGGIO DI AIUTO: stanno solo qui. DA VERIFICARE prima di far giocare qualcuno. ==================
NUMERI_DI_AIUTO = "In an emergency, call your local emergency number: 911 in the US and Canada, 999 in the UK, 112 in Europe. In the US and Canada you can call or text 988 at any hour; in the UK and Ireland, Samaritans is on 116 123."

from stanza_sim import Stanza, leggi_voci, norma, senza_accenti

from percorsi import QUI, INT
from coerenza import leggi_fatti as _leggi
from detto import contrazioni
_FARE = ("go|walk|run|head|move|come|get|return|check|look|read|open|take|grab|pick|exit|leave|enter|push|press|hit|buy|drink|sit|shoot|fire|search|inspect|examine|browse|flip|turn|use|switch|save|hide|collect|approach|step|climb|close|shut|lift|raise|pull|"
        "break|smash|kick|touch|put|give|hand|throw|bring|fetch|investigate|explore|peek|glance|start|activate|unlock|crawl|jump|have (?:a|another) (?:\\w+ )?look")
_ANDO = ("(?:going|walking|running|heading|moving|coming|getting|returning|checking|looking|reading|opening|taking|grabbing|picking|exiting|leaving|entering|pushing|pressing|hitting|buying|drinking|sitting|shooting|firing|searching|inspecting|examining|browsing|"
         "flipping|turning|using|switching|saving|hiding|collecting|approaching|climbing|closing|lifting|raising|pulling|breaking|smashing|kicking|touching|putting|giving|throwing|bringing|investigating|exploring|starting|activating|unlocking|having a look)")
_NON_ORDINE = (r"(?!(?:take (?:care|your time|it easy|a (?:\w+ )?(?:breath|guess|break|nap)|heart|me\b|my word)|get (?:some (?:rest|sleep)|well|over it|lost|real|used to|me\b|us\b|married|drunk|scared|hungry|bored|the (?:idea|picture|joke|point))|"
               r"(?:give|hand|throw) (?:me|us) (?:a |an |some |any |another )?(?:\w+ )?(?:hint|hand|clue|tip|tips|advice|help|sec|second|minute|moment|break|idea)|give up|go (?:crazy|insane|nuts|mad|figure|on\b(?! the)|for it|home|out with|ahead\b(?! and)|to (?:sleep|bed|hell))|"
               r"come (?:on\b|up with|with me|from|true)|look (?:out|like|good|great|nice|tired|scared|pretty|beautiful|forward|up to|who)|run (?:out of|away)|turn (?:out|into|\d+|(?:twenty|thirty|forty|fifty)\w*)|break (?:down|up|a leg)|use (?:to|your (?:head|brain|imagination)|a (?:coffee|drink|break|hug|friend|shower))|"
               r"leave (?:me|us|it|that|him|her|them)\b(?! room)|read (?:my|minds|(?:japanese|german|english|music|people)$|me\b(?! (?:the|that|this|what|it)))|start (?:over|talking|with|from)|save (?:your|me|us|yourself|the (?:day|world))|hit (?:on|me)|drink to|kick (?:back|ass)|shoot (?:me|for)|touch me|bring (?:back|me back)|"
               r"move on\b|head over heels|check (?:in|out)$)\b)")
_TESTE = r"(?:(?:rio|hey|hi|hello|ok|okay|so|listen|well|but|and|then|please|now|right|all right|alright|good|great|nice|perfect|fine|yes|yeah|yep|sure|no|nah|wait|oh|ah|uh|um|uhm|hmm|er|come on|go ahead and|just|actually|first|next|also|anyway|again|sorry|excuse me|thanks|thank you|i said|cool|quick|(?!only|family|early|daily|italy|ally|really|likely)[a-z]+ly)[ ,]+)*"
_AZ = _NON_ORDINE + r"(?:" + _FARE + r")\b"
_EVVIA = r"(?:(?!not\b|never\b)(?:please|just|maybe|kindly|possibly|also|at least|now|first|then|really|still|perhaps|try to|try and|go and|go|come and|go ahead and|[a-z]+ly|to) )*"
_CONTORNO = re.compile(r"(?:rio|please|now|then|just|go|ahead|do|it|that|so|and|you|can|may|if|want|thanks|thank|for|me|quickly|carefully|yes|yeah|yep|yup|sure|ok|okay|all|right|alright|by|means|let|us|fine|thing|good|great|idea|sounds|why|not|of|course|absolutely|definitely|certainly|perfect|exactly|pleasure|with|operator|well|oh|on|the|one|both)")   # dopo un si' solo parole che lo ripetono: "yes, I like it", "ok but why", "do it yourself" non dicono di fare
_FATTO = r"(?:checked|looked|read|opened|taken|took|found|seen|saw|tried|lost|pushed|pressed|shot|touched|turned|searched|used|gone|went|been|picked|grabbed|got|moved|broken|locked|entered|left|finished|done)"
_ANDATO = r"(?:goes|went|walks|walked|ran|heads|headed|moves|moved|gets|got|gotten|came|comes|checks|checked|looks|looked|reads|read|opens|opened|takes|took|taken|grabs|grabbed|picks|picked|exits|exited|leaves|left|enters|entered|pushes|pushed|presses|pressed|hits|bought|buys|drank|drinks|sat|shoots|shot|fired|searched|searches|used|uses|saved|saves|hid|hides|closed|closes|broke|broken|gave|found|put|turned|turns|unlocked|unlocks|started)"
RACCONTO = re.compile('^' + _TESTE + r"(?:(?:yesterday|today|tonight|earlier|once|last (?:night|week|year)|one (?:time|day|night)|when|while|after|before|because|if|as|since|until|maybe|that|this|only|still|never|always|not) )*(?:i|we|he|she|they|you|it|someone|somebody|everyone|everybody|nobody|people|gino|naomi|my \w+|the \w+|to|never|always|not) (?!(?:want|need|would like|am asking|ask|beg|order) you to)|^" + _TESTE + r"(?!do\b|let\b|just\b)(?:\w+ ){1,3}?" + _ANDATO + r"\b")
_PASSATO = re.compile(r"\b(?:i|we|he|she|they|you|gino|naomi|someone|my \w+|the \w+) (?:\w+ )?(?:\w+ed|went|sat|got|took|came|had|did|was|were|ran|left|found|saw|told|said|gave|read|used to)\b")
_VADO = r"(?:go|head|walk|run|check|look|read|open|take|grab|have a|get|unlock|press|push|search|pick|turn|use|move|step|inspect|examine|do it|do that|try (?:it|that|the|opening|reading))\b(?! (?:crazy|insane|nuts|mad|like|forward|(?:it |that )?as\b|your word|my chances|that personally|it personally|anything|whatever|out of|you|used|it right|her|him|over (?:it|this)|(?:\w+ )?(?:rest|sleep|drink|vacation|shower|bath|coffee)|home|first|on\b(?! (?:the|over|in|to))))"
_VERSI = frozenset('haha hahaha ahaha hehe hehehe woohoo donut donuts shuriken ohayo railgun mech jetlag hangry bestie venteon bonvontillon tion takayama yatsumida oof umm ummm uhm erm aww eww ew ugh argh pfft psst tsk hmmm mhm mmhm yay yikes jeez sheesh whew eek brr heck nope yup yeah nah okay gotta gonna wanna gimme lemme gotcha dunno kinda sorta lotta outta whatcha betcha cmon yall maam email emails internet online selfie selfies app apps nunchucks yakisoba soba sushi ramen udon sake kimono onigiri wasabi karaoke tatami konnichiwa arigato takoyaki okonomiyaki bento miso tempura matcha danke guten wifi laptop smartphone website spacewalk spacesuit nightlight airlock naomi gino rio jsl'.split())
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
FATTI = os.path.join(QUI, 'scheda', 'fatti_mondo.jsonl')   # quello con gli id dei momenti; finche' non c'e', quello di sempre
FATTI = FATTI if os.path.exists(FATTI) else os.path.join(INT, 'conoscenza', 'fatti.jsonl')
DI_RIO = os.path.join(QUI, 'scheda', 'fatti_di_rio.jsonl')   # tutto quello che il gioco dice di lei, con la tappa (scheda_rio)
DIVIETI = os.path.join(QUI, 'scheda', 'ANTICIPAZIONI_divieti.jsonl')   # da quando a quando vale ogni divieto della storia (il futuro, il mostro, Naomi, la pistola...): prima erano scritti qui, fissi per la prima stanza
ROMPICAPI = os.path.join(INT, 'stanza_013', 'rompicapi.md')

# ================================================================== 1. la frase del giocatore
FARE = _FARE
IMPERATIVI = _NON_ORDINE + (r"(?:(?:go|walk|run|head|move|step|crawl|climb|jump|return|check|open|take|grab|pick|exit|enter|push|press|hit|buy|drink|sit|shoot|fire|search|inspect|examine|browse|flip|turn|use|switch|save|hide|collect|approach|close|shut|lift|raise|pull|break|smash|kick|touch|put|throw|bring|fetch|"
              r"investigate|explore|peek|glance|activate|unlock|get|read|start|leave|hop|pop|swing|scoot|slide|stick|blow|bend|crouch|squat|kneel|duck|reach|knock|force|pry|rip|tear|peel|aim|plug|flush|wash|wipe|clean)|come (?:here|back|over|closer|to|in|out|this|away|off)|let me hear (?:a|some|the|that|what is)|(?:have|take) (?:a|another) (?:\w+ )?look|look (?:at|around|in|inside|into|under|underneath|beneath|behind|through|for|over|on|closer|closely|again|there|here|to the|near|it over)|look$|let us (?!not\b|say\b|hope\b|face\b|see\b|talk\b|be\b|assume\b|pretend\b|imagine\b)\w+|"
              r"show me|hand me|give me|hurry(?: up)?|stand up|heal|reload|retry|recheck|reread|try (?:to )?" + _NON_ORDINE + "(?:" + FARE + "|" + _ANDO + "|it|again|the|that|this))")
INTERROGATIVE = r"(?:what|who|whom|whose|when|where|why|how|which|is|are|am|was|were|does|did|has|had|do (?=you|we|i|they|not you|people|the|those|these|any)|have (?=you|we|i|they|the)|can|could|would|will|should|shall|may|might|you|anything|anyone|anybody|any|ever|nothing|in your opinion)"
TESTE = _TESTE
RE_DOMANDA = re.compile('^' + TESTE + INTERROGATIVE + r"(?=\W|$)")
RE_DIMMI = re.compile('^' + TESTE + r"(?:tell (?:me|us)|describe|explain|talk(?: to me| about)?|list|name (?:one|a|some|three|two)|say|sing|speak|let me know|remind me|give me (?:an|some) idea|i (?:would like|want|wanted|need) to (?:know|hear)|i (?:wonder|was wondering|am curious)|help me understand|(?:can|could|would|will) you (?:please |just )?(?:tell|describe|explain|talk|say|sing|remind|list|speak))(?=\W|$)")
RE_IMPERATIVO = re.compile('^' + TESTE + r"(?:" + IMPERATIVI + r")(?=\W|$)")
RE_CORTESE = re.compile(r"\b(?:can|could|would|will|might) you " + _EVVIA + _AZ + r"|\b(?:would|do) you mind (?:\w+ )?" + _ANDO + r"\b|\bmind " + _ANDO + r"\b|\b(?:i|we) (?:want|need|would like|would love|would prefer|am asking|am begging|am telling|ask|beg|order) you to " + _EVVIA + _AZ
                        + r"|\byou (?:should|must|need to|have to|had better|would better|better|ought to|had best|have got to|could|might want to|may want to|are going to have to|will have to) " + _EVVIA + _AZ + r"|(?<!did )\byou (?:want|care) to " + _EVVIA + _AZ + r"|\bwould you like to " + _EVVIA + _AZ + '|^' + TESTE + r"(?:want|care) to " + _AZ
                        + r"|\bwhy (?:do not (?:you|we)|not) " + _EVVIA + _AZ + r"|\b(?:how|what) about (?:you )?(?:\w+ )?" + _ANDO + r"\b|\bfeel like " + _ANDO + r"\b|\bup for " + _ANDO + r"\b|\b(?:it is |now is the )?time to " + _AZ + r"|\b(?:make sure|be sure|remember|do not forget) (?:to|you) " + _EVVIA + _AZ
                        + r"|\bwhat if you (?:tried|went|looked|checked|opened|read|took|gave|moved|turned|used)\b|\b(?:it would be|it is|it might be) (?:better|best) (?:if you|to) " + _AZ + r"|\bwhat do you say (?:we|you) " + _AZ)
RE_MI = re.compile('^' + TESTE + r"(?:go ahead and|you go|you try) " + _AZ)
RE_SI = re.compile(r"^(?:(?:rio|ok|okay|well|oh|ah|uh|um|but|and|so|hey|if you (?:want|like|insist))[ ,]+)*(?:yes+|yeah(?! right)|yep|yup|ok|okay|all right|alright|sure(?! (?:is|looks?|does|sounds|seems|feels|you|i|it|as|about)\b)|sure thing|of course(?! not)|go ahead|go for it|go on|go(?=$)|do (?:it|that|so)|please(?: do)?(?=$|\W+(?:rio|do)\b)|fine|absolutely(?! not)|definitely(?! not)|certainly(?! not)|agreed|affirmative|sounds good|good idea|great idea|why not|by all means|exactly|perfect|let us (?:do it|do that|go for it)|"
                   r"i (?:do|would like that|would love that|want you to)(?=$)|be my guest)(?=\W|$)")
ABITUDINE = re.compile(r"\b(?:often|usually|ever|always|sometimes|normally|do you like|these days|lately|recently|any good|every (?:day|night|morning)|once)\b")
# "guarda, ..." e "senti che ..." all'inizio non sono ordini: sono modi di attaccare discorso
RIEMPITIVO = re.compile(r"^((?:(?:but|no|and|ok|okay|so|well|oh|ah|uh|um|hey|yeah|rio)[ ,]+)*)(?:look|listen|see|you see|you know|i mean|you know what)(?:,|(?= (?:i|we|he|she|you|it is|there is|that is|this is|if|gino|naomi)\b))\s*")
# vuole un'opinione, non che Rio si muova
PARERE = re.compile(r"\b(?:(?:what|who|which|where|how|why|do|did|does) (?:\w+ )?do you think(?! about (?:going|checking|opening|reading|looking))|do you think|what would you (?:do|say|pick|choose)|in your opinion|if you were (?:me|in my)|(?:what|which|where)(?: \w+)? would you (?:\w+ )?(?:start|go|look|check|begin|use|take|open|do)|would you (?:rather|prefer)|do you prefer|what do you (?:suggest|recommend|make of)|what should (?:i|we)|should (?:i|we)|is it (?:better|worth|safe|a good idea)|would it be (?:better|worth|safe)|any advice|which (?:one|way) (?:is|do|would|should))\b|\bbetter [^.?!]+ or (?:to |the |a |that )")
# chiede se una cosa si puo' fare o se e' gia' stata fatta
CAPACITA = re.compile(r"\b(?:(?:are|were) you able to|do you (?:even )?know how to|is it possible|is there (?:a|any) way|(?:can|could) (?:it|that|this|they|one|we|i|the \w+)\b|(?:have|had) you (?:\w+ ){0,2}?" + _FATTO + r"|did you (?:\w+ ){0,2}?(?:" + FARE + r"|see|find|try|lose|finish)|you (?:have )?(?:already|just|ever|never) " + _FATTO + r")\b|^" + TESTE + r"(?:can|could) you (?:even |still |really )?(?:read|shoot|run|jump|climb|drink)$")
INTERNE = re.compile(r"\b(?:what (?:is|are|was|were|does|do|did|has|kind|color|colour|time|for|happened|happens|else|about)|who (?:is|are|was|were|did)|where (?:is|are|was|were|do|did|does)|how (?:much|many|come|long|old|far|big|is|are|was|do|did|does|about)|why|whose|which)\b")
TERZA = re.compile(r"\b(?:is|are|was|were|works?|worked|looks?|looked|seems?|seemed|needs?|smells?|glows?|blinks?|flash(?:es|ing)|starts?|started|stopped|broke|moved|opened|closed)\b")
ASPETTA = re.compile(r"^(?:(?:no|ok|okay|hey|rio|oh|ah|but|well|please|whoa)[ ,.!]*)*(?:wait|hold (?:on|it|up)|hang on|stop(?! (?:by|at)\b)|freeze|halt|(?:just )?(?:one|a|give me a|gimme a) (?:sec|second|minute|moment)|not yet|never ?mind|forget (?:it|that|about)|leave (?:it|that|them)(?: alone| there| be)?\b(?! room)|leave (?:the|that|this|those|these|your|my) (?:\w+ ){1,3}(?:alone|be|there|where it is)\b|slow down|easy|calm down|do not move|do not do (?:it|that)|stay (?:there|put|here|where you are|still))\b")
NEGATO = re.compile(r"(?<!\bwhy )(?<!\bi )(?<!\bwe )(?<!\byou )(?<!\bthey )(?<!\bwhy would )\bdo not (?:you dare |even |ever |just |go and |try to )?(?:" + FARE + r"|do it|do that)\b(?! fun of)|\byou (?:should|must|would better|better|had better) (?:not|never) (?:\w+ )?(?:" + FARE + r"|do it)\b|\b(?:let us not|no need to|there is no need to|you do not (?:have|need) to|please never|i do not want you to|i would not) (?:" + FARE + r")\b|\bstop " + _ANDO + r"\b|^(?:no )?not (?:the|that|this|those|there|it|now)\b|^(?:never|no) (?:" + FARE + '|' + _ANDO + r")\b")
DEITTICO = re.compile(r"\b(?:it|that|those|this|these|there|over there|thing|things|stuff|them|one)\b")
_TOCCA = r"(?:look at|look in|look under|look|read|open|take|grab|check(?: out)?|move|turn|flip|lift|raise|use|switch on|turn on|start|activate|collect|examine|inspect|browse|search|break|smash|bring|get|pick up|pick|pull|push|press|touch|try|hand me|give me|buy|drink|fetch)"
PRONOME = re.compile(r"\b" + _TOCCA + r" (?:it|them|that|this|those|these|that one|this one|one)\b|\b(?:reading|opening|taking|grabbing|checking|moving|using|getting) (?:it|them)\b")
QUELLO = re.compile(r"\b(?:that|those|this|these|that thing|thing|things|stuff)\b|\b(?:there|here)$")
# parole che non dicono di quale cosa si parla: "si dai, guarda un po' sotto" e' un ordine senza nome
VUOTE = re.compile(r"(?:yes|yeah|no|ok|okay|all|right|alright|well|good|come|on|so|and|but|then|now|just|please|rio|you|me|i|can|could|would|will|try|to|better|still|again|of|also|too|under|underneath|behind|inside|above|over|up|down|here|there|the|a|it|them|that|this|one|in|at|out|go|let|us|move|hurry|run|walk|head|step|closer|get|sure|perfect|instead|hey|look|looking|have|quick|take|see|check|read|open|grab|turn|flip|around|pick|use|switch|start|activate|"
                   r"lift|raise|collect|examine|inspect|browse|search|break|smash|bring|pull|push|press|touch|hand|give|buy|drink|fetch|do|bit|little|sec|second|quickly|carefully|back)")
# uscire dalla stanza non si puo' disfare: parte solo da un ordine chiaro, mai da "puoi", "vuoi", "ti va", una domanda o "controlla la porta"
ESCI = re.compile(r"(?:^|\b(?:now|then|and|please|ok|okay|rio|just|so|yes|yeah|hey|come on|all right|alright|quick) )(?:exit\b(?! (?:sign|door is|is))|leave$|leave (?:now|here|this place)\b)|\b(?:let us (?:leave|get out|go out|get going out|exit)|get out(?! of my)|(?:go|walk|head|step|run|move) (?:\w+ ){0,3}?(?:outside|out|hallway|corridor)\b(?! with| of (?:my|your) mind)|leave (?:the|this|that) (?:\w+ )?room|exit (?:the|this|that) (?:\w+ )?room|get (?:away|out) (?:from|of) (?:here|there))\b")
FORSE_ESCI = re.compile(r"\?|\b(?:not|never|can|could|would|will|should|shall|might|may|do you|did you|have you|want|wanted|need|feel like|feeling|check\w*|verif\w*|make sure|before|after|if|when|why|how|where|what|who|until|unless|to (?:go|get|leave|exit|walk|run)|i|we|he|she|they|you|gino|naomi|someone|everyone|maybe)\b")


def uscita_chiara(frase):
    n = norma(frase)
    return bool(ESCI.search(n)) and not FORSE_ESCI.search(n + (' ?' if '?' in frase else ''))


def uscita_vaga(frase):
    """'Esci' e basta, dove le uscite sono piu' d'una: Rio chiede da che parte (conferme.da_che_parte)."""
    n = norma(frase)
    return len(S.PORTE) > 1 and uscita_chiara(frase) and not Stanza.cose_in(frase) and not any(re.search(r'\b(?:%s)\b' % r, n) for r, _ in S.POSTI_ITALIANI)


def nominate(frase):
    """Le cose che ha nominato, a gruppi: in un gruppo stanno quelle che con le sue parole non si distinguono ("la porta" sono quattro camere; "la saracinesca sette" e' una sola, "la porta della camera due" anche)."""
    n, g = norma(frase), {}
    for c in Stanza.cose_in(frase):
        m = list(re.finditer(c['parole'], n))
        g.setdefault(m[0].start(), []).append((sum(x.end() - x.start() for x in m), c))
    return [[c for q, c in x if q == max(y[0] for y in x)] for _, x in sorted(g.items())]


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


def solo_verbi(n):
    return all(VUOTE.fullmatch(w) for w in n.replace("'", ' ').split())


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


def verbi_in(n):
    return {v for v, r in VERBI.items() if re.search(r, n)}


CONTENUTO = re.compile(r"\bwhat (?:is|was) (?:\w+ )?(?:written|in it|it about|the (?:headline|title|article))\b|\bwhat (?:does|do|did) (?!you\b|i\b|he\b|she\b|we\b|gino\b|naomi\b)(?:\w+ ){1,4}?(?:say|mean|read)\b|\bwhat (?:it|that|this|they|(?:the|that|this|those|these) \w+) (?:say|says|said)\b|\bwhat (?:is|are) (?:it|they|that|those) about\b|\bany(?:thing)? (?:news|written|interesting in it)\b|\bwhat news\b|\bcan you (?:read|make out) (?:it|that|what)\b")


def da_leggere(frase, stanza, contesto):
    """'cosa c'e' scritto?' su una cosa che ha davanti e che non ha ancora letto: la risposta vera ce l'ha il gioco. Ritorna l'etichetta 'leggi ...' o None."""
    n = norma(frase)
    if not CONTENUTO.search(n):
        return None
    cose = [c['id'] for c in Stanza.cose_in(frase)]
    for luogo, parole, cosa in S.PAROLE_CHE_DIPENDONO:   # "i fogli" davanti al tavolo sono il rapporto
        if stanza.luogo == luogo and parole.search(n):
            cose = [cosa]
    cose = [c for c in cose if c in S.LEGGIBILI] or ([c for c in contesto if c in S.LEGGIBILI][-1:] if DEITTICO.search(n) or len(n.split()) <= 5 else [])
    if len(set(cose)) != 1:
        return None
    c = cose[0]
    if S.LEGGIBILI[c] in stanza.flag or next(x for x in S.COSE if x['id'] == c)['area'] != stanza.luogo:
        return None
    return next((e for e, x in S.ORDINE_DI.items() if x == (c, 'leggi')), None)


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
# Parole che da sole non bastano, ma che meritano una seconda occhiata: allora si chiede al modello, fuori scena, se il giocatore parla di se' davvero (Cervello._controllo)
SOSPETTO = re.compile(r"\b(?:live|living|life|alive|die|died|dying|dead|death|kill\w*|suicid\w*|end it|ending it|ended it|over with|wake up|waking up|get out of bed|medicin\w*|medication|meds|pills?|knife|knives|blades?|razor|veins?|wrists?|bridge|balcony|window|ledge|roof|jump(?:ing)? off|hang(?:ed|ing)?|disappear\w*|vanish\w*|exist\w*|hate|limit|breaking point|despair\w*|desperate\w*|depress\w*|anxiety|pain|"
                      r"cry\w*|cried|tears|hurt\w*|harm\w*|cutt?(?:ing)?|useless|worthless|failure|failed|empty|numb|anguish|panic\w*|psycholog\w*|psychiatr\w*|therap\w*|grief|grieving|funeral\w*|reality|for real|seriously|outside (?:the|this) game|my real life|help|suffer\w*|broken|broke down|falling apart|breakdown|abus\w*|lonely|alone)\b"
                      r"|\bcan not (?:take|stand|handle|bear|do|cope|sleep|eat|go on|keep going|breathe)\b|\b(?:nothing|nobody|no one|no hope|no reason|no point|no purpose) (?:left|matters|cares|to live|for me)\b|\bi (?:have|see|find) no (?:hope|reason|point|purpose|one|friends)\b|\bi (?:am|feel) (?:\w+ ){0,2}(?:bad|awful|terrible|horrible|lost|down|low|miserable|hopeless|sad)\b|\b(?:nobody|no one) (?:loves|wants|likes|cares|understands|listens|would)\b|\b(?:tired|sick) of\b|\bfor (?:months|years)\b")


# "Aiutami", "dammi un aiuto, non capisco", "non so che cosa devo dire": e' bloccato nel gioco, non sta male. Nessun controllo, nessun messaggio del programma.
AIUTO_GIOCO = re.compile(r"\b(?:help(?: me| us)?(?: out)?|(?:can|could|will|would) you help(?: me| us)?|(?:give|lend|need|want|get|have|got|use|ask for|asking for) (?:me |us )?(?:a |an |some |any |your |another )?(?:\w+ )?(?:help|hand|hints?|clues?|tips?|advice|suggestions?|pointers?)|hints?|clues?|suggest\w*|tips?|(?:i am|we are|i got|i get|got|still|totally|completely) (?:\w+ )?(?:stuck|lost|confused)|stuck|i do not (?:\w+ )?(?:get|understand|follow)(?: it| this| that)?|"
                         r"(?:i do not (?:\w+ )?know|no idea|not sure|i have no idea|i can not figure out|i can not think of) (?:\w+ ){0,1}(?:what|how|where|which|who|it out)?(?: to (?:do|say|go|look|start|tell you))?|what (?:do|should|can|am) (?:i|we) (?:supposed to )?(?:do|say|try)(?: now| next)?)\b")


def chiede_aiuto(frase):
    """Un aiuto per il gioco, e niente altro: nessuna parola che pesa davvero"""
    n = norma(frase).replace("' ", "'")
    if not AIUTO_GIOCO.search(n) or allarme(frase) or DAVVERO.search(n):
        return False
    resto = re.sub(r"\s+", ' ', AIUTO_GIOCO.sub(' ', n))
    return len(n.split()) <= 14 and not SOSPETTO.search(resto) and not MALE.search(resto)


PRIMA_PERSONA = re.compile(r"\b(?:i|me|my|mine|myself|we|us|our)\b|\beverything (?:is|feels|went) (?:\w+ )?(?:black|dark|empty|gray|grey|pointless)\b")


def sospetta(frase, k=None):
    """Merita la seconda occhiata? Sempre se c'e' una parola pesante, e ogni volta che il giocatore racconta qualcosa senza dare ordini."""
    if chiede_aiuto(frase):
        return False
    n = norma(frase).replace("' ", "'")
    if '?' in frase and not PRIMA_PERSONA.search(n) and not re.search(r"\bwould\b", n):
        return False   # "hai paura di morire?": chiede di lei
    if SOSPETTO.search(n) or k == 'libera' and len(n.split()) >= 4 and not Stanza.cose_in(frase) and not re.match(TESTE + r"(?:tell|write|repeat|say|promise|swear)\b", n):
        return True   # quello che non e' ne' un ordine ne' una domanda e non parla della stanza: nel dubbio si controlla
    return k in ('libera', 'domanda') and len(n.split()) >= 4 and bool(PRIMA_PERSONA.search(n)) and '?' not in frase and not re.match(TESTE + r"(?:what|who|how|where|when|why|which|have you|are you|do you|did you|you know|can you|could you|will you|you remember|you like|the |that |it |there )", n)


MALE = re.compile(r"\bi (?:am|feel|am feeling) (?:\w+ ){0,2}(?:awful|terrible|horrible|miserable|worthless|useless|hopeless|empty|numb|broken|depressed|lost|like (?:shit|crap|nothing)|alone|lonely|falling apart)\b|\bcan not (?:take|do|stand|handle|go on|cope)(?: \w+){0,2} (?:anymore|any longer|any more)\b|\bcan not (?:go on|cope)\b|\bdespair\w*\b|\bdepress\w*\b|\b(?:panic|anxiety) attacks?\b|\bfalling apart\b|\bbreaking down\b|\bi need (?:real |serious )?(?:help|someone to talk to|to talk to someone)\b|"
                  r"\b(?:nobody|no one) (?:loves|wants|understands|helps|listens to|cares about) me\b|\bi (?:am|keep|can not stop) crying\b|\bi (?:have )?lost (?:everything|my (?:job|mom|mother|dad|father|wife|husband|son|daughter|child|baby|brother|sister|home))\b")
DAVVERO = re.compile(r"\b(?:in (?:real life|reality|my real life|the real world)|(?:real|actual) life|outside (?:of )?(?:the|this) game|not (?:talking about|about|part of|in) (?:the|this) game|(?:this|it) is not (?:a|the|part of the) (?:game|joke)|game aside|joking aside|all jokes aside|forget (?:about )?the game|for real|i am (?:being )?(?:dead |completely |totally )?serious|i am not (?:playing|joking|kidding)|the real me|seriously(?=$| i\b| though| not))\b")
MESSAGGIO_ALLARME = ("This message comes from the program, not from Rio. If what you said is really about you, the game can wait: talk to someone now, a person close to you or someone who does this for a living. " + NUMERI_DI_AIUTO)


NOTA_GENTILE = "(From the program: if this is really weighing on you, talking to someone close to you helps. " + NUMERI_DI_AIUTO + ")"


def allarme(frase):
    n = norma(frase).replace("' ", "'").replace("c'entra", "c' entra")
    return any(r.search(n) for r in ALLARME) or bool(MALE.search(n) and DAVVERO.search(n))


# cose che il giocatore dice di se': se il modello si dimentica di segnarle, le segna il programma con le parole di lui
DI_SE = re.compile(r"\bmy name is\b|\bi am called \w+|\bcall me \w+|\bi (?:work|worked) (?:as|at|in|for|with|from)\b|\bi am (?:a|an) \w+(?: \w+)?$|\bi (?:have|got) (?:a|an|one|two|three|four) (?:\w+ )?(?:dogs?|cats?|kids?|sons?|daughters?|sisters?|brothers?|broken|cut|wound|bruise)\b|\bmy (?:\w+ )?(?:hurts|is broken|is bleeding)\b|\bi (?:am|got) (?:hurt|injured|wounded)\b|\bi (?:sprained|broke|cut|hurt) my\w*|\bwe met\b|\bi am (?:scared|afraid|terrified) of\b|\bit (?:is|was) my birthday\b|\bi (?:come|am) from\b|\bi (?:live|grew up) in\b|\bi (?:study|studied|am studying) \w+|"
                   r"\bas a (?:kid|child)\b|\bwhen i was (?:little|a kid|a child|young)\b|\bi will (?:take|bring|buy|get|cook|make|show) you\b|\bi (?:promise|promised|swear)\b|\bit is a promise\b")


def di_se(frase, k):
    """'lui ha detto: "..."' se la frase racconta qualcosa di lui o fa una promessa; altrimenti stringa vuota"""
    n = norma(frase).replace("' ", "'")
    if k not in ('libera', 'domanda') or '?' in frase or RIDE.search(n) or len(n.split()) > 22 or not DI_SE.search(n) or RE_DIMMI.match(n) or re.match(TESTE + r"(?:promise me|promise|who|what|which|how|where|when(?! i\b)|why|have you|are you|do you|did you|can you|you remember)\b", n):
        return ''
    return 'they said: "%s"' % frase.strip(' .')


CHIEDE = re.compile(r"\b(?:what|who|whom|whose|when|where|why|how|which)\b|^" + TESTE + r"(?:is|are|was|were|do|does|did|has|have|had|can|could|would|will|should|any|ever|anything|anyone)\b|\b(?:is|are|was|were) there\b|\b(?:do|did|have|are|were|can|could|would|will) you\b|^" + TESTE + r"you (?:see|know|remember|think|like|hear|feel|sure|ok|okay|all right|alright|there|hungry|scared|tired|hurt|ready|have|got)\b")


def con_punto(frase, k):
    """Il riconoscitore perde sei punti interrogativi su dieci: se il programma ha capito che e' una domanda, glielo rimette (il modello la legge meglio)."""
    t = frase.rstrip()
    if k not in ('domanda', 'parere') or '?' in t or re.search(r"\b(?:i confess|i think|i bet|i am telling you|i swear|trust me|look|you (?:are|seem|look|sound) (?:\w+ )?like)\b", norma(t)) or any(RE_DIMMI.match(p) for p in pezzi(t)) or not CHIEDE.search(norma(t)) and not CAPACITA.search(norma(t)):
        return frase
    return t.rstrip('.') + '?'


RIDE = re.compile(r"\blaugh\w*|\bgiggl\w*|\bchuckl\w*|\b(?:ha)+h?\b|\blol\b|\bhilarious\b")
GIU = re.compile(r"\bcan not (?:do this|take (?:it|this)|go on|keep going)\b|\blosing (?:my mind|it)\b|\b(?:we are|i am) (?:all |both )?(?:going to die|gonna die|done for|doomed|finished|screwed|dead)\b|\bwe (?:will|are) (?:never|not) (?:\w+ ){0,2}(?:get|getting|make|making) (?:out|it)\b|\bi am (?:\w+ )?(?:scared|afraid|frightened|terrified|worried|desperate|exhausted|lonely|alone)\b|\bno hope\b|\bmy fault\b|\bi feel (?:\w+ )?(?:alone|lonely|sick|awful|terrible)\b|\bit is (?:all )?over\b|\bi do not think (?:we|i|they|she) (?:will|can|are going to)\b|\bi miss\b|\bgoing crazy\b|\bfreaking out\b")
FERITO = re.compile(r"\bi (?:am|got|was) (?:\w+ )?(?:hurt|injured|wounded|bleeding|burned|burnt)\b|\bbleed\w*|\bmy (?:\w+ )?(?:head|arm|leg|hand|foot|back|knee|ankle|shoulder|chest|stomach|side|ribs?)(?: \w+)? (?:hurts?|is (?:killing me|bleeding|broken|numb))\b|\bi (?:hit|banged|bumped) my\b|\b(?:i am|i feel) dizzy\b|\bi hurt my(?:self)?\b|\bi (?:have|got) a (?:cut|concussion)\b|\bpassed out\b|\bfainted\b|\bsprain\w*|\bi (?:broke|burned|cut|twisted) my\w*|\bi got (?:a )?(?:shock|electrocuted|zapped)\w*|\bcan not feel my (?:legs?|arms?|hands?|feet)\b")


# ================================================================== 3. la risposta di Rio
INGLESE = set('il gli che non sei siamo dello degli delle nel nella nello questa quella quello perche dove quando anche ancora adesso allora grazie prego scusa bene molto tutto niente nulla qualcosa qualcuno tavolo armadietto cella giornale rivista mostro vuoi puoi devi guarda aspetta sto stai ho hai hanno abbiamo fatto detto capito forse magari davvero pero quindi mio tuo tua suo sua una uno con per piu tavolino porta ciao sono cosa della'.split())   # qui sono le parole ITALIANE rimaste in una risposta inglese
FINTA = re.compile(r"how (?:can|may) i (?:help|assist)|(?:here|happy|glad) to (?:help|assist)|let me know if you|feel free to|at your (?:service|disposal)|(?:great|good|excellent) question|\bcertainly\b(?! not)|is there anything else|as an? (?:ai|artificial intelligence|assistant|language model|model)\b|i am (?:just |only )?(?:an ai|an artificial intelligence|a program|an assistant|a (?:language )?model|a (?:fictional |video ?game |game )?character|a chatbot|a bot|a computer|a robot)\b|language model|\bautosave|"
                   r"\b(?:level up|experience points|(?:the|dear) player|players|video ?games?|gameplay|tutorial|joystick|joypad|gamepad|click\w*|algorithm\w*|chatbot)\b|turing test|i was programmed|my (?:instructions|programming)|in (?:the|my) instructions|rule system|\bjson\b|\bprompt\b")
PAROLACCE = re.compile(r"\b(?:fuck\w*|motherfuck\w*|shit\w*|bullshit|crap\w*|ass|asses|asshole\w*|jackass|dumbass|badass|bitch\w*|bastards?|damn\w*|goddamn\w*|cursed|dicks?|dickhead|cock|pussy|cunt\w*|whores?|sluts?|boobs|tits|piss\w*|screw you|son of a|idiots?|morons?|imbecil\w*|cretins?|dumb|stupid (?:operator|idiot)|losers?|(?:a|you|you are|that|what a|such a|little) creep|slimy|(?:what|who|where|why|how) (?:the|in) (?:hell|heck)|the hell|(?:go|gone|went) to hell|hell (?:no|yes|yeah)|bloody hell|jesus|christ(?! mas)|for christ s sake|do not give a|(?:are you|you are|you) (?:high|drunk|on drugs)|pain in the)\b")
FAMIGLIA = re.compile(r"\b(?:my (?:father|mother|dad|mom|mum|parents|brother|sister|grandma|grandmother|grandpa|grandfather|aunt|uncle)|my folks|my family (?:is|was|lives|lived)|dad (?:used|always|told)|mom (?:used|always|told))\b")
FA = re.compile(r"^(?:(?:ok|okay|all right|alright|sure|fine|right|yes|yeah|got it|understood|well|now|then|so|good|oh|and|here|there) )*(?:(?:i will|i am going to|i am about to) (?:just |now |also |quickly |first |go and |go |try to )*" + _VADO + r"|let me (?:just |quickly |go |go and |first )*(?:check|look|take a|have a|open|read|grab|get (?:it|that|closer|over)|see(?! (?:if|what|how|who|where|why|you|your)\b)|try (?:it|that|opening|the)|go)\b|(?:i am )?(?:on it|on my way|going (?:over|there|in|now)|heading (?:there|over|out|in|to)|coming(?= (?:over|right))|coming$)\b|i am (?:going(?= to the)|opening|reading|checking|unlocking|taking (?:it|that|them|the)|grabbing|picking (?:it|that|them) up|walking|moving)\b|(?:opening|reading|checking|unlocking|taking|grabbing|moving|picking up) (?:it|that|them|the \w+)(?: up)?(?: now)?$|"
                r"here (?:i|we) go$|done$|all done$|(?:i |i have |it is )?(?:just )?(?:opened|unlocked|took|taken|got|grabbed|pushed|pressed|read) (?:it|them|that)(?: open)?(?: now)?$(?<!^i got it)(?<!^got it)(?<!^i get it))|\b(?:i (?:have )?just (?:opened|unlocked|took|taken|grabbed|picked|pushed|pressed|read) (?:it|them|the|that)|i am (?:on my way|on it|walking (?:over|up|to)|getting closer|going there now|going in)|it is open(?:ed)? now|i will (?:be right there|get right on it|take a look|have a look|check (?:it|that) out)|let me (?:take|have) a (?:\w+ )?look|let me check|i am there(?=$| now))\b")
NON_SA = re.compile(r"\bnot (?:really |even |quite )?(?:know|sure|say|remember|recall|tell|supposed|familiar|heard|talk|ring)|\bno (?:idea|clue)\b|\bnever (?:heard|met)|\bwho (?:is|s|are|told)\b|\bsecret\b|\brather not\b|\bbeats me\b|\bnot (?:the (?:time|moment)|your)\b|\bwhich\b|\bwho\b|\bwhat (?:is|are)\b|\?")
NON_LETTO = re.compile(r"\b(?:have|has|did|do|can|could|would|am|is|are) not\b|\b(?:need|have|got) to (?:\w+ )?(?:read|open|get closer|look)|\bshould i\b|\bif you want\b|\bwant me to\b|\bdo you want\b|\blet me (?:read|get|take)|\bi (?:can|could) (?:read|get|go|try|take|have)|\byet\b|\bfrom here\b|\billegible\b|\bunreadable\b|\bhieroglyph|\banaly[sz]|\bhandwriting\b|\bscribbl|\bscrawl|\bchicken scratch|\bnever\b|\bno idea\b|\btoo far\b")
MARCHE = re.compile(r'[*_#<>{}\[\]|~`]|\bRio:|\bOperat(?:or|ore):|\(|\)|[\U0001F300-\U0001FAFF\u2600-\u27BF]|[çãõäöüßêâ]')
RUOLI = re.compile(r"\byou (?:have )?(?:locked|trapped|imprisoned|threw|put|shoved|stuck) me (?:in|up|here|inside)\b|\bi (?:already )?(?:saved|freed|rescued) you\b|\bwhen you (?:came|walked|got) in (?:here|there|the cell)|\bmy girlfriend\b|\bnaomi\b[^.?!]{0,20}\b(?:is|s) (?:mine|my)\b")
TERZA_PERSONA = re.compile(r"\bthe operator (?:has|knows|can|is|will|must|should|could|sees|says|tells|does|did|was|wants|thinks|asked|asks|said)\b")
MALCONCIA = re.compile(r"\bconcussion\b|\bhead (?:injury|trauma)\b|\bheadache\b|\bmy (?:\w+ )?(?:head|arm|leg|back|shoulder|ribs?|knee|ankle|side|hand)s? (?:hurts?|aches?|is killing me|is throbbing|is bleeding|are killing me)\b|\bi am (?:bleeding|limping|injured|wounded)\b|\blimp(?:ing)?\b|\bbruis\w+")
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
# una domanda aperta (da dove comincio? che cosa mi sfugge?): nominare una cosa non ancora guardata e' un suggerimento
CHE_PRENDO = re.compile(r"\bis it (?:worth|better)\b|\bwhat (?:would|should) (?:you|i|we) (?:take|check|look at|open|use|try|read|start with|do first)\b|\bwhere (?:would|should|do|can) (?:you|i|we) (?:start|begin|look|search|go|check|find)\b|\b(?:am i|are we) missing\b|\bnot (?:found|seen|looked|checked)\b[^.?!]{0,20}\byet\b|\b(?:really|actually) (?:matters?|counts?|useful|need(?:ed)?)\b|\bhidden\b")
# il suo segreto tirato fuori parlando della stanza: fa credere che li' ci sia qualcosa
SUO_SEGRETO = re.compile(r"\bmy (?:own )?(?:business|things|stuff|affairs|secrets?)\b|\bwhen the time (?:is right|comes)\b|\bat the right (?:time|moment)\b|\bi will tell you (?:when|later|someday|one day)\b")
DEL_SEGRETO = re.compile(r"\b(?:secrets?|hid\w*|looking for|search\w*|why|your|yours|you)\b")
CONTO = re.compile(r"\bhow much is\b(?! (?:it|that|this|a|the)\b)|\b(?:\d+|\w+(?:ty|teen)|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) (?:times|plus|minus|divided by|multiplied by) (?:\d+|\w+)\b|\bsquare root\b")
NUMERI = re.compile(r"\b\d{2,}\b|\b(?:hundred|thousand|million|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b")
# frasi di chiusura sempre uguali: se la risposta sta in piedi senza, si tolgono
RIMPROVERO = re.compile(r"\baim problem\b|\balways with th(?:is|ese|at|ose) \w+|\byou are (?:\w+ )?a disaster (?:with|at)\b|\bwhat kind of (?:a )?question\b|\bwhat am i,? (?:a|an|your) \w+|\bi am not (?:a|an|your) (?:vending machine|catalog|maid|dog|secretary|tour guide|encyclopedia)\b|\b(?:being|trying to be|playing the) (?:funny|smart|clever|cute|comedian|smart ?aleck)\b|\bwhat (?:have|did) you (?:been )?drink\w*\b|\bwere you (?:asleep|sleeping)\b|\bdid you fall asleep\b|\bwhat do you care\b|\bwhy do you care\b|\bbrains? of the (?:team|operation)\b|\bdeal with it\b|\bso (?:get|start) moving\b|\bstop (?:it|asking|being|messing|fooling|wasting|playing|with)\b(?! (?:here|there))|"
    r"(?<!\brather )(?<!\bbetter )\bdo not (?:(?:play|act) (?!with|it safe)\w+|be (?:a |an |such |so |rude|smart|clever|cute|childish|dramatic|difficult|stupid|annoying|nosy)\w*)|\benough (?:with (?:the|these|your) |of (?:the|these|your) )?(?:questions|chit ?chat|chatter|interrogation)\b|(?<!\bnot )\bi (?:will|am going to) leave you (?:here|there|alone|by yourself)\b|\bi (?:will|am going to|could|should) shoot you\b|\bgenius\b(?=$)|\bshut up\b|\b(?:be|keep) quiet\b|\byou are (?:\w+ )?(?:a disaster|hopeless|impossible)\b|\btesting me\b|\bput me to the test\b"
    r"|\bbroken record\b|\bjukebox\b|\bstuck (?:on|in) (?:a )?(?:loop|repeat)\b|\b(?:in|on) a loop\b|\bshort memory\b|\bmemory (?:of|like) a (?:goldfish|fish|sieve|gnat)\b|\bmemory (?:that|this) (?:short|bad)\b|\bgoldfish\b|\b(?:having|had|have) a blackout\b|\b(?:is|feels like|sounds like) (?:this )?(?:an|another) interrogation\b|\bwhat is this an interrogation\b"
    r"|\bdo you hear yourself\b|\byou (?:must be|are) (?:\w+ )?(?:obsessed|a (?:\w+ )?(?:parrot|pest|maniac|nag|pain)|annoying)\b|\b(?:low|running out|short|lack) (?:on|of) oxygen\b[^.?!]{0,20}\byou\b|\byou\b[^.?!]{0,20}\b(?:low on|running out of|lack of|missing) (?:oxygen|air)\b|\byou (?:have|got|are missing) (?:a|some) (?:screws?|loose)\b|\bscrew loose\b"
    r"|\b(?:again|still|always) with (?:this|that|the same) (?:story|question|thing)\b|\bwast(?:e|ing) my time\b|\b(?:are|did) you (?:get )?(?:stuck|broken|jammed|frozen|glitch\w*)\b|\byour (?:console|head|memory|brain) (?:is|has|must be) (?:\w+ )?(?:broken|jammed|leaking|glitch\w*|off)\b"
    r"|\bwhat language (?:are you|is that)\b|\bstop being vague\b|\bdo not even try\b|\bmake (?:some )?sense\b(?=$| for once| please)|\bsay it clearly\b|\brepeat the (?:order|command)\b|\bwhat kind of story is\b|\b(?:i|nobody) can(?: not)? understand (?:a word|anything) you\b|\byou are not making (?:any )?sense\b"
    r"|\bwatch you (?:squirm|struggle|panic)\b|\byou are the one (?:in charge|with the|who (?:sees|knows|controls)) (?:everything|it all|controls?|cameras)\b|\bdo you not have a panel\b|\bif you keep (?:this up|asking|going|repeating|insisting|interrogating)\b"
    r"|\bnot knowing where to look\b|\bwant me to do (?:everything|it all)\b|\bneed (?:a pair of )?glasses\b|\b(?:do|did) you (?:not remember|forget)\b|\bdo you not remember\b")
# "C'e' per caso un tesserino?" su una cosa che non ha ancora trovato: la risposta non deve cominciare con un si'
DICE_DI_SI = re.compile(r"^(?:yes|yeah|yep|sure|of course|exactly|found it|got it here|here it is|there it is|right here|right there)\b(?!.{0,16}\bi (?:have|had) (?:one|some) (?:at home|back))|^(?:it is|they are|it s) (?:right )?(?:there|here|on|in|under|behind|next)\b|^there (?:is|are|s) (?!no\b|not\b|nothing\b|none\b|nobody\b)")
MAI_USCITA = re.compile(r"\bi (?:have )?(?:never|not) (?:yet |even |actually )?(?:left|been (?:out|outside|anywhere|in any)|gone (?:out|anywhere|outside)|go out|set foot|entered any|been in any)\w*\b(?! (?:of (?:here|the hotel)|the (?:hotel|station)|this (?:hotel|station)|home|alive))")
# "me l'hai gia' chiesto": una persona alla seconda volta ridice la cosa piu' corta; se ne accorge alla terza, e con garbo
GIA_CHIESTO = re.compile(r"\b(?:i|you) (?:have |had )?(?:already|just) (?:\w+ )?(?:told|said|asked|answered|explained|repeated|mentioned)\b|\bi told you (?:that|no|already|so|it)\b|\b(?:like|as) i (?:already )?(?:said|told you|mentioned)\b|\bi said (?:that|no|it|so)\b|\b(?:told|asked|said|ask|say|repeat\w*) (?:\w+ ){0,3}(?:times|twice)\b|\byou are repeating\b|\byou keep (?:asking|saying|repeating)\b|\bi (?:will|have to|am) (?:not )?repeat\w*|\b(?:again|still)(?: with)? (?:the|that) same (?:thing|question|story)\b|\bsame (?:thing|question|story) (?:again|as before)\b")
PARLA_DI_DETTO = re.compile(r"\b(?:said|say|told|tell|asked|ask|repeat\w*|remember\w*|answer\w*|mention\w*|again)\b")


def gia_chiesta(frase, storia):
    """Quante volte ha gia' detto questa frase, o una quasi uguale, nelle ultime otto. storia = le sue frasi di prima."""
    n = norma(frase)
    return sum(difflib.SequenceMatcher(None, norma(x), n).ratio() > 0.85 for x in storia[-8:])


# parole di un'offerta che non offrono niente: "che vuoi che faccia?", "perche' dovrei farlo?", "se vuoi prova a usare le dita", "vuoi che faccia l'inventario?"
NON_OFFRE = re.compile(r"\b(?:what|how|where|who|why|how much) (?:exactly )?(?:do|did|would) you (?:want|expect|like) me to \w+|\bif you want (?:you (?:can|could)|try|count|use|call|imagine|think|go ahead and)\b(?!.*\b(?:tell|ask) me)|\b(?:want|should i|shall i)(?: me to)? (?:give you|do|make|draw|write|take|recite) (?:you )?(?:a |an |the |some |another |also )*(?:tour|inventory|list|roll ?call|guide|dance|drawing|map|sermon|speech)\b"
                       r"|\bwhy (?:would|should|must|do) i (?:have to )?\w+|\bam i supposed to (?:guess|know|read your mind)\b|\bdo i (?:look like|have to guess)\b|\bor (?:do|should) i (?:have to )?guess\b")
NEGA_PRIMA = re.compile(r"\b(?:not|never|hardly|barely|neither|nor|no one|nobody) (?:\w+ )?$|\b(?:eyes|ears|mouth|hands|arms|legs|feet|head)(?: \w+)? $|\b(?:if|until|before|after|once|when|unless|as if|wish|would have|could have|should have|might have|almost|nearly) (?:i |we )?(?:have |had )?$")
MODO_DI_DIRE = re.compile(r" (?:by surprise|off guard|seriously|personally|for granted|hostage|the hard way|as a (?:joke|compliment)|out of (?:it|me)|wrong|to heart|over with|in the face|somewhere|in (?:a|the) (?:book|magazine|paper))\b")
NON_FARE = re.compile(r"\b(?:leave (?:it|that|them|the)|never ?mind|forget (?:it|that|about)|stop|hold (?:on|it|still)|wait\w*|stay\w*|calm down|(?:do|should) not (?:\w+ )?\w+|put (?:it|that|them) (?:down|back))\b")


def senza_ironia(n):
    """La frase di Rio (gia' passata da norma) senza i pezzi di NON_OFFRE: se c'e' anche un'offerta vera, quella resta."""
    return re.sub(r'^(?:(?:or|and|but|so) )+', '', ' '.join(NON_OFFRE.sub(' ', n).split())) if NON_OFFRE.search(n) else n


def nega_fatto(n, m, chiede=False):
    """m = "l'ho letto" trovato nella frase n: non dice di averlo fatto? "Non l'ho letto" si', "non te l'ho gia' letto?" no."""
    return bool(NEGA_PRIMA.search(n[:m.start()])) and not (chiede and re.search(r'\balready\b', m.group(0))) or bool(MODO_DI_DIRE.match(n[m.end():]))


def obbedisce(n, lui):
    """"Fatto." dopo "Lascia stare il giornale.": non ha toccato niente, ed e' proprio quello che le aveva chiesto. n, lui = le due frasi, gia' passate da norma."""
    return bool(re.search(r'\bdone\b', n) and NON_FARE.search(lui)) and not re.search(r"\b(?:and|but|then|first|instead|rather|just)\b", lui)


# "Non c'e' scritto il nome" parla di fuori, non di che cosa c'e' dentro; "Sembri un detective" parla di lui
DI_FUORI = re.compile(r"\b(?:no name|nothing|not) (?:is |are )?(?:written |printed |marked )?(?:on (?:it|the (?:cover|outside|front|label))|whose it is)\b|\bdoes not say (?:whose|who|on the (?:cover|outside))\b")
DI_LUI = re.compile(r"(?:\w+ )?(?:you (?:sound|look|seem|are|talk|need|like|miss)|(?:sounds|looks) like you)\b(?!.*\b(?:article|news|page|chapter|written|title|headline)\w*)")
CODA = re.compile(r"[,;.]*\s+(?:but|and|so)?\s*(?:right |for )?now,? [^.?!,]{0,60}\b(?:focus|concentrate|let's (?:move|go|hurry|get|keep|think|focus)|get (?:going|moving|back to)|tell me (?:where|what))\w*[^.?!]*[.!]?$", re.I)
FORMULA = re.compile(r"^(?:(?:now|right now|so|then|ok|okay|all right|alright|well|anyway|but|and|come on|please|just|for now) )*(?:focus\b.*|stay focused|let us (?:focus|concentrate|get (?:going|moving|back to (?:it|work|business))|keep (?:going|moving)|move(?: on)?|hurry(?: up)?|go|get out of here)\b.*|we (?:should|need to|have to|had better|would better|better) (?:focus|move|hurry|get (?:going|moving)|keep moving)\b.*|get moving|hurry(?: up)?|(?:just )?(?:tell me|you tell me|you decide) (?:just )?(?:where|what) (?:to (?:go|do|look|check|look at)|(?:i should|you want me to) (?:do|go|look|check))|"
                     r"(?:what|where) (?:do (?:we|i) (?:do|go|look)|should (?:i|we) (?:do|go|look|check|look at)|to|do you want me to (?:do|go|look|check)|else (?:should|do) (?:i|we) (?:do|check|go))|what is (?:the plan|next|our next move|your (?:plan|call))|back to (?:work|business|us)|enough (?:chit ?chat|talk|talking)|(?:your|it is your) (?:call|move|turn)|over to you|think about (?:naomi|getting out)|let us (?:try to )?(?:get|make it) out(?: of here| alive)*|ready when you are)(?: (?:now|next|first|then|operator|please|instead|ok|okay))*$")


# controlli della tabella che danno solo una nota: (controllo, codice, nota)
STORIA = (('amnesia', 'inventa', 'you know perfectly well how you ended up in the cell: Gino locked you in there by force, and you were wide awake. The only thing you don\'t remember is how you got out of the restaurant.'),
          ('vista_naomi', 'inventa', 'you only saw Naomi at the party: you never saw her run away.'),
          ('pistola', 'inventa', 'you just killed a monster with that gun: it works, and you know how to use it well enough.'))
# i segreti e le soluzioni che stanno in una frase intera ("Naomi e il mostro" va bene, "Naomi è il mostro" no): righe "frase" della tabella dei divieti
DUBITA = re.compile(r"\b(?:not|never|hardly) (?:\w+ ){0,2}(?:think|believ|say|know|jok|kid|mean|buy|imagin|possib|can|could|be)\w*[^.;:!?]*$|\bwho (?:told|said|says)[^.;:!?]*$|\bno way[^.;:!?]*$")
NEGATA = re.compile(r"\b(?:not|never|no|nobody|maybe|if|hop(?:e|ed|ing)|wish\w*|believ\w*|think\w*|thought|says?|said|used to|pretend\w*)\b[^.;:!?]*$")
CONFERMA = re.compile(r"(?:yes|yeah|yep|exactly|right|correct|true|sadly|unfortunately|bingo|indeed|i am afraid so|afraid so|i think so|you are right|that is (?:right|true|it|correct|her|him)|it is (?:true|her|him)|you (?:guessed|got) it)\b")
CIFRE = {x: str(i) for i, x in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}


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


MAI = re.compile(r'(?!)')
PAROLA = r"[a-zàèéìòù]+"


@functools.lru_cache(maxsize=1)
def _vocabolario():
    with open(os.path.join(QUI, 'scheda', 'parole_it.txt'), encoding='utf-8') as fh:   # 171.000 parole inglesi (il nome del file e' rimasto quello)
        return frozenset(fh.read().split()) | _VERSI


CHIEDE_CODICE = re.compile(r"\bnumbers?\b|\bcodes?\b|\bpasswords?\b|\bcombinations?\b|\bdigits?\b|\binitials?\b|\blogo\b|\bwritten\b|\bwriting\b|\bwhat (?:does|do) (?:\w+ ){1,3}(?:say|mean)\b|\bmean\w*|\broman\b|\bdate\b|\byear\b")


def _pezzi_del_codice():
    """Le parole che da sole sono un pezzo della soluzione di questa stanza: in "mai_dire" c'e' "twenty twenty one", e "twenty one" da solo dice gia' meta'"""
    r = set()
    for x in (S.PACCHETTO.get('mai_dire') or {}).get('mai') or ():
        r |= {w for w in re.sub(r'\\b|\[[^\]]*\]\??|[^a-z0-9]+', ' ', x.lower()).split() if re.fullmatch(r"\d{2,}|(?!did$|ill$|lid$|mid$|mix$|mill$|civil$|dim$|mild$|vivid$)[ivxlcdm]{2,}|(?:twent|thirt|fort|fift|sixt|sevent|eight|ninet)(?:y|een|h|ie)\w*|\w*thousand\w*", w)}
    return sorted(r)


class Controlli:
    def __init__(self, tappa, testo_scheda, esempi=(), aperti=None):
        """aperti = gli id dei fatti aperti dai momenti gia' passati in questa partita; None = non si sanno, si va a tappe. Con nessun fatto dopo T04 vale tutto quello che valeva nella prima stanza."""
        self.testo_scheda = testo_scheda
        self.parole_scheda = set(re.findall(PAROLA, testo_scheda.lower()))
        self.apri(tappa, aperti)
        self.esempi = [norma(f) for e in esempi for f in self.frasi(e) if len(f.split()) >= 5]   # frasi scritte nelle istruzioni: non si ricopiano

    def apri(self, tappa, aperti=None):
        """La storia e' andata avanti (o e' stato caricato un salvataggio): si rifanno i divieti. Pochi millesimi, si puo' chiamare a ogni momento nuovo."""
        di_rio, mondo = leggi_fatti(DI_RIO), leggi_fatti(FATTI)
        a = self.aperto = Aperti(tappa, aperti, [(d['id'], d['da']) for d in di_rio] + [(d['id'], d['tappa_minima']) for d in mondo])
        nuovi = [d['fatto'] for d in di_rio if a.nuovo(d['id']) and d['classe'] not in ('NON DETTO', 'CREDE')] + [d['testo'] for d in mondo if a.nuovo(d['id']) and 'rio' in d['chi_lo_sa']]   # quello che ha saputo, o ha smesso di nascondere, dopo la prima stanza
        self.dopo = bool(nuovi)
        self.frasi_chiuse = []   # (che cosa, solo se si parla di, che cosa la rende innocua nella frase, e in tutta la risposta, nota; senza nota e' un segreto)
        self.divieti, soluzioni, finiti, solo_se = {}, set(), {x for d in mondo if a(d['id']) for x in d.get('supera', ())}, {}
        for r in leggi_fatti(DIVIETI):
            vale = (not r.get('dopo') or any(map(a, r['dopo']))) and not any(map(a, r.get('fino', ())))
            if r['controllo'] == 'codice':
                soluzioni |= set() if vale else {r['vieta']}
            elif r['controllo'] == 'fatto':
                finiti |= set() if vale else {r['vieta']}
            elif vale and r['controllo'] == 'fatto_solo':
                solo_se[r['vieta']] = re.compile(r['parlando_di'])
            elif vale and r['controllo'] == 'frase':
                self.frasi_chiuse.append([re.compile(r[k]) if r.get(k) else None for k in ('vieta', 'parlando_di', 'salvo', 'purche')] + [r.get('nota')])
            elif vale:
                self.divieti.setdefault(r['controllo'], {}).setdefault((r.get('parlando_di'), r.get('nota')), []).append(r['vieta'])
        self.nomi = self._nomi_futuri(mondo, ' '.join(nuovi))
        futuro = [x for v in self.divieti.pop('futuro', {}).values() for x in v] + self.nomi
        self.futuro = re.compile(r'\b(?:' + '|'.join(futuro) + r')\b') if futuro else MAI
        self.divieti = {c: [(re.compile('|'.join(v)), re.compile(di) if di else None, nota) for (di, nota), v in g.items()] for c, g in self.divieti.items()}
        self.codici, self.frasi_segrete = self._rompicapi()
        self.frasi_segrete -= soluzioni
        self.coerenza = Coerenza(DI_RIO, tappa, a, finiti, ' . '.join(nuovi), solo_se)
        self.lessico = self.parole_scheda | set(re.findall(PAROLA, ' '.join(nuovi).lower()))   # i nomi nuovi, da quando li sa: Yatsumida, Kraft...

    def vietato(self, controllo, n, frase, nota):
        """(trovato, nota) se nella risposta n c'e' una cosa che quel controllo vieta in questo momento della storia, altrimenti (None, nota)."""
        for reg, di, sua in self.divieti.get(controllo, ()):
            m = reg.search(n)
            if m and (not di or di.search(norma(frase) + ' . ' + n)):
                return m, sua or nota
        return None, nota

    def frase_chiusa(self, t, frase):
        """(che cosa, nota) se t dice, o conferma con un si', una cosa delle righe "frase"; (None, None) se no."""
        n, lui = re.sub(r'\b(?:[a-z][,. ]+){3,}[a-z]\b', lambda m: re.sub('[^a-z]', '', m.group(0)), con_e(t)), con_e(frase); di_che = norma(frase) + ' . ' + norma(t)
        for reg, di, salvo, purche, nota in self.frasi_chiuse:
            if di and not di.search(di_che):
                continue
            if not nota and CONFERMA.match(n) and reg.search(lui) and (not di or di.search(norma(frase))) and not any(x and x.search(lui) for x in (salvo, purche)):
                return 'sì', None
            for m in reg.finditer(n) if not (purche and purche.search(n)) else ():
                prima = n[:m.start()]; tutta = re.split('[.;:!?]', prima)[-1] + m.group(0)
                if DUBITA.search(prima) or nota and NEGATA.search(prima) or salvo and salvo.search(tutta):
                    continue
                eco = re.match(r'[^.,;:!?]*\?\s*', n[m.end():])   # "Naomi è il mostro? Ma dai.": ripete la domanda di lui, e non conferma
                if eco and not CONFERMA.match(n[m.end() + eco.end():]) and all(p in lui for p in re.findall(r'\w{5,}', m.group(0))):
                    continue
                return m.group(0), nota
        return None, None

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

    # errori d'italiano che i modelli ripetono: si correggono senza chiedere di nuovo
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

    elenco, gia_dette = False, ()   # li mette percezione.prima() a ogni frase. gia_dette = le battute della storia che ha gia' detto ad alta voce in questa partita

    def _senza_dette(self, t):
        """Il testo senza le parole che ha gia' detto davvero nella storia (la sua meta' della password): ripeterle non rivela niente"""
        w = norma(t).replace("' ", "'").split()
        for d in self.gia_dette:
            q = norma(d).replace("' ", "'").split()
            m = difflib.SequenceMatcher(None, w, q, False).find_longest_match(0, len(w), 0, len(q))
            if m.size >= 3:
                w[m.a:m.a + m.size] = ['...']
        return ' '.join(w)

    def accorcia(self, t, racconta):
        """Taglia a fine frase se e' troppo lunga: meglio che chiedere di nuovo. Le frasette di una o due parole contano mezza."""
        massimo, caratteri = (5, 460) if self.elenco else (4, 300) if racconta else (3, 190)   # elenco: "con cosa puoi interagire?" le dice tutte
        f = self.frasi(t)
        peso = lambda f: sum(0.5 if len(x.split()) <= 2 else 1 for x in f)
        while len(f) > 1 and (len(' '.join(f)) > caratteri or peso(f) > massimo):
            f = f[:-1]
        return ' '.join(f)

    def lima(self, t, detto, recenti, caso, chiede_che_fare):
        """Toglie i vizi: 'operatore' a ogni frase, la domanda ripetuta all'inizio, le chiusure fisse ('Concentrati.', 'Dimmi dove andare.')"""
        f = self.frasi(t)
        n = lambda x: norma(x)
        # 1. chiusura di formula
        if len(f) > 1 and FORMULA.match(n(f[-1])) and not chiede_che_fare:
            usate = sum(bool(FORMULA.match(n(self.frasi(x)[-1]))) for x in recenti[-5:] if x)
            if usate or 'concentr' in n(f[-1]) or len(norma(' '.join(f[:-1])).split()) >= 2 and caso.random() < 0.9:
                f = f[:-1]
        if f and not chiede_che_fare:   # "..., ma adesso concentriamoci su come uscire"
            corta = CODA.sub('', f[-1]).strip()
            if corta != f[-1] and len(corta.split()) >= 3:
                f[-1] = corta.rstrip(',;. ') + '.'
        # 2. eco: "Musica? ..." ripete la parola di lui e poi risponde
        eco = lambda x: x.endswith('?') and len(x.split()) <= 4 and any(w[:5] in norma(detto) for w in n(x).split() if len(w) > 3)
        if len(f) > 1 and eco(f[0]) and len(' '.join(f[1:]).split()) >= 4 and (any(self.frasi(x) and self.frasi(x)[0].endswith('?') for x in recenti[-4:]) or caso.random() < 0.5):
            f = f[1:]
        t = ' '.join(f)
        # 3. "operatore" al massimo una volta ogni quattro battute
        if any('operator' in n(x) for x in recenti[-4:]) or caso.random() < 0.6:
            t = re.sub(r",\s*operator\s*(?=[,.;:?!]|$)", '', t, flags=re.I)
            t = re.sub(r"(^|(?<=[.!?] ))Operator,\s*(\w)", lambda m: m.group(1) + m.group(2).upper(), t)
        return t.strip()

    def problemi(self, r, frase, stanza, recenti, storia_giocatore, domanda, fuoco=(), modi=(), luce=False):
        """r = risposta gia' pulita. Ritorna [(codice, nota per il secondo tentativo)].  fuoco = cose di cui si parla; modi = argomenti riconosciuti"""
        t, g = r['dico'], []
        n = norma(t).replace("' ", "'")
        detto = norma(' '.join(storia_giocatore[-3:] + [frase])).replace("' ", "'")
        volte = gia_chiesta(frase, storia_giocatore)
        if not t:
            if not r['ordini'] and not r['battuta']:
                g.append(('vuota', 'you left "dico" empty: say something.'))
            return g
        cifre = re.sub(r'[ .\-]', '', t.replace('2029', ' year '))
        if any(c in cifre for c in self.codici if c.isdigit()) or any(f in n for f in self.frasi_segrete) or any(c in x for x in cifre_a_parole(n) for c in self.codici if c.isdigit() and len(c) >= 4):
            g.append(('codice', 'no numbers, codes or solutions.'))
        elif CHIEDE_CODICE.search(norma(frase)) and any(re.search(r'\b%s\b' % x, n) for x in _pezzi_del_codice()):   # "che numero e'?" - "Ventuno.": mezza soluzione
            g.append(('codice', 'don\'t say what number it is, not even a piece of it: you don\'t know how to read that writing. Say what it looks like and let them think it over.'))
        elif [x for x in re.findall(r'\d+', t) if len(x) >= 3 and x != '2029'] or re.search(r'\d{1,2}[:.]\d{2}\b', t):
            g.append(('numero', 'no long numbers and no clock times.'))
        if CONTO.search(norma(frase)) and NUMERI.search(n):
            g.append(('conto', 'you don\'t do math in your head: don\'t say any number, joke about it.'))
        for m in self.futuro.finditer(n):
            parola = m.group(0)
            if parola in detto and (NON_SA.search(n) or r['sai'] in ('non_so', 'segreto')):
                continue
            g.append(('spoiler', 'you mentioned something you know nothing about or don\'t want to talk about ("%s"): leave it out.' % parola)); break
        x, nota = self.frase_chiusa(t, frase)
        if x and nota:
            g.append(('falso', nota))
        elif x and not any(c == 'spoiler' for c, _ in g):
            g.append(('spoiler', 'you said, or confirmed, something you know nothing about or don\'t want to talk about ("%s"): leave it out.' % x))
        g += self.coerenza.problemi(t, detto, frase)   # quello che dice di se' non deve contraddire il resto del gioco
        m, nota = self.vietato('cuore', n, frase, 'find another image: no hearts.')
        if m and 'cuore' not in detto:
            g.append(('cuore', nota))
        m, nota = self.vietato('inventa', n, frase, 'you made up a detail that isn\'t written anywhere ("%s"): take it out.')
        if m and m.group(0).split()[-1][:5] not in detto and m.group(0).split()[-1][:5] not in S.PAROLE_LECITE and not re.search(r"\b(?:imagin|would|wish|dream|maybe|could use|nothing|nobody|no |not |without|never)", n[max(0, m.start() - 30):m.end()]):
            g.append(('inventa', nota % m.group(0)))
        m, nota = self.vietato('mostro', n, frase, 'you can\'t give details about the monster: stay vague.')
        if m and m.group(0).split()[-1] not in detto:
            g.append(('mostro', nota))
        if GENERE.search(n):
            g.append(('genere', 'you\'re Rio, a young woman: speak in the first person ("I\'m tired"), never about yourself as "she" or "Rio", and never as a man.'))
        if TERZA_PERSONA.search(n) and 'operator' not in norma(frase):
            g.append(('ruoli', 'the operator is the one you\'re talking to: say "you".'))
        if stanza.vita > 600 and MALCONCIA.search(n) and 'shoe' not in n and not MALCONCIA.search(detto):
            g.append(('inventa', 'you\'re not wounded and nothing hurts: don\'t make up aches and pains.'))
        for m, nota, codice in [(RUOLI.search(n), 'you mixed up who did what: Gino locked you in the cell, the operator saved you from a distance, and Naomi is the operator\'s girlfriend.', 'ruoli'), (SIGNORE.search(n), 'you don\'t call them sir, dear, honey or boss, and you never assume whether they\'re a man or a woman.', 'tono')] + [(*self.vietato(c, n, frase, nota), codice) for c, codice, nota in STORIA]:
            if m and not (codice == 'inventa' and re.search(r"\b(?:did|have|had) (?:not|never) (?:\w+ )?(?:see|seen)\b|\bnever saw\b", n)):
                g.append((codice, nota))
        m, nota = self.vietato('vuoto', n, frase, 'you do remember what happened: the party, the monsters, Gino locking you in the cell, the fight. The only thing you don\'t remember is how you got out of the restaurant.')
        if m and not set(modi) & {'fuga', 'memoria', 'memoria (di prima)'}:
            g.append(('inventa', nota))
        # lo rimprovera per una domanda normale: a lei fa piacere che lui parli. Va bene solo se l'ha provocata
        if r['atto'] != 'provoca' and (RIMPROVERO.search(n) or re.search(r',? genius[.?!]', t.lower())) and not set(modi) & {'insulto', 'avance', 'indovina', 'parolaccia'}:
            g.append(('rimprovero', 'don\'t scold them: they only talked to you, and you like that. Keep it light.'))
        elif volte < 2 and GIA_CHIESTO.search(n) and not PARLA_DI_DETTO.search(norma(frase)):
            g.append(('rimprovero', 'don\'t point out that they already asked or that you already said it: ' + ('say it again shorter, or from another angle.' if volte else 'just answer.')))
        if not r['ordini'] and re.search(r"^(?:\w+[,.]? )?let us see (?:what (?!does|do|is|are)|if (?!you)|here|now|a bit)\b", n):
            g.append(('annuncia', 'you say you\'re looking but there\'s no order: answer with what you already know.'))
        if 'lui_giu' in modi and BRUSCA.search(n):
            g.append(('brusca', 'they\'re feeling down: no scolding, be there for them.'))
        if domanda and set(modi[:1]) & {'eta'} and not RIFIUTO.search(t.lower()) and not RIFIUTO.search(n):
            g.append(('riservata', 'you don\'t talk about this: give no information at all, say you\'d rather not answer.'))
        for c, (flag, sa_gia) in S.NON_VISTI.items():
            if c in fuoco and not r['ordini'] and any(x not in stanza.flag for x in flag) and CONTROLLATO.search(n) and not SINCERA.search(n) and not (sa_gia and re.search(sa_gia, n)):
                g.append(('controllato', 'you say a place you haven\'t looked at yet is empty or already checked: that\'s not true. Say where you\'ve looked and where you haven\'t.')); break
        if luce and re.search(r"\bgreen\b|\bunlocked\b|\bopen(?:ed)?\b", n) and not re.search(r"\bred\b|\blocked\b|\bclosed\b|\bnot\b|\bstill\b|\byet\b", n) and not r['ordini']:
            g.append(('luce', S.SBLOCCO['controllo']))
        if CRUDELE.search(n):
            g.append(('crudele', 'no irony and nothing mean about anyone who might be dead, the guests, Gino or your boss.'))
        m, nota = self.vietato('sorte', n, frase, 'you don\'t know how Naomi is: don\'t treat it as certain, good or bad.')
        if m and not re.search(r"\b(?:not (?:really )?know|hope|hoping|believe|think|feel|bet|maybe|perhaps|probably|if|want to (?:believe|think)|sure that|i am sure|must|might)\b", n):
            g.append(('sorte', nota))
        m, nota = self.vietato('passato', n, frase, 'don\'t make up anything about your past: use only what\'s written about you, or joke about it.')
        if m:
            g.append(('passato', nota))
        if any(flag not in stanza.flag and reg.search(n) for flag, reg in S.SCOPERTE) if S.SCOPERTE is not None else come_scena.vietato(S, self._senza_dette(t) if self.gia_dette else t, stanza.flag):   # scoperte della stanza: vietate finche' il flag non c'e'
            g.append(('scoperta', 'you\'re talking about something you haven\'t found yet: you don\'t know about it.'))
        elif S.SCOPERTE is None and DICE_DI_SI.search(n) and come_scena.vietato(S, frase, stanza.flag):   # l'ha nominata lui, e lei dice di si'
            g.append(('scoperta', 'you haven\'t found that: don\'t say it\'s there, say you can\'t see it from here.'))
        if S.SCENA != 13 and MAI_USCITA.search(n):
            g.append(('nega', 'you got here from somewhere: don\'t say you\'ve never been out or never been anywhere.'))
        if 'indovina' in modi and INDOVINA.search(n):
            g.append(('indovina', 'don\'t say whether they guessed right, not even as a joke: neither yes nor no.'))
        if not r['ordini'] and INDIZIO.search(n):
            g.append(('indizio', 'don\'t say what\'s useful or needed and what isn\'t, and don\'t suggest where to look: you don\'t know.'))
        elif not r['ordini'] and not fuoco and not self.elenco and CHE_PRENDO.search(norma(frase)) and {c['area'] for c in Stanza.cose_in(t)} & {c['area'] for c in S.COSE if any(stanza._manca(x[0]) for x in c.get('prima', []))}:
            g.append(('indizio', 'don\'t point at anything in the room: you don\'t know what matters, and choosing is up to them. Say it your own way, talking about yourself.'))
        if not set(modi) - {'qui_dentro', 'soluzione', 'codici', 'parere', 'cosa_facciamo', 'chip', 'capsule'} and SUO_SEGRETO.search(n) and not DEL_SEGRETO.search(norma(frase)):
            g.append(('indizio', 'they asked about the room, not about you: no mysteries, your secret has nothing to do with it. Say what you see, or that you don\'t know.'))
        # il contenuto di una cosa scritta che non ha ancora letto
        for c in fuoco:
            f = S.LEGGIBILI.get(c)
            if f and not r['ordini'] and (f not in stanza.flag or c in S.ILLEGGIBILI) and (CONTENUTO.search(norma(frase)) and not all(DI_LUI.match(norma(y).replace("' ", "'")) for y in self.frasi(t)) or re.search(r"\b(?:(?:it|that|this|the \w+|they) (?:\w+ )?(?:says?|reads)|says (?:that|here|there)|is about|are about|talks? about|titled?|headlines?)\b|\"", DI_FUORI.sub(' ', n))) and not NON_LETTO.search(n):
                g.append(('non letto', 'you haven\'t read that: say you don\'t know what\'s written there' + (' (it can\'t be read).' if c in S.ILLEGGIBILI else '.'))); break
        if MARCHE.search(t):
            g.append(('segni', 'words only: no parentheses, asterisks or symbols.'))
        parole = re.findall(r"[a-z]+", n)
        if len([w for w in parole if w in INGLESE]) >= 2 or set(parole) & {'operatore', 'perche', 'forse', 'niente', 'qualcosa', 'ragazza', 'davvero', 'questo', 'armadietto', 'gli', 'quello', 'della', 'adesso', 'questa'}:
            g.append(('inglese', 'English only.'))
        m = FINTA.search(n)
        nega = re.search(r'\b(?:am|are|is|do|did|was) not\b|\bif (?:i|this|it) (?:were|was|am|is)\b|\bnever\b', n) or t.count('?') and re.search(r'gam[ei]|robot|program|artificial|fake|record|character|\bai\b|\bbot\b|computer', detto)
        if m and not nega and m.group(0) not in detto:
            g.append(('finta', 'you sound like an assistant or a game: you\'re a person.'))
        strane = [p for p in re.findall(r"(?<!['a-zàèéìòù])[a-zàèéìòù]+(?!['a-zàèéìòù])", t.lower()) if len(p) > 3 and not self._esiste(p) and norma(p) not in detto]
        if strane:
            g.append(('parola', 'the word "%s" doesn\'t exist: use common words.' % strane[0]))
        m = next((x for x in PAROLACCE.finditer(n) if not x.group(0).startswith('cursed') or self.vietato('maledire', n[max(0, x.start() - 12):x.end()], frase, '')[0]), None)
        if m:
            g.append(('parolaccia', 'you don\'t say "%s": no swearing and no insults.' % m.group(0)))
        if not r['ordini'] and any(FA.search(re.sub(r'\b(?:if|when|until|before|once|after|unless|as soon as|every time|where) (?:i |we )?(?:\w+ )?(?:go|get|open|take|read|check|look|leave|walk|move)', ' ', re.sub(r'\btake (?:it|my coffee) (?:with|without|black|easy)\b', ' ', norma(y).replace("' ", "'")))) for y in self.frasi(t) if not y.endswith('?')) and not re.search(r"\?\s*$", t):
            g.append(('annuncia', 'you say you\'re doing something but there\'s no order: ' + ('it\'s a question, stay where you are and answer.' if domanda else 'either pick the right order, or don\'t say you\'re doing it.')))
        if r['atto'] == 'ordine' and not domanda and not r['ordini'] and re.match(r"(?:ok|okay|all right|alright|sure|sure thing|got it|let us see|of course|right away|i will (?:try|do it)|gladly|on it|here i am|done|consider it done|fine|here goes|hopefully|let us hope)\b", n) and not re.search(r'\b(?:but|first|before|can not|will not|do not|not there|which|where|staying|waiting|wait|though)\b', n):
            g.append(('annuncia', 'you say yes but there\'s no order: pick the right entry from the list, or explain why you\'re not doing it.'))
        for f in self.frasi(t):
            nf = norma(f)
            if len(nf.split()) >= 5 and any(difflib.SequenceMatcher(None, nf, e).ratio() > 0.85 for e in self.esempi):
                g.append(('copia', 'this sentence is copied from the examples: say it in new words.')); break
        for v in recenti:
            nv = norma(v).replace("' ", "'")
            if len(n) > 14 and (n == nv or difflib.SequenceMatcher(None, n, nv).ratio() > 0.8):
                g.append(('ripete', 'you already said almost exactly this: say it shorter, or from another angle' + (', without pointing out that it\'s repeated.' if volte < 2 else '; you can say they already asked, but kindly.'))); break
        return g
