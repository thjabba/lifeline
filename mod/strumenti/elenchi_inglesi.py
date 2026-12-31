# elenchi_inglesi.py : gli elenchi dei comandi in inglese (english/commands/) a partire da quelli italiani, che restano l'originale.
#   elenchi_inglesi.py [NOMI...]              tutti, o solo quelli detti (os_061 ...); in fondo il conto: ordini coperti, conflitti, misure
#   elenchi_inglesi.py --stanze               anche stanze/NNN/commands/*.tsv -> lingue/en/file/stanze/NNN/commands/ (per ora non ce ne sono)
# Stesso formato e stessi numeri d'ordine dell'italiano: per ogni numero la frase del gioco cosi' com'e', con e senza articolo, le altre voci che la
# grammatica del gioco capisce allo stesso modo (stesso segno), piu' i sinonimi scritti qui sotto. Una frase che varrebbe per due ordini resta al piu' vicino all'originale.
import collections, glob, os, re, sys
QUI=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')).replace('\\','/'); P=os.path.dirname(QUI)+'/'
sys.path.insert(0,P+'basi/traduzione/strumenti')
from lib import carica_frasario, varianti
CIFRE=dict(zip('0123456789','zero one two three four five six seven eight nine'.split()))
STORTE={'picup':'pick up','pickup':'pick up','miror':'mirror','coarse':'course','methyll':'methyl','catergory':'category','manin':'man in','announce':'announcer','liver':'lever','lookat':'look at','fairat':'fire at',"doin'":'doing',"kill'm":'kill him','whatcha':'what are you','jonson':'johnson','walky':'walkie','talky':'talkie','jumpback':'jump back',
 'hu':'huh','wou':'whoa','woops':'whoops','quastionnaire':'questionnaire','aresuperb':'are superb'}
def piana(t):
    """la frase come la scrive il riconoscitore, senza maiuscole ne' punti: "Next. left" -> next left"""
    t=t.lower().replace('conduct- ing','conducting').replace('relation- ship','relationship').replace('`',"'").replace('’',"'")
    t=re.sub(r'\d',lambda m:' '+CIFRE[m[0]]+' ',t); t=re.sub(r"[^a-z' ]",' ',t); w=[]
    for x in t.split():
        x=STORTE.get(x) or x.strip("'"); x=STORTE.get(x,x)
        if x: w.append(x)
    return ' '.join(w)
