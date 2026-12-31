# lingua.py : fa la versione di Rio in un'altra lingua a partire da quella italiana, che resta l'originale e non viene mai toccata.
#   lingua.py estrai en [NOME...]   scrive in lingue/en/ le tabelle da tradurre (le voci gia' tradotte restano). NOME: controlli.py, 012, comune, aiuti, scheda/fatti_di_rio ...
#   lingua.py genera en             cervello/ + stanze/ + lingue/en/ -> cervello_en/ + stanze_en/   (cartelle GENERATE: non si toccano a mano)
#   lingua.py manca en [NOME...]    che cosa non e' ancora tradotto, che cosa non va
# Le tabelle:
#   lingue/en/codice/X.txt     le stringhe di cervello/X.py, scritte come nel codice (virgolette comprese):   <<< funzione \n it \n === \n en \n >>>     en: ??? = da fare, = come l'italiano
#   lingue/en/pezzi/X.py       funzioni o assegnamenti interi che nell'altra lingua sono diversi: prendono il posto di quelli con lo stesso nome (metodi: dentro "class Nome:")
#   lingue/en/dati/N.jsonl     le stringhe dei JSON: {"campo","it","en"}   en: null = da fare, true = come l'italiano.  comune.jsonl = quelle che stanno in piu' stanze
#   lingue/en/file/...         file interi (testi, tsv, anche un .py da riscrivere tutto) che prendono il posto di cervello/... o stanze/...
import ast, glob, json, os, re, shutil, sys
QUI = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')).replace('\\', '/')
DEST = os.environ.get('LINGUA_DEST') and os.path.normpath(os.path.join(QUI, '..', os.environ['LINGUA_DEST'])).replace('\\', '/') or QUI   # LINGUA_DEST=lingua_A1 : genera in P/lingua_A1/ invece che in notte/ (una cartella per chi prova, cosi' non ci si calpesta)
leggi = lambda f: open(f, encoding='utf-8', newline='').read().replace('\r\n', '\n')
def scrivi(f, t):
    os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8', newline='\n').write(t)
PAROLE = set(leggi(QUI + '/cervello/scheda/parole_it.txt').split())
COMUNI = set('a i o in no the of and to is with room door table case check go open on off it you one two red bed box desk sofa bar hotel per me do sun suite rio naomi true false none get id log ok max min key data line set all name list join end start stop'.split())
def italiana(s):
    w = [x for x in re.findall(r'[a-zà-ù]+', re.sub(r'\\[a-z]', ' ', s.lower())) if len(x) > 1]
    n = sum(x in PAROLE and x not in COMUNI for x in w)
    return bool(w) and n >= max(1, len(w) * .4)

# ---- codice
def chiavi(testo):
    """posizioni (riga, colonna) delle stringhe che sono solo nomi di campi: d['x'], d.get('x'), {'x': ...} con x usata cosi' altrove"""
    a = ast.parse(testo); sicure = {}
    for n in ast.walk(a):
        c = n.slice if isinstance(n, ast.Subscript) else n.args[0] if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('get', 'pop', 'setdefault') and n.args else None
        if isinstance(c, ast.Constant) and isinstance(c.value, str): sicure[(c.lineno, c.col_offset)] = c.value
    for n in ast.walk(a):
        for k in (n.keys if isinstance(n, ast.Dict) else []):
            if isinstance(k, ast.Constant) and k.value in CHIAVI: sicure[(k.lineno, k.col_offset)] = k.value
    return sicure
