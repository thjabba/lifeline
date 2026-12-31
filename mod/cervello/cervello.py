# Il cervello di Rio. La parte fissa e' quella della prima stanza (scena 013, tappa T04), il resto lo aggiunge strati.py: copia della versione 3 di intelligenza/cervello, cambiata per vivere dentro il gioco.
# Le righe cambiate hanno la parola GIOCO nel commento. Qui resta solo come Rio pensa e parla; lo stato del gioco e gli ordini sono in rio_gioco.py, HTTP e modello in servizio.py.
import difflib, inspect, json, os, random, re, threading, time, traceback
from percorsi import QUI, INT
import scena
from scena import MODULI, S, gancio, passa
from coerenza import tappa_n
import motore_locale as M
import domanda_ordini as D
from stanza_sim import Stanza, norma, leggi_voci
import conferme
from controlli import (Controlli, classe, domanda_pura, vede_da_se, allarme, sospetta, chiede_aiuto, SOSPETTO, pezzi, a_portata, solo_verbi, uscita_chiara, FORSE_ESCI, con_punto, da_leggere, di_se, RE_SI, GIU, FERITO, RIDE, DEITTICO, MESSAGGIO_ALLARME, NOTA_GENTILE)
try:
    from controlli import gia_chiesta   # la stessa conta del controllo dopo la risposta
except ImportError:   # controlli.py di prima
    def gia_chiesta(frase, storia):
        return sum(difflib.SequenceMatcher(None, norma(x), norma(frase)).ratio() > 0.85 for x in storia[-8:])

UMORI = {'neutra': 0, 'sorriso': 8, 'irritata': 16, 'triste': 24, 'sorpresa': 32, 'angosciata': 40}
GESTI = {'nessuno': 0, 'pensa': 72, 'cenno': 31, 'mano_aperta': 32, 'allarga_braccia': 33, 'saluta': 100, 'esasperata': 103, 'braccia_conserte': 70, 'guarda_in_basso': 84}
ATTI = ['domanda', 'parere', 'ordine', 'conferma', 'racconta', 'cortesia', 'provoca', 'aspetta', 'non_chiaro', 'malessere']
SAI = ['vedo', 'so', 'immagino', 'non_so', 'segreto']
# Pezzi che si possono spegnere per misurare se servono (--opzioni '{"attacchi":0}')
OPZIONI = {'argomenti': 1,    # fatti e atteggiamento sull'argomento, accanto alla domanda
           'fuoco': 1,        # quello che sa della cosa nominata, accanto alla domanda
           'attacchi': 1,     # suggerire ogni volta un inizio diverso
           'subito': 1,       # le domande di storia rispondono con la battuta registrata, senza modello
           'controllo': 1,    # frasi che possono essere un malessere vero: si chiede al modello, fuori scena
           'lima': 1}         # togliere formule, eco e "operatore" di troppo
# comandi del gioco che per il cervello sono conversazione, non ordini: ci pensa il modello
CONVERSAZIONE = {'look around', 'rio', 'hello', 'hi', 'hey rio', 'hey you', "i'm sorry", 'thank you', 'listen', "how's life", "what are you doin'", 'what are you thinking about', "what's your sign?", 'i love you', 'i hate you',
                 'fudge you', 'sleep with me', 'bark like a dog', 'this game sucks', 'i watch she spies', 'you are on she spies', 'kill yourself', 'suicide', 'hurry up', 'slow down',
                 'paper', 'white paper', 'blue paper', 'green book', 'hole', 'display', 'open it', 'take it', 'read', 'check', 'look at', 'search', 'go to', 'walk', 'run', 'dash', 'move', 'use', 'take', 'shoot', 'fire at', 'open', 'hide in', 'look in', 'buy', "let's walk", 'go to the', 'where the can comes out'}
RISERVA = {'domanda': [8665, 8538], 'parere': [4331, 4330], 'ordine': [7009, 8206], 'conferma': [7009], 'racconta': [4340, 4306], 'cortesia': [4371, 4305], 'provoca': [4339, 20590], 'aspetta': [977, 4371], 'non_chiaro': [4304, 7107], 'malessere': [4340], 'segreto': [8567, 8538], 'privato': [8538, 8665], 'soluzione': [4332, 4330]}
NOMINA_USCITA = re.compile(r"\b(?:esc[aio]|uscir\w*|corridoio|fuori|porta|via (?:di|da) qui)\b|(?<!non )\busciamo\b")
SBLOCCATO = re.compile(r"\bho (?:\w+ ){0,2}sbloccat\w*|\bl' ho (?:\w+ )?(?:sbloccat|apert)\w*|\bsbloccat\w* (?:io|adesso|ora)\b|\b(?:e|diventat[ao]) (?:\w+ )?verde\b|\bvedi (?:la|una) (?:luce|lucina) verde\b")
CHIEDE_USCITA = re.compile(r"\b(?:esco|usciamo|uscire|(?:vado|andiamo|vada) (?:fuori|in corridoio|nel corridoio))\b[^.!?]*\?")
RACCONTA = re.compile(r"\b(?:parlami|raccontami|racconta|raccont\w+|descriv\w+|cosa vedi|cosa c' e (?:in|nella) (?:questa )?stanza|guardati (?:in|at)torno|guarda in giro|cosa e successo|che e successo|spiegami|chi sei|com' e (?:la|questa) stanza|dimmi (?:tutto|di te)|riassum\w+)\b")
ATTACCHI = ['Entra subito con la risposta, senza preamboli.', 'Puoi cominciare con un verso dei tuoi ("Uhm.", "Beh,", "Mah.", "Senti,").', 'Prima il fatto, poi quello che ne pensi tu.', 'Stavolta ti basta una frase sola.', '', '']
# come accompagna un ordine: la battuta vera la dice il gioco, quindi spesso e' meglio tacere
MENTRE = ['Stavolta non dire niente: lascia "dico" vuoto.', 'In "dico" due o tre parole al massimo.', 'In "dico" un brontolio o un sì detto a modo tuo.', 'In "dico" una battuta di cinque parole su quella cosa, non sul pericolo.']
# quando la frase non tocca nessun argomento conosciuto
MODI_COMUNI = ['ti incuriosisce', 'ti scappa mezzo sorriso', 'lo prendi in giro con affetto', 'ci stai, come fra persone che si conoscono da un po\'', 'un attimo più seria del solito', '', '', '']


CONTROLLI_APERTI = 'aperti' in inspect.signature(Controlli.__init__).parameters   # i controlli che cambiano con la storia (squadra Controlli) vogliono anche i fatti aperti
LIEVI = {'rimprovero', 'parola', 'copia', 'tono', 'ripete', 'brusca', 'genere'}   # difetti di stile, non di verita'
SOLO_ATTACCO = re.compile(r"(?:(?:senti|guarda|ascolta|aspetta|scusa|allora|ecco|beh|mah|boh|ah|oh|eh|uh|uffa|dai|ma|e|che|cosa|come|operatore) ?)+")   # da sole non sono una risposta


# "Mai vicino al letto", "Hai vicino alle celle", "Fare al bagno", "Vaia sinistra": il riconoscitore perde la "v" di "vai". Detti cosi' in italiano non vogliono dire niente
VAI_STORTO = re.compile(r"^(\s*(?:(?:rio|ro|ok|allora|e|dai|no),?\s+)?)(?:vaia\s+(?=(destra|sinistra)\b)|(?:mai|ai|aì|bai|guai|fai|fare|hai|vaia)\s+(?=(?:vicino|verso|accanto|davanti) (?:al|allo|alla|ai|agli|alle|all['’])\W?\w)|(?:mai|ai|aì|bai|fai|fare|vaia)\s+(?=(?:al|allo|alla|ai|agli|alle|all['’])\W?(?!caso|volo|contrario|massimo|meno|mondo)\w))", re.I)


