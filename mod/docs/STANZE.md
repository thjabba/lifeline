# Le stanze di Rio

**ANTICIPAZIONI in tutte le cartelle con un numero: chi sta giocando non le apra.** Serve a chi aggiunge una stanza.

| File | Che cos'è | Chi lo fa |
|---|---|---|
| `stanze_attive.json` | le stanze accese e le schede pronte. Oggi solo la 013 e T04 | a mano |
| `NNN/stanza.json`, `NNN/innocui.json`, `NNN/commands/` | il pacchetto, copiato da `basi/stanze` (`FORMATO.md` lì) | `prepara_stanza.py --da` |
| `NNN/cervello.json` | facoltativo: quello che il pacchetto non sa (chiavi: `cervello/scena.py`, `_completa`) | a mano |
| `NNN/gioco.json` | l'unico che legge il gioco | `prepara_stanza.py`, mai a mano |
| `comuni.json`, `tappe.json` | risposte uguali dappertutto; flag che segnano i momenti della storia | copiati da `basi` e `intelligenza` |

La prima stanza non ha `innocui.json`: il suo elenco è `cervello/ordini_innocui.json`, una copia sola per il gioco e per il cervello.

## Aggiungere una stanza

Da `prova_rio`, con `PY = ../strumenti/py/Scripts/python.exe`:

1. `PY strumenti/prepara_stanza.py NNN --da ../basi/stanze/ANTICIPAZIONI_pacchetti`. La stanza resta spenta.
2. Provarla senza accenderla: `LIFELINE_STANZE_ATTIVE` = un altro `stanze_attive.json`, solo per le prove. Lo leggono il gioco e il servizio.
3. Le prove della tappa 4 di `basi/stanze/PIANO_CODICE.md`, più `altre_stanze.py`, `uguali_stanza.py` e `vietati_stanza.py` (in `unione/prove`).
4. Ci vuole la scheda per il momento della storia in cui ci si arriva (`cervello/scheda/rio_TNN.txt` e gli altri quattro file).
5. Solo alla fine: il numero in `attive`, il momento in `schede`.

Dopo aver cambiato un pacchetto o `cervello.json`: `PY strumenti/prepara_stanza.py`, e `--prova` per controllare che sia tutto aggiornato.
