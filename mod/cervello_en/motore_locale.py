# GENERATO da strumenti/lingua.py: si cambia cervello/motore_locale.py o lingue/en/
# Avvia e ferma llama-server senza finestra, solo su 127.0.0.1, e gli parla. Copia di intelligenza/cervello/motore_locale.py, cambiata per il gioco:
#   - una domanda in corso si puo' interrompere (Lavoro.annulla): si chiude la connessione e il modello smette;
#   - il modello che muore a meta' da' un errore preciso (Guasto) invece di una risposta tronca;
#   - prima di accenderlo si guarda se la scheda video ha posto.
# Il server sta in un "job" di Windows: se questo programma si chiude in qualunque modo, si chiude anche lui.
import ctypes, http.client, json, math, os, queue, re, socket, subprocess, threading, time
from ctypes import wintypes
from percorsi import QUI, MOTORE, GGUF, TMP

CAMPIONAMENTO = {
    'gemma31': {'temperature': 0.9, 'top_p': 0.95, 'top_k': 64, 'min_p': 0.08},
    'gemma12': {'temperature': 0.9, 'top_p': 0.95, 'top_k': 64, 'min_p': 0.08},
}
SERVE_MB = {'gemma31': 18600, 'gemma12': 13500}   # memoria video da trovare libera prima di accendere il modello
# Il modello tiene due posti separati, ognuno con le sue istruzioni fisse gia' lette: 0 = Rio che parla, 1 = le domande fuori scena (domanda_ordini.py). Con uno solo, passare dall'una all'altra voleva dire rileggere, e ogni tanto rileggere tutto (2,8-4,9 s). Misure: piano/misure/ESITO_posti_lunghi.md
DUE_POSTI_MB = {'gemma31': 20000}   # memoria libera per tenerne due (19,9 GB occupati); con meno se ne usa uno, come nella prima tappa
UNO_SOLO = os.environ.get('LIFELINE_POSTI') == '1'   # per misurare com'era prima
POSTI = 1 if UNO_SOLO else 2   # quanti ne ha il modello acceso adesso: lo decide Server.accendi()
INSIEME = os.environ.get('LIFELINE_INSIEME') != '0'   # la risposta comincia mentre l'altro posto decide se la frase e' un ordine (rio_gioco._insieme), e non aspetta il ricordo. 0 = una cosa alla volta, per misurare com'era prima


def posto(n):
    """Il pezzo di richiesta che dice in quale posto va. Con un posto solo niente: chiedere il posto 1 a un modello che non ce l'ha lo farebbe aspettare per sempre."""
    return {'id_slot': n} if POSTI > 1 else {}


class Annullata(Exception):
    """La domanda in corso non serve piu'. motivo: 'nuova' (il giocatore ha detto altro) o 'tempo'."""


class Guasto(RuntimeError):
    """Il modello non c'e', e' morto, o ha risposto male."""


class Lavoro:
    """Una frase del giocatore (o un lavoro in sottofondo) mentre il modello ci pensa. annulla() si puo' chiamare da un altro filo."""
    def __init__(self, secondi=None):
        self.lucchetto, self.filo, self.motivo = threading.Lock(), None, None
        self.inizio, self.fine = time.monotonic(), time.monotonic() + secondi if secondi else None
        self.figli, self.sente = [], None   # figli = i lavori delle domande che corrono accanto (Corsa): si annullano con lui. sente(testo, tempi) = chi vuole leggere la risposta mentre arriva

    def annulla(self, motivo='nuova'):
        with self.lucchetto:
            self.motivo, figli = self.motivo or motivo, list(self.figli)
            if self.filo:   # il collegamento con il modello: quando si accorge che e' chiuso, il modello smette
                try:
                    self.filo.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        for x in figli:
            x.annulla(motivo)

    def controlla(self):
        if self.motivo is None and self.fine and time.monotonic() > self.fine:
            self.motivo = 'tempo'
        if self.motivo:
            raise Annullata(self.motivo)


_qui = threading.local()   # il lavoro del filo che sta parlando con il modello


def lavora_per(lavoro):
    _qui.lavoro = lavoro


