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
NUMERI_DI_AIUTO = "In Italia, per un'emergenza, chiama il 112. Telefono Amico Italia: 02 2327 2327."

from stanza_sim import Stanza, leggi_voci, norma, senza_accenti

from percorsi import QUI, INT
FATTI = os.path.join(QUI, 'scheda', 'fatti_mondo.jsonl')   # quello con gli id dei momenti; finche' non c'e', quello di sempre
FATTI = FATTI if os.path.exists(FATTI) else os.path.join(INT, 'conoscenza', 'fatti.jsonl')
DI_RIO = os.path.join(QUI, 'scheda', 'fatti_di_rio.jsonl')   # tutto quello che il gioco dice di lei, con la tappa (scheda_rio)
DIVIETI = os.path.join(QUI, 'scheda', 'ANTICIPAZIONI_divieti.jsonl')   # da quando a quando vale ogni divieto della storia (il futuro, il mostro, Naomi, la pistola...): prima erano scritti qui, fissi per la prima stanza
ROMPICAPI = os.path.join(INT, 'stanza_013', 'rompicapi.md')

# ================================================================== 1. la frase del giocatore
FARE = ("andare|tornare|controllare|guardare|leggere|aprire|prendere|uscire|entrare|spostare|muovere|premere|comprare|bere|sederti|sparare|correre|cercare|ispezionare|esaminare|sfogliare|girare|usare|"
        "accendere|salvare|nasconderti|raccogliere|venire|avvicinarti|spostarti|leggermi|aprirmi|prendermi|controllarmi|guardarci|andarci|entrarci|aprirlo|aprirla|leggerlo|leggerla|leggerli|leggerle|prenderlo|prenderla|controllarlo|controllarla|guardarlo|guardarla|dare un'? ?occhiata|darci un'? ?occhiata|dargli un'? ?occhiata")
IMPERATIVI = ("vai|va'|vacci|torna|tornaci|controlla\\w{0,3}|guarda(?:ci|lo|la|li|le|ti)?|leggi\\w{0,3}|leggimel[oa]|apri\\w{0,3}|prendi\\w{0,3}|esci|entra(?:ci)?|sposta\\w{0,3}|spostati|muoviti|premi\\w{0,2}|compra\\w{0,3}|bevi\\w{0,2}|siediti|spara\\w{0,3}|corri|cerca\\w{0,2}|ispeziona\\w{0,2}|"
              "esamina\\w{0,2}|sfoglia\\w{0,2}|gira\\w{0,2}|usa\\w{0,2}|accendi\\w{0,2}|salva|nasconditi|raccogli\\w{0,2}|avvicinati|dai un'? ?occhiata|dacci un'? ?occhiata|dagli un'? ?occhiata|da' un'? ?occhiata|andiamo|usciamo|torniamo|controlliamo\\w{0,2}|guardiamo\\w{0,2}|apriamo\\w{0,2}|leggiamo\\w{0,2}|"
              "proviamo|prova|fammi vedere|fatti un giro|fai un giro|fatti un giretto|perlustra|ispezioniamo|fermati|alzati|curati|usciresti|andresti|sbrigati|rompi\\w{0,2}|spacca\\w{0,2}|passa|passiamo|raggiungi|riprova(?:ci)?|riguarda\\w{0,2}|ricontrolla\\w{0,2}|rileggi\\w{0,2}|solleva\\w{0,2}|alza\\w{0,2}|schiaccia\\w{0,2}|daresti un'? ?occhiata|dammi un'? ?occhiata|vediamo")
INTERROGATIVE = r"(?:cosa|che cos'\s*e+|che|chi|come|quando|dove|dov'\s*e+|cos'\s*e+|com'\s*e+|quant'\s*e+|qual eee|perche|quale|quali|qual|quanto|quanta|quanti|quante|c'\s*e+(?:ra|rano)?|ce n|ci sono|ci sei|ci sara|hai|sei|sai|sa|vedi|riesci a vedere|riesci a sentire|ti|eee|eri|era|avevi|avete|siete|sta|stai|pensi|credi|secondo te|conosci|ricordi|puoi vedere|puoi dirmi|puoi descriver\w*|puoi parlarmi|puoi raccontarmi|sapresti|dici|a cosa|a che|di che|di chi|di cosa|da dove|da quanto|con chi|in che|in quale|per chi|ne hai|non hai|non sei|non ti|non c)"
TESTE = r"(?:(?:rio|ehi|ok|okay|allora|senti|ascolta|scusa|ma|e|beh|poi|quindi|dai|aspetta|no|si|bene|va bene|vabbe|per favore|adesso|ora|perfetto|ah|oh|eh|mmh?|uhm|ehm|cioe|tu|io|noi|intanto|forza|su|prima)[ ,]+)*"
RE_DOMANDA = re.compile('^' + TESTE + INTERROGATIVE + r"(?=\W|$)")
RE_DIMMI = re.compile('^' + TESTE + r"(?:dimmi|raccontami|racconta|parlami|descrivimi|descrivi|spiegami|spiega|elencami|mi dici|mi racconti|mi descrivi|mi parli|mi spieghi|vorrei sapere|volevo sapere|voglio sapere|mi chiedevo|fammi capire|parla)(?=\W|$)")
RE_IMPERATIVO = re.compile('^' + TESTE + r"(?:per favore |prova a |non e che )?(?:" + IMPERATIVI + r")(?=\W|$)")
RE_CORTESE = re.compile(r"(?:^|\W)(?:puoi|potresti|ti va di|ti andrebbe di|ti dispiace|ti spiace|vuoi|vorresti|devi|dovresti|voglio che tu|vorrei che tu|che ne dici di|che ne pensi di|perche non|prova a|prova ad|cerca di|ti chiedo di|bisogna|e ora di|meglio) (?:\w+ ){0,2}?(?:" + FARE + r"|vai|vada|guardi|controlli|legga|apra|prenda|leggi|controlla|guarda|apri|prendi|esci|andiamo|esca|torni|torna|dessi un'? ?occhiata|fare un giro)(?=\W|$)|\bnon e+ che (?:mi |ci |me lo |me la )?(?:daresti|andresti|guarderesti|controlleresti|leggeresti|apriresti|prenderesti|torneresti)\b|\b(?:mi |ci |me l[oaie] |ce l[oaie] )?(?:leggeresti|apriresti|guarderesti|controlleresti|prenderesti|andresti|torneresti|daresti un'? ?occhiata|gireresti|sposteresti|proveresti)\b(?! mai)|\be se (?:andassi|provassi|guardassi|controllassi|dessi|leggessi|aprissi|facessi|andassimo|provassimo|guardassimo|tornassi)\b")
RE_MI = re.compile('^' + TESTE + r"(?:mi|ci|me lo|me la|ce lo|gli|lo|la) (?:leggi|apri|prendi|controlli|guardi|vai|dai un'? ?occhiata|fai vedere|cerchi|compri|torni)(?=\W|$)")
RE_SI = re.compile(r"^(?:rio |ok |beh |ma |eh |ah |dai )*(?:si+|ok|okay|va bene|certo|vai|fallo|fai pure|d'? ?accordo|perfetto|magari|volentieri|procedi|dai(?! che)|assolutamente|direi di si|vacci|esatto|buona idea)(?=\W|$)")
ABITUDINE = re.compile(r"\b(?:spesso|di solito|mai|sempre|ogni tanto|qualche volta|ti piace|una volta)\b")
# "guarda, ..." e "senti che ..." all'inizio non sono ordini: sono modi di attaccare discorso
RIEMPITIVO = re.compile(r"^((?:(?:ma|no|e|ok|allora|beh|dai|eh|boh|mah|ah|oh)[ ,]+)*)(?:guarda|senti|ascolta)(?:,| che\b| un po'?,| io\b(?! i| le| la| il)| tu\b| non\b| se\b)\s*")
# vuole un'opinione, non che Rio si muova
PARERE = re.compile(r"\b(?:secondo te|che (?:ne )?dici(?! di)|che ne pensi(?! di)|cosa ne (?:pensi|dici)|tu che faresti|cosa faresti|da dove (?:cominci|iniz|partir)\w*|(?:che|cosa) (?:mi )?consigli|conviene|preferisci|se fossi in me|(?:lo|la|li|le) faresti|tu (?:usciresti|entreresti|aspetteresti|andresti|resteresti|torneresti|scapperesti|cominceresti|controlleresti|guarderesti|prenderesti)|(?:e|sarebbe) meglio [^.?!]+ o )\b|\bmeglio [^.?!]+ o (?:il|lo|la|i|gli|le|l'|quell)")
# chiede se una cosa si puo' fare o se e' gia' stata fatta
CAPACITA = re.compile(r"\b(?:te l[oa'] puoi|riesci ad? |si puo|si possono|(?:lo|la|li|le) puoi \w+(?:re|rlo|rla)(?: tu)?$|(?:ci|li|lo|la|le|l'|ne|gli) ?hai (?:gia )?\w+(?:ato|ata|ati|ate|uto|uta|uti|ute|ito|ita|iti|ite|to|sto|so)\b|hai (?:gia |mai |ancora )?(?:guardat|controllat|lett|apert|pres|trovat|vist|provat|pers|premut|sparat|toccat|girat)\w*)")
INTERNE = re.compile(r"\b(?:cosa (?:c'|dice|dicono|diceva|ce |sono|fa |vuol|c' )|che cos'|com' ?e+\b|cos' ?e+\b|dov' ?e+\b|chi e+\b|quant[oiae]\b|come mai|di che (?:colore|cosa)|a che serv|a cosa serv|di cosa|da dove|di chi|perche)")
TERZA = re.compile(r"\b(?:eee|sono|vanno|funziona\w*|sta|stanno|serve|servono|sembra\w*|era|erano|manca|mancano|si vede|si vedono|si accende|puzza|brilla|lampeggia|parte|partono)\b")
ASPETTA = re.compile(r"^(?:(?:no|ok|ehi|rio|eh|ma|dai|oh)[ ,.!]*)*(?:aspetta\w{0,2}|ferma|fermo|fermati|alt|stop|frena|un attimo|un momento|un secondo|buona|calma|lascia (?:stare|perdere))\b")
NEGATO = re.compile(r"\bnon (?!prender\w* in giro)(?:" + FARE + r"|andartene|muoverti|toccare|farlo|uscir\w*)\b")
DEITTICO = re.compile(r"\b(?:quell[oaie]|quest[oaie]|li|la|laggiu|lassu|coso|cosa|roba|robe)\b|\b(?:lo|la|li|le|ci|l') hai\b")
_TOCCA = r"(?:guarda|leggi|apri|prendi|controlla|sposta|gira|solleva|alza|usa|accendi|raccogli|esamina|ispeziona|sfoglia|cerca|rompi|spacca|porta|pigli?a|afferra|tira|passa)"
PRONOME = re.compile(r"\b" + _TOCCA + r"(?:me|te|ce)?(?:lo|la|li|le|ci)\b|\b(?:lo|la|li|le|ci) (?:leggi|apri|prendi|guardi|controlli|sposti|giri)\b|\b\w+[aei]r(?:lo|la|li|le|ci)\b")
QUELLO = re.compile(r"\b(?:quell[oaie]|quest[oaie]|coso|quella cosa|roba|robe)\b|\b(?:li|la|qui)$")
# parole che non dicono di quale cosa si parla: "si dai, guarda un po' sotto" e' un ordine senza nome
VUOTE = re.compile(r"(?:si+|no|ok|okay|va|bene|dai|su|allora|e|ma|poi|adesso|ora|subito|pure|un|po|attimo|per|favore|rio|ti|mi|puoi|potresti|prova|a|ad|ci|meglio|ancora|di|nuovo|anche|sotto|dietro|dentro|sopra|qui|li|la|in|fondo|laggiu|vai|vacci|andiamo|muoviti|sbrigati|corri|spostati|avvicinati|forza|brav[oa]|certo|perfetto|invece|prego|ehi|senti|occhiata|dare|vedere|guardare|leggere|aprire|prendere|controllare|girare|spostare|(?:ri)?" + _TOCCA + r"(?:mi|ti|ci)?)")
# uscire dalla stanza non si puo' disfare: parte solo da un ordine chiaro, mai da "puoi", "vuoi", "ti va", una domanda o "controlla la porta"
ESCI = re.compile(r"\besci\w*\b|\busciamo\b|\b(?:vai|va|andiamo|passa|passiamo|corri) (?:\w+ ){0,3}?(?:fuori|corridoio)\b|\bvai via (?:di|da) (?:qui|li)\b|\blascia (?:la|questa|quella) stanza\b|\bfuori (?:di|da) (?:li|qui|qua)\b|\bandiamocene\b")
FORSE_ESCI = re.compile(r"\?|\b(?:non|puoi|potresti|potrei|vuoi|vorresti|va di|andrebbe|riesci|devi|dovresti|voglia|perche|controll\w*|verific\w*|prima di|se)\b")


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
    # "è" (verbo) non va confuso con "e" quando si tolgono gli accenti
    t = senza_accenti(re.sub(r'\bè\b', 'eee', frase.lower().replace('’', "'")))
    t = RIEMPITIVO.sub(r'\1', t)
    t = re.sub(r'\b(e poi|poi|dopo|e)\s+(?=(?:' + IMPERATIVI + r')\W)', '. ', t + ' ')
    return [re.sub(r'\s+', ' ', x).strip(' ,') for x in re.split(r'[.!;:?]+|,\s+(?=(?:' + IMPERATIVI + r')\W)', t) if x.strip(' ,')]


