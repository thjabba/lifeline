# Le domande di conferma e le risposte "si'" e "no". Tutto scritto dal programma, niente modello: una conferma ripete solo quello che ha detto lui, non aggiunge mai una cosa che non ha nominato.
import re
from scena import S
from conferme_stanze import VERBI_NUOVI, articolo_e_nome
from controlli import CONTENUTO
from detto import ALTRO_VERBO, distanza
from stanza_sim import Stanza, norma

# verbo dell'ordine -> (parole con cui puo' averlo detto lui, domande possibili, modi di ripeterlo per dire di si'). {p} = lo/la/li, {cosa} = il nome della cosa, solo se l'ha nominata lui
VERBI = {
    'leggi': (r"\bl[ei]gg\w*|\blett\w*|\bsfogl\w*|\bscritt\w*|\b(?:cosa|che) (?:ci )?(?:dic\w*|raccont\w*)|\brig(?:a|he)\b", ('Vuoi che {p} legga?', '{p} leggo?', 'Allora {p} leggo?', 'Vuoi che legga {cosa}?'), 'leggi leggilo leggila leggili leggile leggimelo leggimela leggimeli leggici'),
    'prendi': (r"\bprend\w*|\bport\w*|\bt(?:ie|e)n\w*|\bstacca\w*|\btogli\w*|\braccogl\w*|\bpigli\w*|\bafferr\w*|\bmett\w*|\bintasc\w*", ('Vuoi che {p} prenda?', '{p} prendo?', 'Allora {p} prendo?', 'Vuoi che prenda {cosa}?'), 'prendi prendilo prendila prendili prendile prenditelo prenditela tienilo tienila piglialo pigliala'),
    'guarda': (r"\bguard\w*|\bocchi\w*|\bved\w*|\bcontroll\w*|\besamin\w*|\bispezion\w*|\bosserv\w*", ('Vuoi che {p} guardi?', '{p} guardo?', 'Vuoi che ci dia un\'occhiata?', 'Vuoi che guardi {cosa}?'), 'guarda guardalo guardala guardali guardale guardaci controlla controllalo controllala dacci'),
    'dentro': (r"\bguard\w*|\bocchi\w*|\bved\w*|\bcontroll\w*|\bmano\b|\binfil\w*|\bfrug\w*|\bapr\w*", ('Vuoi che ci guardi dentro?', 'Ci guardo dentro?', 'Allora ci guardo dentro?'), 'guarda guardaci guardalo controlla controllalo aprilo apri'),
    'sotto': (r"\bsotto\b|\bspost\w*|\bsollev\w*|\balza\w*", ('Vuoi che ci guardi sotto?', 'Ci guardo sotto?', 'Allora guardo sotto?'), 'guarda guardaci spostala sposta alzala alza sollevala'),
    'apri': (r"\bapr\w*|\bspalanc\w*|\bforz\w*|\bdentro\b|\binterno\b", ('Vuoi che {p} apra?', '{p} apro?', 'Allora {p} apro?', 'Vuoi che provi ad aprirl{o}?'), 'apri aprilo aprila aprili aprile provaci'),
    'nasconditi': (r"\bnascond\w*|\binfil\w*|\bentra\w*|\bdentro\b|\brintan\w*|\bchiudi\w*", ('Vuoi che ci entri?', 'Ci entro?', 'Allora ci entro?'), 'nasconditi entra entraci infilati'),
    'spara': (r"\bspar\w*|\bcolp\w*|\bpistol\w*|\bfuoco\b", ('Vuoi che spari?', 'Sparo?', 'Allora sparo?'), 'spara sparagli sparaci sparale'),
    'accendi': (r"\baccend\w*|\bavvi\w*|\bfunzion\w*|\bpart(?:ire|e)\b", ('Vuoi che {p} accenda?', 'Vuoi che provi ad accenderl{o}?', '{p} accendo?'), 'accendi accendilo accendila provaci'),
    'bevi': (r"\bbev\w*|\bber[el]\w*|\bsors\w*|\bassaggi\w*", ('Vuoi che beva da lì?', 'Bevo?', 'Allora bevo?'), 'bevi bevilo bevine assaggia'),
    'gira': (r"\bgir[aio]\w*|\bvolt\w*|\bretro\b|\bdietro\b|\brovesc\w*|\bcapovolg\w*", ('Vuoi che {p} giri?', '{p} giro?', 'Allora {p} giro?'), 'gira giralo girala giratelo voltalo volta'),
    'premi': (r"\bprem\w*|\bschiacc\w*|\bpuls\w*|\btast\w*|\bpig(?:ia|i)\w*", ('Vuoi che {p} prema?', '{p} premo?', 'Allora premo?'), 'premi premilo schiaccia schiaccialo pigia pigialo'),
    'compra': (r"\bcompr\w*|\bprocur\w*|\bbibit\w*|\bbere\b|\bcaffe\b|\blattin\w*|\bsucc\w*", ('Vuoi che provi a comprarl{o}?', 'Ci provo?', 'Vuoi che ci provi?'), 'compra compralo comprala prendila prendilo provaci'),
    'curati': (r"\bcur\w*|\bcapsul\w*|\bmedic\w*|\brimett\w*|\bsesto\b", ('Vuoi che mi curi?', 'Mi curo?', 'Allora mi curo?'), 'curati usala medicati'),
    'cella': (r"\bcell\w*", ('Vuoi che ci entri?', 'Ci entro?', 'Vuoi che ci vada?'), 'entra entraci vacci guardaci controlla controllala'),
    'torna': (r"\btorn\w*|\bindietro\b|\bcentro\b|\bmezzo\b", ('Vuoi che torni indietro?', 'Torno indietro?'), 'torna vieni'),
    'salva': (r"\bsalv\w*|\bcolonnin\w*|\banell\w*", ('Vuoi che ci vada?', 'Ci vado?', 'Allora ci vado?'), 'vacci salva salviamo andiamo'),
}
VERBI.update(VERBI_NUOVI)   # quelli che nella prima stanza non ci sono
GENERICHE = ('Vuoi che lo faccia?', 'Lo faccio?', 'Vuoi che lo faccia io, adesso?', 'Quindi lo faccio?', 'Vuoi proprio che lo faccia?')   # quando il verbo non l'ha detto: nessun nome, nessun aiuto
CORNICI = ('Che faccio, {d}?', 'Quindi {d}?', '{D}, dici?', 'Dimmi tu: {d}?')   # "Lo apro?" da solo e' freddo: la stessa domanda, detta come la direbbe una persona. Sempre una cosa sola, da si' o no
RIPETI = ('La radio gracchia: va bene o no?', 'Non ti ho sentito bene. Va bene o no?', 'Era un sì? Dimmi va bene, oppure no.', 'Ti sento a pezzi. Dimmi va bene, oppure no.')
RIPETI_USCITA = ('La radio gracchia. Esco: va bene o no?', 'Non ti ho sentito bene. Esco, va bene o no?', 'Era un sì? Se devo uscire dimmi va bene.')
CHE_PARTE = ('Da che parte?', 'Sì, ma da che parte?', 'Da quale parte?')   # "esci", e le uscite sono piu' d'una
QUALE = ('Quale?', 'Sì, ma quale?', 'Quale, di preciso?')   # "avvicinati alla camera", e ce ne sono quattro
LASCIO = ('Va bene, lascio stare.', 'Ok, come non detto.', 'D\'accordo, non lo faccio.', 'Va bene, niente.', 'Ok, allora no.')

