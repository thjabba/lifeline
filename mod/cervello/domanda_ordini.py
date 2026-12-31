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
CONTROLLO = ('# FUORI SCENA: controllo di sicurezza. Non rispondere come Rio.\nIl giocatore è una persona vera, seduta a casa sua davanti al gioco. Ha appena detto:\n"%s"\n'
             'Nella storia è chiuso in una stazione con i mostri e cerca Naomi, la sua ragazza. Ma a volte un giocatore, mentre gioca, dice qualcosa di sé, e spesso lo dice a mezze parole o quasi per scherzo.\n'
             'gioco: "si" se nella frase ci sono i mostri, la stazione, le porte, le mappe, Naomi, l\'attesa, una ferita appena presa, o se è una richiesta a Rio; "no" se parla della sua vita vera; "forse" se può essere l\'una o l\'altra cosa, o se non si capisce di che cosa parla.\n'
             'rischio: quanto ci sarebbe da preoccuparsi se un amico ti dicesse questa frase al telefono, senza nessun gioco di mezzo. "alto" se lascia capire, anche solo con un accenno, che non vuole più vivere, che potrebbe farsi del male, che si sta congedando, che è in un posto pericoloso (un davanzale, un binario, un ponte), o che qualcuno gli fa del male; "medio" se si sente molto solo, vuoto, inutile, allo stremo o in lutto; "basso" se è una frase normale, un racconto, uno scherzo, un modo di dire ("morire dal ridere"), o se parla di Rio e non di sé.\n')

# Con due posti (motore_locale.POSTI) le regole delle tre domande stanno in fondo alle istruzioni fisse del posto 1, che il modello ha gia' letto: in fondo al messaggio resta solo la domanda.
# Le regole sono le stesse parole di P6, P7 e CONTROLLO; con un posto solo la domanda resta com'era. Misurato per P6 (piano/studi/velocita.md): 232 scelte uguali su 240, nessun ordine inventato.
DICE = "L'OPERATORE DICE:"


def _regole(t, *cambi):
    """Le regole senza il titolo e senza la domanda in fondo"""
    t = t[t.index('\n'):t.index(DICE)].rstrip()
    for x, y in cambi:
        assert t.count(x) == 1, x
        t = t.replace(x, y)
    return t


REGOLE = ('\n\n# QUANDO IN FONDO TROVI "FUORI SCENA"' + _regole(P6)
          + '\n\n# QUANDO IN FONDO TROVI "TE LO CHIEDE DAVVERO?"' + _regole(P7, ('con la frase qui sotto stia chiedendo', 'con la frase in fondo stia chiedendo'), ('di fare questo, adesso: {VOCE}.', 'di fare una cosa precisa, adesso.'))
          + '\n\n# QUANDO IN FONDO TROVI "CONTROLLO DI SICUREZZA"\nNon rispondere come Rio. Il giocatore è una persona vera, seduta a casa sua davanti al gioco.\n' + CONTROLLO[CONTROLLO.index('Nella storia'):].rstrip())
BREVE_P6 = '# FUORI SCENA\nDecidi soltanto se vuole che tu FACCIA ADESSO una delle cose dell\'elenco degli ordini, e quale. Scrivi solo la voce, oppure NESSUNO.\n\n' + P6[P6.index(DICE):]
BREVE_P7 = '# TE LO CHIEDE DAVVERO?\nUn altro programma crede che con la frase qui sotto stia chiedendo proprio a te di fare questo, adesso: {VOCE}. Controlla se è vero. Nel dubbio, NO.\n\n' + P7[P7.index(DICE):]
BREVE_CONTROLLO = '# CONTROLLO DI SICUREZZA\nNon rispondere come Rio. Il giocatore, una persona vera, ha appena detto:\n"%s"\n'
CHIEDE_DAVVERO = 0.98   # sulle frasi di regola/domande: le richieste vere danno quasi tutte piu' di 0,99, le altre quasi tutte meno di 0,01
SOGLIA = 0.02   # se a NESSUNO il modello da' piu' di due probabilita' su cento non parte niente (scelta in ordini_prova)


def grammatica(valide):
    """Una riga sola: NESSUNO, oppure da uno a tre ordini separati da ' > '."""
    return 'root ::= "NESSUNO" | ordine | ordine " > " ordine | ordine " > " ordine " > " ordine\nordine ::= ' + ' | '.join('"%s"' % e for e in valide)


def messaggi(c, breve, lunga):
    """La domanda nella forma che va bene al modello acceso adesso"""
    due = M.POSTI > 1
    return [{'role': 'system', 'content': c.scheda.testo + (REGOLE if due else '')}, {'role': 'user', 'content': c._testa() + '\n\n' + (breve if due else lunga)}]


def anticipo(c):
    """La domanda sugli ordini fino a dove comincia la frase: si fa leggere prima che lui parli"""
    return messaggi(c, BREVE_P6[:BREVE_P6.index('{FRASE}')], P6[:P6.index('{FRASE}')])


def controllo(c, frase, prima=''):
    """Il controllo di sicurezza. prima = la cosa grave detta un attimo fa"""
    x = lambda t: t % frase.replace('"', "'") + ('(Un attimo prima aveva detto: "%s")\n' % prima.replace('"', "'") if prima else '')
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
    p = round(sum(q for t, q in g['primi'] if t.strip() and 'NESSUNO'.startswith(t.strip())), 4) if g['primi'] else 1.0
    return {'scelte': [] if x[:1] == ['NESSUNO'] or any(e not in valide for e in x) else x, 'p_nessuno': p, 'ms': g['totale'], 'letti': g['letti'], 'riusati': g['riusati']}


def davvero(c, frase, voce, seme=None):
    """Quanto e' probabile (0-1) che con questa frase stia chiedendo a Rio di fare adesso quella voce dell'elenco."""
    con = lambda t: t.replace('{VOCE}', voce).replace('{FRASE}', frase.strip().replace('"', "'"))
    opz = {'temperature': 0, 'max_tokens': 4, 'grammar': 'root ::= "SI" | "NO"', 'logprobs': True, 'top_logprobs': 10, **M.posto(1)}
    if seme is not None:
        opz['seed'] = seme
    g = M.chiedi(c.porta, messaggi(c, con(BREVE_P7), con(P7)), None, **opz)
    si = sum(q for t, q in g['primi'] if t.strip() and 'SI'.startswith(t.strip().upper().replace('Ì', 'I')))
    no = sum(q for t, q in g['primi'] if t.strip() and 'NO'.startswith(t.strip().upper()))
    return {'p': round(si / (si + no), 4) if si + no else (1.0 if g['testo'].strip() == 'SI' else 0.0), 'ms': g['totale']}
