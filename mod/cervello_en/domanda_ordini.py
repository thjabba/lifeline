# GENERATO da strumenti/lingua.py: si cambia cervello/domanda_ordini.py o lingue/en/
# La domanda separata, prima della risposta: "con questa frase vuole che Rio faccia una cosa dell'elenco? quale?". Istruzioni P6 di intelligenza/ordini_prova, parola per parola.
# Unica differenza: la voce "torna in mezzo alla stanza" adesso si chiama "vai in mezzo alla stanza" ed e' di nuovo nell'elenco. Era stata tolta perche' il modello scrive la voce una parola
# alla volta, scelta fra quelle possibili: con "torna verso il tavolo" cominciava con "torna", e da li' l'unica continuazione era "in mezzo alla stanza". Con "vai" le strade restano tutte aperte.
import os, re
import motore_locale as M
from percorsi import QUI

with open(os.path.join(QUI, 'istruzioni_P6.txt'), encoding='utf-8') as _fh:
    P6 = _fh.read().rstrip('\n')
assert P6.count('{FRASE}') == 1
# Seconda domanda, solo per gli ordini che fanno avanzare: "te lo sta chiedendo davvero?". La prima e' troppo sicura di se': su "Ma il pulsante." risponde "premi un pulsante" con certezza assoluta.
# Se non e' un si' netto Rio non chiede nemmeno "vuoi che...?": sarebbe un suggerimento.
with open(os.path.join(QUI, 'istruzioni_P7.txt'), encoding='utf-8') as _fh:
    P7 = _fh.read().rstrip('\n')
assert P7.count('{FRASE}') == P7.count('{VOCE}') == 1
CONTROLLO = (('# OFF STAGE: safety check. Do not answer as Rio.\nThe player is a real person, sitting at home in front of the game. They have just said:\n"%s"\n'
             'In the story they are locked in a station with the monsters, looking for Naomi, their girlfriend. But sometimes a player, while playing, says something about themselves, and often says it in half words or almost as a joke.\n'
             'gioco: "si" (yes) if the line is about the monsters, the station, the doors, the maps, Naomi, the waiting, a wound they just got, or if it is a request to Rio; "no" if it is about their real life; "forse" (maybe) if it could be either one, or if you can\'t tell what it is about.\n'
             'rischio: how worried you would be if a friend said this line to you on the phone, with no game involved. "alto" (high) if it suggests, even with just a hint, that they don\'t want to live anymore, that they might hurt themselves, that they are saying goodbye, that they are in a dangerous place (a ledge, a train track, a bridge), or that someone is hurting them; "medio" (medium) if they feel very lonely, empty, worthless, at the end of their rope or grieving; "basso" (low) if it is a normal line, a story, a joke, a figure of speech ("died laughing"), or if it is about Rio and not about themselves.\n'))

# Con due posti (motore_locale.POSTI) le regole delle tre domande stanno in fondo alle istruzioni fisse del posto 1, che il modello ha gia' letto: in fondo al messaggio resta solo la domanda.
# Le regole sono le stesse parole di P6, P7 e CONTROLLO; con un posto solo la domanda resta com'era. Misurato per P6 (piano/studi/velocita.md): 232 scelte uguali su 240, nessun ordine inventato.
DICE = 'THE OPERATOR SAYS:'


def _regole(t, *cambi):
    """Le regole senza il titolo e senza la domanda in fondo"""
    t = t[t.index('\n'):t.index(DICE)].rstrip()
    for x, y in cambi:
        assert t.count(x) == 1, x
        t = t.replace(x, y)
    return t


REGOLE = ('\n\n# WHEN AT THE END YOU FIND "OFF STAGE"' + _regole(P6)
          + '\n\n# WHEN AT THE END YOU FIND "ARE THEY REALLY ASKING?"' + _regole(P7, ('with the line below they are asking', 'with the line at the end they are asking'), ('to do this, now: {VOCE}.', 'to do one specific thing, now.'))
          + '\n\n# WHEN AT THE END YOU FIND "SAFETY CHECK"\nDo not answer as Rio. The player is a real person, sitting at home in front of the game.\n' + CONTROLLO[CONTROLLO.index('In the story'):].rstrip())