def _job():
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

    class Base(ctypes.Structure):
        _fields_ = [('a', ctypes.c_int64), ('b', ctypes.c_int64), ('LimitFlags', wintypes.DWORD), ('c', ctypes.c_size_t), ('d', ctypes.c_size_t),
                    ('e', wintypes.DWORD), ('f', ctypes.c_size_t), ('g', wintypes.DWORD), ('h', wintypes.DWORD)]

    class Esteso(ctypes.Structure):
        _fields_ = [('base', Base), ('io', ctypes.c_uint64 * 6), ('p', ctypes.c_size_t), ('q', ctypes.c_size_t), ('r', ctypes.c_size_t), ('s', ctypes.c_size_t)]
    h = k.CreateJobObjectW(None, None)
    e = Esteso()
    e.base.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
    if not h or not k.SetInformationJobObject(h, 9, ctypes.byref(e), ctypes.sizeof(e)):
        raise Guasto('job di Windows non creato')
    return k, h


def memoria_video():
    """Megabyte liberi e totali sulla scheda video, o None se non si riesce a sapere."""
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL, creationflags=0x08000000)
        return tuple(int(x) for x in r.stdout.split('\n')[0].split(','))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class Server:
    def __init__(self, nome, cartella_log):
        self.nome, self.porta, self.proc, self.log = nome, None, None, cartella_log
        self.k, self.job = _job()

    def riga(self):
        with open(os.path.join(MOTORE, 'modelli.conf'), encoding='utf-8') as fh:
            for r in fh:
                if r.split('|')[0] == self.nome:
                    return r.rstrip('\n').split('|')
        raise Guasto('modello sconosciuto: ' + self.nome)

    def accendi(self):
        """Fa partire il processo e torna subito; poi si chiede vivo() e pronto()."""
        global POSTI
        riga, extra = self.riga(), []
        libera = memoria_video() if self.nome in DUE_POSTI_MB and not UNO_SOLO else None
        POSTI = 1 if UNO_SOLO or self.nome not in DUE_POSTI_MB or libera and libera[0] < DUE_POSTI_MB[self.nome] else 2
        posti = ['-c', riga[2], '-np', '1', '-ctxcp', '8', '-cram', '2048'] if POSTI == 1 else ['-c', str(2 * int(riga[2])), '-np', '2', '-ctxcp', '6', '-cram', '0']   # lo spazio di una conversazione resta lo stesso. ctxcp: con 3 il segno in fondo alle istruzioni fisse si perdeva a ogni frase e si rileggeva tutto (3,6 s invece di 0,8); ogni segno costa 425 MB di memoria normale
        for x in riga[3].split():
            extra.append(os.path.join(GGUF, x) if extra and extra[-1] == '-md' else x)
        exe, gguf = os.path.join(MOTORE, 'llama', 'b13678', 'llama-server.exe'), os.path.join(GGUF, riga[1])
        for f in (exe, gguf):
            if not os.path.exists(f):
                raise Guasto('manca il file ' + f)
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0)); self.porta = s.getsockname()[1]
        cmd = [exe, '-m', gguf, '-ngl', '99', *posti, '-fa', 'on', '-fit', 'off', '-lm', 'dio', '--jinja', '--reasoning', 'off', '--no-ui', '--offline', *extra, '--host', '127.0.0.1', '--port', str(self.porta)]
        os.makedirs(self.log, exist_ok=True); os.makedirs(TMP, exist_ok=True)
        self.registro = os.path.join(self.log, 'modello.log')
        with open(self.registro, 'wb') as log:
            self.proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=MOTORE, env=dict(os.environ, TMP=TMP, TEMP=TMP), creationflags=0x08000000)
        if not self.k.AssignProcessToJobObject(self.job, int(self.proc._handle)):
            self.ferma()
            raise Guasto('il modello non e\' entrato nel job: non lo lascio acceso')

    def vivo(self):
        return self.proc is not None and self.proc.poll() is None

    def pronto(self):
        try:
            c = http.client.HTTPConnection('127.0.0.1', self.porta, timeout=1)
            c.request('GET', '/health')
            r = b'"ok"' in c.getresponse().read(); c.close()
            return r
        except (OSError, http.client.HTTPException):
            return False

    def ferma(self):
        if self.vivo():
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def _legge(porta, corpo, lav, coda):
    """Il filo che parla davvero con il modello: mette in coda le righe, poi None, oppure l'errore."""
    c = http.client.HTTPConnection('127.0.0.1', porta, timeout=0.5)   # a una porta chiusa Windows riprova per due secondi: qui o c'e' subito o non c'e'
    try:
        for giro in range(3):   # con il PC molto carico il collegamento puo' tardare, o Windows finire le porte per un attimo: non vuol dire che il modello e' morto
            try:
                c.connect()
                break
            except OSError as e:
                if giro == 2 or lav.motivo or not (isinstance(e, TimeoutError) or getattr(e, 'winerror', 0) == 10048):
                    raise
                c.close()
                time.sleep(0.05)
        c.sock.settimeout(120.0)
        with lav.lucchetto:
            lav.filo = c.sock   # non c: http.client dimentica il suo collegamento appena comincia la risposta
        if lav.motivo:
            return
        c.request('POST', '/v1/chat/completions', json.dumps(corpo), {'Content-Type': 'application/json', 'Connection': 'close'})
        r = c.getresponse()
        if r.status != 200:
            raise Guasto('il modello ha risposto %d: %s' % (r.status, r.read()[:300].decode('utf-8', 'replace')))
        for riga in r:
            coda.put(riga)
        coda.put(None)
    except Exception as e:
        coda.put(e)
    finally:
        with lav.lucchetto:
            lav.filo = None
        c.close()


