# La Security Room (scena 013) per il cervello di Rio: che cosa vede da ogni punto, che cosa ha imparato, quali ordini esistono.
# E' l'unico file legato alla stanza: per un'altra stanza se ne scrive uno uguale con altri dati.
# I fatti vengono da ../stanza_013/stanza.json; i numeri sono i flag del gioco. Le parole tra virgolette 'x_...' sono segni in piu'
# per cose che il gioco non registra (per esempio il rapporto LETTO).
SCENA = 13
TAPPA = 'T04'
NOME = 'Security Room'

# posizione di Rio -> vocabolario attivo nel gioco
VOCABOLARI = {'libera': 'ai_013', 'tavolo': 'os_604', 'scrivanie': 'os_607', 'armadietti': 'os_608', 'distributori': 'os_611'}
CELLE_POSTI = ('cella_1', 'cella_2', 'cella_3')   # dentro una cella il gioco usa lo stesso vocabolario della stanza libera
NOMI_LUOGO = {
    'libera': 'in piedi in mezzo alla stanza, vicino alla vetrata delle celle',
    'tavolo': 'davanti al tavolo delle guardie',
    'scrivanie': 'davanti alle scrivanie con i computer',
    'armadietti': 'davanti agli armadietti',
    'distributori': 'davanti ai distributori di bevande',
    'cella_1': 'dentro la cella 1, la prima', 'cella_2': 'dentro la cella 2, quella di mezzo, dove ti avevano chiusa', 'cella_3': 'dentro la cella 3, l\'ultima',
}
# nomi inglesi dei posti -> posizione ('' = fine scena, 'salva', 'cella_n')
POSTI = {'table': 'tavolo', 'desk': 'scrivanie', 'desks': 'scrivanie', 'lockers': 'armadietti', 'vending machines': 'distributori',
         'holding cell one': 'cella_1', 'holding cell two': 'cella_2', 'holding cell three': 'cella_3', 'save point': 'salva',
         'hallway': 'uscita', 'corridor': 'uscita', 'exit the room': 'uscita', 'leave the room': 'uscita', 'go outside': 'uscita'}
VERBI_ANDARE = {'', 'go to', 'go to the', 'walk', "let's walk", 'run', 'dash', 'go back', 'check', 'look at', 'search', 'move', 'lookat'}
# battute quando va in un posto: dalla stanza libera / da un primo piano
ANDARE = {'tavolo': (491, 491), 'scrivanie': (500, 500), 'armadietti': (794, 794), 'distributori': (985, 985),
          'cella_1': (940, 214), 'cella_2': (941, 215), 'cella_3': (942, 216), 'salva': (4479, 4479), 'uscita': (998, 499)}
GIA_QUI = {'tavolo': 495, 'scrivanie': 502, 'armadietti': 795, 'distributori': 984}
# celle: battute la prima volta, dopo, flag
CELLE = {'cella_1': ((6134, 6135), (226, 3390), 133), 'cella_2': ((9027,), (330, 3390), 134), 'cella_3': ((275,), (231, 3390), 135)}

# ordini di una parola sola, per vocabolario ('*' = ovunque): battute prima, flag, battute dopo
SEMPLICI = {
    ('ai_013', 'look around'): ((810,), None, None),
    ('ai_013', 'sit down'): ((5684,), None, None),
    ('ai_013', 'go back'): ((635,), None, None),
    ('*', 'stop'): ((977,), None, None),
    ('*', 'get up'): ((5686,), None, None),
    ('*', 'wake up'): ((628,), None, None),
    ('*', 'sit down'): ((9269,), None, None),
    ('*', 'go back'): ((801,), None, None),
    ('*', 'consultation'): ((8528,), None, None),
    ('*', 'hurry up'): ((), None, None), ('*', 'slow down'): ((), None, None),
    ('os_604', 'read the magazine'): ((3400,), 106, (3424,)),
    ('os_604', 'paper'): ((9013,), None, None),
    ('os_604', 'green book'): ((8200,), None, None), ('os_604', 'blue paper'): ((8200,), None, None), ('os_604', 'white paper'): ((8200,), None, None),
    ('os_607', 'green book'): ((8200,), None, None),
    ('os_607', 'read the notebook'): ((13036, 13037), 130, (3411,)),
    ('os_607', 'take the notebook'): ((3428,), None, None),
    ('os_607', 'turn on the pc'): ((9023, 9024), None, None),
    ('os_607', 'break the pc'): ((9405,), None, None),
    ('os_608', 'paper'): ((8200,), None, None),
    ('os_608', "read the guard's note"): ((3436,), 139, (3436,)),
    ('os_608', "take the guard's note"): ((3434,), None, None),
    ('os_608', "flip the guard's note"): ((132,), 120, (9026,)),
    ('os_608', 'look at the other side'): ((132,), 120, (9026,)),
    ('os_611', 'push the button'): ((3457,), 123, (3458,)),
    ('os_611', 'press the button'): ((3457,), 123, (3458,)),
    ('os_611', 'buy a drink'): ((3449,), None, None), ('os_611', 'buy'): ((3449,), None, None),
    ('os_611', 'drink'): ((9294,), None, None),
    ('os_611', 'hole'): ((8200,), None, None),
}
# segni nostri: ordine eseguito -> segno
SEGNI_NOSTRI = {'read + report': 'x_rapporto_letto', 'look through + report': 'x_rapporto_letto', 'check + right pc': 'x_pc_destra',
                'check + left pc': 'x_pc_sinistra', 'check + change return': 'x_resto', 'check + soda': 'x_bibite', 'check + coffee': 'x_caffe',
                'check + keyboard': 'x_tastiera', 'move + magazine': 'x_sotto_rivista', 'open + left locker.': 'x_provato_1', 'move + chair': 'x_sotto_sedie'}

