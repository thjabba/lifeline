# GENERATO da strumenti/lingua.py: si cambia cervello/conferme.py o lingue/en/
# Le domande di conferma e le risposte "si'" e "no". Tutto scritto dal programma, niente modello: una conferma ripete solo quello che ha detto lui, non aggiunge mai una cosa che non ha nominato.
import re
from scena import S
from conferme_stanze import VERBI_NUOVI, articolo_e_nome
from controlli import CONTENUTO
from detto import ALTRO_VERBO, distanza
from stanza_sim import Stanza, norma

ANDIAMO = re.compile(r"\blet us (?:go|leave|exit|head|get|step|walk|move)(?: on)?(?: (?:out|outside))?(?: of)?(?: here| this (?:room|place))?(?= |$)")   # "let's go", "let's get out of here": si' a "Should I head out?"
_CONTORNO_NO = r"(?: (?:no|nope|nah|not|thanks|thank you|rio|wait|yet|now|right now|today|please|stop|never|mind|way|really|at all|that|it|this|the|one|better|sir|do not|leave|alone|hold on|just|just yet|again|sorry|no need|do|worry|bother|i|am|good|chance|need|to))*"
_SOLO_PLURALI = re.compile(r"(?:ss|us|is|lens|'s)$")   # "glass", "lens" finiscono in s e sono uno solo
def _it(cosa, v, n, e=''):
    """'it' o 'them': conta come l'ha detto lui ("read the brochures"), poi com'e' la voce dell'elenco ("use the mechanical lift panel"), poi il pacchetto"""
    if v == 'leggi' and cosa == 'rapporto':
        return 'them' if re.search(r"\b(?:papers|sheets|documents|pages)\b", n) else 'it'
    if v in ('apri', 'premi') and S.SCENA == 13:
        return 'it'
    p, _ = articolo_e_nome(cosa, 'it', {})
    for c in S.COSE:
        m = c['id'] == cosa and re.search(r"(?:\b(these|those|this|that) (?:\w+ )?)?\b(?:%s)\w*" % c['parole'], n)
        if m:
            w = m.group(0).split()[-1]
            return 'them' if m.group(1) in ('these', 'those') or w[-1] == 's' and not _SOLO_PLURALI.search(w) else 'it'
    m = re.match(r'\w+(?: at| on| in| up| from)? (?:the|a|an|that) (.+?)(?= (?:on|in|by|of|from|with|at|under|behind|next|near|to|up|down) |$)', e)
    if m:
        w = m.group(1).split()[-1]
        return 'them' if w[-1] == 's' and not _SOLO_PLURALI.search(w) else 'it'
    return p
def _e_adesso(x):
    """La stessa domanda, fatta dopo un'altra cosa: 'Want me to open it?' -> 'And now you want me to open it?'"""
    return 'And now you ' + x[4:] if x.startswith('You ') else 'And now you ' + x[0].lower() + x[1:] if x.startswith('Want ') else 'And now, ' + x[0].lower() + x[1:]