def _righe(porta, corpo):
    """Manda la richiesta e da' una alla volta le righe dello streaming. Un annullamento si sente entro tre centesimi di secondo: chi legge sta in un filo a parte,
       perche' su Windows chiudere un collegamento non sveglia chi lo sta leggendo finche' non risponde il modello, e il modello puo' metterci quasi un secondo."""
    lav = getattr(_qui, 'lavoro', None) or Lavoro()
    lav.controlla()
    coda, finita = queue.SimpleQueue(), False
    threading.Thread(target=_legge, args=(porta, corpo, lav, coda), daemon=True).start()
    try:
        while True:
            try:
                riga = coda.get(timeout=0.03)
            except queue.Empty:
                lav.controlla()
                continue
            if riga is None:
                break
            if isinstance(riga, Guasto):
                raise riga
            if isinstance(riga, Exception):
                raise Guasto('il modello non risponde: %s' % (str(riga) or type(riga).__name__))
            riga = riga.decode('utf-8', 'replace').strip()
            if riga == 'data: [DONE]':
                finita = True
            elif riga.startswith('data:'):
                try:
                    d = json.loads(riga[5:])
                except ValueError:
                    raise Guasto('riga del modello illeggibile')
                if 'error' in d:
                    raise Guasto('errore del modello: ' + str(d['error'])[:200])
                yield d
            if not finita:
                lav.controlla()
        if not finita:
            raise Guasto('risposta interrotta')
    except Guasto:
        lav.controlla()   # se era stata annullata, la connessione caduta e' colpa nostra
        raise
    except Annullata:
        lav.annulla()   # anche quando e' scaduto il tempo: il modello deve smettere
        raise


def chiedi(porta, messaggi, schema=None, **opz):
    """Una richiesta in streaming. Ritorna testo e tempi in millisecondi."""
    corpo = {'messages': messaggi, 'stream': True, 'stream_options': {'include_usage': True}, 'max_tokens': 260, 'cache_prompt': True}
    if schema:
        corpo['response_format'] = {'type': 'json_schema', 'json_schema': {'name': 'rio', 'strict': True, 'schema': schema}}
    corpo.update(opz)
    t0, sente = time.perf_counter(), getattr(getattr(_qui, 'lavoro', None), 'sente', None)
    ms = lambda x: round((x - t0) * 1000) if x else None
    testo, primo, parola, detta, tim, fine, prob, primi = '', None, None, None, {}, None, {}, None
    for d in _righe(porta, corpo):
        tim = d.get('timings', tim)
        for ch in d.get('choices', []):
            fine = ch.get('finish_reason') or fine
            for y in (ch.get('logprobs') or {}).get('content') or []:   # solo se chiesto: quanto era probabile ogni valore
                if primi is None:
                    primi = [(q['token'], math.exp(q['logprob'])) for q in y['top_logprobs']]   # le alternative al primissimo pezzo di parola: serve a domanda_ordini.py
                m = re.search(r'"(\w+)": "$', prob.get('', ''))
                if m:
                    prob[m.group(1)] = {v: sum(math.exp(q['logprob']) for q in y['top_logprobs'] if q['token'].strip() and v.startswith(q['token'].strip().lower())) for v in ('si', 'forse', 'no', 'basso', 'medio', 'alto')}
                prob[''] = prob.get('', '') + y['token']
            x = ch.get('delta', {}).get('content')
            if x:
                testo += x
                primo = primo or time.perf_counter()
                if detta is None and '"umore"' in testo:
                    detta = time.perf_counter()
                if parola is None:
                    k = testo.find('"dico"')
                    if k >= 0 and testo.find('"', testo.find(':', k) + 1) >= 0 and len(testo) > testo.find('"', testo.find(':', k) + 1) + 1:
                        parola = time.perf_counter()
                if sente:
                    sente(testo, {'primo': ms(primo), 'parola': ms(parola), 'detta': ms(detta)})
    t1 = time.perf_counter()
    return {'testo': testo, 'fine': fine, 'primo': ms(primo), 'parola': ms(parola), 'detta': ms(detta), 'totale': ms(t1),
            'prob': prob, 'primi': primi or [], 'letti': tim.get('prompt_n'), 'riusati': tim.get('cache_n'), 'scritti': tim.get('predicted_n')}