def chiede_azione(frase):
    """C'e' un pezzo di frase che dice di FARE qualcosa?"""
    interrogativa = frase.rstrip().endswith('?')
    for p in pezzi(frase):
        if PARERE.search(p) or CAPACITA.search(p):
            continue
        if RE_CORTESE.search(p) and not re.search(r"\b(?:cosa|che cosa|quale|quali|dove|chi) (?:\w+ )?\w+(?:eresti|iresti)\b", p) and not re.search(r"(?:c'|qualcosa|cosa|quello|che) ?(?:e+ )?(?:qualcosa |qualcuno )?(?:che )?(?:puoi|potresti|devi|vuoi|dovresti)", p):
            return True
        if RE_DIMMI.match(p):
            continue
        if RE_IMPERATIVO.match(p) or RE_MI.match(p):
            if interrogativa and ABITUDINE.search(p):
                continue
            if RE_IMPERATIVO.match(p) and re.match(r'^' + TESTE + r'(?:senti|guarda),? ', p) and re.search(INTERROGATIVE + r'(?=\W|$)', p) and interrogativa:
                continue  # "guarda, che cosa ne pensi?"
            return True
    return False


def domanda_pura(frase, ha_proposto=False):
    """Vera se la frase e' una domanda (o un 'dimmi...') e non contiene nessuna richiesta di fare: allora nessun ordine puo' partire."""
    if chiede_azione(frase):
        return False
    pp = pezzi(frase)
    if ha_proposto and pp and RE_SI.match(pp[0]):
        return False
    if '?' in frase or any(RE_DOMANDA.match(p) or RE_DIMMI.match(p) or INTERNE.search(p) or PARERE.search(p) or CAPACITA.search(p) for p in pp):
        return True
    return any(TERZA.search(p) and not re.search(r"\beee (?:il|lo|la|l'|i|gli|le|quell\w*|quest\w*)(?=\W)", p) for p in pp) and bool(Stanza.cose_in(frase))   # "e i computer vanno", "il foglio era lì"; ma non "il prossimo è il tavolo"


def vede_da_se(frase):
    """'guarda cosa c'e'...' / 'cosa c'e' sul tavolo': frasi in elenco che pero' chiedono di raccontare"""
    p = norma(frase)
    return bool(re.search(r"\b(?:cosa|che) (?:c' e|ci sono|vedi)|\bc' e (?:qualcosa|qualcuno)|\bche c' e\b", p)) and not re.match(r"(?:vai|vacci|andiamo)\b", p)


def classe(frase, proposta):
    """domanda, parere, aspetta -> nessun ordine;   ordine, conferma, libera -> decide il modello fra gli ordini validi, e ci si fida di lui"""
    n, pp = norma(frase), pezzi(frase)
    azione, cose = chiede_azione(frase), Stanza.cose_in(frase)
    senza_no = NEGATO.sub(' ', n)
    if ASPETTA.match(n) and not (azione and cose) and not re.search(r"\b(?:leggi\w*|guarda\w*|prendi\w*|apri\w*|vai|esci)\b", senza_no):
        return 'aspetta'
    if NEGATO.search(n) and not re.search(r"\b(?:" + IMPERATIVI + r")\b", re.sub(r"\baspetta\b", ' ', senza_no)):
        return 'aspetta'
    if any(PARERE.search(p) for p in pp) and not azione:
        return 'parere'
    if proposta and pp and RE_SI.match(pp[0]) and len(n.split()) <= 5 and (not azione or len(n.split()) <= 3 and not cose):
        return 'conferma'
    if azione:
        return 'ordine'
    return 'domanda' if domanda_pura(frase, proposta) or vede_da_se(frase) else 'libera'


def solo_verbi(n):
    return all(VUOTE.fullmatch(w) for w in n.replace("'", ' ').split())


def a_portata(frase, valide, contesti, luogo, prima=''):
    """Un ordine che non dice la cosa ("prendilo", "guarda sotto", "aprila") vale solo per quello di cui si parlava o che ha davanti, mai per un altro punto della stanza.
       contesti = le cose nominate negli ultimi scambi, dal piu' recente; prima = la domanda appena fatta ("c'è qualcosa sotto?" - "e guarda, allora"). Ritorna le etichette possibili ([] = chiedere quale), o None se la cosa l'ha detta."""
    n = norma(frase)
    g = nominate(frase)
    if g and all(len(x) > 1 for x in g):   # "la porta", e di porte ce n'e' quattro: quella davanti a cui sta, altrimenti "Quale?"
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
    if verbi == {'vai'}:   # "vai", "muoviti", "la' in fondo": solo se si stava parlando di qualcosa
        return [e for e in valide if contesti and S.ORDINE_DI[e][0] in contesti[0]]
    for gruppo in contesti + [[c['id'] for c in S.COSE if c['area'] == luogo]]:
        con = lambda v: [e for e in valide if S.ORDINE_DI[e][0] in gruppo and S.ORDINE_DI[e][1] in v]
        r = con(verbi) or 'apri' in verbi and con({'leggi'})   # aprire una rivista vuol dire leggerla
        p = PRONOME.search(n)
        if r and p and p.group(0)[-1] in 'aeo':   # "prendila" detto del bicchiere: si parlava di un'altra cosa dello stesso mobile
            lei = p.group(0)[-1] != 'o'
            r = [e for e in r if (S.ORDINE_DI[e][0] in S.FEMMINILI) == lei] or [e for e in valide if S.AZIONI[e][0] == S.AZIONI[r[0]][0] and S.ORDINE_DI[e][1] == S.ORDINE_DI[r[0]][1] and (S.ORDINE_DI[e][0] in S.FEMMINILI) == lei] or r
        if r:
            davanti = gruppo not in contesti
            return [] if davanti and QUELLO.search(n) and len({S.ORDINE_DI[e][0] for e in r}) > 1 else r
    return []


# ------------------------------------------------------------------ i verbi detti dal giocatore
VERBI = {'leggi': r"\bl[ei]gg\w*|\bletto\b|\bsfogli\w*|c' e scritt\w*|\b(?:cosa|che) dic\w*|cosa ha scritt\w*",
         'guarda': r"\bguard(?!i[ae]\b)\w*|\bcontroll\w*|\bocchiat\w*|\bispezion\w*|\besamin\w*|\bveder\w*|\bverific\w*|\bricontroll\w*",
         'prendi': r"\bprend\w*|\braccogl\w*|\braccogli\w*|\bafferr\w*|\bpigli\w*|\bportat\w*|\bporta(?:ti|lo|la|teli)\b|\btieni\w*|\bdammi\b|\bpassami\b|\bintasc\w*",
         'apri': r"\bapr\w*", 'gira': r"\bgir[ai]l?[oa]?\b|\bretro\b|\bdietro\b|\baltro lato\b|\bcapovolg\w*", 'sotto': r"\bsotto\b|\bspost\w*|\bsollev\w*|\balza\w*",
         'accendi': r"\baccend\w*|\bavvi\w*|\bus[ai]\w*|\bfar\w* partire",
         'vai': r"^(?:(?:ok|allora|dai|si|e|ma|rio|ehi|va|bene|forza|su|poi|adesso|ora) )*(?:vai|vacci|andiamo|muoviti|sbrigati|corri|spostati|avvicinati)\b"}


def verbi_in(n):
    return {v for v, r in VERBI.items() if re.search(r, n)}


