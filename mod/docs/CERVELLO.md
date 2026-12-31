# Il cervello di Rio come servizio per il gioco

Lo accende il gioco di prova da solo, nascosto, e si spegne con lui. Non c'è niente da avviare a mano.
Questo foglio non anticipa niente della storia. **Quasi tutti gli altri file della cartella sì.**

## Che cosa cambia rispetto alla Rio della chiacchierata a tastiera

- **La stanza la dice il gioco.** A ogni frase il servizio riceve dov'è Rio, che cosa ha già guardato, che cosa può fare adesso. Se il cervello aveva previsto un'altra cosa, vince il gioco.
- **Una domanda non muove mai il gioco.** Con parole tue Rio si sposta, si ferma e poco altro; per leggere, prendere, aprire, premere, curarsi chiede prima "Vuoi che lo legga?" e aspetta un sì chiaro. Lo decide il programma, non il modello, e il gioco controlla di nuovo per conto suo.
- **Un ordine del gioco vale solo detto come ordine**: "leggi il giornale" sì, "poi legge il giornale", "leggerai il giornale", "guardi la televisione?" no. Se il riconoscitore storpia di poco un ordine, Rio chiede invece di farlo. Un ordine detto come domanda con le stesse parole parte solo se il riconoscitore perde il punto di domanda.
- **Prima capisce se è un ordine, poi parla.** È la domanda in più provata in `intelligenza/ordini_prova`. "Torna in mezzo alla stanza" è tornato in elenco, con un altro inizio ("vai in mezzo alla stanza"): era la parola "torna" a trarre in inganno il modello.
- **Quando parte un ordine Rio non aggiunge niente**: parla la sua battuta originale. Così parole e gesti non possono contraddirsi.
- **"Vai al tavolo e dimmi cosa vedi"**: parte subito, e quando è arrivata risponde guardando quello che ha davvero davanti.
- **"Curati" davanti a un mobile**: il gioco lì non lo ascolta, quindi prima si allontana e poi si cura.
- **Fruscii e parole senza senso**: se il riconoscitore è poco sicuro, dice subito "Non ho capito" invece di inventare un discorso.
- **Per uscire chiede "Esco?"** e aspetta il sì, anche con le frasi che il gioco conosce già ("vai alla porta", "vai via"). Se dici soltanto "esci", lo riconosce il gioco ed esce subito, come oggi.
- **Mentre sta uscendo** "aspetta", "no", "resta", "torna" la fermano davvero, senza passare dal modello (0,02 s).
- **Da seduta**: "curati" la fa prima alzare e poi curare; "siediti" ha solo una risposta a parole.
- **Una cosa sola alla volta**: se parli mentre sta pensando, lascia perdere la frase vecchia.
- **Se il modello manca, muore o ci mette più di 8 secondi**, il servizio lo dice e il gioco fa come oggi. Il modello morto si riaccende da solo.

## Come è andata nelle prove

Tutte passando dal servizio vero, con un gioco finto e frasi **scritte**, non dette a voce. Modello `gemma31`, 24/12/2026.

| Frasi | Ordini fatti bene | Si muove senza che tu l'abbia chiesto |
|---|---|---|
| Esame, metà A | 24 su 24 | 0 su 116 |
| Esame, metà B | 22 su 23 | 0 su 116 |
| Frasi scritte per la domanda in più | 71 su 72 | 1 su 68 |

- In 18 di questi ordini l'uscita è passata dalla conferma "Esco?": lì conta come giusto averla chiesta.
- **Attenzione**: A, B e quasi tutte le altre frasi erano già servite per mettere a punto il metodo. Dicono che montandolo non si è rotto niente, non quanto capirà te. Sull'esame mai visto la domanda in più ne faceva 30 su 35.
- **Tempi**: un ordine parte dopo 0,1-0,8 secondi; una risposta a parole arriva di solito dopo 2,2 secondi, 95 volte su 100 entro 3,5. Se parli subito dopo di lei può metterci un secondo in più.
- **200 frasi di fila**: tutte con risposta, nessun guaio, memoria del programma stabile. Dopo aver chiuso e riaperto si ricordava ancora nome e mestiere.
- **Modello ucciso a metà frase**: il gioco lo sa dopo 0,2 secondi e il modello si riaccende in una decina. Chiuso il gioco, in mezzo secondo si chiude tutto.
- **Frasi interrotte**: quella vecchia si ferma in meno di un decimo di secondo.

## Limiti

