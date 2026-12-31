# GENERATO da strumenti/lingua.py: si cambia cervello/spunti.py o lingue/en/
# Di che cosa parla Rio quando parla per prima (iniziativa.py): i temi, e il quaderno di quelli gia' usati.
# Un tema non torna mai nella stessa partita ne' in quella dopo, nemmeno ricaricando un salvataggio: per questo il quaderno (temi_di_rio.json) sta accanto ai diari e NON segue i salvataggi. Finiti i temi, nei silenzi sta zitta.
# FATTI: ognuno vale solo se la sua prova e' scritta nella scheda di adesso: cosi' un tema non puo' dire una cosa che in quel momento della storia lei non puo' ancora dire.
import json, os, re

DA_SOLA = 3600   # "mi sento meno sola", "la tua voce mi fa comodo": al massimo una volta all'ora
# (tema, va bene anche quando il momento e' serio, prova nella scheda, che cosa dire, come si riconosce in una frase)
FATTI = (
    ('chip', 0, r'\bcollect\w* (?:\w+ )?chips|chip collect', 'you collect chips, like half the world', r"\bcollect\w*"),
    ('rivista', 0, r'(?:entertainment|showbiz|show business|celebrity|gossip) magazine', 'you read an entertainment magazine now and then', r"\bmagazines?\b(?! .*lights?\b)"),
    ('caffe', 0, r'(?:splash|drop|dash|bit|touch|little) (?:of )?milk', 'how you like your coffee, which you miss right now', r"\bcoffee\b"),
    ('vino', 0, r'synthetic wine', 'the hotel\'s synthetic wine, which is terrible', r"\bwine\b"),
    ('formaggio', 0, r'cheese', 'you really don\'t like cheese', r"\bcheese\w*"),
    ('fumo', 0, r'smok(?:e|ing)', 'you can\'t stand smoke', r"\bsmok(?:e|es|ing|ers?)\b"),
    ('macchine', 0, r'machines (?:and|or) computers|computers (?:and|or) machines', 'you don\'t know a thing about machines and computers', r"\btechnolog\w*|\b(?:hopeless|useless|terrible|no good|bad) (?:with|at) (?:machines?|computers?|tech\w*|gadgets?)\b"),
    ('altezze', 1, r'(?:scared|afraid|fear|terrified) of heights', 'your fear of heights, on a space station', r"\bheights\b|\bvertigo\b"),
    ('buio', 1, r'of the dark\b|\bthe dark\b', 'you\'ve never liked the dark', r"\bthe dark\b|\bdarkness\b"),
    ('bagni', 0, r'(?:bath|rest)rooms? at night', 'you don\'t love going into bathrooms at night', r"\b(?:bath|rest)rooms? at night\b"),
    ('fantasmi', 0, r'ghosts?', 'you act tough about ghosts', r"\bghosts?\b"),
    ('pulire', 0, r'hate clean', 'you\'re tidy but you hate cleaning', r"\bclean(?:ing)?\b(?! (?:shot|slate|break))"),
    ('soldi', 0, r'(?:a|any|no|one) (?:dime|cent|penny|money|buck)|broke\b', 'you don\'t have a dime on you', r"\bmoney\b|\bdime\b|\bpenny\b|\bi am (?:\w+ )?broke\b"),
    ('gatto', 0, r'(?:agile|nimble|quick|graceful) as a cat|like a cat', 'you\'re as nimble as a cat', r"\bagile\b|\bnimble\b|\b(?:like|as) a cat\b"),
    ('decidere', 1, r'decid(?:e|ing) (?:fast|quickly|in a hurry)|(?:quick|snap|fast) decision', 'you\'re a disaster at deciding in a hurry', r"\bdecid\w*|\bdecisions?\b|\bindecisive\b"),
    ('pochi_mesi', 0, r'(?:few|couple of) months', 'you\'ve only worked here a few months, and tonight\'s the first time you\'ve served real guests', r"\b(?:few|couple of) months\b|\breal guests\b"),
    ('riso', 0, r'(?:overcooked|mushy|soggy) rice', 'last night\'s mushy rice in the staff cafeteria', r"\brice\b|\bcafeteria\b"),
    ('caraffa', 0, r'(?:pitcher|jug|carafe)', 'the pitcher of water you spilled on the prime minister\'s chair at rehearsal', r"\bpitcher\b|\bjug\b|\bcarafe\b|\b(?:prime minister|premier) s chair\b"),
    ('finestra', 0, r'open (?:a|the) window', 'the gentleman who wanted you to open a window for him tonight, in space', r"\bopen(?:ed|ing)? (?:\w+ ){0,2}?(?:a|the) window\b"),
    ('scarpe', 0, r'shoes[^.]{0,40}\bnew\b|\bnew\b[^.]{0,40}shoes', 'the brand-new shoes that go with the uniform', r"\bshoes?\b"),
    ('panino', 0, r'yakisoba|(?:fried|stir ?fried) (?:noodles|spaghetti)|noodle sandwich', 'your favorite food, a sandwich with fried noodles in it', r"\bsandwich\w*|\bnoodles?\b|\bspaghetti\b"),
    ('dipingere', 0, r'oil paint|paint(?:ing)? (?:in|with) oils?', 'this year you\'re into oil painting', r"\bpaint(?:s|ing|ings)?\b|\bin oils\b"),
    ('cucinare', 0, r'last year[^.]{0,40}cook|cook\w*[^.]{0,30}last year', 'last year you got into cooking', r"\bcook(?:ing|ed)?\b"),
    ('statura', 0, r'cheat', 'you used to cheat when they measured your height', r"\bcheat(?:ed|ing)?\b|\bmeasur\w*"),
    ('in_fila', 1, r'line (?:things|everything|stuff|it all|them) up|lin(?:e|ing) up', 'when you\'re nervous you line up whatever\'s in front of you', r"\blin(?:e|ed|ing) (?:\w+ ){0,3}?up\b|\bin a row\b|\bnapkins?\b"),
    ('lucina', 0, r'night[ -]?light|(?:little|small) light on', 'you sleep with a night-light on', r"\bnight ?lights?\b|\b(?:little|small) light on\b"),
    ('regali', 0, r'wrap', 'you\'re terrible at wrapping presents', r"\bwrap(?:s|ped|ping)?\b|\bbows?\b"),
    ('luci_natale', 0, r'(?:christmas|twinkl\w+|string|little|fairy) lights', 'you\'ve always loved Christmas lights', r"\b(?:christmas|twinkl\w+|string|fairy) lights\b"),
    ('doccia', 0, r'shower', 'the really long shower you\'re going to take when you get home', r"\bshowers?\b"),
    ('dormire', 0, r'(?:then|and) sleep|go to sleep|to sleep', 'how long you\'re going to sleep once you\'re home', r"\b(?:to|will|gonna) sleep\b|\bsleep for\b"),
    ('lingue', 0, r'half[ -]german', 'you\'re half German and half Japanese', r"\bgerman\w*"),
    ('caratteri', 0, r'characters|kanji', 'you speak Japanese, but there are characters you can\'t read', r"\bcharacters\b|\bkanji\b"),
    ('giappone', 0, r'in japan[^.]{0,60}apartment|apartment[^.]{0,40}japan', 'you lived in an apartment in Japan', r"\bin japan\b|\bapartments?\b"),
    ('stanzetta', 0, r'(?:little|small|tiny) room', 'the tiny room you have in the staff section', r"\b(?:little|small|tiny) room\b"),
    ('capelli', 0, r'short hair|bangs|fringe', 'your hair, after a night like this', r"\bhair\b|\bbangs\b"),
    ('divisa', 0, r'ocher|ochre|mustard', 'the yellow of your uniform, which you didn\'t pick', r"\byellow\b|\bapron\b"),
    ('nastrino', 0, r'ribbon', 'the high collar with the ribbon, which is choking you', r"\bribbon\b|\bcollar\b"),
    ('nomi', 1, r'names (?:just |only )?make', 'why you call them operator and not by name', r"\bby (?:your |my |their )?(?:first )?names?\b|\bnames make\b"),
    ('maestrina', 0, r'schoolteacher|school ?marm|teacher|lectur', 'you get a little bossy schoolteacher with them now and then, and you know it', r"\bschool ?teacher\b|\bschool ?marm\b|\bbossy\b|\blectur\w*"),
    ('telecamere', 1, r'(?:see|sees|watch|watches|watching) you (?:through|on|from) the (?:security )?cameras', 'what it feels like to be watched through the cameras', r"\bcameras?\b"),
    ('patto', 1, r'legs and (?:the|a) gun|(?:the|your) legs', 'you bring the legs and they bring the eyes', r"\blegs\b.*\beyes\b|\beyes\b.*\blegs\b"),
    ('vassoio', 0, r'tray', 'you walked right past them with your tray at the party, and you didn\'t know who they were', r"\btrays?\b|\bcocktails?\b"),
    ('parolacce', 0, r'(?:never|not|n\'t) (?:swear|curse|cuss)|swear', 'you don\'t swear, not even tonight', r"\bswear(?:ing)?\b(?! (?:to|that|i|it))|\bcurs(?:e|ing)\b|\bcuss\w*"),
    ('si_vede', 1, r'(?:hate|bother|don\'t like)[^.]{0,40}\bshow', 'you\'re scared and you hate that it shows', r"\b(?:it|that) shows\b|\blet it show\b|\bif it shows\b"),
    ('testarda', 1, r'stubborn', 'you\'re stubborn', r"\bstubborn\w*"),
    ('amici', 1, r'mak(?:e|ing) friends', 'you have a hard time making friends', r"\bfriends?\b|\bfriendship\b"),
    ('vigilia', 0, r'christmas eve', 'it\'s Christmas Eve, and this is how you\'re spending it', r"\bchristmas eve\b"),
    ('gradini', 0, r'(?:tell|say|call)\w*[^.]{0,25}(?:like it is|as it is|the way (?:it|they)|how it is|straight)', 'you always tell it like it is, even when you\'d be better off keeping quiet', r"\b(?:like|the way|how) it is\b|\bspeak my mind\b|\bsugar ?coat\w*"))