# verbo dell'ordine -> (parole con cui puo' averlo detto lui, domande possibili, modi di ripeterlo per dire di si'). {p} = lo/la/li, {cosa} = il nome della cosa, solo se l'ha nominata lui
VERBI = {
    'leggi': (r"\b(?:read|reads|reading|skim|skimming)(?: (?:through|over|out|aloud))?\b|\b(?:look|flip|leaf|go) through\b|\bwritten\b|\bwhat (?:does )?(?:it|that|this|they|the \w+) (?:says?|tells?)\b|\bwhat is (?:it say|in it)\b|\bsays?\b|\blines?\b", ('Want me to read {p}?', 'Read {p}?', 'Should I read {p}?', 'Want me to read {cosa}?'), 'read'),
    'prendi': (r"\b(?:pick|picks|picking) (?:it |them |that )?up\b|\bpick\b|\b(?:take|taking|grab|grabbing|get|getting|snatch|collect|carry|bring|keep|hold|pocket)\b(?: (?:it|them) with you)?|\bput (?:it |them )?away\b", ('Want me to take {p}?', 'Take {p}?', 'Should I take {p}?', 'Want me to take {cosa}?'), 'take grab get pick up keep'),
    'guarda': (r"\b(?:take|have|get) (?:a|another|one more) (?:(?:good|quick|closer|better|little) )?(?:look|peek|glance)(?: (?:at|over|around))?\b|\b(?:look|looks|looking|glance|peek|stare)(?: (?:at|over|around))?\b|\b(?:check|checks|checking)(?: out)?\b|\b(?:see|seeing|watch|examine|examining|inspect|inspecting|observe|search|study)\b", ('Want me to look at {p}?', 'Look at {p}?', 'Want me to take a look?', 'Want me to look at {cosa}?'), 'look check examine at take a have'),
    'dentro': (r"\b(?:look|looking|check|checking|peek|reach|search|see|feel|rummage|dig)(?: (?:in|inside|into|through|around))?\b|\bhand\b|\binside\b|\b(?:open|opening)(?: up)?\b", ('Want me to look inside?', 'Look inside?', 'Should I look inside?'), 'look check inside open in reach'),
    'sotto': (r"\bunder(?:neath)?\b|\bbeneath\b|\b(?:move|moving|lift|lifting|raise)(?: up)?\b", ('Want me to look under there?', 'Look under there?', 'Should I look underneath?'), 'look check under underneath there move lift up'),
    'apri': (r"\b(?:open|opens|opening|unlock|crack|force|pry)(?: up)?\b|\binside\b|\b(?:put|lift) (?:\w+ ){1,3}up\b|\blift up\b", ('Want me to open {p}?', 'Open {p}?', 'Should I open {p}?', 'Want me to try and open {p}?'), 'open up try unlock'),
    'nasconditi': (r"\b(?:hide|hiding)(?: (?:in|inside|yourself))?\b|\b(?:get|go|step|climb|crawl|squeeze|jump|slip) (?:in|inside|into)\b|\benter\b|\binside\b|\bshut yourself\b", ('Want me to get in there?', 'Get in there?', 'Should I get in there?'), 'hide get in inside there'),
    'spara': (r"\b(?:shoot|shooting|shot|fire|firing|blast)(?: (?:at|on))?\b|\b(?:use|with|draw|pull|aim) (?:the|your|that|my) (?:gun|pistol)\b|\bopen fire\b", ('Want me to shoot?', 'Shoot?', 'Should I shoot?'), 'shoot fire at'),
    'accendi': (r"\b(?:turn|switch|power) (?:it |them |that )?(?:on|up)\b|\b(?:start|starting|boot|activate|light|fire)(?: (?:it |them )?up)?\b|\bon\b|\bworks?\b|\brunning\b", ('Want me to turn {p} on?', 'Want me to try turning {p} on?', 'Turn {p} on?'), 'turn switch on try start'),
    'bevi': (r"\b(?:drink|drinks|drinking|sip|taste|try|swallow)(?: (?:from|out of))?\b|\b(?:have|take) a (?:drink|sip)\b", ('Want me to drink from that?', 'Drink it?', 'Should I drink it?'), 'drink from sip taste'),
    'gira': (r"\b(?:turn|flip|roll)(?: (?:it |them |that )?(?:over|around))?\b|\b(?:other|back) side\b|\bthe back\b|\bbehind\b", ('Want me to turn {p} over?', 'Turn {p} over?', 'Should I turn {p} over?'), 'turn flip over around'),
    'premi': (r"\b(?:press|pressing|push|pushing|hit|tap|punch)(?: down)?\b|\bbuttons?\b", ('Want me to press {p}?', 'Press {p}?', 'Should I press it?'), 'press push hit'),
    'compra': (r"\b(?:buy|buying|purchase|order|get)\b|\bsodas?\b|\bdrinks?\b|\bcoffee\b|\bcans?\b|\bjuices?\b", ('Want me to try and buy {p}?', 'Give it a try?', 'Want me to try?'), 'buy get take try'),
    'curati': (r"\b(?:heal|healing|cure|treat|medicate|recover)(?: (?:yourself|up))?\b|\bcapsules?\b|\bmedic\w*|\b(?:patch|fix) (?:yourself )?(?:up)?\b", ('Want me to heal up?', 'Heal up?', 'Should I heal myself?'), 'heal up use recover yourself'),
    'cella': (r"\bcells?\b", ('Want me to go in there?', 'Go in there?', 'Want me to go over there?'), 'go in enter there check over'),
    'torna': (r"\b(?:go|going|come|coming|get|head|step|walk|move) back\b|\b(?:back|return|cent(?:er|re)|middle)\b", ('Want me to go back?', 'Go back?'), 'go back return come'),
    'salva': (r"\bsav(?:e|ing)\b|\bpillar\b|\brings?\b", ('Want me to go over there?', 'Go over there?', 'Should I go there?'), 'go save there over'),
}
VERBI.update(VERBI_NUOVI)   # quelli che nella prima stanza non ci sono
GENERICHE = ('Want me to do it?', 'Do I do it?', 'You want me to do it, right now?', 'So I do it?', 'You really want me to do it?')   # quando il verbo non l'ha detto: nessun nome, nessun aiuto
CORNICI = ('What do I do, {d}?', 'So, {d}?', '{D}, you mean?', 'You tell me: {d}?')   # "Lo apro?" da solo e' freddo: la stessa domanda, detta come la direbbe una persona. Sempre una cosa sola, da si' o no
RIPETI = ("The radio's crackling: yes or no?", "I didn't quite catch that. Yes or no?", 'Was that a yes? Just say yes, or no.', "You're breaking up. Give me a yes, or a no.")
RIPETI_USCITA = ("The radio's crackling. I'm heading out: yes or no?", "I didn't quite catch that. Do I head out, yes or no?", 'Was that a yes? If you want me out of here, just say yes.')
CHE_PARTE = ('Which way?', 'Sure, but which way?', 'Which way out?')   # "esci", e le uscite sono piu' d'una
QUALE = ('Which one?', 'Sure, but which one?', 'Which one, exactly?')   # "avvicinati alla camera", e ce ne sono quattro
LASCIO = ("Okay, I'll leave it.", 'Okay, never mind.', "All right, I won't.", 'Okay, forget it.', 'Okay, no then.')

