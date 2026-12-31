# GENERATO da strumenti/lingua.py: si cambia cervello/scena_013.py o lingue/en/
import re
_VERBI = (('go to', 'vai'), ('go back', 'torna'), ('go out', 'esci'), ('heal', 'curati'), ('look under', 'sotto'), ('look', 'guarda'), ('check', 'guarda'), ('read', 'leggi'), ('take', 'prendi'), ('open', 'apri'), ('turn on', 'accendi'), ('turn over', 'gira'), ('drink', 'bevi'), ('sit', 'siediti'), ('shoot', 'spara'), ('hide', 'nasconditi'), ('buy', 'compra'), ('press', 'premi'))   # i verbi interni restano in italiano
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
    'libera': 'standing in the middle of the room, near the glass wall of the cells',
    'tavolo': "in front of the guards' table",
    'scrivanie': 'in front of the desks with the computers',
    'armadietti': 'in front of the lockers',
    'distributori': 'in front of the vending machines',
    'cella_1': 'inside holding cell one, the first one', 'cella_2': 'inside holding cell two, the middle one, where they had you locked up', 'cella_3': 'inside holding cell three, the last one',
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
    {'id': 'tavolo', 'area': 'tavolo', 'parole': r"\btables?\b", 'nome': "The guards' table",
     'sempre': 'in the middle of the room, under the big lamp: white, eight-sided. There\'s nothing on it but paper and cups: magazines, an electronic newspaper, some papers, three cups. At a glance, nothing you really need.',
     'vicino': 'Two small dark screens with two little keypads come up out of the middle of the tabletop: you don\'t know what they\'re for.'},
    {'id': 'rivista', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\bmagazines?\b", 'nome': 'The magazines, on the table',
     'sempre': 'three of them, one on top of the other. The top one has a green cover: it\'s a famous entertainment magazine, you read it now and then.',
     'dopo': [(106, 'You\'ve already read it: this month it\'s about collectible chips.'), ('x_sotto_rivista', 'You\'ve already looked underneath too: nothing.')],
     'prima': [(106, 'What it\'s about this month you don\'t know: you haven\'t opened it yet.', 'the magazine'), ('x_sotto_rivista', 'You haven\'t looked underneath yet.', 'under the magazines')]},
    {'id': 'giornale', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\bnews ?papers?\b|\be ?papers?\b|\belectronic papers?\b|\bthe news\b", 'nome': 'The electronic newspaper, on the table',
     'sempre': 'a glowing light-blue sheet, at the back on the left: it\'s today\'s paper.',
     'dopo': [(102, 'You\'ve already read it: tonight\'s party was the big story. Tomorrow it\'ll be on the front page again, but for a different reason.'), ('x_giornale_2', 'It also says Prime Minister Takayama\'s popularity is dropping fast.')],
     'prima': [(102, 'You haven\'t read it yet: what it says you don\'t know.', 'the newspaper')]},
    {'id': 'rapporto', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\breports?\b|\bpapers\b|\bpages\b|\bsheets\b(?! of metal)|\bdocuments?\b|\bwhite papers?\b", 'nome': 'The papers, on the table',
     'sempre': 'three white sheets with red lines, on the left: a report from the security guards.',
     'dopo': [('x_rapporto_letto', 'You\'ve already read it: it tells the guards to behave themselves, because there are VIPs at the party. Like they\'re in grade school, if anyone asked you.')],
     'prima': [('x_rapporto_letto', 'You haven\'t read it yet: what it says you don\'t know.', 'the pages of the report')]},
    {'id': 'bicchiere', 'area': 'tavolo', 'dentro': 'tavolo', 'parole': r"\bcups?\b|\bmugs?\b", 'nome': 'The paper cups, on the table',
     'sempre': 'three, made of paper, blue and white: they come from the vending machine. Whose they were you don\'t know.',
     'vicino': 'The one at the back on the right is empty; in the other two there\'s something dark at the bottom, maybe coffee.'},
    {'id': 'sedie', 'area': 'tavolo', 'parole': r"\b(?:arm ?)?chairs?\b|(?<!a )\bseats?\b|\bstools?\b", 'nome': 'The chairs',
     'sempre': 'four blue and white swivel chairs around the table, and three swivel chairs at the desks, one for each station. Ordinary, they can be moved; moving them does no good.',
     'dopo': [('x_sotto_sedie', 'You\'ve already looked under the ones at the table: nothing.')]},
    {'id': 'scrivanie', 'area': 'scrivanie', 'parole': r"\bdesks?\b|\bwork ?stations?\b|\bdrawers?\b", 'nome': 'The desks (not the table)',
     'sempre': 'against the wall: three stations in a row with a yellow edge, each with its own computer and chair. On the middle one there\'s a green notebook. There are no drawers.'},
    {'id': 'computer', 'area': 'scrivanie', 'dentro': 'scrivanie', 'parole': r"\bcomputers?\b|\bpcs?\b|\bp c\b|\bscreens?\b|\bmonitors?\b|\bterminals?\b|\bkey ?boards?\b|\bkeys\b", 'nome': 'The PCs, on the desks',
     'sempre': 'three, one in the center, one on the right, one on the left. The screens are off, not a single light on: they look broken. The keys are built into the desktop, they don\'t come off. You don\'t know a thing about computers, and only an operator can control those machines.',
     'dopo': [(131, 'You\'ve already looked at the center one: it\'s broken.'), ('x_pc_destra', 'You\'ve already looked at the one on the right: it looks broken.'), ('x_pc_sinistra', 'You\'ve already looked at the one on the left: completely destroyed.')]},
    {'id': 'quaderno', 'area': 'scrivanie', 'dentro': 'scrivanie', 'parole': r"\bnote ?books?\b|\bdiar(?:y|ies)\b|\bjournals?\b|\blog ?books?\b|\bgreen book\b", 'nome': 'The notebook, on the middle desk',
     'sempre': 'green, with a yellow label: a guard\'s notebook, a kind of diary.',
     'dopo': [(130, 'You\'ve already read it: it doesn\'t say which guard it belongs to, and you don\'t know; it isn\'t signed. It mentions you twice. At 12, "met a cute girl named Rio", at 3 "ran into that beauty Rio in the hallway". It made you uncomfortable and it kind of made you laugh.')],
     'prima': [(130, 'You haven\'t read it yet: what\'s written in it you don\'t know.', 'the notebook')]},
    {'id': 'armadietti', 'area': 'armadietti', 'parole': r"\blockers?\b|\bcabinets?\b|\blittle lights?\b|\b(?:pad ?)?locks?\b(?! (?:me|you|it|the)\b)", 'nome': 'The lockers',
     'sempre': 'four, gray, built into the wall, next to the hallway door. A red light means locked, a green light means open; only the operator controls the locks, from their panel. Counting from the left: '
               'the SECOND, green light, the operator unlocked for you at the start: that\'s where you got the gun, and now it\'s empty. The FOURTH, the last one, near the desks, green light, you already opened yourself as soon as you got out of the cell: empty. The FIRST has a piece of paper stuck to it.',
     'vicino': 'On the third there\'s a small colored sticker.',
     'dopo': [(126, 'The THIRD, green light, you\'ve already checked: nothing useful.'), (101, 'The FIRST was unlocked for you by the operator, green light: there was a chip inside and you took it; now it\'s empty.')],
     'prima': [(126, 'The THIRD has a green light, it\'s open, but you haven\'t looked inside yet.', 'inside the third locker')]},
    {'id': 'appunto', 'area': 'armadietti', 'dentro': 'armadietti', 'parole': r"\bnotes?\b|\bmemos?\b|\b(?:piece|sheet|scrap) of paper\b|\bpaper on the (?:first |left )?locker\b|\bmessage\b|\bletter\b", 'nome': 'The note stuck to the first locker',
     'sempre': 'a guard\'s note, written by hand.',
     'vicino': 'The handwriting is awful.',
     'dopo': [(139, 'You\'ve already tried to read it: the writing is too messy, you can\'t make out a thing. The operator can try analyzing it from their monitor.'), (120, 'You\'ve already turned it over: the back is blank, there\'s nothing written on it.')],
     'prima': [(139, 'You haven\'t tried to read it yet: what it says you don\'t know.', 'the note on the first locker')]},
    {'id': 'distributori', 'area': 'distributori', 'parole': r"\b(?:vending |drinks? |soda |coffee )?machines?\b|\bsodas?\b|\bdrinks\b|\bjuices?\b|\bcoffee\b|\bcans\b|\bbeverages?\b|\bcoins?\b", 'nome': 'The vending machines',
     'sempre': 'on the wall across from the desks: two JSL machines, both on. The left one has a panel with green leaves, the right one a panel with coffee beans. Juice and coffee, all synthetic. Next to them, some kind of trash can. You don\'t have a dime on you, so you can\'t buy anything.',
     'dopo': [('x_bibite', 'You\'ve already looked at the drinks: EVERYTHING IS SOLD OUT, there\'s only prune juice left.'), (123, 'You\'ve already pressed a button: without money nothing comes out.'), (128, 'You\'ve already looked under the machines: just dust.'), ('x_resto', 'You\'ve already looked in the change return: nothing.')],
     'prima': [('x_bibite', 'You haven\'t looked at what\'s left and what\'s sold out.', 'which drinks are left'), (128, 'You haven\'t looked underneath yet.', 'under the vending machines')]},
    {'id': 'sportelli', 'area': 'distributori', 'dentro': 'distributori', 'parole': r"\bdispensers?\b|\bslots?\b|\bflaps?\b|\bcompartments?\b|\bchange (?:return|tray)\b|\bthe change\b", 'nome': 'The dispensers on the vending machines',
     'sempre': 'at the bottom, four of them, two per machine: that\'s where the stuff comes out.',
     'dopo': [(117, 'You\'ve already opened the first from the left: empty.'), (118, 'You\'ve already opened the second from the left: empty.'), (216, 'You\'ve already opened the second from the right: there was a piece of paper that said "microphone check", and you took it.'), (122, 'You\'ve already opened the last one on the right: empty.')],
     'prima': [((117, 118, 216, 122), 'You haven\'t looked inside them yet.', 'in the dispensers on the vending machines')]},
    {'id': 'celle', 'area': None, 'parole': r"\bcells?\b(?! ?phones?\b)|\bprison\b|\bjail\b|\bcages?\b|\bglass (?:wall|partition)\b", 'nome': 'The holding cells',
     'sempre': 'three, small, in a row behind the glass wall with the blinds; the door to them is open. Inside: a slatted floor and a perforated metal bench. No bed, blankets, sink or toilet. Yours was cell two, the middle one: you were locked in there for more than an hour and you checked every corner of it, it\'s empty.',
     'dopo': [(133, 'You\'ve already been in cell one: there was a heal capsule on the floor and you took it. There was nothing else.'), (135, 'You\'ve already been in cell three: empty.')],
     'prima': [(133, 'You haven\'t been in cell one yet: what\'s in there you don\'t know.', 'inside cell one'), (135, 'You haven\'t been in cell three yet: what\'s in there you don\'t know.', 'inside cell three')]},
    {'id': 'salvataggio', 'area': None, 'parole': r"\bsav(?:e|ing) ?(?:points?|stations?)\b|\bblue ring\b|\bkiosk\b", 'nome': 'The save point',
     'sempre': 'in the corner near the vending machines: a small column with a ring of blue light and a glowing light-blue screen.'},
    {'id': 'porta', 'area': None, 'parole': r"\bdoors?\b|\bexits?\b|\bway out\b|\bhall ?ways?\b|\bcorridors?\b|\bwindows?\b", 'nome': 'The hallway door',
     'sempre': 'metal, closed but not locked, green light. It\'s the only way out: it leads to the hallway of the guest section. What\'s out there now you don\'t know. You don\'t see any windows.'},
    {'id': 'resto', 'area': None, 'parole': r"\blamps?\b|\blights?\b|\bvents?\b|\bpanels?\b|\bdisplays?\b|\bwalls?\b|\bfloors?\b|\bceilings?\b|\btrash cans?\b|\bwaste ?baskets?\b", 'nome': 'The rest',
     'sempre': 'the big lamp is over the table, everything else is in half-darkness. Gray walls and floor, air vents on the ceiling, and on the vending machine wall a panel with a small white display, and you don\'t know what it is. You\'re the only one in the room: nobody else, dead or alive.'},
]

