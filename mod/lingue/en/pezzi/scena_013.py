import re
NOMI_LUOGO = {
    'libera': 'standing in the middle of the room, near the glass wall of the cells',
    'tavolo': "in front of the guards' table",
    'scrivanie': 'in front of the desks with the computers',
    'armadietti': 'in front of the lockers',
    'distributori': 'in front of the vending machines',
    'cella_1': 'inside holding cell one, the first one', 'cella_2': 'inside holding cell two, the middle one, where they had you locked up', 'cella_3': 'inside holding cell three, the last one',
}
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
_VERBI = (('go to', 'vai'), ('go back', 'torna'), ('go out', 'esci'), ('heal', 'curati'), ('look under', 'sotto'), ('look', 'guarda'), ('check', 'guarda'), ('read', 'leggi'), ('take', 'prendi'), ('open', 'apri'), ('turn on', 'accendi'), ('turn over', 'gira'), ('drink', 'bevi'), ('sit', 'siediti'), ('shoot', 'spara'), ('hide', 'nasconditi'), ('buy', 'compra'), ('press', 'premi'))   # i verbi interni restano in italiano


def _verbo(e):
    return next((v for k, v in _VERBI if e.startswith(k)), e.split()[0])


def _cosa(e):
    for k, p in (('magazine', 'rivista'), ('newspaper', 'giornale'), ('report', 'rapporto'), ('cup', 'bicchiere'), ('chair', 'sedie'), ('sit down', 'sedie'), ('computer', 'computer'), ('keyboard', 'computer'), ('notebook', 'quaderno'), ('note', 'appunto'), ('dispenser', 'sportelli'), ('change return', 'sportelli'),
                 ('locker', 'armadietti'), ('vending', 'distributori'), ('soda', 'distributori'), ('coffee', 'distributori'), ('buy', 'distributori'), ('button', 'distributori'), ('table', 'tavolo'), ('desk', 'scrivanie'), ('cell', 'celle'), ('save point', 'salvataggio'), ('hallway', 'porta')):
        if k in e:
            return p
    return None


POSTI_ITALIANI = [(r"(?:guards? (?:s )?)?tables?", 'Table'), (r"desks?|work ?stations?|computers?|pcs?", 'Desk'), (r"lockers?|cabinets?", 'Lockers'), (r"(?:vending |drinks? |soda |coffee )machines?|dispensers?|bending machines?", 'Vending machines'),
                  (r"(?:(?:holding )?cell (?:number )?(?:1|one)|first (?:holding )?cell)", 'holding cell One'), (r"(?:(?:holding )?cell (?:number )?(?:2|two)|second (?:holding )?cell|your (?:old )?cell|middle cell|cell (?:where )?you were (?:locked )?(?:up )?(?:in)?)", 'holding cell Two'), (r"(?:(?:holding )?cell (?:number )?(?:3|three)|third (?:holding )?cell|last (?:holding )?cell)", 'holding cell Three'),
                  (r"sav(?:e|ing) ?(?:point|station)", 'Save point')]
NON_VISTI = {'celle': ((133, 135), r"\byours?\b|\btwo\b|\b2\b|\bsecond\b|\bmiddle\b"), 'armadietti': ((126,), r"\bsecond\b(?! .*right)|\bfourth\b|\blast\b"), 'sportelli': ((117, 118, 216, 122), r"\bfirst\b|\bsecond\b|\blast\b")}
