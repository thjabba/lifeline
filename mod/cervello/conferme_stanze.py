# Le domande di conferma nelle stanze dopo la prima: i verbi che la prima non ha e i nomi delle cose dal pacchetto. Stesse regole di conferme.py: si ripete solo quello che ha detto lui.
from scena import S

# come VERBI di conferme.py: (parole con cui puo' averlo detto lui, domande possibili, modi di ripeterlo per dire di si')
VERBI_NUOVI = {
    'sposta': (r"\bspost\w*|\bmuov\w*|\btir\w*|\bsping\w*", ('Vuoi che {p} sposti?', '{p} sposto?', 'Allora {p} sposto?', 'Vuoi che sposti {cosa}?'), 'sposta spostalo spostala spostali spostale muovilo muovila'),
    'usa': (r"\bus[aio]\w*|\badoper\w*|\butilizz\w*", ('Vuoi che {p} usi?', '{p} uso?', 'Allora {p} uso?', 'Vuoi che usi {cosa}?'), 'usa usalo usala usali usale'),
    'rompi': (r"\bromp\w*|\brott\w*|\bspacc\w*|\bdistrugg\w*|\bsfond\w*|\bpezzi\b", ('Vuoi che {p} rompa?', '{p} rompo?', 'Allora {p} rompo?'), 'rompi rompilo rompila spacca spaccalo spaccala sfondala'),
    'chiudi': (r"\bchiud\w*|\bchius\w*", ('Vuoi che {p} chiuda?', '{p} chiudo?', 'Allora {p} chiudo?'), 'chiudi chiudilo chiudila'),
    'mangia': (r"\bmang\w*|\bassaggi\w*", ('Vuoi che {p} mangi?', '{p} mangio?', '{p} assaggio?'), 'mangia mangialo mangiala assaggialo assaggiala'),
    'pulisci': (r"\bpuli\w*|\blav[ai]\w*", ('Vuoi che {p} pulisca?', '{p} pulisco?'), 'pulisci puliscilo puliscila'),
    'bussa': (r"\bbuss\w*", ('Vuoi che bussi?', 'Busso?', 'Allora busso?'), 'bussa'),
}


def articolo_e_nome(cosa, p, nomi):
    """(pronome, nomi) per la domanda. S.NOMI_COSE vuoto = la prima stanza: valgono quelli scritti in conferme.py."""
    if not S.NOMI_COSE:
        return p, nomi
    x = S.NOMI_COSE.get(cosa)
    return ({'ms': 'lo', 'fs': 'la', 'mp': 'li', 'fp': 'le'}[x[1]] if x else 'lo'), {k: v[0] for k, v in S.NOMI_COSE.items()}
