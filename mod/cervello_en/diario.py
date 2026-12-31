# GENERATO da strumenti/lingua.py: si cambia cervello/diario.py o lingue/en/
# La memoria di Rio di quello che e' successo nel gioco. Il gioco scrive un diario (rio_diario/<partita>.jsonl, contratto in ../DIARIO.md) mentre si gioca, in tutte le stanze; qui si legge e se ne fanno ricordi.
# Il diario va di pari passo con i salvataggi: partita nuova = vuoto, salvataggio caricato = com'era in quel momento. Qui non si tiene niente da parte: cambiato il file, cambiano i ricordi.
# Non c'e' niente di scritto per una stanza sola: che cosa resta in mente di ogni stanza sta in ../stanze/ricordi.json (strumenti/prepara_ricordi.py).
import collections, functools, json, os, re, unicodedata
from percorsi import ITALIANO, PROVA, QUI

_AVV = r"(?:(?:still|surely|definitely|probably|just|already|perfectly|doing|certainly|out there|totally|absolutely|really|now|long|sadly) )*"

NOME = re.compile(r'[\w-]{1,120}\.jsonl')
# "che cosa abbiamo fatto finora?", "ti ricordi...", "racconta che cos'e' successo": vuole la storia di questa partita
RICORDO = re.compile(r"\bremember\w*|\bforg[eo]t\w*|\brecall\b|\bwhat (?:have|had|did|all did) (?:we|you|i) (?:\w+ )?(?:done|do|did|seen|see|found|find|discover\w*|read|taken|take|check\w*|look\w*|figure\w*)\b|\bwhat (?:has |had |all )?(?:\w+ )?happened\b|\b(?:so|thus) far\b|\b(?:until|till|up to) now\b|\brecap\b|\bsum (?:it |things |everything )?up\b|\bsummar\w*|\bwhat did (?:we|you) .{0,25}\b(?:before|first|earlier|last)\b|\balready (?:done|do|did|seen|see|been|read|taken|take|look\w*|check\w*)\b|\b(?:did|have) (?:you|we) already\b")
# "che cosa hai detto davanti alla porta?", "quali erano le parole?": vuole le parole della storia, quelle dette ad alta voce
CHE_HAI_DETTO = re.compile(r"\b(?:did|have|had) (?:you|we) (?:\w+ ){0,2}?(?:say|said|read|pronounce\w*|recite\w*|answer\w*|reply|replied)\b|\byou (?:just |had |have )?(?:said|read out|recited|pronounced)\b|\b(?:the|those|which|exact|what) (?:\w+ )?(?:words|phrase|sentence)\b|\bpass ?(?:word|phrase)s?\b|\b(?:repeat|say (?:it|that|them) again|tell me again)\b|\bwhat (?:did|does|was) .{0,20}\b(?:voice|doors?|speakers?|loudspeaker\w*|intercom)\b")
NEGA_DETTO = re.compile(r"\bi (?:did not|have not|had not|never) (?:\w+ )?(?:say|said|read|recite\w*|pronounce\w*) (?:anything|any|a (?:single )?word|it|that|nothing)\b|\bi (?:said|read) nothing\b|\bi do not (?:\w+ )?(?:remember|recall|know) (?:saying|reading|what i (?:said|read))\b|\bi (?:did not|never) (?:speak|spoke|talk)\b")
SCONTRO = re.compile(r"\b(?:monsters?|creatures?|fight\w*|fought|battles?|combat|enem(?:y|ies)|beasts?)\b|\b(?:you|we|it|i|they) (?:\w+ )?(?:kill|killed|shot|shoot|hit|hurt|wounded|saved?|beat|defeat\w*)\b|\b(?:wounded|injured|wounds?)\b|\bwere you (?:\w+ )?(?:scared|afraid|terrified)\b|\bhow many (?:shots|bullets|rounds|times)\b")
TUTTO = re.compile(r"\bwhat (?:was|is|does|did|do) .{0,25}?\b(?:written|say|says|said)\b|\bwrit(?:ten|ing)\b|\bread\b|\btalk(?:s|ed|ing)? about\b|\bwhat (?:was|is) it about\b")


def piatta(t):
    from detto import contrazioni   # "don't" -> "do not", "Gino's" -> "gino s"
    t = contrazioni(t.lower().replace('’', "'"))
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower().replace('’', "'")) if unicodedata.category(c) != 'Mn')
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', t).split())