# --- verbi del gioco -> come si dicono. Il primo e' l'originale. {n} = la cosa, con e senza "the"
VERBI={
 'go to':['go to {n}','head to {n}','go over to {n}','head over to {n}','get to {n}','go near {n}','get near {n}','get closer to {n}','go closer to {n}','move closer to {n}'],
 'go to the':['go to {n}','go up to {n}','go all the way to {n}','go towards {n}','head towards {n}'],
 'walk':['walk to {n}','walk over to {n}','walk up to {n}','walk towards {n}'],
 "let's walk":["let's walk to {n}","let's go to {n}","let's head to {n}"],
 'run':['run to {n}','run over to {n}','run towards {n}'],
 'dash':['dash to {n}','sprint to {n}','rush to {n}','hurry to {n}'],
 'go back':['go back to {n}','return to {n}','head back to {n}','get back to {n}','walk back to {n}'],
 'go fast':['go fast to {n}','go quickly to {n}','go to {n} fast','go to {n} quickly'],
 'advance':['advance to {n}','move forward to {n}','proceed to {n}','advance towards {n}'],
 'advance faster':['advance faster to {n}','move faster to {n}'],
 'go on to':['go on to {n}','continue to {n}','keep going to {n}','move on to {n}'],
 'check':['check {n}','examine {n}','inspect {n}','check out {n}','investigate {n}'],
 'look at':['look at {n}','take a look at {n}','have a look at {n}','look over {n}','observe {n}'],
 'search':['search {n}','search in {n}','look around {n}','look through {n}'],
 'look in':['look in {n}','look inside {n}','check inside {n}','peek in {n}','peek inside {n}'],
 'move':['move {n}','push {n}','shift {n}','move {n} aside'],
 'use':['use {n}','operate {n}','activate {n}'],
 'take':['take {n}','grab {n}','pick up {n}','get {n}'],
 'get':['get {n}','grab {n}','fetch {n}'],
 'picup':['pick up {n}','lift {n}','pick {n} up'],
 'shoot':['shoot {n}','shoot at {n}','blast {n}'],
 'fire at':['fire at {n}','open fire on {n}','fire on {n}'],
 'break':['break {n}','destroy {n}','smash {n}','wreck {n}'],
 'smash':['smash {n}','smash up {n}','bash {n}'],
 'open':['open {n}','open up {n}'],
 'close':['close {n}','shut {n}'], 'shut':['shut {n}','close up {n}'],
 'hide in':['hide in {n}','hide inside {n}','get in {n}'],
 'try cleaning':['clean {n}','try cleaning {n}','clean up {n}','wipe {n}'],
 'read':['read {n}','read through {n}'],
 'talk':['talk to {n}','speak to {n}','talk with {n}','speak with {n}'],
 'start':['start {n}','turn on {n}','switch on {n}','start up {n}'],
 'eat':['eat {n}','taste {n}','try {n}','eat some {n}'], 'drink':['drink {n}','taste {n}','have some {n}','drink some {n}'],
}
VERBI['open ']=VERBI['open']
DOVE=set('go to|go to the|walk|let\'s walk|run|dash|go back|go fast|advance|advance faster|go on to'.split('|'))      # verbi che vogliono "to"
# --- cose: altri nomi veri della stessa cosa, dal nome del gioco. Valgono solo se in quell'elenco non sono gia' un'altra cosa
COSE={'sofa':['couch'],'chair':['seat'],'trash can':['trash','garbage can','bin','wastebasket'],'tv':['television','tv set'],'pc':['computer'],'center pc':['center computer','middle computer'],'left pc':['left computer'],'right pc':['right computer'],
 'dresser':['chest of drawers'],'closet':['wardrobe','storage closet'],'nightstand':['bedside table','night table'],'fridge':['refrigerator'],'refrigerator':['fridge'],'phone':['telephone'],'cell phone':['mobile phone','cellphone'],'hallway':['corridor','hall'],
 'toilet':['john','toilet bowl'],'washroom':['restroom'],'restrooms':['toilets','bathrooms'],'vending machines':['vending machine'],'dispenser':['vending machine'],'lockers':['locker'],'desk':['table'],'stairs':['staircase','stairway'],'elevator':['elevators'],
 'save point':['save spot','save station'],'photo':['photograph','picture'],'picture':['painting','photo'],'body':['corpse','dead body'],'corpse':['body','dead body'],'female corpse':["woman's body",'dead woman'],'glasses':['eyeglasses'],'sunglasses':['shades'],
 'cup':['mug'],'mug cup':['mug'],'tea mug':['mug'],'paper cup':['cup'],'document':['paper','file'],'documents':['papers','files'],'paper':['sheet','sheet of paper'],'note':['memo'],'guard\'s note':['note','memo'],'report':['document'],'magazine':['book'],'newspaper':['paper'],
 'pamphlet':['brochure','booklet'],'news board':['bulletin board','notice board'],'questionnaire':['survey'],'invitation':['invite'],'invoice':['bill','receipt'],'hotel registry':['registry','guest register','guest book'],
 'door':['doorway'],'hatch':['hatch door'],'shutter':['gate'],'lever':['handle'],'power switch':['switch'],'switch':['light switch'],'extinguisher':['fire extinguisher'],'emergency panel':['emergency box'],'safe':['strongbox'],
 'cardboard box':['box','carton'],'regular cardboard box':['ordinary cardboard box','normal cardboard box'],'white cardboard box':['white box'],'briefcase':['attache case','case'],'trunk':['chest','suitcase'],'cigar case':['cigar box'],
 'bathrobe':['robe'],'robe':['bathrobe'],'lab coat':['white coat','coat'],'pendant':['necklace','medallion'],'plant':['potted plant','plants'],'bouquet':['flowers','bunch of flowers'],'vines':['vine','ivy'],'branches':['branch'],'leaf':['leaves'],'root':['roots'],
 'makeup':['make up','cosmetics'],'towel':['towels'],'tissue paper':['tissues','tissue'],'toilet paper':['toilet roll'],'steel pipe':['pipe','metal pipe'],'infirmary':['medical room','sick bay'],'operating table':['surgical table'],'medical book':['medical textbook'],
 'galley':['kitchen'],'warehouse':['storehouse'],'break room':['rest room','staff room'],'storage area':['storage room','storage'],'storage booth':['storage room'],'receiving port':['loading bay','cargo bay','receiving bay'],'lounge':['lounge area'],
 'observatory elevator':['observation elevator'],'observatory restaurant':['observation restaurant'],'living room':['living area'],'living area':['living room'],'shower booth':['shower'],'shower':['shower stall'],'sink':['washbasin','basin'],
 'monitor':['screen','display'],'screen':['monitor'],'video camera':['camcorder','camera'],'camera':['security camera'],'chandelier':['ceiling light'],'lamp':['light'],'rope':['cord'],'bucket':['pail'],'fruit':['fruits'],'soda':['soft drink','pop'],'juice':['fruit juice'],
 'coffee maker':['coffee machine'],'champagne':['champagne bottle'],'rations':['ration','emergency rations'],'meal':['food'],'candy':['candies'],'jar of candy':['candy jar'],'donut':['doughnut','donuts'],'bread':['loaf of bread'],
 'flamethrower':['flame thrower'],'oxygen mask':['mask'],'wig':['hairpiece'],'vacuum cleaner':['vacuum'],'cart':['trolley'],'lift':['freight elevator','platform'],'robot arm':['robotic arm'],'card':['message card'],'id':['id card'],'x ray':['x rays'],
 'prime minister':['pm','premier'],'jonathan':['turner','jonathan turner'],'allen':['allen honda'],'head':['skull'],'eye':['eyes'],'mouth':['jaws','jaw'],'tail':['tails'],'stomach':['belly'],'front leg':['foreleg'],'front limb':['forelimb'],'hind leg':['back leg','rear leg'],'hind limb':['back limb','rear limb'],
 'horn':['horns'],'fin':['fins'],'exhibit room':['exhibition room','exhibit hall'],'equipment room':['tool room'],'security room':['guard room'],"manager's office":["manager's room"],'waiting room':['waiting area'],'moon suite':['suite of the moon'],'sun suite':['suite of the sun'],'elevator hall':['elevator lobby'],'elevators hall':['elevator lobby','elevator hall'],
 'first floor':['ground floor'],'device':['machine'],'control device':['controller'],'drawer':['drawers'],'cabinet':['cupboard'],'bookshelf':['bookcase'],'shelf':['shelves'],'bed':['beds'],'window':['windows'],'wall':['walls'],'mirror':['mirrors'],'notebook':['note book','diary'],'invitation':['invitation card'],'case':['display case','glass case']}
