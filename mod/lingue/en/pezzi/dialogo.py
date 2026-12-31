# dialogo.py in inglese
_AUSILIARI = r"(?:does|did|is|are|am|was|were|can|could|would|will|shall|should|have|has|had|may|might|must)(?: not)?"
_SOGGETTI = r"(?:you|i|we|they|he|she|it|there|that|this|these|those|the|my|your|his|her|anyone|anybody|someone|somebody|naomi|gino|rio|joseph|powers|allen|helen|all|everyone|everything)"
INTERROGA = re.compile(r"(?:why|who|whose|which|where|when|what(?! a\b)|how(?! (?:dare|sad|awful|nice|boring|annoying|gross)\b)|(?:to|of|from|for|with|about) (?:what|who|which|you)|and (?:you|then|what|now)|got any|any|ready|you (?:sure|okay|ok|there|all right|hear me|mean|want|know|remember|think|like)|do(?: not)? (?:you|i|we|they|your|my)|" + _AUSILIARI + " " + _SOGGETTI + r")\b")   # cosi' cominciano le risposte previste che sono domande: con le altre un "?" vuol dire che non e' una risposta chiara
VERBI = {x: x for x in 'wait run go return check look search walk enter leave exit escape shoot fight open take grab use do stay stand keep continue let kill stop hit attack hide get trust hurry move calm turn close say tell help find follow pray listen forget try jump dodge talk eat drink read ask call shut break save rest sit'.split()}
PERSONA = re.compile(r"\b(?:me|my|mine|myself|i|am|we|us|our|you|your|yours|yourself)\b")   # girare la persona a macchina riesce male: allora la si ripete fra virgolette
SVELA = re.compile(r"\b(?:almost|nearly|you are) (?:right|correct|there|close|got it|exact\w*)\b|\b(?:getting|very|so|pretty|really) (?:close(?! to\b)|warm\w*|hot)\b|\bget(?:ting)? (?:warmer|colder|closer)\b|\byou are (?:warm|hot|cold|on (?:to something|the right track|it))\b|\bclose to the (?:answer|solution|word|truth)\b|\bon the right track\b"
                   r"|\b(?:right|correct|wrong|exact) (?:answer|word|one|thing|name|guess)\b|\b(?:answer|word|guess|that|it|this) (?:is|was|sounds|seems|has to be|must be|might be|could be) (?:\w+ )?(?:right|correct|wrong|exact|it|the one)\b|\bguessed\b|\bgood guess\b|\bnice guess\b|\b(?:mistaken|incorrect)\b|\byou got it\b|\bthat is (?:not )?(?:it|him|her|the one)\b|^(?:(?:yes|yeah|ah|ok|okay|oh|there|bravo) )*(?:(?:exactly|correct|bingo|bravo)\b|right$)|\bnot (?:that|this) one\b|\b(?:could|might) be (?:that|it|right|the one)\b")
SOLITE = {'other', 'another', 'else', 'later', 'after', 'again', 'done', 'fact', 'say', 'said', 'over', 'step', 'pass', 'name', 'girl', 'girlfriend', 'under', 'below', 'none', 'nothing', 'something', 'what', 'that', 'this', 'there', 'then', 'with', 'from', 'here', 'know', 'think', 'idea'}   # stanno negli elenchi degli enigmi ma sono parole di tutti i giorni, non soluzioni
_SI, _NO = ('yes', 'yeah', 'yep', 'sure', 'yes it is', 'yes i am', 'yes i do'), ('no', 'nope', 'no it is not', 'no i am not', 'no i do not')


@functools.lru_cache(None)
def _segrete(n, voc):
    """Le risposte di un enigma, senza l'articolo davanti. Solo per controllare che Rio non le dica: al modello non arrivano."""
    r = set()
    for _, l in opzioni(n, voc):
        for f in l:
            nome = re.search(r"\b(?!Rio\b|I\b|I')[A-Z]\w+", f if f[:1].islower() or len(f.split()) == 1 else f.split(' ', 1)[-1])   # la maiuscola della prima parola di una frase non e' un nome
            c = re.sub(r"^(?:the|a|an|some|it is|that is|this is) ", '', piana(f))
            if nome or piana(f) not in _comuni() and any(len(w) > 3 for w in c.split()):
                r.add(' '.join(c.split()))
                if nome and nome.group(0).lower() != c:
                    r.add(nome.group(0).lower())
    return r - SOLITE


def _con(o, parola):
    parole = {'si': _SI, 'no': _NO}[parola]
    return next((x for p in parole for x in o if any(piana(f) == p for f in x[1])), None)


def domande(frasi):
    """I modi di chiedere conferma di una risposta prevista"""
    n = [piana(f) for f in frasi]
    if any(x in _SI for x in n) or any(x in _NO for x in n):
        return [c % ('yes' if any(x in _SI for x in n) else 'no') for c in CORNICI]
    f = frasi[0]
    if _interroga(f):
        return [c % ('"%s"' % f) for c in CORNICI_CHIEDE]
    w = f.split(' ', 1)
    if piana(w[0]) in VERBI and not (len(w) > 1 and (PERSONA.search(piana(w[1])) or ' and ' in w[1])):
        return [c % ' '.join(['to', VERBI[piana(w[0])]] + w[1:]).rstrip('.!') for c in CORNICI]
    return [c % ('"%s"' % f) for c in CORNICI]