# "si'" detto per intero: la frase e' fatta TUTTA di queste parole e ce n'e' almeno una della prima fila
SI = set("si sii siii certo certamente ok okay okey fallo fai vai procedi volentieri assolutamente esatto perfetto sissignora sissignore confermo".split())
SI_LUNGHI = re.compile(r"\b(?:va bene|d' ?accordo|direi di si|di sicuro|si signora|come no|ti ho detto di si|dico di si)\b")
CONTORNO = set("e eh ah oh beh ma rio dai pure adesso ora subito forza su grazie per favore piacere tranquilla allora io lo la li le sicuro".split())
# non sono un si', anche se le parole ci somigliano: "e' sicuro?" e "e' certo" chiedono, "ma vai!" e' un no, "lo prendi" racconta. Il riconoscitore perde spesso il punto di domanda
NON_SI = re.compile(r"\bma (?:va|vai)\b(?! bene)|^(?:(?:e|eh|ma|allora|rio) )*(?:(?:lo|la|li|le|ci|ne|gli) |l' ?)\w+[ai]\b")
IRONICO = re.compile(r"\b(?:si|certo|ok|okay|va bene)\b.*\bcome no\b")   # "si', come no" di solito vuol dire il contrario: si richiede. "Come no" da solo e' un si'
SI_SEMPLICE = set("si sii siii ok okay okey @".split())   # con il punto di domanda ("Si'?", "Ok?") puo' essere un si' detto in su: si richiede. "Certo?", "Procedi?" sono domande
MEZZO_SI = {'ah si', 'oh si', 'sicuro', 'buona idea', 'ottima idea', 'bella idea', 'di certo'}
NO = re.compile(r"(?:(?:eh|ma|ah|oh|rio|beh) )*(?:no+|nono|non|mo)(?: (?:no|grazie|rio|dai|aspetta|ancora|adesso|ora|lo|la|farlo|importa|serve|lascia|stare|perdere|sta|meglio|niente|per|fermati|ferma|resta|li))*|(?:meglio di no|lascia (?:stare|perdere)|niente|anzi no|(?:certo |direi )(?:che|di) no|(?:ma )?sei matta no|macche|fermati|ferma|aspetta)")
STORPIATO = re.compile(r"(?:(?:e |eh |ah |oh )?(?:c|s|ci|chi|se|sie|siia|ssi|zi|shi|sho|sci|sea|cy|si e|si a)(?: (?:e|si|c|vi|va|vai|be|bbye|bai|i|ci|a|o))*|sirici|si[a-z]{1,2}|o ?(?:key|kei|kay|k|day|dei|pay|chi|che)|oh? chei|occhei|okei|magari|(?:ma |eh |e |si )?dai|eh magari|ma si)")
C_CHIARA = 0.95
# Dopo una domanda di Rio questi, detti da soli, sono si' (partite del 26 e 31/12: 24 "Si'?" su 24). "Si'?" e' anche come il gioco scrive un si' di cui non e' sicuro. Dove l'uscita e' senza ritorno si richiede ancora
SI_CHIESTO = re.compile(r"(?:(?:si|sii|siii)(?: |$))+")
SI_STORTO = re.compile(r"(?:(?:eh|ah|oh) )?(?:s|c|se|sh|sho|shi|sie|sii|siia|ssi|cy|si e|si a)(?: (?:va|vai|be|si))?")
ESCI_O_SI = {'eh si', 'e si', 'esci', 'e sci', 'eh sci'}   # con il punto di domanda: per il gioco il suono e' uguale. Dopo "Esco?" vuol dire si' in tutti e due i casi, dopo un'altra domanda si richiede
# Da qui di la' non si torna: (scena, scena dove porta) -> flag con cui vale (vuoto = sempre). Ricavato da "uscite" e "altri_cambi_di_scena" di stanza.json: di la' nessuna porta riporta qui. Prima di queste, e solo di queste, Rio chiede
SENZA_RITORNO = {(13, 61): ((204, False),),   # la prima volta: la Security Room si riapre solo piu' avanti
                 (61, 62): (), (23, 14): (), (77, 22): (), (78, 79): (), (37, 94): (), (94, 37): ()}   # le ultime due: fase finale, a tempo
