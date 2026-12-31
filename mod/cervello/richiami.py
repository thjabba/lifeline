# Quello che lui ha raccontato a Rio, per tutta la partita (SEN-06). Tre cose: non si perde piu' niente, ogni tanto e' lei a riprendere una cosa sua, e le cose si chiamano col nome che usa lui.
# Regola: si tengono le PAROLE DI LUI, non un riassunto. Cosi' un richiamo non puo' essere inventato; se la risposta gli mette in bocca una cosa mai detta, 'problemi' la fa rifare.
# Tutto sta in rio.moduli['richiami'], quindi va con la memoria e con i salvataggi: caricato un salvataggio, quello detto dopo non c'e'. Qui non si tiene niente da parte.
#   cose   [{n, ora, g, p, x, v, u, no}]   una confidenza: n = numero della frase, g = genere, p = quanto vale come richiamo (0 = mai di sua iniziativa), x = parole sue, v = volte ripresa, u = quando l'ultima, no = suggerita e lasciata cadere
#   detti  ['n \t ora \t lui \t rio']      gli altri scambi, quando escono dagli ultimi che il modello vede
#   note, te                              ricordi scritti dal modello (di lui, di lei) che non stanno piu' negli ultimi 60
#   liberi = chiacchiere dall'ultimo richiamo; dato = il suggerimento di questa frase; parole = {'stanza:cosa': nome che usa lui}; ritorni = momenti gia' avuti
import functools, re, time
from diario import piatta, quando

ORA = time.time             # nelle prove si cambia
PASSO, PASSO_SUO = 6, 9     # dopo quante chiacchiere un richiamo; se in questa frase sta gia' raccontando qualcosa di se', piu' tardi
LONTANA, ANCORA = 5, (1800, 40)   # una cosa si riprende dopo almeno 5 frasi; una gia' ripresa (al massimo due volte) dopo mezz'ora e 40 frasi
DETTI = 3000                # scambi tenuti; le confidenze tutte
RITORNI = ('T15', 'T18', 'T22')   # momenti in cui una cosa vera detta da lui conta di piu': una volta ciascuno, senza aspettare il turno
RARI = ('T20', 'T21', 'T22')      # qui le chiacchiere sono fuori posto: richiami piu' radi

