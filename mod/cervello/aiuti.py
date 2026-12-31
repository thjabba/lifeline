# Gli aiuti a gradini: quando chi gioca e' bloccato ("aiutami", "dammi un indizio", "non so che cosa fare") Rio gli da' uno spunto, ogni volta un po' piu' preciso. Mai la soluzione.
# Dove si prendono, in quest'ordine:
#   1. ../stanze/aiuti.json, "enigmi": finche' e' aperto quel dialogo del gioco ("voc")
#   2. stanza.json, "aiuti": il rompicapo che lui ha nominato ("la cassaforte"), se e' ancora aperto. "1" = tutte le righe vere (quello che sanno gia'); un numero al posto di una frase = quella battuta del gioco
#   3. ../stanze/aiuti.json, "tratti": il passaggio della storia in cui sono adesso, scelto dalle bandierine
# Ogni passaggio comincia dalle battute che il gioco ha gia' per quel momento ("gioco", con la voce vera), poi i gradini "1", "2", "3".
# Il gradino sale solo quando chiede aiuto, o dopo SBAGLI tentativi sbagliati nello stesso passaggio; al passaggio dopo si ricomincia. Conto in rio.moduli['aiuti'], quindi va con i salvataggi; gli sbagli si contano nel diario.
# La frase la dice il modello, a modo suo; se non la dice, o dice altro, dopo() ci mette quella scritta nel file.
import functools, json, os, re
import scena, dialogo
from cervello import norma
from controlli import allarme
from detto import piana

SBAGLI = 3
SCADE = 4     # per quante frasi "e allora?" riguarda ancora il rompicapo di prima
CHIEDE = re.compile(r"\baiut(?:ami|aci|ino)\b|\b(?:mi|ci) (?:aiuti|puoi aiutare|potresti aiutare|dai una mano|serve (?:un )?aiuto)\b|\b(?:puoi|potresti) aiutar(?:mi|ci)\b"
                    r"|\b(?:dammi|dacci|vorrei|voglio|mi serve|ci serve|chiedo|puoi darmi|mi dai|ho bisogno di|avrei bisogno di|non hai|hai) (?:\w+ ){0,2}(?:aiuto|mano|indizi\w*|suggeriment\w*|consigli\w*|dritta|spunto|idea|idee)\b"
                    r"|\b(?:un|qualche|altro|nessun) (?:altro |piccolo )?(?:indizio|suggerimento|aiutino|spunto)\b|\b(?:qualche|altre|hai) ide[ae]\b|\bsuggerisc\w*|\bsuggeriscimi\b"
                    r"|\bnon so (?:proprio |piu |mica )?(?:(?:che )?(?:cosa|che) (?:devo |dobbiamo |altro |posso )?(?:fare|dire|cercare|provare|guardare|usare)|dove (?:devo |dobbiamo )?(?:andare|cercare|guardare)|come (?:fare|si fa|andare avanti|continuare|proseguire))\b"
                    r"|\b(?:sono|siamo|resto|restiamo) (?:proprio |di nuovo |ancora )?bloccat[oiae]\b|\bnon (?:ci arrivo|mi viene in mente|so piu)\b|\bnon (?:capisco|ho capito) (?:che cosa|cosa|come|dove|che) (?:devo|dobbiamo|si deve|fare|andare)\b"
                    r"|\b(?:che cosa|cosa|che) (?:devo|dobbiamo|posso|possiamo|si deve) (?:fare|cercare|trovare)\b(?! (?:per|con|se|quando) )|\bcome (?:si va|andiamo|vado|facciamo ad andare|si fa ad andare|si prosegue|proseguiamo)(?: avanti)?$|\bdove (?:devo|dobbiamo) (?:andare|cercare)\b")