- Sbaglia ancora quando la frase è tagliata ("alle scriva") o si riferisce a un elenco detto prima ("comincia dal secondo").
- A volte scambia chi ha detto che cosa ("te l'ho appena detto" invece di "me l'hai").
- "Che cosa c'è scritto?" su un foglio che ha davanti non lo legge più da sola: chiede se deve leggerlo.
- Servono 18,6 GB liberi sulla scheda video. Se non ci sono aspetta, e intanto il gioco fa come oggi. Con almeno 20 GB liberi tiene due posti (vedi "Perché risponde in fretta"), con meno uno solo ed è più lenta: `rio.log` dice quanti (`modello acceso ..., posti 2`).
- Usa il Python di `strumenti/py`, che a sua volta si appoggia a quello di `uv` nella cartella dell'utente di Windows: se venisse tolto, il servizio non partirebbe.

## Perché risponde in fretta

Il modello è veloce solo se ha già letto quasi tutto quello che gli si manda. Quindi:

- **Due posti separati** (`motore_locale.py`: `-np 2 -c 32768 -ctxcp 3 -cram 0`). Posto 0: Rio che parla. Posto 1: le tre domande fuori scena, cioè "è un ordine?", "te lo chiede davvero?" e il controllo di sicurezza. Le loro regole stanno in fondo alle istruzioni fisse del posto 1 (`domanda_ordini.REGOLE`, le stesse parole di prima); nel messaggio resta solo la domanda. Chi aggiunge una domanda al modello deve dire il posto (`**M.posto(0)` o `M.posto(1)`) e tenere le istruzioni fisse di quel posto, altrimenti lo fa rileggere tutto.
- **La situazione è in ordine di quanto cambia** (`cervello._testa`): stanze di prima, ricordi, ultimi scambi, e in fondo ADESSO.
- **La legge prima che lui parli** (`rio_gioco.prepara`): dopo ogni risposta, all'arrivo in una stanza (`/scena`), quando la storia va avanti e quando nel diario del gioco compare qualcosa di nuovo, per esempio un ordine diretto (`servizio._veglia`, ogni secondo). `rio_gioco._prevista` calcola come sarà la situazione alla prossima frase; se sbaglia si perde solo tempo, perché la frase rifà i conti da sé.
- **Domanda e risposta insieme** (`rio_gioco._insieme`). Quasi sempre "è un ordine?" risponde "nessuno". Per le frasi di tipo domanda, parere e libera la risposta che Rio darebbe in quel caso si chiede subito, nel posto 0, mentre il posto 1 decide. **Non decide e non si vede**: `_ordine()` finisce come sempre, poi `_parole()` rifà tutto da capo, e quando chiede la risposta al modello `_chiedi()` consegna quella già partita solo se la richiesta è identica, parola per parola. Con un ordine, un caso incerto o un controllo di sicurezza che cambia il tono la richiesta è un'altra: quella partita si butta e il modello smette. Le frasi di tipo ordine aspettano la domanda da sola; con un posto solo, tutte.
- **La risposta non aspetta il ricordo.** `ricorda` è l'ultimo campo e non lo vede nessuno: la risposta esce appena c'è il gesto (`motore_locale.Corsa`), il ricordo entra in memoria e su disco poco dopo (`rio_gioco.raccogli`: in sottofondo, alla frase dopo, o quando il gioco salva). Se in un secondo e mezzo non arriva, resta quello che capisce il programma da solo (`di_se`).
- `LIFELINE_INSIEME=0` spegne tutte e due, per misurare. In `rio.log` una risposta partita insieme ha `(insieme)` dopo il tipo di frase. Prova: `../prove/insieme.py` (senza modello).
- `LIFELINE_POSTI=1` torna a un posto solo, per misurare. Prove: `../prove/due_posti.py` (senza modello), `../prove/misura_posti.py` (con il modello, prima e dopo).

## Che cosa resta scritto sul PC

Nella cartella dell'utente del gioco di prova, solo testo, mai audio: `rio.log` (che cosa hai detto e che cosa ha risposto), `rio_memoria/` (quello che Rio ricorda, una partita per file), `rio_log/` (messaggi del modello). Si possono cancellare.

## File