_MIO = r"\b(?:mi[oa]|mie|miei) (?:\w+ ){0,2}?"
GENERI = [(g, p, re.compile(x)) for g, p, x in (   # vale il primo che si riconosce
    ('dura', 0, r"\b(?:mort[oaie]|(?<!da )morire|muor\w+|funeral\w*|lutto|malat\w*|malattia|tumor\w*|cancro|ospedal\w*|operat[oa] (?:al|alla|d')|depress\w*|ansia|panico|divorzi\w*|separat[oaie]|licenziat\w*|incidente|suicid\w*|violen\w*|psic\w+|mi (?:ha|hanno) (?:lasciat|tradit|picchiat|menat)\w*|non c' e piu|non ci sono piu|mi manca\w*|mancat[oaie]|piang\w*|pianto|sol[oa] come|debit[oi]|galera|carcere)\b"),
    ('nome', 0, r"\bmi chiamo \w+|\bil mio nome e\b"),
    ('corpo', 0, r"\bmi (?:fa|fanno) male\b|\b(?:mi )?sono ferit\w*|\bho (?:un|una) (?:taglio|ferita|botta)\b|\bmi sono (?:slogat|rott|tagliat|fatt[oa] male)\w*|\bmi gira la testa\b"),
    ('promessa', 5, r"\b(?:te ne|te l[oaie]|ti) (?:porto|portero|offro|offriro|compro|comprero|regalo|regalero|preparo|cucino|insegno|insegnero|faccio (?:vedere|sentire|assaggiare|provare|conoscere)|presento|presentero|pago|paghero)\b|\bte lo prometto\b|\bti prometto\b|\bpromesso\b|\b(?:mi devi|ti devo) (?:un|una|due)\b"),
    ('animali', 6, _MIO + r"(?:can[ei]|cagnolin\w*|cagnett\w*|gatt\w+|micio|micia|conigli\w*|cricet\w*|pappagall\w*|tartarug\w*|cavall[oi]|pesc[ei]|canarin\w*)\b|\b(?:ho|abbiamo|avevo|avevamo|ha|tengo) (?:un|uno|una|due|tre|quattro|cinque|sei|dei|delle) (?:\w+ )?(?:can[ei]|cagnolin\w*|gatt\w+|conigli\w*|cricet\w*|pappagall\w*|tartarug\w*|cavall[oi]|pesc[ei] ross[oi]|canarin\w*)\b"),
    ('famiglia', 6, _MIO + r"(?:sorell\w*|fratell\w*|madre|mamma|padre|papa|babbo|nonn[oaie]|zi[oaie]|cugin[oaie]|figli\w*|mogli\w*|marit[oi]|genitor[ei]|famiglia|nipot\w+|suocer\w+|cognat\w+|gemell\w+)\b|\b(?:ho|abbiamo|avevo) (?:un|una|due|tre|quattro|cinque) (?:\w+ )?(?:sorell\w*|fratell\w*|figli\w*|nipot\w*|gemell\w*)\b|\bsono figli[oa] unic[oa]\b"),
    ('amici', 4, _MIO + r"(?:amic\w+|coinquilin\w+|compagn[oaie]|colleg\w+|vicin[oaie] di casa|capo|prof\w*|maestr[oa]|ex)\b"),
    ('lavoro', 5, r"\b(?:faccio|facevo) (?:il|lo|la|l') \w+|\b(?:lavoro|lavoravo) (?:come|in|da|con|per|nel\w*|al\w*|a|di)\b|\b(?:di|per) (?:lavoro|mestiere) (?:faccio|io|sono)\b|\bil mio (?:lavoro|mestiere|ufficio|negozio)\b|\bsono (?:un |una )?(?:idraulic|elettricist|programmator|infermier|medic|insegnant|maestr|professor|cuoc|camerier|commess|operai|studente|studentessa|avvocat|architett|ingegner|barist|autist|meccanic|falegnam|parrucchier|pensionat|impiegat|musicist|fotograf|giornalist|poliziott|pompier|contadin|muratore|grafic)\w*|\bstudi(?:o|avo|ando) (?!il |la |lo |quest|quel|come)\w+|\bvado (?:a scuola|all' universita)\b|\b(?:in|al mio|del mio) ufficio\b"),
    ('compleanno', 5, r"\b(?:il )?mio compleanno\b|\bcompio (?:gli )?\w+|\bho \w+ anni\b"),
    ('posto', 4, r"\b(?:vivo|abito|abitavo|vivevo|sono nat[oa]|sono cresciut[oa]) (?:a|ad|in|al|vicino|con|da)\b|\bvengo da\b|\bcasa mia (?:e|sta|si|ha|c' e)\b"),
    ('paure', 4, r"\bho (?:sempre avuto |una )?(?:paura|fifa|terrore) (?:di|del|dell'|dei|degli|della|delle)\b|\bmi (?:fa|fanno|faceva|facevano) (?:\w+ )?(?:paura|schifo|senso|impressione)\b|\bsono (?:claustrofobic|allergic)\w*"),
    ('passato', 5, r"\bda (?:piccol[oa]|bambin[oa]|ragazz[oa]|ragazzin[oa])\b|\bquando (?:ero|avevo|andavo|facevo|abitavo|vivevo)\b|\bho sognato\b|\b(?:a|alle|al) (?:scuola|elementari|medie|liceo|militare) (?:mi|io|avevo|ero|facevo|c' era)\b|\b(?:l' (?:anno|estate|inverno) scors[oa]|l' altr[oa] (?:giorno|sera|ieri)|ieri|stamattina|stanotte|una volta) (?:\w+ ){0,2}(?:ho|sono|abbiamo|siamo|mi|avevo)\b"),
    ('gusti', 4, r"\b(?:mi|a me) (?:\w+ )?(?:piac\w+|diverte|divertono)\b|\bvado (?:matt[oa]|pazz[oa]) per\b|\bnon sopporto\b|\badoro\b|\b(?<!ti )odio (?:il|lo|la|l'|i|gli|le|quando|chi)\b|\bpreferisco\b|" + _MIO + r"(?:\w+ )?preferit[oaie]\b|\bsono (?:un |una )?(?:tifos|appassionat|golos|fan)\w*|\btifo\b"),
    ('abitudini', 4, r"\b(?:suono|colleziono|cucino|dipingo|disegno|corro|nuoto|pesco|ballo|canto) \w+|\b(?:sto|stavo) imparando\b|\bso (?:cucinare|suonare|nuotare|guidare|disegnare|cantare|ballare|cucire|giocare)\b|\bnon so (?:cucinare|suonare|nuotare|guidare|disegnare|cantare|ballare|cucire)\b|\bio (?:prendo|bevo|mangio|dormo|leggo|guardo|gioco|vado|faccio|metto|mi) (?:\w+ )?(?:sempre|mai|ogni|tutt[ei])\b|\b(?:ogni|tutte le|tutti i) (?:sera|mattina|mattine|sere|giorn[oi]|domenica|sabato|estate|anno) (?:io |mi |vado|faccio|mangio|bevo|leggo|gioco|corro)|\banch' io ho \w+|\banche io ho \w+"),
)]
PROMESSA = GENERI[3][2]
PESO = {g: p for g, p, _ in GENERI}
# parla del gioco e non della sua vita: si ricorda, ma non e' una cosa sua da riprendere
STORIA = re.compile(r"\bnaomi\b|\bmostr[oi]\b|\bcreatur\w*|\bstazione (?:spaziale|orbitante)\b|\bhotel\b|\bcell[ae]\b|\barmadiett\w*|\bpistol\w*|\bcapsul\w*|\bcodic[ei]\b|\bmapp[ae]\b|\btelecamer\w*|\bmonitor\b|\bcorridoio\b|\b(?:quest[aeio]|sul|la|una) (?:stanza|gioco|partita|schermo|pulsant\w+)\b|\bpremi\b|\bpuls\w+\b|\boperator\w*|\bjsl\b|\bfesta\b|\bmia (?:ragazza|fidanzata)\b")
# temi per cui il gioco ha una scena apposta: prima di quel momento Rio non li tira fuori da sola
RISERVATI = ((re.compile(r"\bmamma\b|\bmadre\b|\bgenitori\b|\bpadre\b|\bpapa\b|\bfavol\w*|\bfiab\w*|\bparola preferita\b"), 'T99'), (re.compile(r"\bterra\b|\bcena\b|\bappuntamento\b|\bspos\w+|\bfidanzat\w*|\bbaci\w*|\binnamorat\w*|\bamore\b"), 'T19'))
# argomenti della scheda dopo i quali un richiamo stona, e quelli in cui una domanda resta una chiacchiera
NO_ARGOMENTI = {'mostri', 'scontro', 'pistola', 'insulto', 'parolaccia', 'avance', 'lui_giu', 'lui_ferito', 'codici', 'soluzione', 'cosa_facciamo', 'finale', 'rumore', 'istruzioni', 'ia', 'indovina', 'cerchi', 'salvare', 'fretta', 'naomi', 'chi_e_naomi', 'soccorsi', 'andarsene', 'memoria', 'la_sua_voce'}
CHIACCHIERE = {'gusti', 'divagazione', 'parere', 'come_stai', 'complimento', 'grazie', 'ride', 'barzelletta', 'canta', 'cose_piccole', 'saluto', 'lui_famiglia', 'amica', 'moda', 'lingue', 'fantasmi', 'leggende', 'eta', 'qui_dentro', 'aspettare', 'paura_mia', 'hotel', 'lavoro', 'chi_sei', 'terra', 'nome_che_suona'}
DOMANDA = re.compile(r"^(?:(?:rio|ehi|ma|e|allora|senti|scusa|dai|ok|si|no|beh|poi|quindi) )*(?:chi|cosa|che|come|dove|quando(?! (?:ero|avevo|andavo|facevo|abitavo|vivevo|lavoravo))|quant\w+|qual\w*|perche|hai|sei|sai|ti ricordi|ricordi|vuoi|puoi|riesci|secondo te|credi|pensi|c' e|ci sono|se|magari|immagina|facciamo finta|fingi|metti che|dimmi|raccontami|parlami|spiegami|promettimi|prometti)\b")
RICORDA = re.compile(r"\b(?:ti )?ricordi\b|\bti ho (?:mai |gia |appena )?(?:detto|raccontato|parlato|confidato|promesso)\b|\bti (?:dicevo|raccontavo|parlavo)\b|\bsai (?:di me|qualcosa di me|tutto di me)\b|\bmi conosci\b|\bcome si chiam\w+ (?:mi[oa]|i miei|le mie)\b|\bte lo ricordi\b|\bdimenticat\w*")
GENERALE = re.compile(r"\b(?:sai|ricordi) (?:qualcosa |tutto )?di me\b|\bti (?:ho|avevo) (?:detto|raccontato) (?:di me|finora|fino a adesso|fino ad ora|fin qui)\b|\b(?:cosa|che) ti ho (?:detto|raccontato)$|\bmi conosci\b|\bte lo ricordi quello che ti ho (?:detto|raccontato)\b")
ALL_INIZIO = re.compile(r"\bprim[ae] cos[ae]\b.*\b(?:detto|raccontato|parlato)\b|\ball' inizio\b.*\b(?:detto|raccontato|parla\w+)\b|\b(?:detto|raccontato|parla\w+)\b.*\ball' inizio\b")
CERCA = [(set(g.split()), re.compile(x)) for g, x in (
    ('nome', r"\bcome mi chiamo\b|\b(?:il|sai il|qual e il) mio nome\b|\bchi sono io\b"),
    ('lavoro', r"\b(?:che|quale) (?:lavoro|mestiere) (?:faccio|facevo)\b|\bche cosa faccio (?:di lavoro|nella vita)\b|\bcosa faccio (?:di lavoro|nella vita|io)\b|\bdove lavoro\b|\b(?:cosa|che) studio\b|\bdel mio lavoro\b"),
    ('posto', r"\bdove (?:abito|vivo|sono nat[oa])\b|\bda dove vengo\b|\bdi dove sono\b"),
    ('paure', r"\bdi (?:che cosa|cosa|che) (?:ho|avevo) (?:\w+ )?paura\b|\b(?:cosa|che) mi fa (?:\w+ )?paura\b|\bmie paure\b"),
    ('gusti', r"\b(?:cosa|che|chi|quale|quali) (?:\w+ )?mi piac\w+|\b(?:qual e|quale) (?:il|la) mi[oa] \w+ preferit|\bmiei gusti\b"),
    ('compleanno', r"\bquanti anni ho\b|\bquando (?:e|sara) il mio compleanno\b|\bquando (?:compio|sono nat[oa])\b"),
    ('famiglia', r"\b(?:la |della )?mia famiglia\b|\bmiei parenti\b"), ('animali', r"\b(?:mio|miei) animal\w+\b"),
    ('promessa', r"\b(?:cosa|che) ti (?:ho|avevo) promesso\b|\bmia promessa\b|\bcosa ti devo\b|\bche ti devo\b"))]