CHIAVI = set()
def stringhe(testo):
    """(inizio, fine, sorgente, funzione) di ogni stringa del codice, f-string intere, senza docstring"""
    if not CHIAVI:
        for g in glob.glob(QUI + '/cervello/*.py'): CHIAVI.update(re.findall(r"(?:\[|\.get\(|\.pop\(|\.setdefault\()'([a-z_]+)'(?=[\]),])", leggi(g)))
    K = chiavi(testo); righe = testo.split('\n'); da = [0]
    for r in righe: da.append(da[-1] + len(r.encode()) + 1)
    b = testo.encode(); out = []
    def giu(n, dove, doc=None):
        for c in ast.iter_child_nodes(n):
            if isinstance(c, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): giu(c, (dove + '.' if dove else '') + c.name); continue
            if isinstance(c, ast.Expr) and isinstance(c.value, ast.Constant): continue
            if isinstance(c, ast.JoinedStr) or isinstance(c, ast.Constant) and isinstance(c.value, str):
                if (c.lineno, c.col_offset) in K: continue
                x, y = da[c.lineno - 1] + c.col_offset, da[c.end_lineno - 1] + c.end_col_offset; out.append((x, y, b[x:y].decode(), dove)); continue
            giu(c, dove)
    giu(ast.parse(testo), ''); return out
BLOCCO = re.compile(r'^<<<([^\n]*)\n(.*?)\n===\n(.*?)\n>>>$', re.S | re.M)
def tabella_codice(l, x):
    f = f'{QUI}/lingue/{l}/codice/{x}.txt'
    return {(m[1].strip(), m[2]): m[3] for m in BLOCCO.finditer(leggi(f))} if os.path.exists(f) else {}
def cerca(T, dove, s): return T.get((dove, s), T.get(('', s)))
def estrai_codice(l, x):
    T, visti, righe = tabella_codice(l, x), set(), ['# %s.py: stringhe da tradurre. Vedi strumenti/lingua.py' % x]
    for _, _, s, dove in stringhe(leggi(f'{QUI}/cervello/{x}.py')):
        if (dove, s) in visti or not italiana(s) and (dove, s) not in T and ('', s) not in T: continue
        visti.add((dove, s)); righe += ['<<< ' + dove, s, '===', cerca(T, dove, s) or '???', '>>>']
    for (dove, s), e in T.items():
        if (dove, s) not in visti and not (dove == '' and any(b == s for _, b in visti)): righe += ['<<< ' + dove, s, '===', e, '>>>']
    scrivi(f'{QUI}/lingue/{l}/codice/{x}.txt', '\n'.join(righe) + '\n'); return sum(r == '???' for r in righe)
def nomi_di(albero):
    out = {}
    for n in albero.body:
        for m in ([n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else [t.id if isinstance(t, ast.Name) else ast.unparse(t) for t in n.targets if isinstance(t, (ast.Name, ast.Tuple))] if isinstance(n, ast.Assign) else []): out[m] = n
    return out
def pezzo(testo, n): r = testo.split('\n'); a = min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])]); return a - 1, n.end_lineno, r[a - 1:n.end_lineno]
def codice(l, x, guai):
    if os.path.exists(f'{QUI}/lingue/{l}/file/cervello/{x}.py'): return ''   # riscritto per intero
    t = leggi(f'{QUI}/cervello/{x}.py'); T = tabella_codice(l, x); b = t.encode(); usati = set()
    for a, z, s, dove in sorted(stringhe(t), reverse=True):   # per posizione: in 'x if y else z' l'albero da' prima y
        e = cerca(T, dove, s); usati.add((dove, s)); usati.add(('', s))
        if e is None:
            if italiana(s): guai.append(f'{x}.py {dove}: non in tabella {s[:80]}')
            continue
        if e == '???': guai.append(f'{x}.py {dove}: da fare {s[:80]}'); continue
        if e == '=': continue
        try: ast.parse('(' + e + ')', mode='eval')
        except SyntaxError as err: guai.append(f'{x}.py {dove}: ERRORE non e\' una stringa Python ({err.msg}) {e[:80]}'); continue
        b = b[:a] + e.encode() + b[z:]
    for k in T:
        if k not in usati: guai.append(f'{x}.py {k[0]}: ERRORE voce che nel codice non c\'e\' {k[1][:80]}')
    t = b.decode(); f = f'{QUI}/lingue/{l}/pezzi/{x}.py'
    if os.path.exists(f):
        p = leggi(f); ap = ast.parse(p); at = ast.parse(t); cambi = []; qui = nomi_di(at)
        coperti = {id(n) for n in nomi_di(ap).values()}
        testa = '\n'.join('\n'.join(pezzo(p, n)[2]) for n in ap.body if id(n) not in coperti)
        for m, n in nomi_di(ap).items():
            if isinstance(n, ast.ClassDef) and m in qui:
                metodi = nomi_di(qui[m])
                for mm, nn in nomi_di(n).items():
                    if mm in metodi: cambi.append((*pezzo(t, metodi[mm])[:2], pezzo(p, nn)[2]))
                    else: a = qui[m].end_lineno; cambi.append((a, a, pezzo(p, nn)[2]))
            elif m in qui: cambi.append((*pezzo(t, qui[m])[:2], pezzo(p, n)[2]))
            else: testa += '\n' + '\n'.join(pezzo(p, n)[2])
        r = t.split('\n')
        for a, z, nuove in sorted(cambi, key=lambda c: -c[0]): r[a:z] = nuove
        if testa:   # aggiunte: dopo gli import
            a = max([n.end_lineno for n in ast.parse('\n'.join(r)).body if isinstance(n, (ast.Import, ast.ImportFrom))] or [0]); r[a:a] = testa.split('\n')
        t = '\n'.join(r)
    try: compile(t, x + '.py', 'exec')
    except SyntaxError as err: guai.append(f'{x}.py: ERRORE il file generato non si compila, riga {err.lineno}: {err.msg}')
    return t

