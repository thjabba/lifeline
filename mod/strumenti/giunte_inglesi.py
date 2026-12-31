"""giunte_inglesi.py : le voci con cui il cervello inglese chiama gli ordini ("go to the lounge", "open the first locker from the left") e che gli elenchi del gioco non hanno -> lingue/en/giunte_elenchi.tsv (vocabolario, ordine, frase).
Poi elenchi_inglesi.py le mette negli elenchi: cosi' quello che Rio nomina si puo' dire anche a lei, e parte subito. Da rifare quando cambiano le etichette. L'italiano non e' toccato."""
import glob, os, re, sys
sys.dont_write_bytecode = True; Q = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, Q + '/cervello_en')
import scena, detto as DET
from stanza_sim import norma
NUMERI = dict(zip('123456789', 'one two three four five six seven eight nine'.split()))
F = Q + '/lingue/en/giunte_elenchi.tsv'
fatte = {}; doppie = set()
DI_PRIMA = {(r.split('\t')[0], DET.piana(r.rstrip('\n').split('\t')[2])) for r in open(F, encoding='utf-8')} if os.path.exists(F) else set()   # quelle messe l'altra volta non contano come frasi del gioco
for f in sorted(glob.glob(Q + '/stanze_en/[0-9]*/stanza.json')):
    p = scena.pacchetto(int(f.replace('\\', '/').split('/')[-2])); L = {}
    def lista(v):
        if v not in L: L[v] = {DET.piana(z[7]) for z in (r.rstrip('\r\n').split('\t') for r in open(scena.lista(p.SCENA, v), encoding='utf-8')) if z[0] == 'F' and len(z) > 7 and (os.path.basename(scena.lista(p.SCENA, v))[:-4], DET.piana(z[7])) not in DI_PRIMA}
        return L[v]
    for e, (posto, o) in p.AZIONI.items():
        voc = p.VOCABOLARI.get(posto or 'libera')
        if not voc: continue
        x = re.sub(r'\b\d\b', lambda m: NUMERI.get(m[0], m[0]), re.sub(r' \(os_\d+\)$', '', e)).lower()
        V = [x]
        m = re.fullmatch(r'(.+?) (?:at|by|in front of) (?:the )?[\w\' ]+', x)   # "turn right at the security room": li' davanti basta "turn right"
        if m and not re.match(r'(?:look|shoot|fire)$|(?:look|shoot|fire|knock) at', m[1]) and len(m[1].split()) > 1: V.append(m[1])
        if x == 'go out to the hallway': V += ['go out into the hallway', 'go into the hallway', 'head out to the hallway', 'step out into the hallway']
        if x == 'go to the middle of the room': V += ['go back to the middle of the room', 'come back to the middle of the room']
        for t in V if lista(voc) else ():
            t = t.strip(' ,')
            if DET.piana(t) in lista(voc) or not DET.piana(t): continue
            k = (os.path.basename(scena.lista(p.SCENA, voc))[:-4], t)
            if fatte.get(k, o.lower()) != o.lower(): doppie.add(k)
            fatte.setdefault(k, o.lower())
for f in glob.glob(Q + '/english/commands/*.tsv'):   # l'ordine del gioco e' scritto "The Infirmary. go there": il nome da solo non c'era
    R = [r.rstrip('\r\n').split('\t') for r in open(f, encoding='utf-8') if r.startswith('F\t')]; n = os.path.basename(f)[:-4]; ci = {r[7] for r in R if (n, DET.piana(r[7])) not in DI_PRIMA}
    if any(r[6].lower() == 'the infirmary. go there' for r in R):
        for t in ('infirmary', 'the infirmary'):
            if t not in ci: fatte[n, t] = 'the infirmary. go there'
for k in doppie: fatte.pop(k, None)
open(F, 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%s\t%s\n' % (v, o, t) for (v, t), o in sorted(fatte.items()))); print(len(fatte), 'giunte, tolte perche\' valgono per due ordini:', len(doppie), sorted(doppie)[:8])