AIUTO = re.compile(r"\baiut\w*|\bindizi\w*|\b(?:cosa|che) (?:devo|dobbiamo|facciamo|si fa|manca)\b|\bsoluzione\b|\bcome si (?:fa|apre|risolve)\b|\bsbrigati\b|\bmuoviti\b|\bpresto\b")
STA_MALE = re.compile(r"\b(?:sto|mi sento|sono) (?:\w+ ){0,2}?(?:mal[ei]?\w*|a pezzi|giu|trist[ei]|sol[oa]|vuot[oa]|dispera\w*|stanc[oa] di|uno schifo|arrabbiat\w*|furios\w*)\b|\bnon ce la faccio\b|\bbasta\b|\bsta(?:i)? zitt\w*|\bsmett\w+\b")
SECCO = 'Stavolta ti basta una frase sola.'   # cervello.ATTACCHI: con un richiamo non va d'accordo

VUOTE = set("""che chi cosa cose come dove quando quanto quanta quanti quante quale quali perche non piu poi gia mai solo sempre ancora adesso ora oggi ieri domani prima dopo qui qua sotto sopra dentro fuori
una uno del dello della dei degli delle dal dalla dai dalle nel nella nei nelle sul sulla sui sulle con per tra fra gli questo questa questi queste quello quella quelli quelle quel quei lui lei noi voi loro
mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra ogni tutto tutta tutti tutte molto molta poco poca tanto tanta troppo altro altra altri altre stesso stessa niente nulla nessuno qualcosa qualcuno
sono sei era eri ero erano siamo siete stato stata essere hai abbiamo hanno avevo avevi aveva avere avuto faccio fai fatto fare facevo facciamo fanno vado vai andato andare andiamo sto stai stava stavo stare sta
dico dici detto dire dicevo dimmi diceva dicevi parlo parlato parlare parlavo racconto raccontato raccontare raccontami raccontavo ricordi ricordo ricorda ricordare ricordati dimenticato penso pensi credo credi so sai sapere saputo
voglio vuoi vorrei puoi posso potrei devo devi viene venire vieni vedi vedo visto vedere guarda senti sentito ascolta chiama chiamo chiamano chiami nome bene male meglio peggio bello bella brutto grande piccolo piccola piccoli
rio operatore allora beh dai cioe insomma comunque magari forse davvero proprio quasi anche pure ecco vero cosi certo grazie ciao scusa secondo ehi okay tipo fino volta volte cosa anni anno giorno giorni sera casa mano due tre quattro
piace piacciono piaceva piaciuto quell dell nell sull all dall un'altra mentre siccome pero quindi infatti invece perfino neanche nemmeno oppure usciamo uscire usciremo uscita esco esci esce prendo prendi prendere prende porto porti porta portare metto metti mettere capito capisco succede successo mettiamo arrivo arrivi arriva""".split())