# Le cose della stanza. Ogni cosa ha:
#   parole  = come la chiama l'operatore (serve a capire di che cosa parla); area = da dove si tocca (None = si vede e basta)
#   sempre  = quello che si vede da qualunque punto: NON sparisce mai, nemmeno quando ci sta davanti
#   vicino  = quello che si vede solo standoci davanti
#   dopo    = [(flag, che cosa ha gia' fatto o saputo)], prima = [(flag, che cosa non sa finche' il flag manca, la stessa cosa in due parole)]
#   'sempre' e 'vicino' stanno nelle istruzioni fisse (il modello le legge una volta sola); 'dopo' e 'prima' nel messaggio che cambia
#   dentro  = la cosa piu' grande a cui appartiene
COSE = [
    {'id': 'tavolo', 'area': 'tavolo', 'parole': r"\btavol(?:o|i|ino)\b", 'nome': 'Il tavolo delle guardie',
     'sempre': 'al centro della stanza, sotto la lampada grande: bianco, a otto lati. Sopra ci sono solo carta e bicchieri: riviste, un giornale elettronico, dei fogli, tre bicchieri. A occhio, niente che ti serva davvero.',
     'vicino': 'In mezzo al piano escono due piccoli schermi spenti con due tastierini: non sai a che cosa servano.'},
    {'id': 'rivista', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\brivist\w*|\bmagazin\w*", 'nome': 'Le riviste, sul tavolo',
     'sempre': 'tre, una sull\'altra. Quella sopra ha la copertina verde: è una rivista di spettacolo famosa, ogni tanto la leggi.',
     'dopo': [(106, 'L\'hai già letta: questo mese parla dei chip da collezione.'), ('x_sotto_rivista', 'Hai già guardato anche sotto: niente.')],
     'prima': [(106, 'Di che cosa parli questo mese non lo sai: non l\'hai ancora aperta.', 'la rivista'), ('x_sotto_rivista', 'Sotto non ci hai ancora guardato.', 'sotto le riviste')]},
    {'id': 'giornale', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\bgiornal\w*|\bquotidian\w*", 'nome': 'Il giornale elettronico, sul tavolo',
     'sempre': 'un foglio azzurro acceso, in fondo a sinistra: è il giornale di oggi.',
     'dopo': [(102, 'L\'hai già letto: la festa di stasera era la grande notizia. Domani sarà di nuovo in prima pagina, ma per altro.'), ('x_giornale_2', 'Dice anche che la popolarità del premier Takayama è in forte calo.')],
     'prima': [(102, 'Non l\'hai ancora letto: che cosa dice non lo sai.', 'il giornale')]},
    {'id': 'rapporto', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\brapport[oi]\b|\bfogli\b|\bfogl[ie]tti\b|\bdocument\w*|\bverbal\w*|\bcart[ae] bianch\w*", 'nome': 'I fogli, sul tavolo',
     'sempre': 'tre fogli bianchi con righe rosse, a sinistra: un rapporto delle guardie di sicurezza.',
     'dopo': [('x_rapporto_letto', 'L\'hai già letto: raccomanda alle guardie di comportarsi bene, perché alla festa ci sono dei VIP. Trattate come alle elementari, secondo te.')],
     'prima': [('x_rapporto_letto', 'Non l\'hai ancora letto: che cosa dice non lo sai.', 'i fogli del rapporto')]},
    {'id': 'bicchiere', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\bbicchier\w*", 'nome': 'I bicchieri, sul tavolo',
     'sempre': 'tre, di carta, bianchi e blu: vengono dal distributore. Di chi fossero non lo sai.',
     'vicino': 'Quello in fondo a destra è vuoto; negli altri due c\'è un fondo scuro, forse caffè.'},
    {'id': 'sedie', 'area': 'tavolo', 'parole': r"\bsedi[ea]\w*|\bpoltron\w*|\bsgabell\w*", 'nome': 'Le sedie',
     'sempre': 'quattro poltroncine girevoli bianche e blu intorno al tavolo, e tre sedie girevoli alle scrivanie, una per postazione. Normali, si spostano; spostarle non serve a niente.',
     'dopo': [('x_sotto_sedie', 'Sotto quelle del tavolo hai già guardato: niente.')]},
    {'id': 'scrivanie', 'area': 'scrivanie', 'parole': r"\bscrivani\w*|\bpostazion\w*|\bcassett[oi]\b", 'nome': 'Le scrivanie (non sono il tavolo)',
     'sempre': 'contro la parete: tre postazioni in fila con il bordo giallo, ognuna con il suo computer e la sua sedia. Su quella di mezzo c\'è un quaderno verde. Cassetti non ce ne sono.'},
    {'id': 'computer', 'area': 'scrivanie', 'dentro': 'scrivanie', 'parole': r"\bcomputer\b|\bpc\b|\bpici\b|\bschermi?\b|\bterminal\w*|\btastier\w*|\btast[oi]\b", 'nome': 'I computer, sulle scrivanie',
     'sempre': 'tre, uno al centro, uno a destra, uno a sinistra. Schermi spenti, nessuna lucina: hanno l\'aria di essere rotti. I tasti sono incassati nel piano, non si staccano. Tu di computer non capisci niente, e quelle macchine può comandarle solo un operatore.',
     'dopo': [(131, 'Quello al centro l\'hai già guardato: è rotto.'), ('x_pc_destra', 'Quello a destra l\'hai già guardato: sembra rotto.'), ('x_pc_sinistra', 'Quello a sinistra l\'hai già guardato: completamente distrutto.')]},
    {'id': 'quaderno', 'area': 'scrivanie', 'dentro': 'scrivanie', 'parole': r"\bquadern\w*|\bdiari\w*|\btaccuin\w*|\bagend\w*", 'nome': 'Il quaderno, sulla scrivania di mezzo',
     'sempre': 'verde, con l\'etichetta gialla: il quaderno di una guardia, una specie di diario.',
     'dopo': [(130, 'L\'hai già letto: di quale guardia sia non c\'è scritto, e non lo sai; non è firmato. Scrive due volte di te. Alle 12 "conosciuta una ragazza carina di nome Rio", alle 15 "incontrata in corridoio quella bellezza di Rio". Ti ha messa a disagio e un po\' ti ha fatto ridere.')],
     'prima': [(130, 'Non l\'hai ancora letto: che cosa ci sia scritto non lo sai.', 'il quaderno')]},
    {'id': 'armadietti', 'area': 'armadietti', 'parole': r"\barmadi\w*|\blucin\w*|\bserratur\w*|\blucchett\w*", 'nome': 'Gli armadietti',
     'sempre': 'quattro, grigi, a muro, accanto alla porta del corridoio. Luce rossa vuol dire chiuso a chiave, luce verde aperto; le serrature le comanda solo l\'operatore dal suo pannello. Contando da sinistra: '
               'il SECONDO, luce verde, te l\'ha sbloccato l\'operatore all\'inizio: lì hai preso la pistola, adesso è vuoto. Il QUARTO, l\'ultimo, vicino alle scrivanie, luce verde, l\'hai già aperto tu appena uscita dalla cella: vuoto. Il PRIMO ha un foglio attaccato.',
     'vicino': 'Sul terzo c\'è un piccolo adesivo colorato.',
     'dopo': [(126, 'Il TERZO, luce verde, l\'hai già controllato: niente di utile.'), (101, 'Il PRIMO te l\'ha sbloccato l\'operatore, luce verde: dentro c\'era un chip e l\'hai preso; ora è vuoto.')],
     'prima': [(126, 'Il TERZO ha la luce verde, è aperto, ma non ci hai ancora guardato dentro.', 'dentro il terzo armadietto')]},
    {'id': 'appunto', 'area': 'armadietti', 'dentro': 'armadietti', 'parole': r"\bappunt[oi]\b|\bbigliett\w*|\bfoglio\b|\bnota\b|\bfogliett\w*", 'nome': 'Il foglio attaccato al primo armadietto',
     'sempre': 'un appunto di una guardia, scritto a mano.',
     'vicino': 'La calligrafia è pessima.',
     'dopo': [(139, 'Hai già provato a leggerlo: è scritto troppo male, non si capisce niente. L\'operatore può provare ad analizzarlo dal suo monitor.'), (120, 'L\'hai già girato: dietro è bianco, non c\'è scritto niente.')],
     'prima': [(139, 'Non hai ancora provato a leggerlo: che cosa dice non lo sai.', 'il foglio sul primo armadietto')]},
    {'id': 'distributori', 'area': 'distributori', 'parole': r"\bdistributor\w*|\bmacchinett\w*|\bmacchin[ae]\b|\bbibit\w*|\bsucch?[oi]\w*|\bcaffe\b|\blattin\w*|\bbevand\w*|\bmonet[ae]\w*", 'nome': 'I distributori',
     'sempre': 'sulla parete opposta alle scrivanie: due macchine della JSL, accese. Quella a sinistra ha un pannello con le foglie verdi, quella a destra uno con i chicchi di caffè. Succhi e caffè, tutto sintetico. Lì accanto, una specie di cestino. Tu non hai un soldo, quindi non puoi comprare niente.',
     'dopo': [('x_bibite', 'Hai già guardato le bibite: è TUTTO ESAURITO, resta solo il succo di prugna.'), (123, 'Hai già premuto un pulsante: senza soldi non esce niente.'), (128, 'Hai già guardato sotto le macchine: solo polvere.'), ('x_resto', 'Hai già guardato lo sportellino del resto: niente.')],
     'prima': [('x_bibite', 'Che cosa sia rimasto e che cosa sia esaurito non l\'hai guardato.', 'che bibite siano rimaste'), (128, 'Sotto non ci hai ancora guardato.', 'sotto i distributori')]},
    {'id': 'sportelli', 'area': 'distributori', 'dentro': 'distributori', 'parole': r"\bsportell\w*|\bresto\b", 'nome': 'Gli sportelli dei distributori',
     'sempre': 'in basso, quattro, due per macchina: è da lì che esce la roba.',
     'dopo': [(117, 'Il primo da sinistra l\'hai già aperto: vuoto.'), (118, 'Il secondo da sinistra l\'hai già aperto: vuoto.'), (216, 'Il secondo da destra l\'hai già aperto: c\'era un pezzo di carta con scritto "prova microfono", l\'hai preso.'), (122, 'L\'ultimo a destra l\'hai già aperto: vuoto.')],
     'prima': [((117, 118, 216, 122), 'Dentro non ci hai ancora guardato.', 'negli sportelli dei distributori')]},
    {'id': 'celle', 'area': None, 'parole': r"\bcell?[ae]\b|\bprigion\w*|\bgabbi\w*|\bvetrat\w*", 'nome': 'Le celle',
     'sempre': 'tre, piccole, in fila dietro la vetrata con le tendine; la porta per andarci è aperta. Dentro: pavimento a doghe e una panca di metallo forato. Niente letto, coperte, lavandino o bagno. La tua era la 2, quella di mezzo: ci sei rimasta chiusa più di un\'ora e l\'hai controllata in ogni angolo, è vuota.',
     'dopo': [(133, 'Nella 1 sei già entrata: per terra c\'era una capsula curativa e l\'hai presa. Altro non c\'era.'), (135, 'Nella 3 sei già entrata: vuota.')],
     'prima': [(133, 'Nella 1 non sei ancora entrata: che cosa ci sia non lo sai.', 'dentro la cella 1'), (135, 'Nella 3 non sei ancora entrata: che cosa ci sia non lo sai.', 'dentro la cella 3')]},
    {'id': 'salvataggio', 'area': None, 'parole': r"\bsalvataggi\w*|\bcolonnin\w*|\banell\w*|\bsave ?point\b", 'nome': 'Il punto di salvataggio',
     'sempre': 'nell\'angolo vicino ai distributori: una colonnina con un anello di luce blu e uno schermo azzurro acceso.'},
    {'id': 'porta', 'area': None, 'parole': r"\bport[ae]\b|\buscit[ae]\b|\bcorridoi\w*|\bfinestr\w*", 'nome': 'La porta del corridoio',
     'sempre': 'di metallo, chiusa ma non a chiave, luce verde. È l\'unica uscita: dà sul corridoio della sezione ospiti. Che cosa ci sia fuori adesso non lo sai. Finestre non ne vedi.'},
    {'id': 'resto', 'area': None, 'parole': r"\blampad\w*|\bluc[ei]\b|\bbocchett\w*|\briquadr\w*|\bdisplay\b|\bparet[ei]\b|\bpaviment\w*|\bsoffitt\w*|\bcestin\w*", 'nome': 'Il resto',
     'sempre': 'la lampada grande sta sopra il tavolo, tutto il resto è in penombra. Pareti e pavimento grigi, bocchette dell\'aria sul soffitto, sulla parete dei distributori un riquadro con un piccolo display bianco che non sai che cosa sia. Nella stanza ci sei solo tu: nessun altro, né vivo né morto.'},
]

