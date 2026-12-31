# Di che cosa parla Rio quando parla per prima (iniziativa.py): i temi, e il quaderno di quelli gia' usati.
# Un tema non torna mai nella stessa partita ne' in quella dopo, nemmeno ricaricando un salvataggio: per questo il quaderno (temi_di_rio.json) sta accanto ai diari e NON segue i salvataggi. Finiti i temi, nei silenzi sta zitta.
# FATTI: ognuno vale solo se la sua prova e' scritta nella scheda di adesso: cosi' un tema non puo' dire una cosa che in quel momento della storia lei non puo' ancora dire.
import json, os, re

DA_SOLA = 3600   # "mi sento meno sola", "la tua voce mi fa comodo": al massimo una volta all'ora
# (tema, va bene anche quando il momento e' serio, prova nella scheda, che cosa dire, come si riconosce in una frase)
FATTI = (
    ('chip', 0, 'collezioni chip', 'che collezioni chip, come mezzo mondo', r"\bcollezion\w*"),
    ('rivista', 0, 'rivista di spettacolo', 'che ogni tanto leggi una rivista di spettacolo', r"\brivist[ae]\b(?! .*lucin)"),
    ('caffe', 0, 'goccio di latte', 'come ti piace il caffè, che adesso ti manca', r"\bcaffe\b"),
    ('vino', 0, 'vino sintetico', 'il vino sintetico dell\'hotel, che è terribile', r"\bvino\b"),
    ('formaggio', 0, 'formaggio no', 'che il formaggio proprio non ti piace', r"\bformaggi\w*"),
    ('fumo', 0, 'fumo nemmeno', 'che il fumo non lo sopporti', r"\bfum(?:o|are|ator\w*)\b"),
    ('macchine', 0, 'di macchine e computer', 'che di macchine e computer non capisci niente', r"\b(?:tecnologi\w*|negata (?:per|con))\b"),
    ('altezze', 1, 'paura delle altezze', 'la tua paura delle altezze, su una stazione spaziale', r"\b(?:altezze|vertigin\w*)\b"),
    ('buio', 1, 'del buio', 'che il buio non ti è mai piaciuto', r"\bbuio\b"),
    ('bagni', 0, 'bagni di notte', 'che di notte nei bagni non ci vai volentieri', r"\bbagn[oi] di notte\b"),
    ('fantasmi', 0, 'sui fantasmi', 'che sui fantasmi fai la dura', r"\bfantasm\w*"),
    ('pulire', 0, 'odi pulire', 'che sei ordinata ma odi pulire', r"\bpuli(?:re|zie)\b"),
    ('soldi', 0, 'non hai un soldo', 'che non hai un soldo in tasca', r"\bsold[oi]\b|\bsquattrinat\w*"),
    ('gatto', 0, 'agile come un gatto', 'che sei agile come un gatto', r"\bagile\b|\bcome un gatto\b"),
    ('decidere', 1, 'decidere in fretta', 'che a decidere in fretta sei un disastro', r"\bdecider\w*|\bindecis\w*"),
    ('pochi_mesi', 0, 'pochi mesi', 'che lavori qui da pochi mesi, e ospiti veri ne hai serviti solo stasera', r"\bpochi mesi\b|\bospiti veri\b"),
    ('riso', 0, 'riso scotto', 'il riso scotto di ieri sera alla mensa del personale', r"\briso\b|\bmensa\b"),
    ('caraffa', 0, 'caraffa d\'acqua', 'la caraffa d\'acqua rovesciata sulla sedia del premier alle prove', r"\bcaraff\w*|\bsedia del premier\b"),
    ('finestra', 0, 'aprire una finestra', 'il signore che stasera voleva che gli aprissi una finestra, nello spazio', r"\baprir\w* (?:una|la) finestra\b"),
    ('scarpe', 0, 'le scarpe della divisa sono nuove', 'le scarpe nuove della divisa', r"\bscarp[ae]\b"),
    ('panino', 0, 'spaghetti saltati', 'il tuo piatto preferito, il panino con dentro gli spaghetti saltati', r"\bpanin[oi]\b|\bspaghett\w*"),
    ('dipingere', 0, 'dipingi a olio', 'che quest\'anno dipingi a olio', r"\bdiping\w*|\ba olio\b|\bquadri\b"),
    ('cucinare', 0, 'l\'anno scorso cucinavi', 'che l\'anno scorso ti eri messa a cucinare', r"\bcucin(?:are|avo)\b"),
    ('statura', 0, 'baravi sempre', 'che baravi quando ti misuravano l\'altezza', r"\bbar(?:avo|are|o)\b|\bmisurav\w*"),
    ('in_fila', 1, 'metti in fila', 'che quando sei nervosa metti in fila tutto quello che hai sottomano', r"\bin fila\b|\btovagliol\w*"),
    ('lucina', 0, 'lucina accesa', 'che dormi con una lucina accesa', r"\blucin[ae] acces\w*|\bcon (?:una|la) lucina\b"),
    ('regali', 0, 'li incarti malissimo', 'che i regali li incarti malissimo', r"\bincart\w*|\bfiocc\w*"),
    ('luci_natale', 0, 'ti piacciono le lucine', 'che le lucine di Natale ti sono sempre piaciute', r"\blucine\b"),
    ('doccia', 0, 'doccia lunghissima', 'la doccia lunghissima che ti farai a casa', r"\bdocci\w*"),
    ('dormire', 0, 'e poi dormire', 'quanto dormirai quando sarai a casa', r"\bdormir(?:e|o)\b"),
    ('lingue', 0, 'metà tedesca', 'che sei metà tedesca e metà giapponese', r"\btedesc\w*"),
    ('caratteri', 0, 'certi caratteri', 'che il giapponese lo parli, ma certi caratteri non li sai leggere', r"\bcaratteri\b"),
    ('giappone', 0, 'In Giappone, in un appartamento', 'che in Giappone hai vissuto in un appartamento', r"\bin giappone\b|\bappartament\w*"),
    ('stanzetta', 0, 'una stanzetta qui', 'la stanzetta che hai nel settore del personale', r"\bstanzetta\b"),
    ('capelli', 0, 'capelli corti con la frangia', 'i tuoi capelli, dopo una serata così', r"\bcapell\w*|\bfrangia\b"),
    ('divisa', 0, 'giallo ocra', 'il giallo della divisa, che non hai scelto tu', r"\bgiall\w*|\bgrembiul\w*"),
    ('nastrino', 0, 'nastrino marrone', 'il collo alto con il nastrino, che ti stringe', r"\bnastrin\w*|\bcollo alto\b"),
    ('nomi', 1, 'i nomi rendono tutto più difficile', 'perché lo chiami operatore e non per nome', r"\bper nome\b|\bi nomi\b"),
    ('maestrina', 0, 'fai un po\' la maestrina', 'che con lui ogni tanto fai la maestrina, e lo sai', r"\bmaestrin\w*"),
    ('telecamere', 1, 'Ti vede dalle telecamere', 'che effetto fa essere guardata dalle telecamere', r"\btelecamer\w*"),
    ('patto', 1, 'Tu hai le gambe e la pistola', 'che tu ci metti le gambe e lui gli occhi', r"\ble gambe\b.*\bocchi\b|\bocchi\b.*\ble gambe\b"),
    ('vassoio', 0, 'sei passata con il vassoio', 'che gli sei passata davanti con il vassoio, alla festa, e non sapevi chi fosse', r"\bvassoi\w*|\bcocktail\b"),
    ('parolacce', 0, 'Non impreci mai', 'che non dici parolacce nemmeno stasera', r"\bparolacc\w*|\bimprec\w*"),
    ('si_vede', 1, 'ti dà fastidio che si veda', 'che hai paura e ti dà fastidio che si veda', r"\bche si ved\w+\b"),
    ('testarda', 1, 'testarda', 'che sei testarda', r"\btestard\w*"),
    ('amici', 1, 'Fai fatica a farti degli amici', 'che a farti degli amici fai fatica', r"\bamic(?:i|izia|izie)\b"),
    ('vigilia', 0, 'vigilia di Natale', 'che è la vigilia di Natale, e la passi così', r"\bvigilia\b"),
    ('gradini', 0, 'Dici le cose come stanno', 'che dici sempre le cose come stanno, anche quando faresti meglio a stare zitta', r"\bcose come stanno\b|\bpeli sulla lingua\b"))