_CHIEDI = 'Ask them one single, specific question about their life, about this: %s. If they\'ve already told you about it, ask about something else.'
DOMANDE = tuple(('chiede:' + k, 0, '', t, r) for k, t, r in (
    ('mattina', 'what their mornings are like, right after they wake up', r"\bbreakfast\b|\bwhen you wake up\b|\bfirst thing in the morning\b"), ('musica', 'what music they listen to', r"\b(?:what|which) (?:\w+ )?(?:music|songs?|bands?)\b"), ('cibo', 'what they cook when they\'re on their own', r"\bdo you cook\b|\bcook for yourself\b"),
    ('bambino', 'what they were like as a kid', r"\bas a (?:kid|child)\b|\bwhen you were (?:little|a kid|a child|small)\b"), ('scuola', 'what they were like in school', r"\b(?:in|at) (?:high )?school\b"), ('casa', 'what the place where they live is like', r"\bwhere (?:do )?you live\b|\byour place\b"), ('mare', 'whether they\'re a beach person or a mountain person', r"\bmountains?\b"),
    ('viaggio', 'the trip they remember best', r"\btrips?\b|\btravel\w*"), ('ridere', 'what makes them laugh', r"\bmakes you laugh\b"), ('collezione', 'something they\'ve kept for years and would never throw away', r"\bthrow (?:it )?away\b|\bget rid of\b"), ('mani', 'what they\'re good at doing with their hands', r"\bwith your hands\b"),
    ('domenica', 'how they spend their Sundays', r"\bsundays?\b"), ('sbaglio', 'an embarrassing moment they still remember', r"\bembarrass\w*"), ('sonno', 'whether they sleep well or toss and turn', r"\b(?:do|are) you sleep\w*\b|\btoss and turn\b"), ('natale', 'where they spent Christmas when they were little', r"\bchristmas(?:es)?\b(?! (?:eve|lights?|tree|party)\b)"),
    ('freddo', 'whether the heat or the cold bothers them more', r"\bthe cold\b"), ('primo_lavoro', 'the first job they ever had', r"\bfirst job\b"), ('vicini', 'what their neighbors are like', r"\bneighbou?rs?\b"), ('pigrizia', 'the thing they always put off', r"\bput(?:ting)? (?:it |things )?off\b"),
    ('estate', 'the best summer they remember', r"\bsummers?\b"), ('odori', 'a smell that takes them back home', r"\bsmells?\b"), ('nonni', 'whether they ever knew their grandparents', r"\bgrand(?:parents?|mothers?|fathers?|mas?|pas?)\b"), ('gioco', 'what they used to play as a kid', r"\b(?:did|used) (?:you )?(?:to )?play\b"), ('bici', 'whether they can ride a bike', r"\bbikes?\b|\bbicycles?\b"),
    ('pioggia', 'what they do when it rains', r"\brain(?:s|ing|y)?\b"), ('regalo', 'the strangest present anyone ever gave them', r"\bpresents?\b|\bgifts?\b"), ('ballo', 'whether they can dance', r"\bdanc(?:e|es|ing)\b"), ('sera', 'what they do at night, before they go to sleep', r"\bbefore (?:bed|you (?:go to )?sleep)\b"), ('disordine', 'whether they\'re neat or leave everything lying around', r"\bmess(?:y)?\b|\bneat\b|\btidy\b"),
    ('superstizione', 'whether they\'re superstitious', r"\bsuperstitio\w*|\blucky charm\b"), ('lettere', 'whether they still write to anyone by hand', r"\bby hand\b|\bhandwritten\b"), ('ritardo', 'whether they\'re the type who shows up late', r"\b(?:running|show up|always) late\b"), ('fame', 'what they\'d eat right now if they could', r"\bwould you eat\b"), ('coraggio', 'the bravest thing they did before tonight', r"\bbrav(?:e|est|er|ery)\b"),
    ('stelle', 'whether they used to look at the stars from home', r"\bstars\b"), ('consiglio', 'the best advice anyone ever gave them', r"\badvice\b"), ('piante', 'whether plants survive with them', r"\bplants?\b"), ('voto', 'the subject they were terrible at', r"\bsubjects?\b"), ('casa_sua', 'the first thing they\'ll do when they get home', r"\b(?:when )?you get home\b")))
