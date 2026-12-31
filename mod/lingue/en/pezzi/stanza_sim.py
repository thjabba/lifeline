import detto
# ---- INGLESE: vedi lingue/en/GUIDA.md ("La forma del testo"). Le voci dell'elenco sono gia' in inglese (scena.etichetta_en).


def norma(t):
    """minuscole, contrazioni sciolte, niente accenti ne' punteggiatura: per confrontare le frasi"""
    t = senza_accenti(detto.contrazioni(t.replace('’', "'")).lower())
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', t).split())


def dentro(titolo, sezione=None):
    """'Security Room' -> 'in the Security Room', 'Guest Room 2' -> 'in Guest Room 2 (guest 1 section)': il nome della stanza, da mettere dopo "You are"."""
    t = titolo.strip()
    da_solo = re.search(r"(?:\s|^)(?:\d+|[A-D]|one|two|three|four|five|six|seven|eight|nine|ten)$", t, re.I) or re.match(r"(?:the|your|a|an)\s", t, re.I) or re.match(r"[A-Z][a-z]+(?:'s|s')\s", t) and not re.match(r"(?:Director|Manager|Captain|Doctor|Guard|Security|Men|Women|Ladies|Staff|Crew|Premier)", t)
    s = (sezione or '').lower()
    sopra = re.match(r"(?:the )?(?:\w+ )?(?:hallway|corridor|bridge|deck|roof|balcony)\b", t, re.I) and re.search(r"\b(?:bridge|deck|roof|balcony)\b", t, re.I)
    return ('on ' if sopra else 'in ') + ('' if da_solo else 'the ') + t + (' (%s)' % (s if 'section' in s else s + ' section') if s and s not in titolo.lower() else '')