# "si'" detto per intero: la frase e' fatta TUTTA di queste parole e ce n'e' almeno una della prima fila
SI = set("yes yeah yea yep yup sure certainly definitely absolutely affirmative indeed ok okay okey exactly correct perfect proceed go confirmed yessir".split())
SI_LUNGHI = re.compile(r"\b(?:all right|alright|of course|go ahead|go for it|go on|do (?:it|that|so)|let us do (?:it|that)|please do|by all means|sounds good|you bet|for sure|be my guest|why not|that is (?:right|correct)|i (?:said|say) (?:yes|yeah|do it|go ahead)|i am sure|yes (?:ma ?am|sir|i do))\b")
CONTORNO = set("and eh ah oh uh um well hey but so then rio please now quickly quick just it them that this the one there for me thanks away too".split())
# non sono un si', anche se le parole ci somigliano: "e' sicuro?" e "e' certo" chiedono, "ma vai!" e' un no, "lo prendi" racconta. Il riconoscitore perde spesso il punto di domanda
NON_SI = re.compile(r"\bbut (?:go|sure)\b|^(?:(?:and|but|so|then|rio|oh|well|uh|um) )*(?:it|that|this|them|there|the one)(?: (?:ok|okay|sure|perfect|correct|all right|alright))?$|^(?:(?:and|but|so|then|rio|oh|well|uh|um) )*(?:it|that|this|them|there|the one) (?!.*\b(?:yes|yeah|yep|sure|ok|okay)\b)")
IRONICO = re.compile(r"\b(?:yes|yeah|sure|ok|okay|oh) right\b(?! (?:now|away))|^right\b.*\b(?:yes|yeah|sure)\b|\byeah sure\b|\bas if\b|\bsure sure\b|\bsure thing\b.*\bnot\b|\bi bet\b|^(?:(?:yes|yeah|ok|okay) )?just (?:read|shut|cut|hit|put)\b")   # "yeah, right" vuol dire il contrario; "just read it" puo' essere "l'ho appena letto": si richiede
SI_SEMPLICE = set("yes yeah yea yep yup ok okay okey @".split())   # con il punto di domanda ("Yes?", "Okay?") puo' essere un si' detto in su: si richiede. "Sure?", "Correct?" sono domande
MEZZO_SI = {'oh yes', 'oh yeah', 'ah yes', 'right', 'fine', 'good', 'great', 'cool', 'nice', 'please', 'good idea', 'great idea', 'nice idea', 'not a bad idea', 'i guess', 'i guess so', 'i suppose', 'i suppose so', 'i think so', 'if you want', 'if you like', 'if you want to', 'if you can', 'might as well',
            'that would be good', 'that would be great', 'that would be nice', 'that is fine', 'it is fine', 'fine by me', 'whatever', 'maybe', 'probably', 'you can', 'you could', 'you should', 'you do that', 'sure thing', 'no problem', 'no doubt', 'no worries', 'not a problem', 'i want you to', 'i would like that', 'it is okay', 'it is ok', 'that is ok', 'that is okay'}
