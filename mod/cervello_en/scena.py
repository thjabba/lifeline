# GENERATO da strumenti/lingua.py: si cambia cervello/scena.py o lingue/en/
# La stanza in cui si trova Rio. Tutto il cervello fa "from scena import S": S e' sempre lo stesso oggetto, scegli(n) ne cambia il contenuto (da ../stanze/NNN, attraverso come_scena.py).
# Qui si decide anche dove il cervello parla: solo nelle stanze di stanze_attive.json e solo se il momento della storia e' fra quelli pronti ("schede"). Altrimenti tace e il gioco fa come sempre. Le stesse regole, con gli stessi file, le applica il gioco (sorgente/.../app/stanze.cpp).
#   stanza.json    il pacchetto fatto da basi/stanze (non si tocca a mano)
#   innocui.json   gli ordini innocui (la prima stanza usa ordini_innocui.json, qui accanto: vedi innocui.py)
#   cervello.json  facoltativo, a mano: quello che il pacchetto non puo' sapere (frasi, segni, nomi). Chiavi: vedi _completa()
#   commands/      le frasi italiane degli ordini, se il gioco non le ha gia'
import functools, importlib, json, os, re, types
import come_scena, detto
from percorsi import ITALIANO, PROVA
import re
_NUMERI = dict(zip('uno due tre quattro cinque sei sette otto nove dieci undici dodici'.split(), 'one two three four five six seven eight nine ten eleven twelve'.split()))
_ART = r"(?:a |al |allo |alla |all'|ai |agli |alle |il |lo |la |l'|i |gli |le |nel |nello |nella |nell'|sul |sullo |sulla |dal |dallo |dalla |dall')"
_CHI = {'degli uomini': "in the men's room", 'delle donne': "in the ladies' room"}
_UNITA = {'articoli vari': 'utility', 'forniture': 'supply', 'meccanica': 'mechanical', 'alimentari': 'food', 'dati': 'data'}
_IN_FILA = {'portello': 'hatch', 'saracinesca': 'shutter', 'camera': 'guest room', 'vetrina': 'case', 'custodia': 'display box', 'posto VIP': 'VIP seat', 'rack degli esperimenti': 'experiment rack', 'sezione': 'section', 'uscita': 'exit', 'cella': 'holding cell',
            'area A': 'area A', 'area B': 'area B', 'area C': 'area C', 'braccio robotico': 'robot arm', 'lettore di tessere': 'card reader', 'pannello di controllo': 'control panel', 'interruttore': 'switch', 'pannello della saracinesca': 'shutter panel, shutter'}