def norma(t):
    return piatta(t)


@functools.lru_cache(16384)
def radici(t):
    """Le parole che dicono qualcosa, senza la desinenza: 'gatti' e 'gatto' sono la stessa"""
    return frozenset(re.sub(r'(?:h?[aeiou]|i[aeo])$', '', w)[:6] for w in norma(t).replace("'", ' ').split() if len(w) > 2 and w not in VUOTE and not w.isdigit())


def _mio(rio):
    m = rio.moduli.get('richiami')
    if m is None:
        m = rio.moduli['richiami'] = {'cose': [], 'detti': [], 'note': [], 'te': [], 'liberi': 0, 'persi': 0, 'dato': None, 'parole': {}, 'ritorni': []}
        for x in rio.memoria.di_lui:   # partita cominciata prima di questo modulo: si parte da quello che c'e'
            q = re.fullmatch(r'lui ha detto: "(.+)"', x)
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
        if '?' in s or not 2 <= len(p) <= 34 or DOMANDA.match(n) and not (re.match(r'se |quando ', n) and PROMESSA.search(n)) or controlli.PAROLACCE.search(n):
            continue
        g = next((g for g, _, r in GENERI if r.search(n)), None)
        if g is None or g not in ('dura', 'promessa') and controlli.chiede_azione(s) and not re.match(r"(?:mi[oa]|i miei|le mie|io|ho|sono|da|quando|a) ", n):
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
    if re.search(r"\bcome quell[oaie]\b|\bquest[oaie]\b", norma(x)) or any(len(w) > 3 and w.islower() and not rio.controlli._esiste(norma(w)) for w in re.findall(r"[^\W\d_]+", x)):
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
    return 'l\'altra volta che avete parlato' if s > 6 * 3600 else quando(s)