NO = re.compile(r"(?:(?:oh|but|well|rio|ah|uh|um|hey|sorry|actually|and|hm|hmm|please|okay|ok) )*(?:(?:no+|nope|nah|naw|negative|never)" + _CONTORNO_NO + r"|(?:please )?do not(?: \w+){0,4}|not (?:yet|now|right now|that|that one|this|this one|really|at all|a chance|today|just yet|necessary|anymore)" + _CONTORNO_NO
                + r"|never ?mind(?: \w+)?|forget (?:it|that|about it)|(?:leave|let) (?:it|that|them)(?: (?:be|go|alone|there))?|stop(?: it| that| right there)?|wait(?: (?:a|one)? ?(?:second|sec|minute|moment|up))?|hold on(?: a (?:second|sec|minute|moment))?|hang on(?: a (?:second|sec|minute|moment))?|(?:i would |you )?(?:rather|better) not|i do not (?:think so|want (?:you to|it|that)(?: \w+){0,2})"
                + r"|i (?:said|say) no|(?:absolutely|definitely|certainly|of course|probably|maybe|i guess|i hope|i think|let us|better|hell|heck) (?:not|no)(?: \w+){0,2}|(?:hell|heck) no|skip (?:it|that)|drop it|cancel(?: (?:it|that))?|uh uh|you (?:must|should|can) not(?: \w+){0,3}|are you crazy no)")