# ---- dati
SALTA = set('id ids oggetto oggetti ordine ordini perche giudizio programma generata_da avviso AVVISO formato leggimi pezzo genere fonte fonti nota note nota_classe domanda_da nomi_inglesi nome_inglese en frasi ordini_innocui innocui_se innocui uscite uscite_di uscite_diverse spostamenti posti libero solo_voce distinte azioni_innocue cambia cosa altre_cose voc se da a fino da_quando visto_in tappa tappe tappa_minima chi_lo_sa apre chi stato classe tipo verifica spie_di_rompicapo sicurezza parlando_di riserva dove_letto prove passaggi completezza battaglie scontri altri_cambi_di_scena scene_guidate vocabolari_non_letti analisi_senza_oggetto nascosto segni_nostri vita visibile menu_visibile_se rotte luce gn'.split())
FORZA = set('parole espressione vieta mai gia_note nome titolo breve altri_nomi aspetto testo sempre it dove vicino zona visto_da che_cosa in_piu dice mai_esempi domanda scoperte parole_che_dipendono posti_italiani'.split())   # campi delle stanze che si leggono o si dicono sempre: qui italiana() non basta ("montacarich\\w*", "champagne")
IN_TABELLA = {(d['campo'], d['it']) for f in glob.glob(QUI + '/lingue/*/dati/**/*.jsonl', recursive=True) for d in map(json.loads, filter(str.strip, leggi(f).split('\n')))}   # quello che sta gia' in una tabella si traduce anche se italiana() non lo riconosce ('caramell', '\\bvelen\\w*')
def campi(o, k='', salta=SALTA, forza=frozenset()):
    """(contenitore, chiave, campo, stringa) di ogni stringa da tradurre"""
    voci = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ()
    for a, v in voci:
        if isinstance(o, dict) and a in salta: continue
        c = k + '/' + a if isinstance(o, dict) and re.fullmatch(r'[a-z_]{2,24}', a) and a not in ('bed', 'desk', 'table', 'sofa') else k + ('/*' if isinstance(o, dict) else '')
        if isinstance(v, str):
            if italiana(v) or (c, v) in IN_TABELLA or c.split('/')[-1] in forza and re.search('[A-Za-z]', v): yield o, a, c, v
        else: yield from campi(v, c, salta, forza)