def forma(ordine):
    """'Read + Magazine', 'Read the magazine' e ['Read', 'Magazine'] sono lo stesso ordine"""
    x = (' '.join(ordine) if isinstance(ordine, (list, tuple)) else ordine).lower().replace('+', ' ').replace('.', ' ').replace('get ', 'take ').replace('look in ', 'check ').replace('look at ', 'check ').replace('search ', 'check ')
    return ' '.join(w for w in x.split() if w not in ('the', 'to', 'go', 'walk', 'run'))


def pulito(t):
    """Il testo di un pannello del gioco senza i segni di impaginazione, su una riga"""
    t = re.sub(r'@c[0-9a-fA-F]{8}\d?|@[a-z]{1,2}-?\d+|\|', '', t.replace('\\n', '\n'))
    righe = [' '.join(x.split()).strip(' -') for x in t.split('\n')]
    r = ''
    for x in righe:
        if x:
            r += x if not r else (' ' if r[-1] not in '.!?:;' and (x[0].islower() or r[-1] == ',') else ' / ') + x
    return r


_VOCI = {}
SECONDE = {'102'}   # a rileggerlo dice una cosa nuova


def voci():
    """numero -> battuta in italiano, per le voci gia' tradotte"""
    if not _VOCI:
        for n in ('voices.tsv', 'voci_consulto.tsv'):
            with open(os.path.join(ITALIANO, n), encoding='utf-8') as fh:
                for r in fh:
                    p = r.rstrip('\n').split('\t')
                    if len(p) > 1 and p[0].isdigit() and p[1].strip():
                        _VOCI[int(p[0])] = ' '.join(p[1].replace('/', ' ').replace('|', ' ').split())
    return _VOCI


def scritto(d, i):
    """Che cosa c'e' scritto su una cosa che si legge: quello che Rio legge ad alta voce e quello che si vede sulla pagina (l'analisi dell'operatore mostra lo stesso foglio). d = pacchetto della stanza, i = la cosa."""
    c, r, v = d['cose'][i], [], voci()
    if c.get('illeggibile') or c.get('chiave') == 'appunto':
        return ''
    for o in d['ordini']:
        if o.get('verbo') == 'leggi' and (o.get('cosa') == i or i in (o.get('oggetto'), o.get('cosa_id'))):
            for x in sorted(o['casi'], key=lambda x: x.get('se', {}).get(str(c['letto'])) == 1):   # prima quello che dice la prima volta; "l'ho gia' letto" solo se non c'e' altro
                if r and x.get('se', {}).get(str(c['letto'])) == 1 and str(c['letto']) not in SECONDE:
                    continue
                t = ' '.join(v[b] for b in x.get('battute', []) if b in v)
                if t and t not in r and any(len(p) > 3 for p in t.split()):
                    r.append(t)
    letto = ' '.join(dict.fromkeys(r[:2]))
    pagina = [pulito(a['testo']) for o in c.get('oggetti', []) for a in d['oggetti'].get(o, {}).get('analisi_operatore', []) if a.get('testo')]
    return '; '.join(x for x in ('reading it you said: «%s»' % letto if letto else '', 'on the page it says: «%s»' % ' / '.join(dict.fromkeys(pagina)) if pagina else '') if x)


def _ricordi():
    try:
        with open(os.path.join(PROVA, 'stanze_en', 'ricordi.json'), encoding='utf-8') as fh:
            return {int(k): v for k, v in json.load(fh)['stanze'].items()}
    except (OSError, ValueError, KeyError):   # senza, restano i ricordi della stanza dov'e'
        return {}


def _in_scontro():
    """ordine dato in uno scontro -> come si dice ('shoot left eye' -> "spara all'occhio sinistro")"""
    r, d = {}, os.path.join(ITALIANO, 'commands')
    try:
        for n in sorted(os.listdir(d)):
            if n.startswith('os_btl') and n.endswith('.tsv'):
                with open(os.path.join(d, n), encoding='utf-8') as fh:
                    for x in fh:
                        p = x.rstrip('\n').split('\t')
                        if len(p) > 7 and p[0] == 'F':
                            r.setdefault(forma(p[6].replace('|', ' ')), p[7])
    except OSError:
        pass
    return r


def quanto(s):
    return 'a few seconds' if s < 15 else 'about twenty seconds' if s < 28 else 'about half a minute' if s < 45 else 'about a minute' if s < 80 else 'about a minute and a half' if s < 105 else 'about %s minutes' % {2: 'two', 3: 'three', 4: 'four', 5: 'five'}.get(round(s / 60), round(s / 60))