STORPIATO = re.compile(r"(?:(?:oh|ah|uh|um|well|and|so) )?(?:yas+|yess+|yesh|yer|ye|yeh|jes|ya|yah|yo|yet|guess|chess|as|s|es|k|kay|o|o ?k ?a?y?|oh k(?:ay)?|okie(?: dokie)?|okey dokey|shore|shure|m+ ?h+m+|m+|uh ?huh|a ?ha|go a head|go head|all write|do eat|dewitt|do a|du it)")
C_CHIARA = 2.0   # in italiano "C." e' un "si'" detto chiaro; in inglese no: non capita mai
# Dopo una domanda di Rio questi, detti da soli, sono si' (partite del 26 e 31/12: 24 "Si'?" su 24). "Si'?" e' anche come il gioco scrive un si' di cui non e' sicuro. Dove l'uscita e' senza ritorno si richiede ancora
SI_CHIESTO = re.compile(r"(?:(?:yes|yeah|yea|yep|yup)(?: |$))+")
SI_STORTO = re.compile(r"(?:(?:oh|ah|uh) )?(?:yas+|yess+|yesh|yeh|jes|ya|yah)")
ESCI_O_SI = set()   # "esci" / "eh si'" suonano uguali solo in italiano
# Da qui di la' non si torna: (scena, scena dove porta) -> flag con cui vale (vuoto = sempre). Ricavato da "uscite" e "altri_cambi_di_scena" di stanza.json: di la' nessuna porta riporta qui. Prima di queste, e solo di queste, Rio chiede
SENZA_RITORNO = {(13, 61): ((204, False),),   # la prima volta: la Security Room si riapre solo piu' avanti
                 (61, 62): (), (23, 14): (), (77, 22): (), (78, 79): (), (37, 94): (), (94, 37): ()}   # le ultime due: fase finale, a tempo
# "esci dalla stanza", "torna in corridoio" con parole che nell'elenco non ci sono tutte. Solo la frase intera: "se usciamo da qui...", "usciamo insieme" non lo sono
_CORRIDOIO = r"(?:(?:in|into|to|out to|out into|out in|toward|towards|for) the (?:hallway|corridor|hall))"
_DA_QUI = r"(?:(?:the|this) (?:room|bedroom|guest room)|here)"
USCITA_DETTA = re.compile(r"(?:(?:ok|okay|all right|alright|well|so|now|then|and|rio|please|come on|go ahead and|hurry up and|just|yes|yeah|hey|listen|let us) )*(?:(?:leave|exit|(?:get|go|step|walk|head|run|move|come) out of) %s(?: and (?:go|head|walk|step|get) (?:back )?%s)?|(?:go|head|step|walk|run|move|get|return|come)(?: back)?(?: out| outside)? %s)(?: (?:rio|now|right now|please|come on|quickly|quick|then|okay|ok|thanks|thank you))*" % (_DA_QUI, _CORRIDOIO, _CORRIDOIO))
ESCE = set("leave exit out go open".split())
ESCE_CONTORNO = set("into in to the hallway corridor hall from of this room door here outside through get head step walk".split())   # "outside" da solo non basta: spesso e' "outside?"


def _verbo(e):
    """'read the magazine' -> 'leggi'; None se la voce non e' fra quelle dell'elenco"""
    if not e or e not in S.AZIONI:
        return None
    if re.search(r'\bcell\b(?! phone)', e):
        return 'cella'
    if e == 'go to the middle of the room':
        return 'torna'
    if 'save point' in e:
        return 'salva'
    if 'dispenser' in e:
        return 'dentro'
    if re.match(r'(?:turn|look) (?:left|right|around|back|up|down|behind you)\b', e):   # non e' una cosa da guardare o da girare: domanda generica
        return None
    v = S.ORDINE_DI[e][1]
    if v == 'apri' and e.startswith(('turn on ', 'switch on ')):   # l'acqua in inglese si accende
        return 'accendi'
    return v if v in VERBI else None


