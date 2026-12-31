# GENERATO da strumenti/lingua.py: si cambia cervello/conferme_stanze.py o lingue/en/
# Le domande di conferma nelle stanze dopo la prima: i verbi che la prima non ha e i nomi delle cose dal pacchetto. Stesse regole di conferme.py: si ripete solo quello che ha detto lui.
from scena import S

# come VERBI di conferme.py: (parole con cui puo' averlo detto lui, domande possibili, modi di ripeterlo per dire di si')
VERBI_NUOVI = {
    'sposta': (r"\b(?:move|moving|push|pushing|pull|pulling|shift|slide|drag)(?: (?:it |them )?(?:aside|over|away|out of the way))?\b", ('Want me to move {p}?', 'Move {p}?', 'Should I move {p}?', 'Want me to move {cosa}?'), 'move push pull slide aside'),
    'usa': (r"\b(?:use|uses|using|operate|try)\b", ('Want me to use {p}?', 'Use {p}?', 'Should I use {p}?', 'Want me to use {cosa}?'), 'use try'),
    'rompi': (r"\b(?:break|breaking|smash|smashing|destroy|bust|shatter|wreck)(?: (?:it |them )?(?:down|open|up|in))?\b|\bpieces\b", ('Want me to break {p}?', 'Break {p}?', 'Should I break {p}?'), 'break smash destroy down'),
    'chiudi': (r"\b(?:close|closes|closing|closed|shut|shutting|lock)(?: up)?\b|\bput (?:\w+ ){1,3}down\b|\bturn (?:\w+ ){0,2}off\b", ('Want me to close {p}?', 'Close {p}?', 'Should I close {p}?'), 'close shut'),
    'mangia': (r"\b(?:eat|eating|taste|tasting|try|bite)\b|\bhave (?:a|some) (?:bite|taste)\b", ('Want me to eat {p}?', 'Eat {p}?', 'Should I try {p}?'), 'eat taste try'),
    'pulisci': (r"\b(?:clean|cleaning|wash|washing|wipe|wiping|scrub)(?: (?:it |them )?(?:up|off|down))?\b", ('Want me to clean {p}?', 'Clean {p}?'), 'clean wash wipe up off'),
    'bussa': (r"\b(?:knock|knocking)(?: on)?\b", ('Want me to knock?', 'Knock?', 'Should I knock?'), 'knock on'),
}


def articolo_e_nome(cosa, p, nomi):
    """(pronome, nomi) per la domanda. S.NOMI_COSE vuoto = la prima stanza: valgono quelli scritti in conferme.py."""
    if not S.NOMI_COSE:
        return p, nomi
    x = S.NOMI_COSE.get(cosa)
    return ('them' if x and x[1][-1] == 'p' else 'it'), {k: v[0] for k, v in S.NOMI_COSE.items()}