STATI = (
    ('silenzio', 1, '', 'Tell them, in your own way, that you can hear how quiet it is on the radio.', r"\bsilen(?:ce|t)\b|\b(?:so|too|awfully|really) quiet\b|\bgone quiet\b"),
    ('come_sta', 1, '', 'Ask them how they\'re doing, but in your own words: not just "how are you".', r"\b(?:everything|you) (?:all right|okay|ok|alright)\b|\bbreath\w*|\bpassed out\b|\bfaint\w*|\bholding up\b|\bhang in there\b|\bout of breath\b"),
    ('compagnia', 1, '', 'Admit something you normally wouldn\'t: that it helps to hear their voice.', None),
    ('festa', 0, '', 'Something funny from tonight, before it all went wrong, as seen by the one waiting tables. Nobody dead.', None))
# per lo scontro appena finito: che cosa le resta addosso
SCONTRI = tuple(('scontro:' + k, 1, '', t, r) for k, t, r in (
    ('mani', 'your hands, which won\'t stay still', r"\bshak(?:e|es|ing|y)\b|\btrembl\w*"), ('voce', 'what it was like to hear them telling you where to shoot', r"\btiming\b"), ('mestiere', 'until tonight you carried plates, and now you shoot', r"\bplates\b|\bwait(?:ed|ing)? tables\b|\bwaitress\b|\bserv(?:ed|ing) (?:drinks|dinner|people|guests)\b"), ('ridere', 'you feel like laughing from sheer nerves', r"\blaugh\w*|\bgiggl\w*"),
    ('gambe', 'your legs, which feel like jelly', r"\blegs\b|\bknees\b"), ('rabbia', 'more than scared, you got angry', r"\bangry\b|\banger\b|\b(?:so|got|made me|makes me|really) mad\b|\bfurious\b"), ('orecchie', 'the gunshots, which are still ringing in your ears', r"\bears?\b"), ('squadra', 'the two of you handle things better than you thought', r"\bteam\w*|\bthe two of us\b"),
    ('fretta', 'it was all over too fast to think', r"\b(?:so|too|that) (?:fast|quick\w*)\b"), ('abitudine', 'you don\'t want to get used to it', r"\b(?:get|getting|got) used to\b"), ('sangue_freddo', 'you were terrified, and you hope they couldn\'t hear it', r"\bterrified\b|\bpetrified\b"), ('cuore', 'your heart, which won\'t slow down', r"\bheart\b"),
    ('vivi', 'you\'re both still here, and that was no sure thing', r"\bstill (?:here|alive|standing|in one piece)\b"), ('maestro', 'they\'re not bad at this, for a beginner', r"\bbeginner\w*|\brookie\b|\bfirst timer\b")))