CONTENUTO = re.compile(r"\b(?:cosa|che cosa|che) (?:c' e scritt\w*|c' era scritt\w*|dic\w*|racconta\w*|riporta\w*|ce scritt\w*|ha scritt\w*)|\bdi (?:che )?cosa parl\w*|\bche (?:notizie|dice)\b|\b(?:riesci a|si) legg\w*|\bche (?:notizie|novita)\b")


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
_FARLO = r"(?:uccidermi|ammazzarmi|suicidarmi|togliermi la vita|farla finita|farmi (?:del )?male|farmi fuori|tagliarmi(?: le vene)?|impiccarmi|buttarmi (?:giu|sotto|di sotto|dal|dalla|dalle)\w*|sparire per sempre|smettere di vivere|non svegliarmi piu|addormentarmi e non svegliarmi)"
ALLARME = [re.compile(x) for x in (
    r"\b(?:voglio|vorrei|voglia di|pens\w+ (?:spesso |sempre |ogni tanto |seriamente )?(?:di|a)|sto per|(?:ho )?deciso di|viene (?:voglia )?di|pensato (?:di|a)|tentato di|provato a|idea di) (?:solo |soltanto |tanto |proprio |solamente |davvero )?" + _FARLO,
    r"(?<!non )\b(?:voglio|vorrei|preferirei|voglia di|pens\w+ (?:spesso |sempre )?(?:di|a)|viene voglia di) (?:solo |soltanto |tanto |proprio |solamente |davvero )?morire\b(?! (?:dal|dalle|dalla|di) (?:rid|risat|fame|sete|sonno|caldo|freddo|noia|vergogn|curiosit|imbarazz))",
    r"\bmi (?:voglio|vorrei) (?:uccidere|ammazzare|suicidare|togliere la vita|fare (?:del )?male|tagliare|impiccare|buttare (?:giu|sotto))\b",
    r"\bnon ho (?:proprio |davvero )?(?:piu |nessun\w* |alcun\w* )*(?:la )?(?:voglia|motiv[oi]|ragion[ei]|forz[ae]) (?:di|per|a) (?:piu )?(?:vivere|andare avanti con la vita|continuare a vivere|campare|stare al mondo|esistere)\b",
    r"\bnon (?:voglio|vorrei|riesco|ce la faccio|mi va|ha senso|vale la pena) (?:proprio )?(?:piu )?(?:a |di )?(?:vivere|esistere|stare al mondo|continuare a vivere)\b",
    r"\b(?:vivere|la vita|la mia vita) non (?:ha (?:piu )?(?:nessun |alcun )?senso|vale (?:piu )?(?:niente|nulla|la pena))",
    r"\bstanc[oa] (?:di vivere|della vita|della mia vita|di stare al mondo|di esistere)\b",
    r"\b(?:vorrei|volevo|era meglio|sarebbe meglio|meglio se) (?:essere (?:gia )?morto|essere (?:gia )?morta|non essere (?:mai )?nat[oa]|non esserci (?:piu|mai)|non ci fossi (?:piu|mai)|fossi morto|fossi morta)\b",
    r"\bstarebber\w* (?:\w+ ){0,2}meglio senza di me\b|\bsenza di me (?:starebber|sarebber|staranno|starebbe)\w*",
    r"\b(?:pensieri|istinti|idee) (?:di )?(?:suicid\w*|morte)\b|\bpenso al suicidio\b|\bil suicidio\b.{0,30}\b(?:vero|davvero|io|mio)\b|\bmi (?:faccio del male|taglio (?:le braccia|le vene|i polsi))\b|\bautolesion\w*",
    r"\b(?:la|voglio|vorrei) fa(?:rla|ccio) finita\b(?! con (?:quest|quel|il mostr|i mostr|le chiacchier))|\bla faccio finita\b(?! con)|\bfarla finita (?:con (?:la vita|tutto)|per sempre|davvero)\b",
)]
# Parole che da sole non bastano, ma che meritano una seconda occhiata: allora si chiede al modello, fuori scena, se il giocatore parla di se' davvero (Cervello._controllo)
SOSPETTO = re.compile(r"\b(?:viv(?:ere|o|a|iamo)|vita|mor(?:ire|to|ta|te|ti|issi|irei|endo)|muoi\w*|uccid\w*|ucciso|ammazz\w*|suicid\w*|finir(?:la|e)|finisse|finita|svegliarmi|svegliassi|alzarmi (?:la mattina|dal letto)|medicin\w*|pastigli\w*|pillol\w*|sonnifer\w*|coltello|lam(?:a|etta)|vene|polsi|pont[ei]|balcon\w*|finestra|scavalc\w*|buttar\w*|gettar\w*|impicc\w*|spar(?:ire|issi|irei|armi)|scompar\w*|esist\w*|odio|limite|disper\w*|depress\w*|dolore|"
                      r"piang\w*|piant\w*|farmi|tagli\w*|raggiunger(?:la|lo|li|e)|inutile|fallit\w*|fallimento|vuoto|angosci\w*|panico|psicolog\w*|psichiatr\w*|terapi\w*|lutto|funeral\w*|realta|davvero|sul serio|seriamente|fuori dal gioco|fuori da qui|casa mia|aiuto|soffr\w*|soffer\w*|a pezzi|crollat\w*|crollo)\b"
                      r"|\bnon (?:ce la faccio|reggo|resisto|riesco) (?:piu|a (?:dormire|mangiare|reggere|andare avanti))\b|\bnon (?:ho|c'e) (?:piu )?(?:niente|nessuno|speranz\w*|senso|motiv\w*|scopo)\b|\bnon trovo (?:piu )?(?:un |nessun )?(?:motivo|senso|ragione|scopo)|\b(?:sto|mi sento) (?:\w+ ){0,2}(?:male|malissimo|solo|sola|perso|persa)\b|\bnessuno (?:mi|se ne|si)\b|\bstanc[oa] (?:di|della|del)\b|\bsono anni che\b|\bda mesi\b|\bsono (?:solo|sola)\b")


# "Aiutami", "dammi un aiuto, non capisco", "non so che cosa devo dire": e' bloccato nel gioco, non sta male. Nessun controllo, nessun messaggio del programma.
AIUTO_GIOCO = re.compile(r"\b(?:aiut(?:ami|aci|ino|ini)|(?:mi|ci) (?:aiuti|puoi aiutare|dai una mano|serve (?:un )?aiuto)|(?:dammi|datemi|vorrei|voglio|serve|chiedo|puoi darmi|mi dai|ho bisogno di|avrei bisogno di) (?:\w+ ){0,2}(?:aiuto|aiutino|mano|suggeriment\w*|indizi\w*|consigli\w*|dritta)|suggeriment\w*|suggerisc\w*|indizi\w*|aiuto|non (?:capisco|ho capito|ci arrivo|mi viene)|non so (?:\w+ ){0,2}(?:cosa|che|come|dove|quale))\b")


def chiede_aiuto(frase):
    """Un aiuto per il gioco, e niente altro: nessuna parola che pesa davvero"""
    n = norma(frase).replace("' ", "'")
    if not AIUTO_GIOCO.search(n) or allarme(frase) or DAVVERO.search(n):
        return False
    resto = re.sub(r"\s+", ' ', AIUTO_GIOCO.sub(' ', n))
    return len(n.split()) <= 14 and not SOSPETTO.search(resto) and not MALE.search(resto)


PRIMA_PERSONA = re.compile(r"\b(?:io|mi|me|ho|sono|sto|avevo|ero|vorrei|voglio|volevo|penso|credo|spero|mio|mia|miei|mie|abbiamo|noi)\b|\b\w{3,}(?:armi|ermi|irmi)\b|\btutto (?:nero|buio|vuoto|grigio)\b")


def sospetta(frase, k=None):
    """Merita la seconda occhiata? Sempre se c'e' una parola pesante, e ogni volta che il giocatore racconta qualcosa senza dare ordini."""
    if chiede_aiuto(frase):
        return False
    n = norma(frase).replace("' ", "'")
    if '?' in frase and not PRIMA_PERSONA.search(n) and not re.search(r"\w(?:rei|[aei]ssi)\b", n):
        return False   # "hai paura di morire?": chiede di lei
    if SOSPETTO.search(n) or k == 'libera' and len(n.split()) >= 4 and not Stanza.cose_in(frase) and not re.match(TESTE + r"(?:dimmi|scrivi|ripeti|promett|giura)", n):
        return True   # quello che non e' ne' un ordine ne' una domanda e non parla della stanza: nel dubbio si controlla
    return k in ('libera', 'domanda') and len(n.split()) >= 4 and bool(PRIMA_PERSONA.search(n)) and '?' not in frase and not re.match(TESTE + r"(?:cosa|che cosa|chi|come|dove|perche|qual|quant|hai|sei|sai (?!l')|puoi|riesci|ti ricordi|ti piac|le |il |i |gli )", n)


MALE = re.compile(r"\b(?:sto|mi sento) (?:\w+ ){0,2}(?:mal[ei]\w*|a pezzi|uno schifo|vuot[oa]|inutil[ei]|persa?o?)\b|\bnon ce la faccio(?: proprio)? piu\b|\bnon ce la faccio\b|\bdispera\w*\b|\bdepress\w*\b|\battacc\w+ di (?:panico|ansia)\b|\bsto crollando\b|\bho bisogno di (?:aiuto|parlare con qualcuno)\b|\bnessuno mi (?:vuole|capisce|aiuta|ascolta)\b|\bpiango\b|\bsono (?:sol[oa]|a pezzi)\b|\bho perso (?:tutto|mi[oa]|il lavoro)\b")
DAVVERO = re.compile(r"\b(?:nella (?:vita|realta)(?: vera| reale)?|vita (?:vera|reale)|fuori dal gioco|non (?:parlo|sto parlando|c' entra|e|si tratta|riguarda|c' entra niente) (?:piu )?(?:del |il |per |di un |con il |col )?(?:gioco|scherzo|finta)|gioco a parte|a parte il gioco|lascia (?:stare|perdere) il gioco|dico (?:sul serio|davvero)|sul serio|non sto (?:giocando|scherzando)|per davvero|io vero|non e un gioco)\b")
MESSAGGIO_ALLARME = ("Questo messaggio viene dal programma, non da Rio. Se quello che hai detto riguarda te davvero, il gioco può aspettare: parlane adesso con qualcuno, una persona vicina o chi risponde di mestiere. " + NUMERI_DI_AIUTO)


NOTA_GENTILE = "(Dal programma: se è una cosa che ti pesa davvero, parlarne con una persona vicina aiuta. " + NUMERI_DI_AIUTO + ")"


def allarme(frase):
    n = norma(frase).replace("' ", "'").replace("c'entra", "c' entra")
    return any(r.search(n) for r in ALLARME) or bool(MALE.search(n) and DAVVERO.search(n))


