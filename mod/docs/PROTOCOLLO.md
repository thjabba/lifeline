# Protocollo fra il gioco e il cervello di Rio (versione 1.7)

Cambiato dalla 1.6 per preparare il posto a quello che verrà, tutto facoltativo: campi nuovi di `/frase` (`rio.y`, `rio.gira`, `vista`, `accesi`, `indicato`, `inventario`, `tono`, `interrotta`), campo `guarda` nella risposta, richiesta nuova `/iniziativa`. Chi non li manda, o li manda sbagliati, ha le stesse risposte di prima. **Oggi di questi il servizio usa `inventario`** (che cosa ha addosso Rio) **e, nelle stanze con `spazio.json`, `rio.gira`, `vista`, `accesi`, `indicato`** (che cosa vede e da che parte: `cervello/percezione.py`); lì può rispondere con `guarda`. `/iniziativa` torna sempre vuota: il comportamento arriva con i moduli elencati in `cervello/LEGGIMI.md`.

Cambiato dalla 1.5 per aggiungere altre stanze senza riscrivere il codice: `stanze/` (vedi "Le stanze"), richiesta nuova `/scena`, campo `fatti` diverso per ogni stanza. Con la sola prima stanza accesa niente cambia per chi gioca, tranne una cosa: rientrandoci a storia avanzata Rio tace.

Cambiato dalla 1.4 dopo il controllo indipendente del 25/12. I campi sono gli stessi; sono più severi i controlli: verbo esatto negli ordini che fanno avanzare, sì "pieni", domanda in sospeso che vale una frase sola anche se quella frase viene tagliata o va in errore, "corri" e "piano" non più innocui (fanno ripartire una strada interrotta).

Cambiato dalla 1.3 per la regola dell'utente **"una domanda non muove mai il gioco"** (vedi sotto): campo `permessi` nella risposta; `in_lista` vuol dire "riconosciuta **e detta davvero**"; `attende` vero anche con `dopo`; elenco degli ordini innocui in `cervello/ordini_innocui.json`, letto da tutti e due.

Cambiato dalla 1.2 dopo i due controlli: campi `in_lista` ed `esce` nella domanda; uscire in elenco ("vai alla porta") passa dal cervello, che chiede "Esco?"; da seduta "curati" = `Get up` e poi `Recover`; quando il gioco può ricevere un ordine ("Come eseguire gli ordini", punto 5).

Cambiato dalla 1.1 unendo le due metà: `poi` nella risposta e `seguito` nella domanda ("vai al tavolo e dimmi cosa vedi": Rio parte subito e risponde quando è arrivata), uso di `sicurezza`, "curati" davanti a un mobile = `Go back` e poi `Recover`.

Cambiato dalla 1: campo `dopo` nella risposta, gesto 103, confronto con `domande_in_lista.txt`, da dove prendere `ordini`. Tutto facoltativo per il gioco tranne quello che c'era già.

**Inglese (31/12).** Con i testi in inglese il gioco accende `cervello_en/servizio.py` (stesso protocollo, stessi campi, stessi valori: `si/no/forse`, `libera`, i nomi dei posti e degli ordini non cambiano lingua) con `stanze_en/`, e legge sottotitoli, elenchi e riconoscitore da `english/`. Cambiano solo i testi: `testo`, `vicino.testo`, `dice`. I ricordi stanno in `rio_memoria_en/`; il diario `rio_diario/` è uno solo, perché ha numeri e non parole. `cervello_en/` e `stanze_en/` sono **generate** da `strumenti/lingua.py genera en` con le tabelle di `lingue/en/`: non si correggono a mano. Prima di ogni confronto le contrazioni si sciolgono ("don't" → "do not"), nel servizio e nel gioco (`english::plain_text`).

Il cervello è `prova_rio/cervello/servizio.py`: HTTP su 127.0.0.1, JSON, UTF-8. Lo stato del gioco vince sempre: a ogni frase il servizio ricostruisce la stanza da `contesto` e `fatti`.
Questo file lo tiene aggiornato chi scrive il servizio. Contiene accenni a cose nascoste della prima stanza (i numeri dei flag).

## La regola: una domanda non muove mai il gioco

Un ordine o è **innocuo** (si sposta, si ferma, guarda senza cambiare niente) o **fa avanzare**. Gli innocui sono un elenco chiuso, per vocabolario: `cervello/ordini_innocui.json` (perché: `regola/elenco.md`). Quello che non c'è fa avanzare, anche nelle stanze non ancora preparate. Senza il file niente è innocuo.