def quando(s):
    return 'just now' if s < 45 else 'a little while ago' if s < 240 else 'a few minutes ago' if s < 1200 else 'about half an hour ago' if s < 2700 else 'about an hour ago' if s < 5400 else 'hours ago'


def volte(n):
    return {1: 'once', 2: 'twice'}.get(n) or '%s times' % {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}.get(n, n)


class Diario:
    RICORDI, SCONTRI = None, None

    def __init__(self, cartella=None):
        self.cartella, self.nome = cartella, None
        self.momenti = ()   # quelli della storia gia' passati (strati.py): ce li mette umore.py a ogni frase
        self._azzera()
        if Diario.RICORDI is None:
            Diario.RICORDI, Diario.SCONTRI = _ricordi(), _in_scontro()

    def _azzera(self):
        self.punto, self.righe, self.adesso, self.monco, self.aperto = 0, [], 0.0, False, False

    # ------------------------------------------------ leggere
    def leggi(self, nome):
        """Le righe nuove del diario di questa partita. Nome diverso = altra partita: si ricomincia. Senza file non ci sono ricordi, e va bene cosi'."""
        if not (isinstance(nome, str) and NOME.fullmatch(nome) and self.cartella):
            self.nome = None; self._azzera()
            return False
        if nome != self.nome:
            self.nome = nome; self._azzera()
        try:
            f = os.path.join(self.cartella, nome)
            if os.path.getsize(f) < self.punto:   # riscritto piu' corto
                self._azzera()
            with open(f, 'rb') as fh:
                fh.seek(self.punto)
                nuovo = fh.read()
        except OSError:
            self._azzera()
            return False
        fine = nuovo.rfind(b'\n') + 1   # l'ultima riga puo' essere scritta a meta'
        self.punto += fine
        for r in nuovo[:fine].decode('utf-8', 'replace').split('\n'):
            try:
                x = json.loads(r)
            except ValueError:
                continue
            if isinstance(x, dict) and isinstance(x.get('e'), str) and isinstance(x.get('t'), (int, float)):
                self.adesso = max(self.adesso, float(x['t']))
                self.monco |= x['e'] == 'senza_passato'
                self.righe.append(x)
        self.aperto = bool(self.righe) or self.punto == 0
        return True

    def c_e(self):
        return self.nome is not None and bool(self.righe)

    # ------------------------------------------------ che cosa e' successo
    def scene(self):
        """le stanze dove e' stata, nell'ordine in cui ci e' entrata l'ultima volta"""
        r = {}
        for x in self.righe:
            if x['e'] == 'stato':   # salvataggio di prima del diario: e' stata dove qualcosa risulta gia' fatto
                f = set(x.get('flag') or [])
                r.update({n: 0.0 for n, q in self.RICORDI.items() if any(set(g) & f for c in q['cose'] for g, _, p in c.get('fatte', []) if p > 1)})
            if x['e'] == 'scena' and x.get('s') in self.RICORDI:
                r.pop(x['s'], None); r[x['s']] = x['t']
        return r

    def flag(self):
        """Le bandierine accese adesso secondo il diario, di tutto il gioco: la domanda del gioco porta solo quelle della stanza dov'e'"""
        r = set()
        for x in self.righe:
            if x['e'] == 'stato':
                r |= {y for y in x.get('flag') or [] if isinstance(y, int)}
            elif x['e'] == 'flag' and isinstance(x.get('n'), int):
                (r.add if x.get('x') else r.discard)(x['n'])
        return r

    def nome_stanza(self, n):
        return self.RICORDI[n]['nome'] if n in self.RICORDI else None

    def ordini(self, scena=None):
        """(secondi, scena, vocabolario, ordine come lista di pezzi)"""
        return [(x['t'], x.get('s'), x.get('v', ''), x['o']) for x in self.righe if x['e'] == 'ordine' and isinstance(x.get('o'), list) and x['o'] and all(isinstance(y, str) for y in x['o']) and (scena is None or x.get('s') == scena)]

    def segni(self, scena):
        """I segni che il gioco non registra (il rapporto letto), dagli ordini dati in quella stanza: {segno}. E tutti quelli che la stanza puo' avere."""
        t = self.RICORDI.get(scena, {}).get('segni', {})
        noti = {forma(k): v for k, v in t.items()}
        return {noti[f] for _, _, _, o in self.ordini(scena) if (f := forma(o)) in noti}, set(noti.values())

    def scontri(self):
        """Uno per ogni scontro finito (o ancora in corso, senza fine): {'inizio', 'fine', 's'}"""
        r = []
        for x in self.righe:
            if x['e'] != 'scontro' or x.get('s', 0) >= 1000:
                continue
            if x.get('x'):
                r.append({'inizio': x, 'fine': None, 's': x.get('s')})
            else:
                if not r or r[-1]['fine']:
                    r.append({'inizio': None, 'fine': None, 's': x.get('s')})
                r[-1]['fine'] = x
        return [x for x in r if x['fine']]

    def scontro(self, k, breve=False):
        """Lo scontro raccontato in fatti. k = uno di scontri()"""
        a, f = k['inizio'] or {}, k['fine']
        num = lambda x, n: x[n] if isinstance(x.get(n), (int, float)) and not isinstance(x.get(n), bool) else None
        quanti = max(len(x['nemici']) if isinstance(x.get('nemici'), list) else 0 for x in (a, f)) or 1   # alla fine ci sono anche quelli arrivati dopo
        chi = 'a monster' if quanti == 1 else '%s monsters' % {2: 'two', 3: 'three', 4: 'four', 5: 'five'}.get(quanti, quanti)
        dove = self.nome_stanza(k['s'])
        r = '%s%s against %s, %s' % ('Fight', ' (%s)' % dove if dove else '', chi, quando(self.adesso - f['t']))
        r += {'vinto': ': you killed it' if quanti == 1 else ': you killed them all' if f.get('uccisi', quanti) >= quanti else ': you killed %s of them' % f['uccisi'], 'perso': ': it ended badly'}.get(f.get('esito'), ': it\'s over')
        if num(f, 'durata'):
            r += ', it lasted ' + quanto(f['durata'])
        if breve:
            return r + '.'
        r += '.'
        ferite, minima, prima = num(f, 'ferite'), num(f, 'min'), num(a, 'q')
        if ferite == 0 or ferite is None and minima is not None and prima is not None and minima >= prima:
            r += ' It never touched you.'
        elif ferite:
            r += ' You got hit %s%s.' % (volte(ferite), '' if minima is None else ', and you almost died' if minima <= 180 else ', and it hurt you badly' if minima <= 400 else ', and it hurt' if minima <= 750 else ', but nothing serious')
        if num(f, 'c'):
            r += ' In the middle of it you healed yourself with %s.' % ('one capsule' if f['c'] == 1 else '%d capsules' % f['c'])
        o = f.get('ordini') if isinstance(f.get('ordini'), dict) else {}
        c = collections.Counter()
        for q, n in o.items():
            t = self.SCONTRI.get(forma(q))
            if t and isinstance(n, int):
                c[t] += n
        if c:
            r += ' The operator\'s orders, from the most repeated: ' + ', '.join('"%s"%s' % (t, ' (%s)' % volte(n) if n > 1 else '') for t, n in c.most_common(5)) + '.'
        return r

    # ------------------------------------------------ le battute della storia
    def scene_parlate(self):
        """Le scene guidate gia' passate: [{'s', 'da', 'a', 'righe': [(numero, testo)]}]. Una scena = almeno tre battute di fila senza ordini in mezzo, con due di Rio"""
        r, ora, v = [], None, voci()
        for x in self.righe + [{'e': 'ordine'}]:
            if x['e'] in ('ordine', 'scena', 'scontro', 'morta'):
                if ora and len(ora['righe']) >= 3 and sum(n < 10000 and len(t.split()) > 2 for n, t in ora['righe']) >= 2:
                    r.append(ora)
                ora = None
            elif x['e'] == 'voce' and x.get('s') in self.RICORDI and v.get(x.get('n')):
                if ora and x['t'] - ora['a'] > 45:
                    if len(ora['righe']) >= 3:
                        r.append(ora)
                    ora = None
                ora = ora or {'s': x['s'], 'da': x['t'], 'righe': []}
                ora['a'] = x['t']; ora['righe'].append((x['n'], v[x['n']]))
        return r

    def dette_da_lei(self):
        """Tutto quello che ha gia' detto ad alta voce nella storia, in questa partita (battute di almeno quattro parole)"""
        v = voci()
        return tuple(dict.fromkeys(v[x['n']] for x in self.righe if x['e'] == 'voce' and isinstance(x.get('n'), int) and x['n'] < 10000 and len(v.get(x['n'], '').split()) >= 4))

    def detto_prima(self, frase, lettere=900):
        """Le parole dette davvero nella scena di cui chiede: quella che nomina ("la luna di miele"), se no l'ultima. '' se non lo chiede o non c'e'."""
        n = piatta(frase)
        chiede = CHE_HAI_DETTO.search(n)
        rad = lambda t: {w[:6] for w in piatta(t).replace("'", ' ').split() if len(w) > 4 and w not in ('these', 'those', 'there', 'where', 'about', 'which', 'front', 'would', 'exact', 'spoke', 'reading', 'words', 'before', 'again', 'right', 'could', 'doing', 'while')}
        cerca, scene = rad(frase), self.scene_parlate()
        if not scene:
            return ''
        voti = [(len(cerca & rad(' '.join(t for _, t in q['righe']) + ' ' + (self.nome_stanza(q['s']) or ''))), i) for i, q in enumerate(scene)]
        quanti, i = max(voti)
        if not chiede and quanti < 2 or not quanti and self.adesso - scene[-1]['a'] > 1500:
            return ''
        q = scene[i if quanti else -1]
        chi = lambda k: 'you' if k < 10000 else next((p['nome'] for p in persone() if k in p.get('voci', ())), 'the voice')
        righe, t = q['righe'], ''
        if sum(len(x) for _, x in righe) > lettere:   # il pezzo che risponde di piu'
            meglio = max(range(len(righe)), key=lambda j: (sum(len(cerca & rad(x)) for _, x in righe[max(0, j - 3):j + 6]), j))
            righe = righe[max(0, meglio - 5):meglio + 10]
        for k, x in righe:
            if len(t) + len(x) > lettere:
                break
            t += '%s%s: «%s»' % ('; ' if t else '', chi(k), x)
        return 'The words really said out loud, in order, %s (%s): %s. The ones marked "you" were said by you: if they ask, say them again.' % (quando(self.adesso - q['a']), self.nome_stanza(q['s']), t)

    def ultime_sue(self):
        """La riga sempre presente, finche' e' fresca: le ultime battute di Rio nell'ultima scena guidata"""
        q = (self.scene_parlate() or [None])[-1]
        if not q or self.adesso - q['a'] > 900:
            return ''
        r = [t for k, t in q['righe'] if k < 10000 and len(t.split()) > 3][-4:]
        while r and sum(map(len, r)) > 260:
            r.pop(0)
        return 'In the last scene, %s (%s), you said out loud: %s.' % (quando(self.adesso - q['a']), self.nome_stanza(q['s']), ' '.join('«%s»' % x for x in r)) if r else ''

    # ------------------------------------------------ i ricordi per il modello
    def pagina(self, scena, nome, ha):
        """Che cosa c'e' scritto su una cosa di questa stanza, se Rio l'ha letta. nome = il titolo della cosa nel pacchetto; ha(flag) = quel segno c'e'?"""
        c = next((c for c in self.RICORDI.get(scena, {}).get('cose', []) if c['nome'] == nome and c.get('scritto')), None)
        return c['scritto'][0].upper() + c['scritto'][1:] + '.' if c and ha(c['letto']) else ''

    def _fatte(self, scena, flag):
        """[(peso, nome della cosa, che cosa ha fatto, cosa)] in un'altra stanza"""
        segni = self.segni(scena)[0]
        ha = lambda f: any(x in flag or x in segni for x in f)
        return [(p, c['nome'], t, c) for c in self.RICORDI.get(scena, {}).get('cose', []) for f, t, p in c.get('fatte', []) if ha(f)]

    def etichetta(self, scena, ordine):
        return self.RICORDI.get(scena, {}).get('menu', {}).get(forma(ordine))

    def passato(self, scena, flag):
        """Righe sempre presenti: corte. Gli scontri, che cosa ha fatto qui e in che ordine, le stanze di prima. flag = tutte le bandierine note del gioco."""
        if not self.c_e():
            return []
        flag = flag | self.flag()
        r = [self.scontro(k) for k in self.scontri()[-2:]]
        n = len(self.scontri())
        if n > 2:
            r.insert(0, 'Fights so far: %d.' % n)
        elif n == 1:
            r[0] += ' It\'s the first one, and the only one so far.' if not self.monco else ''
        qui = []
        for t, _, _, o in self.ordini(scena):
            e = self.etichetta(scena, o)
            if e and (not qui or qui[-1][0] != e):
                qui.append((e, t))
        if qui:
            r.append('In this room, in order, the operator had you: ' + '; '.join(e for e, _ in qui[-20:]) + '. The last thing: ' + quando(self.adesso - qui[-1][1]) + '.')
        for s in [x for x in self.scene() if x != scena][-6:]:
            f = sorted(self._fatte(s, flag), key=lambda x: -x[0])[:4]
            r.append('Before this you were here: %s.%s' % (self.nome_stanza(s), ''.join(' %s: %s' % (a.split(',')[0], b) for _, a, b, _ in f)))
        gente = incontrate(self.momenti)
        return r + [x for x in (self.ultime_sue(), gente) if x]

    def su(self, frase, scena, flag, cose=()):
        """Righe in piu', solo quando servono: di che cosa parla la frase. cose = le cose di questa stanza nominate (id del pacchetto o chiave)."""
        if not self.c_e():
            return []
        n, r, flag = piatta(frase), [], flag | self.flag()
        if (d := self.detto_prima(frase)):
            r.append(d)
        if SCONTRO.search(n):
            r += [self.scontro(k) for k in self.scontri()[:-2]][-4:]
        for s in [x for x in self.scene() if x != scena]:   # nomina una stanza di prima, o una cosa che stava la'
            detta = piatta(self.nome_stanza(s)) in n
            for p, a, b, c in self._fatte(s, flag):
                if detta or c['parole'] and re.search(c['parole'], n):
                    r.append('In %s, %s: %s' % (self.nome_stanza(s), a, b) + (' ' + c['scritto'][0].upper() + c['scritto'][1:] + '.' if c.get('scritto') and p == 6 else ''))
        if RICORDO.search(n):
            r += self.dialoghi(scena)
        return list(dict.fromkeys(r))[:10]

    def dialoghi(self, scena):
        """Quello che si sono detti nei dialoghi della storia, prima che si potesse parlare liberamente: gli ultimi scambi, con le parole del gioco."""
        r, v, ultimo = [], voci(), None
        liberi = {x[2] for x in self.ordini() if self.etichetta(x[1], x[3])}
        for x in self.righe:
            if x.get('s') not in self.RICORDI:   # l'addestramento prima della storia non e' vita di Rio
                continue
            if x['e'] == 'ordine' and x.get('v') not in liberi and isinstance(x.get('o'), list):
                ultimo = (x['t'], _frase(x.get('v', ''), x['o']))
            elif x['e'] == 'voce' and ultimo and x['t'] - ultimo[0] < 20 and v.get(x.get('n')):
                if ultimo[1]:
                    r.append('operator: "%s" - you: "%s"' % (ultimo[1], v[x['n']]))
                ultimo = None
        return ['In your first conversations: ' + '; '.join(r[-6:]) + '.'] if r else []


