# GENERATO da strumenti/lingua.py: si cambia cervello/servizio.py o lingue/en/
# Il cervello di Rio come servizio per il gioco: HTTP su 127.0.0.1, vedi ../PROTOCOLLO.md.
#   python servizio.py --porta 8790 --padre 1234 [--utente CARTELLA]     quello che fa partire il gioco
#   python servizio.py --porta 8790 --finto [ms]                         senza modello ne' scheda video, per collaudare il gioco
# Una conversazione alla volta; una frase nuova annulla quella in corso. Quando il gioco (--padre) finisce, finisce tutto: il modello sta in un job di Windows.
import argparse, ctypes, hashlib, http.server, json, os, re, select, shutil, socket, sys, threading, time, traceback
sys.dont_write_bytecode = True
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
PORTA = 8790
STATI = {'richiesta': 400, 'annullata': 409, 'fuori_scena': 422, 'non_pronto': 503, 'modello': 500, 'tempo': 504}
TENTATIVI = 3   # quante volte si riaccende un modello morto
CORPO_MASSIMO = 2_000_000
SEGNO = re.compile(r"[0-9a-f]{1,16}")   # impronta di un salvataggio
VEGLIA = 1.0   # ogni quanti secondi si guarda se nel gioco e' successo qualcosa che Rio adesso sa


class Errore(Exception):
    def __init__(self, nome, motivo=''):
        super().__init__(motivo or nome)
        self.nome, self.motivo = nome, motivo or nome


class Registro:
    """Un file di testo: che cosa si e' detto e che cosa non ha funzionato. Mai audio."""
    def __init__(self, cartella):
        self.f, self.l = os.path.join(cartella, 'rio.log'), threading.Lock()
        try:
            if os.path.getsize(self.f) > 5_000_000:
                os.replace(self.f, self.f + '.vecchio')
        except OSError:
            pass

    def __call__(self, *x):
        try:
            with self.l, open(self.f, 'a', encoding='utf-8', newline='\n') as fh:
                fh.write(time.strftime('%d/%m %H:%M:%S  ') + ' '.join(str(y) for y in x) + '\n')
        except OSError:
            pass


class Finto:
    """Al posto del cervello, per collaudare il gioco: ordini delle liste, frasi fisse, niente modello."""
    def __init__(self, attesa_ms, scheda):
        from rio_gioco import RioNelGioco
        self.attesa, self.rio, self.giro = attesa_ms / 1000, RioNelGioco(0, scheda), 0

    def frase(self, d, lavoro):
        from stanza_sim import norma
        r, rio = self.rio.leggi_richiesta(d), self.rio
        fine = time.monotonic() + self.attesa
        with rio.lucchetto:
            rio.aggiorna(r)
            while time.monotonic() < fine:
                lavoro.controlla(); time.sleep(0.02)
            rio.gia_detto = None
            rio.vicino, rio.passi_scelti, rio.dopo, rio.in_lista, rio.nomina_lui = r['vicino'], [], False, r['in_lista'], norma(r['testo'])
            rio.permessi, rio.tenuti, rio.passi_dove, rio.capita, rio._chiede_davvero = {}, [], [], {}, lambda frase, u: True
            aveva, attesa, rio.chiesta_uscita, rio.conferma = rio.chiesta_uscita, rio.conferma, False, None
            import conferme   # la stessa regola del cervello vero: conosciuto o confermato parte, per il resto si chiede
            si = attesa and conferme.risposta(r['testo'], attesa['unita'][0]['voce']) == 'si'
            unita = [dict(attesa['unita'][0], via='confermato')] + attesa['unita'][1:] if si else rio._conosciuti(r['testo'], r['testo'])
            k, subito, _, _ = rio._capire(r['testo'])
            unita = unita or rio._sicure(subito)
            x = rio._avvia(r['testo'], unita, k) if unita else None
            if not x and 'let us leave' in norma(r['testo']) and not aveva:
                x = rio._esco(r['testo'], k)
            if not x:
                self.giro += 1
                x = rio._vuoto(r['testo'], 'finto')
                x.update([{'dice': 'I can hear you, but this is only a test. The real brain isn\'t on.', 'umore_base': 8, 'gesto_n': 32}, {'dice': 'Test number two: a longer sentence, so you can see how the subtitle wraps and how my mouth moves while I talk. Then I stop.', 'gesto_n': 33},
                          {'dice': 'This one is sad.', 'umore_base': 24, 'gesto_n': 84}][self.giro % 3])
                rio.memoria.aggiungi(r['testo'], x['dice'], (), 'domanda')
            return rio._protocollo(r, x), x

    def __getattr__(self, n):
        return getattr(self.rio, n)

    def intanto(self, lavoro):
        return None, 0


