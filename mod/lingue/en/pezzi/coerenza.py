# Inglese: i pezzi di coerenza.py che cambiano con la lingua.
from detto import contrazioni


def pulito(t):
    t = unicodedata.normalize('NFD', contrazioni(t.replace('’', "'")).lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9'.,;:!?]+", ' ', t)).strip()


# "you drink your coffee black", "she grew up in Japan" -> "i drink my coffee black", "i grew up in japan"
PERSONE = [(re.compile(a), b) for a, b in (
    (r"\b(?:you|she|rio|i) (?:have |has |had )?(?:told|said to|admitted to|confessed to) (?:him|them|the operator|you|me)(?: that)?\b|\b(?:you|she|rio) (?:said|admitted|confessed|mentioned)(?: that)?\b", ' '),
    (r"\b(?:you|she|rio) (?:are|is|s)\b", 'i am'), (r"\b(?:you|she|rio) (?:were|was)\b", 'i was'), (r"\b(?:you|she|rio) (?:have|has)\b", 'i have'), (r"\b(?:you|she|rio) (?:do|does) not\b", 'i do not'),
    (r"\b(?:she|rio) (like|love|hate|live|drink|take|work|clean|play|paint|collect|speak|adore|prefer|eat|read|sleep|smoke|cook|wear|own|need|want|come|remember|know|dream)s\b", r'i \1'), (r"\b(?:she|rio) studies\b", 'i study'),
    (r"\b(?:your|her|rio s) ", 'my '), (r"\b(?:yours|hers)\b", 'mine'), (r"\b(?:yourself|herself)\b", 'myself'), (r"\b(?:you|she|rio)\b(?= \w)", 'i'))]

NEGA = {'not', 'no', 'never', 'none', 'nobody', 'nothing', 'neither', 'nor', 'without', 'hardly', 'barely', 'if', 'wish', 'imagine'}
