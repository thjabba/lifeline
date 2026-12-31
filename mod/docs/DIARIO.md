# Il diario di Rio (contratto fra gioco e cervello, versione 1)

Richiesta dell'utente (25/12, mattina): Rio deve ricordare quello che è successo nel gioco (ha ucciso il mostro, che cosa c'era scritto sulla rivista). Un sistema unico per tutto il gioco, non stanza per stanza: qualcosa che si scrive mentre si gioca e che Rio legge ogni volta che le si parla. **Va di pari passo con i salvataggi**: partita nuova = diario vuoto; caricato un salvataggio, Rio ricorda solo quello che era successo fino a quel punto, anche se dopo quel salvataggio si era giocato ancora.

## Chi fa che cosa

- **Il gioco scrive** un file di testo, una riga JSON per ogni cosa successa. Non decide che cosa è importante e non scrive frasi: solo fatti, in tutte le scene, senza elenchi per stanza.
- **Il cervello legge** quel file a ogni frase e ne fa ricordi (`cervello/diario.py`).
- Il diario non cambia niente del gioco: legge e basta. Non entra nel file di salvataggio, che resta identico byte per byte. Si scrive anche con "Rio libera: No", così se la si accende a metà partita Rio sa già tutto.

## I file, nella cartella utente (`LIFELINE_USER_DATA`)

    rio_diario/<partita>.jsonl          il diario della partita in corso, si allunga mentre si gioca
    rio_diario/salvati/<segno>.jsonl    copia fatta nel momento in cui si salva; <segno> = impronta del salvataggio (saved_mark, 16 cifre esadecimali)

- **Partita nuova**: `<partita>` nuovo (`nuova-<ora>`), file vuoto. Comincia con il tutorial (scena 1000). Vale come partita nuova anche "Dati completi" caricato dopo il finale: il gioco azzera la storia e riparte dalla prima stanza.
- **Salvataggio**: si copia il diario com'è in quel momento in `salvati/<segno>.jsonl`, quando il gioco ha davvero scritto il file (aprire il menu e uscire senza salvare non fa niente).
- **Caricamento** (anche dello stesso salvataggio due volte di fila, anche dopo essere morti): `<partita>` nuovo (`ripresa-<ora>`); il file comincia come copia di `salvati/<segno>.jsonl`. Se la copia non c'è (salvataggio fatto prima di questo lavoro) il file comincia con la riga `{"t":0,"e":"senza_passato"}` e, appena lo stato caricato è pronto, una riga `stato` (sotto): così Rio sa lo stesso che cosa ha già fatto, anche se non sa quando e in che ordine.
- Altri modi di tornare indietro non ce ne sono: dopo la morte ("Fine comunicazione", scena 1015) il gioco offre solo "Carica dati" ed "Esci" (al titolo). Controllato in tutti i programmi del gioco.
- Scrittura: riga intera e flush, UTF-8, `\n`. Un errore di disco non deve mai fermare né rallentare il gioco. Si tengono gli ultimi 40 diari di partita e tutti quelli dei salvataggi. Se il disco rifiuta, il gioco va avanti, tiene il diario in memoria e ogni dieci secondi riprova a riscriverlo tutto.

## Le righe

