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
