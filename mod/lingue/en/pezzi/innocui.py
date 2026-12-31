# innocui.py in inglese: "distinte" di gioco.json e' in italiano; qui diventa inglese (quello che e' gia' inglese resta com'e')
DISTINTE_EN = {r.split('|')[0]: r.split('|')[1].split() for r in """uno|one
primo|first
prima|first
due|two
secondo|second
seconda|second
tre|three
terzo|third
terza|third
quattro|four
quarto|fourth
quarta|fourth
cinque|five
quinto|fifth
quinta|fifth
sei|six
sesto|sixth
sesta|sixth
sette|seven
settimo|seventh
settima|seventh
otto|eight
ottavo|eighth
ottava|eighth
nove|nine
nono|ninth
nona|ninth
dieci|ten
decimo|tenth
decima|tenth
dodici|twelve
destro|right
destra|right
sinistro|left
sinistra|left
elevatore|lift hoist
forniture|supply supplies
bagno|bathroom washroom restroom
divano|sofa couch
flaconi|bottles bottle vials
letto|bed beds
salotto|living lounge parlor
sedia|chair chairs seat
specchio|mirror
specchi|mirrors mirror
tavolo|table tables
tazza|mug cup
tazzina|cup
valigetta|briefcase suitcase
vino|wine
borsa|bag purse handbag
cadavere|corpse body
catalogo|catalog catalogue
trucchi|makeup cosmetics
vestito|dress clothes
cena|dinner meal
quadro|painting picture
sotto|under underneath below beneath
morto|dead corpse
progetto|blueprint blueprints plan plans
proiettore|projector
uomo|man
uomini|men mens
donne|ladies women womens
bacheca|bulletin notice
coperte|blanket blankets
corda|rope cord
doccia|shower
faccia|face
parrucca|wig
secchio|bucket pail
lampada|lamp light
alto|top upper
basso|bottom lower
cabina|stall
centro|center centre middle
mezzo|middle center centre
cestino|trash bin wastebasket
dentro|inside
lavandini|washstands sinks
lavandino|washstand sink
mani|hands hand
armadietto|locker cabinet
cassetto|drawer
cartone|cardboard
cucina|kitchen galley
marrone|brown
pianta|plant
porta|door
stanza|room
pannello|panel
scale|stairs stairway staircase
sopra|top above
ultimo|last
accanto|next beside
antiorario|counterclockwise
orario|clockwise
documento|document
fondo|back
registro|registry register log logbook
scrivania|desk desks
uscita|exit
vetrina|case showcase display
campioni|sample samples specimen specimens
dietro|behind back rear
saracinesca|shutter
controllo|control
servizi|service""".split('\n')}


def distinte_en(liste):
    """[["uno", "1", "primo"], ["tazza"]] -> [["one", "1", "first"], ["mug", "cup"]]. Una parola inglese non sta mai in due liste (la tazza e la tazzina: "mug" e "cup")."""
    sole = {w for l in liste for x in l for w in DISTINTE_EN.get(x, [x])[:1]}
    r = [list(dict.fromkeys(w for x in l for i, w in enumerate(DISTINTE_EN.get(x, [x])) if not i or w not in sole)) for l in liste]
    return [[w for w in l if not any(w in k for k in r[:i])] or l for i, l in enumerate(r)]


def _distinte(n):
    """Le parole che in quella stanza distinguono (numeri, lettere, tazza e tazzina), per detto.py: le stesse che legge il gioco. Se mancano, nessuna."""
    try:
        with open(os.path.join(scena.STANZE, '%03d' % n, 'gioco.json'), encoding='utf-8') as fh:
            return [{detto.piana(x) for x in l} for l in distinte_en(json.load(fh).get('distinte') or [])]
    except (OSError, ValueError, TypeError, AttributeError):
        return []