def _dice(c):
    return 'Ti ha detto (%s): "%s"%s' % (_quando(c['ora']), c['x'].rstrip(' .'), '. È una cosa che gli pesa: con delicatezza, e niente battute' if c['g'] == 'dura' else '') + '.'


def _sue(rio, m):
    """Tutte le parole che ha detto lui, per sapere se una cosa l'ha mai nominata"""
    mem = rio.memoria
    testi = [c['x'] for c in m['cose']] + [d.split('\t')[2] for d in m['detti']] + m['note'] + mem.di_lui + [mem.riassunto] + [s['op'] for s in mem.scambi]
    return frozenset().union(*map(radici, testi))


def ricordi(rio, righe, frase, fuoco):
    m, n, cerca = _mio(rio), norma(frase), radici(frase)
    if ALL_INIZIO.search(n):
        prime = sorted([(c['n'], 'Ti ha detto: "%s".' % c['x'].rstrip(' .')) for c in m['cose']] + [(int(a), 'Lui: "%s" - tu: "%s"' % (l, t)) for a, _, l, t in (d.split('\t') for d in m['detti'][:6])])[:5]
        return righe + (['Le prime cose che vi siete detti, in ordine: ' + ' / '.join(x for _, x in prime)] if prime else [])
    if GENERALE.search(n):   # "che cosa sai di me?"
        scelte = sorted(sorted(m['cose'], key=lambda c: (c['g'] not in ('nome', 'dura'), c['p']), reverse=True)[:9], key=lambda c: c['n'])
        return righe + [_dice(c) for c in scelte] + ['Ricordi anche: %s.' % x for x in m['note'][:4]] + ['Di lui sai solo quello che ti ha detto: scegline due o tre, senza aggiungere niente.']
    generi = set().union(*(g for g, r in CERCA if r.search(n)), ())
    chiede = bool(generi or RICORDA.search(n))
    trovate = []
    for c in m['cose']:
        comuni = cerca & radici(c['x'])
        if c['g'] in generi or comuni:
            trovate.append((3 * (c['g'] in generi) + 2 * len(comuni), c['n'], _dice(c)))
    if 'nome' in generi and not any(c['g'] == 'nome' for c in m['cose']) and rio.memoria.nome:
        trovate.append((9, 0, 'Si chiama %s, te l\'ha detto lui.' % rio.memoria.nome))
    trovate = [x for _, _, x in sorted(sorted(trovate, key=lambda x: x[:2], reverse=True)[:4], key=lambda x: x[1])]
    visti = {radici(s['op']) for s in rio.memoria.scambi}
    if cerca:
        vecchi = []
        for i, d in enumerate(m['detti']):
            _, ora, lui, lei = d.split('\t')
            r = radici(lui)
            q = len(cerca & r) + (len(cerca & radici(lei)) / 2 if chiede else 0)
            if (q >= 2 or chiede and q >= 1) and r not in visti and not any(lui[:60] in t for t in trovate):
                vecchi.append((q, i, 'Una volta (%s) lui ti ha detto "%s" e tu hai risposto "%s".' % (_quando(int(ora)), lui, lei)))
        trovate += [x for _, _, x in sorted(vecchi, reverse=True)[:2]]
        trovate += ['Di lui ricordi anche: %s.' % x.rstrip(' .') for x in m['note'] if cerca & radici(x)][:2]
        trovate += ['Di te gli hai detto, tempo fa: %s.' % x.rstrip(' .') for x in m['te'] if len(cerca & radici(x)) > (not chiede) and rio.controlli.coerenza.ricordo_buono(x)][:2]
    if chiede and not trovate and (generi or re.search(r"\b(?:mi[oa]|miei|mie|ti ho|ti avevo)\b", n)) and not cerca & frozenset().union(*visti, ()):
        trovate = ['Se fra quello che ricordi di lui questo non c\'è, non te l\'ha mai detto: ammettilo e chiedilo a lui, senza tirare a indovinare.']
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
        t = 'Mentre rispondi, ricordagli in poche parole una cosa che avete passato insieme: %s. Solo questo, senza aggiungere fatti.' % x
    elif d['ritorno']:
        t = 'Rispondi, e poi riprendi sul serio, in poche parole, una cosa che ti ha raccontato lui (%s): "%s". Fagli capire che te la sei tenuta. Solo quello che ha detto, senza aggiungere fatti.' % (_quando(m['cose'][d['i']]['ora']), x)
    elif m['cose'][d['i']]['no']:
        t = 'Nella risposta deve sentirsi che ti ricordi di quando lui ti ha detto (%s): "%s". Nomina proprio quella cosa, in mezza frase, senza aggiungere fatti.' % (_quando(m['cose'][d['i']]['ora']), x)
    else:
        t = 'Prima rispondi a quello che dice. Poi, in mezza frase, riprendi tu una cosa che ti ha raccontato lui (%s): "%s". Con parole tue, come se ti fosse tornata in mente adesso, senza aggiungere fatti che non ha detto.' % (_quando(m['cose'][d['i']]['ora']), x)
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
ATTRIBUISCE = re.compile(r"(?<!non )(?<!non me l' )\b(?:mi (?:hai|avevi) (?:gia |anche |pure )?(?:detto|raccontato|confidato|parlato|promesso)|come mi (?:dicevi|raccontavi)|mi (?:dicevi|raccontavi|parlavi))\b(?P<resto>.*)")
SUOI = re.compile(r"\b(?:tu[oa]|tuoi|tue) (?:\w+ )?(?P<chi>sorell\w+|fratell\w+|figli\w*|mogli\w*|marit[oi]|nonn[oaie]|zi[oaie]|cugin\w+|gatt\w+|can[ei]|cagnolin\w+|suocer\w+|cognat\w+)\b")
IPOTESI = re.compile(r"\bse (?:hai|avessi|tu)\b|\bmagari\b|\bforse\b|\bchissa\b|\bnemmeno\b|\bneanche\b|\bnon (?:mi|me)\b|\bmai\b")