SECCO = re.compile(r"^(?:e |ma )?(?:non (?:capisco|ci riesco|lo so)|allora|e allora|un aiuto|aiuto|indizio|suggerimento|(?:la )?soluzione)$")   # da sole valgono solo in un enigma aperto, o subito dopo un altro aiuto
SUL_TEMA = re.compile(r"\b(?:codic|combinazion|soluzion|risolv)\w*|\bpassword\b|\bparola d' ordine\b|\bcome (?:si|lo|la|li|le|ci|faccio|facciamo|posso|possiamo) \w+|\bcome (?:apr|speng|spegn|entr|arriv|sal|scend|pass|uccid|ammazz|batt|sconfigg|prend|accend|attravers|super|us|sblocc)(?:o|iamo)\b|\bdove (?:trovo|troviamo|cerco|cerchiamo)\b|\bnon (?:ci riesco|riesco|capisco)\b|\b(?:cosa|che) (?:devo|dobbiamo|posso) (?:fare|mettere|scrivere|digitare)\b|\bidee\b")   # vale solo se ha nominato il rompicapo
NON_ME = re.compile(r"\bnon (?:mi |ci )?(?:aiut\w+|dar(?:mi|ci)|dirmi|suggerir\w*|serve|voglio|ho bisogno)\b|\b(?:ti|vi|lo|la|li) (?:aiuto|do una mano|serve|serve aiuto)\b|\bposso aiutarti\b|\b(?:chied\w+|cerc\w+|chiam\w+|aspett\w+|grid\w+) (?:un |l' )?(?:aiuto|indizio)\b|\b(?:ha|hanno|hai) bisogno di aiuto\b|\bhai (?:chiesto|avuto|dato)\b|\bgrazie (?:per|dell|del)\b")
SBAGLIATE = {1873, 4431, 5228, 6734, 7304, 8263, 8741, 8743, 9008, 50131, 50132, 50140, 50144, 50145, 50149, 50175, 50176, 20548}   # le battute con cui il gioco dice che non andava bene
VUOTE = set('questa questo quella quello quelle quelli dove come cosa sono siamo abbiamo anche adesso allora dalla dalle della delle degli nella nelle prima dopo tutta tutto tutti tutte altra altro senza ancora sempre niente deve devo dobbiamo posso puoi stai qualcosa'.split())


@functools.lru_cache(None)
def dati():
    """aiuti.json; senza il file restano solo gli aiuti delle stanze"""
    try:
        with open(os.path.join(scena.STANZE, 'aiuti.json'), encoding='utf-8') as fh:
            d = json.load(fh)
    except FileNotFoundError:
        return [], []
    return [dict(x, se={int(k): v for k, v in x['se'].items()}) for x in d['tratti']], d['enigmi']


@functools.lru_cache(None)
def _obiettivi():
    with open(os.path.join(scena.STANZE, 'obiettivi.json'), encoding='utf-8') as fh:
        return [({int(k): v for k, v in x['se'].items()}, x['testo']) for x in json.load(fh)]


def vero(se, flag):
    return all((int(f) in flag) == bool(v) for f, v in (se or {}).items())


def obiettivo(flag):
    """La riga che il gioco mostra (la sceglie il C++ dallo stesso file): qui serve alle prove"""
    return next((t for se, t in _obiettivi() if vero(se, flag)), '')


def tratto(flag, n):
    return next((x for x in dati()[0] if vero(x['se'], flag) and n in x.get('scene', x.get('scena', [n]))), None)


def testo(a, g, flag):
    """Il gradino g com'e' adesso: una frase, o la prima di un elenco con la condizione vera"""
    x = a.get(str(g))
    if isinstance(x, list):
        x = next((y['testo'] for y in x if vero(y.get('se'), flag)), '')
    return x if isinstance(x, str) else ''


# ------------------------------------------------------------------ a che punto sono
@functools.lru_cache(None)
def _della_stanza(n):
    try:
        with open(os.path.join(scena.STANZE, '%03d' % n, 'gioco.json'), encoding='utf-8') as fh:
            return frozenset(json.load(fh).get('flag') or ())
    except FileNotFoundError:
        return frozenset()


def bandierine(rio):
    """Quelle di tutto il gioco dal diario, corrette con quelle che il gioco ha appena mandato (solo della stanza)"""
    return {f for f in rio.diario.flag() if f not in _della_stanza(scena.S.SCENA)} | rio.flag_veri | {f for f in rio.stanza.flag if isinstance(f, int)}


def _enigma(rio):
    x = rio.dialogo
    return x and next((a for a in dati()[1] if a['scena'] == x['scena'] and x['voc'] in a['voc']), None)