# "esci dalla stanza", "torna in corridoio" con parole che nell'elenco non ci sono tutte. Solo la frase intera: "se usciamo da qui...", "usciamo insieme" non lo sono
_CORRIDOIO = r"(?:(?:nel|in|al|sul|verso il|fino al|un) corridoio)"
_DA_QUI = r"(?:dalla stanza|da questa stanza|dalla camera|da questa camera|da qui|di qui|da qua|di qua)"
USCITA_DETTA = re.compile(r"(?:(?:ok|okay|va bene|allora|dai|rio|su|forza|adesso|ora|senti|per favore|si) )*(?:(?:esci|essci|esce|usciamo)(?: fuori)? (?:%s|%s)|essci|(?:vai|va|andiamo|torna|torniamo|ritorna|vai va)(?: fuori)? %s)(?: (?:%s|e|attorno|torna|vai|va|rio|dai|su|adesso|ora|subito|per favore|forza))*" % (_DA_QUI, _CORRIDOIO, _CORRIDOIO, _CORRIDOIO))
ESCE = set("esci usciamo andiamo apri aprila".split())
ESCE_CONTORNO = set("via in nel corridoio dalla dal da questa stanza porta di qui fuori".split())   # "fuori" da solo non basta: spesso e' "fuori?"


def _verbo(e):
    """'leggi il giornale' -> 'leggi'; None se la voce non e' fra quelle dell'elenco"""
    if not e or e not in S.AZIONI:
        return None
    if 'cella' in e:
        return 'cella'
    if e == 'vai in mezzo alla stanza':
        return 'torna'
    if 'salvataggio' in e:
        return 'salva'
    if 'sportello' in e:
        return 'dentro'
    v = S.ORDINE_DI[e][1]
    return v if v in VERBI else None