def problemi(rio, trovati, x, frase):
    if not x['dico'] or not re.search(r"\b(?:hai|avevi|dicevi|raccontavi|parlavi|tu[oa]|tuoi|tue)\b", x['dico'].lower()):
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
            return trovati + [('ricordo_falso', 'Questo lui non te l\'ha mai detto: non mettergli in bocca cose che non ha raccontato, e non inventargli parenti o animali.')]
    return None


# ==================================================================== 5. i nomi che usa lui
SINONIMI = [radici(x) for x in ("distributore macchinetta macchina", "armadietto armadio mobiletto mobile", "comodino mobiletto cassettiera cassettone", "schermo monitor computer pici terminale televisore televisione video display schermino", "quaderno diario taccuino agenda",
    "foglio biglietto appunto foglietto bigliettino", "giornale quotidiano", "rivista riviste giornaletto magazine", "cella celle prigione gabbia gattabuia", "divano poltrona sofa", "cestino secchio bidone pattumiera spazzatura", "scatola scatolone cassa pacco", "lampada lampadina lampadario lampione faretto",
    "telecamera videocamera", "letto lettino branda brandina materasso", "scrivania postazione banco bancone tavolo tavolino", "colonnina totem aggeggio", "tubo condotto tubatura", "cassaforte forziere", "ascensore montacarichi", "borsa valigia valigetta borsetta", "bicchiere bicchierino tazza tazzina", "sedia sgabello seggiola poltroncina",
    "pulsante bottone tasto interruttore", "statua statuetta scultura", "quadro dipinto ritratto", "cartello insegna manifesto locandina poster", "tappeto moquette", "microfono altoparlante cassa", "tessera tesserino badge scheda")]