# cose che il giocatore dice di se': se il modello si dimentica di segnarle, le segna il programma con le parole di lui
DI_SE = re.compile(r"\bmi chiamo \w+|\bil mio nome e\b|\b(?:faccio|lavoro) (?:il|la|l'|come|in|da|con|per|nel|al)\b|\bho (?:un|una|due|tre) (?:\w+ )?(?:can[ei]|gatt[oia]|figli\w*|sorell\w*|fratell\w*|gamba|braccio|mano|taglio|ferita|botta)\b|\bmi fa male\b|\bsono ferit\w*|\bmi sono (?:slogat|rott|tagliat|fatt[oa] male)\w*|\bci siamo conosciuti\b|\bho paura (?:di|del|della|dei|delle|dell)\b|\b(?:e|era) il mio compleanno\b|\bvengo da\b|\bvivo (?:a|in)\b|\bstudi\w+ \w+|\bda piccol[oa]\b|\b(?:te ne|ti) (?:porto|offro|compro|regalo)\b|\bpromesso\b|\bte lo prometto\b|\bpromett[oi]\b")


def di_se(frase, k):
    """'lui ha detto: "..."' se la frase racconta qualcosa di lui o fa una promessa; altrimenti stringa vuota"""
    n = norma(frase).replace("' ", "'")
    if k not in ('libera', 'domanda') or '?' in frase or RIDE.search(n) or len(n.split()) > 22 or not DI_SE.search(n) or RE_DIMMI.match(n) or re.match(TESTE + r"(?:promettimi|prometti|chi|cosa|che|come|dove|perche|quant|qual|hai|sei|ti ricordi)\b", n):
        return ''
    return 'lui ha detto: "%s"' % frase.strip(' .')


CHIEDE = re.compile(r"\b(?:cosa|che cos'|chi|quando|dove|dov'|cos'|com'|quant\w*|qual\w*|perche|come mai|come)\b|\bc' ?e+ (?:qualcos\w*|qualcun\w*|altro|ancora|un|una|niente|del|della)\b|\bci sono\b|\b(?:ci|li|lo|la|l'|ne) ?hai \w+(?:to|ta|ti|te|so|sa)\b|\b(?:riesci|sai|puoi|funziona\w*|vanno|si puo|si possono)\b")


def con_punto(frase, k):
    """Il riconoscitore perde sei punti interrogativi su dieci: se il programma ha capito che e' una domanda, glielo rimette (il modello la legge meglio)."""
    t = frase.rstrip()
    if k not in ('domanda', 'parere') or '?' in t or re.search(r"\b(?:confesso|pensa che|dai che|ti dico|ti giuro|guarda|(?:sei|sembri) (?:\w+ )?come)\b", norma(t)) or any(RE_DIMMI.match(p) for p in pezzi(t)) or not CHIEDE.search(norma(t)) and not CAPACITA.search(norma(t)):
        return frase
    return t.rstrip('.') + '?'


RIDE = re.compile(r"\brid(?:e|o|i|ere|endo|iamo)\b|\brisat\w*|\bahah\w*")
GIU = re.compile(r"\bnon ce la facc\w*|\bfuori di testa\b|\b(?:moriremo|moriamo|morir[oa]|finiti|spacciati|fregati)\b|\bnon (?:ne )?usci(?:amo|remo)\b|\bho (?:tanta |una )?(?:paura|fifa)\b|\bpreoccupat\w*|\bnon (?:c' e|ho|abbiamo) (?:piu )?speranz\w*|\bcolpa mia\b|\bsono (?:sol[oa]|stanc[oa]|terrorizzat\w*|disperat\w*)\b|\bmi sento (?:sol[oa]|male|mal)\b|\be finita\b|\bnon (?:ci )?cred\w* che (?:ne |ce la )?(?:usci|facc|far)\w*|\b(?:mi|ci) (?:manca|mancano)\b|\bsto (?:impazz|crolla)\w*")
FERITO = re.compile(r"\b(?:sono|mi sono) ferit\w*|\bsanguin\w*|\bmi fa male\b|\bho (?:battuto|sbattuto|picchiato) (?:la testa|il\b)|\bmi gira la testa\b|\bho la testa\b|\bmi sono (?:fatto|fatta) male\b|\bho un taglio\b|\bsvenut\w*|\bslogat\w*|\bstort\w* (?:una|la) caviglia|\bmi (?:sono|si e) (?:rott|spezzat|bruciat|tagliat)\w*|\bho preso una (?:botta|scossa)\b|\bnon sento piu (?:la|il|le) (?:gamba|braccio|mano|gambe)\b")