_FRASI = {}


def _frase(vocabolario, ordine):
    """L'ordine come si dice in italiano, dall'elenco di quel vocabolario; None se non c'e'"""
    if vocabolario not in _FRASI:
        r = {}
        try:
            with open(os.path.join(ITALIANO, 'commands', os.path.basename(vocabolario) + '.tsv'), encoding='utf-8') as fh:
                for x in fh:
                    p = x.rstrip('\n').split('\t')
                    if len(p) > 7 and p[0] == 'F':
                        r.setdefault(forma(p[6].replace('|', ' ')), p[7])
        except OSError:
            pass
        _FRASI[vocabolario] = r
    return _FRASI[vocabolario].get(forma(ordine))


# ==================================================================== le persone: chi ha incontrato, vivo o morto, che cosa le ha detto (K6)
# scheda/ANTICIPAZIONI_persone.json. momenti = quelli gia' passati in questa partita; nella prima stanza non ce n'e' nessuno e qui non esce niente.
@functools.lru_cache(None)
def persone():
    try:
        with open(os.path.join(QUI, 'scheda', 'ANTICIPAZIONI_persone.json'), encoding='utf-8') as fh:
            r = json.load(fh)['persone']
    except (OSError, ValueError, KeyError):
        return ()
    for p in r:
        p['re'], p['chiede'] = re.compile(p['parole']), re.compile(p.get('chiede') or p['parole'])
    return tuple(r)