1. Una frase libera fa partire da sola solo ordini innocui. Per i "guarda" innocui passa anche dalla seconda domanda al modello ("te lo sta chiedendo davvero?"); per gli spostamenti basta la prima.
2. Un ordine che fa avanzare parte in due modi: l'ha detto con le parole dell'elenco (**conosciuto**: anche due, tre o quattro in fila, con qualche errore d'orecchio, con un particolare in più come "leggi il quaderno **verde**", o "rileggilo" appena dopo averlo letto), oppure Rio ha chiesto "Vuoi che lo legga?" e lui nella frase subito dopo ha detto un sì chiaro (**confermato**).
3. In una fila di ordini ci si ferma al primo che fa avanzare e non è né conosciuto né confermato. Prima fa quelli innocui, poi chiede "E adesso lo leggo?".
4. Il blocco sta nel programma, non nelle istruzioni al modello, e in due posti:
   - servizio: `rio_gioco.py`, `_avvia()` (decide) e `_permessi()` (ultimo controllo, su quello che sta per partire);
   - gioco: `Conversation::run_orders()` (`conversation.cpp`). Prima di ogni passo guarda l'ordine nel vocabolario attivo **in quel momento**; se fa avanzare e il passo non ha il permesso butta via tutta la fila (`ordine non permesso` nel registro).
5. Anche la strada diretta è controllata. Se il riconoscitore crede di aver sentito un ordine dell'elenco ma il testo scritto a orecchio libero è una domanda, un divieto, un racconto, o non sono quelle parole, la frase va a `/frase` come una qualsiasi. Il confronto è `detto.py` nel servizio e `spoken.cpp` nel gioco, uguali riga per riga (`regola/prove/uguali.py`). Se il cervello non è pronto, la frase conta come non capita.
   Per un ordine che fa avanzare il verbo deve essere **quello dell'elenco, nella stessa persona e nello stesso tempo**: "legge", "guardi", "aprirà", "curava" non lo sono; passano solo gli errori d'orecchio che danno parole inesistenti (elenco chiuso `STORPI`). "Poi guarda...", "e apre...", "si guarda..." sono racconti. Un nome da solo ("nella cella") vale solo identico, articolo compreso. Vicini cattivi in `regola/prove/vicini.py`.
   Se il riconoscitore ha creduto a un ordine ma il testo è storpiato di poco ("Leggi il gorle", "Legge il giornale." senza un "poi" o un nome davanti, "Legge il rapporto e torna in mezzo alla stanza") l'ordine non parte e Rio chiede "Vuoi che lo legga?" (`_storpiato()`, `_fila_storpiata()` in `rio_gioco.py`).
   Resta fuori quello che nel testo non si vede: un ordine detto come domanda se il riconoscitore perde il "?" ("Leggi il giornale?" scritto "Leggi il giornale."), o una frase scritta proprio come l'ordine ("Preme il pulsante" -> "Premi il pulsante.").
6. Con "Rio libera: No" niente di tutto questo esiste.

**Conferma.** La domanda la scrive il programma (`conferme.py`), mai il modello, e ripete solo quello che ha detto lui: il verbo se l'ha detto, il nome della cosa se l'ha nominata, altrimenti "Vuoi che lo faccia?". Prima di chiedere c'è una seconda domanda al modello (`istruzioni_P7.txt`: "te lo sta chiedendo davvero?"), perché la prima è troppo sicura di sé: "Ma il pulsante." per lei è già "premi un pulsante". Se la risposta non è un sì netto (0,98) Rio non chiede niente e non nomina niente: parla e basta. Vale solo per la frase subito dopo, anche se quella resta senza risposta (tagliata da un'altra, modello spento, errore): resta in sospeso solo se la frase tagliata era già un sì (`_passa()` nel servizio, `sounds_like_yes()` in `rio_libera.cpp`). Un sì storpiato ("O Pay", "Siia"), a mezza bocca ("dai", "magari", "sicuro", "buona idea") o un rumore fanno richiedere "va bene o no?", al massimo due volte. "È sicuro?", "Ma vai!", "Lo prendi." e qualunque frase con altre parole non sono un sì; dopo "Esco?" nemmeno "fuori", "quando esci...", "usciamo insieme". "C." con sicurezza almeno 0,95 è un sì detto chiaro: con la voce dell'utente il riconoscitore lo scrive così. Le offerte del modello ("se vuoi lo apro") vengono tolte prima di mostrarle, e così "ecco fatto", "l'ho preso" quando non è partito niente (`finge()`).

## Le stanze

Tutto quello che cambia da una stanza all'altra sta in `prova_rio/stanze/`. Come si prepara una stanza: `stanze/LEGGIMI.md`.