| File | Contenuto |
|---|---|
| `servizio.py` | HTTP, accensione e spegnimento del modello, annullamenti, memoria su disco |
| `rio_gioco.py` | dallo stato del gioco alla risposta: ordini, passi, conferma, sottotitoli |
| `ordini_innocui.json`, `innocui.py` | l'elenco chiuso degli ordini che possono partire da una frase libera; lo legge anche il gioco |
| `conferme.py` | le domande "Vuoi che...?" e le risposte sì, no, forse |
| `detto.py` | ha detto davvero quell'ordine dell'elenco? (lo stesso controllo è nel gioco, `spoken.cpp`) |
| `domanda_ordini.py`, `istruzioni_P6.txt`, `istruzioni_P7.txt` | le domande fuori scena: "è un ordine? quale?", "te lo chiede davvero?", controllo di sicurezza |
| `cervello.py`, `controlli.py`, `stanza_sim.py`, `scheda/` | la versione 3, con poche righe cambiate (cercare `GIOCO`) |
| `scena.py`, `come_scena.py`, `conferme_stanze.py` | la stanza in cui si trova Rio, letta da `../stanze`; dove il cervello parla e dove tace |
| `scena_013.py` | la prima stanza scritta a mano: **il cervello non la legge più**, la usano solo le prove |
| `richiami.py` | quello che lui ha raccontato: lo tiene tutto, lo ritrova, ogni tanto lo riprende; `moduli['richiami']` |
| `umore.py` | umore e confidenza che durano, facce e gesti, chi è vivo e chi ascolta; `moduli['umore']` |
| `motore_locale.py` | parla con llama-server |
| `domande_in_lista.txt` | frasi degli elenchi che il gioco manda qui (si rifà con `../strumenti/domande_in_lista.py`) |
| `prova_servizio.py` | solo per i collaudi |

Accordo con il gioco: `../PROTOCOLLO.md`. Prove: `../prove/`.

## La scheda a strati (`strati.py`)

La parte fissa è la scheda di T04 (`scheda/*_T04.*`) e vale per tutta la storia. Il resto si aggiunge secondo quello che è successo nella partita. **Se dopo la prima stanza non si è aperto niente, le istruzioni sono quelle di T04 byte per byte.**

1. `strati.stato` legge il diario e dà i momenti passati (`None` = prima stanza e niente di nuovo; `()` = più avanti, ma il diario non dice niente). È la chiave con cui il servizio decide se rimontare.
2. `strati.fatti` = tutti i fatti che Rio sa. Sta in `rio.scheda.aperti` (`None` = non si sa, si va a tappe) e va ai controlli, se la loro versione lo accetta (`Controlli(..., aperti=)`).
3. `strati.testi` toglie le frasi vecchie (`togli`), aggiunge le nuove in fondo alle sezioni e riscrive gli argomenti. Da "LA STANZA" in giù non tocca niente. Oltre 900 pezzi cade la cosa successa da più tempo.
4. Cambiano con lo stato anche: battute registrate da proporre e di riserva (via quelle fuori dal loro momento nel consulto, o con un fatto superato), nomi corretti dall'orecchio (`scheda/ANTICIPAZIONI_orecchio.tsv`), due esempi di tono, che cosa ha addosso, la riga "Niente ancora".

**Quando cambia `scheda_rio/`**: `PY cervello/scheda/porta_dentro.py` (`--prova` = controlla e basta), poi `PY prove/momenti.py` (30 secondi, tutte le stanze in tutti i momenti). Uno strato scritto male in gioco si salta e finisce in `strati.GUAI`.

**Dal pacchetto della stanza** (`stanza.json` o `cervello.json`, tutto facoltativo):
- `presenti`: `[{"chi":"Allen","se":{"208":1},"da":"T08","a":"T08","nota":"fa il morto"}]`. Rio sa che non è sola.
- `aiuti`: un rompicapo per voce. `{"id":"cassaforte","parole":"\\bcassafort\\w*","finche":[443],"1":[{"se":{"286":1},"testo":"..."}],"2":"...","3":1234}`. Prima richiesta: solo i fatti di `1` con i flag giusti; seconda (o dopo 3 minuti): `2`; dalla terza: `3`, numero della battuta originale o testo. `finche` = flag che dicono "risolto". `"gioco":true` = ci pensa il gioco. Il conto sta in `rio.moduli['aiuti']`. Si legge anche in `mai_dire.aiuti_ammessi`; lì le voci scritte a parole restano appunti.
- L'inventario mandato dal gioco (`inventario`) decide armi e oggetti nella riga "Addosso": nomi in `scena.OGGETTI`.

## Gli occhi di Rio (`percezione.py`)

Quello che si vede nella stanza sta in `stanze/NNN/spazio.json` (lo fa la squadra Percezione): cose che il gioco conosce e sfondo nello stesso elenco, con gli stessi campi. **Se il file manca, Rio fa come sempre.** `cose_comuni.tsv` = dizionario dei nomi, `generi.json` = i motivi veri per cui una cosa non si fa, tappa per tappa. Questi due si cambiano in `scheda_rio/lavoro/motivi/`, non qui.

