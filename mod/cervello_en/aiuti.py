# GENERATO da strumenti/lingua.py: si cambia cervello/aiuti.py o lingue/en/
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
CHIEDE = re.compile(r"\bhelp (?:me|us)\b(?! (?:understand|get to know))|\b(?:can|could|would|will) you (?:please )?help\b(?! (?:him|her|them|someone|people))|\b(?:give|lend|throw) (?:me|us) (?:a |some |another |any |one )?(?:more |little |small )*(?:help|hand|hints?|clues?|tips?|suggestions?|advice|idea|pointers?)\b"
                    r"|\b(?:i|we) (?:really |still |just )?(?:need|want|could use|would like) (?:a |some |another |your |any )?(?:more |little |bit of )*(?:help|hand|hints?|clues?|tips?|suggestions?|advice)\b|\b(?:any|got any|got a|have any|have a|have some|another|one more) (?:other |little |small |more )*(?:hints?|clues?|tips?|suggestions?|pointers?|ideas?)\b(?! (?:that|how|who|about|of)\b)"
                    r"|\b(?:i|we) (?:really |still |just |honestly )?(?:do not know|have no idea|have no clue|am not sure|are not sure) (?:what (?:to|else to|i should|we should|i have to|we have to|i need to|we need to|i am supposed to|we are supposed to) (?:do|say|try|look for|look at|use|find)|where (?:to|i should|we should|i have to|i am supposed to|we are supposed to) (?:go|look|search)|how to (?:proceed|go on|continue|move on|get past|do (?:it|this)))\b"
                    r"|\b(?:i am|we are|i have been|we have been|i got|i seem to be) (?:still |really |completely |totally |kind of |so )*(?:stuck|lost here|out of ideas)\b|\b(?:i|we) (?:can not (?:figure (?:it|this) out|work (?:it|this) out|think of anything)|give up)\b|\bi (?:do not (?:understand|get)|can not see) (?:what|where|how) (?:i|we|to)\b"
                    r"|\bwhat (?:should|do|can|must) (?:i|we) (?:have to |need to )?(?:do|look for|find)\b(?! (?:for|with|if|when|about|in case)\b)|\bwhat (?:am i|are we) supposed to (?:do|find|look for)\b|\bwhat now$|\bwhat (?:do i do|do we do|is) next$|\bwhere (?:should|do|must) (?:i|we) (?:have to |need to )?(?:go|look|search)\b|\bhow do (?:i|we) (?:get there|go on|proceed|continue|move on|get out of here|get through)$")
SECCO = re.compile(r"^(?:(?:and|but|so|ok|okay|well) )*(?:i (?:do not (?:get it|understand|know)|can not do it|have no idea)|so|and|so what now|what now|and now|well then|(?:some |a little )?help|(?:a |another )?(?:hint|clue|tip)|(?:the )?(?:solution|answer))$")   # da sole valgono solo in un enigma aperto, o subito dopo un altro aiuto
SUL_TEMA = re.compile(r"\b(?:codes?|combinations?|solutions?|solv\w*|passwords?|passcodes?)\b|\bhow (?:do|can|could|should|would) (?:i|we|you|it) \w+|\bhow to \w+|\bhow does (?:it|this|that) \w+|\bwhere (?:do|can|should) (?:i|we) (?:find|look|get)\b|\b(?:i|we) (?:can not|do not (?:get it|understand))\b|\bwhat (?:should|do|can) (?:i|we) (?:have to |need to )?(?:do|put|write|type|enter|dial)\b|\bideas?\b")   # vale solo se ha nominato il rompicapo
NON_ME = re.compile(r"\b(?:do|does|did|will|would|should) not (?:need|want|help|give|tell|suggest|ask)\b|\b(?:i|we) (?:can|could|will|would) (?:help|give you a hand|lend you a hand)\b|\b(?:can|could|may|should|shall|do) (?:i|we) (?:help|give you)\b|\bhelp(?:s|ed|ing)? (?:you|him|her|them|yourself|people|someone)\b|\b(?:ask|call|look|wait|scream|yell|cry|shout|run|beg)(?:s|ed|ing)? for (?:some |any )?(?:help|hints?)\b|\b(?:he|she|they|you|someone|somebody|nobody|people|who) (?:really )?(?:need|needs|needed) (?:some |any |our |my )?help\b|\byou (?:asked|got|gave|had)\b|\bthank(?:s| you) (?:for|to)\b")
SBAGLIATE = {1873, 4431, 5228, 6734, 7304, 8263, 8741, 8743, 9008, 50131, 50132, 50140, 50144, 50145, 50149, 50175, 50176, 20548}   # le battute con cui il gioco dice che non andava bene
VUOTE = set('about above after again also always another anything because been before being below between both could does doing done down each else even every everything first from going gonna have having here into just know like little look maybe more most much must need never next nothing once only other over place really right same should some something still such take than that their them then there these they thing things think this those through under until very want well were what when where which while will with without would your yours operator'.split())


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
    return bool(CHIEDE.search(n) or enigma and (SECCO.match(n) or re.search(r"\bi do not (?:get it|understand)\b|\b(?:some|a little|any) help\b", n)))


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
    perche = 'They are stuck and have asked you for help' if x['chiesto'] else 'They have already gotten it wrong several times'
    return ['%s. Give them this hint, in your own words but without changing what it means, in one or two sentences: "%s" Add nothing else: you don\'t know the solution, don\'t try to guess it, and don\'t ask them what help they want.' % (perche, x['testo'].strip())]


def in_dialogo(rio, frase):
    """Al posto di dialogo.capisci(): se in un enigma chiede aiuto, la sua frase non e' una risposta. Se ha sbagliato troppo, lo spunto va insieme alla chiacchiera."""
    x = rio.aiuto_ora
    if x and x['chiesto'] and not rio.conferma and not dialogo.chiara(rio, frase):
        rio.conferma, rio.chiesta_uscita, rio.vicino = None, False, None
        rio.capita = {'intesa': frase, 'note': ['You are in the middle of a moment of the story, and the question you asked them is still open.'] + riga(rio), 'k': 'domanda', 'incerta': False}
        return None
    r = dialogo.capisci(rio, frase)
    if r is None and x and rio.capita:
        rio.capita['note'] = [y for y in rio.capita['note'] if not y.startswith("You don't know the missing piece")] + riga(rio)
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
        detto = len(suo & ha) >= max(1, min(2, len(suo))) and not re.search(r"\bwhat (?:kind of |sort of )?help\b", piana(r['dice']))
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