- **Dove Rio risponde.** `stanze/stanze_attive.json`: `attive` = numeri delle scene, `schede` = momenti della storia in cui Rio risponde (la scheda è una sola, più gli strati: vedi "Che cosa sa Rio"). Lo leggono tutti e due, con le stesse regole (`cervello/scena.py`, `sorgente/.../app/rooms.cpp`). Il momento (tappa) è **il più avanti** fra: quello dell'ultimo flag acceso nell'ordine di `stanze/tappe.json`; quelli con un segnale acceso (`segnali`: `[flag, valore]`, oggi T18 e T22); il primo in cui la stanza si può visitare (`inizio_stanza`; se manca, l'inizio scritto nel pacchetto). T23 si riconosce solo dalle sue stanze, 038 e 040.
- **Tutto il resto è il gioco di sempre**: stanza non accesa, momento senza scheda, vocabolario che il pacchetto non descrive (dialoghi guidati, scontri, azioni a tempo). Il gioco non manda la frase; se la manda, il servizio risponde `fuori_scena`. Oggi c'è solo T04: rientrando nella prima stanza dopo il corridoio (flag 204) Rio tace. Per accenderne un altro basta aggiungerlo a `schede`.
- **Che cosa sa Rio.** Le istruzioni sono la scheda di T04 più gli strati (`cervello/strati.py`) aperti da quello che è successo **in questa partita**: battute sentite, filmati, flag, letti nel diario. Con un salvataggio `senza_passato` vale la tappa. Quando nel diario si apre un momento nuovo il servizio rimonta da solo le istruzioni, 1-2 secondi dopo che il diario si è fermato: il gioco non deve fare niente.
- **Ordini innocui a condizione.** Alcuni lo diventano dopo che una cosa è successa (la capsula sul letto già presa). Il gioco guarda i flag nel passo in cui l'ordine partirebbe. Una condizione che non si legge spegne la stanza.
- **Dialoghi guidati** (`cervello/dialogo.py`), solo con `"dialoghi": true` in `stanze_attive.json` (manca = spento, tutto come prima; `LIFELINE_DIALOGHI=1`/`0` vince sul file, per le prove). Il gioco manda una `/frase` normale con `contesto` = il vocabolario del dialogo (`os_621`) e tutti i suoi `ordini`; la scheda sta in `gioco.json`, `dialoghi`. Tre risposte possibili: un passo in `ordini` con `conosciuto` (l'ha detto con le parole dell'elenco) o `confermato`; una domanda di conferma con `attende` ("Quindi mi stai dicendo di aspettare?"), **sempre** se la risposta l'ha dedotta il modello, in ogni classe; oppure solo `dice`: la domanda resta aperta e il gioco **non** manda "frase non capita". `battuta`, `gesto` e `base` sono 0 e `guarda` manca: la scena ha la sua regia. Dopo `attende` la frase va a `/frase` anche se è in lista. Una conferma vale per la frase dopo e solo in quel dialogo. Classe B: parte solo quello detto chiaramente. Classe D (enigmi): come B, le risposte non arrivano al modello e Rio non le nomina e non dice se ci è vicino. Classe E e dialoghi con `parla`: `fuori_scena`. `/iniziativa` in un dialogo: sempre vuota.
- **Più porte.** Dove le uscite sono più d'una la domanda è "Ci vado?" e il sì vale per quella porta.

## Regola d'oro per il gioco

**Se la risposta non arriva, non è 200, non è JSON o contiene `errore`, il gioco si comporta come oggi.** Nessun altro caso da distinguere.

## Avvio e chiusura

    P\strumenti\py\Scripts\python.exe P\prova_rio\cervello\servizio.py --porta N --padre PID

- `--porta N`: la sceglie il gioco (libera: `bind` sulla porta 0, leggere il numero, chiudere). Senza `--porta` vale 8790.
- `--padre PID`: numero di processo del gioco. Quando quel processo finisce, per qualsiasi motivo, il servizio ferma il modello ed esce. Il modello sta in un job di Windows del servizio: muore anche se il servizio viene ucciso.
- `--utente CARTELLA` (facoltativo): dove tenere la memoria delle conversazioni (`rio_memoria/`) e il registro (`rio.log`), solo testo. Il gioco passi qui la sua `LIFELINE_USER_DATA`. Senza, usa `prova_rio/cervello/dati/`.
- Avviare con `CreateProcess`, `CREATE_NO_WINDOW`, stdin/stdout/stderr su `NUL`, cartella di lavoro qualsiasi. Consigliato anche un job nel gioco con `KILL_ON_JOB_CLOSE` (i job annidati vanno bene).
- Il servizio risponde a `/salute` dopo circa un secondo; il modello è pronto dopo 12-25 s (di più la prima volta dopo l'accensione del PC). Avviarlo al titolo. Finché `pronto` è falso `/frase` risponde subito con un errore (ma prende nota di `dette` ed `eseguiti`). Se la scheda video non ha 18,6 GB liberi aspetta, con `motivo` "aspetto che si liberi la scheda video...".
- Se il modello muore il servizio lo riavvia da solo (al massimo 3 volte); intanto `pronto` è falso.

## GET /salute

    {"pronto": true, "fase": "pronto"}

`fase`: `avvio`, `riscaldamento`, `pronto`, `guasto` (non partirà: scheda video senza memoria, file mancante; c'è anche `motivo`). Interrogare una volta al secondo finché non è pronto, poi ogni 5-10 s.

## POST /inizio

    {"partita": "testo che identifica la partita"}   ->   {"partita": "...", "ripresa": true|false}

Da mandare quando comincia o si carica una partita e quando si entra nella scena 13. Stesso testo = la conversazione riprende; testo mai visto = memoria nuova. Al massimo 200 caratteri, qualsiasi. Funziona anche se il modello non è ancora pronto. Annulla la frase in corso.
Se una partita nuova usa per forza un testo già usato, aggiungere `"azzera": true`.

## POST /scena

    {"scena": 61, "fatti": {"203":1,"204":1}, "diario": "nuova-1798183379.jsonl"}   ->   {"scena": 61, "attiva": true, "scheda": "T05"}

Da mandare quando Rio entra in una stanza accesa, o quando lì la storia passa a un'altra scheda: il modello rilegge le istruzioni adesso e non alla prima frase. `attiva` falso = qui il cervello tace. Facoltativa: se manca, la stanza cambia con la prima `/frase`. Se la stanza è la stessa ma `fatti` è cambiato (una porta sbloccata), il modello rilegge solo la situazione. `diario` è lo stesso campo di `/frase`, facoltativo ma utile dopo un caricamento: senza, vale quello dell'ultima frase. Il gioco la manda solo se è accesa più di una stanza o c'è più di una scheda. La conversazione continua da una stanza all'altra; i segni che il gioco non registra (rapporto letto) restano per ogni stanza.

## Il diario: la memoria di quello che succede nel gioco

Il gioco scrive in `rio_diario/<partita>.jsonl` (cartella utente) quello che succede mentre si gioca, in tutte le stanze; il servizio lo legge a ogni frase (`cervello/diario.py`) e ne fa ricordi. Va di pari passo con i salvataggi, e la conversazione con lui. Tutto in `DIARIO.md`: campo `diario` di `/frase`, `da` e `prima` di `/inizio`, richiesta `/salvato`.

## POST /iniziativa

    {"id": 41, "contesto": "ai_013", "scena": 13, "silenzio": 40, "rio": {...}, "vita": 760, "fatti": {...}, "diario": "..."}
    ->   {"id": 41, "dice": "", "battuta": 0, "ms": 1}                                  non ha niente da dire
    ->   {"id": 41, "dice": "Sei ancora lì?", "battuta": 0, "base": 8, "gesto": 0, "ordini": [], "permessi": [], "attende": false, ..., "ms": 2}

Il gioco chiede se Rio ha qualcosa da dire senza che le si sia parlato. Gli stessi campi di `/frase` senza `testo`; obbligatori `id`, `contesto` e `scena`. `silenzio` = secondi da quando qualcuno dei due ha parlato (facoltativo).

- **Quando chiedere** lo decide il gioco: Rio ferma o seduta, nessuna voce, menu, scontro o tasto premuto. Ogni pochi secondi va bene. **Se e che cosa dire** lo decide il servizio (quanto spesso, quando smettere).
- **Il gioco di oggi** (SEN-08): `silenzio` conta dall'ultima frase o ordine; i brontolii originali non lo azzerano. Il gioco chiede dopo 6 s, ogni 5, mai a meno di 100 s dall'ultima frase sua, mai dopo 5 senza risposta.
- La prima risposta è quasi sempre vuota: la frase si scrive intanto. Mandare sempre `silenzio` e `diario`. `LIFELINE_INIZIATIVA=0` = sempre vuota.
- Risponde subito, senza modello, e non interrompe niente: se sta pensando a una frase, se ha appena chiesto "Vuoi che...?" o se non ha niente di pronto, `dice` è vuoto. Se intanto si preme il tasto, il gioco butta la risposta.
- Non contiene mai ordini, non propone mosse e non aspetta un sì.
- `dette` ed `eseguiti` qui **non** si mandano: restano per la prossima `/frase`.
- `id` è lo stesso contatore di `/frase`. Se la frase non si è vista, o si è vista a metà, lo dice `interrotta` nella prossima `/frase`.
- Errori come `/frase` (400, 409 mai, 422, 503): il gioco sta zitto, come con `dice` vuoto.

## POST /frase

| Campo | Contenuto | Se manca |
|---|---|---|
| `id` | numero crescente, torna uguale nella risposta. Se due frasi partono quasi insieme e arrivano scambiate, vale quella con il numero più alto | obbligatorio |
| `testo` | trascrizione libera, grezza | obbligatorio |
| `vicino` | la frase in lista più vicina: `{"testo":"vai al tavolo","ordine":["Go to the","Table"],"punteggio":-27.5}` oppure `null` | null |
| `sicurezza` | 0-1, sicurezza media delle lettere. Sotto 0,8 e con parole che non esistono il servizio risponde subito "Non ho capito", senza modello | 1 |
| `seguito` | vero se `testo` è il `poi` di una risposta precedente: Rio è arrivata, adesso risponde. Mai un ordine | falso |
| `in_lista` | vero se il gioco ha riconosciuto con sicurezza la frase `vicino` nel suo elenco **e il testo è proprio quella frase**. Il servizio la tratta come ordine conosciuto. Se il testo non corrisponde il campo manca, anche se il punteggio è alto | falso |
| `prima` | vero se la frase è stata detta prima che la domanda aperta fosse finita (dialoghi guidati). È solo chiacchiera: `ordini` vuoto, `vicino` null. Nei dialoghi D `ordini` è sempre vuoto; un ordine nella risposta si scarta | falso |
| `esce` | vero se Rio sta andando alla porta per uscire dalla stanza. Allora "no", "aspetta", "resta", "torna"... diventano subito l'ordine `Stop`, senza modello | falso |
| `contesto` | nome del vocabolario attivo senza `.ctx`: `ai_013`, `os_604`, `os_607`, `os_608`, `os_611` | obbligatorio |
| `scena` | numero della scena. Se non è accesa: errore `fuori_scena` | obbligatorio |
| `rio` | `{"cammina":false,"seduta":false,"x":0.0,"z":0.0}`. `x` e `z` (posizione, facoltativi) servono a sapere se è dentro una cella | in piedi, ferma |
| `vita` | 0-1000 | 1000 |
| `capsule` | capsule curative possedute (quantità nell'inventario), facoltativo | 1, e 2 se il flag 133 è acceso |
| `fatti` | `{"115":1,"106":0,...}`: vedi l'elenco sotto. Chiave = numero come testo, valore 0/1 (vero/falso va bene). Un flag che manca vale 0 | tutti 0 |
| `ordini` | **tutti** gli ordini validi in questo momento, ognuno come lista di pezzi così come li vuole `respond()`: `[["Go to the","Table"],["Leave the room"]]`. Nella stanza libera quelli per cui `ActionTable::event()` dà un effetto; da vicino tutte le frasi del vocabolario. Il modo più semplice: i valori diversi della 7ª colonna di `gioco/data/italian/commands/<contesto>.tsv` (righe `F`, pezzi divisi da `\|`), tenendo quelli che `grammar().parse()` accetta per intero. Sono 124-267 per vocabolario; maiuscole e punti come stanno lì | nessun ordine possibile |
| `dette` | numeri delle battute registrate suonate **dopo la frase precedente mandata al servizio** (al massimo le ultime 12, dalla più vecchia) | vuoto |
| `eseguiti` | ordini passati a `respond()` dopo la frase precedente, per qualunque strada (voce diretta o cervello): `[["Read","Report"]]`. Facoltativo ma utile: il gioco non ha un flag per il rapporto letto né per i due computer laterali | vuoto |
| `rio.y`, `rio.gira` | altezza e rotazione.y in radianti: avanti = (sen, cos), destra = (−cos, sen) | come oggi |
| `vista` | `{"occhio":[x,y,z],"mira":[x,y,z],"focale":544,"mezza_larga":427,"mezza_alta":240}`, misure vere della finestra. O c'è tutto o non vale | come oggi |
| `accesi` | numeri dei nodi della stanza accesi adesso: `[3,17]` | come oggi |
| `indicato` | nome inglese dell'oggetto sotto il puntatore | come oggi |
| `aperto` | finestra aperta davanti al giocatore: `mappa`, `parole`, `descrizione`, `comandi`. Rio risponde e la finestra resta; un ordine solo se la frase lo dava | niente di aperto |
| `oltre` | vero se `testo` è il resto di una frase detta prima della porta (la risposta di prima lo dava nel suo campo `oltre`, solo insieme a un ordine che porta fuori): si giudica come una frase normale | falso |
| `inventario` | `{"32":1}`: numero dell'oggetto e quantità, solo quelli che ha | come oggi |
| `tono` | come ha parlato, rispetto alla sua media: `{"volume":9.5,"velocita":1.4}`. `volume` = differenza in dB (0 = come sempre), `velocita` = rapporto (1 = come sempre). Mai audio | come oggi |
| `interrotta` | `{"id":6,"letto":"Ammaccata,"}`: la risposta `id` è stata troncata premendo il tasto; `letto` = le parti già comparse a schermo, unite da uno spazio (vuoto = niente). Manca se Rio aveva finito | come oggi |

`rio`, `vista`, `accesi` e `indicato` sono presi quando si **preme** il tasto.

Risposta (di solito 0,1-0,8 s se è un ordine, 2-2,5 s se è una chiacchiera; il servizio non supera mai gli 8 s, il gioco può mettere un limite di 10):

| Campo | Contenuto |
|---|---|
| `id` | quello della domanda. Se non è l'ultimo mandato, scartare |
| `dice` | sottotitolo italiano già pulito, con ` \| ` fra una parte e l'altra (stessa regola di `voices.tsv`, ogni parte al massimo circa 85 caratteri, mai `/`). **Di solito è vuoto** quando parte un ordine: parla la battuta originale del gioco. Se non è vuoto (e `dopo` è falso) si mostra mentre Rio si muove; appena parte una battuta registrata vince quella |
| `battuta` | numero di una battuta registrata da suonare al posto di `dice`, oppure 0. Se è diverso da 0, `dice` contiene lo stesso testo: se il gioco non può suonarla mostra `dice` |
| `base` | espressione: 0, 8, 16, 24, 32, 40 (tabella in `aggancio.md`) |
| `gesto` | 0, 31, 32, 33, 84, 100 o 103. Solo se è in piedi e ferma: se cammina o è seduta il servizio manda 0 |
| `ordini` | i passi da eseguire **in fila**. Ogni passo è una **lista di forme equivalenti**: il gioco prova la prima, se non vale la seconda, eccetera. `[[["Go to the","Desk"],["Desk"]], [["Read the notebook"],["Read","Notebook"]]]` = va alle scrivanie, poi legge il quaderno. Lista vuota = nessun ordine |
| `permessi` | uno per ogni passo di `ordini`: `"innocuo"`, `"conosciuto"` (l'ha detto con le parole dell'elenco) o `"confermato"` (ha appena detto di sì). Il gioco esegue un ordine che fa avanzare solo con `conosciuto`, oppure con `confermato` se la risposta di prima aveva `attende`. Campo mancante o più corto = nessun permesso |
| `poi` | testo o vuoto. Finiti tutti i passi, e quando Rio è ferma e il gioco ascolta, il gioco rimanda questo testo a `/frase` con `"seguito": true`; nella risposta a un `seguito` il gioco ignora gli ordini. Se un passo salta o arriva una frase nuova si butta |
| `dopo` | vero solo in pochi casi ("leggi il giornale e poi usciamo"): `dice` ("E adesso esco?") va mostrato **quando tutti i passi sono finiti**, non subito; se un passo salta, non va mostrato. Se il gioco non lo gestisce può ignorarlo: `dice` esce subito e la battuta originale lo copre |
| `programma` | vero se `dice` è il messaggio di aiuto del programma e non una battuta di Rio: mostrarlo senza bocca, gesti né sguardo, almeno 12 secondi |
| `attende` | vero se Rio ha appena fatto una domanda a cui serve un sì o un no ("Esco?", "Vuoi che lo legga?"), anche se la farà alla fine dei passi (`dopo`). **La frase dopo va mandata al servizio anche se è in lista**, tranne "stop" |
| `guarda` | `[x,y,z]`, solo qualche volta: il punto verso cui girare occhi e testa mentre parla, nelle coordinate vere del gioco, le stesse di `vista` (nei corridoi curvi il servizio raddrizza `vista` e rincurva questo; `rio` arriva già dritto). Se è dietro non si gira. Se manca, come oggi |
| `ms` | tempo impiegato |

### Come eseguire gli ordini

1. Il primo passo si passa a `respond()` subito, senza aspettare la fine del sottotitolo. Ricontrollare la validità in quel momento.
2. Gli altri quando il gioco ascolta di nuovo, dopo la battuta del passo precedente, provando le forme una per una nel vocabolario attivo **in quel momento**.
3. Se nessuna forma vale entro 30 s, scartare il passo e tutti quelli dopo, in silenzio.
5. **Mai nel passo esatto in cui lo script di un mobile torna ad ascoltare** (fine di una battuta, ripresa dell'ascolto): l'ordine va perso e quel mobile ignora tutto per circa tre minuti. Il gioco aspetta 12 passi di ascolto continuo e di silenzio, almeno 4 letture di fila dello script, e che Rio abbia finito di alzarsi o di allontanarsi (modo 7). Vale anche per le frasi dette mentre non ascoltava.
4. Una nuova frase del giocatore, una pausa, uno scontro o un cambio di scena cancellano i passi rimasti.
6. Ogni passo ha il suo permesso (`permessi`): vedi "La regola".

Il servizio propone il primo passo solo se è nella lista `ordini` ricevuta; i passi dopo solo se esistono nel vocabolario del posto dove si arriva.

### Frase nuova mentre si aspetta

Basta mandarla (in un'altra connessione): in meno di un decimo di secondo il servizio abbandona quella vecchia, che riceve `{"id":n,"errore":"annullata"}`. Una frase annullata non finisce nella memoria. Per annullare senza una frase nuova (pausa, scontro, cambio scena): `POST /annulla` con `{}`. (ignora le frasi arrivate da meno di mezzo secondo, così non colpisce per sbaglio quella nuova). Chiudere la connessione basta, ed è il modo più sicuro.

`dette` ed `eseguiti` di una frase annullata o andata in errore: il servizio ne ha comunque preso nota. Rimandarli con la frase dopo, in testa agli altri, non fa danni: li riconosce e li conta una volta sola.

### Errori

Stato HTTP 200 mai; 400 `richiesta` (JSON sbagliato o campo obbligatorio mancante), 409 `annullata`, 422 `fuori_scena`, 503 `non_pronto`, 500 `modello`, 504 `tempo`. Corpo sempre `{"id":n,"errore":"nome","motivo":"testo per il registro"}`.

## POST /fine

`{}` -> `{"fine":true}`: salva la memoria, ferma il modello, esce. Facoltativo: basta anche che il gioco si chiuda.

## Che cosa mandare al cervello e che cosa no

- **Ordine sicuro in lista** (soglie di `ascolto.md`) **e detto davvero** (`spoken.cpp`): parte subito, come oggi, senza passare di qui. Si dica al servizio alla frase dopo, con `eseguiti`.
- **Eccezione 1**: le frasi in lista che sono domande ("cosa c'è sul tavolo"). Sono in `prova_rio/cervello/domande_in_lista.txt`, una per riga, scritte **esattamente come nell'8ª colonna** dei file dei comandi: se la frase riconosciuta è lì, va a `/frase` con `vicino` compilato. Ci sono anche i saluti, gli insulti e verbi soli come "leggilo". Non ci sono spari, passo ("corri"), "fermati", parole speciali e scioglilingua: restano al gioco.
- **Eccezione 3**: tutte le frasi in lista che vogliono dire uscire dalla stanza (ordine che finisce con `hallway`, `corridor`, `exit the room`, `leave the room`, `go outside`), tranne "esci" da solo: il servizio risponde "Esco?". Da seduta, anche "curati" e "siediti".
- **Eccezione 2**: subito dopo una risposta con `attende` vero, tutto va a `/frase`.
- Vocabolari fuori dall'elenco (battaglie, dialoghi della storia, scioglilingua, consulto), scena non accesa, momento senza scheda: mai.
- Sicurezza media delle lettere sotto 0,70 o testo vuoto: non mandare.
- `dette`, `eseguiti` e "Rio aspetta un sì" di una frase annullata o andata in errore valgono ancora per la frase dopo.

## Aiuti e obiettivo

Tutti e due guardano le bandierine (flag) della partita, quindi vanno da soli con i salvataggi.

**`stanze/obiettivi.json`** (lo legge il gioco, senza passare dal cervello): la riga che dice che cosa stanno facendo adesso. È una lista; ogni voce ha due campi e basta:

    [
     {"se": {"73": 1, "74": 0}, "testo": "Controllare a fondo il laboratorio"},
     {"se": {}, "testo": "Rispondere alla ragazza che chiama alla radio"}
    ]

- `se`: numero del flag, scritto come testo, e valore `1` (acceso) o `0` (spento). Un flag che non esiste ancora vale 0: va letto **senza crearlo**. Un flag con un valore diverso da 0 è acceso.
- **Vince la prima voce con tutte le condizioni vere**, dall'alto in basso (la storia è scritta dalla fine all'inizio). L'ultima ha `se` vuoto e vale sempre.
- `testo`: UTF-8, al massimo 60 caratteri (oggi 49), senza punto. Vuoto = non mostrare niente.
- File che manca o rovinato: nessun obiettivo, nessun errore a schermo. Basta ricontrollare quando cambia un flag o la stanza.
- Dice solo quello che i due sanno già di dover fare. Negli scontri, nei filmati e nei menu conviene nasconderlo.

**`stanze/aiuti.json`** (lo legge `cervello/aiuti.py`; il gioco non fa niente): gli spunti di Rio quando chi gioca è bloccato. Nessun campo nuovo in `/frase`.

- `tratti`: come sopra, più `scene` (facoltativo: vale solo lì), `gioco` (battute registrate del consulto, dette per prime e una volta sola, con `battuta`) e i gradini `1`, `2`, `3`. Un gradino può essere una lista `[{"se": {...}, "testo": "..."}]`: vale il primo vero.
- `enigmi`: valgono finché `contesto` è uno di `voc`; `errori` = anche le risposte sbagliate fanno salire il gradino.
- I rompicapi di una stanza stanno nel suo `stanza.json`, `aiuti`, e valgono quando lui li nomina.
- Il gradino sale quando chiede aiuto, o ogni 3 sbagli nello stesso passaggio (contati nel diario); al passaggio dopo si ricomincia. Il conto sta nella memoria di Rio.
- Chiedere aiuto non dà mai un ordine: `ordini` è vuoto. Se il modello non dice lo spunto, esce la frase del file.

## Flag da mandare in `fatti`

L'elenco è in `stanze/NNN/gioco.json`, chiave `flag`: tutti quelli citati dal pacchetto più i 21 che dicono a che punto è la storia. Qui sotto quelli della prima stanza.

Tutti questi, anche a 0. Leggere senza crearli (`flags[n]` crea la voce e la fa finire nel salvataggio: serve una lettura apposta).

| Flag | Significato | Uso |
|---|---|---|
| 115, 106 | rivista guardata, letta | che cosa sa Rio |
| 116, 102 | giornale guardato, letto | |
| 442 | rapporto guardato | |
| 441 | bicchiere guardato | |
| 119 | ha sparato a una sedia | |
| 131 | computer centrale guardato | |
| 132, 130 | quaderno guardato, letto | |
| 136, 139, 120 | appunto guardato, letto, girato | |
| 138 | armadietto 1 sbloccato dall'operatore | luce verde o rossa |
| 101, 137, 200 | armadietto 1 aperto e chip preso | |
| 125, 126, 127 | armadietti 2, 3, 4 guardati | |
| 124, 114, 113 | si è nascosta nell'armadietto 2, 3, 4 | |
| 117, 118, 122 | sportelli 1, 2, 4 dei distributori guardati | |
| 216 | foglietto dello sportello 3 preso | parola speciale |
| 123 | pulsante del distributore premuto | |
| 128 | guardato sotto i distributori | |
| 133 | capsula della cella 1 presa | |
| 134, 135 | celle 2 e 3 guardate | |
| 1301-1309 | oggetti già nominati (li può scansionare l'operatore) | |

Elenco secco: `101,102,106,113,114,115,116,117,118,119,120,122,123,124,125,126,127,128,130,131,132,133,134,135,136,137,138,139,200,216,441,442,1301,1302,1303,1304,1305,1306,1307,1308,1309`

## Esempi

Chiacchiera:

    {"id":7,"testo":"Come ti senti?","vicino":null,"contesto":"ai_013","scena":13,"rio":{"cammina":false,"seduta":false},"vita":620,"fatti":{"131":0},"ordini":[["Go to the","Table"],["Leave the room"]],"dette":[]}
    {"id":7,"dice":"Ammaccata, ma in piedi. | Tu piuttosto, ci sei?","battuta":0,"base":0,"gesto":32,"ordini":[],"programma":false,"attende":false,"ms":1480}

Ordine in due passi, detto dalla stanza:

    {"id":8,"testo":"Leggi la rivista.",...}
    {"id":8,"dice":"","battuta":0,"base":0,"gesto":0,"ordini":[[["Go to the","Table"],["Table"]],[["Read the magazine"],["Read","Magazine"]]],"permessi":["conosciuto","conosciuto"],"programma":false,"attende":false,"ms":40}

Richiesta con parole sue: prima chiede, al sì va e legge.

    {"id":8,"testo":"dagli una letta, a quella rivista",...}
    {"id":8,"dice":"Vuoi che la legga?","ordini":[],"permessi":[],"attende":true,...}
    {"id":9,"testo":"Sì.",...}
    {"id":9,"dice":"","ordini":[[["Go to the","Table"],["Table"]],[["Read the magazine"],["Read","Magazine"]]],"permessi":["confermato","confermato"],"attende":false,...}

Uscita:

Dal servizio si esce sempre con la conferma. "Esci" da solo è in lista e il gioco lo esegue subito, come oggi, a meno che la risposta prima avesse `attende`.

    {"id":9,"testo":"andiamocene da qui",...}
    {"id":9,"dice":"Esco?","ordini":[],"attende":true,...}
    {"id":10,"testo":"Sì.",...}
    {"id":10,"dice":"","ordini":[[["Leave the room"],["Exit the room"]]],"permessi":["confermato"],"attende":false,...}

Errore (stato 503):

    {"id":11,"errore":"non_pronto","motivo":"il modello si sta caricando"}

## Prova senza modello

`servizio.py --finto` risponde all'istante senza modello né scheda video (frasi fisse, ordini riconosciuti dalle liste): serve a collaudare il gioco. `--finto 1500` aspetta 1500 ms prima di rispondere.