def saltati(o):
    """quello che SALTA nasconde e che pero' si legge o si dice: nomi, parole, etichette e "davanti" di posti, oggetti e ordini; le liste "distinte" di gioco.json. Le etichette stanno tutte nel campo /etichetta"""
    if not isinstance(o, dict): return
    for g, cc in (('posti', ('nome', 'etichetta', 'davanti', 'parole')), ('oggetti', ('nome', 'etichetta', 'parole'))):
        for p in (o[g].values() if isinstance(o.get(g), dict) else ()):
            for a in cc:
                if isinstance(p, dict) and isinstance(p.get(a), str): yield p, a, '/etichetta' if a == 'etichetta' else f'/{g}/*/{a}', p[a]
    for p in o.get('ordini') or []:
        if isinstance(p, dict) and isinstance(p.get('etichetta'), str): yield p, 'etichetta', '/etichetta', p['etichetta']
    for k, c in (o['cose'].items() if isinstance(o.get('cose'), dict) else ()):   # una cosa che si chiama come un campo saltato ("uscite")
        if k in SALTA and isinstance(c, dict): yield from campi(c, '/cose/*', forza=FORZA)
    for c in (o['cose'].values() if isinstance(o.get('cose'), dict) else ()):   # "se" qui e' una lista di testi, non una condizione
        for x in (c.get('se') if isinstance(c, dict) and isinstance(c.get('se'), list) else ()): yield x, 'testo', '/cose/*/se/testo', x['testo']
    for x in (o['addosso'].get('se') or [] if isinstance(o.get('addosso'), dict) else ()): yield x, 'testo', '/addosso/se/testo', x['testo']
    for x in o.get('presenti') or []:
        for a in ('chi', 'nota'):
            if isinstance(x.get(a), str): yield x, a, '/presenti/' + a, x[a]
    for g in ('sblocco', 'in_tasca'):   # cervello.json
        if isinstance(o.get(g), dict) and o[g].get('nota'): yield o[g], 'nota', f'/{g}/nota', o[g]['nota']
CHIAVI_ETICHETTA = ('frasette', 'menu', 'menu_visibile_se', 'menu_solo_decisione', 'gia_fatte', 'verbo_cosa', 'azioni_innocue', 'segni')
def etichette_chiave(o): return [(a, e) for a in CHIAVI_ETICHETTA if isinstance(o, dict) and isinstance(o.get(a), dict) for e in o[a]]
def gira_etichette(o, cerca, guai, n):
    """le voci del menu sono chiavi: si traducono anche quelle, uguali alle etichette. verbo_cosa tiene il verbo interno italiano ("vai", "guarda"), che dall'etichetta inglese non si ricava piu'"""
    if isinstance(o, dict) and isinstance(o.get('menu'), dict) and not o.get('verbo_cosa'):   # come fa come_scena.carica
        P, et = o['posti'], {x['etichetta']: x for x in o['ordini'] if isinstance(x, dict) and x.get('etichetta')}
        o['verbo_cosa'] = {e: [(et[e].get('cosa') if et[e].get('cosa') in o['cose'] else None) if e in et else next((k for k, c in o['cose'].items() if any(P[q].get('etichetta') == e for q in c.get('posti', []))), None), et[e]['verbo'] if e in et else e.split()[0].rstrip(':')] for e in o['menu']}
    for a in {x for x, _ in etichette_chiave(o)}:
        nuovo = {}
        for e, v in o[a].items():
            x = cerca('/etichetta', e) if a != 'segni' or cerca('/etichetta', e) else True
            if x is None: guai.append(f'dati {n} /{a}: da fare la chiave {e[:80]}'); x = e
            x = e if x is True else x
            if x in nuovo: guai.append(f'dati {n} /{a}: ERRORE due voci con la stessa etichetta {x[:80]}')
            nuovo[x] = v
        o[a] = nuovo
def distinte(o, cerca, guai, n):
    if isinstance(o, dict) and isinstance(o.get('distinte'), list):
        for l in o['distinte']:
            x = l and cerca('/distinte', l[0])
            if x is None: guai.append(f'dati {n} /distinte: da fare {l[0]}')
            elif isinstance(x, str): l[:] = x.split(',')
