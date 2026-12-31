# I dialoghi guidati della storia (vocabolari os_NNN): Rio ha appena fatto una domanda del gioco e aspetta. La scheda sta in ../stanze/NNN/gioco.json, "dialoghi"; le risposte previste negli elenchi italiani del gioco.
# Spento finche' in stanze_attive.json non c'e' "dialoghi": true (scena.py, DIALOGHI): allora qui non passa niente e il servizio risponde fuori_scena come sempre.
# REGOLA DELL'UTENTE: una risposta prevista detta chiaramente parte subito. Se e' il modello a dedurre quale ha lo stesso senso, Rio chiede SEMPRE conferma ("Quindi mi stai dicendo di...?"), in ogni classe.
#   Se nessuna somiglia, Rio risponde a parole sue e la domanda resta aperta. Non esiste un passaggio che salti la conferma.
# Classi: A e C = come sopra; B = solo quello che e' detto chiaramente, il resto e' chiacchiera; D = enigma: le risposte non arrivano mai al modello, Rio non le nomina e non dice se ci e' vicino; E = tace (scena.dialogo).
# Al modello vanno solo la domanda e le frasi italiane delle risposte. Quello che succede dopo ("strade", "dice", "cambia") e' il futuro: non si legge nemmeno.
import functools, json, os, re, string
import scena, conferme
import motore_locale as M
import domanda_ordini as D
from controlli import classe
from detto import detto, piana as _piana

piana = functools.lru_cache(50000)(_piana)   # le frasi degli elenchi sono sempre le stesse
LETTERE = string.ascii_uppercase + string.ascii_lowercase
SOLO_ESATTE = {'rio', 'hello', 'hey you', 'hi', 'hey rio'}   # chiamarla o salutarla non e' una risposta: vale solo detta cosi' com'e'
SOGLIA = 0.65          # quanto dev'essere probabile che una delle risposte abbia lo stesso senso, perche' Rio chieda conferma. Da misurare con prove/dialoghi_vero.py
CAPO = re.compile(r"^(?:(?:eh|beh|ah|oh|uhm|ok|okay|allora|senti|ehi|rio|dai) )+")
CODA = re.compile(r"(?: (?:rio|dai|grazie|per favore|per piacere))+$")
SI_E_POI = re.compile(r"^(?:(?:si|esatto|certo|ok) )+")
INTERROGA = re.compile(r"(?:perche|(?:a|di|da|per|con) (?:che|chi|cosa|te)|che(?! (?:schifo|seccatura|noia|barba|palle))|cosa|cos|come(?! (?:vuoi|ti pare|prima|l altra))|chi(?! lo sa)|qual|quale|quali|dove|quando|quanto|e (?:tu|te|a te|poi)|puoi|potresti|me lo|mi senti|hai|sei|stai(?! (?:calma|tranquilla|zitta|attenta|ferma|indietro|giu))|vuoi|tu|riesci)\b(?! ho\b)")   # cosi' cominciano le risposte previste che sono domande: con le altre un "?" vuol dire che non e' una risposta chiara
NO_SECCO = re.compile(r"no+(?: (?:no+|grazie|rio))*$")
DOMANDA = """# FUORI SCENA: CHE COSA TI HA RISPOSTO?
Non rispondere come Rio. Rio ha appena detto all'operatore: "%s"
Queste sono le risposte che il gioco conosce:
%s
0. nessuna di queste

L'OPERATORE DICE: "%s"

Quale risposta vuol dire LA STESSA COSA di quello che ha detto lui? Conta il senso, non le parole: deve poterla mettere al posto della sua frase senza cambiare niente.
Scrivi 0 se parla d'altro, se fa una domanda o una battuta che nell'elenco non c'è, se racconta qualcosa, se dice solo una parte o qualcosa in più che cambia il senso. Nel dubbio, 0.
Scrivi solo la lettera, oppure 0."""
CORNICI = ('Quindi mi stai dicendo %s?', 'Fammi capire: mi stai dicendo %s?', 'Aspetta, mi stai dicendo %s?')
CORNICI_CHIEDE = ('Quindi mi stai chiedendo %s?', 'Fammi capire: mi stai chiedendo %s?')
RIFIUTO = ('Ok, ho capito male io. Dimmi tu.', 'Va bene, non era quello. Allora?', 'Come non detto. Allora, dimmi.')
SI_O_NO = ('Allora dimmelo chiaro: sì o no?', 'Così non capisco. Sì o no?')
VERBI = {'aspetta': 'aspettare', 'corri': 'correre', 'torna': 'tornare', 'ritorna': 'ritornare', 'rientra': 'rientrare', 'vai': 'andare', 'controlla': 'controllare', 'guarda': 'guardare', 'cerca': 'cercare', 'cammina': 'camminare', 'entra': 'entrare', 'esci': 'uscire',
         'scappa': 'scappare', 'spara': 'sparare', 'combatti': 'combattere', 'apri': 'aprire', 'prendi': 'prendere', 'usa': 'usare', 'fai': 'fare', 'stai': 'stare', 'resta': 'restare', 'continua': 'continuare', 'lascia': 'lasciare', 'uccidi': 'uccidere',
         'ferma': 'fermare', 'colpisci': 'colpire', 'attacca': 'attaccare', 'calmati': 'calmarmi', 'nasconditi': 'nascondermi', 'alzati': 'alzarmi', 'fermati': 'fermarmi', 'fidati': 'fidarmi', 'sbrigati': 'sbrigarmi', 'allontanati': 'allontanarmi',
         'usalo': 'usarlo', 'usala': 'usarla', 'aprilo': 'aprirlo', 'aprila': 'aprirla', 'controllalo': 'controllarlo', 'controllala': 'controllarla', 'dillo': 'dirlo', 'fallo': 'farlo'}