def stato_di(p, momenti):
    """Uno e uno solo: l'ultimo che ha un momento passato"""
    m = set(momenti or ())
    return next(s for s in reversed(p['stati']) if not s['se'] or m & set(s['se']))


def incontrate(momenti, lettere=280):
    """La riga su chi hanno incontrato e com'e' adesso; oltre 280 lettere (meno di 80 pezzi) restano quelle cambiate per ultime"""
    if not momenti:
        return ''
    posto = {m: i for i, m in enumerate(momenti)}
    r = [(max(posto.get(m, -1) for m in s['se']), s['riga']) for s in (stato_di(p, momenti) for p in persone()) if s['riga'] and s['se']]
    tenute = []
    for x in sorted(r, key=lambda x: -x[0]):
        if sum(len(t) + 2 for _, t in tenute) + len(x[1]) > lettere - 22:
            break
        tenute.append(x)
    return 'Who you two have met: ' + '; '.join(t for _, t in sorted(tenute)) + '.' if tenute else ''


def nominate(testo, domanda=False):
    """Le persone nominate. testo gia' passato da piatta(); domanda = lo dice lui ("tuo padre" e' quello di Rio)"""
    return [p for p in persone() if p['chiede' if domanda else 're'].search(testo)]


# "Gino stara' bene" quando e' morto, "Gino e' morto" quando e' vivo. {N} = la persona, che sta prima o dopo
_ART = r"(?:(?:the|a|an|our|your|my|poor|old|dear|captain|mister|mr|miss|mrs|director|manager|prime|minister|hotel|that|little) )*"
_VIVE = (r"(?:{N})(?P<buco>(?: (?!s\b|and\b)\w+){0,5}?) (?:(?:s|is|are|will be|would be|must be|should be|has to be|stays) " + _AVV + r"(?:alive|well|fine|okay|ok|all right|alright|better|safe|around|somewhere|good\b(?! (?:man|guy|friend|name|\w+ er)\b)|(?!dying|rotting|lying|decomposing|missing|nothing|going to die)\w{2,}ing\b(?! (?:to )?die))\b|"
         r"will (?!not\b|never\b|die\b|be dead)(?:\w+ )?(?:come|be back|help|make it|get here|join|show up|return|know|give|find|tell|fix|catch up|be here)\b|(?:can|could) (?!not\b|never\b)(?:\w+ )?(?:help|give|tell|open|fix)\b|(?:is|are) (?:waiting|on (?:his|her|their) way)\b|knows\b|made it (?:out|back)?\b|got away\b|(?:has )?survived\b|can take care of\b)",
         r"\b(?P<buco>)(?:(?<!did )(?<!not )(?:look for|looking for|find|finding|warn|warning|tell|telling|ask|asking|wait for|waiting for|reach|join|joining|save|saving|rescue|rescuing|talk to|talking to|talk with|speak to|speak with|speaking to|call|calling|meet up with|meet|catch up with)) " + _ART + r"(?:{N})(?! (?:is dead|is gone|was killed|died|dead|like this|like that|in that state|s (?:body|corpse|death|killer|grave|remains|\w+)))")