NOTE = {}
def analisi_originale(o, l):
    """l'analisi dell'operatore ha accanto il testo inglese del gioco"""
    if l == 'en' and isinstance(o, dict):
        for p in (o.get('oggetti').values() if isinstance(o.get('oggetti'), dict) else ()):
            for a in p.get('analisi_operatore') or []:
                if a.get('testo_inglese'): a['testo'] = a['testo_inglese']
                if a.get('nome_inglese'): a['nome'] = a['nome_inglese']
                for k in ('testo', 'nome'):   # dove non c'e': i testi del gioco (italian/texts.tsv)
                    if a.get(k) and not a.get(k + '_inglese'): a[k] = NOTE.get(a[k]) or NOTE.get(a[k].strip()) or a[k]
def carica(f): return [json.loads(r) for r in leggi(f).split('\n') if r.strip()] if f.endswith('.jsonl') else json.loads(leggi(f))
def gruppi():
    """nome della tabella -> file JSON da cui viene"""
    G = {}
    for f in sorted(glob.glob(QUI + '/stanze/*/*.json')):
        f = f.replace('\\', '/')
        if os.path.basename(f) in ('stanza.json', 'gioco.json', 'spazio.json', 'dialoghi.json', 'innocui.json', 'cervello.json'): G.setdefault(f.split('/')[-2], []).append(f)
    for n in ('aiuti', 'obiettivi', 'ricordi', 'comuni'): G[n] = [f'{QUI}/stanze/{n}.json']
    G['generi'] = [QUI + '/cervello/generi.json']
    for f in glob.glob(QUI + '/cervello/scheda/*.json*'): f = f.replace('\\', '/'); G['scheda/' + os.path.splitext(os.path.basename(f))[0]] = [f]
    return G
def tabella_dati(l, n):
    f = f'{QUI}/lingue/{l}/dati/{n}.jsonl'; return {(d['campo'], d['it']): d['en'] for d in carica(f)} if os.path.exists(f) else {}
def coppie_note(l):
    """traduzioni che ci sono gia': sottotitoli, testi e menu del gioco (l'altra lingua e' l'inglese dell'originale)"""
    N = {}
    if l != 'en': return N
    righe = lambda f: [r.split('\t') for r in leggi(f).split('\n') if r and not r.startswith('#')]
    B = f'{QUI}/../basi/traduzione/ANTICIPAZIONI_dati/ANTICIPAZIONI_battute.tsv'
    ing = {r[0]: r[6] for r in righe(B) if len(r) > 6} if os.path.exists(B) else {}
    pulita = lambda s: re.sub(r'\s*[|/]\s*', ' ', s).strip()
    for f in ('voices.tsv', 'voci_consulto.tsv'):
        for r in righe(f'{QUI}/italian/{f}'):
            if len(r) > 1 and ing.get(r[0]): N.setdefault(r[1], ing[r[0]]); N.setdefault(pulita(r[1]), ing[r[0]])
    for f in ('texts.tsv', 'menu.tsv', 'parole_chiave.tsv'):
        togli = lambda s: re.sub(r'@(?:c[0-9a-f]{8}|pv\d\d|ph\d\d|[a-z]\d\d)', '', s).replace('\\n', '\n').strip()
        for r in righe(f'{QUI}/italian/{f}'):
            if len(r) > 1: N.setdefault(togli(r[1]), togli(r[0]))
    return N
def ovunque(l):
    """stringa italiana -> traduzione, se in tutte le tabelle e' una sola: la stessa frase non si traduce due volte (ricordi.json ripete quelle delle stanze)"""
    V = {}
    for f in glob.glob(f'{QUI}/lingue/{l}/dati/**/*.jsonl', recursive=True):
        for d in carica(f):
            if isinstance(d['en'], str): V.setdefault(d['it'], set()).add(d['en'])
    return {k: next(iter(v)) for k, v in V.items() if len(v) == 1}
def forzati(f): return FORZA if re.search(r'/\d{3}/\w+\.json$|/ricordi\.json$', f) else frozenset()
def voci_di(ff):
    for f in ff:
        o = carica(f)
        for _, _, c, v in [*campi(o, forza=forzati(f)), *(saltati(o) if f.endswith(('/stanza.json', '/cervello.json')) else ())]: yield c, v
        if re.search(r'/\d{3}/\w+\.json$', f):
            for a, e in etichette_chiave(o):
                if a != 'segni': yield '/etichetta', e
            for x in (o.get('distinte') or [] if f.endswith('/gioco.json') else ()): yield '/distinte', x[0]