COMPLEMENTI={'slow down','next door','somewhere','anywhere','go outside','hurry up','up stairs','upstairs','the infirmary go there','around there','under the vending machine','the left','the right','shoot'}      # non vogliono articolo
QUATTRO=set(); ORDINALI=dict(zip('one two three four five six seven'.split(),'first second third fourth fifth sixth seventh'.split()))
def nomi(n,altri):
    """[(nome senza articolo, distanza dall'originale)]"""
    b=re.sub(r'^the ','',n); o=collections.OrderedDict({b:0})
    def m(x,d):
        if x and x not in o: o[x]=d
    for x in altri: m(re.sub(r'^the ','',x),1)
    for x in list(o):
        r=re.match(r'(left|right|center|middle) (.+)$',x)
        if r:
            for c in({'center':['center {}','middle {}','{} in the middle','{} in the center'],'middle':['middle {}','{} in the middle','{} in the center']}.get(r[1]) or [r[1]+' {}','{} on the '+r[1],r[1]+' hand {}'] if not re.search(r'arm|leg|claw|eye|stomach',r[2]) else [r[1]+' {}']): m(c.format(r[2]),2)
        r=re.match(r'(.+) (?:on the|on your) (left|right)$',x)
        if r and not re.search(r'nearest|most|very|last|second|bottom|on ',r[1]): m(f'{r[2]} {r[1]}',2)
        r=re.match(r'(.+) in the middle$',x)
        if r: m('middle '+r[1],2); m('center '+r[1],2)
        r=re.match(r'(.+?) nearest on the (left|right)$',x)
        if r: m(f'nearest {r[1]} on the {r[2]}',2); m(f'closest {r[1]} on the {r[2]}',2); m(f'{r[1]} closest on the {r[2]}',2)
        r=re.match(r'(.+?) on the (?:most|very) (left|right)$',x)
        if r: m(f'{r[1]} on the far {r[2]}',2); m(f'far {r[2]} {r[1]}',2); m(f'last {r[1]} on the {r[2]}',3)
        r=re.match(r'last (.+?) on the (left|right)$',x)
        if r: m(f'{r[1]} on the far {r[2]}',2); m(f'far {r[2]} {r[1]}',2)
        r=re.match(r'(second) (.+?) from the (left|right)$',x) or re.match(r'(.+?) (second) from the (left|right)$',x)
        if r:
            a=r[2] if r[1]=='second' else r[1]; m(f'second {a} from the {r[3]}',2); m(f'{a} second from the {r[3]}',2); m(f'second {a} on the {r[3]}',2)
        r=re.match(r'(.+) (one|two|three|four|five|six|seven|eight|nine|ten|twelve)$',x)
        if r and not re.search(r'number|enemy',r[1]) and len(r[1])>1: m(f'{r[1]} number {r[2]}',2)
        r=re.match(r'(.+) closer to you$',x)
        if r: m(f'{r[1]} closest to you',2); m('closest '+r[1],2); m('nearest '+r[1],2)
        r=re.match(r'(.+) in the back$',x)
        if r: m('back '+r[1],2); m(r[1]+' at the back',2)
    # quattro in fila ("left locker", "second locker from the left/right", "right locker"): si contano anche da un capo all'altro. Le celle, le teche, i portelli hanno il numero: "cell one", "the first cell"
    r=re.match(r'(left|right) (.+)$',b); q=re.match(r'second (.+) from the (left|right)$',b)
    if r and r[2] in QUATTRO:
        x=r[2]; [m(y,4) for y in ((f'first {x}',f'first {x} from the left',f'first {x} on the left',f'{x} one',f'{x} number one',f'fourth {x} from the right',f'leftmost {x}') if r[1]=='left' else (f'last {x}',f'fourth {x}',f'fourth {x} from the left',f'last {x} from the left',f'first {x} from the right',f'first {x} on the right',f'last {x} on the right',f'{x} four',f'{x} number four',f'rightmost {x}'))]
    if q and q[1] in QUATTRO:
        x=q[1]; [m(y,4) for y in ((f'second {x}',f'{x} two',f'{x} number two',f'third {x} from the right') if q[2]=='left' else (f'third {x}',f'third {x} from the left',f'third {x} on the left',f'{x} three',f'{x} number three'))]
    r=re.match(r'(holding cell|case|hatch|exit|vip seat|shutter) (one|two|three|four|five|six|seven)$',b)
    if r: m(ORDINALI[r[2]]+' '+r[1],4)
    r=re.match(r'holding cell (one|two|three)$',b)
    if r: m('cell '+r[1],1); m('cell number '+r[1],2); m(ORDINALI[r[1]]+' cell',2)
    for x in list(o):
        for y in COSE.get(x,[]): m(y,o[x]+3)
    r=re.match(r'guest room (\w+)$',b)
    if r: m('room '+r[1],3)
    return list(o.items())