# ordini che il modello puo' scegliere: etichetta italiana -> (posizione necessaria, ordine nel formato del gioco)
AZIONI = {
    'vai al tavolo': (None, 'Table'), 'vai alle scrivanie': (None, 'Desk'), 'vai agli armadietti': (None, 'Lockers'), 'vai ai distributori': (None, 'Vending machines'),
    'controlla la cella 1': (None, 'holding cell One'), 'controlla la cella 2': (None, 'holding cell Two'), 'controlla la cella 3': (None, 'holding cell Three'),
    'vai al punto di salvataggio': (None, 'Save point'), 'esci nel corridoio': (None, 'Leave the room'), 'curati con la capsula': (None, 'Recover'), 'vai in mezzo alla stanza': (None, 'Go back'),
    'guarda la rivista': ('tavolo', 'Check + Magazine'), 'leggi la rivista': ('tavolo', 'Read the magazine'), 'prendi la rivista': ('tavolo', 'Take + Magazine'), 'guarda sotto la rivista': ('tavolo', 'Move + Magazine'),
    'guarda il giornale': ('tavolo', 'Check + Newspaper'), 'leggi il giornale': ('tavolo', 'Read + Newspaper'), 'prendi il giornale': ('tavolo', 'Take + Newspaper'),
    'guarda i fogli del rapporto': ('tavolo', 'Check + Report'), 'leggi il rapporto': ('tavolo', 'Read + Report'), 'prendi il rapporto': ('tavolo', 'Take + Report'),
    'guarda il bicchiere': ('tavolo', 'Check + Paper cup'), 'bevi dal bicchiere': ('tavolo', 'Use + Paper cup'), 'prendi il bicchiere': ('tavolo', 'Take + Paper cup'),
    'guarda sotto le sedie del tavolo': ('tavolo', 'Move + Chair'), 'siediti al tavolo': ('tavolo', 'sit down'), 'spara a una sedia': ('tavolo', 'Shoot + Chair'),
    'guarda il computer al centro': ('scrivanie', 'Check + center PC'), 'guarda il computer a destra': ('scrivanie', 'Check + right PC'), 'guarda il computer a sinistra': ('scrivanie', 'Check + left PC'),
    'accendi il computer': ('scrivanie', 'Turn on the PC'), 'guarda la tastiera': ('scrivanie', 'Check + Keyboard'),
    'guarda il quaderno': ('scrivanie', 'Check + Notebook'), 'leggi il quaderno': ('scrivanie', 'Read the notebook'), 'prendi il quaderno': ('scrivanie', 'Take the notebook'),
    'apri il primo armadietto da sinistra': ('armadietti', 'open + left locker.'), 'apri il secondo armadietto da sinistra': ('armadietti', 'open + second locker from the left.'),
    'apri il terzo armadietto da sinistra': ('armadietti', 'open + second locker from the right.'), 'apri l\'ultimo armadietto a destra': ('armadietti', 'open + right locker'),
    'nasconditi in un armadietto': ('armadietti', 'hide in + right locker'), 'spara all\'armadietto chiuso': ('armadietti', 'shoot + left locker.'),
    'guarda l\'appunto della guardia': ('armadietti', "Check + guard's note"), 'leggi l\'appunto della guardia': ('armadietti', "read the guard's note"),
    'gira l\'appunto della guardia': ('armadietti', "Flip the guard's note"), 'prendi l\'appunto della guardia': ('armadietti', "take the guard's note"),
    'guarda le bibite': ('distributori', 'check + soda'), 'guarda il caffè': ('distributori', 'check + Coffee'), 'compra da bere': ('distributori', 'buy a drink'), 'premi un pulsante': ('distributori', 'Press the button'),
    'guarda nel primo sportello da sinistra': ('distributori', 'check + left dispenser.'), 'guarda nel secondo sportello da sinistra': ('distributori', 'check + second dispenser from the left.'),
    'guarda nel terzo sportello da sinistra': ('distributori', 'check + second dispenser from the right.'), 'guarda nell\'ultimo sportello a destra': ('distributori', 'check + right dispenser'),
    'guarda sotto i distributori': ('distributori', 'check + Under the vending machine'), 'guarda lo sportellino del resto': ('distributori', 'check + Change return'), 'spara al distributore': ('distributori', 'shoot + left dispenser.'),
}
# di che cosa parla ogni ordine, e con quale verbo: serve al programma per correggere "leggi" scambiato per "prendi" e simili
def _verbo(e):
    v = e.split()[0]
    return 'sotto' if v == 'guarda' and ' sotto ' in e else {'controlla': 'guarda', 'vai': 'vai', 'torna': 'torna', 'esci': 'esci'}.get(v, v)