_SENZA_ARTICOLO = {'Allen', "Jonathan's room", "Gustav's room", 'area A', 'area B', 'area C', 'area D', 'your room'}
_COSE = {r.split('|')[0]: r.split('|')[1] for r in """Allen|Allen
una sedia|chair
alloggi addetti controllo|control staff quarters
alloggi addetti servizi|service staff quarters
armadietti|lockers
asciugamani|towels
bagni|restrooms
cuscini|pillows
dischi video|video discs
distributori|vending machines
fazzoletti|tissue paper
fazzoletti sullo scaffale|tissue paper on the shelf
lavandini degli uomini|men's washstands
lavandini delle donne|ladies' washstands
bagno|bathroom
bagno degli uomini|men's room
cestino degli uomini|men's trash can
ripostiglio degli uomini|men's closet
bagno delle donne|ladies' room
cestino delle donne|ladies' trash can
ripostiglio delle donne|ladies' closet
balcone|balcony
barattolo di caramelle|jar of candy
biglietto|card
cadavere|corpse
caffè in polvere|coffee powder
camice|lab coat
carrello|cart
cellulare|cell phone
cestino|trash can
ciondolo|pendant
comodino|nightstand
computer|computer
contenitore dei campioni|sample case
contenitore di mezzo a sinistra|case in the middle on the left
contenitore in alto|case at the top
contenitore in basso a destra|case on the bottom right
coperchio del water|toilet lid
deposito attrezzi|equipment room
deposito|storage rack
dispositivo di ricerca|research device
distributore|vending machine
distributore a sinistra|vending machine on the left
distributore a destra|vending machine on the right
divano|sofa
documento|document
documento per terra|paper on the floor
documento sulla scrivania|paper on the desk
documento sulla sedia|paper on the chair
foglietto con le formule|code note
lampadario|chandelier
lanciafiamme|flamethrower
lanciagranate|grenade launcher
lavandino|sink
letto|bed
magazzino|warehouse
mazzo di fiori|bouquet
menu|menu
pannello|panel
pannello d'emergenza|emergency panel
pannello dei messaggi|message panel
pannello del portello|hatch panel
pannello della saracinesca|shutter panel
pannello della serratura di Gustav|lock panel on Gustav's door
pannello della serratura di Jonathan|lock panel on Jonathan's door
portasigari|cigar case
premier|prime minister
primo piano|first floor
secondo piano|second floor
progetto|blueprint
proiettore|projector
punto di salvataggio|save point
quaderno|notebook
quadro|picture
quadro elettrico a destra|power panel on the right
quadro elettrico a sinistra|power panel on the left
questionario|questionnaire
rapporto|report
registro dell'hotel|hotel registry
registro|hotel registry
ripostiglio|closet
ristorante panoramico|observatory restaurant
sacchetto di caffè|coffee bag
salotto|lounge
secchio|bucket
secondo sportello da sinistra|second dispenser from the left
segretario|secretary
soggiorno|living room
succo di frutta|juice
tavolo|table
tavolo operatorio|operating table
telefono|phone
televisore|TV
terzo sportello da sinistra|second dispenser from the right
tesserino|ID card
vino|wine
accappatoio|bathrobe
appunto|note
appunto della guardia|guard's note
area D|area D
armadietto|cabinet
armadietto a destra|locker on the right
armadietto a sinistra|locker on the left
armadietto chiuso|locked locker
ascensore|elevator
atrio degli ascensori|elevator hall
estintore|fire extinguisher
infermeria|infirmary
interruttore|switch
interruttore del varco|gate switch
invito|invitation
opuscolo|pamphlet
ufficio|business center
ufficio del direttore|manager's office
ultima cabina a destra|last stall on the right
ultimo distributore a destra|vending machine on the far right
uscita|exit
Security Room|Security Room
Suite del Sole|Sun Suite
Suite della Luna|Moon Suite
bacheca|news board
baia di carico|receiving port
cabina|stall
camera da letto|bedroom
carta igienica|toilet paper
cassaforte|safe
cassetta delle chiavi|key box
cassettiera|dresser
cena|meal
chiave della saracinesca|shutter key
corda|rope
cucina|galley
doccia|shower
fattura|invoice
finestra|window
first lady|First Lady
fotocopiatrice in fondo|copier in the back
fotocopiatrice più vicina|copier closer to you
fotografia|photo
guardia del corpo|bodyguard
lampada|lamp
libreria|bookshelf
maschera d'ossigeno|oxygen mask
pianta|plant
porta|door
porta di Gustav|door to Gustav's room
porta di Jonathan|door to Jonathan's room
prima cabina a sinistra|first stall on the left
seconda cabina da sinistra|second stall from the left
terza cabina da sinistra|third stall from the left
radiografia|X-ray
sala d'attesa|waiting room
sala mostre|exhibit room
sala relax|break room
scrivania|desk
scrivanie|desk
sedia|chair
stanza accanto|next room
stanza di Gustav|Gustav's room
stanza di Jonathan|Jonathan's room
stanza in fondo|back room
tazza|cup
tazza da tè|tea mug
tazzina|teacup
tua stanza|your room
valigetta|briefcase
valigia|trunk
videocamera|video camera
cabine di deposito|storage booths
cabina di deposito|storage booth
caramelle|candy
coperte|covers
scale|stairs
champagne|champagne
schermo|screen
shampoo|shampoo
specchio|mirror
specchio a destra|mirror on the right
specchio a sinistra|mirror on the left
specchio al centro|mirror in the middle
zucchero|sugar
bicchiere|paper cup
occhiali da sole|sunglasses
fogli del rapporto|pages of the report
guanti|gloves
trucchi|makeup
caffè|coffee
caffè in grani|coffee beans
cameraman|cameraman
casco|helmet
cassetto|drawer
catalogo|catalogue
computer a destra|computer on the right
computer a sinistra|computer on the left
computer al centro|computer in the middle
corpo della donna|woman's body
formaggio|cheese
giornale|newspaper
libro di medicina|medical book
monitor|monitor
numero a destra|number on the right
numero a sinistra|number on the left
pane|bread
primo armadietto da sinistra|first locker on the left
secondo armadietto da sinistra|second locker from the left
terzo armadietto da sinistra|second locker from the right
ultimo armadietto a destra|last locker on the right
primo rack a sinistra|first storage rack on the left
secondo rack da destra|second storage rack from the right
secondo rack da sinistra|second storage rack from the left
ultimo rack a destra|last storage rack on the right
prosciutto|ham
tubo d'acciaio|steel pipe
vestito|dress
aspirapolvere|vacuum cleaner
unità di controllo|control device
borsa|bag
bustina di tè|tea bag
carta oleata|wax paper
ciambella|donut
frutta|fruit
leva di blocco|lock lever
macchina del caffè|coffee maker
macchina fotografica|camera
parrucca|wig
rivista|magazine
scatola bianca|white cardboard box
scatola col disegno|box with the picture on it
scatola di cartone|cardboard box
scatola marrone|brown cardboard box
scatola centrale|middle box
tastiera|keyboard
bibite|sodas
razioni|rations
stoviglie|dinnerware
scaffale destro|right shelf
scaffale sinistro|left shelf
sportellino del resto|change return
primo sportello da sinistra|first dispenser from the left
ultimo sportello a destra|last dispenser on the right
sedie del tavolo|chairs at the table
capsula curativa|heal capsule
capsula|heal capsule
mitragliatrice|machine gun
vetro|glass
sensore|sensor
elevatore|lift
portello|hatch
saracinesca|shutter
area A|area A
area B|area B
area C|area C""".split('\n')}
_FRASI = {r.split('|')[0]: r.split('|')[1] for r in """curati con la capsula|use a heal capsule on yourself
vai a poi a destra|go right next
vai a poi a sinistra|go left next
vai al sempre dritto|go straight ahead
vai in mezzo alla stanza|go to the middle of the room
torna in mezzo alla stanza|go to the middle of the room
esci nel corridoio|exit to the hallway
gira il senso antiorario|turn it counterclockwise
gira il senso orario|turn it clockwise
gira il documento|turn over the document
gira l'appunto della guardia|turn over the guard's note
gira la manopola|turn the dial
gira a destra|turn right
gira a sinistra|turn left
bevi dal bicchiere|drink from the paper cup
spara a una sedia|shoot a chair
nasconditi in un armadietto|hide in a locker
guarda sotto le sedie del tavolo|look under the chairs at the table
accendi gli spruzzatori antincendio|turn on the sprinklers
accendi il comodino|turn on the nightstand lamp
allontanati|step away
alza la tavoletta|lift the toilet seat
annusa i fiori|smell the flowers
apri il coperchio del water|put the toilet lid up
chiudi il coperchio del water|put the toilet lid down
apri l'acqua|turn on the water
attraversa il fuoco di corsa|run through the fire
bussa alla porta|knock on the door
butta dell'acqua|throw water on it
butta della sabbia|throw sand on it
butta la spazzatura|throw away the trash
cambiati|change clothes
chiama i pompieri|call the fire department
chiama qualcuno|get someone
chiedile della marca Bon Bonteon|ask her about the Bon Bonteon brand
chiedile il codice|ask her for the code
chiedile un indizio|ask her for a hint
compra da bere|buy a drink
dai un pugno ad Allen|punch Allen
dille che c'è qualcuno che dorme|tell her someone is sleeping
dille che c'è un morto|tell her someone is dead
dille che c'è un uomo|tell her there is a man
dille che non capisci|tell her you don't understand
dille che non sai che fare|tell her you don't know what to do
dille che non sai il codice|tell her you don't know the code
dille che vedi qualcosa|tell her you see something
dille che vedi una mano|tell her you see a hand
dille che è un uomo anziano|tell her it is an old man
dille di fare attenzione|tell her to be careful
entra nel letto|get in bed
fai il caffè|make some coffee
fai il tè|make some tea
fai qualcosa per il fuoco|do something about the fire
fai saltare il pannello|blow the panel off
fai una pausa|take a break
falla andare a istinto|tell her to trust her instinct
falla ragionare|get her to think
falle coraggio|cheer her up
guarda accanto al water|look next to the toilet
guarda dall'altra parte della poltrona|look on the other side of the armchair
guarda dentro ai lavandini degli uomini|look inside the men's washstands
guarda dentro ai lavandini delle donne|look inside the ladies' washstands
guarda dietro|look behind you
guarda dietro la poltrona|look behind the armchair
guarda fra la poltrona e la parete|look between the armchair and the wall
guarda gli scaffali|look at the shelves
guarda gli specchi|look at the mirrors
guarda i cadaveri|look at the corpses
guarda i capelli|look at the hair
guarda i contenitori rotti|look at the broken cases
guarda i flaconi sulla cassettiera|look at the bottles on the dresser
guarda i fogli bianchi|look at the white paper
guarda il corpo|look at the body
guarda il cuscino|look at the pillow
guarda il pavimento|look at the floor tiles
guarda il retro dell'invito|look at the back of the invitation
guarda il ripiano di mezzo|look at the middle shelf
guarda il ripiano in alto|look at the top shelf
guarda il ripiano in basso|look at the lower shelf
guarda in alto|look up
guarda l'uomo per terra|look at the man on the floor
guarda la faccia|look at the face
guarda la foto sulla scrivania|look at the picture on the desk
guarda la testa|look at the head
guarda le scatole|look at the boxes
guarda nelle tasche|look in the pockets
guarda nelle tasche dell'accappatoio|look in the pockets of the bathrobe
guarda oltre il vetro|look through the glass
guarda per terra|look at the floor
guarda sopra lo scatolone|look on top of the carton
guarda sullo scaffale in alto|look on the top shelf
lancia il cuscino|throw the pillow
lascia la cassaforte|leave the safe
lascia la cassaforte e torna nell'ufficio|leave the safe and go back to the office
lascia la cassaforte e vai al letto|leave the safe and go to the bed
lascia la cassaforte e vai al registro|leave the safe and go to the hotel registry
lascia la cassaforte e vai alla doccia|leave the safe and go to the shower
lascia la cassaforte e vai alla scrivania|leave the safe and go to the desk
lascia perdere|give up
lascia perdere la cassaforte|give up on the safe
lascia perdere: non lo so|give up: say you don't know
lavati la faccia|wash your face
lavati le mani|wash your hands
mettiti i guanti|put on the gloves
parla a Allen|talk to Allen
passa di lato|go around the side
passa rasente al muro|go along the wall
premi un pulsante|press a button
prendi dell'acqua|get some water
prendi il pannello a spallate|charge the panel
prendi l'elevatore|get on the lift
prendi la doccia|take a shower
prendi la scarpa|take the shoe
pulisci il bagno|clean the toilet
pulisci la stanza|clean up the room
ricomincia da capo|start over
rimettigli la parrucca|put the wig back on him
sali sull'elevatore|get on the lift
salta il fuoco|jump over the fire
scappa|run away
scavalca il pannello|jump over the panel
scendi dall'elevatore|get off the lift
siediti al tavolo|sit down at the table
siediti|sit down
siediti sul letto|sit down on the bed
siediti sul water|sit on the toilet
soffia sul fuoco|blow on the fire
soffoca il fuoco|smother the fire
spegni il fuoco|put out the fire
spegni il fuoco coi piedi|stamp out the fire
spingi giù il pannello|push the panel over
spogliati|get undressed
strappa i fogli|tear up the blueprint
tira l'acqua|flush the toilet
toccalo|touch it
togli l'ossigeno al fuoco|cut off the oxygen to the fire
truccati|put on makeup
entra nella doccia|get in the shower
parla al premier|talk to the prime minister
parla al segretario|talk to the secretary
parla alla first lady|talk to the First Lady
parla alla guardia del corpo|talk to the bodyguard
rispondi alla porta: caramelle alla fragola|answer at the door: strawberry candy
sposta il senso antiorario|move it counterclockwise
sposta il senso orario|move it clockwise
vai avanti|go forward
vai in bagno|go to the toilet""".split('\n')}
_VERBI_IT = {'guarda sotto': 'look under', 'guarda sopra': 'look on top of', 'guarda nel': 'look in', 'guarda': 'look at', 'vai': 'go to', 'usa': 'use', 'sposta': 'move', 'spara': 'shoot', 'prendi': 'take', 'rompi': 'break', 'apri': 'open', 'chiudi': 'close', 'leggi': 'read', 'gira': 'turn',
             'accendi': 'turn on', 'spegni': 'turn off', 'controlla': 'check', 'mangia': 'eat', 'bevi': 'drink', 'pulisci': 'clean', 'premi': 'press', 'butta': 'throw away', 'spingi': 'push', 'tira': 'pull', 'passa': 'go through', 'scavalca': 'jump over', 'bussa': 'knock on', 'rimetti': 'put back'}