_MUORE = (r"(?:{N})(?P<buco>(?: (?!s\b|and\b)\w+){0,5}?) (?:(?:s|is|are|must be|has to be) " + _AVV + r"(?:dead|gone|done for|a goner|a dead (?:man|woman))\b|(?:(?:s|has|have|had|is|was|were|got|been) )+(?:\w+ly )?(?:killed|murdered|devoured|eaten|slaughtered|torn apart|ripped apart)\b|(?:has )?(?:died|passed away|bled out)\b|did not (?:make it|survive)\b|(?:is )?no longer with us\b|is no more\b|lost (?:his|her|their) life\b|(?:may (?:he|she|they) )?rest in peace\b|s (?:body|corpse|death|funeral|killer|grave|remains)\b)",
          r"\b(?P<buco>)(?:(?:killed|murdered|devoured|ate|(?:monsters?|they|it|things?) got|slaughtered|(?:body|corpse|death|remains|grave|murder) of|funeral for|avenge|mourn|mourning|bury|(?<!not )dead)) " + _ART + r"(?:{N})(?! s (?!body)\w+)")
_NON = re.compile(r"\b(?:not|never|if|were|was|would have|could have|should have|might have|wish|wanted|before|without|until|thought|believed|used to|had|did|nor|neither)\b")
_FORSE = re.compile(r"\b(?:maybe|perhaps|i hope|we hope|let us hope|hopefully|i think|i guess|i believe|i do not know|who knows|might|may|could|probabl\w+|i imagine|i am afraid|i bet|i suppose|i am sure|must|should|would)\b")