def frase(verbo,n,altri):
    """[(frase, distanza)] per verbo + cosa"""
    v=verbo.lower().strip(); q=piana(n); o=[(piana(verbo)+' '+q,0)]
    if q=='slow down' : return o+[(x,2) for x in('walk slowly','walk slower','slow down','go slowly','go slower','walk more slowly','take it slow')]
    if q=='hurry up': return o+[(x,2) for x in(piana(verbo)+' faster','hurry up','hurry','move it','faster')]
    if q=='go outside': return o+[(x,2) for x in(piana(verbo)+' outside','go outside','get outside','go out','step outside')]
    if q in('up stairs','upstairs'): return o+[(piana(verbo)+' upstairs',1),(piana(verbo)+' up the stairs',2),('go upstairs',2)]
    if q in('second floor','first floor') and v=='go to':      # "go upstairs": in italiano "sali di sopra"
        su=q=='second floor'; o+=[(x,4) for x in(('go upstairs','go up the stairs','go up','head upstairs','climb the stairs','take the stairs up') if su else ('go downstairs','go down the stairs','go down','head downstairs','take the stairs down'))]
    if q=='around there': return o+[(x,2) for x in(piana(verbo)+' around','look around there','look around','check around','check around you','look around you','look around the room','check the room','search the room','search around there')]
    if q=='the infirmary go there': q='infirmary'
    if q in('the left','the right') and v in DOVE:
        k=q[4:]; w=piana(verbo).replace(' to the','').replace(' to',''); return o+[(w+' '+k,1),(w+' to the '+k,1),(w+' to your '+k,2)]
    if q=='under the vending machine':
        return o+[(f'{w} {u} the vending machine',2) for w in('look','check','search') for u in('under','underneath','below')]
    if q=='shoot':      # look right + shoot
        k=v.split()[-1]
        if k=='back': return o+[(x,2) for x in('look back and shoot','shoot behind you','shoot the one behind you','shoot the enemy behind you','turn around and shoot','shoot backwards')]
        return o+[(x,2) for x in(f'look {k} and shoot',f'shoot {k}',f'shoot to the {k}',f'shoot to your {k}',f'shoot the one on the {k}',f'shoot the enemy on the {k}',f'shoot on the {k}',f'fire {k}',f'turn {k} and shoot')]
    F=VERBI.get(v) or [piana(verbo)+' {n}']; dentro=q in COMPLEMENTI
    for i,f in enumerate(F):
        for x,d in ([(q,0)] if dentro else nomi(q,altri)):
            k=d+(i and i+1)
            if dentro or x.split()[0] in('somewhere','anywhere'): o.append((re.sub(r' (to|towards|on) \{n\}',' {n}',f).format(n=x) if v in DOVE else f.format(n=x),k)); continue
            if d>=4 and i>2: continue      # i nomi lontani solo con i verbi vicini: elenchi piu' piccoli
            o.append((f.format(n='the '+x),k))
            if ' some ' not in f or 1: o.append((f.format(n=x),k+.5))
            if v not in DOVE and i==0 and d<2 and len(x.split())<3: o.append((f.format(n='that '+x),k+1))
    return o