def _cosa_en(nome):
    """'la cassaforte', "all'uscita due", 'il lavandino degli uomini' -> 'the safe', 'exit two', "the sink in the men's room"; None se non la conosce"""
    x = re.sub('^' + _ART, '', nome)
    if x in _COSE:
        y = _COSE[x]
        return y if y in _SENZA_ARTICOLO else 'the ' + y
    m = re.fullmatch(r'(.+) (\w+)', x)
    if m and m[1] in _IN_FILA and (m[2] in _NUMERI or m[2].isdigit()):
        n = _NUMERI.get(m[2]) or list(_NUMERI.values())[int(m[2]) - 1]
        return ('the ' if ',' in _IN_FILA[m[1]] else '') + _IN_FILA[m[1]].replace(', shutter', ' at shutter') + ' ' + n
    m = re.fullmatch(r'(.+) (degli uomini|delle donne)', x)
    if m and _cosa_en(m[1]):
        return _cosa_en(m[1]) + ' ' + _CHI[m[2]]
    m = re.fullmatch(r"(unità|pannello|elevatore|pannello dell'elevatore|scatola centrale|scaffale destro|scaffale sinistro) (%s)" % '|'.join(_UNITA), x)
    if m:
        u = _UNITA[m[2]]
        return {'unità': 'the %s unit', 'pannello': 'the %s panel', 'elevatore': 'the %s lift', "pannello dell'elevatore": 'the %s lift panel', 'scatola centrale': 'the middle %s box', 'scaffale destro': 'the right %s shelf', 'scaffale sinistro': 'the left %s shelf'}[m[1]] % u
    return None