# ordini che il modello puo' scegliere: etichetta italiana -> (posizione necessaria, ordine nel formato del gioco)
AZIONI = {
    'go to the table': (None, 'Table'), 'go to the desks': (None, 'Desk'), 'go to the lockers': (None, 'Lockers'), 'go to the vending machines': (None, 'Vending machines'),
    'check cell one': (None, 'holding cell One'), 'check cell two': (None, 'holding cell Two'), 'check cell three': (None, 'holding cell Three'),
    'go to the save point': (None, 'Save point'), 'go out to the hallway': (None, 'Leave the room'), 'heal with the capsule': (None, 'Recover'), 'go to the middle of the room': (None, 'Go back'),
    'look at the magazine': ('tavolo', 'Check + Magazine'), 'read the magazine': ('tavolo', 'Read the magazine'), 'take the magazine': ('tavolo', 'Take + Magazine'), 'look under the magazine': ('tavolo', 'Move + Magazine'),
    'look at the newspaper': ('tavolo', 'Check + Newspaper'), 'read the newspaper': ('tavolo', 'Read + Newspaper'), 'take the newspaper': ('tavolo', 'Take + Newspaper'),
    'look at the pages of the report': ('tavolo', 'Check + Report'), 'read the report': ('tavolo', 'Read + Report'), 'take the report': ('tavolo', 'Take + Report'),
    'look at the paper cup': ('tavolo', 'Check + Paper cup'), 'drink from the paper cup': ('tavolo', 'Use + Paper cup'), 'take the paper cup': ('tavolo', 'Take + Paper cup'),
    'look under the chairs at the table': ('tavolo', 'Move + Chair'), 'sit down at the table': ('tavolo', 'sit down'), 'shoot a chair': ('tavolo', 'Shoot + Chair'),
    'look at the computer in the middle': ('scrivanie', 'Check + center PC'), 'look at the computer on the right': ('scrivanie', 'Check + right PC'), 'look at the computer on the left': ('scrivanie', 'Check + left PC'),
    'turn on the computer': ('scrivanie', 'Turn on the PC'), 'look at the keyboard': ('scrivanie', 'Check + Keyboard'),
    'look at the notebook': ('scrivanie', 'Check + Notebook'), 'read the notebook': ('scrivanie', 'Read the notebook'), 'take the notebook': ('scrivanie', 'Take the notebook'),
    'open the first locker from the left': ('armadietti', 'open + left locker.'), 'open the second locker from the left': ('armadietti', 'open + second locker from the left.'),
    'open the third locker from the left': ('armadietti', 'open + second locker from the right.'), 'open the last locker on the right': ('armadietti', 'open + right locker'),
    'hide in a locker': ('armadietti', 'hide in + right locker'), 'shoot the locked locker': ('armadietti', 'shoot + left locker.'),
    "look at the guard's note": ('armadietti', "Check + guard's note"), "read the guard's note": ('armadietti', "read the guard's note"),
    "turn over the guard's note": ('armadietti', "Flip the guard's note"), "take the guard's note": ('armadietti', "take the guard's note"),
    'look at the soda': ('distributori', 'check + soda'), 'look at the coffee': ('distributori', 'check + Coffee'), 'buy a drink': ('distributori', 'buy a drink'), 'press a button': ('distributori', 'Press the button'),
    'look in the first dispenser from the left': ('distributori', 'check + left dispenser.'), 'look in the second dispenser from the left': ('distributori', 'check + second dispenser from the left.'),
    'look in the third dispenser from the left': ('distributori', 'check + second dispenser from the right.'), 'look in the last dispenser on the right': ('distributori', 'check + right dispenser'),
    'look under the vending machines': ('distributori', 'check + Under the vending machine'), 'look at the change return': ('distributori', 'check + Change return'), 'shoot the vending machine': ('distributori', 'shoot + left dispenser.'),
}
# di che cosa parla ogni ordine, e con quale verbo: serve al programma per correggere "leggi" scambiato per "prendi" e simili
def _verbo(e):
    return next((v for k, v in _VERBI if e.startswith(k)), e.split()[0])