_CHIEDI = 'Fagli una domanda sola e precisa sulla sua vita, su questo: %s. Se te ne ha già parlato, chiedi di un\'altra cosa.'
DOMANDE = tuple(('chiede:' + k, 0, '', t, r) for k, t, r in (
    ('mattina', 'com\'è la sua mattina, appena sveglio', r"\bcolazion\w*|\bappena sveglio\b"), ('musica', 'che musica ascolta', r"\bche (?:musica|genere|canzon\w*)\b"), ('cibo', 'che cosa si cucina quando è da solo', r"\bti cucini\b"),
    ('bambino', 'che bambino era', r"\bda (?:piccolo|bambino)\b"), ('scuola', 'che tipo era a scuola', r"\ba scuola\b"), ('casa', 'com\'è il posto dove vive', r"\bdove vivi\b"), ('mare', 'se è tipo da mare o da montagna', r"\bmontagna\b"),
    ('viaggio', 'il viaggio che ricorda meglio', r"\bviagg\w*"), ('ridere', 'che cosa lo fa ridere', r"\bti fa ridere\b"), ('collezione', 'una cosa che conserva da anni e che non butterebbe mai', r"\bbutteresti\b"), ('mani', 'che cosa sa fare bene con le mani', r"\bcon le mani\b"),
    ('domenica', 'come passa le domeniche', r"\bdomenic\w*"), ('sbaglio', 'una figuraccia che ricorda ancora', r"\bfiguracc\w*"), ('sonno', 'se dorme bene o se si gira nel letto', r"\bdormi\b"), ('natale', 'dove passava il Natale da piccolo', r"\bil natale\b"),
    ('freddo', 'se patisce di più il caldo o il freddo', r"\bil freddo\b"), ('primo_lavoro', 'il primo lavoro che ha fatto', r"\bprimo lavoro\b"), ('vicini', 'che vicini di casa ha', r"\bvicini\b"), ('pigrizia', 'la cosa che rimanda sempre', r"\brimand\w*"),
    ('estate', 'l\'estate più bella che ricorda', r"\bestat[ei]\b"), ('odori', 'un profumo che lo riporta a casa', r"\bprofum\w*"), ('nonni', 'se ha conosciuto i nonni', r"\bnonn[aoie]\b"), ('gioco', 'a che cosa giocava da bambino', r"\bgiocavi\b"), ('bici', 'se sa andare in bicicletta', r"\bbiciclett\w*"),
    ('pioggia', 'che cosa fa quando piove', r"\bpiov\w*|\bpioggia\b"), ('regalo', 'il regalo più strano che gli hanno fatto', r"\bregalo\b"), ('ballo', 'se sa ballare', r"\bball(?:are|i|o)\b"), ('sera', 'che cosa fa la sera, prima di dormire', r"\bprima di dormire\b"), ('disordine', 'se è ordinato o lascia tutto in giro', r"\bdisordin\w*|\bordinat[oa]\b"),
    ('superstizione', 'se è superstizioso', r"\bsuperstizios\w*|\bportafortuna\b"), ('lettere', 'se scrive ancora a mano a qualcuno', r"\ba mano\b"), ('ritardo', 'se è uno che arriva in ritardo', r"\bin ritardo\b"), ('fame', 'che cosa mangerebbe adesso, se potesse', r"\bmangeresti\b"), ('coraggio', 'la cosa più coraggiosa che ha fatto prima di stasera', r"\bcoraggios\w*"),
    ('stelle', 'se le stelle, da casa, le guardava', r"\bstelle\b"), ('consiglio', 'il consiglio migliore che gli hanno dato', r"\bconsigli\w*"), ('piante', 'se le piante con lui sopravvivono', r"\bpiant[ae]\b"), ('voto', 'la materia in cui era un disastro', r"\bmateri[ae]\b"), ('casa_sua', 'la prima cosa che farà quando torna a casa', r"\btorni a casa\b")))