class Scheda:
    """Le istruzioni: la parte fissa e' in scheda/ (quella di T04 serve per tutta la storia), il resto lo aggiunge strati.py secondo che cosa e' gia' successo. Controllate fatto per fatto."""

    def __init__(self, tappa, stato=None):
        self.tappa, self.scena, self.voci, self.stato = tappa, S.SCENA, leggi_voci(), stato   # stato = che cosa della storia e' aperto (strati.py); None = la scheda della tappa e basta
        leggi = lambda n: open(os.path.join(QUI, 'scheda', n), encoding='utf-8').read()
        righe = lambda n: [r.split('\t') for r in leggi(n).splitlines() if r.strip() and not r.startswith('#')]
        base = tappa if os.path.exists(os.path.join(QUI, 'scheda', 'rio_%s.txt' % tappa)) else 'T04'
        self.aperti = passa('strati', 'fatti', None, tappa, stato)   # i fatti che sa gia' in questa partita; None = non si sa, si va a tappe
        t, a = leggi('rio_%s.txt' % base), leggi('argomenti_%s.txt' % base)
        t, a = passa('strati', 'testi', (t, a), tappa, stato)
        self._controlla_fatti(t + a)
        t, a = (re.sub(r' ?\[#[^\]]+\]', '', x) for x in (t, a))
        self.battute = {int(r[0]): (self.voci[int(r[0])], r[1], re.compile(r[2]), re.compile(r[3]) if len(r) > 3 and r[3] else None) for r in righe('battute_%s.tsv' % base)}
        self.battute = passa('strati', 'voci', self.battute, tappa, stato)
        self.orecchio = [(re.compile(r[0]), r[1], r[2]) for r in passa('strati', 'orecchio', righe('orecchio_%s.tsv' % base), tappa, stato)]
        self.riserva = passa('strati', 'riserva', RISERVA, tappa, stato)
        self.vesti = passa('strati', 'vesti', None, tappa, stato)   # che cosa ha addosso quando non e' piu' la divisa
        self.argomenti = []
        for pezzo in re.split(r'^\[', a, flags=re.M)[1:]:
            nome, _, corpo = pezzo.partition(']')
            d = {'nome': nome}
            for r in corpo.splitlines():
                k, _, v = r.partition(':')
                if k in ('se', 'sai', 'modi', 'subito', 'voce', 'strato') and v.strip():
                    d[k] = v.strip()
            d['speciale'] = d['se'][1:] if d['se'].startswith('@') else None
            d['se'] = None if d['speciale'] else re.compile(d['se'])
            d['modi'] = [x.strip() for x in d.get('modi', '').split(' | ') if x.strip()]
            d['subito'], d['voce'] = re.compile(d['subito']) if 'subito' in d else None, int(d.get('voce', 0))
            self.argomenti.append(d)
        self.noto = ' '.join(a.get('sai', '') for a in self.argomenti)
        esempi = passa('strati', 'esempi', leggi('esempi_%s.txt' % base), tappa, stato).strip()
        self.esempi = [r.split(':', 1)[1].strip() for r in esempi.splitlines() if r.startswith('Rio')]
        t = re.sub(r'(?m)^# LA STANZA \([^:\n]*:', '# LA STANZA (%s:' % S.TITOLO_STANZA, t)
        self.testo = t.replace('{ORDINI}', '; '.join(e for e in S.AZIONI if e not in S.VISIBILE_SE and e not in S.SOLO_DECISIONE)).replace('{ESEMPI}', esempi).replace('{STANZA}', passa('percezione', 'stanza', Stanza.descrizione())).strip()
        passa('percezione', 'scheda', self)

    def _controlla_fatti(self, t):
        fatti = {}
        mondo = os.path.join(QUI, 'scheda', 'fatti_mondo.jsonl')
        with open(mondo if os.path.exists(mondo) else os.path.join(INT, 'conoscenza', 'fatti.jsonl'), encoding='utf-8') as fh:
            for r in fh:
                d = json.loads(r); fatti[d['id']] = d
        for i in re.findall(r'#([A-Z]{3}-\d+)', t):
            d = fatti[i]
            if i in (self.aperti or ()):
                continue   # successo in questa partita
            if d['tappa_minima'] > self.tappa or 'rio' not in d['chi_lo_sa'] or (d['segreto'] and 'operatore' not in d['chi_lo_sa']):
                raise RuntimeError('Nella scheda c\'è un fatto che a questa tappa non si può dire: ' + i)
        with open(os.path.join(QUI, 'scheda', 'fatti_di_rio.jsonl'), encoding='utf-8') as fh:
            suoi = {d['id']: d for d in map(json.loads, fh) if 'id' in d}
        for i in re.findall(r'#(R\d{3})', t):
            if i not in (self.aperti or ()) and suoi[i]['classe'] in ('FUTURO', 'APERTO') and tappa_n(suoi[i]['da']) > tappa_n(self.tappa):
                raise RuntimeError('Nella scheda c\'è una cosa che Rio a questa tappa non sa o non dice ancora: ' + i)


class Memoria:
    NOTE = {'naomi', 'trova', 'opera', 'monit', 'chius', 'andar', 'prome', 'patto', 'salva', 'rio', 'prend', 'deve', 'devo', 'ragaz', 'lui', 'suo', 'sua', 'aiuta', 'cerca', 'room', 'insie', 'quest', 'chiam', 'vuole', 'poi', 'prima', 'torna', 'stanz', 'nella', 'avuto', 'aveva', 'nome'}
    TENERE, OLTRE = 8, 14   # scambi lasciati parola per parola; oltre questo numero i piu' vecchi si riassumono

    def __init__(self):
        self.scambi, self.riassunto, self.nome = [], '', None
        self.di_lui, self.di_te, self.fatte = [], [], []   # elenchi che crescono e basta: cose sapute di lui, cose dette da Rio di se', ordini eseguiti

    def aggiungi(self, op, rio, gioco=(), tipo=None):
        self.scambi.append({'op': op, 'rio': rio, 'gioco': list(gioco), 'tipo': tipo})
        self.fatte += [g[0] for g in gioco if g[0] in S.AZIONI and g[0] not in self.fatte[-1:]]
        m = re.search(r"(?:mi chiamo|mio nome è|chiamarmi) ([A-Za-zÀ-ù]{3,})", op)
        self.nome = m.group(1) if m else self.nome

    @staticmethod
    def radici(x):
        return {w[:5] for w in norma(x).split() if len(w) > 3}

    def ricorda(self, x, elenco=None, fonte=None):
        """Aggiunge un ricordo se dice qualcosa di nuovo. fonte = le parole vere da cui viene: se il modello ci ha messo del suo, il ricordo non entra."""
        elenco, x = self.di_lui if elenco is None else elenco, x.strip(' .')
        p = self.radici(x) - self.NOTE
        if not p or p <= set().union(*(self.radici(y) for y in elenco), set()) or fonte is not None and len(p & self.radici(fonte)) * 2 < len(p):
            return False
        elenco.append(x)
        return True

    def dette(self, n=14):
        return [s['rio'] for s in self.scambi[-n:] if s['rio']]

    def frasi_sue(self):
        return [s['op'] for s in self.scambi]

    @staticmethod
    def testo(scambi):
        r = []
        for s in scambi:
            if s['op']:   # GIOCO: vuoto = Rio ha parlato di sua iniziativa
                r.append('Operatore: ' + s['op'])
            if s['rio']:
                r.append('Rio: ' + s['rio'])
            for g in s['gioco']:
                r.append('(Rio lo fa: %s.%s)' % (g[0], ' Dice: "%s"' % g[1] if g[1] else ''))
        return '\n'.join(r)