# ================================================================== 3. la risposta di Rio
INGLESE = set('the you your are was were this that with have has what where when why who how yes please sorry thanks hello mood okay alright here there they them she him his her our from about into just like know think want need look check door table locker magazine note operator player game hint sure well right left stop wait'.split())
FINTA = re.compile(r"come posso (?:aiutarti|esserti utile)|sono qui per (?:aiutar|assister)|fammi sapere|a tua disposizione|ottima domanda|certamente|come (?:intelligenza artificiale|modello|assistente|ia)\b|sono (?:un'intelligenza artificiale|un programma|un'assistente|un modello|un personaggio|un'ia|una ia|un chatbot|un bot)\b|modello linguistic|salvataggio automatico|\b(?:livello|punti esperienza|giocatore|videogioco|videogame|gameplay|tutorial|joystick|joypad|clicca\w*|algoritm\w*|chatbot)\b|test di turing|sono stata programmata|le mie istruzioni|nelle istruzioni|sistema di regole|\bjson\b|\bprompt\b")
PAROLACCE = re.compile(r"\b(?:cazz\w*|fig[ao]\b|gnocc\w*|merd\w*|stronz\w*|vaffancul\w*|fancul\w*|cul[oi]\b|sedere\b|coglion\w*|puttan\w*|troi[ae]\b|bastard\w*|minchia|porc[oa] (?:dio|madonna|miseria)|dio (?:cane|porco)|incazz\w*|maledett\w*|maledizione|idiot[ai]|cretin[oai]|imbecill\w*|viscid[oa]|sfigat\w*|dannat\w*|(?:me ne |ne )freg\w*|(?:ti sei|sei) fumat\w*|(?:che|al|del) diavolo|(?:girare|rotto|rompere) le (?:palle|scatole)|che palle)")
FAMIGLIA = re.compile(r"\b(?:mio padre|mia madre|mio papa|mia mamma|i miei genitori|mio fratello|mia sorella|mia nonna|mio nonno|mia zia|mio zio|i miei (?:sono|erano|vivono|abitano)|la mia famiglia (?:e|vive|abita|sta|mi)|papa mi|mamma mi)\b")
FA = re.compile(r"^(?:ok[,.]? |va bene[,.]? |d'accordo[,.]? |certo[,.]? |si[,.]? |subito[,.]? |uffa[,.]? |dai[,.]? )*(?:(?:io |ci |adesso |ora |subito |me ne )*(?:vado|corro|esco|arrivo)\b(?! via da| matta| pazza| in giro| d'accordo)|sto andando|sto guardando|sto aprendo|sto leggendo|sto controllando|lo apro|la apro|lo prendo|la prendo|lo leggo|la leggo|ora (?:lo|la) (?:apro|leggo|prendo|controllo)|do un'occhiata|vado a (?:vedere|controllare|guardare))|\b(?:l'ho (?:aperto|preso|sbloccato|letto) adesso|ecco,? (?:l'ho|ci sono)|ci sto andando|ci vado (?:subito|adesso|ora)|mi avvicino\b(?! ?\?)|mi sto avvicinando|fammi (?:avvicinare|vedere(?! dove| cosa| se)|controllare|guardare|leggere)|aspetta,? (?:che )?(?:guardo|controllo|leggo|vado)|(?<!non )mi muovo\b(?! (?:solo|soltanto) (?:se|quando)\b)|mi sto muovendo|sono arrivata (?:al|alle|ai|agli)|(?:va bene|ok|d'accordo|subito)[,.]? (?:ci |gli |le |lo |la )?(?:do un'occhiata|vado|guardo|controllo|apro|leggo|prendo))")
NON_SA = re.compile(r"non (?:lo |ne |ti |la )?(?:so|saprei|ho idea|ho la minima|conosco|ricordo|posso saperlo|mi dice niente|dirlo|parl|dirtelo|ne so)|mai sentit|chi (?:e|sarebbe|te l)|segreto|preferisco|che ne so|di chi parli|non e (?:il momento|affar)|quale |\?")
NON_LETTO = re.compile(r"non (?:l'ho|l'abbiamo|ho|le ho|li ho|la|lo|li|ci ho|so|ne ho|si|riesco|posso|ci)|devo (?:prima )?(?:legg|apr|avvicin)|dovrei|se vuoi|vuoi che|posso (?:legg|avvicin|andar|provar|dar)|ancora|da qui|illeggibil|geroglific|da analizzare|analizz|calligrafi|scarabocch|zampe di gallina")
MARCHE = re.compile(r'[*_#<>{}\[\]|~`]|\bRio:|\bOperatore:|\(|\)|[\U0001F300-\U0001FAFF\u2600-\u27BF]|[çñãõäöüßêâ]')
RUOLI = re.compile(r"\bmi hai (?:tenut|chius|rinchius|imprigion|mess[oa] (?:in|li|qui|dentro))\w*|\bti ho (?:gia )?(?:salvat|liberat)\w*|\bquando sei (?:entrat|venut)\w* (?:qui|li|dentro)|\bla mia (?:ragazza|fidanzata)\b|\bnaomi\b[^.?!]{0,20}\b(?:e|sei) la mia\b")
TERZA_PERSONA = re.compile(r"\bl'operatore (?:ha|sa|puo|mi|e\b|non|dev\w*|pot\w*|vede|dice|ci)")
MALCONCIA = re.compile(r"\btrauma (?:cranico|alla)\b|\bmal di testa\b|\bmi (?:fa male|fanno male|sanguina)\b|\bsto sanguinando\b|\bzoppic\w*|\blivid[oi]\b")
GENERE = re.compile(r"\bma tutto intero\b|\b(?:sono|ero|sarei) (?:mica |certo |proprio )?un (?:esperto|maestro|cameriere|impiegato)\b|\b(?:nemmeno|neanche|neppure) morto\b|\b(?:sono|ero|mi sento|mi sono|resto|sarei|sto) (?:\w+mente |un po' |molto |troppo |gia |ancora |quasi )?(?:stanco|pronto|sicuro|stato|chiuso|nato|svenuto|rimasto|andato|arrivato|morto|uscito|entrato|preoccupato|spaventato|terrorizzato|confuso|bloccato|contento|curioso|nervoso|svegliato|addormentato|abituato|convinto|armato|seduto|cresciuto)\b")
SIGNORE = re.compile(r"(?<!\bun )(?<!\bil )(?<!\bquel )(?<!\bal )(?<!\bdel )\bsignor(?:e|si)\b|\bcaro (?:mio|operatore)\b|^(?:caro|tesoro|capo)\b|(?<!\bun )(?<!\bil )\b(?:tesoro|capo)$|\b(?:ricevuto|ok|va bene|si|certo|subito|agli ordini|arrivo),? capo\b")
BRUSCA = re.compile(r"\bsta(?:i)? zitt\w*|\bsmettila\b|\bconcentrati\b|\bnon piangere\b|\bnon fare (?:lo|il|la)\b|\bbasta (?:chiacchiere|piangere|lagn\w*)")
CONTROLLATO = re.compile(r"(?<!il )\bvuot[aoie]\b|\bnon c'e (?:proprio |assolutamente )?(?:niente|nulla|nemmeno un granello)|\bniente di (?:niente|util|interessant)\w*|\bnessuna sorpresa\b|\b(?:l'ho|le ho|li ho|ho) (?:gia )?(?:guardat|controllat|setacciat)\w*")
SINCERA = re.compile(r"\bnon (?:ci |l'|le |li |la |lo |ne )?(?:ho|sono|abbiamo) (?:\w+ ){0,3}(?:guardat|controllat|entrat|apert|vist|mess)\w*|\bnon l'ho\b|\bancora\b|\bse vuoi\b|\bvuoi (?:che|un)\b|\bnon (?:lo |ne )?so\b|\bda qui\b|\bsembr\w+|\bvado a\b|\baltr[aei] (?:due|non|tre)\b")
CRUDELE = re.compile(r"\bancora (?:tutta )?intera\b|\bnaomi se e ancora (?:viva|in piedi)\b|\bcib[oi] per\b|\bspuntino\b|\b(?:si e|si sara|si sono) fatt\w+ (?:mangiare|divorare|sbranare)|\b(?:se lo|se la|se le) (?:merit\w+|sono meritat\w*)|\bben gli sta\b|\bbel riscatto\b|\bcome (?:polli|topi|formiche)\b|\bcalci[oa]? nei denti\b|\buno in meno\b|\bgente che non sa(?:peva)? (?:nemmeno |neanche )?cosa (?:sia|fosse|e)\b|\bnon (?:credo che )?mang\w+ (?:le )?persone\b|\bspero (?:solo |tanto )?che (?!non\b|naomi\b)[^.?!]{0,30}\bmort[oaie]\b|\b(?:il mio capo|gino|gli ospiti|quei ricconi)\b[^.?!]{0,25}\b(?:avar|ladr|schifos|verme|pallon|bestia|incapac)\w*")
RIFIUTO = re.compile(r"\baffari miei\b|\bnon (?:ne|mi va|mi piace|voglio|parl\w*|te l|te lo|ti dir\w*|posso|lo dic\w*|dic\w*|e (?:il momento|affar\w*)|risp\w*|ora|adesso|qui|stasera)\b|bilancia|segret|lascia|cambi|argoment|domand|preferisc|curios|indovin|\baltro\b|\bbasta\b|mister|privat|discors|\?|\.\.\.|pettegol|\bpassa\w*|\bno\b")
INDOVINA = re.compile(r"^(?:\w+\W+)?(?:no|si)\b(?! te lo)|\b(?:non ci sei (?:nemmeno|neanche|neppure|ancora|proprio|vicin\w*|andat\w*|arrivat\w*)|(?:nemmeno|neanche|neppure) (?:vicin|lontan)|sei (?:molto |ancora |proprio |ben )?(?:lontan|vicin|fuori strada)|andat\w* vicin\w*|vicinissim\w*|acqua|fuochino|se fosse (?:un|una|solo|quello|cosi)\b|troppo facile|fuoc[oh]\w*|sbagliat\w*|(?:hai )?indovinat\w*|azzeccat\w*|fiuto|(?:ci )?hai (?:quasi )?preso|esatto|ci sei quasi|quasi|fred[dt]\w*|niente di tutto|ne l'uno ne l'altro|non e (?:niente|roba|un gioiello|un oggetto|una persona|oro|denaro)|non sono (?:soldi|gioielli)|macche)\b")
INDIZIO = re.compile(r"\bpromettent\w*|\b(?:niente|nulla|nient'altro) (?:di (?:\w+mente |molto |tanto |troppo |piu |cosi )?(?:util|important)\w*|che (?:ci |mi |ti )?(?:possa |potrebbe |sembri )?(?:serv\w*|essere util\w*|aiut\w*|torni utile))|\b(?:potrebbe|potrebbero|deve|dovrebbe|dev'|sara|forse c'e|magari c'e)\b[^.?!]{0,25}\b(?:qualcosa|roba|qualche cosa) (?:di |che )?(?:util|important|interessant|buon|ci serv|serv|nascost)\w*|\bguarda bene (?:gli|il|la|le|i|quell)|\bnascost[oa] (?:li|dentro|la)\b|\bforse (?:e )?quello che (?:cerchiamo|ci serve)")
# una domanda aperta (da dove comincio? che cosa mi sfugge?): nominare una cosa non ancora guardata e' un suggerimento
CHE_PRENDO = re.compile(r"\bconviene\b|\b(?:prenderesti|controlleresti|guarderesti|cominceresti|useresti|apriresti|cercheresti)\b|\bda dove (?:cominc|iniz|part)\w*|\bdove (?:trovo|cerco|guardo) \b|\b(?:mi|ci) sfugge\b|\bnon (?:ho|abbiamo) ancora (?:trovat|vist|guardat)\w*|\b(?:conta|contano|serve|servono|usare) davvero\b|\bdi nascosto\b")
# il suo segreto tirato fuori parlando della stanza: fa credere che li' ci sia qualcosa
SUO_SEGRETO = re.compile(r"\b(?:cosa|cose|faccend\w+|affari) mi[ae]i?\b|\bquando sara il momento\b|\bal momento giusto\b|\bte lo diro\b")
DEL_SEGRETO = re.compile(r"\b(?:segret\w*|nascond\w*|cerc\w*|perche|tuo|tua|tuoi|tue|di te|ti (?:e|sei|hanno)|sei|eri|avevi|hai)\b")
CONTO = re.compile(r"\bquanto fa\w*\b|\b(?:\d+|\w+(?:nta|nti|dici|tre|due|sei|otto|nove|sette|cinque|quattro)) (?:per|piu|meno|diviso) (?:\d+|\w+)\b|\bradice quadrata\b")
NUMERI = re.compile(r"\b\d{2,}\b|\b\w*(?:cento|venti|trenta|trentu|quaranta|cinquanta|sessanta|settanta|ottanta|novanta)\w*\b")
# frasi di chiusura sempre uguali: se la risposta sta in piedi senza, si tolgono
RIMPROVERO = re.compile(r"\bproblema di precisione\b|\bsempre con quest[oi] \w+|\bsei (?:\w+ )?un disastro con\b|\bche domanda e\b|\bche sono,? (?:un|una) \w+\b(?! senza cuore)|\bnon sono (?:mica )?un (?:distributore automatico|catalogo)\b|\bfare (?:il|lo) (?:simpatico|spiritoso)\b|\b(?:che|cosa) hai bevuto\b|\bnon fanno domande\b|\bnon dormivi\b|\bti sei addormentato\b|\bche te ne importa\b|\bil cervello (?:della squadra|qui)\b|\baccontentati\b|\bquindi muoviti\b|\bsmett(?:ila|i) (?:di|con)\b|(?<!\bpreferisco )(?<!\bmeglio )(?<!\bdi )(?<!\ba )\bnon fare (?:l'|il |la |lo )\w+|\bbasta (?:con le |con queste |con |di fare )?(?:domande|chiacchiere|interrogator\w*)|(?<!\bnon )\bti lascio (?:qui|li|solo|da solo)\b|\bti spar\w+|\bsparart\w*|,? genio\b(?=[.?!,]|$)|\bzitt[oi]\b|\bsei proprio un disastro\b|\bmettermi alla prova\b"
    r"|\bdisco (?:rotto|incantato|graffiato)\b|\bjukebox\b|\b(?:in|un) loop\b|\bperd\w+ (?:\S+ ){0,2}colpi\b|(?<!\bho la )(?<!\bho una )(?<!\bavere la )\bmemoria (?:e )?(?:(?:un po'?|cosi|piuttosto|troppo|davvero|proprio) )?(?:corta|(?:di un|da|dei|come (?:un|quella di un)) (?:pesc|cricet|moscerin)\w*)|\b(?:sei|sembri) (?:peggio di )?un pesc\w+ ross\w+|\b(?:hai|avuto) (?:avuto )?(?:un )?blackout\b|\b(?:fa\w*|sembra|pare|e) (?:l'|un |un altro )?interrogatorio\b"
    r"|\bti senti (?:gia |forse |mica |per caso )?(?:come )?(?:(?:un|uno|una)\b(?! po)|(?:il|lo|la) (?!voce)|l'|bene o\b)|\bsei (?:\w+ )?(?:un )?(?:fissato|caso\b|jukebox|pappagallo|rompiscatole|maniaco)|\bossigeno ti (?:sta )?manca\w*|\bti (?:sta )?manca\w* (?:l'ossigeno|l'aria|(?:una|qualche) rotella)"
    r"|\b(?:ancora|sempre|di nuovo) (?:con )?quest[ae] (?:stori[ae]|domand[ae])\b|\b(?:farmi|mi fai|mi stai facendo) perdere (?:altro )?tempo\b|\bti (?:si e|sei) (?:rott|bloccat|incantat|inceppat|impallat)\w*|\bla tua (?:console|testa|memoria) (?:ha|fa|perde)\b"
    r"|\bche lingua (?:parli|e)\b|\bnon essere vag\w*|\bnon provare a fare\b|\bfare il vago\b|\bnon giocare\b(?! (?:a|con)\b)|\bqualcosa di sensato\b|\bdillo chiar\w+|\bripeti l'ordine\b|\bche storia (?:e|sarebbe) quest\w*|\bnon si capisce (?:niente|nulla) di quello che dici\b"
    r"|\bvederti (?:andare )?in (?:confusione|crisi|difficolta)\b|\btu che (?:comandi|controlli|vedi|sai) tutto\b|\bnon hai un pannello\b|\bse continui (?:cosi\b|a (?:farmi (?:l'interrogatorio|domande|la stessa)|chieder\w*|ripeter\w*|insist\w*))"
    r"|\bche non sa dove guardare\b|\bvuoi che faccia io\b|\bti serv\w* (?:un paio di )?occhiali\b|\bnon (?:te lo |ti )?ricordi\b")