@functools.lru_cache(None)
def etichetta_en(e):
    """Una voce dell'elenco in inglese. Una voce sconosciuta resta com'e' (la prova: nessuna)."""
    if e in _FRASI:
        return _FRASI[e]
    m = re.fullmatch(r'(one|two|three|four|five|six|seven) il senso (anti)?orario', e)   # la manopola della cassaforte
    if m:
        return 'turn it %s to %s' % ('counterclockwise' if m[2] else 'clockwise', m[1])
    m = re.fullmatch(r'(.+?)( \(os_\d+\))', e)
    if m:
        return etichetta_en(m[1]) + m[2]
    m = re.fullmatch(r"(.+?) davanti (" + _ART + ".+)", e)
    if m and etichetta_en(m[1]) != m[1] and _cosa_en(m[2]):
        return etichetta_en(m[1]) + ' by ' + _cosa_en(m[2])
    for v, en in _VERBI_IT.items():
        m = re.fullmatch(v + (r"(?:lla|llo|lle|ll'|gli|i)? ?(.+)" if v == 'guarda nel' else ' (.+)'), e)
        if m:
            y = _cosa_en(m[1])
            if y:
                return en + ' ' + y
    for m in re.finditer(r" (?=(?:al|allo|alla|all'|ai|agli|alle)\b)", e):   # "lavati le mani ai lavandini delle donne": il posto, per distinguere
        a, b = e[:m.start()], _cosa_en(e[m.end():])
        if b and etichetta_en(a) != a:
            return etichetta_en(a) + ' at ' + b
    return e
