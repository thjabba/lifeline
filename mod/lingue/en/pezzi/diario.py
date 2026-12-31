def piatta(t):
    from detto import contrazioni   # "don't" -> "do not", "Gino's" -> "gino s"
    t = contrazioni(t.lower().replace('’', "'"))
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower().replace('’', "'")) if unicodedata.category(c) != 'Mn')
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', t).split())


def quanto(s):
    return 'a few seconds' if s < 15 else 'about twenty seconds' if s < 28 else 'about half a minute' if s < 45 else 'about a minute' if s < 80 else 'about a minute and a half' if s < 105 else 'about %s minutes' % {2: 'two', 3: 'three', 4: 'four', 5: 'five'}.get(round(s / 60), round(s / 60))


def quando(s):
    return 'just now' if s < 45 else 'a little while ago' if s < 240 else 'a few minutes ago' if s < 1200 else 'about half an hour ago' if s < 2700 else 'about an hour ago' if s < 5400 else 'hours ago'


def volte(n):
    return {1: 'once', 2: 'twice'}.get(n) or '%s times' % {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}.get(n, n)


_ART = r"(?:(?:the|a|an|our|your|my|poor|old|dear|captain|mister|mr|miss|mrs|director|manager|prime|minister|hotel|that|little) )*"
_AVV = r"(?:(?:still|surely|definitely|probably|just|already|perfectly|doing|certainly|out there|totally|absolutely|really|now|long|sadly) )*"
_VIVE = (r"(?:{N})(?P<buco>(?: (?!s\b|and\b)\w+){0,5}?) (?:(?:s|is|are|will be|would be|must be|should be|has to be|stays) " + _AVV + r"(?:alive|well|fine|okay|ok|all right|alright|better|safe|around|somewhere|good\b(?! (?:man|guy|friend|name|\w+ er)\b)|(?!dying|rotting|lying|decomposing|missing|nothing|going to die)\w{2,}ing\b(?! (?:to )?die))\b|"
         r"will (?!not\b|never\b|die\b|be dead)(?:\w+ )?(?:come|be back|help|make it|get here|join|show up|return|know|give|find|tell|fix|catch up|be here)\b|(?:can|could) (?!not\b|never\b)(?:\w+ )?(?:help|give|tell|open|fix)\b|(?:is|are) (?:waiting|on (?:his|her|their) way)\b|knows\b|made it (?:out|back)?\b|got away\b|(?:has )?survived\b|can take care of\b)",
         r"\b(?P<buco>)(?:(?<!did )(?<!not )(?:look for|looking for|find|finding|warn|warning|tell|telling|ask|asking|wait for|waiting for|reach|join|joining|save|saving|rescue|rescuing|talk to|talking to|talk with|speak to|speak with|speaking to|call|calling|meet up with|meet|catch up with)) " + _ART + r"(?:{N})(?! (?:is dead|is gone|was killed|died|dead|like this|like that|in that state|s (?:body|corpse|death|killer|grave|remains|\w+)))")
_MUORE = (r"(?:{N})(?P<buco>(?: (?!s\b|and\b)\w+){0,5}?) (?:(?:s|is|are|must be|has to be) " + _AVV + r"(?:dead|gone|done for|a goner|a dead (?:man|woman))\b|(?:(?:s|has|have|had|is|was|were|got|been) )+(?:\w+ly )?(?:killed|murdered|devoured|eaten|slaughtered|torn apart|ripped apart)\b|(?:has )?(?:died|passed away|bled out)\b|did not (?:make it|survive)\b|(?:is )?no longer with us\b|is no more\b|lost (?:his|her|their) life\b|(?:may (?:he|she|they) )?rest in peace\b|s (?:body|corpse|death|funeral|killer|grave|remains)\b)",
          r"\b(?P<buco>)(?:(?:killed|murdered|devoured|ate|(?:monsters?|they|it|things?) got|slaughtered|(?:body|corpse|death|remains|grave|murder) of|funeral for|avenge|mourn|mourning|bury|(?<!not )dead)) " + _ART + r"(?:{N})(?! s (?!body)\w+)")
_NON = re.compile(r"\b(?:not|never|if|were|was|would have|could have|should have|might have|wish|wanted|before|without|until|thought|believed|used to|had|did|nor|neither)\b")
_FORSE = re.compile(r"\b(?:maybe|perhaps|i hope|we hope|let us hope|hopefully|i think|i guess|i believe|i do not know|who knows|might|may|could|probabl\w+|i imagine|i am afraid|i bet|i suppose|i am sure|must|should|would)\b")