def _voci(rio):
    o = getattr(rio, 'occhi', None)
    return o.voci if o and o.voci and not o.dubbio else []


def _impara_nome(rio, m, frase):
    """"La macchinetta del caffè" per il distributore: solo un altro nome della stessa cosa, mai quello che c'e' dentro o accanto."""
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
            q = re.search(r'\b%s\b(?: (?:del|delle|per il|per le) (?:caffe|bibite|merendine|acqua|snack)\b)?' % w, n)
            m['parole'][chiave] = [q.group(0).replace('caffe', 'caffè'), v['nome']]
            for x in list(m['parole'])[:-40]:
                del m['parole'][x]
        return


def _nomi_suoi(rio, m, frase):
    from scena import S
    if not m['parole']:
        return []
    qui = [m['parole'][k] for k in ('%s:%s' % (S.SCENA, v['id']) for v in _voci(rio)) if k in m['parole']]
    if not qui and re.search(r"\b(?:cosa|che) (?:vedi|c' e)\b|\bdescriv\w*|\bguarda in giro\b|\bguardati intorno\b", norma(frase)):
        qui = [x for k, x in m['parole'].items() if k.startswith('%s:' % S.SCENA)][-3:]
    return ['Le cose chiamale come le chiama lui: ' + ', '.join('"%s" per %s' % (a, b) for a, b in qui[:3]) + '.'] if qui else []
