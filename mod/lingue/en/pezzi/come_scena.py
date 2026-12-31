import detto
def piatta(t):
    """minuscole senza accenti, con le contrazioni sciolte ("don't" -> "do not"), come il cervello confronta le frasi"""
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD',detto.contrazioni(t.replace('’',"'")).lower()) if unicodedata.category(c)!='Mn')