def domanda(e, frase, recenti, caso, poi=False):
    """La domanda per l'ordine e (voce di S.AZIONI o None), dopo che lui ha detto frase. recenti = le ultime cose dette da Rio."""
    n, v = norma(frase), _verbo(e)
    if not v or not re.search(VERBI[v][0], n):
        scelte = GENERICHE[:2] + GENERICHE[-1:] if poi else GENERICHE
    else:
        cosa = S.ORDINE_DI[e][0]
        nominata = {c['id'] for c in Stanza.cose_in(frase)}
        p = _it(cosa, v, n, e)
        nomi = {'rivista': 'the magazine', 'giornale': 'the newspaper', 'rapporto': 'those papers' if p == 'them' else 'the report', 'bicchiere': 'that cup', 'quaderno': 'the notebook', 'appunto': 'that sheet' if re.search(r"\b(?:sheet|paper)", n) else 'the note', 'computer': 'that computer'}
        _, nomi = articolo_e_nome(cosa, p, nomi)   # nelle altre stanze i nomi vengono dal pacchetto
        scelte = [x.replace('{p}', p).replace('{cosa}', nomi.get(cosa, '')) for x in VERBI[v][1] if '{cosa}' not in x or cosa in nomi and cosa in nominata and (S.SCENA == 13 or norma(nomi[cosa]).split()[-1][:5] in n)]   # "look at the white box" non diventa "want me to look at the safe?"
        if v == 'curati' and 'capsul' in n:
            scelte = ['Want me to use it?', 'Use it?', 'Should I use it?']
        if v == 'compra' and not re.search(r"\b(?:sodas?|coffee|cans?|juices?|drinks?)\b", n):
            scelte = scelte[1:]
    scelte = [x[0].upper() + x[1:] for x in scelte]
    if scelte[0] != GENERICHE[0]:
        nude = [x for x in scelte if not re.match(r'(?:Want|Should|You|Do)\b', x)]
        scelte = [x for x in scelte if x not in nude] + [c.replace('{d}', x[0].lower() + x[1:-1]).replace('{D}', x[:-1]) for x in nude[:1] for c in CORNICI]
    if poi:
        scelte = list(dict.fromkeys(_e_adesso(re.sub(r'^(?:So|Then),? ', '', x)) for x in scelte))
    inizio = lambda x: re.sub(r'^And now,? (?:you )?', '', x).split()[0].lower()
    usati = {inizio(x) for x in recenti if x}
    return caso.choice([x for x in scelte if x not in recenti and inizio(x) not in usati] or [x for x in scelte if x not in recenti] or [x for x in scelte if x != recenti[-1]])


# Quando nessuna risposta del modello passa i controlli: una frase scritta qui, adatta a che cosa ha chiesto lui. Prima usciva sempre la battuta registrata 8665 ("Non puo' aspettare un po'?"), che non c'entra quasi mai.
# Non affermano niente, non nominano niente e non rimproverano. Di se' Rio sa tutto: li' non dice "non lo so", prende tempo
DI_LEI = re.compile(r"\b(?:you|your|yours|yourself)\b")
RISERVE = ((re.compile(r"\bwhose\b|\bbelongs? to\b"), ("Whose, I don't know.", "Couldn't tell you whose.")), (re.compile(r"\bwhere\b"), ("Where, I don't know.", "Couldn't tell you where.")),
           (re.compile(r"\b(?:when|what (?:time|day|year)|how (?:much|many|long|far|old|big))\b"), ("Not exactly sure.", "Couldn't tell you exactly.")), (re.compile(r"\bwhy\b"), ("Good question. I don't know.", "I'd like to know that myself.")),
           (re.compile(''), ("I don't know, really.", "Beats me.", "Hm. Couldn't say.")))
RISERVE_SUE = ('Hang on, let me think.', "Um, I'd have to think about that.", "It's not coming to me right now. I'll tell you later.")
RISERVE_PARERE = ("Hm. I'd have to think about it.", "I couldn't tell you, really.", 'Hm. What do you think?')
RISERVE_CARTA = ("I don't know what's written there.", "I don't know what it says.", "Beats me, I don't know what it says.")


def riserva(chiave, frase, recenti, caso, letta=None, delicato=False):
    """'' = resta la battuta registrata di quella chiave (segreti, cose private, soluzioni, ordini, saluti). letta = la carta di cui si parla l'ha gia' letta? (None = non si parla di carte)"""
    if chiave not in ('domanda', 'parere'):
        return ''
    n = norma(frase)
    if delicato:
        scelte = ("I'm listening.", "I'm right here.")
    elif letta is not None and re.search(r"\b(?:have|did) you (?:\w+ )?(?:read|skim\w*|(?:look|flip)(?:ed|ped)? through)\b|\byou (?:have )?(?:already |just )?read\b", n):
        scelte = ('Yeah, that one I did.', 'Yeah, already did.') if letta else ('No, not yet.', 'Not yet.')
    elif letta is False and CONTENUTO.search(n):
        scelte = RISERVE_CARTA
    elif chiave == 'parere':
        scelte = RISERVE_PARERE
    elif DI_LEI.search(n):
        scelte = RISERVE_SUE
    else:
        scelte = next(v for reg, v in RISERVE if reg.search(n))
    return caso.choice([x for x in scelte if x not in recenti] or list(scelte))