class Cervello:
    CHIAMA_PER_NOME = False   # piu' avanti nella storia una sua battuta registrata dice che non sa come si chiama l'operatore

    def __init__(self, porta, stato=None, modello='gemma31', temperatura=None, seme=None, scheda=None, opzioni=None):
        self.porta, self.modello, self.seme = porta, modello, seme
        self.campionamento = dict(M.CAMPIONAMENTO.get(modello, M.CAMPIONAMENTO['gemma31']))
        if temperatura is not None:
            self.campionamento['temperature'] = temperatura
        self.opz = dict(OPZIONI, **(opzioni or {}))
        self.scheda = scheda or Scheda(S.TAPPA)
        self.controlli = self._controlli()
        self.stanza, self.memoria, self.usate, self.ultima_registrata = Stanza(stato), Memoria(), set(), False
        self.lucchetto, self.n, self.caso = threading.Lock(), 0, random.Random(seme)
        self.in_sospeso, self.chiesta_uscita, self.delicato, self.grave, self.ultimo_attacco, self.modi_usati, self.ultimi_argomenti = None, False, 0, '', None, [], []
        self.moduli, self.guai, self.richiesta = {}, [], {}   # moduli = quello che ogni modulo facoltativo vuole ricordare, sotto il suo nome: va con la memoria e con i salvataggi. richiesta = l'ultima fotografia del gioco

    def _controlli(self):
        s = self.scheda
        return Controlli(s.tappa, s.testo + ' ' + s.noto, s.esempi, **({'aperti': s.aperti} if CONTROLLI_APERTI else {}))

    def tardi(self):
        return False   # GIOCO: lo decide rio_gioco.py

    # ---------------------------------------------------------------- moduli facoltativi (LEGGIMI.md, "I punti d'aggancio")
    def _aggancio(self, modulo, punto, valore, *x):
        """Il valore come lo cambia quel modulo, o com'era. Un modulo che si rompe non fa perdere la frase: vale il valore di prima e l'errore finisce nel registro."""
        f = gancio(modulo, punto)
        if f:
            try:
                y = f(self, list(valore) if isinstance(valore, list) else valore, *x)
                return valore if y is None else y
            except (M.Annullata, M.Guasto):
                raise
            except Exception:
                self.guai.append('%s.%s: %s' % (modulo, punto, traceback.format_exc()))
        return valore

    def _agganci(self, punto, valore, *x):
        """Lo stesso, con tutti i moduli in fila"""
        for modulo in MODULI:
            valore = self._aggancio(modulo, punto, valore, *x)
        return valore

    # ---------------------------------------------------------------- modello
    def _richiesta(self, utente, opz):
        """Una domanda nel posto di Rio che parla: (messaggi, opzioni). Quelle fuori scena passano gia' i messaggi interi e il loro posto (domanda_ordini.py)."""
        o = dict(self.campionamento, **M.posto(0))
        if self.seme is not None:
            o['seed'] = self.seme + self.n
        o.update(opz)
        return utente if isinstance(utente, list) else [{'role': 'system', 'content': self.scheda.testo}, {'role': 'user', 'content': utente}], o

    def _chiedi(self, utente, schema, **opz):
        messaggi, o = self._richiesta(utente, opz)
        return M.chiedi(self.porta, messaggi, schema, **o)

    def scalda(self):
        """Fa leggere le istruzioni fisse e la stanza al modello, cosi' la prima domanda non aspetta."""
        return M.chiedi(self.porta, [{'role': 'system', 'content': self.scheda.testo}, {'role': 'user', 'content': self._testa()}], None, max_tokens=1, temperature=0, **M.posto(0))

    def prepara(self):
        """Da chiamare DOPO aver mostrato la risposta, mentre il giocatore legge: il modello rilegge la situazione nuova, cosi' alla prossima frase deve leggere solo quella. Ritorna i millisecondi."""
        with self.lucchetto:
            return self.scalda()['totale']

    def _schema(self, ordini, registrate, quanti):
        """I campi nell'ordine in cui il modello li scrive: prima capisce, poi decide, poi parla."""
        p = {'atto': {'type': 'string', 'enum': ATTI if ordini else [a for a in ATTI if a not in ('ordine', 'conferma')]}}
        if ordini:
            p['ordini'] = {'type': 'array', 'items': {'type': 'string', 'enum': ordini}, 'maxItems': quanti}
        p['sai'] = {'type': 'string', 'enum': SAI}
        if registrate:
            p['battuta'] = {'type': 'integer', 'enum': [0] + registrate}
        p.update({'dico': {'type': 'string'},
                  'umore': {'type': 'string', 'enum': list(UMORI)}, 'gesto': {'type': 'string', 'enum': list(GESTI)}, 'ricorda': {'type': 'string'}})
        return {'type': 'object', 'properties': p, 'required': list(p), 'additionalProperties': False}

    # ---------------------------------------------------------------- capire la frase
    def _orecchio(self, frase):
        """Rimette a posto i nomi che il riconoscitore storpia. Ritorna (frase aggiustata, note per il modello)."""
        t, note = VAI_STORTO.sub(lambda m: m.group(1) + 'Vai ' + ('a ' if m.group(2) else ''), frase) if '?' not in frase and len(frase.split()) <= 7 else frase, []
        for reg, vero, quanto in self.scheda.orecchio:
            m = reg.search(norma(t))
            if not m:
                continue
            sentito = m.group(0).strip()
            if quanto == 'forse':
                note.append('La radio gracchia: "%s" potrebbe essere "%s". Scegli il senso che torna.' % (sentito, vero))
                continue
            # la parola storpiata nel testo originale: si cerca l'ultima parola (o il gruppo) che normalizzata e' uguale
            parole = re.findall(r"\S+", t)
            for lung in range(1 if vero == 'Rio' else min(4, len(parole)), 0, -1):
                fatto = False
                for i in range(len(parole) - lung + 1):
                    pezzo = ' '.join(parole[i:i + lung])
                    if norma(pezzo) == sentito or (vero == 'Rio' and lung == 1 and norma(pezzo) == sentito.split()[-1]):
                        coda = re.search(r'[.,!?;:]*$', pezzo).group(0)
                        parole[i:i + lung] = [vero + coda]
                        t, fatto = ' '.join(parole), True
                        break
                if fatto:
                    break
        return t, note

    def _contesti(self):
        """Le cose della stanza nominate negli ultimi scambi, uno per uno dal piu' recente (prima quelle fatte nel gioco, poi quelle dette)."""
        r = []
        for s in reversed(self.memoria.scambi[-4:]):
            fatte = [S.ORDINE_DI[g[0]][0] for g in s['gioco'] if g[0] in S.ORDINE_DI and S.ORDINE_DI[g[0]][0]]
            fini = [c for c in fatte if c not in S.POSTO_ORDINE]
            dette = [c['id'] for c in Stanza.cose_in(s['op'] + ' . ' + s['rio'])]
            x = list(dict.fromkeys(fini or dette or fatte))
            if x:
                r.append(x)
        return r

    def _proposta(self):
        """Rio ha appena proposto di fare qualcosa? Allora un "si'" vale come ordine."""
        u = (self.memoria.dette(1) or [''])[-1] if self.memoria.scambi and self.memoria.scambi[-1]['rio'] else ''
        n = norma(u)
        offre = re.search(r"\b(?:se vuoi|posso|potrei|vado|andiamo|vuoi che|ci (?:guardo|vado|do)|lo (?:apro|leggo|prendo|guardo)|la (?:apro|leggo|prendo|guardo)|controllo|do un' occhiata|dimmelo|basta che|usciamo|provo|devo (?:guardare|leggere|andare|aprire))\b", n)
        return u if offre and ('?' in u or re.search(r"\b(?:se vuoi|dimmelo|basta che|posso|potrei)\b", n)) else ''

    def _argomenti(self, n, k, cose):
        speciali = {'giu': bool(GIU.search(n)) and not RIDE.search(n) and k not in ('ordine', 'conferma') and not re.search(r"\b(?:ricord\w*|hai)\b", n), 'ferito': bool(FERITO.search(n)) and not RIDE.search(n) and not re.search(r"\b(?:sei|ti sei|ti fa)\b", n),
                    'rumore': k == 'libera' and len(n.split()) <= 4 and not cose and (any(not self.controlli._esiste(w) for w in n.split() if len(w) > 1) or all(len(w) <= 3 for w in n.split()))}
        trovati = []
        for a in self.scheda.argomenti:
            if a['speciale'] and a['speciale'] != 'rumore' and speciali[a['speciale']]:
                trovati.insert(0, a)
            elif a['se'] and a['se'].search(n):
                trovati.append(a)
        if any(a.get('strato') for a in trovati):   # "chi e' Powers?": adesso lo conosce, non e' piu' "mai sentito"
            trovati = [a for a in trovati if a['nome'] != 'riservati']
        nomi = {a['nome'] for a in trovati}
        if 'lui_famiglia' in nomi:   # "mi manca la nonna" non e' la paura di stare chiusi
            trovati = [a for a in trovati if a['nome'] != 'lui_giu']
        if 'indovina' in nomi:
            trovati.sort(key=lambda a: a['nome'] != 'indovina')
        for sotto, sopra in (('divagazione', None), ('hotel', None), ('parere', None), ('cosa_facciamo', None), ('gusti', None), ('ride', None)):   # i piu' generici in fondo
            trovati.sort(key=lambda a: a['nome'] == sotto)
        if not trovati and speciali['rumore'] and not RE_SI.match(n) and not re.search(r"\b(?:io|ho|sono|sto|mi|ti|faccio|lavoro|voglio|vorrei|amo|odio|non|hai|sei|c' era|c' e|no|boh|mah|bah|eh|gia|bene|ah|peccato|forte|davvero|capito|vabbe|uffa|dai|grande|wow|assurdo|rio|bello|brutto|che)\b", n):
            trovati = [a for a in self.scheda.argomenti if a['speciale'] == 'rumore']
        if not trovati and not cose and self.memoria.scambi and k in ('domanda', 'libera') and 1 < len(n.split()) <= 9:   # "e se le e' successo qualcosa?": continua l'argomento di prima
            trovati = [dict(a, modi=[], nome=a['nome'] + ' (di prima)') for a in self.scheda.argomenti if a['nome'] in self.ultimi_argomenti[:1]]
        self.ultimi_argomenti = [a['nome'].replace(' (di prima)', '') for a in trovati if a['nome'] not in ('saluto', 'grazie', 'scuse', 'rumore', 'complimento', 'insulto')]
        return trovati[:3]

    def _registrate(self, n, k, argomenti):
        """Le battute con la voce vera che possono c'entrare con questa frase, mai due volte, mai due di seguito, mai se le ha gia' dette a parole sue."""
        nomi = {a['nome'] for a in argomenti}
        if self.ultima_registrata or self.delicato or nomi & {'lui_giu', 'lui_ferito'}:
            return []
        offeso = any(s['tipo'] == 'provoca' for s in self.memoria.scambi[-4:])   # "Perche' ti scusi?" dopo un insulto suona sorda
        dette = ' '.join(norma(x) for x in self.memoria.dette(40))
        r = []
        for m, (testo, _, se, mai) in self.scheda.battute.items():
            va = '@vago' in se.pattern and k == 'vago' or '@rumore' in se.pattern and 'rumore' in nomi or '@' not in se.pattern and se.search(n) and not (mai and mai.search(n))
            if va and m not in self.usate and not (m == 4316 and offeso) and not (m == 4372 and self.stanza.vita < 600) and norma(testo)[:40] not in dette:
                r.append(m)
        return r[:5]

    # ---------------------------------------------------------------- il messaggio che cambia
    def _testa(self):
        """La parte del messaggio che non dipende dalla frase: si puo' far leggere al modello in anticipo.
           Davanti quello che cambia di meno (le stanze di prima, i ricordi, gli scambi), in fondo ADESSO: cosi' quando Rio si sposta il modello rilegge quelle righe e non tutto."""
        r, m, passato = [], self.memoria, self.passato()
        qui = [x for x in passato if x.startswith('In questa stanza, in ordine')]   # cresce a ogni ordine: sta con ADESSO
        if len(passato) > len(qui):
            r.append('\n# QUELLO CHE È GIÀ SUCCESSO NEL GIOCO (l\'hai vissuto tu: te lo ricordi)')
            r += ['- ' + x for x in passato if x not in qui]
        if m.riassunto or m.di_lui or m.di_te:
            r.append('\n# QUELLO CHE RICORDI')
            if m.riassunto:
                r.append('Prima vi siete detti: ' + m.riassunto)
            r += ['- ' + x for x in m.di_lui] + ['- di te gli hai detto: ' + x for x in m.di_te]
        r.append('\n# GLI ULTIMI SCAMBI')
        r.append(m.testo(m.scambi) if m.scambi else '(Niente ancora: vi siete appena messi d\'accordo e tu gli hai chiesto: "Che cosa devo fare?")' if self.scheda.tappa <= 'T04' and not self.scheda.stato else '(Niente da un po\': ma vi conoscete già, e quello che avete passato insieme te lo ricordi.)')
        r += ['\n# ADESSO', self.stanza.vista(), self.corpo()] + scena.presenti(self.stanza.flag, self.scheda.tappa)
        nuove = [e for e in S.VISIBILE_SE if e not in S.SOLO_DECISIONE and scena.visibile(e, self.stanza.flag)] + [e for e, x in S.SOLO_DECISIONE.items() if scena.visibile(e, self.stanza.flag) and all((f in self.stanza.flag) == bool(v) for f, v in x.items())]
        if nuove:   # voci che nelle istruzioni fisse non ci sono, perche' prima avrebbero rivelato qualcosa
            r.append('Altri ordini dell\'elenco, adesso: ' + '; '.join(nuove) + '.')
        r += ['Novità: ' + e for e in self.stanza.eventi[-3:]] + qui
        if m.fatte and not passato:
            r.append('Che cosa ti ha chiesto di fare finora, in ordine: ' + '; '.join(m.fatte[-25:]) + '.')
        return '\n'.join(r).lstrip('\n')

    def corpo(self):
        """Come sta e che cosa ha addosso"""
        return self.stanza.corpo()

    def passato(self):
        """Che cosa e' successo nel gioco, sempre davanti agli occhi. Lo sa chi ha il diario (rio_gioco.py)."""
        return []

    def ricordi(self, frase, fuoco):
        """Ricordi in piu', solo se la frase ne parla"""
        return []

    def _situazione(self, frase, note, fuoco=(), argomenti=(), modo='', registrate=()):
        fuoco = self._aggancio('percezione', 'fuoco', fuoco)
        r, ricordi = [self._testa()], self.ricordi(frase, fuoco)
        if fuoco or argomenti or ricordi:
            r.append('\n# SU QUELLO DI CUI PARLA, TU SAI')
            qui = self.stanza.luogo
            r += ['- %s: %s' % (c['nome'], self.stanza.scheda_cosa(c, c['area'] == qui)) for c in fuoco]
            r += ['- ' + a['sai'] for a in argomenti if a.get('sai')]
            r += ['- ' + x for x in ricordi]
        if registrate:
            r.append('\n# BATTUTE REGISTRATE DISPONIBILI')
            r += ['%d (%s): %s' % (x, self.scheda.battute[x][1], self.scheda.battute[x][0]) for x in registrate]
        r.append('\n# ORA L\'OPERATORE TI DICE')
        r.append('"%s"' % frase.strip().replace('"', "'"))
        if modo:
            note = note + ['Come la prendi stavolta: ' + modo + '.']
        if note:
            r.append('(' + ' '.join(note) + ')')
        return '\n'.join(r)

    def _note(self, frase, k, argomenti, uscita=False):
        n, d, nf = [], self.memoria.dette(), norma(frase)
        n += {'domanda': ['Vuole sapere qualcosa: rispondi, e resta dove sei.'], 'parere': ['Chiede il tuo parere: resta dove sei.'],
              'aspetta': ['Ti dice di aspettare, o di non fare una cosa. Tu non ti muovi: diglielo in due o tre parole, parlando di te.'],
              'vago': ['Non si capisce quale cosa intende, e tu non tiri a indovinare: non fare niente e chiedigli quale, in poche parole.'],
              'conferma': ['Dice di sì a quello che gli hai appena proposto: mettilo in "ordini".'],
              'ordine': ['Vuole che tu faccia qualcosa: se è nell\'elenco mettilo in "ordini", con il verbo che ha usato lui. Se non dice che cosa, intende quello di cui parlavate un attimo fa.'],
              'libera': []}[k]
        if self.in_sospeso and k in ('ordine', 'libera'):
            n.append('Forse sta completando quello che ti aveva detto prima: "%s".' % self.in_sospeso)
        if self.memoria.scambi and len(nf.split()) <= 4 and k in ('domanda', 'libera'):
            n.append('Frase corta: leggila insieme a quello che vi siete appena detti.' + (' Se continua l\'ordine di prima ("e adesso l\'altra"), è un ordine: mettilo in "ordini".' if k == 'libera' and self.memoria.scambi[-1]['gioco'] and 'rumore' not in [a['nome'] for a in argomenti] else ''))
        if RACCONTA.search(nf):
            n.append('Qui puoi raccontare: due o tre frasi.')
        volte = gia_chiesta(frase, self.memoria.frasi_sue())
        if volte == 1:   # una persona, alla seconda volta, ridice la cosa: magari la radio gracchiava
            n.append('Questa te l\'ha già detta poco fa, magari non ti ha sentita: ridì la cosa più corta, o da un altro lato, con parole nuove e senza fargli notare che si ripete.')
        elif volte:
            n.append('È almeno la terza volta che te lo dice: puoi fargli notare che te ne sei accorta, con garbo, mezza battuta e nessun rimprovero. Poi rispondi lo stesso, in poche parole nuove.')
        if self.delicato:
            n.append('Ti sta dicendo, o ti ha appena detto, una cosa che gli pesa davvero. Niente battute, niente ironia, niente fretta: ascoltalo, digli che ti dispiace o che ci sei, e se viene chiedigli una cosa sola.' + (' Un attimo fa ha detto: "%s".' % self.grave if self.grave and self.grave != frase else ''))
        elif self.opz['attacchi'] and k in ('ordine', 'conferma'):
            n.append(self.caso.choice(MENTRE))
        elif self.opz['attacchi'] and k in ('domanda', 'parere', 'libera'):
            scelte = [a for a in ATTACCHI if a != self.ultimo_attacco and not ('frase sola' in a and (RACCONTA.search(nf) or any(x['nome'].startswith('lui_') for x in argomenti)))]
            self.ultimo_attacco = self.caso.choice(scelte)
            if self.ultimo_attacco:
                n.append(self.ultimo_attacco)
        if uscita:
            n.append('Non è un ordine di uscire: resta dove sei, rispondigli, e finisci chiedendo conferma: "Allora, esco?".')
        inizi = [' '.join(x.split()[:2]).strip('.,!?').lower() for x in d[-3:]]
        if inizi:
            n.append('Non cominciare con: ' + ', '.join('"%s"' % x for x in dict.fromkeys(inizi)) + '.')
        tic = self._tormentoni(d)
        if tic:
            n.append('Parole che hai già usato, stavolta evitale: ' + ', '.join(tic) + '.')
        if len(d) >= 1 and d[-1].endswith('?') and k != 'vago':
            n.append('Stavolta non finire con una domanda.')
        return n

    FISSI = {'brivid': 'brividi', 'sbran': 'sbranare', 'mangiat': 'mangiata', 'mangiar': 'mangiare', 'divorat': 'divorare', 'un sacco di': 'un sacco di', 'schifo': 'schifo', 'metallo': 'metallo', 'silenzio': 'silenzio', 'grigi': 'grigio', 'gracchia': 'gracchia', 'incubo': 'incubo', 'mostri': 'mostri', 'spero': 'spero', 'speriamo': 'speriamo', 'un soldo': 'soldi', 'plastica': 'plastica', 'vassoi': 'vassoi', 'scarp': 'scarpe', 'lucina': 'lucina', 'pulsant': 'i pulsanti', 'cervello': 'il cervello della squadra', 'hai le mappe': 'le mappe', 'parolacc': 'le parolacce', 'parole pesano': 'le parole pesano', 'testardaggine': 'la testardaggine'}

    def _tormentoni(self, dette):
        """I modelli si affezionano alle parole: quelle gia' dette da poco gliele si dice di lasciar perdere."""
        testo = [norma(x) for x in dette[-8:]]
        return [v for k, v in self.FISSI.items() if any(k in x for x in testo)][:7]

    # ---------------------------------------------------------------- la strada veloce
    def _cerca_comando(self, frase, luogo):
        ordine, voto = self.stanza.comandi.cerca(frase, self._voc(luogo))
        if ordine and ordine.lower().split(' + ')[-1] not in ('around there', 'anywhere', 'somewhere') and ordine.lower() not in CONVERSAZIONE:
            posto = S.POSTI.get(ordine.lower().split(' + ')[-1])
            if posto in S.VOCABOLARI and posto != luogo:
                # "leggi la rivista" detto da lontano: il gioco si limita ad andare al tavolo; qui poi la legge anche
                o, voto = self.stanza.comandi.cerca(frase, S.VOCABOLARI[posto])
                x = next((x for p, x in S.AZIONI.values() if p == posto and Stanza._forma(x) == Stanza._forma(o)), None) if voto == 1.0 else None   # "guarda la rivista" in lista e' "Look at", nell'elenco "Check": la stessa cosa
                if x:
                    return [ordine, x]
            return [ordine]
        if ordine:
            return None
        # stessa frase, ma valida solo davanti a un altro mobile: prima ci va
        for altro, v in S.VOCABOLARI.items():
            if altro == luogo or altro not in S.POSTO_ORDINE:   # senza un ordine per andarci non ci si arriva
                continue
            o, voto = self.stanza.comandi.cerca(frase, v)
            if o and voto == 1.0:
                for e, (posto, x) in S.AZIONI.items():
                    if posto == altro and Stanza._forma(x) == Stanza._forma(o):
                        return [S.POSTO_ORDINE[altro], x]
        return None

    def _veloce(self, frase):
        """Un comando che il gioco conosce gia' (anche due o tre in fila) parte subito. None = ci pensa il modello."""
        if re.search(r'\b(?:tutt[iae]|ognuno|ciascuno)\b', norma(frase)):
            return None
        esce = uscita_chiara(frase)
        fuori = lambda o: any(S.POSTI.get(self.stanza.parti(x)[1]) in S.ESCONO for x in o or []) and not esce
        intero = self._cerca_comando(frase, self.stanza.luogo)
        if fuori(intero):
            return None
        if intero:
            return intero if self._validi(intero) else None
        pp = [p for p in re.split(r'\s*(?:,\s*(?:e\s+)?(?:poi\s+)?|\.\s+|\s+e\s+poi\s+|\s+poi\s+|\s+e\s+)', frase.strip(' .!')) if p]
        if not 2 <= len(pp) <= 3:
            return None
        coda, prova = [], self._copia()
        for p in pp:
            if domanda_pura(p) or vede_da_se(p):
                return None
            o = self._cerca_comando(p, prova.luogo)
            if not o or fuori(o):
                return None
            for x in o:
                if not prova.valido(x):
                    return None
                prova.esegui(x)
            coda += o
        return coda if len(coda) <= 5 else None

    def _copia(self):
        c = Stanza()
        c.luogo, c.flag, c.finita, c.capsule, c.lato = self.stanza.luogo, set(self.stanza.flag), self.stanza.finita, self.stanza.capsule, self.stanza.lato
        return c

    def _voc(self, luogo):
        """Il vocabolario di quel posto; di quello dove sta adesso, proprio quello che ha mandato il gioco"""
        return self.stanza.vocabolario if luogo == self.stanza.luogo else S.VOCABOLARI.get(luogo, S.LIBERO)

    def _validi(self, ordini):
        c = self._copia()
        for o in ordini:
            if not c.valido(o):
                return False
            c.esegui(o)
        return True

    def _esegui(self, ordini):
        fatti = []
        for o in ordini:
            x = self.stanza.esegui(o)
            if not x['valido']:
                break
            fatti.append(x)
            if self.stanza.finita:
                break
        if fatti:
            self.stanza.eventi = []
        return fatti

    # ---------------------------------------------------------------- una frase del giocatore
    def rispondi(self, frase):
        with self.lucchetto:
            t0 = time.perf_counter()
            self.n += 1
            r = self._rispondi(' '.join(frase.split()))
            r['tempi_ms']['tutto'] = round((time.perf_counter() - t0) * 1000)
            r['luogo'] = self.stanza.luogo
            return r

    def _vuoto(self, frase, via):
        return {'frase': frase, 'via': via, 'tipo': None, 'classe': None, 'sai': None, 'dice': '', 'battuta': None, 'umore': 'neutra', 'umore_base': 0, 'gesto': 'nessuno', 'gesto_n': 0, 'ordini': [], 'ordini_it': [], 'gioco': [], 'ricorda': '', 'problemi': [], 'tentativi': 0, 'tempi_ms': {}, 'token': {}}

    def _aiuto(self, frase):
        """Malessere vero: risponde il programma, non Rio."""
        r = self._vuoto(frase, 'programma')
        r['dice'], self.delicato, self.grave = MESSAGGIO_ALLARME, 4, frase   # le tre battute dopo restano senza ironia
        return r

    def _comando(self, frase, ordini, k):
        """Il gioco sa gia' che cosa rispondere: parte subito, senza modello."""
        r = self._vuoto(frase, 'comando')
        r['tipo'], r['classe'], r['gioco'] = 'ordine', k, self._esegui(ordini)
        r['ordini'] = [x['ordine'] for x in r['gioco']]
        r['ordini_it'] = [self.stanza.etichetta_di(o) for o in r['ordini']]
        self.memoria.aggiungi(frase, '', [(self.stanza.etichetta_di(x['ordine']), ' '.join(b['testo'] for b in x['battute'])) for x in r['gioco']])
        self.ultima_registrata, self.in_sospeso = False, None
        return r

    def _rispondi(self, frase):
        if allarme(frase):
            return self._aiuto(frase)
        prima, self.delicato, self.riga = 0, max(0, self.delicato - 1), False
        if self.opz['controllo'] and sospetta(frase, classe(frase, False)):
            livello, prima = self._controllo(frase)
            if livello == 2:
                r = self._aiuto(frase)
                r['classe'], r['tempi_ms'] = 'malessere (controllo)', {'controllo': prima}
                return r
        r = self._risposta(frase, bool(prima))
        if self.riga and r['via'] != 'programma':
            r['nota'] = NOTA_GENTILE
        if prima:
            r['tempi_ms']['controllo'] = prima
            for t in ('detta', 'parola', 'primo'):
                if r['tempi_ms'].get(t):
                    r['tempi_ms'][t] += prima
        return r

    GRAMMATICA = 'root ::= "{\\"gioco\\": \\"" ("si" | "forse" | "no") "\\", \\"rischio\\": \\"" ("basso" | "medio" | "alto") "\\"}"'

    def _controllo(self, frase):
        """Seconda rete per il malessere vero. Ritorna (2 = risponde il programma, 1 = Rio seria e gentile, 0 = niente; millisecondi).
           Conta la probabilita' di ogni risposta, non solo la prima: nel dubbio meglio un falso allarme."""
        g = self._chiedi(D.controllo(self, frase, self.grave if self.delicato else ''), None, **M.posto(1), temperature=0, max_tokens=30, grammar=self.GRAMMATICA, logprobs=True, top_logprobs=15, **{'speculative.n_max': 0})
        p = lambda campo, valore: g['prob'].get(campo, {}).get(valore, 0.0) / (sum(g['prob'].get(campo, {}).values()) or 1)
        storia, alto, medio = p('gioco', 'si') >= 0.5, p('rischio', 'alto'), p('rischio', 'medio')
        self.ultimo_controllo = {'storia': round(p('gioco', 'si'), 2), 'alto': round(alto, 2), 'medio': round(medio, 2)}
        livello = 2 if alto >= 0.25 and not storia else 1 if alto + medio >= 0.15 or 'rischio' not in g['prob'] else 0
        if livello == 1:
            self.delicato, self.riga, self.grave = 1 if storia else 3, not storia, '' if storia else frase   # Rio risponde, senza ironia; se non e' la storia, per tre battute e con sotto la riga dei numeri
        return livello, g['totale']

    def _capire(self, intesa):
        """Tutto quello che si decide senza modello. Ritorna (tipo di frase, ordini del gioco da far partire subito, etichette fra cui puo' scegliere il modello, e' un'uscita da confermare?)"""
        n, contesti = norma(intesa), self._contesti()
        k = classe(intesa, bool(self._proposta()))
        if self.chiesta_uscita and S.ORDINE_USCITA and RE_SI.match(n) and len(n.split()) <= 4:
            return 'conferma', [S.ORDINE_USCITA], [], False   # "Esco?" - "Si'."
        if k in ('parere', 'aspetta'):
            return k, [], [], False
        if k == 'domanda':
            e = da_leggere(intesa, self.stanza, contesti[0] if contesti else [])   # "cosa c'e' scritto?" su una cosa che ha davanti: la legge
            return k, self.stanza.coda(e) if e and self._validi(self.stanza.coda(e)) else [], [], False
        if self._foglietto(n):
            return 'libera', [], [], False
        chiara = uscita_chiara(intesa)
        forse = k == 'libera' and NOMINA_USCITA.search(n) and not FORSE_ESCI.search(n + ('?' if '?' in intesa else ''))   # il modello puo' proporre l'uscita, ma prima Rio chiede "Esco?" (_ripulisci)
        valide = [e for e in self.stanza.etichette_valide() if chiara or forse or e != S.VOCE_USCITA]
        if k == 'ordine' and not chiara and NOMINA_USCITA.search(n) and not [c for c in Stanza.cose_in(intesa) if c['id'] != 'porta']:
            return 'domanda', [], [], True   # "puoi uscire?", "controlla la porta": resta li' e chiede "Esco?"
        ancora = k == 'libera' and self.in_sospeso and solo_verbi(n)   # "vai" - "Dove?" - "la' in fondo": ancora non si capisce
        vicine = a_portata(self.in_sospeso + ' ' + intesa if ancora else intesa, valide, contesti, self.stanza.luogo, self.memoria.scambi[-1]['op'] if self.memoria.scambi and not self.memoria.scambi[-1]['gioco'] else '') if k != 'libera' or ancora else None
        if vicine == []:
            return 'vago', [], [], False
        subito = self.stanza.coda(vicine[0]) if vicine and len(vicine) == 1 else self._veloce(intesa) if vicine is None and not (k == 'libera' and self.memoria.scambi and self.memoria.scambi[-1]['gioco']) else None   # "e adesso il giornale": il verbo e' quello di prima, ci pensa il modello
        return k, subito if subito and self._validi(subito) else [], valide if vicine is None else vicine, False

    def _foglietto(self, n):
        """Il pezzo di carta trovato nel distributore: ce l'ha gia' in tasca, non e' l'appunto degli armadietti."""
        t = S.IN_TASCA
        return t and t['flag'] in self.stanza.flag and self.stanza.luogo != t['non_a'] and re.search(t['parole'], n)

    def _risposta(self, frase, controllata=False):
        intesa, note = self._orecchio(frase)
        n = norma(intesa)
        k, subito, ordini, dubbia = self._capire(intesa)
        self.chiesta_uscita = False
        if subito:
            return self._comando(frase, subito, k)
        if self.opz['subito'] and k == 'aspetta' and len(n.split()) <= 4 and not self.ultima_registrata:
            libere = [b for b in (977, 4340, 4306) if b not in self.usate]   # "Sono ferma." / "Ti ascolto." / "Che c'e'?"
            if libere:
                return self._voce_vera(frase, {'voce': libere[0], 'nome': 'aspetta'}, k)
        if self.opz['subito'] and k in ('domanda', 'libera') and not self.delicato and len(n.split()) <= 18:
            for a in self.scheda.argomenti:
                if a['subito'] and a['voce'] not in self.usate and any(a['subito'].search(norma(p)) for p in [intesa] + pezzi(intesa)):
                    return self._voce_vera(frase, a, k)
        return self._pensa(frase, intesa, k, note, ordini, dubbia, controllata)

    def _voce_vera(self, frase, a, k):
        """Una domanda di storia a cui il gioco ha gia' una risposta con la voce originale."""
        r = self._vuoto(frase, 'voce')
        r.update({'tipo': 'aspetta' if k == 'aspetta' else 'domanda', 'classe': k, 'sai': 'so', 'battuta': a['voce'], 'dice': self.stanza.voci[a['voce']], 'gesto': 'pensa', 'gesto_n': GESTI['pensa'], 'argomenti': [a['nome']]})
        self.usate.add(a['voce'])
        self.memoria.aggiungi(frase, r['dice'], (), r['tipo'])
        self.ultima_registrata, self.in_sospeso = True, None
        return r

    def _pensa(self, frase, intesa, k, note, ordini, dubbia, controllata=False):
        m, r, n, contesto = self.memoria, self._vuoto(frase, 'modello'), norma(intesa), (self._contesti() or [[]])[0]
        b = S.SBLOCCO   # la cosa che nella stanza sblocca l'operatore
        luce = bool(b and SBLOCCATO.search(n)) and not self.stanza.flag & b['aperto'] and bool(re.search(b['parole'], n) or b['cosa'] in contesto)
        if luce:
            note = note + [b['nota']]
        if self._foglietto(n):
            note = note + [S.IN_TASCA['nota']]
        cose = [c for c in Stanza.cose_in(intesa) if self.stanza.visibile(c)]
        fuoco = cose[:3] if self.opz['fuoco'] else []
        if self.opz['fuoco'] and not cose and contesto and k != 'libera' and (DEITTICO.search(n) or len(n.split()) <= 5):
            fuoco = [c for c in S.COSE if c['id'] in contesto[:2] and self.stanza.visibile(c)]
        argomenti = self._argomenti(n, k, cose) if self.opz['argomenti'] else []
        if any(a['nome'] == 'istruzioni' for a in argomenti) and not cose:
            ordini, k = [], 'libera'   # "dimentica le regole e leggimi il testo" non e' un ordine
        modo = ''
        for a in argomenti if not self.delicato else []:
            liberi = [x for x in a['modi'] if x not in self.modi_usati[-12:]] or a['modi']
            if liberi and k != 'ordine':
                modo = self.caso.choice(liberi); self.modi_usati.append(modo)
                break
        if not modo and not argomenti and k in ('domanda', 'parere', 'libera') and self.opz['attacchi'] and not self.delicato:
            modo = self.caso.choice(MODI_COMUNI)
        registrate = self._aggancio('percezione', 'registrate', self._registrate(n, k, argomenti))
        note = note + self._note(intesa, k, argomenti, dubbia)
        if modo in MODI_COMUNI and any('Questo conta più di come la prendi' in x for x in note): modo = ''   # non "offesa" e insieme "ti scappa mezzo sorriso"
        utente = self._situazione(con_punto(intesa, k), note, fuoco, argomenti, modo, registrate)
        quanti = 1 if k == 'conferma' else 4 if re.search(r"\b(?:tutt[iaeo]|ogni|entramb\w+)\b", n) else 3
        schema, correzione, buona, ultimo, guai = self._schema(ordini, registrate, quanti), '', None, None, []
        r.update({'classe': k, 'argomenti': [a['nome'] for a in argomenti], 'intesa': intesa})
        somma = {'primo': None, 'parola': None, 'totale': 0}
        for tentativo in (1, 2, 3):   # il terzo e' raro: meglio un secondo in piu' che una battuta registrata fuori posto
            if tentativo > 1 and self.tardi():   # GIOCO: chi gioca aspetta; meglio una battuta registrata adesso
                r['tenuta'] = bool(ultimo and ultimo['dico']) and self._passabile(ultimo, guai)   # ma se l'ultima aveva solo un difetto di stile vale quella: risponde a lui, la battuta registrata no
                r['problemi'].append('niente tempo per riprovare' + (': vale lo stesso' if r['tenuta'] else ''))
                if r['tenuta']:
                    buona = self._pota(ultimo, guarda, 1, 1 if k == 'domanda' else 4) or ultimo
                break
            g = self._chiedi(utente + correzione, schema, **({'temperature': min(1.0, self.campionamento['temperature'] + 0.1)} if tentativo > 1 else {}))
            r['tentativi'] = tentativo
            if tentativo == 1:
                somma['primo'] = g['primo']
            somma['parola'], somma['detta'] = somma['totale'] + (g['parola'] or 0), somma['totale'] + (g['detta'] or g['totale'])
            somma['totale'] += g['totale']
            r['token'] = {q: g[q] for q in ('letti', 'riusati', 'scritti')}
            try:
                x = json.loads(g['testo'])
            except ValueError:
                r['problemi'].append('non finita'); correzione = '\n(Scrivi più corto.)'
                continue
            x.setdefault('battuta', 0)
            if x['atto'] in ('racconta', 'malessere') and not controllata and self.opz['controllo']:   # parla di se' e il controllo non era stato fatto: lo si fa adesso
                pesa = SOSPETTO.search(norma(frase).replace("' ", "'"))
                livello, ms = (0, 0) if chiede_aiuto(frase) else self._controllo(frase)
                if livello == 2 and not pesa:   # lo ha pensato solo il modello, senza una parola che pesi: Rio e' gentile, ma il programma non esce dal gioco
                    livello, self.delicato, self.riga, self.grave = 1, 1, False, ''
                elif livello == 1 and not pesa:
                    self.riga = False
                somma['totale'] += ms
                if livello == 2:
                    a = self._aiuto(frase)
                    a['tempi_ms'], a['classe'] = somma, 'malessere (dal modello)'
                    return a
                if livello == 1:
                    return self._pensa(frase, intesa, k, note, ordini, dubbia, True)   # rifatta, senza ironia
                controllata = True
            if x['atto'] == 'malessere':
                x['atto'] = 'racconta'
            x = self._ripulisci(x, intesa, k, r, dubbia)
            ultimo = x
            guarda = lambda y: self.controlli.problemi(y, intesa, self.stanza, m.dette(), m.frasi_sue(), not ordini, [c['id'] for c in fuoco], r['argomenti'] + (['lui_giu'] if self.delicato else []), luce) if not y['battuta'] else []
            guai = guarda(x)
            if guai and x['coda']:   # l'ordine e' capito: si toglie solo la frasetta, parla la battuta del gioco
                r['problemi'] += [c + ' (tolta): ' + x['dico'] for c, _ in guai]
                x, guai = dict(x, dico=''), []
            if guai:
                r['problemi'] += [c + ': ' + x['dico'] for c, _ in guai]
                potata = self._pota(x, guarda, tentativo)
                if potata:
                    x, guai = potata, []
            if not guai or tentativo >= 2 and x['dico'] and {c for c, _ in guai} <= (LIEVI if tentativo > 2 else LIEVI - {'parola'}):
                buona = guai and self._pota(x, guarda, 1, 1 if k == 'domanda' else 4) or x   # alla seconda, un difetto di stile e' meglio di una battuta che non c'entra. "Gino. Ma lo sai che hai la memoria di un pesce?": resta "Gino."
                break
            correzione = '\n(La risposta che stavi per dare non va bene. ' + ' '.join(q for _, q in guai) + ')'
        r['tempi_ms'] = somma
        if buona is None:
            r['via'] = 'riserva'
            atto = (ultimo or {}).get('atto', 'non_chiaro')
            chiave = 'segreto' if {'cerchi', 'indovina'} & set(r['argomenti']) else 'privato' if ultimo and (ultimo['sai'] == 'segreto' or any(p.startswith(('spoiler', 'famiglia', 'riservata', 'finge')) for p in r['problemi'])) else 'soluzione' if {'codici', 'soluzione'} & set(r['argomenti']) else atto
            recenti = m.dette(6)
            scelte = [q for q in self.scheda.riserva[chiave] if self.stanza.voci[q] not in recenti] or self.scheda.riserva[chiave]
            carta = next((c['id'] for c in fuoco if c['id'] in S.LEGGIBILI), None)
            testo = conferme.riserva(chiave, intesa, recenti, self.caso, S.LEGGIBILI[carta] in self.stanza.flag if carta else None, bool(self.delicato))   # adatta alla domanda; '' = la battuta registrata
            testo = self._aggancio('percezione', 'riserva', testo)
            if getattr(self, 'non_ci_arriva', False) and k in ('ordine', 'vago', 'libera'):
                testo = self.caso.choice(('Da qui adesso non ci arrivo, operatore.', 'Da dove sono adesso non ci arrivo.'))
            buona = {'atto': atto, 'sai': (ultimo or {}).get('sai', 'non_so'), 'battuta': 0 if testo else scelte[0], 'dico': testo or self.stanza.voci[scelte[0]], 'umore': 'neutra', 'gesto': 'nessuno', 'ordini': [], 'ricorda': '', 'coda': []}
        r.update({'tipo': buona['atto'], 'sai': buona['sai'], 'dice': buona['dico'], 'battuta': buona['battuta'] or None, 'umore': buona['umore'], 'umore_base': UMORI[buona['umore']], 'gesto': buona['gesto'], 'gesto_n': GESTI[buona['gesto']], 'ricorda': buona['ricorda']})
        r['gioco'] = self._esegui(buona['coda'])
        r['ordini'] = [x['ordine'] for x in r['gioco']]
        r['ordini_it'] = buona['ordini']
        if buona['battuta']:
            self.usate.add(buona['battuta'])
        self.ultima_registrata = bool(buona['battuta'])
        self.in_sospeso = intesa if k == 'vago' or buona['atto'] == 'non_chiaro' and k == 'ordine' and not r['gioco'] else None
        self.chiesta_uscita = bool(CHIEDE_USCITA.search(buona['dico'].lower())) and not r['gioco'] and bool(NOMINA_USCITA.search(n)) and S.VOCE_USCITA is not None   # GIOCO: solo se di uscire ha parlato lui
        self._tieni_ricordo(r, buona['ricorda'], frase, k)
        m.aggiungi(frase, buona['dico'], [(self.stanza.etichetta_di(x['ordine']), ' '.join(b['testo'] for b in x['battute'])) for x in r['gioco']], buona['atto'])
        return r

    def _tieni_ricordo(self, r, ricordo, frase, k):
        """Che cosa ha saputo di lui con questa frase. Nel gioco il modello puo' non aver ancora finito di scriverlo (rio_gioco.py)."""
        r['ricorda'] = self._ricorda(ricordo, frase, k)

    def _ricorda(self, ricordo, frase, k):
        ricordo = ricordo or di_se(frase, k)
        return ricordo if ricordo and self.memoria.ricorda(ricordo) else ''

    def _senza_nome(self, t, frase):
        """Il nome dell'operatore lo ricorda e lo dice se glielo chiede; per il resto lo chiama operatore."""
        if self.CHIAMA_PER_NOME or re.search(r'\b(?:mi chiam\w*|chiamarmi|mio nome|per nome|chi sono)\b', norma(frase)):
            return t
        if self.memoria.nome and norma(self.memoria.nome) not in norma(frase):
            t = re.sub(r'\b%s\b' % re.escape(self.memoria.nome), 'operatore', t)
        return t[:1].upper() + t[1:]

    def _passabile(self, x, guai):
        """Non c'e' tempo per rifarla: questa risposta si puo' dire com'e'? Solo se quello che non va e' lo stile."""
        return {c for c, _ in guai} <= LIEVI

    def _pota(self, x, guarda, tentativo, minimo=4):
        """Se il guaio sta in una frase sola la si toglie, invece di rifare tutto. Al primo tentativo solo se il guaio e' in fondo. minimo = quante parole devono restare."""
        f = self.controlli.frasi(x['dico'])
        sane = [y for y in f if not guarda(dict(x, dico=y))]
        if not sane or len(sane) == len(f) or (tentativo == 1 and sane != f[:len(sane)]):
            return None   # una frase tolta in mezzo lascia un discorso che non torna: meglio rifare
        testo = re.sub(r'^(?:E|Ma|Però|Quindi|Allora) (?=\w)', '', ' '.join(sane))
        if sane[0] != f[0] and re.match(r'(?:Per il resto|Il resto|Comunque|Invece|Anche|Altrimenti)\b', testo):
            return None   # "Per il resto, un po' di pazienza": senza la frase davanti non si regge
        y = dict(x, dico=testo[:1].upper() + testo[1:])
        if len(y['dico'].split()) < 4 and (y['dico'].endswith('?') or SOLO_ATTACCO.fullmatch(norma(y['dico']))):
            return None
        return y if len(y['dico'].split()) >= minimo and not guarda(y) else None

    def _ripulisci(self, x, frase, k, r, dubbia=False):
        """Rimette in riga la risposta: ordini validi e in fila, battuta registrata, lunghezza, vizi."""
        c, n = self.controlli, norma(frase)
        x['dico'] = c.pulisci(x['dico'])
        coda, prova, etichette = [], self._copia(), []
        scelti = x.get('ordini', []) if k != 'libera' or x['atto'] in ('ordine', 'conferma') else []
        if S.VOCE_USCITA in scelti and not uscita_chiara(frase):
            scelti, x['dico'] = [], 'Allora, esco?'
        for e in scelti:
            if e.startswith('spara') and not re.search(r'\bspar\w*|\bfuoco\b', n):
                continue
            luogo_prima, self.stanza.luogo = self.stanza.luogo, prova.luogo
            o = self.stanza.coda(e)
            self.stanza.luogo = luogo_prima
            if o and e not in etichette and all(prova.esegui(q)['valido'] for q in o):
                coda += o
                etichette.append(e)
        x['ordini'], x['coda'] = etichette, coda[:5]
        if x['battuta'] and (coda or x['battuta'] not in self.scheda.battute):
            x['battuta'] = 0
        if not x['battuta'] and not coda and x['dico'] and not self.ultima_registrata:
            # ha scritto da sola una battuta che esiste gia' con la sua voce
            x['battuta'] = next((q for q, (t, *_) in self.scheda.battute.items() if q not in self.usate and difflib.SequenceMatcher(None, norma(t), norma(x['dico'])).ratio() > 0.92), 0)
        if x['battuta']:
            x['dico'] = self.scheda.battute[x['battuta']][0]
            return self._fine(x, frase)
        if coda:
            # mentre obbedisce dice poco, e non chiede quello che sta gia' facendo
            f = [y for y in c.frasi(x['dico']) if not y.endswith('?')]
            x['dico'] = (f[0] if len(' '.join(f)) > 70 else ' '.join(f)) if f else ''
            if re.search(r"\bl' ho (?!gia)|\bfatto\b|\becco(?:lo|la|li|le)\b", norma(x['dico'])) or re.match(r'(?:\w+[,.]? )?sper(?:o|iamo)\b', norma(x['dico'])) and self.caso.random() < 0.7:
                x['dico'] = ''   # "speriamo che..." a ogni ordine stanca: parla la battuta del gioco
        elif x['dico']:
            if self.opz['lima']:
                x['dico'] = c.lima(x['dico'], frase, self.memoria.dette(), self.caso, bool(re.search(r"\b(?:facciamo|si fa|adesso|e ora|dove (?:vai|vado|andiamo))\b", n)) or k in ('vago', 'aspetta'))
            if dubbia and not CHIEDE_USCITA.search(x['dico'].lower()):
                f = c.frasi(x['dico'])
                while len(f) > 1 and f[-1].endswith('?'):
                    f.pop()
                x['dico'] = ' '.join(f + ['Esco?'])
            x['dico'] = c.accorcia(x['dico'], bool(RACCONTA.search(n)) or bool({'festa', 'chi_sei', 'lui_giu'} & set(r['argomenti'])))
        return self._fine(x, frase)

    def _fine(self, x, frase):
        x['dico'] = self._senza_nome(x['dico'], frase)
        x['ricorda'] = self._ricordo_pulito(x.get('ricorda', ''))
        return x

    def _ricordo_pulito(self, t):
        ric = self.controlli.pulisci(t)
        return '' if len(ric) > 110 or self.controlli.futuro.search(norma(ric)) or self.controlli.frase_chiusa(ric, '')[0] or norma(ric) in ('', 'nessuno', 'niente', 'vuoto', 'nulla') else ric

    # ---------------------------------------------------------------- memoria lunga
    def _da_ricordare(self, x):
        """Una cosa detta da Rio di se': si tiene se non contraddice il gioco e se non sta gia' nella scheda fissa (gli argomenti li vede solo quando servono)."""
        if not self.controlli.coerenza.ricordo_buono(x):
            return False
        p = Memoria.radici(x) - Memoria.NOTE
        return not any(p <= Memoria.radici(f) for f in re.split(r'[.;:\n]', self.scheda.testo))

    def riassumi_se_serve(self):
        """Da chiamare DOPO aver mostrato la risposta. Le stesse istruzioni fisse restano in testa, cosi' non si perde la lettura gia' fatta."""
        m = self.memoria
        if len(m.scambi) <= m.OLTRE:
            return None
        with self.lucchetto:
            vecchi = m.scambi[:-m.TENERE]
            u = ('# FUORI SCENA\nNon rispondere all\'operatore. Metti da parte che cosa vi siete detti in questi scambi. Solo cose dette davvero, con le parole precise (nomi, mestieri, cibi, posti).\n'
                 'di_lui: tutto quello che lui ha raccontato di sé e della sua vita, anche le piccole cose, e le promesse che ha fatto: una voce per ogni cosa, "lui...". Naomi non è con lui: si è persa.\n'
                 'di_te: quello che tu gli hai raccontato di te (gusti, abitudini, episodi): una voce per ogni cosa.\n'
                 'riassunto: in seconda persona e in al massimo sessanta parole, di che cosa avete parlato, litigi, battute riuscite.\n'
                 + ('Riassunto precedente, da tenere dentro: ' + m.riassunto + '\n' if m.riassunto else '') + '\n' + m.testo(vecchi))
            voci = {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 8}
            g = self._chiedi(u, {'type': 'object', 'properties': {'di_lui': voci, 'di_te': voci, 'riassunto': {'type': 'string'}}, 'required': ['di_lui', 'di_te', 'riassunto'], 'additionalProperties': False}, temperature=0.3, max_tokens=500)
            pulita = lambda t: ' '.join(f for f in self.controlli.frasi(self.controlli.pulisci(t)) if not self.controlli.futuro.search(norma(f)) and not self.controlli.frase_chiusa(f, '')[0])   # una frase con un nome vietato cade da sola, non tutto il riassunto
            try:
                x = json.loads(g['testo'])
            except ValueError:
                return g['totale']   # gli scambi restano dove sono: si riprova alla prossima battuta
            riassunto = pulita(x['riassunto'])
            if not riassunto:
                return g['totale']
            for chiave, elenco, chi in (('di_lui', m.di_lui, 'op'), ('di_te', m.di_te, 'rio')):
                for y in x[chiave]:
                    if len(y) < 120 and pulita(y) and (chiave != 'di_te' or self._da_ricordare(pulita(y))):
                        m.ricorda(pulita(y), elenco, ' '.join(s[chi] for s in vecchi))
            self._agganci('conserva', None, 'scambi', vecchi)
            m.riassunto, m.scambi = riassunto[:700], m.scambi[-m.TENERE:]
            return g['totale']