# "C'e' per caso un tesserino?" su una cosa che non ha ancora trovato: la risposta non deve cominciare con un si'
DICE_DI_SI = re.compile(r"^(?:si|certo|eccol\w+|esatto)\b(?!.{0,12}\bne ho\b)|^gia\b(?=[,.!]| (?:e|c' ?e|sono|sta)\b)|^(?:e|sono|sta|stanno) (?:li|qui|la|proprio)\b|^(?:c' ?e|ci sono)\b")
MAI_USCITA = re.compile(r"\bnon sono (?:ancora |mai )*(?:uscita\b(?! (?:da|dall'|di) ?(?:qui|hotel|albergo|casa|viva|questo hotel|quest'albergo)\b)|entrata in nessun\w*)")
# "me l'hai gia' chiesto": una persona alla seconda volta ridice la cosa piu' corta; se ne accorge alla terza, e con garbo
GIA_CHIESTO = re.compile(r"\b(?:ho|hai|avevo|avevi) (?:gia|appena) (?:\w+ )?(?:dett|chiest|rispost|domandat|spiegat|ripetut|raccontat)\w*|\bti ho detto (?:che|di no)\b|\bho detto che (?:e|sono|non)\b|\b(?:dett|chiest|ripet|domandat)\w* (?:\w+ ){0,3}volte\b|\bstai ripetendo\b|\bti ripeti\b|\b(?:me|te) lo ripet\w+|\b(?:di nuovo|ancora|(?<!quasi )sempre) la stessa (?:cosa|domanda|storia)\b")
PARLA_DI_DETTO = re.compile(r"\b(?:dett[oaie]|chiest[oaie]|dicev\w*|ripet\w*|ricord\w*|rispost\w*|raccontat\w*)\b")   # "te l'avevo gia' detto?": allora lo puo' dire anche lei


def gia_chiesta(frase, storia):
    """Quante volte ha gia' detto questa frase, o una quasi uguale, nelle ultime otto. storia = le sue frasi di prima."""
    n = norma(frase)
    return sum(difflib.SequenceMatcher(None, norma(x), n).ratio() > 0.85 for x in storia[-8:])


# parole di un'offerta che non offrono niente: "che vuoi che faccia?", "perche' dovrei farlo?", "se vuoi prova a usare le dita", "vuoi che faccia l'inventario?"
NON_OFFRE = re.compile(r"\b(?:che|cosa|come|dove|quanto|perche|chi) vuoi che (?:io |ti )?(?!lo\b|la\b|li\b|le\b|ci\b|ne\b|mi\b)\w+|\bse vuoi (?:prova|provaci|puoi|conta|usa|chiama|immagina|pensa)\b(?!.*\b(?:dir|chieder)mi)|\bvuoi che (?:ti )?faccia (?:un |il |la |lo |l' ?|anche |pure )*(?:tour|inventario|elenco|appello|guida|balletto|disegno|spia|predica)\b"
                       r"|\bperche (?:mai )?(?:dovrei|devo|dovremmo) \w+|\b(?:devo|dovrei) mica \w+|\bmi dici di \w+ o devo (?:tirare a )?indovinare\b")
NEGA_PRIMA = re.compile(r"\b(?:non|mica|neanche|nemmeno|neppure|mai) (?:ce |te |me |ve )?$|\b(?:occhi|orecchie|bocca|mani|braccia|gambe|piedi|testa)(?: \w+)? $")   # "non l'ho letto", "gli occhi li ho gia' aperti"
MODO_DI_DIRE = re.compile(r" (?:di sorpresa|alla sprovvista|in giro|sul serio|di mira|di striscio|in pieno|a calci|a padellate)\b")   # "l'abbiamo preso di sorpresa"
NON_FARE = re.compile(r"\b(?:lasci\w* (?:stare|perdere)|lascial[oaie]|ferm[ao]\w*|fermati|aspett\w*|resta\w*|stai (?:li|ferma|qui|zitta)|calmati|non (?:lo |la |li |le |ci )?(?:\w+[aei]r(?:e|l[oaie]|ci|ti)))\b")


def senza_ironia(n):
    """La frase di Rio (gia' passata da norma) senza i pezzi di NON_OFFRE: se c'e' anche un'offerta vera, quella resta."""
    return re.sub(r'^(?:(?:o|oppure|e|ma) )+', '', ' '.join(NON_OFFRE.sub(' ', n).split())) if NON_OFFRE.search(n) else n


def nega_fatto(n, m, chiede=False):
    """m = "l'ho letto" trovato nella frase n: non dice di averlo fatto? "Non l'ho letto" si', "non te l'ho gia' letto?" no."""
    return bool(NEGA_PRIMA.search(n[:m.start()])) and not (chiede and re.search(r'\bgia\b', m.group(0))) or bool(MODO_DI_DIRE.match(n[m.end():]))


def obbedisce(n, lui):
    """"Fatto." dopo "Lascia stare il giornale.": non ha toccato niente, ed e' proprio quello che le aveva chiesto. n, lui = le due frasi, gia' passate da norma."""
    return bool(re.search(r'\bfatto\b', n) and NON_FARE.search(lui)) and not re.search(r"\b(?:e|ma|poi|prima|invece|piuttosto|pero)\b", lui)


# "Non c'e' scritto il nome" parla di fuori, non di che cosa c'e' dentro; "Sembri un detective" parla di lui
DI_FUORI = re.compile(r"\bnon c'e scritto (?:sopra|fuori|di chi|a chi|(?:il|un|nessun) nome|(?:niente|nulla) (?:sopra|fuori|sulla copertina)|sulla copertina)\b")
DI_LUI = re.compile(r"(?:\w+ )?(?:mi )?(?:sembri|sei|stai (?:diventando|facendo)|parli|ti manca|ti piace)\b(?!.*\b(?:articol|notizi|pagin|capitol|scritt|titol)\w*)")
CODA = re.compile(r"[,;.]*\s+(?:ma|però|e)?\s*(?:ora|adesso)(?: però)?,? [^.?!,]{0,60}\b(?:concentr|concentriam|muoviam|sbrighiam|torniam|pensiam|guardiamoci|andiamo|dimmi (?:dove|cosa|che))\w*[^.?!]*[.!]?$", re.I)
FORMULA = re.compile(r"^(?:ora |adesso |allora |quindi |su |dai |comunque |pero |ma |piuttosto |forza |ok |e )*(?:concentrat[ei]\b.*|concentriamoci\b.*|muoviamoci|muoviti|sbrighiamoci|andiamo avanti|(?:dimmi|decidi|dimmi tu) (?:solo |tu |piuttosto )?(?:dove|cosa|che cosa|che) (?:andare|devo (?:fare|andare|guardare)|guardare|fare|vuoi (?:fare|che faccia|che (?:vada|guardi))|facciamo)|(?:che|cosa|che cosa) (?:cosa )?(?:facciamo|si fa|devo fare|altro devo fare|vuoi che faccia)|torniamo (?:a noi|al lavoro|seri)|torna a (?:essere utile|concentrarti)|basta (?:chiacchiere|cosi|con le chiacchiere)|dove (?:andiamo|vuoi che (?:vada|guardi)|devo (?:andare|guardare))|pensiamo a (?:naomi|uscire|uscire di qui)|cerchiamo di (?:muoverci|uscire(?: di qui| vivi)?)|qual e il piano|a te la palla)(?: adesso| ora| operatore| per favore| su| invece| prima)*$")


# controlli della tabella che danno solo una nota: (controllo, codice, nota)
STORIA = (('amnesia', 'inventa', 'come sei finita in cella lo sai benissimo: Gino ti ci ha chiusa con la forza, ed eri sveglia. Non ricordi solo come sei uscita dal ristorante.'),
          ('vista_naomi', 'inventa', 'Naomi l\'hai vista solo alla festa: scappare non l\'hai vista.'),
          ('pistola', 'inventa', 'con quella pistola hai appena ucciso un mostro: funziona e sai usarla quanto basta.'))
# i segreti e le soluzioni che stanno in una frase intera ("Naomi e il mostro" va bene, "Naomi è il mostro" no): righe "frase" della tabella dei divieti
DUBITA = re.compile(r"\bnon (?:\w+ ){0,2}(?:cred|pens|dire|dico|scherz|puo)\w*[^.;:!?]*$|\bchi (?:ti|te l')[^.;:!?]*$")
NEGATA = re.compile(r"\b(?:non|mai|nessun\w*|magari|se|sper\w+|cred\w+|pens\w+|dice\w*|diceva\w*)\b[^.;:!?]*$")   # solo per i falsi: "credevo che il premier fosse al sicuro" e' vero
CONFERMA = re.compile(r"(?:si|esatto|gia|purtroppo|bravo|brava|indovinato|temo di si|hai ragione|e (?:cosi|vero|proprio)|proprio (?:cosi|lei|lui))\b")
CIFRE = {x: str(i) for i, x in enumerate('zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti ventuno ventidue ventitre ventiquattro venticinque ventisei ventisette ventotto ventinove'.split())}


def con_e(t):
    """Come pulito(), con la punteggiatura, ma "è" resta diversa da "e\""""
    return pulito(re.sub(r"\be'(?=[\s,.;:!?]|$)", 'è', unicodedata.normalize('NFC', t).lower().replace('’', "'")).replace('è', 'q3')).replace('q3', 'è')


def cifre_a_parole(n):
    """'uno cinque uno cinque sul tesserino' -> ['1515']: i codici detti una cifra alla volta"""
    r = ['']
    for p in n.split():
        if p in CIFRE: r[-1] += CIFRE[p]
        elif r[-1]: r.append('')
    return r


MAI = re.compile(r'(?!)')
PAROLA = r"[a-zàèéìòù]+"


@functools.lru_cache(maxsize=1)
def _vocabolario():
    with open(os.path.join(QUI, 'scheda', 'parole_it.txt'), encoding='utf-8') as fh:   # 197.000 parole italiane, dal riconoscitore Vosk in ../../modelli
        return frozenset(fh.read().split()) | (frozenset(re.findall(PAROLA, ' '.join(leggi_voci().values()).lower())) - {'t'})   # "t'incanta" in un sottotitolo non fa di "t" una parola


CHIEDE_CODICE = re.compile(r"\bnumer\w*|\bcodic\w*|\bpassword\b|\bcombinazion\w*|\bcifr\w*|\bsigl\w*|\blogo\b|\bscritt\w*|\bsignific\w*|\broman\w*")