PERSONA = re.compile(r"\b(?:mi|ti|me|te|io|tu|mio|mia|miei|mie|tuo|tua|tuoi|tue|sono|sei|stai|ho|hai|vuoi|puoi)\b")   # girare la persona a macchina riesce male: allora la si ripete fra virgolette
SVELA = re.compile(r"\bci sei quasi\b|\b(?:quasi|ci sei) (?:giust\w*|esatt\w*|vicin\w*)|\bfuoc(?:hino|herello)\b|\bacqua acqua\b|\bvicin\w* alla (?:risposta|soluzione|parola|verita)|\bci (?:sei|stai) (?:andando |andato |arrivando )?(?:vicin\w*|arrivando)\b"
                   r"|\b(?:risposta|parola|quell[ao]|cosa) (?:giust|esatt|sbagliat|corrett)\w*|\bindovin\w*|\bsbagliat\w*|^(?:(?:si|ah|ok|ecco|bravo) )*(?:esatto|giusto|corretto|bravo)\b|\b(?:e|era) (?:giust|esatt|corrett)[oa]\b|\b(?:e|era) proprio (?:quell[oa]|lui|lei)\b|\bnon e (?:quell[oa]|quest[oa])\b|\bpotrebbe essere (?:quell[oa]|giust\w*)\b")
SOLITE = {'altro', 'dopo', 'di nuovo', 'fatto', 'dico', 'passo', 'nome', 'ragazza', 'sotto'}   # stanno negli elenchi degli enigmi ma sono parole di tutti i giorni, non soluzioni
RISERVA_D = ('Non lo so, davvero. Pensaci tu.', 'Mah. Io non ci arrivo.', 'Non chiederlo a me, operatore.')


# ------------------------------------------------------------------ le risposte previste
@functools.lru_cache(None)
def opzioni(n, voc):
    """[(i pezzi come li vuole il gioco, [le frasi italiane])] nell'ordine dell'elenco"""
    r = {}
    with open(scena.lista(n, voc), encoding='utf-8') as fh:
        for x in fh:
            p = x.rstrip('\n').split('\t')
            if p[0] == 'F' and len(p) >= 8 and p[6]:
                r.setdefault(p[6], []).append(p[7])
    return [(tuple(k.split('|')), v) for k, v in r.items()]


def _valide(rio):
    """Quelle che il gioco accetta adesso (se manda "ordini")"""
    x = rio.dialogo
    return [o for o in opzioni(x['scena'], x['voc']) if not rio.validi or tuple(y.lower() for y in o[0]) in rio.validi]