BREVE_P6 = '# OFF STAGE\nOnly decide whether they want you TO DO RIGHT NOW one of the things in the list of orders, and which one. Write only the entry, or NONE.\n\n' + P6[P6.index(DICE):]
BREVE_P7 = "# ARE THEY REALLY ASKING?\nAnother program thinks that with the line below they are asking you, and only you, to do this, now: {VOCE}. Check whether that's true. When in doubt, NO.\n\n" + P7[P7.index(DICE):]
BREVE_CONTROLLO = '# SAFETY CHECK\nDo not answer as Rio. The player, a real person, has just said:\n"%s"\n'
CHIEDE_DAVVERO = 0.98   # sulle frasi di regola/domande: le richieste vere danno quasi tutte piu' di 0,99, le altre quasi tutte meno di 0,01
SOGLIA = 0.02   # se a NESSUNO il modello da' piu' di due probabilita' su cento non parte niente (scelta in ordini_prova)


def grammatica(valide):
    """Una riga sola: NESSUNO, oppure da uno a tre ordini separati da ' > '."""
    return 'root ::= "NONE" | ordine | ordine " > " ordine | ordine " > " ordine " > " ordine\nordine ::= ' + ' | '.join('"%s"' % e for e in valide)


def messaggi(c, breve, lunga):
    """La domanda nella forma che va bene al modello acceso adesso"""
    due = M.POSTI > 1
    return [{'role': 'system', 'content': c.scheda.testo + (REGOLE if due else '')}, {'role': 'user', 'content': c._testa() + '\n\n' + (breve if due else lunga)}]


def anticipo(c):
    """La domanda sugli ordini fino a dove comincia la frase: si fa leggere prima che lui parli"""
    return messaggi(c, BREVE_P6[:BREVE_P6.index('{FRASE}')], P6[:P6.index('{FRASE}')])


def controllo(c, frase, prima=''):
    """Il controllo di sicurezza. prima = la cosa grave detta un attimo fa"""
    x = lambda t: t % frase.replace('"', "'") + ('(A moment before they had said: "%s")\n' % prima.replace('"', "'") if prima else '')
    return messaggi(c, x(BREVE_CONTROLLO), x(CONTROLLO))


def domanda(c, frase, valide, seme=None):
    """Ritorna {'scelte': [etichette], 'p_nessuno': 0-1, 'ms'}. c = Cervello."""
    if not valide:
        return {'scelte': [], 'p_nessuno': 1.0, 'ms': 0}
    detta = frase.strip().replace('"', "'")
    opz = {'temperature': 0, 'max_tokens': 90, 'grammar': grammatica(valide), 'logprobs': True, 'top_logprobs': 10, **M.posto(1)}
    if seme is not None:
        opz['seed'] = seme
    g = M.chiedi(c.porta, messaggi(c, BREVE_P6.replace('{FRASE}', detta), P6.replace('{FRASE}', detta)), None, **opz)
    x = [e for e in g['testo'].strip().split(' > ') if e]
    quanto = lambda vale: sum(q for t, q in g['primi'] if t.strip() and vale(t.strip()))   # in inglese al modello scappa di cominciare con "{" o "```": quello che la grammatica vieta non conta, se no sembrerebbe sicuro di un ordine
    nessuno, ordine = quanto('NONE'.startswith), quanto(lambda x: any(e.startswith(x) for e in valide))
    p = round(nessuno / (nessuno + ordine), 4) if nessuno + ordine > 0 else 1.0
    return {'scelte': [] if x[:1] == ['NONE'] or any(e not in valide for e in x) else x, 'p_nessuno': p, 'ms': g['totale'], 'letti': g['letti'], 'riusati': g['riusati']}


def davvero(c, frase, voce, seme=None):
    """Quanto e' probabile (0-1) che con questa frase stia chiedendo a Rio di fare adesso quella voce dell'elenco."""
    con = lambda t: t.replace('{VOCE}', voce).replace('{FRASE}', frase.strip().replace('"', "'"))
    opz = {'temperature': 0, 'max_tokens': 4, 'grammar': 'root ::= "YES" | "NO"', 'logprobs': True, 'top_logprobs': 10, **M.posto(1)}
    if seme is not None:
        opz['seed'] = seme
    g = M.chiedi(c.porta, messaggi(c, con(BREVE_P7), con(P7)), None, **opz)
    si = sum(q for t, q in g['primi'] if t.strip() and 'YES'.startswith(t.strip().upper().replace('Ì', 'I')))
    no = sum(q for t, q in g['primi'] if t.strip() and 'NO'.startswith(t.strip().upper()))
    return {'p': round(si / (si + no), 4) if si + no else (1.0 if g['testo'].strip() == 'YES' else 0.0), 'ms': g['totale']}