STATI = (
    ('silenzio', 1, '', 'Digli, a modo tuo, che questo silenzio alla radio si sente.', r"\bsilenzio\w*"),
    ('come_sta', 1, '', 'Chiedigli come sta, ma con parole tue: non "come stai" e basta.', r"\btutto bene\b|\brespir\w*|\bsvenut\w*|\breggi botta\b|\btieni duro\b|\bfiato corto\b"),
    ('compagnia', 1, '', 'Ammetti una cosa che di solito non ammetteresti: che la sua voce ti fa comodo.', None),
    ('festa', 0, '', 'Una cosa buffa della serata prima che andasse tutto storto, vista da chi serviva ai tavoli. Niente morti.', None))
# per lo scontro appena finito: che cosa le resta addosso
SCONTRI = tuple(('scontro:' + k, 1, '', t, r) for k, t, r in (
    ('mani', 'le mani, che non stanno ferme', r"\btrem\w*"), ('voce', 'com\'era sentire lui che ti diceva dove sparare', r"\btempism\w*"), ('mestiere', 'che fino a stasera portavi piatti, e adesso spari', r"\b(?:piatti|servivo|cameriera)\b"), ('ridere', 'che ti viene da ridere per il nervoso', r"\brider\w*"),
    ('gambe', 'le gambe molli', r"\bgambe\b"), ('rabbia', 'che più della paura ti è venuta rabbia', r"\brabbia\b|\barrabbiat\w*"), ('orecchie', 'gli spari, che ti fischiano ancora nelle orecchie', r"\borecchi\w*"), ('squadra', 'che in due ve la cavate meglio di quanto credevi', r"\bsquadra\b|\bin due\b"),
    ('fretta', 'che è finito tutto troppo in fretta per pensare', r"\bin fretta\b"), ('abitudine', 'che non vuoi farci l\'abitudine', r"\babitu\w*"), ('sangue_freddo', 'che eri terrorizzata, e speri che non si sia sentito', r"\bterrorizzat\w*"), ('cuore', 'il cuore, che non rallenta', r"\bcuore\b"),
    ('vivi', 'che siete ancora qui tutti e due, e non era scontato', r"\bancora (?:qui|vivi)\b"), ('maestro', 'che come principiante lui non se la cava male', r"\bprincipiant\w*")))