def estrai_dati(l, nomi):
    G = gruppi(); quante = {}
    for n, ff in G.items():
        if re.fullmatch(r'\d{3}', n):
            for k in set(voci_di(ff)): quante[k] = quante.get(k, 0) + 1
    note, comune = {**coppie_note(l), **ovunque(l)}, {k for k, q in quante.items() if q > 1}; esito = {}
    T0 = tabella_dati(l, 'comune')
    GIA = {k: e for n in sorted({'comune', *G}) for k, e in tabella_dati(l, n).items() if e is not None}   # una voce che passa da una stanza a comune (o al contrario) si porta dietro la traduzione
    for n in nomi:
        if n == 'comune': voci = sorted(comune)
        elif n in G: voci = list(dict.fromkeys((c, v) for c, v in voci_di(G[n]) if not (re.fullmatch(r'\d{3}', n) and (c, v) in comune)))
        else: print('non conosco', n); continue
        T = tabella_dati(l, n); giro = {k: next((x for x in (T.get(k), GIA.get(k), note.get(k[1])) if x is not None), None) for k in voci}
        scrivi(f'{QUI}/lingue/{l}/dati/{n}.jsonl', ''.join(json.dumps({'campo': c, 'it': v, 'en': e}, ensure_ascii=False) + '\n' for (c, v), e in giro.items()))
        esito[n] = (len(giro), sum(e is None for e in giro.values()), sum(len(v) for (c, v), e in giro.items() if e is None))
    return esito
def dati(l, guai):
    NOTE.update(coppie_note(l))
    C, O = tabella_dati(l, 'comune'), ovunque(l)
    for n, ff in gruppi().items():
        T = tabella_dati(l, n)
        for f in ff:
            o = carica(f)
            stanza = re.search(r'/\d{3}/\w+\.json$', f); cerca_ = lambda c, v: next((x for x in (T.get((c, v)), C.get((c, v))) if x is not None), None)
            voci = [*campi(o, forza=forzati(f)), *(saltati(o) if stanza and f.endswith(('/stanza.json', '/cervello.json')) else ())]
            if stanza: gira_etichette(o, cerca_, guai, n); distinte(o, cerca_, guai, n); analisi_originale(o, l)
            for d, a, c, v in voci:
                e = cerca_(c, v)
                if e is None: e = O.get(v)
                if e is None: guai.append(f'dati {n} {c}: da fare {v[:80]}'); continue
                if e is True: continue
                if re.search(r'parole|vieta|smentita$|espressione|^mai$|gia_note', c.split('/')[-1]):
                    try: re.compile(e)
                    except re.error as err: guai.append(f'dati {n} {c}: ERRORE espressione regolare ({err}) {e[:80]}')
                d[a] = e
            g = f.replace('/stanze/', f'/stanze_{l}/').replace('/cervello/', f'/cervello_{l}/').replace(QUI, DEST)
            scrivi(g, ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in o) if f.endswith('.jsonl') else json.dumps(o, ensure_ascii=False, indent=1))
INTERI = ['cervello/domande_in_lista.txt', 'cervello/cose_comuni.tsv', 'cervello/istruzioni_P6.txt', 'cervello/istruzioni_P7.txt', 'cervello/scheda/rio_T04.txt', 'cervello/scheda/argomenti_T04.txt', 'cervello/scheda/battute_T04.tsv', 'cervello/scheda/esempi_T04.txt',
          'cervello/scheda/orecchio_T04.tsv', 'cervello/scheda/voci_T04.tsv', 'cervello/scheda/ANTICIPAZIONI_orecchio.tsv', 'cervello/scheda/parole_it.txt', 'stanze/nomi.tsv']