def _da_quando(rio, a):
    """Il secondo del diario in cui e' cominciato questo passaggio"""
    se = a.get('se')
    if not isinstance(se, dict):
        return 0.0
    return max([x['t'] for x in rio.diario.righe if x['e'] == 'flag' and str(x.get('n')) in {str(f) for f in se}] or [0.0])


def sbagli(rio, a):
    """Quante volte ha sbagliato in questo passaggio: le battute "no, e' sbagliato", e in un enigma le risposte che non l'hanno aperto"""
    if a.get('voc'):
        r = rio.diario.righe
        da = max([i for i, x in enumerate(r) if x['e'] == 'scena'] or [0])
        return sum(1 for x in r[da:] if a.get('errori') and x['e'] == 'ordine' and x.get('v') in a['voc'] or x['e'] == 'voce' and x.get('n') in SBAGLIATE)
    da = _da_quando(rio, a)
    return sum(1 for x in rio.diario.righe if x['e'] == 'voce' and x.get('n') in SBAGLIATE and x['t'] >= da)


def chiede(frase, enigma=False):
    """Chiede un aiuto per il gioco. enigma = c'e' un indovinello aperto: allora basta anche "non capisco"."""
    n = norma(frase)
    if allarme(frase) or NON_ME.search(n) or len(n.split()) > 18:
        return False
    return bool(CHIEDE.search(n) or enigma and (SECCO.match(n) or re.search(r"\bnon capisco\b|\bun aiuto\b", n)))


def _quale(rio, frase, flag):
    """(passaggio, chiave, l'ha chiesto?)"""
    n, conto = norma(frase), rio.moduli.get('aiuti', {})
    a = _enigma(rio)
    if a:
        return a, 'enigma:' + a['id'], chiede(frase, True)
    if rio.dialogo:
        return None, '', False
    aperti = [x for x in scena.S.AIUTI if not x.get('gioco') and not any(f in flag for f in x.get('finche', []))]
    chiave = lambda x: '%d:%s' % (scena.S.SCENA, x['id'])
    domanda = chiede(frase)
    a = next((x for x in aperti if x['parole'].search(n)), None) if domanda or SUL_TEMA.search(n) and not NON_ME.search(n) and not allarme(frase) else None
    if a:
        return a, chiave(a), True
    fresca = lambda k: rio.n - conto.get(k, {}).get('frase', -99) <= SCADE
    if domanda or SECCO.match(n):   # senza dire di che cosa: quello di cui parlavano
        a = next((x for x in aperti if fresca(chiave(x))), None)
        if a:
            return a, chiave(a), True
    a = tratto(flag, scena.S.SCENA)
    if not a:
        return None, '', False
    k = 'tratto:' + a['id']
    return a, k, domanda or bool(SECCO.match(n)) and fresca(k)


# ------------------------------------------------------------------ una frase
def ascolta(rio, _, frase):
    """Prima di tutto il resto: c'e' da dare un aiuto con questa frase? Mette in rio.aiuto_ora che cosa, senza contare niente: conta dopo(), se poi l'ha detto davvero."""
    flag = bandierine(rio)
    a, k, chiesto = _quale(rio, frase, flag)
    if not a:
        return None
    c = rio.moduli.get('aiuti', {}).get(k, {})
    volte, s = c.get('volte', 0), sbagli(rio, a) // SBAGLI
    nuovi = max(0, s - c.get('sbagli', 0))
    if not chiesto and not (nuovi and a.get('voc')):   # senza che lo chieda solo in mezzo a un enigma: altrove il gradino sale e basta, e lo sente quando chiede
        return None
    voci = [] if a.get('voc') or not isinstance(a.get('gioco'), list) else [v for v in a['gioco'] if v in rio.stanza.voci]
    scala = [(v, rio.stanza.voci[v]) for v in voci] + [(0, t) for g in (1, 2, 3) if (t := rio.stanza.voci.get(a[str(g)], '') if isinstance(a.get(str(g)), int) else g == 1 and a.get('parole') and _noti(a, flag) or testo(a, g, flag))]
    if not scala:
        return None
    g = min(len(scala), volte + 1 + (nuovi if chiesto else 0))
    voce, detto = scala[g - 1]
    return {'chiave': k, 'gradino': g, 'di': len(scala), 'voce': voce, 'testo': detto, 'sbagli': s, 'chiesto': chiesto, 'nota': detto if not a.get('parole') else '', 'sapete': bool(a.get('parole'))}


