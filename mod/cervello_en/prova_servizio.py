# GENERATO da strumenti/lingua.py: si cambia cervello/prova_servizio.py o lingue/en/
# Solo per i collaudi (servizio.py --prova): mette in memoria scambi gia' avvenuti e mostra che cosa ha deciso il cervello. Il gioco non lo usa mai.
from stanza_sim import norma


def comando(s, d):
    rio = s.rio
    if d.get('che') == 'ultima':   # l'ultima risposta con i dettagli interni
        r = getattr(s, 'ultima', {})
        return {k: r.get(k) for k in ('via', 'classe', 'tipo', 'argomenti', 'problemi', 'tentativi', 'tempi_ms', 'dice', 'ordini', 'ordini_it', 'dialogo')} | {'p6': rio.p6, 'p7': rio.p7, 'fermati': rio.fermati, 'conferma': rio.conferma}
    if d.get('che') == 'memoria':
        return {'scambi': rio.memoria.scambi, 'di_lui': rio.memoria.di_lui, 'di_te': rio.memoria.di_te, 'riassunto': rio.memoria.riassunto, 'fatte': rio.memoria.fatte, 'luogo': rio.stanza.luogo, 'flag': sorted(map(str, rio.stanza.flag)), 'vista': rio._testa()}
    if d.get('che') == 'scambi':
        from cervello import CHIEDE_USCITA
        s.interrompi()
        with s.turno:
            for op, detto, gioco in d['scambi']:
                rio.memoria.aggiungi(op, detto, [tuple(g) for g in gioco], 'ordine' if gioco else 'domanda')
                rio.chiesta_uscita = bool(CHIEDE_USCITA.search(detto.lower())) and not gioco
                rio.conferma = None
            if d.get('attende'):   # Rio ha appena chiesto "vuoi che...?" per questa voce di S.AZIONI
                rio.conferma = {'unita': [{'voce': d['attende'], 'ordini': rio.stanza.coda(d['attende']), 'via': None}], 'volte': 1}
        return {'fatto': len(d['scambi'])}
    return {'errore': 'che?'}
