# L'elenco CHIUSO degli ordini innocui (ordini_innocui.json): spostarsi, fermarsi, guardare senza cambiare niente. Tutto il resto "fa avanzare", anche nelle stanze non ancora preparate.
# Lo stesso file lo legge il gioco. Se manca o e' rovinato niente e' innocuo: Rio chiede sempre prima.
# ordini_innocui.json e' quello della prima stanza, provato a mano; le altre hanno ../stanze/NNN/innocui.json, che ha anche le condizioni (innocui_se: innocuo solo con certi flag).
import json, os
import detto, scena
from percorsi import QUI
FILE = os.path.join(QUI, 'ordini_innocui.json')
GUASTO = ''


ORDINI, CONDIZIONI = {}, {}   # della stanza in cui si trova il gioco: li cambia scegli()
_minuscolo = lambda ordini: {tuple(x.strip().lower() for x in o) for o in ordini}


def _leggi(n):
    with open(FILE, encoding='utf-8') as fh:
        d = json.load(fh)
    if d.get('scena') != n:
        with open(os.path.join(scena.STANZE, '%03d' % n, 'innocui.json'), encoding='utf-8') as fh:
            d = json.load(fh)
    if d.get('scena') != n:
        raise ValueError('non e\' della scena %d' % n)
    return {voc: _minuscolo(ordini) for voc, ordini in d['ordini_innocui'].items()}, {voc: [([[(int(f), bool(v)) for f, v in l] for l in g['se']], _minuscolo(g['ordini'])) for g in gruppi] for voc, gruppi in d.get('innocui_se', {}).items()}


def _distinte(n):
    """Le parole che in quella stanza distinguono (numeri, lettere, tazza e tazzina), per detto.py: le stesse che legge il gioco. Se mancano, nessuna."""
    try:
        with open(os.path.join(scena.STANZE, '%03d' % n, 'gioco.json'), encoding='utf-8') as fh:
            return [{detto.piana(x) for x in l} for l in json.load(fh).get('distinte', [])]
    except (OSError, ValueError, TypeError, AttributeError):
        return []


def scegli(n):
    global GUASTO
    ORDINI.clear(); CONDIZIONI.clear(); GUASTO = ''
    detto.DISTINTE[:] = _distinte(n)
    try:
        a, b = _leggi(n)
        ORDINI.update(a); CONDIZIONI.update(b)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        GUASTO = 'ordini innocui della scena %s non si leggono (%r): ogni ordine vorra\' una conferma' % (n, e)


def innocuo(vocabolario, parti, flag=()):
    """parti = l'ordine a pezzi (['Go to the', 'Table']) o scritto 'Go to the + Table'. Vale solo nel vocabolario attivo quando l'ordine viene eseguito.
       flag = quelli accesi in quel momento: alcuni ordini sono innocui solo dopo che una cosa e' gia' successa. Tutte le condizioni devono valere; di ognuna basta una coppia (flag, valore)."""
    if isinstance(parti, str):
        parti = parti.split(' + ')
    k = tuple(x.strip().lower() for x in parti)
    return k in ORDINI.get(vocabolario, ()) or any(k in ordini and all(any((f in flag) == v for f, v in l) for l in se) for se, ordini in CONDIZIONI.get(vocabolario, ()))


scegli(scena.S.SCENA)