def _noti(a, flag):
    """Il gradino 1 degli aiuti di una stanza: quello che sanno gia', dalle bandierine"""
    x = a.get('1')
    return ' '.join(y['testo'] for y in x if vero(y.get('se'), flag)) if isinstance(x, list) else ''


def registrata(rio, frase):
    """La battuta che il gioco ha gia' per questo momento, con la voce vera. Una volta sola, e non in un dialogo."""
    x = rio.aiuto_ora
    if x and x['voce'] and not rio.dialogo and x['voce'] not in rio.usate:
        return rio._voce_vera(frase, {'voce': x['voce'], 'nome': 'aiuto'}, rio.capita['k'] if rio.capita else 'domanda')
    return None


def riga(rio):
    """Che cosa puo' dirgli, per le istruzioni di questa frase"""
    x = rio.aiuto_ora
    if not x:
        return []
    perche = 'È bloccato e ti ha chiesto aiuto' if x['chiesto'] else 'Ha già sbagliato più volte'
    return ['%s. Dagli questo spunto, a parole tue ma senza cambiarne il senso, in una o due frasi: «%s» Non aggiungere altro: la soluzione non la sai, non provare a indovinarla e non chiedergli che aiuto vuole.' % (perche, x['testo'].strip())]


def in_dialogo(rio, frase):
    """Al posto di dialogo.capisci(): se in un enigma chiede aiuto, la sua frase non e' una risposta. Se ha sbagliato troppo, lo spunto va insieme alla chiacchiera."""
    x = rio.aiuto_ora
    if x and x['chiesto'] and not rio.conferma and not dialogo.chiara(rio, frase):
        rio.conferma, rio.chiesta_uscita, rio.vicino = None, False, None
        rio.capita = {'intesa': frase, 'note': ['Siete nel mezzo di un momento della storia, e la domanda che gli hai fatto resta aperta.'] + riga(rio), 'k': 'domanda', 'incerta': False}
        return None
    r = dialogo.capisci(rio, frase)
    if r is None and x and rio.capita:
        rio.capita['note'] = [y for y in rio.capita['note'] if not y.startswith('Quello che manca non lo sai')] + riga(rio)
    return r


def _radici(t):
    return {w[:5] for w in piana(t).replace("'", ' ').split() if len(w) > 4 and w not in VUOTE}


def dopo(rio, r):
    """Se l'aiuto non c'e' (il modello ha detto altro, o la frase e' stata buttata) ci va quello scritto. Poi si conta."""
    x, rio.aiuto_ora = rio.aiuto_ora, None
    if not x or r['via'] in ('programma', 'conferma') or r.get('ordini') or rio.passi_scelti or rio.conferma or rio.chiesta_uscita:
        return r
    if x['voce'] != (r.get('battuta') or -1):
        suo, ha = _radici(x['testo']), _radici(r['dice']) - _radici(rio.richiesta.get('testo') or '')
        detto = len(suo & ha) >= max(1, min(2, len(suo))) and not re.search(r"\bche aiuto\b", piana(r['dice']))
        if not detto and not x['chiesto']:
            return r   # non l'aveva chiesto: lo sentira' la prossima volta
        if not detto:
            prima = r['dice']
            r.update(dice=scrivi(x), battuta=None, tipo='domanda')
            r['problemi'] = r.get('problemi', []) + ['aiuto (messo quello scritto): ' + prima]
            if rio.memoria.scambi and rio.memoria.scambi[-1]['rio'] == prima:
                rio.memoria.scambi[-1]['rio'] = r['dice']
            rio.ultima_registrata = False
    m = rio.moduli.setdefault('aiuti', {})
    m[x['chiave']] = {'volte': x['gradino'], 'sbagli': x['sbagli'], 'frase': rio.n}
    r['aiuto'] = '%s %d/%d' % (x['chiave'], x['gradino'], x['di'])
    return r


def scrivi(x):
    t = x['testo'].strip()
    return t[0].upper() + t[1:] if t[-1] in '.?!' else t[0].upper() + t[1:] + '.'