NOMI_GIOCO = '''
import glob, json, os, re, sys
D, l = sys.argv[1:]; sys.path.insert(0, D + '/cervello_' + l)
import scena
for f in glob.glob(D + '/stanze_' + l + '/[0-9]*/gioco.json'):
    o = json.load(open(f, encoding='utf-8'))
    if o.get('nomi') is None or not os.path.exists(os.path.dirname(f) + '/stanza.json'): continue
    o['nomi'] = sorted(scena.pacchetto(o['scena']).NOMI); open(f, 'w', encoding='utf-8', newline='\\n').write(json.dumps(o, ensure_ascii=False, indent=1))
'''
def genera(l):
    guai = []
    for c in ('cervello', 'stanze'):
        D = f'{DEST}/{c}_{l}'
        if os.path.isdir(D):   # prima si sposta: se qualcuno la sta usando si ferma qui, intera, invece di restare a meta'
            os.rename(D, D + '_via'); shutil.rmtree(D + '_via')
        shutil.copytree(f'{QUI}/{c}', D, ignore=shutil.ignore_patterns('__pycache__', 'dati', 'BOZZA*', '*.md', 'porta_dentro.py'))
    for f in glob.glob(QUI + '/cervello/*.py'): x = os.path.basename(f)[:-3]; scrivi(f'{DEST}/cervello_{l}/{x}.py', '# GENERATO da strumenti/lingua.py: si cambia cervello/%s.py o lingue/%s/\n' % (x, l) + codice(l, x, guai))
    dati(l, guai); F = f'{QUI}/lingue/{l}/file'
    for c, _, ff in os.walk(F):
        for f in ff:
            r = os.path.relpath(os.path.join(c, f), F).replace('\\', '/'); t, resto = r.split('/', 1); g = f'{DEST}/{t}_{l}/{resto}'; os.makedirs(os.path.dirname(g), exist_ok=True); shutil.copyfile(os.path.join(c, f), g)
    if DEST != QUI:
        for c in ('english', 'prove', 'regola', 'strumenti'):   # solo rimandi
            if os.path.isdir(f'{QUI}/{c}') and not os.path.exists(f'{DEST}/{c}'): import _winapi; _winapi.CreateJunction(f'{QUI}/{c}'.replace('/', '\\'), f'{DEST}/{c}'.replace('/', '\\'))
    # "nomi" di gioco.json nasce dagli elenchi (prepara_stanza.py), non da una traduzione parola per parola: si rifa' con il cervello appena generato
    import subprocess
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', NOMI_GIOCO, DEST, l], capture_output=True, text=True, encoding='utf-8', cwd=DEST)
    if p.returncode: guai.append('dati gioco.json: ERRORE i nomi non si rifanno: ' + (p.stderr.strip().split('\n') or [''])[-1])
    for r in INTERI:
        if not os.path.exists(f'{F}/{r}'): guai.append(f'file {r}: da fare')
    return guai
if __name__ == '__main__':
    che, l, nomi = sys.argv[1], sys.argv[2], sys.argv[3:]
    if che == 'estrai':
        cod = [os.path.basename(f)[:-3] for f in sorted(glob.glob(QUI + '/cervello/*.py'))]; tutti = not nomi
        for x in cod:
            if tutti or x + '.py' in nomi: print(x + '.py', 'da fare', estrai_codice(l, x))
        for n, e in estrai_dati(l, ['comune', *gruppi()] if tutti else [n for n in nomi if not n.endswith('.py')]).items(): print('dati %s: %d voci, da fare %d (%d caratteri)' % (n, *e))
    else:
        g = genera(l); s = [x for x in g if not nomi or any(re.match(r'(?:dati |file )?' + re.escape(n), x) for n in nomi)]
        from collections import Counter
        if nomi or che == 'manca': print('\n'.join(x[:220] for x in s[:int(os.environ.get('QUANTI', 60))]))
        print('ERRORI', sum('ERRORE' in x for x in s), '| da fare', sum('ERRORE' not in x for x in s), dict(Counter(re.match(r'(?:dati |file )?\S+', x)[0] for x in s if 'ERRORE' not in x).most_common(12)))
        sys.exit(any('ERRORE' in x for x in s))