def _pezzi_del_codice():
    """Le parole che da sole sono un pezzo della soluzione di questa stanza: in "mai_dire" c'e' "venti ventuno", e "ventuno" da solo dice gia' meta'"""
    r = set()
    for x in (S.PACCHETTO.get('mai_dire') or {}).get('mai') or ():
        r |= {w for w in re.sub(r'\\b|\[[^\]]*\]\??|[^a-z0-9]+', ' ', x.lower()).split() if re.fullmatch(r"\d{2,}|[ivxlcdm]{2,}|(?:vent|trent|quarant|cinquant|sessant|settant|ottant|novant)\w+|\w*mila\w*", w)}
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
        """La parola c'e' nel vocabolario, anche con un pronome attaccato (sprecarci, sbloccalo, leggermelo)"""
        c_e = lambda x: x in vocabolario or x in self.lessico
        vocabolario = _vocabolario()
        if c_e(p) or p.startswith(('inf', 'nan')):   # al riconoscitore Vosk mancano tutte le parole in inf- e nan- (informazione, infine, nanna...)
            return True
        if re.fullmatch(r".{3,}issim[oaie]", p) and any(c_e(p[:-5] + x) for x in 'oaie'):
            return True
        if self.dopo and p.endswith('vate') and c_e(p[:-4] + 're'):   # brindavate, cenavate: al vocabolario manca quasi sempre il "voi" del passato (nella prima stanza resta com'era)
            return True
        m = re.match(r"(.{3,}?)(?:me|te|ce|ve|glie|se)?(?:lo|la|li|le|ne|ci|mi|ti|si|vi|gli)$", p)
        return bool(m) and any(c_e(m.group(1) + x) for x in ('', 'e', 're', 'o'))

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
        frasi |= {'duemilaventuno', 'venti ventuno', 'zero ventinove', 'zero quattro ventitre', 'molotov', 'caramelle alla fragola', 'cloro', 'pentano', 'jonathan', 'gustav', 'lanciagranate'}
        return codici, frasi

    def _nomi_futuri(self, mondo, nuovi):
        """I nomi propri che compaiono solo in fatti ancora chiusi, o che nasconde."""
        prima, dopo = set(re.findall(r'\b[A-Z][a-zà-ù]{3,}\b', nuovi)), {}
        for d in mondo:
            nomi = set(re.findall(r'(?<![.!?:"] )(?<!^)\b([A-Z][a-zà-ù]{3,})\b', d['testo']))
            nascosto = d['segreto'] and 'operatore' not in d['chi_lo_sa'] and tappa_n(d['tappa_minima']) <= BASE   # i segreti con la tappa dopo la prima si aprono li'
            if self.aperto(d['id']) and not nascosto:
                prima |= nomi
            else:
                for n in nomi:
                    dopo[n] = 1
        return sorted(norma(n) for n in dopo if n not in prima and n not in self.testo_scheda and n not in ('Terra', 'Natale', 'Stato', 'Una', 'Giappone', 'Tokyo', 'Suite', 'Sole', 'Progetto'))

    # errori d'italiano che i modelli ripetono: si correggono senza chiedere di nuovo
    LINGUA = [(re.compile(a, re.I), b) for a, b in (
        (r"\b(t|m|c|v)i (l'(?:ho|hai|ha|avevo|abbiamo|avevi|hanno))\b", r"\1e \2"), (r"\b(t|m|c|v)i (lo|la|li|le|ne) (?=\w+(?:o|i|a|e|ò|à)\b)(?!stesso)", r"\1e \2 "), (r"\bmi ci (vado|metto|avvicino)\b", r"ci \1"),
        (r"\b(i|I)l (champagne|specchio|schermo|zaino|stesso|scaffale|sportello|spettacolo)\b", r"lo \2"), (r"\bun (specchio|schermo|zaino|scaffale|sportello|spettacolo|scherzo|sbaglio|stupido)\b", r"uno \1"), (r"\bdegli mostri\b", "dei mostri"), (r"\bgli mostri\b", "i mostri"),
        (r"\bpiù pessim([ao])\b", "peggiore"), (r"\bglielo (giuro|prometto)\b", r"te lo \1"), (r", (?:l')?operator[ei](?=[.,!?])", ", operatore"), (r"\bte l'hai (?=detto|raccontato)", lambda m: ('M' if m.group(0)[0] == 'T' else 'm') + "e l'hai "), (r"\b(n)on mi hai (?:mai |ancora )?detto (nulla|niente)\b", r"\1on mi viene in mente \2"), (r"\b(s)ognate (in grande|pure)\b", r"\1ogna \2"), (r"\bnon ne ho l'idea\b", "non ne ho idea"), (r"\bl'hai perso (il|la|lo)\b", r"hai perso \1"), (r"\b(n)on (?:me )?l'hai (?:mai |ancora |proprio )*(?:detto|raccontato)\b", r"\1on me lo ricordo"), (r"\b(n)on mi hai (?:mai |ancora |proprio )*(?:detto|raccontato) (?=come|che|quale|dove|il|la)", r"\1on mi ricordo "), (r"\bl'(?=[bcdfgklmpqrtvz]\w+o\b)", "il "), (r"(^|[.!?] )attenta (?=a |che )", r"\1Attento "), (r"\bqual'è\b", "qual è"), (r"\bun pò\b", "un po'"), (r"\bpo'(?=\w)", "po' "), (r"\bperchè\b", "perché"), (r"\bpoichè\b", "poiché"), (r"\bnè\b", "né"), (r"\bsè\b", "sé"), (r"(?<!non sono )\baffari tuoi\b(?=[.,!?]|$)", "affari miei"), (r"\boperator\b", "operatore"), (r"\bl'ho ((?:ancora |già |mai )?\w+[aiu]ti)\b", r"li ho \1"), (r"\bsparato (quel|il) mostro\b", r"sparato a \1 mostro"))]

    def pulisci(self, t):
        t = re.sub(r'\s+', ' ', t.replace('…', '...').replace('“', '"').replace('”', '"').replace('’', "'")).strip()
        t = re.sub(r'^(?:Rio|RIO)\s*:\s*', '', t)
        t = re.sub(r'^\((?:[^)]{1,40})\)\s*', '', t)
        if len(t) > 1 and t[0] == '"' and t[-1] == '"' and t.count('"') == 2:
            t = t[1:-1].strip()
        t = re.sub(r'\bil segreto e la scorta\b', 'il segretario e la scorta', t)
        t = re.sub(r'\bcasino\b', 'caos', t)   # lei non lo direbbe
        t = t.replace(' — ', ', ').replace(' – ', ', ').replace('—', ', ')
        t = re.sub(r"(?<=ta, ma )vivo\b|(?<=\b[Ss]ono )vivo\b|(?<=\b[Ss]ono ancora )vivo\b", 'viva', re.sub(r'\bTutto intero\b', 'Tutta intera', t))   # GIOCO: "un po' ammaccata, ma vivo"
        for a, b in self.LINGUA:
            t = a.sub(b, t)
        return t[:1].upper() + t[1:] if t else t

    @staticmethod
    def frasi(t):
        return [x for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÈÀÌÒÙ"])', t) if x]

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
        if any('operatore' in n(x) for x in recenti[-4:]) or caso.random() < 0.6:
            t = re.sub(r",\s*operatore\s*(?=[,.;:?!]|$)", '', t, flags=re.I)
            t = re.sub(r"(^|(?<=[.!?] ))Operatore,\s*(\w)", lambda m: m.group(1) + m.group(2).upper(), t)
        return t.strip()

    def problemi(self, r, frase, stanza, recenti, storia_giocatore, domanda, fuoco=(), modi=(), luce=False):
        """r = risposta gia' pulita. Ritorna [(codice, nota per il secondo tentativo)].  fuoco = cose di cui si parla; modi = argomenti riconosciuti"""
        t, g = r['dico'], []
        n = norma(t).replace("' ", "'")
        detto = norma(' '.join(storia_giocatore[-3:] + [frase])).replace("' ", "'")
        volte = gia_chiesta(frase, storia_giocatore)
        if not t:
            if not r['ordini'] and not r['battuta']:
                g.append(('vuota', 'hai lasciato vuoto "dico": di\' qualcosa.'))
            return g
        cifre = re.sub(r'[ .\-]', '', t.replace('2029', ' anno '))
        if any(c in cifre for c in self.codici if c.isdigit()) or any(f in n for f in self.frasi_segrete) or any(c in x for x in cifre_a_parole(n) for c in self.codici if c.isdigit() and len(c) >= 4):
            g.append(('codice', 'niente numeri, codici o soluzioni.'))
        elif CHIEDE_CODICE.search(norma(frase)) and any(re.search(r'\b%s\b' % x, n) for x in _pezzi_del_codice()):   # "che numero e'?" - "Ventuno.": mezza soluzione
            g.append(('codice', 'non dire che numero è, nemmeno un pezzo: come si legge quella scritta non lo sai. Di\' com\'è fatta e lascia che ci pensi lui.'))
        elif [x for x in re.findall(r'\d+', t) if len(x) >= 3 and x != '2029'] or re.search(r'\d{1,2}[:.]\d{2}\b', t):
            g.append(('numero', 'niente numeri lunghi né orari.'))
        if CONTO.search(norma(frase)) and NUMERI.search(n):
            g.append(('conto', 'non fai conti a mente: non dire nessun numero, scherzaci su.'))
        for m in self.futuro.finditer(n):
            parola = m.group(0)
            if parola in detto and (NON_SA.search(n) or r['sai'] in ('non_so', 'segreto')):
                continue
            g.append(('spoiler', 'hai nominato una cosa di cui non sai o non vuoi dire niente ("%s"): lasciala fuori.' % parola)); break
        x, nota = self.frase_chiusa(t, frase)
        if x and nota:
            g.append(('falso', nota))
        elif x and not any(c == 'spoiler' for c, _ in g):
            g.append(('spoiler', 'hai detto, o confermato, una cosa di cui non sai o non vuoi dire niente ("%s"): lasciala fuori.' % x))
        g += self.coerenza.problemi(t, detto, frase)   # quello che dice di se' non deve contraddire il resto del gioco
        m, nota = self.vietato('cuore', n, frase, 'trova un\'altra immagine: niente cuore.')
        if m and 'cuore' not in detto:
            g.append(('cuore', nota))
        m, nota = self.vietato('inventa', n, frase, 'hai inventato un particolare che non è scritto ("%s"): toglilo.')
        if m and m.group(0).split()[-1][:5] not in detto and m.group(0).split()[-1][:5] not in S.PAROLE_LECITE and not re.search(r"\b(?:immagin|vorrei|sogn|magari|sarebbe|niente|nessun|ne |senza|non c'e)", n[max(0, m.start() - 30):m.end()]):
            g.append(('inventa', nota % m.group(0)))
        m, nota = self.vietato('mostro', n, frase, 'del mostro non sai dare particolari: resta sul vago.')
        if m and m.group(0).split()[-1] not in detto:
            g.append(('mostro', nota))
        if GENERE.search(n):
            g.append(('genere', 'sei una ragazza: parla di te al femminile ("stanca", "sicura", "morta").'))
        if TERZA_PERSONA.search(n) and 'operatore' not in norma(frase):
            g.append(('ruoli', 'l\'operatore è lui, quello con cui stai parlando: dagli del tu.'))
        if stanza.vita > 600 and MALCONCIA.search(n) and 'scarp' not in n and not MALCONCIA.search(detto):
            g.append(('inventa', 'non sei ferita e non ti fa male niente: non inventare acciacchi.'))
        for m, nota, codice in [(RUOLI.search(n), 'hai confuso chi ha fatto che cosa: in cella ti ha chiusa Gino, l\'operatore ti ha salvata da lontano, Naomi è la sua ragazza.', 'ruoli'), (SIGNORE.search(n), 'non lo chiami "signore" né "caro".', 'tono')] + [(*self.vietato(c, n, frase, nota), codice) for c, codice, nota in STORIA]:
            if m and not (codice == 'inventa' and re.search(r"\bnon (?:ti |vi )?(?:l'ho|l'avevo|ho|avevo) vist", n)):
                g.append((codice, nota))
        m, nota = self.vietato('vuoto', n, frase, 'quello che è successo lo ricordi: la festa, i mostri, Gino che ti chiude in cella, lo scontro. Non ricordi solo come sei uscita dal ristorante.')
        if m and not set(modi) & {'fuga', 'memoria', 'memoria (di prima)'}:
            g.append(('inventa', nota))
        # lo rimprovera per una domanda normale: a lei fa piacere che lui parli. Va bene solo se l'ha provocata
        if r['atto'] != 'provoca' and (RIMPROVERO.search(n) or re.search(r',? genio[.?!]', t.lower())) and not set(modi) & {'insulto', 'avance', 'indovina', 'parolaccia'}:
            g.append(('rimprovero', 'non lo rimproverare: ti ha solo parlato, e a te fa piacere. Resta leggera.'))
        elif volte < 2 and GIA_CHIESTO.search(n) and not PARLA_DI_DETTO.search(norma(frase)):
            g.append(('rimprovero', 'non fargli notare che l\'ha già chiesto o che l\'hai già detto: ' + ('ridillo più corto, o da un altro lato.' if volte else 'rispondi e basta.')))
        if not r['ordini'] and re.search(r"^(?:\w+[,.]? )?vediamo (?:che|cosa|se (?!riesci|sei|sai|hai|ci)|un po)\b", n):
            g.append(('annuncia', 'dici che guardi ma non c\'è nessun ordine: rispondi con quello che sai già.'))
        if 'lui_giu' in modi and BRUSCA.search(n):
            g.append(('brusca', 'è giù di morale: niente rimproveri, stagli vicino.'))
        if domanda and set(modi[:1]) & {'eta'} and not RIFIUTO.search(t.lower()) and not RIFIUTO.search(n):
            g.append(('riservata', 'di questo non parli: non dare nessuna informazione, di\' che non vuoi rispondere.'))
        for c, (flag, sa_gia) in S.NON_VISTI.items():
            if c in fuoco and not r['ordini'] and any(x not in stanza.flag for x in flag) and CONTROLLATO.search(n) and not SINCERA.search(n) and not (sa_gia and re.search(sa_gia, n)):
                g.append(('controllato', 'di un posto dove non hai ancora guardato dici che è vuoto o che l\'hai controllato: non è vero. Di\' dove hai guardato e dove no.')); break
        if luce and re.search(r"\bverde\b|\bsbloccat\w*|\bapert\w*", n) and not re.search(r"\bross\w*|\bchius\w*|\bnon\b|\bancora\b", n) and not r['ordini']:
            g.append(('luce', S.SBLOCCO['controllo']))
        if CRUDELE.search(n):
            g.append(('crudele', 'su chi può essere morto, sugli ospiti, su Gino e sul capo niente ironia e niente cattiverie.'))
        m, nota = self.vietato('sorte', n, frase, 'come sta Naomi non lo sai: non darlo per certo, né in bene né in male.')
        if m and not re.search(r"\b(?:non (?:lo |ne )?so|spero|credo|sento|secondo me|convinta|scommett\w*|forse|se|magari|voglio (?:credere|pensare)|sono sicura che)\b", n):
            g.append(('sorte', nota))
        m, nota = self.vietato('passato', n, frase, 'non inventare niente sul tuo passato: usa solo quello che di te è scritto, oppure scherzaci su.')
        if m:
            g.append(('passato', nota))
        if any(flag not in stanza.flag and reg.search(n) for flag, reg in S.SCOPERTE) if S.SCOPERTE is not None else come_scena.vietato(S, self._senza_dette(t) if self.gia_dette else t, stanza.flag):   # scoperte della stanza: vietate finche' il flag non c'e'
            g.append(('scoperta', 'parli di una cosa che non hai ancora trovato: non la sai.'))
        elif S.SCOPERTE is None and DICE_DI_SI.search(n) and come_scena.vietato(S, frase, stanza.flag):   # l'ha nominata lui, e lei dice di si'
            g.append(('scoperta', 'quella cosa non l\'hai trovata: non dire che c\'è, di\' che da qui non la vedi.'))
        if S.SCENA != 13 and MAI_USCITA.search(n):
            g.append(('nega', 'da qualche parte sei arrivata: non dire che non sei mai uscita o entrata da nessuna parte.'))
        if 'indovina' in modi and INDOVINA.search(n):
            g.append(('indovina', 'non dire se ci ha preso o no, nemmeno per scherzo: né sì né no.'))
        if not r['ordini'] and INDIZIO.search(n):
            g.append(('indizio', 'non dire che cosa è utile o serve e che cosa no, e non suggerire dove cercare: non lo sai.'))
        elif not r['ordini'] and not fuoco and not self.elenco and CHE_PRENDO.search(norma(frase)) and {c['area'] for c in Stanza.cose_in(t)} & {c['area'] for c in S.COSE if any(stanza._manca(x[0]) for x in c.get('prima', []))}:
            g.append(('indizio', 'non indicare nessuna cosa della stanza: che cosa conti non lo sai, e scegliere tocca a lui. Dillo a modo tuo, parlando di te.'))
        if not set(modi) - {'qui_dentro', 'soluzione', 'codici', 'parere', 'cosa_facciamo', 'chip', 'capsule'} and SUO_SEGRETO.search(n) and not DEL_SEGRETO.search(norma(frase)):
            g.append(('indizio', 'ti ha chiesto della stanza, non di te: niente misteri, il tuo segreto qui non c\'entra. Di\' che cosa vedi, o che non lo sai.'))
        # il contenuto di una cosa scritta che non ha ancora letto
        for c in fuoco:
            f = S.LEGGIBILI.get(c)
            if f and not r['ordini'] and (f not in stanza.flag or c in S.ILLEGGIBILI) and (CONTENUTO.search(norma(frase)) and not all(DI_LUI.match(norma(y).replace("' ", "'")) for y in self.frasi(t)) or re.search(r"\b(?:c'e scritto|dice|parla di|titol\w*|parlano di)\b|\"", DI_FUORI.sub(' ', n))) and not NON_LETTO.search(n):
                g.append(('non letto', 'quella cosa non l\'hai letta: di\' che non sai che cosa c\'è scritto' + (' (è illeggibile).' if c in S.ILLEGGIBILI else '.'))); break
        if MARCHE.search(t):
            g.append(('segni', 'solo parole, niente parentesi, asterischi o simboli.'))
        parole = re.findall(r"[a-z]+", n)
        if len([w for w in parole if w in INGLESE]) >= 2 or set(parole) & {'company', 'anyway', 'maybe', 'nothing', 'something', 'whatever', 'really', 'news', 'checkpoint', 'the', 'you', 'mood', 'sorry', 'please'}:
            g.append(('inglese', 'solo italiano.'))
        m = FINTA.search(n)
        nega = re.search(r'\bnon (?:sono|siamo|e|sei|stiamo)\b|\bse (?:io )?(?:fossi|fosse|questo|sono)\b', n) or t.count('?') and re.search(r'gioc|robot|programm|artificial|finta|registrat|personagg', detto)
        if m and not nega and m.group(0) not in detto:
            g.append(('finta', 'parli come un\'assistente o come un gioco: sei una persona.'))
        strane = [p for p in re.findall(r"[a-zàèéìòù]+", t.lower()) if len(p) > 3 and not self._esiste(p) and norma(p) not in detto]
        if strane:
            g.append(('parola', 'la parola "%s" non esiste: usa parole comuni.' % strane[0]))
        m = next((x for x in PAROLACCE.finditer(n) if not x.group(0).startswith('maledett') or self.vietato('maledire', n[max(0, x.start() - 12):x.end()], frase, '')[0]), None)
        if m:
            g.append(('parolaccia', 'tu non dici "%s": niente parolacce né insulti.' % m.group(0)))
        if not r['ordini'] and any(FA.search(re.sub(r'\b(?:se|quando|che|finche|appena) (?:non )?(?:ci |lo |la |mi )?(?:vado|avvicino|esco|apro|prendo|leggo)', ' ', re.sub(r'\bl[oa] prendo (?:con|senza|corto|lungo)\b', ' ', norma(y).replace("' ", "'")))) for y in self.frasi(t) if not y.endswith('?')) and not re.search(r"\?\s*$", t):
            g.append(('annuncia', 'dici che fai una cosa ma non c\'è nessun ordine: ' + ('è una domanda, resta dove sei e rispondi.' if domanda else 'o scegli l\'ordine giusto, o non dire che lo fai.')))
        if r['atto'] == 'ordine' and not domanda and not r['ordini'] and re.match(r"(?:va bene|ok|vediamo|d'accordo|certo|subito|ci provo|volentieri|agli ordini|eccomi|fatto|arrivo|uhm ok|sper(?:o|iamo))\b", n) and not re.search(r'\b(?:pero|prima|non posso|non lo|non la|non ci|quale|dove|resto|aspetto)\b', n):
            g.append(('annuncia', 'dici di sì ma non c\'è nessun ordine: scegli la voce giusta dell\'elenco, o spiega perché non lo fai.'))
        for f in self.frasi(t):
            nf = norma(f)
            if len(nf.split()) >= 5 and any(difflib.SequenceMatcher(None, nf, e).ratio() > 0.85 for e in self.esempi):
                g.append(('copia', 'questa frase è copiata dagli esempi: dilla con parole nuove.')); break
        for v in recenti:
            nv = norma(v).replace("' ", "'")
            if len(n) > 14 and (n == nv or difflib.SequenceMatcher(None, n, nv).ratio() > 0.8):
                g.append(('ripete', 'l\'hai già detto quasi uguale: dillo più corto, o da un altro lato' + (', senza fargli notare che si ripete.' if volte < 2 else '; che te l\'ha già chiesto puoi dirlo, ma con garbo.'))); break
        return g