@functools.lru_cache(None)
def _come(i, vive):
    p = next(p for p in persone() if p['id'] == i)
    return [re.compile(x.replace('{N}', p['parole'])) for x in (_VIVE if vive else _MUORE)]


def _dice(p, n, vive):
    """La frase n (gia' piatta) da' quella persona per viva, o per morta: le parole che lo dicono"""
    for r in _come(p['id'], vive):
        for m in r.finditer(n):
            if not _NON.search(n[max(0, m.start() - 45):m.start()] + ' ' + m.group('buco')) and not any(q is not p and q['re'].search(m.group('buco')) for q in persone()):
                return m.group(0)
    return ''


COME_NOME = {'padre': 'my father', 'madre': 'my mother', 'mostro_umano': 'human monster', 'moglie': 'the prime minister s wife'}


def sorte(dice, frase, momenti):
    """Chi e' morto trattato da vivo, o il contrario: [(nome, che cosa non va, detto al modello)]. Vale quello che Rio sa adesso, non quello che succedera'."""
    f, r = nominate(piatta(frase), True), []
    for s in re.split(r'(?<=[.!?;:])\s+', dice):
        n, chiede = piatta(s), s.rstrip().endswith('?')
        chi = nominate(n)
        if not chi and len(f) == 1:   # "E Gino?" - "Starà bene, vedrai.": parla di lui
            chi, n = f, COME_NOME.get(f[0]['id'], f[0]['id']) + ' ' + re.sub(r"^(?:(?:no|nah|yes|yeah|well|so|but|and|sure|relax|do not worry|operator|sadly|unfortunately|of course|oh) )+", '', n)
        for p in chi:
            v, nome = stato_di(p, momenti)['vita'], p['nome'][0].upper() + p['nome'][1:]
            if v == 'morto' and _dice(p, n, True):
                r.append((p['id'], nome + ': dead, and you know it. Don\'t talk as if they were alive.'))
            elif v == 'mostro' and _dice(p, n, True):
                r.append((p['id'], nome + ': a monster by now, and you know it. Don\'t talk as if they were still the person they were.'))
            elif v == 'vivo' and not chiede and _dice(p, n, False):
                r.append((p['id'], nome + ': alive, as far as you know. Don\'t talk as if they were gone.'))
            elif v == 'ignota' and not chiede and not _FORSE.search(n) and (_dice(p, n, False) or re.search(r'\b(?:alive|well|fine|okay|ok|all right|alright|safe|good|survived|made it)\b', _dice(p, n, True))):
                r.append((p['id'], nome + ': what became of them you don\'t know. Don\'t state it as certain, one way or the other.'))
    return r