class Servizio:
    def __init__(self, a):
        self.a, self.finto = a, a.finto is not None
        self.utente = os.path.abspath(a.utente or os.path.join(QUI, 'dati'))
        self.memorie = os.path.join(self.utente, 'rio_memoria_en')
        os.makedirs(self.memorie, exist_ok=True)
        self.registro = Registro(self.utente)
        self.fase, self.motivo, self.server, self.rio, self.scheda = 'avvio', '', None, None, None
        self.partita, self.testo_salvato = '', None
        self.mutex = threading.Lock()          # protegge lavoro, numero, intanto
        self.turno = threading.Lock()          # un lavoro alla volta sul cervello
        self.lavoro = self.sottofondo = None
        self.ultimo = (0, 0.0)                 # numero e ora dell'ultima frase
        self.chiudi, self.dubbio, self.arretrate = threading.Event(), threading.Event(), []
        self.schede = {}   # (scena, tappa, che cosa e' gia' successo) -> istruzioni fisse gia' montate

    # ---------------------------------------------------------------- vita del modello
    def vai(self, fase, motivo=''):
        if (fase, motivo) != (self.fase, self.motivo):
            self.registro('fase', fase, motivo)
        self.fase, self.motivo = fase, motivo

    def accendi(self):
        """Gira in un filo suo per tutta la vita del servizio: prepara il cervello, accende il modello, lo riaccende se muore."""
        try:
            import scena
            from scena import S
            from rio_gioco import RioNelGioco
            import motore_locale as M, domanda_ordini as D
            if not scena.ATTIVE['attive']:
                return self.vai('guasto', 'nessuna stanza attiva')
            self.scheda = self._scheda(S.SCENA, scena.scheda_per(S.TAPPA) or scena.ATTIVE['schede'][0])
            def nuovo():
                r = Finto(self.a.finto, self.scheda) if self.finto else RioNelGioco(self.server.porta if self.server and self.server.porta else 0, self.scheda, self.a.modello, self.a.seme)
                r.diario.cartella = os.path.join(self.utente, 'rio_diario')   # lo scrive il gioco
                return r
            self.nuovo = nuovo
            with self.turno:
                if self.rio is None:
                    self.rio = self.nuovo()
                    self._carica()
            threading.Thread(target=self._veglia, daemon=True).start()
            if self.finto:
                return self.vai('pronto')
            self.server = M.Server(self.a.modello, os.path.join(self.utente, 'rio_log'))
            morti = 0
            while not self.chiudi.is_set():
                serve = M.SERVE_MB.get(self.a.modello, 0)
                while (m := M.memoria_video()) and m[0] < serve and not self.chiudi.is_set():
                    self.vai('avvio', 'aspetto che si liberi la scheda video: servono %d MB, liberi %d' % (serve, m[0]) if self.motivo.startswith('aspetto') is False else self.motivo)
                    self.chiudi.wait(5)
                if self.chiudi.is_set():
                    return
                self.vai('avvio', '')
                t0 = time.monotonic()
                self.server.accendi()
                while self.server.vivo() and not self.server.pronto() and time.monotonic() - t0 < 240:
                    if self.chiudi.wait(0.3):
                        return
                if self.server.vivo() and self.server.pronto():
                    self.vai('riscaldamento')
                    try:
                        with self.turno:
                            self.rio.porta = self.server.porta
                            M.lavora_per(M.Lavoro(90)); self.rio.prepara()
                            D.domanda(self.rio, 'hi', list(S.AZIONI))   # la prima volta e' sempre piu' lenta: meglio adesso
                            self.rio.prepara()
                        self.vai('pronto', '')
                        self.registro('modello acceso in %.1f s, posti %d, porta %d, processo %d, memoria video libera adesso %s' % (time.monotonic() - t0, M.POSTI, self.server.porta, self.server.proc.pid, M.memoria_video()))
                        t0 = time.monotonic()
                        while self.server.vivo():
                            if self.dubbio.wait(0.25):   # una frase e' andata male: il modello c'e' ancora?
                                time.sleep(0.3)
                                if not (self.server.vivo() and (self.server.pronto() or self.server.pronto())):
                                    break
                                self.dubbio.clear()
                            if self.chiudi.is_set():
                                return
                    except (M.Guasto, M.Annullata) as e:
                        self.registro('riscaldamento non riuscito:', e)
                self.server.ferma(); self.dubbio.clear()
                if self.chiudi.is_set():
                    return
                morti = 1 if time.monotonic() - t0 > 600 else morti + 1   # se era andato bene per dieci minuti si ricomincia a contare
                self.vai('avvio', 'il modello si e\' fermato (codice %s), lo riaccendo' % self.server.proc.returncode)
                if morti > TENTATIVI:
                    return self.vai('guasto', 'il modello si e\' fermato %d volte' % morti)
                self.chiudi.wait(1)
        except Exception as e:
            self.registro(traceback.format_exc())
            self.vai('guasto', str(e))

    def _scheda(self, n, tappa, stato=None):
        """Le istruzioni fisse per quella stanza in quel momento della storia. Si montano una volta. Da chiamare quando S e' gia' quella stanza."""
        from cervello import Scheda
        if (n, tappa, stato) not in self.schede:
            while len(self.schede) > 11:   # la storia va avanti: le piu' vecchie non servono piu'
                self.schede.pop(next(iter(self.schede)))
            self.schede[n, tappa, stato] = Scheda(tappa, stato)
        return self.schede[n, tappa, stato]

    def _porta_in(self, n, tappa, d=None):
        """Rio e' in un'altra stanza, o la storia e' andata avanti. Da chiamare con self.turno preso. Vero se e' cambiato qualcosa."""
        import scena
        stato = scena.passa('strati', 'stato', None, self.rio, n, tappa, d or {})   # che cosa della storia e' aperto adesso
        if (n, tappa, stato) == (scena.S.SCENA, self.rio.scheda.tappa, self.rio.scheda.stato):
            return False
        prima, sapeva = scena.S.SCENA, self.rio.scheda.stato or ()
        if n != prima:
            self.rio.lascia(n)
        self.scheda = self._scheda(n, tappa, stato)
        self.rio.cambia_scheda(self.scheda)
        nuovi = [x for x in stato if x not in sapeva] if isinstance(stato, tuple) else []
        self.registro('--- scena', n, scena.S.NOME, 'scheda', tappa, '(prima scena %s)' % prima, *(['momenti nuovi: ' + ' '.join(nuovi)] if nuovi else []))
        return True

    def _veglia(self):
        """Finita una scena Rio sa cose nuove: le istruzioni si rimontano subito, mentre il gioco va avanti, e non alla prima frase. Si guarda quanto e' lungo il diario; appena sta fermo per un giro si controlla. Se il cervello e' occupato si riprova dopo."""
        import scena
        if not scena.gancio('strati', 'stato'):
            return
        visto = prima = None
        while not self.chiudi.wait(VEGLIA):
            cambiata = mossa = False
            try:
                rio = self.rio
                f = rio.diario.nome and os.path.join(rio.diario.cartella, rio.diario.nome) if rio is not None else None
                adesso = (f, os.path.getsize(f)) if f and os.path.exists(f) else None
                fermo, prima = adesso == prima, adesso
                if adesso is None or adesso == visto or not fermo or not self.turno.acquire(blocking=False):
                    continue
                try:
                    if self.rio is rio:
                        n = scena.S.SCENA
                        rio.diario.leggi(rio.diario.nome)
                        if rio.diario.righe and rio.diario.righe[-1].get('s', n) == n:   # in un'altra stanza ci pensera' /scena
                            tappa = scena.pronta(n, None, rio.diario.flag() | rio.flag_veri)
                            cambiata = tappa is not None and self._porta_in(n, tappa)
                            mossa = not cambiata and self._mossa()   # un ordine diretto, una porta aperta, uno scontro finito
                        visto = adesso
                finally:
                    self.turno.release()
            except Exception:
                visto = adesso
                self.registro('guaio nella veglia:', traceback.format_exc())
            if cambiata:
                self.in_sottofondo()
            elif mossa:
                self.rileggi()

    def _mossa(self):
        """Nel gioco e' cambiato qualcosa che il modello non ha ancora letto? Da chiamare con self.turno preso."""
        return not self.finto and self.pronto() and self.rio is not None and self.rio.da_rileggere()

    def scena(self, d):
        """Il gioco dice in che stanza e' (e i flag): il modello rilegge le istruzioni adesso, non alla prima frase. attiva = falso: qui Rio non risponde e il gioco fa come sempre."""
        import scena
        if not isinstance(d, dict) or not isinstance(d.get('scena'), int) or isinstance(d['scena'], bool):
            raise Errore('richiesta', 'manca "scena"')
        fatti = {int(k) for k, v in (d.get('fatti') if isinstance(d.get('fatti'), dict) else {}).items() if str(k).isdigit() and v not in (0, False, None, '0', '')}
        tappa = scena.pronta(d['scena'], None, fatti)
        if tappa is None:
            return {'scena': d['scena'], 'attiva': False}
        self.interrompi()
        with self.turno:
            cambiata = self.rio is not None and self._porta_in(d['scena'], tappa, d)
            if self.rio is not None:
                self.rio.entra(d)
            mossa = not cambiata and self._mossa()
        if cambiata:
            self.in_sottofondo()
        elif mossa:
            self.rileggi()
        return {'scena': d['scena'], 'attiva': True, 'scheda': tappa}

    def pronto(self):
        return self.fase == 'pronto' and (self.finto or not self.dubbio.is_set() and self.server.vivo())

    # ---------------------------------------------------------------- memoria su disco
    def _file(self, partita=None):
        partita = self.partita if partita is None else partita
        return os.path.join(self.memorie, (re.sub(r'[^A-Za-z0-9_-]+', '_', partita)[:40] or 'senza_nome') + '_' + hashlib.sha1(partita.encode('utf-8')).hexdigest()[:10] + '.json')

    # La conversazione va di pari passo con i salvataggi, come il diario: quando si salva se ne tiene una copia, quando si carica si riparte da quella.
    def _copia(self, segno):
        return os.path.join(self.memorie, 'salvati', segno + '.json')

    def _riparti(self, da, prima):
        """Prima di aprire una partita caricata: la memoria comincia com'era in quel salvataggio. Senza copia (salvataggio vecchio) vale la conversazione di quella partita, come una volta."""
        if os.path.exists(self._file()):
            return
        try:
            f = self._copia(da)
            if os.path.exists(f):
                if os.path.getsize(f):   # vuota = quando ha salvato non si erano ancora parlati
                    shutil.copyfile(f, self._file())
            elif prima and prima != self.partita and os.path.exists(self._file(prima)):
                shutil.copyfile(self._file(prima), self._file())
        except OSError as e:
            self.registro('memoria del salvataggio non copiata:', repr(e))

    def salvato(self, d):
        """Il gioco ha appena salvato: si tiene la conversazione com'e' adesso."""
        if not isinstance(d, dict) or not isinstance(d.get('partita'), str) or not SEGNO.fullmatch(str(d.get('segno'))):
            raise Errore('richiesta', 'servono "partita" e "segno"')
        with self.turno:
            if self.rio is not None and d['partita'][:200] == self.partita:
                self.rio.raccogli(None, 1.0)
                self._salva()
            f, c = self._file(d['partita'][:200]), self._copia(d['segno'])
            os.makedirs(os.path.dirname(c), exist_ok=True)
            if os.path.exists(f):
                shutil.copyfile(f, c)
            else:
                open(c, 'wb').close()
        self.registro('--- salvato', d['segno'], d['partita'])
        return {'salvato': True}

    def _carica(self):
        """Da chiamare con self.turno preso. Vero se la conversazione riprende."""
        self.testo_salvato = None
        try:
            with open(self._file(), encoding='utf-8') as fh:
                self.rio.da_testo(fh.read())
            return True
        except FileNotFoundError:
            return False
        except Exception as e:   # memoria rovinata: si mette da parte e si ricomincia
            self.registro('memoria illeggibile, ricomincio da capo:', repr(e))
            try:
                os.replace(self._file(), self._file() + '.rovinata')
            except OSError:
                pass
            self.rio = self.nuovo()
            return False

    def _salva(self):
        try:
            t = self.rio.in_testo()
            if t != self.testo_salvato:
                f = self._file()
                with open(f + '.nuovo', 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(t)
                os.replace(f + '.nuovo', f)
                self.testo_salvato = t
        except Exception:   # senza memoria si parla lo stesso
            self.registro('memoria non salvata:', traceback.format_exc())

    # ---------------------------------------------------------------- richieste
    def interrompi(self, motivo='nuova', piu_vecchi_di=0.0):
        with self.mutex:
            for x in (self.lavoro, self.sottofondo):
                if x and time.monotonic() - x.inizio >= piu_vecchi_di:
                    x.annulla(motivo)

    def salute(self):
        p = self.pronto()
        return {'pronto': p, 'fase': self.fase if p or self.fase != 'pronto' else 'avvio', **({'motivo': self.motivo} if self.motivo else {})}

    def inizio(self, d):
        if not isinstance(d, dict) or not isinstance(d.get('partita'), str):
            raise Errore('richiesta', 'manca "partita"')
        partita = d['partita'][:200]
        self.interrompi()
        self.ultimo = (0, 0.0)
        with self.turno:
            stessa = partita == self.partita and self.rio is not None and not d.get('azzera')
            self.partita = partita
            if SEGNO.fullmatch(str(d.get('da'))) and not d.get('azzera'):
                self._riparti(d['da'], d['prima'][:200] if isinstance(d.get('prima'), str) else '')
            if self.rio is None:   # il cervello si sta ancora preparando: accendi() carichera' questa partita
                if d.get('azzera'):
                    self._butta()
                return {'partita': partita, 'ripresa': os.path.exists(self._file())}
            if stessa:
                return {'partita': partita, 'ripresa': True}
            if d.get('azzera'):
                self._butta()
            self.rio, self.arretrate = self.nuovo(), []
            ripresa = self._carica()
            self.registro('--- partita', partita, '(riprende)' if ripresa else '(nuova)')
        self.in_sottofondo()
        return {'partita': partita, 'ripresa': ripresa}

    def _butta(self):
        try:
            os.remove(self._file())
        except OSError:
            pass

    def frase(self, d, chiuso=lambda: False):
        import motore_locale as M
        from rio_gioco import MASSIMO, RichiestaSbagliata, RioNelGioco
        t0 = time.monotonic()
        try:
            v = RioNelGioco.leggi_richiesta(d)
        except RichiestaSbagliata as e:
            raise Errore('richiesta', str(e))
        import scena
        tappa = scena.pronta(v['scena'], v['contesto'], v['fatti'])
        if tappa is None:   # stanza spenta, dialogo guidato, o un momento della storia per cui non c'e' ancora la scheda
            raise Errore('fuori_scena', 'scena %s, contesto %s' % (v['scena'], v['contesto']))
        lavoro = M.Lavoro(MASSIMO)
        with self.mutex:
            if v['id'] < self.ultimo[0] and time.monotonic() - self.ultimo[1] < 1.0:   # due frasi quasi insieme possono arrivare scambiate: vale il numero
                self.arretrate = (self.arretrate + [d])[-8:]
                raise Errore('annullata', 'e\' gia\' arrivata la frase %d' % self.ultimo[0])
            self.ultimo = (v['id'], time.monotonic())
            for x in (self.lavoro, self.sottofondo):
                if x:
                    x.annulla('nuova')
            self.lavoro = lavoro
        fine, preso_nota = threading.Event(), False
        threading.Thread(target=self._guardiano, args=(lavoro, fine, chiuso), daemon=True).start()
        try:
            fino = time.monotonic() + 0.3
            while not self.turno.acquire(timeout=0.02):
                lavoro.controlla()
                if not self.pronto() and time.monotonic() > fino:   # il gioco non deve aspettare un modello che si scalda
                    raise Errore('non_pronto', self.motivo or 'il modello si sta caricando')
            try:
                if self.rio is not None:
                    preso_nota = True
                    if self._porta_in(v['scena'], tappa, d):
                        self.arretrate = [x for x in self.arretrate if x.get('scena') == v['scena']]
                    for vecchia in self.arretrate:   # frasi annullate prima ancora di essere guardate: quello che era successo nel gioco vale lo stesso
                        self.rio.solo_stato(vecchia)
                    self.arretrate = []
                if not self.pronto():
                    if self.rio is not None:
                        self.rio.solo_stato(d)
                    raise Errore('non_pronto', self.motivo or 'il modello si sta caricando')
                risposta, r = self.rio.frase(d, lavoro)
                self._salva()
            finally:
                while self.rio is not None and self.rio.guai:
                    self.registro('guaio nello stato:', self.rio.guai.pop())
                self.turno.release()
        except M.Annullata as e:
            nome = 'tempo' if e.args[0] == 'tempo' else 'annullata'
            if nome == 'tempo':
                self.dubbio.set()
            self.registro('[%s] %s: "%s" dopo %d ms' % (d['id'], nome, v['testo'], (time.monotonic() - t0) * 1000))
            raise Errore(nome, 'piu\' di %d secondi' % MASSIMO if nome == 'tempo' else 'e\' arrivata un\'altra frase, o il gioco non aspetta piu\'')
        except M.Guasto as e:
            self.dubbio.set()
            self.registro('[%s] modello: %s' % (d['id'], e))
            raise Errore('modello', str(e))
        finally:
            fine.set()
            if not preso_nota:
                self.arretrate = (self.arretrate + [d])[-8:]
            with self.mutex:
                if self.lavoro is lavoro:
                    self.lavoro = None
        risposta['ms'] = round((time.monotonic() - t0) * 1000)
        self.registro('[%s] %s vita %d  Tu: "%s"%s\n                Rio: "%s"%s%s%s   (%s, %s, domanda %d ms, %d ms%s)' % (
            d['id'], v['contesto'], v['vita'], v['testo'], ' (vicino: "%s" %s)' % (v['vicino']['testo'], v['vicino']['punteggio']) if v['vicino'] else '', risposta['dice'], ' voce %d' % risposta['battuta'] if risposta['battuta'] else '',
            '' if not risposta['ordini'] else '  ordini: ' + ' > '.join('+'.join(p[0]) for p in risposta['ordini']), '  (aspetta un si\')' if risposta['attende'] else '', r['via'], '%s%s' % (r['classe'], ' (insieme)' if not self.finto and self.rio.presa else ''), 0 if self.finto else self.rio.domanda_ms, risposta['ms'], ('; scartate: ' + ' / '.join(r['problemi']) if r['problemi'] else '') + ('; dialogo: %s' % r['dialogo'] if r.get('dialogo') else '')))
        self.ultima = r
        self.in_sottofondo()
        return risposta

    def iniziativa(self, d):
        """Il gioco chiede se Rio ha qualcosa da dire di suo. Non fa mai aspettare e non interrompe niente: se il cervello e' occupato, o non ha niente da dire, torna "dice" vuoto."""
        import scena
        from rio_gioco import RichiestaSbagliata, RioNelGioco
        t0 = time.monotonic()
        try:
            v = RioNelGioco.leggi_richiesta(d, True)
        except RichiestaSbagliata as e:
            raise Errore('richiesta', str(e))
        tappa = scena.pronta(v['scena'], v['contesto'], v['fatti'])
        if tappa is None:
            raise Errore('fuori_scena', 'scena %s, contesto %s' % (v['scena'], v['contesto']))
        if not self.pronto():
            raise Errore('non_pronto', self.motivo or 'il modello si sta caricando')
        x, r = {'id': v['id'], 'dice': '', 'battuta': 0}, None
        if scena.dialogo(v['scena'], v['contesto']):   # in un dialogo guidato a insistere ci pensano le battute del gioco
            return dict(x, ms=0)
        if self.turno.acquire(timeout=0.02):
            try:
                if self.rio is not None and (v['scena'], tappa) == (scena.S.SCENA, self.rio.scheda.tappa):   # la stanza la cambiano /scena e /frase
                    x, r = self.rio.iniziativa(d)
                    if r:
                        self._salva()
            finally:
                while self.rio is not None and self.rio.guai:
                    self.registro('guaio nello stato:', self.rio.guai.pop())
                self.turno.release()
        x['ms'] = round((time.monotonic() - t0) * 1000)
        if r:
            self.registro('[%s] %s di sua iniziativa: "%s"   (%d ms)' % (v['id'], v['contesto'], x['dice'], x['ms']))
            self.rileggi()   # la situazione adesso finisce con le parole sue: il modello la legge prima che lui risponda
        else:
            self._scrivi_sua()
        return x

    def _scrivi_sua(self):
        """C'e' un'occasione per parlare e mancano le parole: il modello le scrive adesso, mentre lui tace, e il gioco le trova alla prossima domanda. Se il cervello ha da fare si lascia stare; una frase di lui interrompe."""
        import scena, motore_locale as M
        vuole, scrivi = scena.gancio('iniziativa', 'vuole'), scena.gancio('iniziativa', 'scrivi')
        if not vuole or not scrivi or self.rio is None or not vuole(self.rio) or not self.turno.acquire(blocking=False):
            return
        lavoro = M.Lavoro(20)
        with self.mutex:
            libero = self.lavoro is None   # arrivata una frase proprio adesso: tocca a lei
            if libero:
                self.sottofondo = lavoro
        if not libero:
            self.turno.release()
            return

        def gira():
            try:
                r = scrivi(self.rio, lavoro, self.finto)
                if r:
                    self.registro('frase sua (%s): %d pronte in %d ms, regole rilette in %d ms%s' % (r['tipo'], r['buone'], r['ms'], r['riletta'], '; scartate: ' + ' / '.join(r['scarti']) if r['scarti'] else ''))
            except M.Annullata:
                pass
            except M.Guasto as e:
                self.dubbio.set(); self.registro('frase sua:', e)
            except Exception:
                self.registro('guaio nella frase sua:', traceback.format_exc())
            finally:
                self.turno.release()
        threading.Thread(target=gira, daemon=True).start()

    @staticmethod
    def _guardiano(lavoro, fine, chiuso):
        """Annulla il lavoro se scade il tempo o se il gioco chiude la connessione."""
        while not fine.wait(0.05):
            if time.monotonic() > lavoro.fine:
                return lavoro.annulla('tempo')
            if chiuso():
                return lavoro.annulla('nuova')

    def in_sottofondo(self):
        """Dopo la risposta: riassunto e rilettura della situazione, finche' il giocatore non dice altro."""
        self._dietro(False)

    def rileggi(self):
        """Nel gioco e' cambiato qualcosa: solo la rilettura."""
        self._dietro(True)

    def _dietro(self, solo):
        import motore_locale as M
        if self.finto or not self.pronto():
            return
        lavoro = M.Lavoro(20)
        with self.mutex:
            if self.sottofondo:
                self.sottofondo.annulla('nuova')
            self.sottofondo = lavoro

        def gira():
            try:
                with self.turno:
                    lavoro.controlla()
                    riassunto, ms = (None, self.rio.rileggi(lavoro)) if solo else self.rio.intanto(lavoro)
                    if ms > 1500:   # istruzioni nuove: stanza o momento della storia
                        self.registro('istruzioni rilette in %d ms' % ms)
                    if not solo:   # riassunto, moduli, il ricordo arrivato dopo la risposta. Se non e' cambiato niente non scrive
                        self._salva()
                    if riassunto:
                        self.registro('riassunto in %d ms: %s' % (riassunto, self.rio.memoria.riassunto))
                    while self.rio.guai:
                        self.registro('guaio in sottofondo:', self.rio.guai.pop())
            except M.Annullata:
                pass
            except M.Guasto as e:
                self.dubbio.set(); self.registro('in sottofondo:', e)
            except Exception:
                self.registro('guaio in sottofondo:', traceback.format_exc())
        threading.Thread(target=gira, daemon=True).start()

    def ferma(self, perche):
        """Fine di tutto. Il job di Windows chiude il modello anche se qui qualcosa non va."""
        if self.chiudi.is_set():
            return
        self.chiudi.set()
        self.registro('chiudo:', perche)
        self.interrompi()
        try:
            if self.server:
                self.server.ferma()
        finally:
            os._exit(0)


# ------------------------------------------------------------------ HTTP
class Gestore(http.server.BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version, timeout = 'HTTP/1.1', 'Rio', '', 30
    servizio = None

    def log_message(self, *a):
        pass

    def _manda(self, stato, x):
        b = json.dumps(x, ensure_ascii=False).encode('utf-8')
        self.send_response(stato)
        self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(b)))
        if self.close_connection:
            self.send_header('Connection', 'close')
        self.end_headers(); self.wfile.write(b)

    def _chiuso(self):
        """Il gioco ha chiuso la connessione? (si guarda senza leggere)"""
        try:
            return bool(select.select([self.connection], [], [], 0)[0]) and self.connection.recv(1, socket.MSG_PEEK) == b''
        except OSError:
            return True

    def _fai(self, corpo):
        s, d = self.servizio, None
        try:
            if self.headers.get('Origin'):   # una pagina web aperta nel browser non deve poter parlare con Rio
                raise Errore('richiesta', 'solo il gioco')
            if corpo:
                try:
                    n = int(self.headers.get('Content-Length', ''))
                except ValueError:
                    n = -1
                if not 0 <= n <= CORPO_MASSIMO:
                    self.close_connection = True
                    raise Errore('richiesta', 'Content-Length mancante o troppo grande')
                b = self.rfile.read(n)
                if len(b) < n:
                    self.close_connection = True
                    return
                try:
                    d = json.loads(b.decode('utf-8'))
                except (ValueError, RecursionError) as e:
                    raise Errore('richiesta', 'JSON sbagliato: %s' % e)
            via = (self.command, self.path.split('?')[0].rstrip('/'))
            if via == ('GET', '/salute'):
                r = s.salute()
            elif via == ('POST', '/inizio'):
                r = s.inizio(d)
            elif via == ('POST', '/salvato'):
                r = s.salvato(d)
            elif via == ('POST', '/frase'):
                r = s.frase(d, self._chiuso)
            elif via == ('POST', '/iniziativa'):
                r = s.iniziativa(d)
            elif via == ('POST', '/scena'):
                r = s.scena(d)
            elif via == ('POST', '/annulla'):
                s.interrompi(piu_vecchi_di=0.5); r = {'annullata': True}   # /annulla viaggia su un'altra connessione: non deve colpire una frase appena arrivata
            elif via == ('POST', '/fine'):
                self._manda(200, {'fine': True}); self.wfile.flush()
                threading.Timer(0.1, s.ferma, ('chiesto dal gioco',)).start()
                return
            elif via == ('POST', '/prova') and s.a.prova:
                r = s.prova(d)
            else:
                self._manda(404, {'errore': 'richiesta', 'motivo': 'indirizzo sconosciuto'})
                return
            self._manda(200, r)
        except Errore as e:
            self._errore(STATI[e.nome], d, e.nome, e.motivo)
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            s.registro('guaio:', traceback.format_exc())
            self._errore(500, d, 'modello', 'errore interno: %r' % e)

    def _errore(self, stato, d, nome, motivo):
        try:
            self._manda(stato, {'id': d.get('id') if isinstance(d, dict) else None, 'errore': nome, 'motivo': motivo})
        except OSError:
            self.close_connection = True

    def do_GET(self):
        self._fai(False)

    def do_POST(self):
        self._fai(True)