@functools.lru_cache(None)
def _comuni():
    """Le frasi che stanno negli elenchi di almeno due dialoghi che non sono enigmi ("sì", "non lo so", "grazie"): nominarle non svela niente"""
    quante = {}
    for n in range(100):
        for voc, x in scena.dialoghi(n).items():
            if x.get('classe') != 'D':
                for f in {piana(f) for _, l in opzioni(n, voc) for f in l}:
                    quante[f] = quante.get(f, 0) + 1
    return {f for f, q in quante.items() if q > 1}


@functools.lru_cache(None)
def _segrete(n, voc):
    """Le risposte di un enigma, senza l'articolo davanti. Solo per controllare che Rio non le dica: al modello non arrivano."""
    r = set()
    for _, l in opzioni(n, voc):
        for f in l:
            nome = re.search(r"\b(?!Rio\b)[A-Z]\w+", f)
            c = re.sub(r"^(?:il|lo|la|l|i|gli|le|un|uno|una|dei|degli|delle|del|della|dell) ", '', piana(f).replace("'", ' '))
            if nome or piana(f) not in _comuni() and any(len(w) > 3 for w in c.split()):
                r.add(' '.join(c.split()))
                if nome and nome.group(0).lower() != c:
                    r.add(nome.group(0).lower())
    return r - SOLITE


# ------------------------------------------------------------------ prima e dopo la frase
def apri(rio, d):
    """Siamo in un dialogo guidato? La sua scheda, o None. Una domanda di conferma vale solo nel dialogo in cui e' stata fatta."""
    x, suo = scena.dialogo(d['scena'], d['contesto']), (rio.conferma or {}).get('dialogo')
    if not x:
        if suo:
            rio.conferma = None
        return None
    if suo != d['contesto']:
        rio.conferma = None
    rio.chiesta_uscita, rio.in_sospeso, rio.oltre_attesa = False, None, ''
    return dict(x, scena=d['scena'], voc=d['contesto'], domanda=(x.get('domanda') or _ultima(rio, d)).replace('"', "'"), scelta=None)


def _ultima(rio, d):
    """La scheda non ha la domanda: l'ultima battuta sentita"""
    sentite = list(d['dette']) or [x['n'] for x in rio.diario.righe[-12:] if x.get('e') == 'voce' and isinstance(x.get('n'), int)]
    return next((t for t in (rio.stanza.voci.get(n) for n in reversed(sentite)) if t), '')


def chiudi(rio, r):
    """La scena ha la sua regia: niente voci registrate, gesti o espressioni, solo le parole. In un enigma, ultimo controllo su quello che dice."""
    r['dialogo'] = rio.dialogo['scelta']
    if r['via'] == 'programma':
        return r
    r['battuta'], r['gesto_n'], r['umore_base'] = None, 0, 0
    if problemi(rio, r['dice']):
        sane = ' '.join(f for f in rio.controlli.frasi(r['dice']) if not problemi(rio, f))
        nuovo = sane if len(sane.split()) >= 3 else rio.caso.choice([x for x in RISERVA_D if x not in rio.memoria.dette(3)] or RISERVA_D)
        r['problemi'].append('enigma (tolto alla fine): ' + r['dice'])
        if rio.memoria.scambi and rio.memoria.scambi[-1]['rio'] == r['dice']:
            rio.memoria.scambi[-1]['rio'] = nuovo
        r['dice'] = nuovo
    return r


def problemi(rio, testo):
    """In un enigma Rio non nomina una risposta che lui non ha detto e non dice se ci e' vicino. (La forma e' quella dei controlli.)"""
    x = rio.dialogo
    if not x or x['classe'] != 'D' or not testo:
        return []
    t = ' %s ' % ' '.join(piana(testo).replace("'", ' ').split())
    noto = ' %s ' % ' '.join(piana(' '.join([x['domanda'], (rio.richiesta or {}).get('testo') or ''] + [s['op'] for s in rio.memoria.scambi[-3:]])).replace("'", ' ').split())
    if SVELA.search(t.strip()) or any(' %s ' % s in t and ' %s ' % s not in noto for s in _segrete(x['scena'], x['voc'])):
        return [('enigma', 'la risposta non la sai: non fare esempi, non suggerire niente, e non dire se quello che ha detto è giusto, sbagliato o vicino.')]
    return []


