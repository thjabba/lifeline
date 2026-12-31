# GENERATO da strumenti/lingua.py: si cambia cervello/percorsi.py o lingue/en/
# Dove stanno le cose. Il servizio legge da P/intelligenza e da P/gioco/data e non ci scrive mai; scrive solo in P/prova_rio (o nella cartella --utente).
import os
QUI = os.path.dirname(os.path.abspath(__file__))
PROVA = os.path.normpath(os.path.join(QUI, '..'))
P = PROVA if os.path.isdir(os.path.join(PROVA, 'intelligenza')) else os.path.normpath(os.path.join(PROVA, '..'))   # installata dentro il gioco (gioco/rio) ha tutto li'
while not os.path.isdir(os.path.join(P, 'intelligenza')) and os.path.dirname(P) != P:   # una copia di lavoro dentro una sottocartella (P/unione/prova_rio)
    P = os.path.dirname(P)
INT = os.path.join(P, 'intelligenza')
ITALIANO = os.path.join(PROVA, 'english')   # i testi di questa copia, se ci sono; se no quelli del gioco installato (lo stesso fa il gioco: italian_folder)
if not os.path.isfile(os.path.join(ITALIANO, 'voices.tsv')):
    ITALIANO = os.path.join(P, 'gioco', 'data', 'english')
MOTORE = os.path.join(INT, 'motore')
GGUF = os.path.join(INT, 'modelli', 'gguf')
TMP = os.path.join(PROVA, 'tmp')