def chi(p):      # "enemy one" -> le maniere di dirlo
    k=p.split()[-1]; O={'one':'first','two':'second','three':'third'}[k]
    return [p,O+' enemy',O+' one'] if p.startswith('enemy') else [p,O+' one']
def bersaglio(p,n,altri):
    o=[]
    for i,c in enumerate(chi(p)):
        for x,d in nomi(n,altri):
            t='' if c==p else 'the '; k=d+i*2; o+=[(f'{t}{c} {x}',k),(f"{t}{c}'s {x}",k+1)]
            if d<3: o+=[(f'{x} of {t}{c}',k+1.5),(f'the {x} of {t}{c}',k+1.5)]
            if d<3: o+=[(f'the {c} {x}',k+1.2)] if t=='' else []
    return o
# --- frasi intere: altre maniere di dirle, oltre a quelle della grammatica
MODI={'recover':['heal','heal yourself','recover your health','use a capsule','patch yourself up','treat your wounds','take care of your wounds','use the heal capsule'],'consultation':['advice','i need advice','i need some advice','give me some advice','help me understand','consult'],'look around':['take a look around','look around you'],'rio':['hey rio','rio are you there'],
 'stop':['stop there','stop right there','freeze','hold it','stop moving'],'go left':['head left','go to the left','go to your left'],'go right':['head right','go to the right','go to your right'],'turn left':['turn to the left','turn to your left'],'turn right':['turn to the right','turn to your right'],
 'sit down':['sit','have a seat','take a seat'],'get up':['stand up','get on your feet'],'wake up':['wake up rio'],'wait':['wait there','wait a second','wait a moment','stay there'],'hello':['hello there','hi there'],'thank you':['thank you very much','thank you so much'],
 'reload':['reload the gun','reload your gun','reload your weapon'],'dodge':['evade','dodge it','get out of the way'],'dodge left':['dodge to the left','evade left'],'dodge right':['dodge to the right','evade right'],'move left':['move to the left'],'move right':['move to the right'],'hide':['hide yourself','go hide'],
 'read it':['read that'],'open it':['open that'],'take it':['grab it','take that','pick it up'],'use it':['use that'],'close it':['close that','shut it'],'break it':['smash it','destroy it','break that'],'turn it off':['switch it off','turn that off'],'turn it on':['switch it on','turn that on'],
 'turn on the light':['switch on the light','turn the light on','switch the light on'],'turn on the lights':['switch on the lights','turn the lights on'],'turn on the power':['switch on the power','turn the power on','restore the power'],'open the shutter':['raise the shutter'],'exit the room':['get out of the room','go out of the room','go out the door','exit','leave','get out','go out','leave now','get out of there',"let's leave","let's get out","let's go out"],'leave the room':['leave this room',"let's leave the room",'walk out of the room'],'front':['forward','go forward','move forward','go ahead','keep going','straight ahead','go straight','go straight ahead'],
 'drugs':['medicines','meds','pills','pill','tablets','a pill'],'nurse':['a nurse'],'bed':['stretcher','stretchers','gurney','cot'],
 'change clothes':['change your clothes','get changed'],'read the magazine':['read the book'],'say it again':['say that again','repeat that'],'i understand':['i get it'],'calm down':['stay calm'],'be careful':['watch out','look out'],'sleep':['go to sleep','lie down'],'jump':['leap'],'kill him':['kill it'],"i don't know":['i do not know',"i've no idea"],
 'yes':['yep','yes please','affirmative'],'no':['no thanks','no thank you'],'okay':['ok','all right'],'one more time':['once more','once again'],'say the code':['tell me the code',"what's the code"],"let's go":['come on let\'s go'],'push the button':['press the button','hit the button'],'press the button':['push the button','hit the button']}