def _cosa(e):
    for k, p in (('magazine', 'rivista'), ('newspaper', 'giornale'), ('report', 'rapporto'), ('cup', 'bicchiere'), ('chair', 'sedie'), ('sit down', 'sedie'), ('computer', 'computer'), ('keyboard', 'computer'), ('notebook', 'quaderno'), ('note', 'appunto'), ('dispenser', 'sportelli'), ('change return', 'sportelli'),
                 ('locker', 'armadietti'), ('vending', 'distributori'), ('soda', 'distributori'), ('coffee', 'distributori'), ('buy', 'distributori'), ('button', 'distributori'), ('table', 'tavolo'), ('desk', 'scrivanie'), ('cell', 'celle'), ('save point', 'salvataggio'), ('hallway', 'porta')):
        if k in e:
            return p
    return None
ORDINE_DI = {e: (_cosa(e), _verbo(e)) for e in AZIONI}
FEMMINILI = {'rivista', 'sedie', 'celle', 'scrivanie', 'porta'}
LEGGIBILI = {'rivista': 106, 'giornale': 102, 'rapporto': 'x_rapporto_letto', 'quaderno': 130, 'appunto': 139}   # cose scritte -> flag "letto"
POSTO_ORDINE = {'tavolo': 'Table', 'scrivanie': 'Desk', 'armadietti': 'Lockers', 'distributori': 'Vending machines'}
# come si chiamano i posti dove si puo' andare, per "torna verso il tavolo", "avvicinati alle scrivanie"...
POSTI_ITALIANI = [(r"(?:guards? (?:s )?)?tables?", 'Table'), (r"desks?|work ?stations?|computers?|pcs?", 'Desk'), (r"lockers?|cabinets?", 'Lockers'), (r"(?:vending |drinks? |soda |coffee )machines?|dispensers?|bending machines?", 'Vending machines'),
                  (r"(?:(?:holding )?cell (?:number )?(?:1|one)|first (?:holding )?cell)", 'holding cell One'), (r"(?:(?:holding )?cell (?:number )?(?:2|two)|second (?:holding )?cell|your (?:old )?cell|middle cell|cell (?:where )?you were (?:locked )?(?:up )?(?:in)?)", 'holding cell Two'), (r"(?:(?:holding )?cell (?:number )?(?:3|three)|third (?:holding )?cell|last (?:holding )?cell)", 'holding cell Three'),
                  (r"sav(?:e|ing) ?(?:point|station)", 'Save point')]
# curarsi, come nel gioco (entry_013.cb): con almeno una capsula "Si'.", la capsula se ne va e la vita sale di 600 fino a 1000; senza, 8664
CURA = {'recover', 'use a heal capsule'}
# posti dove c'e' ancora da guardare: cosa -> (flag che dicono "visto tutto", parole che indicano la parte che conosce gia')
NON_VISTI = {'celle': ((133, 135), r"\byours?\b|\btwo\b|\b2\b|\bsecond\b|\bmiddle\b"), 'armadietti': ((126,), r"\bsecond\b(?! .*right)|\bfourth\b|\blast\b"), 'sportelli': ((117, 118, 216, 122), r"\bfirst\b|\bsecond\b|\blast\b")}
# parole speciali: valgono solo se trovate (flag); qui se ne puo' trovare una
PAROLE_SPECIALI = {'microphone check': 216, 'sexy pose': None, 'camera check': None, 'catergory game': None, 'break time': None, 'zoom in': None, 'she sells': None}