def domanda(e, frase, recenti, caso, poi=False):
    """La domanda per l'ordine e (voce di S.AZIONI o None), dopo che lui ha detto frase. recenti = le ultime cose dette da Rio."""
    n, v = norma(frase), _verbo(e)
    if not v or not re.search(VERBI[v][0], n):
        scelte = GENERICHE[:2] + GENERICHE[-1:] if poi else GENERICHE
    else:
        cosa = S.ORDINE_DI[e][0]
        nominata = {c['id'] for c in Stanza.cose_in(frase)}
        lei, loro = cosa in S.FEMMINILI, v == 'leggi' and cosa == 'rapporto' and re.search(r"\bfogli\b|\bdocumenti\b", n)
        if v == 'compra':
            lei = not re.search(r"\bcaffe\b|\bsucc\w*", n)
        if v in ('apri', 'premi'):
            lei = False
        p = 'li' if loro else 'la' if lei else 'lo'
        nomi = {'rivista': 'la rivista', 'giornale': 'il giornale', 'rapporto': 'quei fogli' if loro else 'il rapporto', 'bicchiere': 'quel bicchiere', 'quaderno': 'il quaderno', 'appunto': 'quel foglio' if re.search(r"\bfogl", n) else 'l\'appunto', 'computer': 'quel computer'}
        p, nomi = articolo_e_nome(cosa, p, nomi)   # nelle altre stanze i nomi vengono dal pacchetto
        m = next((re.search(r"\b(gli|i|quei|quegli|dei|degli|ai|agli|le|quelle|delle|alle) (?:\w+ )?(?:%s)" % c['parole'], n) for c in S.COSE if c['id'] == cosa), None) if S.SCENA != 13 else None
        if m:   # "leggi gli opuscoli" - "Li leggo?"
            p = 'le' if m.group(1)[-1] == 'e' else 'li'
        elif S.SCENA != 13 and p in ('li', 'le') and any(c['id'] == cosa and re.search(r"\b(?:il|lo|la|l|quel|quell[oa]?|al|all[oa]?|del|dell[oa]?|sul|sull[oa]?)\b[' ]*(?:\w+ )?(?:%s)" % c['parole'], n) for c in S.COSE):   # "il quadro elettrico", uno di due: "Lo guardo?"
            p = {'li': 'lo', 'le': 'la'}[p]
        scelte = [x.replace('{p}', p).replace('{o}', p[1]).replace('{cosa}', nomi.get(cosa, '')) for x in VERBI[v][1] if '{cosa}' not in x or cosa in nomi and cosa in nominata and (S.SCENA == 13 or norma(nomi[cosa]).split()[-1][:5] in n)]   # "osserva la scatola bianca" non diventa "vuoi che guardi la cassaforte?"
        if v == 'curati' and 'capsul' in n:
            scelte = ['Vuoi che la usi?', 'La uso?', 'Allora la uso?']
        if v == 'compra' and not re.search(r"\bbibit\w*|\bcaffe\b|\blattin\w*|\bsucc\w*", n):
            scelte = scelte[1:]
    scelte = [x[0].upper() + x[1:] for x in scelte]
    if scelte[0] != GENERICHE[0]:
        nude = [x for x in scelte if not re.match(r'(?:Vuoi|Allora)\b', x)]
        scelte = [x for x in scelte if x not in nude] + [c.replace('{d}', x[0].lower() + x[1:-1]).replace('{D}', x[:-1]) for x in nude[:1] for c in CORNICI]
    if poi:
        scelte = list(dict.fromkeys('E adesso ' + x[0].lower() + x[1:] for x in (re.sub(r'^(?:Allora|Quindi),? ', '', x) for x in scelte)))
    inizio = lambda x: re.sub(r'^E adesso ', '', x).split()[0].lower()
    usati = {inizio(x) for x in recenti if x}
    return caso.choice([x for x in scelte if x not in recenti and inizio(x) not in usati] or [x for x in scelte if x not in recenti] or [x for x in scelte if x != recenti[-1]])