class Comandi:
    CODE = [('please',), ('right', 'now'), ('right', 'away'), ('now',), ('for', 'a', 'second'), ('for', 'a', 'sec'), ('for', 'a', 'moment'), ('for', 'a', 'minute'), ('for', 'me'), ('rio',), ('quickly',), ('quick',), ('thanks',), ('thank', 'you'), ('ok',), ('okay',), ('all', 'right'), ('alright',), ('come', 'on'), ('will', 'you'), ('would', 'you')]
    TESTE = [('please',), ('all', 'right'), ('alright',), ('rio',), ('hey',), ('ok',), ('okay',), ('so',), ('come', 'on'), ('now',), ('well',), ('good',), ('great',), ('perfect',), ('listen',), ('meanwhile',), ('first',), ('yes',), ('yeah',), ('and',), ('then',), ('quick',), ('quickly',), ('sorry',), ('go', 'ahead', 'and'), ('let', 'us')]
    # parole che cambiano il senso: in una frase "quasi uguale" devono coincidere
    CHIAVE = set('right left center centre middle first second third fourth fifth last one two three four five six seven eight nine ten not no never under underneath behind inside in on off up down out over top bottom front back other another next from to '
                 'i you he she we they it who what which where when why how if did do does have has had is are was were will would can could should i my his her red blue green white black open close opened closed closest'.split())
    ARTICOLI = {'the', 'a', 'an', 'that', 'this', 'those', 'these', 'your'}
    ABITUDINE = {'read', 'drink', 'eat', 'watch', 'use', 'play', 'smoke', 'buy'}   # "read magazines", "drink coffee" senza articolo: forse chiede i suoi gusti
    PASSATO_UGUALE = {'read', 'hit', 'cut', 'shut', 'put', 'set', 'let'}   # "and then read the magazine": forse racconta
    MOTO = re.compile(r"^(?:(?:can|could|would|will) you (?:please )?|you (?:can|could|should|must|have to|need to) |i (?:want|need) you to |let us |try to |why do not you |do you want to )?(?:(?:go|walk|run|dash|move|step|head|come|get|hurry|return)(?: (?:on|back|over|right|straight|now|again|up|down|quickly|quick|first|just))* (?:to|toward|towards|near|by|next to|close to|closer to|in front of)|approach|have a look over by)(?: (?:the|that|those|this|these|your|a|an|one of))* (.+)$")

    def pulisci(self, frase):
        w = norma(frase).split()
        cambiato, tolta = True, ''
        while cambiato and w:
            cambiato = False
            for t in self.TESTE:
                if tuple(w[:len(t)]) == t and len(w) > len(t) and not (t[-1] in ('and', 'then', 'so') and w[len(t)] in self.PASSATO_UGUALE):
                    w = w[len(t):]; cambiato = True
            for t in self.CODE:
                if tuple(w[-len(t):]) == t and len(w) > len(t):
                    w = w[:-len(t)]; cambiato = True
        return ' '.join(w)

    def posto(self, frase):
        """'walk over to the table', 'go to the desks', 'get closer to the vending machines': tutta la frase e' uno spostamento verso UN posto. Ritorna l'ordine del gioco o None."""
        m = self.MOTO.match(self.pulisci(frase))
        if m:
            for reg, ordine in S.POSTI_ITALIANI:
                if re.fullmatch(r"(?:%s)(?: (?:in the (?:middle|center|corner|back)|of the room|in the room|over there|there|here|with the (?:computers|drinks|coffee|papers)|against the wall|by the (?:door|wall|window)|again|please))*" % reg, m.group(1)):
                    return ordine
        return None

    def _nude(self, voc):
        """Le frasi dell'elenco senza articoli: "read that magazine" e' "read the magazine" """
        n = self.__dict__.setdefault('_senza_articoli', {})
        if voc not in n:
            n[voc] = {}
            for k, o in self.frasi[voc].items():
                n[voc].setdefault(' '.join(w for w in k.split() if w not in self.ARTICOLI), o)
        return n[voc]

    def _storpiata(self, x, y):
        """x e' la parola y scritta male dal riconoscitore? "reads", "opened", "took" sono un'altra persona o un altro tempo: no"""
        a, b = sorted((x, y), key=len)
        if detto.PASSATI.get(x) == y or detto.PASSATI.get(y) == x or b[:len(a)] == a and b[len(a):] in ('s', 'es', 'd', 'ed', 'ing', 'er', 'ers') or a[-1:] == 'e' and b in (a[:-1] + 'ing', a[:-1] + 'er'):
            return False
        return len(a) > 2 and difflib.SequenceMatcher(None, x, y).ratio() >= .6

    def cerca(self, frase, voc):
        p, d, intera = self.posto(frase), self.frasi[voc], norma(frase)
        dove = lambda o: S.POSTI.get(o.lower().split(' + ')[-1])
        if p and not (intera in d and dove(d[intera]) != dove(p)):   # "go to the PC in the middle" l'elenco ce l'ha: non e' "alle scrivanie"
            return p, 1.0
        if intera in d:
            return d[intera], 1.0
        k = re.sub(r'^(?:(?:can|could|would|will) you (?:please |just |go )?|you (?:should|must|can|could|have to|need to|got to) |(?:i|we) (?:want|need) you to |i would like you to |try to |try and |see if you can )(?=\w+)', '', self.pulisci(frase))
        k = re.sub(r'^(?:take|have|get) a (?:\w+ )?look (?=at |in |inside |under |behind )', 'look ', k)
        if k in d:
            return d[k], 1.0
        w = k.split()
        if len(w) < 2:
            return None, 0.0
        nuda = ' '.join(x for x in w if x not in self.ARTICOLI)
        if nuda in self._nude(voc) and len(nuda.split()) > 1 and not (nuda == k and w[0] in self.ABITUDINE):
            return self._nude(voc)[nuda], 1.0
        if len(w) > 9:
            return None, 0.0
        # quasi uguale: stesse parole tranne una, scritta male. Una parola in piu' davanti ("I read...", "never read...", "Gino read...") e' un'altra frase
        conta = collections.Counter()
        for x in set(w):
            for c in self.indice[voc].get(x, ()):
                conta[c] += 1
        meglio, voto = None, 0.0
        for c, n in conta.items():
            if n < len(set(w)) - 1 - len(set(w) & self.ARTICOLI):
                continue
            cw = c.split()
            a, b = set(w) - set(cw) - self.ARTICOLI, set(cw) - set(w) - self.ARTICOLI
            if (a | b) & self.CHIAVE or len(a) != 1 or len(b) != 1 or not self._storpiata(*a, *b):
                continue
            if [x for x in w if x not in a | self.ARTICOLI] != [x for x in cw if x not in b | self.ARTICOLI]:
                continue
            v = difflib.SequenceMatcher(None, k, c).ratio()
            if v > voto:
                meglio, voto = c, v
        if meglio and voto >= 0.9:
            return d[meglio], voto
        return None, voto