VERBALI=set('go head walk run dash sprint rush hurry return get advance move proceed continue keep check examine inspect investigate look take have observe search peek push shift use operate activate grab pick lift fetch shoot blast fire open break destroy smash wreck bash close shut hide try clean wipe read talk speak start turn switch eat taste drink press sit stand wake stop wait throw put wear strip bathe wash rip tip flip knock dodge evade jump leap climb ride buy eat find rub blow bring kick punch reload heal recover flee escape exit leave approach step back up raise'.split())
# --- parole di contorno, dall'italiano (stessa riga dell'elenco: P prima, M modi gentili, S dopo, C cortesia, L fra due ordini)
CONTORNO={'P':{'rio':['rio','hey rio'],'ehi':['hey'],'ciao':['hi','hello'],'a_proposito':['by the way'],'adesso':['now'],'ora':['now'],'allora':['so','then','well'],'ascolta':['listen'],'aspetta':['wait'],'certo':['sure','of course'],'comunque':['anyway'],"d'accordo":['alright','all right'],'dai':['come on'],'e':['and'],'grazie':['thanks'],'ma':['but'],'mi_dispiace':["i'm sorry"],'mi_dispiace_ma':["i'm sorry but",'sorry but'],
 'no':['no'],'ok':['ok','okay'],'ok_ma':['ok but','okay but'],'per_favore':['please'],'perfetto':['perfect'],'presto':['quick','quickly'],'prima':['first'],'quindi':['so'],'rio_adesso':['rio now'],'rio_dai':['rio come on'],'rio_presto':['rio quick'],'rio_svelta':['rio hurry'],'scusa':['sorry','excuse me'],'senti':['listen','look'],'si':['yes','yeah'],'si_ma':['yes but','yeah but'],
 'stai_tranquilla':['calm down','relax'],'tranquilla':["don't worry"],'subito':['right now'],'svelta':['hurry','hurry up'],'veloce':['fast'],'va_bene':['alright','fine'],'chissa':['i wonder'],'secondo_te':['do you think'],'una_domanda':['one question'],'volevo_chiederti':['i wanted to ask you'],'vorrei_sapere':["i'd like to know"],'vorrei_chiederti':["i'd like to ask you"],'forza':['go on'],'su':['come on']},
 'M':{'puoi':['can you','can you please'],'potresti':['could you','could you please','would you','will you'],'devi':['you have to','you must','you need to'],'dovresti':['you should'],'prova_a':['try to','try and'],'cerca_di':['try to'],'riesci_a':['can you','are you able to']},
 'S':{'rio':['rio'],'adesso':['now'],'ora':['now'],'ancora':['again'],'dai':['come on'],'di_preciso':['exactly'],'esattamente':['exactly'],'forza':['come on'],'in_fretta':['quickly'],'presto':['quick'],'secondo_te':['do you think'],'subito':['right now','right away'],'svelta':['hurry'],'veloce':['fast']},
 'C':{'per_favore':['please'],'per_piacere':['if you can']},'L':{'dopo':['after that'],'e':['and'],'e_poi':['and then'],'poi':['then'],'e_quindi':['and'],'e_subito':['and quickly'],'e_subito_dopo':['and right after']}}
fr=carica_frasario(); K=fr.chiave
_r={}
def segni(nome):
    """voce -> segno secondo la grammatica del gioco, o {} se non si puo'"""
    n=re.sub(r'^\d{3}-','',nome)
    if n not in _r:
        try: r=fr.risultato(n)
        except Exception: _r[n]=None; return None
        s={}
        for k,v in r.contesto.voci.items():
            try: s[k]=r.segno([v])
            except Exception: pass
        _r[n]=(r,s)
    return _r[n]
SECONDE=set()
DOMANDA=re.compile(r"(why|what|how|where|who|when|which|do|does|did|is|are|was|were|can|could|would|will|should|you|i|i'm|i'll|i'd|we|he|she|they|it|it's)\b(?! need you to)")      # una domanda o un racconto non vale mai come ordine, anche se la grammatica del gioco lo accettava
def leggi_it(f):
    righe=[l.rstrip('\r\n').split('\t') for l in open(f,encoding='utf-8')]; N=collections.OrderedDict()
    for a in righe:
        if a[0]=='F': x=N.setdefault(a[2],dict(can=collections.OrderedDict(),voci=a[3],inf=0,cor=0)); x['can'][a[6]]=1; x['inf']|=a[4]=='1'; x['cor']|=a[5]=='1'; x['voci']=min(x['voci'],a[3])
    return righe,N