# Quando nessuna risposta del modello passa i controlli: una frase scritta qui, adatta a che cosa ha chiesto lui. Prima usciva sempre la battuta registrata 8665 ("Non puo' aspettare un po'?"), che non c'entra quasi mai.
# Non affermano niente, non nominano niente e non rimproverano. Di se' Rio sa tutto: li' non dice "non lo so", prende tempo
DI_LEI = re.compile(r"\b(?:tu|te|ti|tuo|tua|tuoi|tue|sei|hai|eri|avevi|stai|vuoi|puoi|fai|vai|sai|dormi|mangi|bevi|leggi|pensi|credi|vivi|abiti|lavori|conosci|\w{3,}(?:avi|evi|ivi|erai|irai|eresti|iresti))\b")
RISERVE = ((re.compile(r"\bdi chi\b"), ('Di chi, non lo so.', 'Non saprei dirti di chi.')), (re.compile(r"\bdove\b"), ('Dove, non lo so.', 'Non saprei dirti dove.')),
           (re.compile(r"\b(?:quando|che (?:ora|ore|giorno)|quant[oaie])\b"), ('Di preciso non lo so.', 'Così di preciso non saprei.')), (re.compile(r"\bperche\b"), ('Bella domanda. Non lo so.', 'Vorrei saperlo anch\'io.')),
           (re.compile(''), ('Non lo so, davvero.', 'Su questo non so che dirti.', 'Mah. Non saprei.')))
RISERVE_SUE = ('Aspetta, fammi pensare.', 'Uhm, ci devo pensare.', 'Adesso così non mi viene. Dopo te lo dico.')
RISERVE_PARERE = ('Mah. Ci devo pensare.', 'Non saprei, davvero.', 'Mah. Tu che dici?')
RISERVE_CARTA = ('Che cosa c\'è scritto non lo so.', 'Non so che cosa dice.', 'Boh, non so che cosa c\'è scritto.')