def _in_inglese(s, x):
    """Le voci dell'elenco in inglese, dovunque facciano da chiave: nel pacchetto (s) e in cervello.json (x)"""
    k = lambda d: {etichetta_en(e): v for e, v in d.items()}
    s.AZIONI, s.VISIBILE_SE, s.SOLO_DECISIONE, s.ORDINE_DI = k(s.AZIONI), k(s.VISIBILE_SE), k(s.SOLO_DECISIONE), k(s.ORDINE_DI)
    for c in ('frasette', 'gia_fatte'):
        if x.get(c):
            x[c] = k(x[c])
    return s, x

STANZE = os.path.join(PROVA, 'stanze_en')
S = types.SimpleNamespace()
_pronti, _nomi = {}, set()


# ------------------------------------------------------------------ i moduli facoltativi
# Ognuno sta nel suo file, lo scrive una squadra sola, e si aggancia nei punti elencati in LEGGIMI.md ("I punti d'aggancio"). Se manca il file, o la funzione, tutto resta com'e'.
MODULI = ('percezione', 'noi_due', 'umore', 'richiami', 'tono', 'iniziativa')   # chiamati in quest'ordine; strati.py lavora solo sulle istruzioni fisse


@functools.lru_cache(None)
def gancio(modulo, punto):
    """La funzione 'punto' di quel modulo, o None. Un file che c'e' ma non si legge e' un errore vero: non si nasconde."""
    try:
        m = importlib.import_module(modulo)
    except ModuleNotFoundError as e:
        if e.name != modulo:
            raise
        return None
    return getattr(m, punto, None)


def passa(modulo, punto, valore, *x):
    """Il valore come lo cambia quel modulo, o com'era. Per le istruzioni fisse e la stanza; durante una frase si usa Cervello._aggancio(), che resiste agli errori."""
    f = gancio(modulo, punto)
    y = f(valore, *x) if f else None
    return valore if y is None else y


def _json(*nome):
    with open(os.path.join(STANZE, *nome), encoding='utf-8') as fh:
        return json.load(fh)


def _attive():
    """stanze_attive.json; LIFELINE_STANZE_ATTIVE = un altro file (solo per le prove). Se manca o e' rovinato nessuna stanza e' attiva."""
    try:
        with open(os.environ.get('LIFELINE_STANZE_ATTIVE') or os.path.join(STANZE, 'stanze_attive.json'), encoding='utf-8') as fh:
            d = json.load(fh)
        return {'attive': [int(x) for x in d['attive']], 'schede': [str(x) for x in d['schede']], 'ripiego': d.get('ripiego'), 'dialoghi': d.get('dialoghi') is True}
    except (OSError, ValueError, KeyError, TypeError):
        return {'attive': [], 'schede': [], 'ripiego': None}


ATTIVE, _T = _attive(), _json('tappe.json')
INDICATORI = _T['ordine']
DIALOGHI = os.environ['LIFELINE_DIALOGHI'] == '1' if os.environ.get('LIFELINE_DIALOGHI') else ATTIVE.get('dialoghi', False)   # Rio parla anche nei dialoghi guidati (dialogo.py). Manca = spento
SEGNALI = {t: [tuple(x) for x in l] for t, l in _T.get('segnali', {}).items()}   # T18 e T22 non hanno un indicatore loro: [bandierina, valore]


# ------------------------------------------------------------------ il momento della storia
def tappa(fatti, inizio, n=None):
    """La piu' avanti fra: la tappa dell'ultimo indicatore acceso nell'ordine della storia (se non ce n'e' nessuno, l'inizio scritto nel pacchetto); la prima in cui la stanza n si puo' visitare; quelle con un segnale acceso. La stessa regola e' nel gioco (rooms.cpp)."""
    acceso = next((f for f in reversed(INDICATORI) if f in fatti), None)
    t = next((t for t, l in _T['tappe'].items() if acceso in l), inizio)
    return max([t, _T.get('inizio_stanza', {}).get('%03d' % n, '') if n is not None else ''] + [t for t, l in SEGNALI.items() if any((f in fatti) == bool(v) for f, v in l)])


def scheda_per(t):
    """La scheda con cui Rio parla in quel momento della storia, o None. 'ripiego' (solo nelle prove) = quale usare quando manca."""
    return t if t in ATTIVE['schede'] else ATTIVE['ripiego']


def pronta(n, contesto, fatti):
    """Il cervello deve rispondere qui? Ritorna la scheda da usare, o None. Un vocabolario che il pacchetto non descrive (dialoghi guidati, azioni a tempo) resta sempre al gioco."""
    if n not in ATTIVE['attive']:
        return None
    try:
        p = pacchetto(n)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None
    return scheda_per(tappa(fatti, p.TAPPA, n)) if contesto is None or contesto in p.CONTESTI or dialogo(n, contesto) else None