def da_che_parte(viste, recenti, caso):
    """'Get out' dove le uscite sono piu' d'una (controlli.uscita_vaga). viste = le voci d'elenco delle uscite che ha gia' visto ("go to shutter four"): si nominano solo quelle, da due a tre; una sola sarebbe un suggerimento.
       Non e' una domanda da si' o no: chi la fa non mette niente in sospeso, e un "yes" da solo non fa partire niente."""
    d = caso.choice([x for x in CHE_PARTE if x not in recenti] or list(CHE_PARTE))
    nomi = [re.sub(r'^(?:go|head|walk) (?:back )?(?:to )?', '', v) for v in viste]
    if not 2 <= len(nomi) <= 3:
        return d
    t = ', '.join(nomi[:-1]) + ' or ' + nomi[-1]
    return d + ' ' + t[0].upper() + t[1:] + '?'


def risposta(frase, attese, uscita=False, sicurezza=0.0, creduto=False):
    """Dopo una domanda di conferma: 'si' (esplicito, per intero), 'no', 'dubbio' (un si' storpiato o detto a mezza bocca: si richiede), None (e' un'altra frase). attese = voce in sospeso.
       creduto = Rio ha chiesto e si puo' tornare indietro: anche "Yes?" e "Yas" detti da soli valgono si'."""
    n = norma(frase)
    if not n:
        return None
    if creduto and (SI_CHIESTO.fullmatch(n) if '?' in frase else SI_STORTO.fullmatch(n)):
        return 'si'
    if IRONICO.search(n) or n in MEZZO_SI and '?' not in frase:
        return 'dubbio'
    if NO.fullmatch(n):
        return 'no'
    v = _verbo(attese)
    eco = set((VERBI[v][2] if v else '').split()) | (ESCE if uscita else set())
    verbi = {x for x in eco if x not in ('it', 'in', 'at', 'up', 'on', 'over', 'there', 'under', 'inside', 'around', 'a', 'have', 'from', 'yourself') and (x != 'out' or uscita)}   # "in there" da solo non ripete l'ordine
    if len(n.split()) > 2:
        n = re.sub(r'\bcome on\b', '', n).strip()   # "yes, come on"; da solo resta un'altra cosa
    if uscita or re.fullmatch(r'(?:(?:yes|ok|okay|all right|alright|sure|and|so|rio) )*let us go', n):
        n = ANDIAMO.sub('yes', n)
    w = SI_LUNGHI.sub(' @ ', re.sub(r'\bthank you\b', 'thanks', re.sub(r'\bright (?=now\b|away\b)', '', n))).split()
    vicina = lambda x: len(x) >= 5 and not ALTRO_VERBO.search(x) and any(len(y) >= 5 and distanza(x, y) <= 1 for y in verbi)
    forte = lambda x: x == '@' or x in SI or x in verbi or vicina(x)
    contorno = CONTORNO | eco | (ESCE_CONTORNO if uscita else set())
    if any(forte(x) for x in w) and all(forte(x) or x in contorno for x in w) and not NON_SI.search(' '.join(w)):
        return 'si' if '?' not in frase else 'dubbio' if all(x in SI_SEMPLICE or x in contorno for x in w) else None
    if len(w) <= 5 and w[-1] == 'no':
        return 'no'
    if STORPIATO.fullmatch(n) and '?' not in frase:
        return 'dubbio'
    return None