- **Istruzioni fisse**: i nomi dello sfondo prendono il posto di "Il resto" scritto a mano; cambiano due regole di `rio_TNN.txt` ("se non è scritta non la vedi", "di' il motivo vero"). Sono scritte in `REGOLE`: se si riscrive la scheda, `prove/occhi.py` avvisa che non le trova più.
- **Accanto alla frase**: la riga della cosa nominata, dov'è rispetto a lei, uno o due motivi (altri se lui insiste), "da dove sei non ne vedi" per quello che lì non c'è, tre o quattro cose per "che c'è dietro di te?". Se non si capisce quale, le cose fra cui chiedere.
- **"Apri la porta"**: se sullo schermo ci sono altre porte e quella per uscire no, chiede quale. Se quella per uscire è davanti a lei o inquadrata, se non se ne vedono altre, o se il gioco non manda `vista`: "Esco?", come sempre.
- **Precedenza degli ordini veri**: una frase dell'elenco, o che nomina una cosa del gioco con le sue parole, non viene mai fermata. Qui non parte mai niente: si può solo dire "questa non è un ordine", e una domanda in sospeso ("Vuoi che lo faccia?") cade.
- **Controllo dopo**: finge di aver provato, dice che una cosa non serve o è finta ("niente di utile"), nega una cosa che c'è, ne inventa una che non c'è, dà all'operatore la colpa della cella.
- **Memoria**: `moduli['percezione']` = di che cosa si parlava (vale due frasi) e quante volte ha insistito. **Stanze con più ambienti**: `zona` e `visto_da`; quello che sta di là "da qui non si vede". **`stati`**: `[{"se":{"203":1},"accesi":[12],"spenti":[13],"aspetto":"aperta"},{"se":{"5":1},"via":true}]`, vale il primo con tutte le condizioni vere.
- **Che cosa sta sopra che cosa** (`Spazio.appoggio`, `sopra`, `cose_sopra`): dal nome ("la lampada sul comodino") o dalla posizione. Va nella riga del mobile ("Sopra: ...") e nel giro d'orizzonte ("la consolle, con sopra i guanti").
- **Due mobili uguali**: "che c'è sul comodino?" = tutti e due; "l'altro" = non quello di cui si parlava, o non quello più vicino; "a destra" = quello a destra guardando il letto. **Due cose con lo stesso nome in due ambienti**: vale quella che si vede; se conosce anche l'altra, chiede quale.
- **Lui dice che cosa vede** (`VEDE_LUI`): una cosa che c'è non si nega, e "non vedo niente" viene fermato. Se è sul mobile uguale lì accanto, si dice quella.
- `percezione.vicina(rio, _, frase)`: "vai lì", "vai vicino alla lampada" quando ci è già davanti = guardare quella cosa (se fa avanzare, prima chiede). `percezione.quella_che_vede(rio, unita, frase)`: una frase dell'elenco uguale per due posti va alla cosa che ha davanti.
- Prova: `prove/occhi.py` (30 s, senza modello). E `prove/partita_utente.py` (1 minuto): la prima partita dell'utente. In `/prova` `che: ultima` il campo `occhi` dice che cosa ha capito.

## I punti d'aggancio (per chi scrive un modulo)

Ogni modulo è un file di questa cartella e contiene solo le funzioni che gli servono, con i nomi qui sotto. Il file che manca o la funzione che manca vuol dire "come prima". Chiamate: `scena.gancio`, `scena.passa`, `Cervello._aggancio`, `Cervello._agganci`. Prova: `../prove/agganci.py`.

**Regola unica**: la funzione riceve `(rio, valore, ...)` e restituisce il valore cambiato; `None` = lascialo com'è. `rio` è il `RioNelGioco`: `rio.memoria`, `rio.diario`, `rio.stanza`, `rio.n` (numero della frase), `rio.delicato` (lui sta male: niente battute), `rio.controlli`, `rio.richiesta` (l'ultima fotografia del gioco, campi in forma: `leggi_richiesta`).

Tutti i moduli, in quest'ordine: `percezione`, `noi_due`, `umore`, `richiami`, `tono`, `iniziativa`.