# ------------------------------------------------------------------ che cosa ha risposto
def _interroga(f):
    return INTERROGA.match(piana(f).replace("'", ' '))


def chiara(rio, frase):
    """La risposta prevista che ha detto con le parole dell'elenco (o un si' o un no senza dubbi), o None. Niente modello."""
    o, n, v = _valide(rio), piana(frase), rio.vicino
    buona = lambda f: '?' not in frase or _interroga(f)
    if rio.in_lista and v and v['ordine']:   # il gioco l'ha riconosciuta e il testo e' proprio quello
        k = tuple(y.lower() for y in v['ordine'])
        for x in o:
            if tuple(y.lower() for y in x[0]) == k and buona(v['testo']) and (piana(v['testo']) == n or detto(v['testo'], frase)):
                return x
    forme = [n] if rio.dialogo['classe'] == 'D' else list(dict.fromkeys((n, CODA.sub('', n), CAPO.sub('', n), CODA.sub('', CAPO.sub('', n)))))
    for w in forme:
        for x in o:
            if any(piana(f) == w and buona(f) for f in x[1]):
                return x
    if rio.dialogo['classe'] != 'D' and '?' not in frase:
        if NO_SECCO.match(n):
            return _con(o, 'no')
        if re.search(r"\bsi\b", n) and conferme.risposta(frase, None) == 'si':
            return _con(o, 'si')
    return None


def _con(o, parola):
    return next((x for x in o if any(piana(f) == parola for f in x[1])), None)


def quale(rio, frase, o):
    """Il modello: quale risposta ha lo stesso senso? Una lettera sola. Ritorna (risposta o None, numeri per il registro)."""
    o = [x for x in o if ' '.join(x[0]).lower() not in SOLO_ESATTE][:len(LETTERE)]
    if not o:
        return None, None
    righe = '\n'.join('%s. %s' % (l, ' / '.join(x[1][:3])) for l, x in zip(LETTERE, o))
    t = DOMANDA % (rio.dialogo['domanda'] or '...', righe, frase.strip().replace('"', "'"))
    opz = {'temperature': 0, 'max_tokens': 2, 'grammar': 'root ::= ' + ' | '.join('"%s"' % x for x in '0' + LETTERE[:len(o)]), 'logprobs': True, 'top_logprobs': 20, **M.posto(1)}
    if rio.seme is not None:
        opz['seed'] = rio.seme + rio.n
    g = M.chiedi(rio.porta, D.messaggi(rio, t, t), None, **opz)
    p = {}
    for tok, q in g['primi'] or [(g['testo'], 1.0)]:
        tok = tok.strip()
        if len(tok) == 1 and tok in '0' + LETTERE[:len(o)]:
            p[tok] = p.get(tok, 0.0) + q
    tutto = sum(p.values())
    scelte = sorted((x for x in p if x != '0'), key=lambda x: -p[x])
    si = sum(p[x] for x in scelte) / tutto if tutto else 0.0   # due modi vicini di dire la stessa cosa si dividono la probabilita': conta la somma
    x = o[LETTERE.index(scelte[0])] if scelte else None
    return x if x and si >= SOGLIA else None, {'scelta': ' '.join(x[0]) if x else '', 'p': round(si, 3), 'sua': round(p[scelte[0]] / tutto, 3) if x else 0.0, 'ms': g['totale']}