GIUNTE=collections.defaultdict(list)
if os.path.exists(QUI+'/lingue/en/giunte_elenchi.tsv'):
    for l in open(QUI+'/lingue/en/giunte_elenchi.tsv',encoding='utf-8'): a_=l.rstrip('\r\n').split('\t'); GIUNTE[a_[0]].append((a_[1],a_[2]))
def elenco(f,nome):
    righe,N=leggi_it(f); g=segni(nome); r,s=g or (None,{}); testo={}; buone={}; conf=0
    per=collections.defaultdict(list)
    for k,z in s.items():
        if z: per[repr(z)].append(k)
    # la grammatica vale solo se da' lo stesso segno a tutte le voci di un numero (gli elenchi NNN- sono di un'altra scena)
    def segno(p):
        try: return repr(r.segno([r.contesto.voci[K(x)] for x in p.split('|')]))
        except Exception: return None
    fida=bool(r) and all(len({segno(c) for c in x['can']})==1 for x in N.values())
    def pari(p): return [piana(k) for k in per.get(repr(s.get(K(p))),[]) if k!=K(p) and k in SECONDE and len(k.split())<6 and piana(k) not in COMPLEMENTI and piana(k).split()[0] not in VERBALI] if fida and s.get(K(p)) else []
    def metti(t,d,n,c,verbo):
        nonlocal conf
        t=re.sub(r'\s+',' ',t).strip(); v=testo.get(t)
        if not t: return
        if v and v[1]!=n: buone.setdefault(t,set()).update((v[1],n))
        if v is None or d<v[0]: testo[t]=(d,n,c,verbo)
    tutti={piana(p) for x in N.values() for c in x['can'] for p in c.split('|')}; QUATTRO.clear()
    QUATTRO.update(x[5:] for x in tutti if x.startswith('left ') and {'right '+x[5:],'second %s from the left'%x[5:],'second %s from the right'%x[5:]}<=tutti)
    parole=nome in('os_1811','os_1812')      # gli enigmi dell'infermeria: cose da nominare, anche al plurale (in italiano ci sono)
    for n,x in N.items():
        fatti=set()
        for c in x['can']:
            p=c.split('|'); v=x['cor'] or x['inf']
            if len(p)==1:
                q=piana(c); L=[(q,0)]+([('the '+q,1)] if not x['cor'] and len(q.split())<4 and K(c) in SECONDE and not q.startswith('the ') else [])
                if K(c) in SECONDE and q not in COMPLEMENTI: L+=[(w+y,d+.5+(w!='')*.5) for y,d in nomi(q,pari(c)) if d for w in('','the ')]
                L+=[(y,2) for y in MODI.get(q,[])]
                if parole and not v and q.isalpha() and len(q)>2 and q not in VERBALI and not DOMANDA.match(q) and q not in('rio','pardon','consultation','betty','tnt','front','back'): L.append(({'knife':'knives','gauze':'gauzes'}.get(q) or (q[:-1] if q.endswith('s') and not q.endswith('ss') else q+('es' if re.search(r'(s|x|ch|sh)$',q) else 's')),3))      # le parole degli enigmi, anche al plurale
                if fida:
                    for k in per.get(repr(s.get(K(c))),[]):
                        if k!=K(c) and not (v and DOMANDA.match(piana(k))): y=piana(k); L.append((y,1)); L+=[(z,2.5) for z in MODI.get(y,[])]
            elif p[0].lower() in('one','two','three','four','five','six','seven'):
                w=p[0].lower(); k='left' if re.search(r'left|counter',p[1].lower()) else 'right'; z=' click' if w=='one' else ' clicks'
                L=[(piana(w+' '+p[1]),0)]+[(y,1) for y in(f'{w} to the {k}',f'{w} {k}',f'{k} {w}',f'turn {w} to the {k}',f'turn {k} {w}',f'turn it {w} to the {k}',f'turn the dial {w} to the {k}',f'{w} {"counterclockwise" if k=="left" else "clockwise"}',f'{w}{z} to the {k}',f'turn it {w}{z} to the {k}',f'turn {w} {"counterclockwise" if k=="left" else "clockwise"}')]
            elif p[0].lower()=='candy': L=[('candy strawberry',0),('strawberry candy',0),('the strawberry candy',1),('strawberry candies',1)]
            elif re.match(r'(enemy|number) (one|two|three)$',p[0].lower()): L=bersaglio(p[0].lower(),piana(p[1]),pari(p[1]))
            elif len(p)==3 or re.match(r'(enemy|number) (one|two|three)$',p[1].lower()):
                B=bersaglio(p[1].lower(),piana(p[2]),pari(p[2])) if len(p)==3 else [(y if y==p[1].lower() else 'the '+y,j*2) for j,y in enumerate(chi(p[1].lower()))]
                L=[(f'{w} {y}',d+j*2) for j,w in enumerate(['shoot','shoot at'] if 'shoot' in p[0].lower() else ['fire at','fire on'] if 'fire' in p[0].lower() else [piana(p[0])]) for y,d in B]
            else: L=frase(p[0],p[1],pari(p[1]))
            for t,d in L: metti(t,d,n,c,v)
    for ordine_,t in GIUNTE.get(nome,()):   # le voci con cui Rio chiama gli ordini (giunte_inglesi.py): solo se la frase non c'e' gia'
        q=next(((n,c) for n,x in N.items() for c in x['can'] if c.lower().replace('|',' + ')==ordine_),None)
        if q and t not in testo and 'the '+t not in testo: metti(t,3,q[0],q[1],N[q[0]]['cor'] or N[q[0]]['inf'])
    o=[]; cop=set()
    for t,(d,n,c,v) in testo.items():
        x=N[n]; cop.add(n); verbo=t.split()[0] in VERBALI
        o.append((int(n) if n.isdigit() else 0,d,f"F\t_{t.replace(' ','_')}\t{n}\t{x['voci']}\t{int(verbo and x['inf'])}\t{int(x['cor'])}\t{c}\t{t}"))
    ordine={n:i for i,n in enumerate(N)}; o.sort(key=lambda z:(z[0],z[1])); fuori=[z[2] for z in o]; visti=set()
    for a in righe:
        if a[0]=='F': continue
        if a[0] in CONTORNO:
            for y in CONTORNO[a[0]].get(a[1].lstrip('_'),[]):
                if (a[0],y) not in visti: visti.add((a[0],y)); fuori.append(a[0]+'\t_'+y.replace(' ','_'))
        elif a[0]: fuori.append('\t'.join(a))
    for y in('please','ok','okay'):      # in inglese "please" sta davanti: vale per ogni elenco
        if ('P',y) not in visti: fuori.append('P\t_'+y)
    pari_merito=[(t,sorted(q)) for t,q in buone.items()]
    return fuori,len(N),[n for n in N if n not in cop],pari_merito,{n:list(N[n]['can'])[:3] for n in N}