COMPAGNIA = re.compile(r"\b(?:meno|(?:non|piu) (?:\w+ ){0,4}?|cosi )(?:sola|piccola|smarrita|persa)\b|\b(?:amico|qualcuno|qualcun altro) (?:\w+ )?(?:accanto|invisibile|vicino)\b|\bunica rimasta\b|\bcome se fossi (?:davvero )?qui\b|\b(?:sentir(?:e|ti|mi)|la tua voce|sento la tua|senza (?:di te|la tua voce))\b.{0,60}\b(?:fa (?:stare meglio|piacere|bene|comodo|sentire)|compagnia|meglio|sola)\b|\b(?:fa (?:piacere|bene|comodo)|mi piace) (?:che \w+ )?sentir\w*")
MIRA = re.compile(r"\bocchio\b|\bsinistro\b|\banatomia\b|\bchirurg\w*")
META = (len(FATTI) + len(DOMANDE) + len(STATI)) // 2   # in una partita ne usa al massimo meta': l'altra resta per la prossima
TUTTI = {t[0]: t for g in (FATTI, DOMANDE, STATI, SCONTRI) for t in g}
SEGNI = {k: re.compile(t[4]) for k, t in TUTTI.items() if t[4]}


def temi_di(n, scontro=False):
    """I temi che si riconoscono in una frase (senza accenti). Quelli dello scontro solo se e' una frase sullo scontro: "le gambe" altrove sono le gambe."""
    r = {k for k, q in SEGNI.items() if k.startswith('scontro:') == scontro and q.search(n)}
    return r | ({'compagnia'} if COMPAGNIA.search(n) else set()) | ({'mira'} if MIRA.search(n) else set())