Sempre `t` (secondi di gioco dall'inizio della partita, con un decimale; dopo un caricamento continua da dove era) e `e` (che cosa). `s` = numero della scena, in tutte.

| `e` | Altri campi | Quando |
|---|---|---|
| `scena` | | si entra in una scena di gioco (non menu, titolo, salvataggio) |
| `ordine` | `v` vocabolario senza `.ctx`, `o` i pezzi dell'ordine | un ordine è passato a `respond()`, è stato accettato e la grammatica del posto lo capisce, per qualunque strada (voce, cervello), anche nei dialoghi guidati. **Non** quelli dello scontro: vedi sotto |
| `voce` | `n` numero della battuta registrata | comincia una battuta registrata (tutte le scene). Le parole di Rio libera no, nemmeno quando risponde con una battuta registrata (`battuta`). Durante uno scontro non si scrivono le grida di combattimento (banco `b024`: "Occhio sinistro!", "Ricarico!"); le battute della storia sì |
| `flag` | `n`, `x` 1 o 0 | cambia una bandierina della storia. Regola: **solo i numeri sotto 1998**. Da lì in su sono tutte di servizio (menu, salvataggi, telecamere, passaggi): in tutti i 52 programmi del gioco ognuna viene anche spenta. Sotto ce ne sono 937, quasi tutte solo accese. Una che cambia più di 20 volte nello stesso file non si scrive più |
| `oggetto` | `n` numero nell'inventario, `q` quanti adesso, `d` differenza | cambia la quantità di un oggetto posseduto (banco 0), fuori da uno scontro. Quello che si consuma negli scontri (capsule, granate) no |
| `vita` | `q` adesso, `d` differenza | cambia la vita fuori da uno scontro. Una riga sola per volta, mezzo secondo dopo che si è fermata |
| `scontro` | `x` 1; `nemici` numero del modello, uno per nemico (`["sk024"]`); `famiglie` che nemico è, nello stesso ordine (tabella sotto); `q` vita, `c` capsule | comincia uno scontro (vocabolario `os_btl*` e pannello di combattimento aperto: l'addestramento del tutorial non conta). La riga esce due secondi dopo, con il `t` giusto: i nemici arrivano uno alla volta |
| `scontro` | `x` 0; `esito` `vinto`, `perso` o `finito` (se non si capisce); `durata` in secondi; `nemici` **tutti**, anche quelli arrivati dopo; `uccisi` quanti ne ha uccisi; `q` vita alla fine; `min` vita più bassa; `ferite` quante volte l'hanno colpita; `c` capsule usate; `ordini` = `{"shoot + left eye": 4, ...}` quante volte ogni ordine | finisce. `vinto` = tutti i nemici arrivati sono morti; `perso` = è morta lei; `finito` = tutto il resto (è scappata, l'ha interrotto la storia). Una riga sola per tutto lo scontro, così il diario resta corto |
| `filmato` | `nome` | comincia un filmato a tutto schermo |
| `stato` | `flag` = elenco dei numeri di tutte le bandierine accese in quel momento (stessa regola di `flag`: senza quelle tecniche) | una volta sola, dopo `senza_passato` |
| `morta` | | la vita arriva a zero o parte la fine partita |

Righe che il cervello non conosce: le salta.

**Quanti nemici**: contare quelli della riga di fine, non di inizio. Nel corridoio 061 comincia con uno e finisce con tre (`"nemici":["sk025","sk025","sk025"],"uccisi":3`).

| `famiglie` | nome nei file del gioco | modelli |
|---|---|---|
| 1 | `cat` (bruco) | sk024, sk009, sk010 |
| 2 | `lee` (sanguisuga) | sk011, sk012, sk013, sk014, sk025 |
| 3 | `flo` (rana) | sk006, sk007 |
| 4 | `she` (conchiglia) | sk005 |
| 6 | `pla` (pianta; animazioni `sefa`) | sk022 |
| 7 | `squ` (calamaro) | sk028 |
| 8 | `sag` (airone) | sk030 |

Visti giocando solo 1 e 2; gli altri letti nei file. `t` non è sempre crescente di riga in riga: la riga di inizio scontro può seguirne una di due secondi dopo.

Il tutorial è la scena 1000: lì non c'è Rio, sono esercizi del giocatore.

## Quello che il gioco dice al cervello

- `POST /inizio`: `{"partita":"<partita>", "da":"<segno>"}`. `da` solo dopo un caricamento, e solo la prima volta (se il servizio riparte a metà partita il gioco rimanda `partita` senza `da`, per non perdere quello che si sono detti dopo). Parte in qualunque scena, non solo nella prima stanza. Il servizio fa la stessa cosa con la memoria della conversazione: comincia dalla copia fatta con quel salvataggio, se c'è; altrimenti cerca la vecchia (`prima`, facoltativo: il nome della partita trovato in `rio_partite.tsv`, come oggi); altrimenti vuota.
- `POST /salvato` (nuovo): `{"partita":"<partita>", "segno":"<segno>"}` appena il salvataggio è fatto. Il servizio copia la memoria della conversazione com'è in quel momento. Se il servizio non è acceso, niente.
- `POST /frase`: campo nuovo facoltativo `diario` = nome del file (`<partita>.jsonl`, senza cartella). Il servizio lo cerca in `<utente>/rio_diario/`. Le righe devono essere già scritte sul disco quando la frase parte.
- `eseguiti` e `dette` restano come sono.