if __name__=='__main__':
    A=[a for a in sys.argv[1:] if a[0]!='-']; F=sorted(glob.glob(QUI+'/italian/commands/*.tsv'))
    for f in F:
        for l in open(f,encoding='utf-8'):
            a=l.split('\t')
            if a[0]=='F' and '|' in a[6]: SECONDE.update(K(x) for x in a[6].split('|')[1:])
    lavoro=[(f,QUI+'/english/commands/'+os.path.basename(f)) for f in F if not A or os.path.basename(f)[:-4] in A]
    if '--stanze' in sys.argv: lavoro+=[(f,QUI+'/lingue/en/file/'+f.replace('\\','/')[len(QUI)+1:]) for f in sorted(glob.glob(QUI+'/stanze/*/commands/*.tsv'))]
    tot=collections.Counter(); perse=[]; dubbi=collections.Counter(); piu=[]
    for f,g in lavoro:
        o,n,manca,pm,can=elenco(f,os.path.basename(f)[:-4]); os.makedirs(os.path.dirname(g),exist_ok=True); open(g,'w',encoding='utf-8',newline='\n').write('\n'.join(o)+'\n')
        k=sum(x[0]=='F' for x in o); tot.update(elenchi=1,ordini=n,frasi=k,persi=len(manca)); piu.append((k,os.path.basename(f))); perse+=[(os.path.basename(f),can[m]) for m in manca]
        for t,q in pm: dubbi[t+' = '+' / '.join(can[z][0] for z in q)]+=1
    print(dict(tot),'| ordini rimasti senza frase:',perse[:12]); print('frasi contese (vince la piu\' vicina all\'originale):',len(dubbi)); print('piu\' grandi',sorted(piu)[-6:])
    if '--contese' in sys.argv: [print(n,t) for t,n in dubbi.most_common(80)]