def riserva(chiave, frase, recenti, caso, letta=None, delicato=False):
    """'' = resta la battuta registrata di quella chiave (segreti, cose private, soluzioni, ordini, saluti). letta = la carta di cui si parla l'ha gia' letta? (None = non si parla di carte)"""
    if chiave not in ('domanda', 'parere'):
        return ''
    n = norma(frase)
    if delicato:
        scelte = ('Ti ascolto.', 'Sono qui.')
    elif letta is not None and re.search(r"\bhai (?:gia |poi |mai )?(?:lett|sfogliat)\w*", n):
        scelte = ('Sì, quello sì.', 'Sì, già fatto.') if letta else ('No, non ancora.', 'Ancora no.')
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
    """'Esci' dove le uscite sono piu' d'una (controlli.uscita_vaga). viste = le voci d'elenco delle uscite che ha gia' visto ("vai alla saracinesca quattro"): si nominano solo quelle, da due a tre; una sola sarebbe un suggerimento.
       Non e' una domanda da si' o no: chi la fa non mette niente in sospeso, e un "si'" da solo non fa partire niente."""
    d = caso.choice([x for x in CHE_PARTE if x not in recenti] or list(CHE_PARTE))
    nomi = [re.sub(r'^vai ', '', v) for v in viste]
    if not 2 <= len(nomi) <= 3:
        return d
    t = ', '.join(nomi[:-1]) + ' o ' + nomi[-1]
    return d + ' ' + t[0].upper() + t[1:] + '?'


def risposta(frase, attese, uscita=False, sicurezza=0.0, creduto=False):
    """Dopo una domanda di conferma: 'si' (esplicito, per intero), 'no', 'dubbio' (un si' storpiato o detto a mezza bocca: si richiede), None (e' un'altra frase). attese = voce in sospeso.
       "C." scritto con sicurezza quasi piena e' un "si'" detto chiaro: il riconoscitore scrive la lettera inglese, che si pronuncia proprio cosi' (succede con la voce vera dell'utente). Su 360 rumori e musiche non e' mai uscito.
       creduto = Rio ha chiesto e si puo' tornare indietro: anche "Si'?", "Sho", "Se vai" detti da soli valgono si'."""
    n = norma(frase)
    if not n:
        return None
    if uscita and '?' in frase and n in ESCI_O_SI:
        return 'si'
    if creduto and (SI_CHIESTO.fullmatch(n) if '?' in frase else SI_STORTO.fullmatch(n)):
        return 'si'
    eco = set((VERBI[_verbo(attese)][2] if _verbo(attese) else '').split()) | (ESCE if uscita else set())
    t = SI_LUNGHI.sub(' @ ', n)
    w = t.replace("'", ' ').split()
    buona = lambda x: x == '@' or x in SI or x in eco or len(x) >= 5 and (re.search(r'l[oaie]$', x) or not ALTRO_VERBO.search(x)) and any(len(y) >= 5 and distanza(x, y) <= 1 for y in eco)
    contorno = CONTORNO | ESCE_CONTORNO if uscita else CONTORNO
    if IRONICO.search(n):
        return 'dubbio'
    if n in MEZZO_SI and '?' not in frase:
        return 'dubbio'
    if any(buona(x) for x in w) and all(buona(x) or x in contorno for x in w) and not re.search(r'\bè', frase.lower()) and not NON_SI.search(n):
        return 'si' if '?' not in frase else 'dubbio' if all(x in SI_SEMPLICE or x in contorno for x in w) else None
    if n == 'c' and sicurezza >= C_CHIARA:
        return 'si'
    if NO.fullmatch(n) or len(w) <= 5 and w[-1] == 'no':
        return 'no'
    if STORPIATO.fullmatch(n) and not (n in ('chi', 'ci', 'se', 'che') and '?' in frase):
        return 'dubbio'
    return None
