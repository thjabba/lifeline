# Simulatore della stanza (scena.py dice quale): dove sta Rio, che cosa ha gia' visto, quali ordini valgono adesso e che cosa risponde il gioco originale.
# Fonti (sola lettura): ../stanze/NNN (scena.py), voices.tsv, le liste dei comandi; da stanza_013/risposte_script.json solo gli scambi uguali dappertutto (saluti e simili)
# Prova veloce:  python stanza_sim.py "vai al tavolo" "leggi la rivista" "torna indietro"
import collections, difflib, json, os, re, sys, unicodedata
import scena
from scena import S

from percorsi import QUI, INT, ITALIANO
SCRIPT = os.path.join(INT, 'stanza_013', 'risposte_script.json')
VOCI = [os.path.join(ITALIANO, n) for n in ('voices.tsv', 'voci_consulto.tsv')]


def senza_accenti(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')


def norma(t):
    """minuscole, niente accenti ne' punteggiatura: per confrontare le frasi"""
    t = senza_accenti(t.lower().replace('’', "'"))
    return ' '.join(re.sub(r"[^a-z0-9']+", ' ', t).replace("'", "' ").split())


def leggi_voci():
    voci = {}
    for f in VOCI:
        with open(f, encoding='utf-8') as fh:
            for r in fh:
                p = r.rstrip('\n').split('\t')
                if len(p) > 1 and p[0].isdigit() and p[1].strip():
                    voci[int(p[0])] = ' '.join(p[1].replace('/', ' ').replace('|', ' ').split())
    return voci


def dentro(titolo, sezione=None):
    """'Camera 2', 'OSPITI 1' -> 'nella Camera 2 (sezione ospiti 1)': il nome della stanza, da mettere dopo "Sei"."""
    p = titolo.split()[0].lower()
    a = "nell'" if p[0] in 'aeiou' else 'nella ' if p[-1] == 'a' or p in ('suite', 'hall', 'reception', 'lobby') or re.search(r'\broom\b', titolo.lower()) else 'nello ' if re.match(r's[^aeiou]|z', p) else 'nel '
    s = (sezione or '').lower()
    return a + titolo + (' (sezione %s)' % s if s and s not in titolo.lower() else '')


class Comandi:
    """Le frasi italiane che il gioco conosce, per vocabolario. cerca() = uguale o quasi uguale."""
    CODE = [('per', 'favore'), ('per', 'piacere'), ('per', 'cortesia'), ('un', 'attimo'), ('un', 'momento'), ('rio',), ('adesso',), ('ora',), ('subito',), ('dai',), ('grazie',), ('va', 'bene',)]
    TESTE = [('per', 'favore'), ('per', 'piacere'), ('va', 'bene'), ('rio',), ('ehi',), ('ok',), ('okay',), ('allora',), ('dai',), ('forza',), ('adesso',), ('ora',), ('bene',), ('senti',), ('ascolta',), ('intanto',), ('prima',), ('si',), ('e',), ('poi',), ('beh',), ('su',), ('vabbe',), ('perfetto',), ('scusa',)]
    # parole che cambiano il senso: in una frase "quasi uguale" devono coincidere
    CHIAVE = {'destra', 'destro', 'sinistra', 'sinistro', 'centro', 'centrale', 'mezzo', 'primo', 'prima', 'secondo', 'seconda', 'terzo', 'terza', 'uno', 'una', 'due', 'tre', 'quarto', 'non', 'sotto', 'sopra', 'dietro', 'dentro', 'fuori'}

    def __init__(self):
        self.frasi, self.inglesi, self.indice = {}, {}, {}
        for voc in S.CONTESTI:
            d, ing, ind = {}, set(), collections.defaultdict(set)
            with open(scena.lista(S.SCENA, voc), encoding='utf-8') as fh:
                for r in fh:
                    p = r.rstrip('\n').split('\t')
                    if p[0] != 'F' or len(p) < 8:
                        continue
                    ordine = ' + '.join(p[6].split('|'))
                    ing.add(ordine.lower())
                    k = norma(p[7])
                    if k not in d:
                        d[k] = ordine
                        for w in set(k.split()):
                            ind[w].add(k)
            self.frasi[voc], self.inglesi[voc], self.indice[voc] = d, ing, ind

    def pulisci(self, frase):
        w = norma(frase).split()
        cambiato = True
        while cambiato and w:
            cambiato = False
            for t in self.TESTE:
                if tuple(w[:len(t)]) == t and len(w) > len(t):
                    w = w[len(t):]; cambiato = True
            for t in self.CODE:
                if tuple(w[-len(t):]) == t and len(w) > len(t):
                    w = w[:-len(t)]; cambiato = True
        return ' '.join(w)

    MOTO = re.compile(r"^(?:(?:ri)?(?:torna|vai|va|passa|corri)(?:tene)?|spostati|avvicinati|portati|mettiti|raggiungi|andiamo|torniamo|passiamo|dirigiti|(?:puoi|potresti|devi|dovresti) (?:andare|tornare|passare|avvicinarti|spostarti)|ti va di (?:andare|tornare))(?: (?:un attimo|un po'|ora|adesso|subito|di nuovo|indietro|la|li|via|dritta|pure|allora|verso|vicino|davanti|fino|di corsa|a dare un' occhiata))* (?:verso |vicino |davanti )?(?:a |al |allo |alla |all' |ai |agli |alle |il |lo |la |l' |i |gli |le |nella |nell' |quel |quella |quegli |quelle |quei )+(.+)$")

    def posto(self, frase):
        """'torna verso il tavolo', 'passa alle scrivanie', 'avvicinati ai distributori': tutta la frase e' uno spostamento verso UN posto. Ritorna l'ordine del gioco o None."""
        m = self.MOTO.match(self.pulisci(frase))
        if m:
            for reg, ordine in S.POSTI_ITALIANI:
                if re.fullmatch(r"(?:%s)(?: (?:al centro|della stanza|delle guardie|dei computer|con i computer|di bevande|li|la|vicino alla porta|per favore))*" % reg, m.group(1)):
                    return ordine
        return None

    def cerca(self, frase, voc):
        p = self.posto(frase)
        if p:
            return p, 1.0
        d = self.frasi[voc]
        intera = norma(frase)
        if intera in d:
            return d[intera], 1.0
        k = re.sub(r'^(?:puoi|potresti|devi|dovresti|prova ad?|cerca di|riesci ad?) (?=\w+(?:re|rti|rlo|rla|rli|rle|rmi|rci)\b)', '', self.pulisci(frase))
        if k in d:
            return d[k], 1.0
        w = k.split()
        if not 2 <= len(w) <= 9:
            return None, 0.0
        # quasi uguale: stesse parole tranne una, simile per suono/scrittura
        conta = collections.Counter()
        for x in set(w):
            for c in self.indice[voc].get(x, ()):
                conta[c] += 1
        meglio, voto = None, 0.0
        for c, n in conta.items():
            if n < len(set(w)) - 1:
                continue
            cw = c.split()
            if abs(len(cw) - len(w)) > 1:
                continue
            a, b = set(w) - set(cw), set(cw) - set(w)
            if (a | b) & self.CHIAVE:
                continue
            v = difflib.SequenceMatcher(None, k, c).ratio()
            if v > voto:
                meglio, voto = c, v
        if meglio and voto >= 0.9:
            return d[meglio], voto
        return None, voto


class Stanza:
    """Lo stato della stanza e le risposte del gioco."""
    _comandi = None
    _voci = None
    _di_scena = {}   # scena -> (comandi, risposte): si leggono una volta per stanza

    def __init__(self, stato=None):
        if Stanza._voci is None:
            Stanza._voci = leggi_voci()
        if S.SCENA not in Stanza._di_scena:
            Stanza._di_scena[S.SCENA] = Comandi(), self._leggi_script()
        Stanza._comandi, Stanza._risposte = Stanza._di_scena[S.SCENA]
        self.comandi, self.voci = Stanza._comandi, Stanza._voci
        self.luogo, self.flag, self.vita, self.capsule, self.chip = 'libera', set(), 1000, 1, 0
        self.finita, self.eventi, self.appena = False, [], None
        self.lato = None   # il vocabolario mandato dal gioco, se quel posto ne ha due (la saracinesca vista dall'altra parte)
        if stato:
            self.carica(stato)

    @staticmethod
    def _leggi_script():
        with open(SCRIPT, encoding='utf-8') as fh:
            d = json.load(fh)
        t = {k: list(v) for k, v in S.RISPOSTE.items()}
        for r in d['scambi_comuni']:
            for o in r['ordini']:
                for f in o.get('frase', []):
                    t.setdefault(('*', '', f.lower()), []).append({'prima': [b for b in r['battute_possibili'] if b['testo']][:1]})
        return t

    # ---- stato iniziale scritto a mano (JSON): accetta varie forme
    SINONIMI = {'giro_libero': 'libera', 'stanza': 'libera', 'libero': 'libera', 'stanza_libera': 'libera', 'free': 'libera', 'ai_013': 'libera', 'vetrata': 'libera', 'centro': 'libera', 'celle': 'libera', 'cella': 'libera',
                'cella1': 'cella_1', 'cella2': 'cella_2', 'cella3': 'cella_3', 'os_604': 'tavolo', 'table': 'tavolo', 'os_607': 'scrivanie', 'scrivania': 'scrivanie', 'desk': 'scrivanie', 'computer': 'scrivanie',
                'os_608': 'armadietti', 'armadietto': 'armadietti', 'lockers': 'armadietti', 'os_611': 'distributori', 'distributore': 'distributori', 'macchinette': 'distributori', 'vending': 'distributori'}
    NOMI_FLAG = {'rivista_vista': 115, 'rivista_letta': 106, 'giornale_visto': 116, 'giornale_letto': 102, 'rapporto_visto': 442, 'rapporto_letto': 'x_rapporto_letto', 'bicchiere_visto': 441, 'pc_centro': 131, 'computer_visto': 131,
                 'quaderno_visto': 132, 'quaderno_letto': 130, 'appunto_visto': 136, 'appunto_letto': 139, 'appunto_girato': 120, 'armadietto_1_sbloccato': 138, 'armadietto_sbloccato': 138, 'chip_preso': 101, 'chip': 101,
                 'armadietto_2': 125, 'armadietto_3': 126, 'armadietto_4': 127, 'capsula_presa': 133, 'cella_1_vista': 133, 'cella_2_vista': 134, 'cella_3_vista': 135, 'foglietto_preso': 216, 'prova_microfono': 216,
                 'sotto_distributori': 128, 'distributore_1': 117, 'distributore_2': 118, 'distributore_4': 122, 'sparato_sedia': 119}

    def carica(self, st):
        for k, v in st.items():
            k = k.lower()
            if k in ('luogo', 'dove', 'posizione', 'area', 'posto'):
                v = str(v).lower().strip().replace(' ', '_')
                self.luogo = v if v in S.VOCABOLARI or v in S.CELLE_POSTI else self.SINONIMI.get(v, 'libera')
            elif k in ('flag', 'flags', 'bandierine', 'fatti', 'visti', 'gia_fatto', 'segni'):
                voci = [a for a, b in v.items() if b] if isinstance(v, dict) else v
                for x in voci:
                    self._metti_flag(x)
            elif k in ('vita', 'hp', 'salute', 'health'):
                v = float(str(v).rstrip('%'))
                self.vita = int(v * 10 if v <= 100 else v)
            elif k in ('capsule', 'capsule_curative'):
                self.capsule = int(v)
            elif k == 'eventi':
                self.eventi += list(v)
            elif isinstance(v, bool) and v:
                self._metti_flag(k)

    def _metti_flag(self, x):
        if isinstance(x, int) or str(x).isdigit():
            self.flag.add(int(x))
        else:
            self.flag.add(self.NOMI_FLAG.get(str(x).lower(), str(x).lower()))
        if 101 in self.flag:
            self.flag |= {137, 138}

    # ---- ordini
    @property
    def vocabolario(self):
        if self.lato and S.ALTRI_VOCABOLARI.get(self.lato) == self.luogo:
            return self.lato
        return S.VOCABOLARI.get(self.luogo, S.LIBERO)   # dentro una cella vale quello della stanza libera

    @property
    def in_piedi(self):
        return self.luogo == 'libera' or self.luogo not in S.VOCABOLARI   # libera o dentro una cella: non sta davanti a un mobile

    @staticmethod
    def parti(ordine):
        p = [x.strip() for x in ordine.lower().split(' + ')]
        return (p[0], p[1]) if len(p) > 1 else ('', p[0])

    def _voce_script(self, ordine):
        v, g = self.parti(ordine)
        for chiave in ((self.vocabolario, v, g), (self.vocabolario, g, '') if not v else None, ('*', v, g)):
            for r in Stanza._risposte.get(chiave, []) if chiave else []:
                if all((int(f) in self.flag) == bool(x) for f, x in r.get('solo_se', {}).items()):
                    return r
        return None

    def valido(self, ordine):
        """L'ordine (inglese, forma del gioco) ha un effetto adesso?"""
        if self.finita or not ordine:
            return False
        v, g = self.parti(ordine)
        if ordine.lower() in S.CURA:
            return True
        if g in S.PAROLE_SPECIALI and not v:
            f = S.PAROLE_SPECIALI[g]
            return f is not None and f in self.flag
        if g in S.POSTI and v in S.VERBI_ANDARE:
            return True
        return (self.vocabolario, g) in S.SEMPLICI or ('*', g) in S.SEMPLICI and not v or self._voce_script(ordine) is not None

    def esegui(self, ordine):
        """Fa quello che farebbe il gioco. Ritorna {'ordine','valido','battute':[{'n','testo'}],'effetti':[...]}"""
        esito = {'ordine': ordine, 'valido': self.valido(ordine), 'battute': [], 'effetti': []}
        if not esito['valido']:
            return esito
        v, g = self.parti(ordine)
        numeri, qui = [], self.luogo
        if ordine.lower() in S.CURA:
            numeri.append(635 if self.capsule else 8664)
            if self.capsule:
                self.capsule, self.vita = self.capsule - 1, min(1000, self.vita + 600)
                esito['effetti'].append('Rio si cura: vita %d, capsule curative %d' % (self.vita, self.capsule))
        elif g in S.POSTI and v in S.VERBI_ANDARE and (S.POSTI[g] != self.luogo or S.POSTI[g] in S.CELLE):
            p = S.POSTI[g]
            numeri.append(S.ANDARE[p][0 if self.in_piedi else 1])
            caso = next((c for c in S.ARRIVO.get(p, []) if all((int(k) in self.flag) == bool(v) for k, v in c.get('se', {}).items())), {})   # che cosa succede quando arriva
            if 'scena' in caso or p in S.ESCONO and p not in S.ARRIVO:
                self.luogo = 'libera'
                self.finita = True
                esito['effetti'].append('Rio esce: fine della stanza')
            else:
                self.luogo = p if p in S.VOCABOLARI or p in S.CELLE else 'libera'
                esito['effetti'].append('si apre la schermata SALVA' if p in S.SALVANO else 'Rio va: ' + p)
                numeri += caso.get('battute', [])
                for k, acceso in caso.get('flag', {}).items():
                    (self.flag.add if acceso else self.flag.discard)(int(k))
                self._oggetti(caso.get('oggetti', []), esito)
        elif g in S.POSTI and S.POSTI[g] == self.luogo and v in ('go to', 'walk', 'run', 'dash', 'go back', 'go to the'):
            numeri.append(S.GIA_QUI.get(self.luogo, 526))
        else:
            semplice = None
            if not v:
                semplice = S.SEMPLICI.get((self.vocabolario, g)) or S.SEMPLICI.get(('*', g))
            if semplice:
                prima, f, dopo = semplice
                if f and f in self.flag and dopo:
                    numeri += dopo
                else:
                    numeri += prima
                if f:
                    self.flag.add(f)
                if g == 'go back' and not self.in_piedi:
                    self.luogo = 'libera'
                    esito['effetti'].append('Rio torna in mezzo alla stanza')
            else:
                r = self._voce_script(ordine) or {}   # un ordine degli elenchi senza battute sue (022 "C-two"): vale, non fa cadere niente
                f = r.get('flag_visto')
                gia = f in self.flag
                numeri += [b['battuta'] for b in (r.get('dopo') if gia and r.get('dopo') else r.get('prima', []))]
                if gia and f in S.SEGNO_DOPO:
                    self.flag.add(S.SEGNO_DOPO[f])
                if not gia:
                    self._oggetti(r.get('oggetti', []), esito)
                for x in r.get('flag_scritti', []):
                    self.flag.add(x)
        if self.luogo != qui:
            self.lato = None
        verbo = {'search': 'check', 'look at': 'check', 'lookat': 'check'}.get(v, v)
        segno = S.SEGNI_NOSTRI.get((verbo + ' + ' + g) if verbo else 'check + ' + g)
        if segno:
            self.flag.add(segno)
        esito['battute'] = [{'n': n, 'testo': self.voci.get(n, '')} for n in numeri]
        self.appena = {'ordine': ordine, 'battute': [b['testo'] for b in esito['battute']]}
        return esito

    def _oggetti(self, oggetti, esito):
        """[[numero, quanti]]: 3 = capsula curativa, 7 = chip"""
        for n, q in oggetti:
            if n == 3:
                self.capsule = max(0, self.capsule + q); esito['effetti'].append('capsule curative: %d' % self.capsule)
            elif n == 7:
                self.chip += q; esito['effetti'].append('chip: %d' % self.chip)

    def sblocca_armadietto(self):
        """Lo fa l'OPERATORE dal pannello di controllo, non Rio."""
        if self.flag & {138}:
            return False
        self.flag.add(138)
        self.eventi.append("L'operatore ha appena sbloccato il primo armadietto a sinistra: ora la lucina è verde.")
        return True

    # ---- etichette italiane per il modello
    def coda(self, etichetta):
        """Etichetta -> ordini in fila (prima ci va, poi lo fa). Vuota se non si puo'."""
        if etichetta not in S.AZIONI:
            return []
        posto, ordine = S.AZIONI[etichetta]
        if ordine.lower() in S.CURA and not self.in_piedi:   # GIOCO: davanti a un mobile il gioco non ascolta "curati": prima si allontana
            return ['Go back', ordine]
        if posto is None or posto == self.luogo:
            if ordine == 'Go back' and self.in_piedi:
                return []
            return [ordine]
        return [S.POSTO_ORDINE[posto], ordine] if posto in S.POSTO_ORDINE else []   # un posto senza ordine per andarci (003, china davanti alla cassaforte): da un altro posto non ci si arriva

    def etichette_valide(self):
        if self.finita:
            return []
        via = S.VAI_A.get(self.luogo, 'vai in mezzo alla stanza' if self.in_piedi else None)
        return [e for e, (posto, _) in S.AZIONI.items() if e != via and (posto in (None, self.luogo) or posto in S.POSTO_ORDINE)]

    @staticmethod
    def _forma(ordine):
        """'Read + Magazine' e 'Read the magazine' sono lo stesso ordine; 'Get' vale 'Take', 'Look in' vale 'Check'."""
        x = ordine.lower().replace('+', ' ').replace('.', ' ').replace('get ', 'take ').replace('look in ', 'check ').replace('look at ', 'check ')
        return ' '.join(w for w in x.split() if w not in ('the', 'to'))

    def etichetta_di(self, ordine):
        v, g = self.parti(ordine)
        if g in S.POSTI and v in S.VERBI_ANDARE:   # GIOCO: "Go to + Table" e' "vai al tavolo", "Exit the room" e' "esci nel corridoio"
            p = S.POSTI[g]
            if p in S.GUARDA_POSTO and v in ('check', 'look at', 'lookat', 'search', 'move'):
                return S.GUARDA_POSTO[p]
            return next((e for e, (posto, o) in S.AZIONI.items() if posto is None and S.POSTI.get(o.lower()) == p), ordine)
        for e, (_, o) in S.AZIONI.items():
            if o.lower() == ordine.lower():
                return e
        f = self._forma(ordine)
        return next((e for e, (_, o) in S.AZIONI.items() if self._forma(o) == f), ordine)

    # ---- che cosa vede: il testo che va al modello
    def _ha(self, f):
        return any(x in self.flag for x in f) if isinstance(f, tuple) else f in self.flag

    def _manca(self, f):
        """vero finche' la cosa non e' stata fatta; con piu' flag, solo se non ne ha fatta nessuna"""
        return not self._ha(f)

    def visibile(self, c):
        """Una cosa dentro un'altra (il documento nella valigetta) non esiste finche' non e' stata trovata"""
        return all(self._ha(f) == bool(v) for f, v in c.get('visibile_se', {}).items())

    def _testo_se(self, c):
        """Il testo che dipende da piu' flag insieme (il primo armadietto: chiuso, sbloccato, aperto): quello la cui condizione e' vera, o niente"""
        return next((x['testo'] for x in c.get('se', []) if all(self._ha(int(k) if k.isdigit() else k) == bool(v) for k, v in x['se'].items())), '')

    def scheda_cosa(self, c, vicino=False):
        """Tutto quello che Rio sa di una cosa in questo momento: quello che si vede, quello che ha gia' fatto, quello che non sa ancora."""
        r = [c['sempre']]
        if vicino and c.get('vicino'):
            r.append(c['vicino'])
        r.append(self._testo_se(c))
        r += [x[1] for x in c.get('dopo', []) if self._ha(x[0])]
        r += [x[1] for x in c.get('prima', []) if self._manca(x[0])]
        return ' '.join(x for x in r if x) or 'da qui la vedi e basta: com\'è fatta non lo inventi.'

    @staticmethod
    def descrizione():
        """Quello che della stanza non cambia mai: va nelle istruzioni fisse."""
        return '\n'.join('- %s: %s%s' % (c['nome'], c['sempre'], ' Da vicino: ' + c['vicino'] if c.get('vicino') else '') for c in S.COSE if not c.get('visibile_se') and (c['sempre'] or c.get('vicino')))

    def vista(self):
        """Quello che cambia: dov'e', che cosa ha gia' fatto, che cosa non ha ancora guardato."""
        if self.finita:
            return S.USCITA_TESTO
        r = ['Sei ' + (dentro(S.TITOLO_STANZA, S.PACCHETTO.get('sezione')) + ', ' if S.SCENA != 13 else '') + S.NOMI_LUOGO[self.luogo] + '.']   # la prima stanza resta com'e' stata approvata
        cose = [c for c in S.COSE if self.visibile(c)]
        qui = [c for c in cose if c['area'] == self.luogo]
        if qui:
            r[0] += ' A portata di mano hai: ' + '; '.join(c['nome'].split(',')[0].split(' (')[0] for c in qui).lower() + '.'
        r += ['- %s: %s%s' % (c['nome'], c['sempre'], ' ' + c['vicino'] if c.get('vicino') and c['area'] == self.luogo else '') for c in cose if c.get('visibile_se') and (c['sempre'] or c.get('vicino') and c['area'] == self.luogo)]   # le altre stanno nelle istruzioni fisse
        fatte = [(c, x[1]) for c in cose for x in c.get('dopo', []) if self._ha(x[0])]
        if fatte:
            r.append('HAI GIÀ FATTO:')
            r += ['- %s: %s' % (c['nome'], t) for c, t in fatte]
        r += [self._testo_se(c) for c in cose]
        percezione = sys.modules.get('percezione')   # la carica scena.py; senza, l'elenco resta com'e'
        percezione = percezione if hasattr(percezione, 'fra_le_altre') else None
        manca = [x[2] for c in cose if not percezione or percezione.da_qui(self, c) for x in c.get('prima', []) if self._manca(x[0])]   # quello che sta dietro una parete, dove non e' mai stata, non lo nomina
        di_la = percezione.di_la(self.flag, self.luogo) if percezione else ''
        if di_la:
            r.append(di_la)
        ambienti = percezione.ambienti(self) if percezione else ''
        if ambienti:
            r.append(ambienti)
        if manca:
            manca = list(dict.fromkeys(manca)); manca = percezione.fra_le_altre(manca, self) if percezione else manca
            r.append('NON HAI ANCORA GUARDATO DA VICINO, quindi non sai che cosa c\'è dentro o che cosa dice (com\'è fatto invece lo vedi, e dove sei adesso ci sei già): ' + ', '.join(manca) + '.')
        return '\n'.join(x for x in r if x)

    @staticmethod
    def cose_in(testo):
        """Le cose della stanza nominate in una frase, nell'ordine in cui compaiono. Le piu' precise ('la rivista') tolgono quelle grandi ('il tavolo')."""
        n, t = norma(testo), []
        for c in S.COSE:
            m = re.search(c['parole'], n)
            if m:
                t.append((m.start(), c))
        t.sort(key=lambda x: x[0])
        return [c for _, c in t]

    def corpo(self):
        v = self.vita
        t = 'stai bene, solo un po\' ammaccata' if v > 750 else 'sei ferita, ma ti reggi' if v > 400 else 'sei ferita e ti fa male, fai fatica' if v > 180 else 'sei messa male, ti gira la testa'
        c = 'una capsula curativa' if self.capsule == 1 else '%s capsule curative' % {0: 'nessuna', 2: 'due', 3: 'tre'}.get(self.capsule, self.capsule) if self.capsule else 'nessuna capsula curativa'
        extra = ''.join(', ' + x['testo'] for x in S.ADDOSSO['se'] if self._ha(x['flag']))
        return 'Come stai: ' + t + '. Addosso: ' + S.ADDOSSO['sempre'] + ', ' + c + extra + '.'


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    st = Stanza()
    if len(sys.argv) < 2 or sys.argv[1] == '--controlla':
        # ogni ordine scritto in scena_013 deve essere riconosciuto dal gioco nel suo vocabolario
        guai = 0
        for e, (posto, o) in S.AZIONI.items():
            for luogo in ([posto] if posto else ['libera', *S.CELLE_POSTI[1:2], *S.POSTO_ORDINE]):
                s = Stanza({'luogo': luogo})
                nel_tsv = o.lower() in s.comandi.inglesi[s.vocabolario]
                if o == 'Desk' and luogo in ('armadietti', 'distributori'):
                    nel_tsv = 'desks' in s.comandi.inglesi[s.vocabolario]
                x = s.esegui(o)
                testi = [b['testo'] or '??%d' % b['n'] for b in x['battute']]
                if not x['valido'] or any(t.startswith('??') for t in testi) or not nel_tsv:
                    guai += 1
                    print('ATTENZIONE', luogo, '|', e, '|', o, '| valido', x['valido'], '| nei comandi italiani', nel_tsv, testi)
                elif posto:
                    print(luogo, '|', e, '|', o, '|', ' / '.join(testi))
        print('frasi italiane caricate:', sum(len(x) for x in st.comandi.frasi.values()), '| guai:', guai)
        sys.exit()
    for f in sys.argv[1:]:
        o, voto = st.comandi.cerca(f, st.vocabolario)
        print('>', f, '=>', o, round(voto, 2))
        if o:
            print('  ', json.dumps(st.esegui(o), ensure_ascii=False), 'ora:', st.luogo)
    print(st.vista()); print(st.corpo())