@functools.lru_cache(None)
def dialoghi(n):
    """I dialoghi guidati di quella stanza: vocabolario -> scheda (gioco.json). Un file che manca o e' rovinato = nessuno."""
    try:
        d = _json('%03d' % n, 'gioco.json').get('dialoghi')
        return {k: x for k, x in d.items() if isinstance(x, dict)} if isinstance(d, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def dialogo(n, contesto):
    """La scheda del dialogo guidato in cui Rio puo' parlare, o None: novita' spenta, secondi contati (classe E), o chi aspetta la risposta non e' Rio ("parla")."""
    x = dialoghi(n).get(contesto) if DIALOGHI and contesto else None
    return x if x and x.get('classe') in ('A', 'B', 'C', 'D') and not x.get('parla') else None


# ------------------------------------------------------------------ la stanza
def lista(n, vocabolario):
    """Il file delle frasi italiane di un vocabolario. Lo stesso nome puo' voler dire cose diverse in due stanze (os_077): prima quello della stanza, poi quello con il numero davanti, poi quello comune."""
    for f in (os.path.join(STANZE, '%03d' % n, 'commands', vocabolario + '.tsv'), os.path.join(ITALIANO, 'commands', '%03d-%s.tsv' % (n, vocabolario))):
        if os.path.exists(f):
            return f
    f = os.path.join(ITALIANO, 'commands', vocabolario + '.tsv')
    return f if os.path.exists(f) else os.devnull   # la 014 non ha ordini da stanza libera (nel gioco ai_014 non esiste): elenco vuoto, non un errore


def _articolo(vai):
    """'go to the desk' -> 'look at the desk'"""
    return 'look at ' + vai[6:] if vai.startswith('go to ') else None


def _completa(s, x):
    """I nomi che servono al cervello e che scena_013.py non aveva, dal pacchetto e da cervello.json (x)."""
    J, P = s.PACCHETTO, s.PACCHETTO['posti']
    if x.get('ordine_posti'):   # l'ordine in cui si provano i vocabolari
        s.VOCABOLARI = {k: s.VOCABOLARI[k] for k in x['ordine_posti']}
    s.POSTI.update(x.get('posti_in_piu', {}))
    s.LIBERO = s.VOCABOLARI['libera']
    s.CONTESTI = {v: k for k, v in s.VOCABOLARI.items()} | s.ALTRI_VOCABOLARI   # 'os_604' -> 'tavolo'
    s.TITOLO_STANZA = x.get('titolo', s.NOME)
    # "vai in mezzo alla stanza" e non "torna...": con "torna" il modello che comincia "torna verso il tavolo" finisce li' per forza (domanda_ordini.py)
    s.AZIONI = {('go to the middle of the room' if o == 'Go back' and p is None else e): (p, o) for e, (p, o) in s.AZIONI.items()}
    s.ORDINE_DI = {('go to the middle of the room' if e == 'go back to the middle of the room' else e): v for e, v in s.ORDINE_DI.items()}
    # uscire: un posto che porta fuori sempre (ESCONO), oppure un ordine che porta fuori detto davanti a una porta (ORDINI_USCITA: vocabolario -> ordine -> con quali flag porta davvero fuori; una porta chiusa no)
    s.ESCONO = {p['chiave'] for p in P.values() if p['tipo'] == 'uscita'}
    s.SALVANO = {p['chiave'] for p in P.values() if p['tipo'] == 'salvataggio'}
    s.ORDINI_USCITA = {}
    moto = [v for v in s.VERBI_ANDARE if v not in ('check', 'look at', 'lookat', 'search', 'move')]
    for o in J['ordini'] + J['ordini_liberi']:
        if o['classe'] == 'uscita':
            forme = {(v + ' + ' + g if v else g) for v in o.get('verbi') or moto for g in o.get('nomi') or ['']} | set(o.get('frasi', []))
            quando = [c.get('se', {}) for c in o['casi'] if 'scena' in c] + [c.get('se', {}) | a.get('se', {}) for c in o['casi'] if c.get('va') in P for a in P[c['va']].get('arrivo', []) if 'scena' in a]
            s.ORDINI_USCITA.setdefault(o['vocabolario'], {}).update({f.lower().removesuffix(' + '): quando or [{}] for f in forme if f})
    s.PORTE = {p['chiave'] for p in P.values() if p.get('classe') == 'uscita'}   # tutti i posti che possono portare fuori, porte comprese
    s.VOCI_USCITA = [e for e, (p, o) in s.AZIONI.items() if p is None and s.POSTI.get(o.lower()) in s.PORTE]
    una = len(s.PORTE) == 1 and len(s.VOCI_USCITA) == 1
    s.VOCE_USCITA = s.VOCI_USCITA[0] if una else None       # la stanza ha una porta sola: Rio puo' chiedere "Esco?"
    s.ORDINE_USCITA = s.AZIONI[s.VOCE_USCITA][1] if una else None
    if una:   # la cosa che e' quella porta nel cervello si chiama sempre 'porta', in tutte le stanze che ne hanno una sola
        vera = s.ORDINE_DI[s.VOCE_USCITA][0]
        s.COSE = [dict(c, id='porta') if c['id'] == vera else c for c in s.COSE]
        s.ORDINE_DI = {e: ('porta' if c == vera else c, v) for e, (c, v) in s.ORDINE_DI.items()}
        s.FEMMINILI = s.FEMMINILI | {'porta'}
    # come si chiama nell'elenco andare a un mobile e guardarlo
    s.VAI_A = {s.POSTI[o.lower()]: e for e, (p, o) in reversed(s.AZIONI.items()) if p is None and s.POSTI.get(o.lower()) in s.POSTO_ORDINE}
    s.GUARDA_POSTO = {k: g for k, e in s.VAI_A.items() if (g := _articolo(e))}
    r = J.get('posizione_senza_vocabolario') or {}
    s.POSIZIONE = [(re.fullmatch(r'([xz])([<>])(-?\d+)', q['se']), P[q['posto']]['chiave']) for q in r.get('regole', [])]
    s.USCITA_TESTO = J.get('uscita_testo') or 'You have just walked out of here. You don\'t know what is further ahead.'
    s.ADDOSSO = J.get('addosso') or {'sempre': 'your waitress uniform, the gun', 'se': []}   # vestita() ci mette quello che ha adesso
    s.PRESENTI = x.get('presenti') or J.get('presenti') or []   # chi altro c'e': [{"chi": "Allen", "se": {"208": 1}, "da": "T08", "a": "T08", "nota": "fa il morto"}], tutto facoltativo tranne "chi"
    s.AIUTI = [dict(a, parole=re.compile(a['parole'])) for a in (J.get('aiuti') or []) + ((J.get('mai_dire') or {}).get('aiuti_ammessi') or []) if isinstance(a, dict) and a.get('parole')]   # rio_gioco.py, aiuto(). Le voci scritte a parole sono appunti per chi prepara la stanza
    # quello che si scrive a mano, stanza per stanza (tutto facoltativo)
    s.FRASETTE = x.get('frasette', {})                       # voce -> che cosa dice Rio quando il gioco non le fa dire niente
    s.GIA_FATTE = x.get('gia_fatte', {})                     # voce -> segno "l'ha gia' fatto, e rifarlo non cambia niente"
    s.DETTAGLI = bool(x.get('dettagli'))                     # vale l'elenco DETTAGLI di rio_gioco.py
    s.PAROLE_CHE_DIPENDONO = [(l, re.compile(p), c) for l, p, c in x.get('parole_che_dipendono', [])]   # "i fogli" al tavolo sono il rapporto
    s.ILLEGGIBILI = set(x.get('illeggibili', []))
    s.SCOPERTE = [(f, re.compile(p)) for f, p in x['scoperte']] if 'scoperte' in x else None   # None = valgono i divieti del pacchetto (come_scena.vietato)
    s.SEGNO_DOPO = {int(k): v for k, v in x.get('segno_dopo', {}).items()}
    s.SBLOCCO = {k: set(v) if isinstance(v, list) else v for k, v in x['sblocco'].items()} if x.get('sblocco') else None
    s.IN_TASCA = x.get('in_tasca')
    s.NOMI_COSE = {} if x.get('nomi_di_sempre') else _nomi_cose(s)   # {} = i nomi scritti in conferme.py
    testo = ' '.join(c['nome'] + ' ' + c['sempre'] + ' ' + c.get('vicino', '') for c in s.COSE)
    s.PAROLE_LECITE = x['parole_lecite'] if 'parole_lecite' in x else {come_scena.piatta(w)[:5] for w in re.findall(r"[^\W\d_]{4,}", testo)}   # parole della stanza che altrove Rio inventerebbe (lavandino, coperte)
    s.PAROLE_LECITE = passa('percezione', 'parole', s.PAROLE_LECITE, s)
    s.FLAG_IN_PIU = x.get('flag', [])
    s.PAROLE_USCITA = sorted({n.strip().lower() for p in P.values() if p['tipo'] == 'uscita' for n in p.get('nomi_inglesi', [])} | {k for k, v in s.POSTI.items() if v in s.ESCONO})
    s.NOMI = set() if x.get('nomi_di_sempre') else _parole_nomi(s)
    return s


def _nomi_cose(s):
    """cosa -> ('the magazine', 'fs'), per le domande di conferma"""
    r = {}
    for i, c in s.PACCHETTO['cose'].items():
        n, g = c.get('nome'), c.get('gn')
        if n and g in ('ms', 'fs', 'mp', 'fp'):
            r[c.get('chiave', i)] = (n if re.match(r"(?:the|a|an|your|some) ", n) or re.search(r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)$", n) or re.match(r"[A-Z][a-z]+(?:'s\b|$)", n) else 'the ' + n, g)
    return r


def _parole_nomi(s):
    """Le prime parole dei nomi che nelle liste di questa stanza stanno da sole ("shutter nine"): per detto.py non sono verbi, e valgono solo dette cosi' e basta. Le stesse le riceve il gioco (gioco.json, "nomi"). "Turn right", "break room": i verbi no."""
    r = set()
    for v in s.CONTESTI:
        try:
            with open(lista(s.SCENA, v), encoding='utf-8') as fh:
                righe = [x.rstrip('\n').split('\t') for x in fh if x.startswith('F\t')]
        except OSError:
            continue
        for c in righe:
            if len(c) > 7 and '|' not in c[6] and c[6].strip().lower() in s.POSTI:   # un posto detto senza verbo
                r.add(detto.piana(c[7]).split()[0])
    return r - {detto.piana(e).split()[0] for e in s.AZIONI} - (detto.VERBI - detto.NOMI) - {'it', 'leave', 'exit', 'back'}


def pacchetto(n):
    """Il pacchetto della stanza n, gia' completo. Si legge una volta sola."""
    if n not in _pronti:
        try:
            x = _json('%03d' % n, 'cervello.json')
        except FileNotFoundError:
            x = {}
        _pronti[n] = _completa(*_in_inglese(come_scena.carica(n), x))
    return _pronti[n]


def scegli(n):
    """Da qui in poi S e' la stanza n. Chi tiene qualcosa calcolato da S lo rifa' (RioNelGioco.cambia_stanza)."""
    global _nomi
    if getattr(S, 'SCENA', None) != n:
        p = pacchetto(n)
        S.__dict__.clear(); S.__dict__.update(p.__dict__)
        detto.NOMI.difference_update(_nomi)
        _nomi = p.NOMI - detto.NOMI
        detto.NOMI.update(_nomi)
    return S


def esce(vocabolario, ordine, flag):
    """L'ordine ('Go to + Infirmary'), detto davanti a quel vocabolario e con quei flag, porta fuori dalla stanza?"""
    return any(all((int(k) in flag) == bool(v) for k, v in se.items()) for se in S.ORDINI_USCITA.get(vocabolario, {}).get(ordine.lower(), ()))


def presenti(flag, tappa):
    """La riga su chi altro c'e' nella stanza, se il pacchetto lo dice"""
    ci = [p for p in S.PRESENTI if all((int(f) in flag) == bool(v) for f, v in (p.get('se') or {}).items()) and p.get('da', '') <= tappa <= p.get('a', 'T99')]
    if not ci:
        return []
    chi = ', '.join(p['chi'] + (' (%s)' % p['nota'] if p.get('nota') else '') for p in ci)
    sentono = [p for p in ci if p.get('sente') is not False]   # chi e' svenuto non sente
    return ['You are not alone. Here with you: %s. %s' % (chi, ('%s hear you: do not say private things about yourself or about the operator, and do not talk about people as if they were objects.' % ('They can' if len(ci) == 1 else 'They can all' if len(sentono) == len(ci) else 'Someone can') if sentono else 'They can\'t hear you, but do not talk about people as if they were objects.' if len(ci) == 1 else 'They can\'t hear you, but do not talk about people as if they were objects.'))]


# Quello che ha con se', con le parole di Rio: numero dell'oggetto nel gioco (gioco/data/game/inventory/item.tsv). Quelli che non sono qui non li nomina: il 40, un disco video, per il gioco e' suo dall'inizio. Le capsule le conta gia' stanza_sim; pistola e mitra vanno con i vestiti.
OGGETTI = {4: ('a grenade', '%d grenades'), 7: ('a chip', '%d chips'), 11: 'the air thruster', 16: 'Joseph\'s disk', 17: 'the exhibit room key', 18: 'Allen\'s disk', 20: 'the manager\'s note', 21: 'the key to the manager\'s office',
           22: 'the elevator note', 23: 'the restaurant key', 24: 'a DVD', 25: 'the warehouse key card', 26: 'a document about the cameras', 27: 'a slip of paper full of formulas', 28: 'Jonathan\'s ID card', 29: 'Gustav\'s ID card',
           30: 'a Molotov cocktail', 31: 'a piece of magnesium', 32: 'a shutter key', 33: 'the doctor\'s ID card', 34: 'Allen\'s notes', 35: 'a sheet of paper with some verses on it', 36: 'another sheet of paper with some verses on it', 37: 'a slip of paper with some numbers on it', 38: 'a slip of paper with some notes on it',
           39: 'the interview disk'}


def vestita(vesti, inventario):
    """Mette in S.ADDOSSO quello che ha adesso e ritorna gli altri oggetti che ha con se'. vesti = dagli strati (None = la divisa); inventario = quello vero del gioco, {numero: quanti} (None = non lo manda: come una volta)."""
    a = pacchetto(S.SCENA).ADDOSSO
    sempre, inv = vesti or a['sempre'], inventario or {}
    if 2 in inv or 6 in inv:   # le armi le dice il gioco
        sempre = re.sub(r', (?:the gun|the machine gun)\b', '', sempre) + ''.join(', ' + n for i, n in ((2, 'the gun'), (6, 'the machine gun')) if inv.get(i, 0) > 0)
    S.ADDOSSO = a if sempre == a['sempre'] and inventario is None else {'sempre': sempre, 'se': a['se'] if inventario is None else [x for x in a['se'] if not re.search(r'\bchips?\b', x['testo'])]}
    return [n if isinstance(n, str) else n[0] if inv[i] == 1 else n[1] % inv[i] for i, n in OGGETTI.items() if inv.get(i, 0) > 0]


def visibile(voce, flag):
    """La voce dell'elenco si puo' far leggere al modello adesso? No finche' rivelerebbe una cosa che non si sa ancora che esiste."""
    return all((f in flag) == bool(v) for f, v in S.VISIBILE_SE.get(voce, {}).items())


scegli(ATTIVE['attive'][0] if ATTIVE['attive'] else 13)