class Ascolto(http.server.ThreadingHTTPServer):
    allow_reuse_address, daemon_threads, request_queue_size = False, True, 16   # su Windows "reuse" lascerebbe aprire la stessa porta a due programmi

    def handle_error(self, *a):
        pass


def aspetta_padre(s, pid, nome):
    """Un filo per ogni processo da sorvegliare: quando finisce, fine di tutto."""
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype, k.WaitForSingleObject.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint32]
    h = k.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
    if not h:
        s.ferma('%s %d non c\'e\' piu\'' % (nome, pid))

    def gira():
        k.WaitForSingleObject(h, 0xFFFFFFFF)
        s.ferma('%s %d e\' finito' % (nome, pid))
    threading.Thread(target=gira, daemon=True).start()


def main():
    p = argparse.ArgumentParser(description='Il cervello di Rio per il gioco')
    p.add_argument('--porta', type=int, default=PORTA); p.add_argument('--padre', type=int); p.add_argument('--utente'); p.add_argument('--modello', default='gemma31')
    p.add_argument('--finto', type=int, nargs='?', const=0); p.add_argument('--seme', type=int); p.add_argument('--prova', action='store_true', help='accende POST /prova, per i collaudi')
    a = p.parse_args()
    s = Gestore.servizio = Servizio(a)
    if a.prova:
        import prova_servizio
        s.prova = lambda d: prova_servizio.comando(s, d)
    try:
        h = Ascolto(('127.0.0.1', a.porta), Gestore)
    except OSError as e:
        s.registro('porta %d occupata: %s' % (a.porta, e))
        sys.exit(3)
    s.registro('=== servizio acceso, porta %d, processo %d, gioco %s%s' % (a.porta, os.getpid(), a.padre, ', finto' if s.finto else ''))
    if a.padre:
        aspetta_padre(s, a.padre, 'il gioco')
    aspetta_padre(s, os.getppid(), 'chi mi ha acceso')
    threading.Thread(target=s.accendi, daemon=True).start()
    h.serve_forever(poll_interval=0.2)


if __name__ == '__main__':
    main()