def _cosa(e):
    for k, p in (('rivista', 'rivista'), ('giornale', 'giornale'), ('rapporto', 'rapporto'), ('bicchiere', 'bicchiere'), ('sedie', 'sedie'), ('siediti', 'sedie'), ('computer', 'computer'), ('tastiera', 'computer'), ('quaderno', 'quaderno'), ('appunto', 'appunto'), ('sportell', 'sportelli'),
                 ('armadiett', 'armadietti'), ('distributor', 'distributori'), ('bibite', 'distributori'), ('caff', 'distributori'), ('compra', 'distributori'), ('pulsante', 'distributori'), ('tavolo', 'tavolo'), ('scrivanie', 'scrivanie'), ('cella', 'celle'), ('salvataggio', 'salvataggio'), ('corridoio', 'porta')):
        if k in e:
            return p
    return None
ORDINE_DI = {e: (_cosa(e), _verbo(e)) for e in AZIONI}
FEMMINILI = {'rivista', 'sedie', 'celle', 'scrivanie', 'porta'}
LEGGIBILI = {'rivista': 106, 'giornale': 102, 'rapporto': 'x_rapporto_letto', 'quaderno': 130, 'appunto': 139}   # cose scritte -> flag "letto"
POSTO_ORDINE = {'tavolo': 'Table', 'scrivanie': 'Desk', 'armadietti': 'Lockers', 'distributori': 'Vending machines'}
# come si chiamano i posti dove si puo' andare, per "torna verso il tavolo", "avvicinati alle scrivanie"...
POSTI_ITALIANI = [(r"tavol\w*", 'Table'), (r"scrivani\w*|postazion\w*|computer|pc", 'Desk'), (r"armadiett\w*|armadi\b", 'Lockers'), (r"distributor\w*|macchinett\w*(?: del caffe| delle bibite)?|macchin[ae] del caffe|bending machine", 'Vending machines'),
                  (r"(?:cella (?:1|uno|numero uno)|prima cella)", 'holding cell One'), (r"(?:cella (?:2|due|numero due)|seconda cella|tua cella|cella di mezzo|cella dov' eri\w*(?: chiusa)?)", 'holding cell Two'), (r"(?:cella (?:3|tre|numero tre)|terza cella|ultima cella)", 'holding cell Three'),
                  (r"(?:punto di )?salvataggio|colonnina|save point", 'Save point')]
# curarsi, come nel gioco (entry_013.cb): con almeno una capsula "Si'.", la capsula se ne va e la vita sale di 600 fino a 1000; senza, 8664
CURA = {'recover', 'use a heal capsule'}
# posti dove c'e' ancora da guardare: cosa -> (flag che dicono "visto tutto", parole che indicano la parte che conosce gia')
NON_VISTI = {'celle': ((133, 135), r"\bmia\b|\bdue\b|\bseconda\b|\bdi mezzo\b"), 'armadietti': ((126,), r"\bsecondo\b|\bquarto\b|\bultimo\b"), 'sportelli': ((117, 118, 216, 122), r"\bprimo\b|\bsecondo\b|\bultimo\b")}
# parole speciali: valgono solo se trovate (flag); qui se ne puo' trovare una
PAROLE_SPECIALI = {'microphone check': 216, 'sexy pose': None, 'camera check': None, 'catergory game': None, 'break time': None, 'zoom in': None, 'she sells': None}