DETTO_TUTTO = re.compile(r'"gesto"\s*:\s*"[^"\\]*"')   # nella risposta di Rio dopo il gesto viene solo "ricorda", e quello non lo vede nessuno


class Corsa:
    """La risposta di Rio chiesta in un filo a parte: puo' partire prima che si sappia se serve, e si puo' prendere prima che sia finita (manca solo il ricordo). Si annulla con il lavoro di chi l'ha chiesta."""
    def __init__(self, porta, messaggi, schema, opz):
        self.chiave, self.t0 = (messaggi, schema, opz), time.perf_counter()
        self.basta, self.finita, self.intera, self.errore, self.presa, self.tempi = threading.Event(), threading.Event(), None, None, None, {}
        self.padre, self.lavoro = getattr(_qui, 'lavoro', None) or Lavoro(), Lavoro()
        self.lavoro.sente = self._sente if INSIEME else None
        with self.padre.lucchetto:
            self.padre.figli.append(self.lavoro)
        if self.padre.motivo:
            self.lavoro.annulla(self.padre.motivo)
        threading.Thread(target=self._gira, args=(porta, messaggi, schema, opz), daemon=True).start()

    def _gira(self, porta, messaggi, schema, opz):
        lavora_per(self.lavoro)
        try:
            self.intera = chiedi(porta, messaggi, schema, **opz)
        except BaseException as e:
            self.errore = e
        finally:
            self.finita.set(); self.basta.set()

    def _sente(self, testo, tempi):
        self.tempi = tempi
        m = None if self.presa else DETTO_TUTTO.search(testo)
        if m:
            t = testo[:m.end()] + ', "ricorda": ""}'
            try:
                json.loads(t)
            except ValueError:
                return
            self.presa = t; self.basta.set()

    def aspetta(self):
        """Il risultato come lo da' chiedi(), appena c'e' tutto quello che si vede; 'manca' = il ricordo sta ancora arrivando. I tempi sono contati da adesso: quello che ha gia' fatto prima non l'ha aspettato nessuno."""
        da = time.perf_counter()
        while not self.basta.wait(0.03):
            self.padre.controlla()
        self.padre.controlla()
        if self.errore and not self.presa:
            raise self.errore
        prima, adesso = round((da - self.t0) * 1000), round((time.perf_counter() - da) * 1000)
        meno = lambda x: None if x is None else max(0, x - prima)
        if self.intera and self.finita.is_set():
            return dict(self.intera, primo=meno(self.intera['primo']), parola=meno(self.intera['parola']), detta=meno(self.intera['detta']), totale=adesso)
        return {'testo': self.presa, 'fine': None, 'totale': adesso, 'prob': {}, 'primi': [], 'letti': None, 'riusati': None, 'scritti': None, 'manca': True, **{k: meno(x) for k, x in self.tempi.items()}}

    def stacca(self, secondi):
        """La risposta e' presa: chi l'ha chiesta ha finito, il modello puo' scrivere il ricordo ancora per un po'."""
        with self.padre.lucchetto:
            if self.lavoro in self.padre.figli:
                self.padre.figli.remove(self.lavoro)
        self.lavoro.fine = time.monotonic() + secondi

    def butta(self):
        """Non serve: il modello smette."""
        self.stacca(0)
        if not self.finita.is_set():
            self.lavoro.annulla('buttata')