CHE_HA_DETTO = re.compile(r"\bwhat (?:\w+ )?(?:did|has|had|does) .{0,25}?\b(?:say|said|tell|told|answer\w*|ask\w*|explain\w*|mention\w*)\b|\bwhat (?:\w+ ){0,3}?(?:told|said to|asked) you\b|\bwhat did you (?:two |guys )?talk about\b|\b(?:his|her|their|last|final|s) (?:last |final |exact )?words\b|\bhow did it go with\b")


def parole_di(diario, frase, quante=5):
    """ "Che cosa ti ha detto Gino?": le parole che quella persona ha detto davvero in questa partita, dalle battute sentite"""
    n = piatta(frase)
    if not diario.momenti or not CHE_HA_DETTO.search(n):
        return []
    r = []
    for p in nominate(n, True)[:2]:
        sue, v, dette = set(p.get('voci', ())), voci(), []
        for x in diario.righe:
            if x['e'] == 'voce' and x.get('n') in sue and len(v.get(x['n'], '').split()) > 4 and v[x['n']] not in dette:
                dette.append(v[x['n']])
        nome = p['nome'][0].upper() + p['nome'][1:]
        if dette:   # le piu' lunghe dicono di piu'; in ordine
            bene = sorted(sorted(range(len(dette)), key=lambda i: -min(len(dette[i]), 160))[:quante])
            r.append('%s told you, word for word: %s. Pass it on in your own words, without imitating their voice.' % (nome, '; '.join('«%s»' % dette[i] for i in bene)))
        elif p.get('voci') and not stato_di(p, diario.momenti)['se']:
            r.append('%s: you haven\'t talked with them yet. Don\'t make up what they told you.' % nome)
    return r