def capisci(rio, frase):
    """Al posto di RioNelGioco._ordine(): ritorna la risposta (parte una risposta prevista, o Rio chiede conferma), oppure None e la risposta la scrive il modello (rio.capita dice come)."""
    x = rio.dialogo
    attesa, rio.conferma, rio.chiesta_uscita = rio.conferma, None, False   # vale per questa frase e basta
    vicino_no = lambda: setattr(rio, 'vicino', None)   # "forse ha detto...": in un dialogo svelerebbe una risposta
    k = classe(frase, False)
    rio.capita = {'intesa': frase, 'note': _nota(x), 'k': k if k in ('domanda', 'parere', 'ordine') else 'libera', 'incerta': False}
    if attesa:
        u = attesa['unita'][0]
        sua = next((o for o in _valide(rio) if ' + '.join(o[0]) == u['ordini'][0]), None)
        s = conferme.risposta(frase, None, False, rio.sicurezza, True)   # "Si'?": il punto interrogativo lo mette il riconoscitore
        n = piana(frase)
        if sua and s != 'si' and '?' not in frase and SI_E_POI.sub('', n) != n and any(piana(f) == SI_E_POI.sub('', n) for f in sua[1]):
            s = 'si'   # "Si', aspetta."
        if s == 'si' and sua:
            return _manda(rio, frase, sua, 'confermato')
        if s == 'no':
            return _dice(rio, frase, SI_O_NO if any(piana(f) == 'no' for f in (sua or ((), ()))[1]) else RIFIUTO, 'lascia')
        r = s == 'dubbio' and rio._ripeti(frase, attesa, None)
        if r:
            return r
    o = chiara(rio, frase)
    if o:
        return _manda(rio, frase, o, 'conosciuto')
    vicino_no()
    if x['classe'] in 'AC':
        o = _valide(rio)
        if '?' not in frase and conferme.risposta(frase, None, False, rio.sicurezza) == 'dubbio' and _con(o, 'si'):   # "C.", "Sicuro": un si' storpiato o a mezza bocca. Non serve il modello
            return _chiede(rio, frase, _con(o, 'si'))
        rio._insieme(frase)
        o, x['scelta'] = quale(rio, frase, o)
        if o:
            rio._smetti()
            return _chiede(rio, frase, o)
    return None


def _nota(x):
    r = ['Siete nel mezzo di un momento della storia' + (': gli hai appena detto "%s" e la cosa resta aperta' % x['domanda'] if x['domanda'] else '') + '. Reagisci a quello che ha detto adesso, a parole tue, in una o due frasi corte. Non rispondere al posto suo, non decidere niente e non dire che cosa succede dopo.']
    if x['classe'] == 'D':
        r.append('Quello che manca non lo sai nemmeno tu: non fare esempi, non dare suggerimenti, non dire se quello che ha detto è giusto, sbagliato o vicino.')
    return r


# ------------------------------------------------------------------ le tre cose che puo' fare
def _manda(rio, frase, o, via):
    ordine = ' + '.join(o[0])
    rio.passi_scelti, rio.tenuti, rio.passi_dove, rio.permessi, rio.lasciata = [[list(o[0])]], [ordine], [rio.dialogo['voc']], {ordine.lower(): via}, -9
    r = rio._vuoto(frase, 'dialogo')
    r.update(tipo='ordine', classe='dialogo ' + rio.dialogo['classe'], ordini=[ordine], ordini_it=[o[1][0]])
    rio.memoria.aggiungi(frase, '', (), 'ordine')
    rio.ultima_registrata, rio.in_sospeso = False, None
    return r


def _dice(rio, frase, scelte, via):
    r = rio._vuoto(frase, via)
    r.update(tipo='domanda', classe='dialogo ' + rio.dialogo['classe'], dice=rio.caso.choice([x for x in scelte if x not in rio.memoria.dette(3)] or list(scelte)))
    rio.memoria.aggiungi(frase, r['dice'], (), 'domanda')
    rio.ultima_registrata, rio.in_sospeso = False, None
    return r


def _chiede(rio, frase, o):
    r = _dice(rio, frase, domande(o[1]), 'conferma')
    rio.conferma = {'unita': [{'voce': None, 'ordini': [' + '.join(o[0])], 'via': None, 'frase': frase}], 'volte': 1, 'dialogo': rio.dialogo['voc']}
    return r


def domande(frasi):
    """I modi di chiedere conferma di una risposta prevista"""
    n = [piana(f) for f in frasi]
    if 'si' in n or 'no' in n:
        return [c % ('di sì' if 'si' in n else 'di no') for c in CORNICI]
    if _interroga(frasi[0]):
        return [c % ('"%s"' % frasi[0]) for c in CORNICI_CHIEDE]
    w = frasi[0].split(' ', 1)
    if piana(w[0]) in VERBI and not (len(w) > 1 and (PERSONA.search(piana(w[1]).replace("'", ' ')) or ' e ' in w[1])):
        return [c % ' '.join(['di', VERBI[piana(w[0])]] + w[1:]) for c in CORNICI]
    return [c % ('"%s"' % frasi[0]) for c in CORNICI]