| Funzione | Quando | Valore |
|---|---|---|
| `prima(rio, _, d)` | a ogni frase, appena letto che cosa è successo nel gioco, anche se poi non c'è risposta. `d['tono']`, `d['interrotta']` sono qui | niente |
| `ricordi(rio, righe, frase, fuoco)` | righe sotto "SU QUELLO DI CUI PARLA, TU SAI" | elenco |
| `note(rio, righe, frase, k)` | la parentesi sotto la sua frase, **il posto per umore, richiami e tono**. `k` = domanda, parere, libera... Può essere chiamata due volte per la stessa frase | elenco |
| `problemi(rio, trovati, x, frase)` | controlli sulla risposta `x` (`x['dico']`), anche su una frase alla volta: aggiungere `('chiave', 'che cosa non va, detto al modello')`. Con una chiave di `cervello.LIEVI` è un difetto di stile | elenco |
| `dopo(rio, r)` | risposta pronta. Può cambiare `umore_base` e `gesto_n`, non `dice` (è già in memoria) | `r` |
| `conserva(rio, _, che, voci)` | un attimo prima di dimenticare: `che` = `'scambi'`, `'di_lui'`, `'di_te'` | niente |
| `intanto(rio, _, lavoro)` | in sottofondo, dopo la risposta: qui si può usare il modello. Una frase nuova interrompe con `Annullata`: non fermarla | niente |

Solo uno:

| Funzione | Che cosa |
|---|---|
| `iniziativa.parla(rio, _, d)` | `POST /iniziativa`: `{'dice': ..., 'umore': 'sorriso', 'gesto': 'nessuno', 'battuta': None}` o `None`. Subito, senza modello. Un'offerta o un "fatto" vengono buttati, e se Rio aspetta un sì non viene nemmeno chiamata |
| `strati.stato(_, rio, n, tappa, d)` | che cosa della storia è aperto: un valore usabile come chiave (tupla, testo), `None` = la scheda della tappa e basta. Se cambia, il servizio rimonta le istruzioni prima della frase. `d` è la richiesta grezza di `/frase` o `/scena`; il diario qui non è ancora stato riletto |
| `strati.testi((istruzioni, argomenti), tappa, stato)` | i due testi della scheda, prima del controllo dei fatti `[#...]`. Lo stato resta in `rio.scheda.stato` |
| `strati.fatti`, `voci`, `riserva`, `orecchio`, `esempi`, `vesti` `(valore, tappa, stato)` | le altre parti della scheda: vedi "La scheda a strati" |
| `percezione.stanza(testo)` | la descrizione che entra in LA STANZA |
| `percezione.scheda(scheda)` | scheda appena montata: si possono cambiare `scheda.testo` e `scheda.noto` |
| `percezione.parole(parole, s)` | parole lecite in quella stanza (elenco o insieme), una volta per stanza |
| `percezione.capisci(rio, falso, frase)` | prima di tutto il resto sugli ordini. `True` = non può essere un ordine, e `rio.capita` è già scritto. `rio.conferma` e `rio.chiesta_uscita` sono ancora quelli della frase prima |
| `percezione.tipo(rio, k, frase, intesa, incerta)` | il tipo di frase, prima della nota "non è una cosa che da qui puoi fare" |
| `percezione.fuoco(rio, cose)`, `percezione.registrate(rio, numeri)` | le schede delle cose nominate e le battute registrate da proporre |
| `percezione.guarda(rio, _, risposta)` | `[x,y,z]` per il campo `guarda` |

Tre cose da sapere:
- **Quello che un modulo ricorda sta in `rio.moduli['nome']`**, solo roba che entra in JSON (niente insiemi, chiavi di testo). Va con la memoria della partita e con i salvataggi; se la frase viene annullata torna indietro quello che è cambiato dopo `prima`. Rileggerlo ogni volta da lì, senza tenerne una copia.
- **Un modulo che si rompe non fa perdere la frase**: vale il valore di prima e l'errore va in `rio.guai`, poi in `rio.log`. Nelle prove guardare sempre `rio.guai`. Fanno eccezione `strati` e le prime tre di `percezione`: lì l'errore si vede subito.
- **Gli ordini non si toccano.** La domanda sugli ordini non vede né note né ricordi, e un ordine senza permesso viene fermato lo stesso alla fine. `cervello` e `rio_gioco` vanno importati dentro le funzioni, non in cima al file.

**Dialoghi guidati** (`dialogo.py`, spento finché in `stanze_attive.json` non c'è `"dialoghi": true`): `rio.dialogo` è la scheda del dialogo di questa frase, o `None`. Se c'è, `capisci()` prende il posto di `_ordine()`, `chiudi()` toglie voci e gesti, `problemi()` entra nei controlli degli enigmi. Prove: `prove/dialoghi.py` (senza modello, un minuto), `prove/dialoghi_vero.py` (col modello).