COMPAGNIA = re.compile(r"\b(?:less|not (?:\w+ ){0,3}?(?:so|as|that|quite so)?|so|no longer) ?(?:alone|lonely|small|lost)\b|\b(?:a friend|someone|somebody) (?:\w+ )?(?:next to|beside|with|near|by) me\b|\b(?:the )?only (?:one|person) left\b|\b(?:as if|like) you (?:are|were) (?:really |right )?here\b|\b(?:hear(?:ing)?|your voice|without (?:you|your voice)|talking to you)\b.{0,60}\b(?:makes? (?:me|it|things|this) (?:\w+ )?(?:better|easier)|helps?|feels? (?:good|nice|better)|company|comfort\w*|alone|calms? me)\b|\b(?:it is|feels) (?:\w+ )?(?:nice|good) to hear (?:you|your)\b|\bglad (?:\w+ )?(?:you are (?:here|there)|to hear)\b")
MIRA = re.compile(r"\baim\w*|\bleft eye\b|\bthe eye\b|\banatom\w*|\bsurge(?:on|ons|ry)\b|\bsurgical\b")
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
    s = scheda.replace('’', "'")
    return [t for t in gruppo if t[0] not in usati and (t[1] or not serio) and (not t[2] or re.search(t[2], s, re.I))]


def testo(t):
    """Lo spunto com'e' scritto nella domanda al modello"""
    if t[0].startswith('chiede:'):
        return _CHIEDI % t[3]
    return t[3] if t in STATI or t[0].startswith('stanza:') else 'One thing about you: %s. Say it however it comes, in your own words, without explaining why.' % t[3]
