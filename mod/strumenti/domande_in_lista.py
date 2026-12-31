# Scrive ../cervello/domande_in_lista.txt: le frasi delle liste italiane della prima stanza che il gioco deve mandare al cervello invece di trattarle come ordini.
# Sono le domande vere e proprie, le chiacchiere ("ciao", "ti odio") e pochi verbi senza la cosa ("leggilo", "prendi"), che il cervello capisce da quello che si e' appena detto.
# Restano al gioco, come oggi: gli ordini ("guarda cosa c'e' sul tavolo", "quello verde"), il passo ("corri", "sbrigati"), gli spari, le parole speciali e gli scioglilingua.
import os, re, sys
QUI = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(QUI, '..', 'cervello'); sys.path.insert(0, C)
import scena_013 as S
CHIACCHIERE = {'look around', 'rio', 'hello', 'hi', 'hey rio', 'hey you', "i'm sorry", 'thank you', 'listen', "how's life", "what are you doin'", 'what are you thinking about', "what's your sign?", 'i love you', 'i hate you',
               'fudge you', 'sleep with me', 'bark like a dog', 'this game sucks', 'i watch she spies', 'you are on she spies', 'kill yourself', 'suicide'}
VERBI_SOLI = {'open it', 'take it', 'read', 'check', 'look at', 'search', 'move', 'use', 'take', 'open', 'look in'}
MAI = {'she sells', 'break time', 'sexy pose', 'zoom in', 'camera check', 'microphone check', 'catergory game', 'hurry up', 'slow down', 'stop', 'get up', 'wake up', 'sit down', 'consultation', 'walk', 'run', 'dash', "let's walk", 'go to', 'go to the',
       'shoot', 'fire at', 'hide in', 'drink', 'recover', 'use a heal capsule', 'go back'}
from controlli import domanda_pura, vede_da_se
from percorsi import ITALIANO
from stanza_sim import norma
FARE = re.compile(r"^(?:\w+ ){0,2}?(?:guard\w*|ved[ie]\w*|controll\w*|va|vai|vacci|vieni|torn\w*|corr\w*|ritorn\w*|avvicin\w*|spost\w*|entr\w*|apr\w*|legg\w*|prend\w*|cerc\w*|esc\w*|dai|da'|esamin\w*|ispezion\w*|perlustr\w*|andiamo|puoi|potresti)\b")
r, mandate, resto = {}, {}, {}
for voc in S.VOCABOLARI.values():
    with open(os.path.join(ITALIANO, 'commands', voc + '.tsv'), encoding='utf-8') as fh:
        for x in fh:
            p = x.rstrip('\n').split('\t')
            if p[0] != 'F' or len(p) < 8:
                continue
            f, o = p[7], p[6].replace('|', ' + ').lower()
            domanda = (domanda_pura(f) or vede_da_se(f)) and not FARE.match(norma(f))
            chiede = re.match(r"(?:dove|vuoi|ti va|chi|come|quando|perche|quale|quanto|quant[iae])\b", norma(f)) and o not in CHIACCHIERE   # "dove esce la lattina", "vuoi un caffe'": domande per intero, anche se l'elenco le da' a un ordine
            if o not in MAI and (o in CHIACCHIERE or o in VERBI_SOLI or domanda) or chiede:
                r[f] = 1; mandate.setdefault(o, []).append(f)
with open(os.path.join(C, 'domande_in_lista.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('\n'.join(sorted(r)) + '\n')
print(len(r), 'frasi')
for o in sorted(mandate):
    print('%-34s %3d  %s' % (o, len(set(mandate[o])), ' / '.join(list(dict.fromkeys(mandate[o]))[:5])))