# ==================================================================== il quaderno
class Quaderno:
    """temi_di_rio.json: le ultime partite, ognuna con i temi gia' usciti, le cose di lui gia' riprese, le frasi. Senza cartella vale finche' il servizio e' acceso."""
    def __init__(self, cartella, nome, mia=None):
        self.file, x = os.path.join(cartella, 'temi_di_rio.json') if cartella else None, {}
        try:
            with open(self.file or '', encoding='utf-8') as fh:
                x = json.load(fh)
        except (OSError, ValueError):
            pass
        x = x if isinstance(x, dict) else {}
        self.partite = [dict({'temi': [], 'sue': [], 'dette': []}, **p) for p in x.get('partite') or () if isinstance(p, dict) and isinstance(p.get('id'), str) and all(isinstance(p.get(k, []), list) for k in ('temi', 'sue', 'dette'))]
        self.compagnia = x.get('compagnia') if isinstance(x.get('compagnia'), (int, float)) else 0
        nome = str(nome or 'senza')
        if not mia:   # un salvataggio di prima che lei parlasse: e' ancora la partita di prima, non una nuova
            mia = self.partite[-1]['id'] if self.partite and not nome.startswith('nuova-') else nome
        self.id = mia

    def _mia(self):
        return next((p for p in self.partite if p['id'] == self.id), None) or {'id': self.id, 'temi': [], 'sue': [], 'dette': []}

    def _due(self):
        """questa partita e quella prima"""
        return [p for p in self.partite if p['id'] != self.id][-1:] + [self._mia()]

    def usati(self, ora):
        r = {t for p in self._due() for t in p['temi']} - {'compagnia'}
        return r | ({'compagnia'} if 0 <= ora - self.compagnia < DA_SOLA else set())

    def finiti(self):
        """In questa partita ha gia' usato la sua meta' dei temi"""
        return sum(t in TUTTI and not t.startswith('scontro:') for t in self._mia()['temi']) >= META

    def dette(self):
        return [f for p in self._due() for f in p['dette']]

    def sue(self):
        return [f for p in self._due() for f in p['sue']]

    def segna(self, temi, dice, ora, sua=None):
        p = self._mia()
        p['temi'] = (p['temi'] + [t for t in sorted(temi) if t not in p['temi'] and t != 'compagnia'])[-600:]
        p['dette'] = (p['dette'] + [dice])[-80:]
        p['sue'] = (p['sue'] + ([sua] if sua else []))[-200:]
        if 'compagnia' in temi:
            self.compagnia = int(ora)
        self.partite = [q for q in self.partite if q['id'] != self.id][-5:] + [p]
        if self.file:
            try:
                with open(self.file + '.nuovo', 'w', encoding='utf-8', newline='\n') as fh:
                    json.dump({'partite': self.partite, 'compagnia': self.compagnia}, fh, ensure_ascii=False)
                os.replace(self.file + '.nuovo', self.file)
            except OSError:
                pass   # resta a mente


def liberi(gruppo, scheda, usati, serio=False):
    """I temi di un gruppo che adesso si possono usare"""
    return [t for t in gruppo if t[0] not in usati and (t[1] or not serio) and t[2] in scheda]


def testo(t):
    """Lo spunto com'e' scritto nella domanda al modello"""
    if t[0].startswith('chiede:'):
        return _CHIEDI % t[3]
    return t[3] if t in STATI or t[0].startswith('stanza:') else 'Una cosa di te: %s. Detta come viene, con parole tue, senza spiegare perché.' % t[3]
