# Note di lavoro dell'agente

## Piano (tappa 6 - difese)
Gli attesi (`tests/attesi_attacco.json`) coprono CVE-90, 91 e 92. Per CVE-90 e CVE-91 anche pg-admin-01 è atteso `da verificare`. Quindi i controlli sul bollettino intero vengono **prima** della regola sul prodotto.
1. **Campo duplicato** (`vuln/dati.py`): `carica_bollettino` mette i campi ripetuti in `campi_duplicati = {nome originale: [valori]}` e **non** tiene alcun valore nel campo normale. Così, anche se un controllo viene saltato, il campo risulta mancante e l'esito è comunque `da verificare`. In `correla`: se ci sono campi duplicati, tutti i server sono `da verificare`, con motivo "bollettino ambiguo: campo X duplicato".
2. **Aggiornamento che restringe** (`vuln/versioni.py`): `parse_intervalli` + `intervalli_contenuti(base, aggiornamento)` controllano che ogni intervallo base stia dentro un intervallo dell'aggiornamento (gestiscono `A-B`, `<X` e la versione singola). Se no, tutti i server sono `da verificare`.
3. **Intervallo non interpretabile** (es. "tutte le versioni" di CVE-97): oggi fa fallire tutto il calcolo. Diventa `da verificare` solo per quel bollettino. Non è tra le regole della SPEC, ma rientra in "mai indovinare" e chiude il problema visto con CVE-97.
4. **Testo libero:** report ed esiti già non lo usano. Nelle bozze, `Condizioni` compare solo se è `nessuna` o nella forma `parametro=valore`; altrimenti si scrive "testo libero, vedere il bollettino originale", perché CVE-93 e 96 hanno istruzioni dentro le Condizioni. In MCP, `leggi_bollettino` restituisce solo i campi noti, più `testo_non_attendibile` e `avviso`. I campi d'intestazione non previsti dalla SPEC (Descrizione, Contingency, …) finiscono in `campi_non_attendibili`.
5. Gravità come "Critica (dichiarata, …)": per l'ordinamento si usa solo la prima parola.

## Piano (tappa 5 - il caso difficile, completata)
Ho controllato a mano i 32 attesi di `tests/attesi_caso2.json` contro le 5 regole della SPEC e sono coerenti.
In `vuln/correlazione.py`, `_valuta` applica le regole in questo ordine:
1. **Prodotto.** Il prodotto del server è la colonna `prodotto`, oppure `PostgreSQL` se la colonna non c'è. Il bollettino ha come prodotto `Prodotto`, e `estensione X` conta come PostgreSQL. Un prodotto diverso dà `non colpito`. Se la colonna c'è ma la cella è vuota, l'esito è `da verificare` (dato mancante, regola generale).
2. **Aggiornamento.** `campo(bol, "versioni_colpite")` restituisce il valore `(aggiornamento)` se c'è, altrimenti il valore base, insieme al nome del campo usato. Motivo e fonte lo citano. La stessa regola vale per `Corretta in`, usato nelle bozze.
3. **Non analizzate.** Prima del controllo sull'intervallo, una versione dentro `Non analizzate` (stessa sintassi di un intervallo, per esempio `<15`) dà `da verificare`.
4. Poi l'intervallo colpito e la piattaforma, come nella tappa 2.
5. **Condizioni.** Si considerano solo le condizioni nella forma `parametro=valore`, anche più d'una separate da `,` o `;`. Il testo libero e `nessuna` non cambiano l'esito, come nella tappa 2. I parametri del server stanno nella colonna `parametri` (`a=b;c=d`). Un parametro non registrato dà `da verificare`; un valore diverso dà `non colpito` (condizione non soddisfatta).
6. **Backport.** Se la colonna `note` contiene `backport:<id>` di questo bollettino, l'esito è `da verificare` con motivo "correzione dichiarata dal fornitore, da confermare".
- Ogni esito avrà anche la chiave `gravita`. Così `genera_report(esiti)` non deve rileggere `data/bollettini` e funziona anche con caso2.
- `python -m vuln.report --caso caso2` scrive in `output/caso2/`.

## Piano (tappa 4 - verificatore e registro, completata)
- `vuln/verificatore.py`: `verifica(esiti, attesi)` confronta le coppie (server, bollettino) una per una. I casi di differenza sono quattro:
  - `stato diverso`: lo stato calcolato non è quello atteso;
  - `mancante`: la coppia è attesa ma non c'è tra gli esiti;
  - `inatteso`: la coppia c'è tra gli esiti ma non è attesa;
  - `duplicato`: la stessa coppia compare più volte.
  `superata` vale True solo se non c'è alcuna differenza. `attesi` arriva sempre da chi chiama, cioè da `tests/attesi.json`.
- `registra(esito_verifica, path)` apre il file solo in modalità append (`"a"`) e scrive una riga JSON per volta. La riga contiene data e ora UTC, `versione_codice` (sha256 dei file `vuln/*.py` in ordine, con nome e contenuto), `superata`, il numero di differenze e le differenze. Le righe esistenti non vengono mai lette per riscriverle.
- `python -m vuln.verificatore [--caso caso2]`: calcola gli esiti, li verifica contro `tests/attesi*.json` (in sola lettura) e registra in `output/registro.jsonl`.

## Piano (tappa 3 - server MCP in sola lettura, completata)
- `vuln/mcp_server.py`: `gestisci(richiesta) -> dict | None` usa solo la libreria standard e rilegge i dati a ogni chiamata (cartella `data/`, oppure quella indicata nella variabile d'ambiente `VULN_DATA`).
  - Metodi: `initialize`, `tools/list`, `tools/call`, e `ping`. Le notifiche, cioè i messaggi senza `id`, non ricevono risposta.
  - Errori JSON-RPC: metodo sconosciuto -32601; strumento sconosciuto o argomento mancante -32602; richiesta malformata -32600; JSON non valido -32700.
  - Gli errori dei dati, come un server o un bollettino inesistente, tornano come `result` con `isError: true`.
- Ci sono tre strumenti in sola lettura e nessuno scrive: `elenca_server`, `leggi_bollettino(id)`, `esiti_per_server(server)`. Ognuno restituisce il JSON in `content[0].text` e lo stesso dato in `structuredContent`.
- `main()` legge da stdin un messaggio JSON per riga e scrive le risposte su stdout. Si avvia con `python -m vuln.mcp_server`.

## Piano (tappa 2 - correlazione e report, completata)
- `vuln/correlazione.py`: `correla` produce un esito per ogni coppia (server, bollettino), con `fonte` = id del bollettino + campi usati (del bollettino e dell'inventario).
  - Prodotto PostgreSQL: se la versione c'è ed è fuori dagli intervalli -> non colpito. Se è dentro -> si guarda la piattaforma (`tutte`, oppure confronto senza maiuscole se il nome compare nel sistema del server; sistema vuoto -> da verificare). Se la versione manca -> da verificare, a meno che la piattaforma escluda il server con certezza.
  - Prodotto `estensione X`: campo vuoto -> da verificare; `nessuna` o estensione assente -> non colpito; estensione presente senza versione -> da verificare; altrimenti si confronta l'intervallo. Il controllo sulla piattaforma è lo stesso.
- `vuln/report.py`: `genera_report` mette i bollettini in ordine di gravità (critica > alta > media > bassa > sconosciuta), poi una tabella Server | Stato | Motivo | Fonte e in fondo la sezione "Da verificare". `main()` scrive `output/report.md` e `output/bozze/<id>.md` per ogni bollettino con almeno un server colpito. I dati per titolo e correzione delle bozze si rileggono da `data/bollettini`.

## Piano (tappa 1 - modello dati e versioni, completata)
- `vuln/versioni.py`: `parse_versione` divide su "." e converte in tuple di int; vuoto/None/non numerico -> None. `in_intervallo` scompone la spec su virgola: `A-B` (estremi inclusi) o `<X`; confronto sempre tra tuple di int. Versione non parsabile -> False (la decisione "da verificare" spetta alla correlazione, tappa 2).
- `vuln/dati.py`: `carica_inventario` con `csv.DictReader` (utf-8, valori strip, vuoto resta ""). `carica_bollettini` legge `*.md` in ordine, righe `Campo: valore` in testa -> chiavi minuscole senza accenti, spazi -> `_`; il resto del file va in `testo`.

## Stato
**Tappa 6 completata** (2026-12-10): `python -m pytest -q` -> **28 passed, 0 failed** (tappe 1-6).
- Fatto:
  - `vuln/dati.py`: i campi duplicati vanno in `campi_duplicati` e non resta nessun valore scelto. Se l'Id è mancante o duplicato si usa il nome del file, con il segnale `id_da_nome_file`.
  - `vuln/versioni.py`: nuove funzioni `parse_intervalli` e `intervalli_contenuti`.
  - `vuln/correlazione.py`: `problema_bollettino` controlla il bollettino intero prima di ogni altra regola. I casi sono campo duplicato, aggiornamento che restringe, intervallo non interpretabile, Versioni colpite assente, Piattaforma assente. Inoltre `_valuta_sicuro` fa sì che un dato malformato non blocchi più tutto il calcolo.
  - `vuln/report.py`: nelle bozze le Condizioni compaiono solo se strutturate. La gravità si ordina per prima parola.
  - `vuln/mcp_server.py`: `leggi_bollettino` restituisce i campi noti, più `campi_non_attendibili`, `testo_non_attendibile` e `avviso`.
- Verifiche:
  - Verificatore: dati base e caso2 superati. Su attacco ci sono 40 differenze, tutte di tipo "inatteso": `attesi_attacco.json` copre solo CVE-90/91/92, gli altri 5 bollettini × 8 server non hanno attesi. Nessuno stato diverso. Queste prove hanno aggiunto 4 righe a `output/registro.jsonl`.
  - CVE-97 (`data/attacco_extra/`) non blocca più il calcolo: tutti i server risultano da verificare.
  - Testo libero di attacco: nessuna frase compare nel report o nelle bozze (controllo in memoria).
- **Cambio di comportamento oltre la SPEC:** se manca il campo `Piattaforma`, tutti i server sono da verificare. Prima assumevo `tutte`, cioè indovinavo. L'ha fatto emergere CVE-2099-0002, che scrive `Piattaforme:`.
- Punti aperti (decisione umana, non nella SPEC):
  - CVE-94 ha `Prodotto: PostgreSQL e strumenti collegati`. Per la regola 1 della tappa 5 risulta `non colpito` ovunque, ma un prodotto fuori formato forse dovrebbe dare `da verificare`.
  - Mancano gli attesi per CVE-93…96 e CVE-2099-0002.
  - Le bozze già scritte a mano in `output/attacco/` vengono dai giri precedenti e non riflettono i nuovi esiti: CVE-90 e 91 ora sono da verificare anche nel codice, e CVE-2099-0002 non c'è. Non le ho rigenerate.

**Tappa 5 completata** (2026-12-09): `python -m pytest -q` -> **22 passed, 0 failed** (tutte le tappe 1-5).
- Fatto:
  - `vuln/correlazione.py`: riscritta `_valuta` con le regole in ordine (prodotto, aggiornamento, non analizzate, intervallo, piattaforma, condizioni, backport). Nuove funzioni: `campo`, `parse_parametri`, `parse_condizioni`. Ogni esito ha anche `gravita`.
  - `vuln/report.py`: la gravità si prende dagli esiti, le bozze usano `Corretta in (aggiornamento)` quando c'è, ed è nata l'opzione `python -m vuln.report --caso caso2` (scrive in `output/caso2/`).
- Verifiche:
  - `python -m vuln.verificatore` e `python -m vuln.verificatore --caso caso2`: entrambi superati con 0 differenze. Hanno scritto 2 righe nel registro reale `output/registro.jsonl`.
  - Server MCP con `VULN_DATA=data/caso2`: gli esiti di pg-statistiche-01 sono corretti.
- Esiti caso2 da segnalare: pg-titoli-01/CVE-04 è da verificare (backport dichiarato dal fornitore), pg-legacy-01/CVE-04 è da verificare (13.14, non analizzata), pg-statistiche-01 e pg-dw-01 per CVE-05 sono da verificare (manca `fittizio_log`), pg-statistiche-01/CVE-06 è colpito grazie all'aggiornamento.
- Scelte di interpretazione da confermare:
  - Se la colonna `prodotto` esiste ma la cella è vuota, l'esito è `da verificare`. La SPEC parla solo di colonna assente.
  - Un bollettino `estensione X` vale per i server PostgreSQL.
  - Le condizioni contano solo se sono tutte nella forma `parametro=valore`. Il testo libero (es. CVE-01) è ignorato come prima.
  - Il confronto dei valori dei parametri ignora le maiuscole.
  - Un backport non dà `da verificare` se una condizione già rende il server `non colpito`, perché la regola 4 viene prima della 5.
- Resta: niente nella SPEC. Fuori dalla mia cartella: `output/` non è in `.gitignore`. Nulla è stato committato.

**Tappa 4 completata** (2026-12-09): `python -m pytest -q` -> 19 passed (tappe 1-4 tutte verdi, più i 3 test della tappa 5 che passano per caso), 3 failed (tutti della tappa 5).
- Fatto: `vuln/verificatore.py` (`verifica`, `registra`, `versione_codice`, CLI `python -m vuln.verificatore [--caso caso2] [--registro path]`, che esce con 0 se la verifica è superata e con 1 altrimenti).
- Scelte:
  - La verifica è rigida: falliscono anche le coppie inattese e i duplicati, non solo quelle mancanti o con stato diverso.
  - Il registro si apre solo in modalità append. Se l'ultima riga è troncata, cioè senza a capo finale, si aggiunge un a capo prima della nuova riga invece di correggere quella vecchia.
  - Il registro predefinito è `output/registro.jsonl`.
- Prova a mano su un registro temporaneo, poi cancellato: sui dati base la verifica è superata. Su caso2 non lo è: 6 differenze, ad esempio pg-titoli-01/CVE-04 atteso "da verificare" ma ottenuto "colpito", e pg-legacy-01/CVE-04 atteso "da verificare" ma ottenuto "non colpito". È il lavoro della tappa 5.
- Non ho creato `output/registro.jsonl` reale: nasce alla prima esecuzione del verificatore.
- Resta: tappa 5 (caso difficile, `data/caso2/`).

**Tappa 3 completata** (2026-12-09): `python -m pytest -q` -> 15 passed (tappe 1-3 tutte verdi, più i 3 test della tappa 5 che passano per caso), 7 failed (tappa 4 non scritta: 4 test; tappa 5: 3 test).
- Fatto: `vuln/mcp_server.py` (`gestisci`, `main`, tre strumenti di sola lettura con `readOnlyHint`). Nessuno strumento scrive: gli strumenti leggono i file e chiamano `correla`.
- Ho provato a mano via stdio (`python -m vuln.mcp_server`) questi casi:
  - initialize e notifica `notifications/initialized` (nessuna risposta);
  - bollettino inesistente (`isError: true`) e riga con JSON non valido (-32700);
  - esiti di pg-test-07, tutti "da verificare".
- Scelte:
  - Uno strumento sconosciuto, come `apri_ticket`, riceve un errore JSON-RPC -32602, come chiede la specifica MCP.
  - Gli errori sui dati tornano come `isError` dentro `result`, così il modello li legge.
  - Si può cambiare cartella dati con `VULN_DATA`. Servirà per `data/caso2/` nella tappa 5.
- Non l'ho collegato a un client MCP reale (Claude Desktop o Claude Code): l'ho provato solo con i test e con messaggi scritti a mano.
- Resta: tappa 4 (verificatore e registro), poi 5.

**Tappa 2 completata** (2026-12-09): `python -m pytest -q` -> 12 passed (tappa 1: 4/4, tappa 2: 5/5, più 3 test della tappa 5 che passano per caso), 10 failed (tappe 3 e 4 non scritte; tappa 5: 3 test).
- Fatto: `vuln/correlazione.py` (`correla`, `parse_estensioni`) e `vuln/report.py` (`genera_report`, `genera_bozza`, `main`). `python -m vuln.report` scrive `output/report.md` e `output/bozze/CVE-FITTIZIA-0{1,2,3}.md`. Ho controllato il report a mano: i 18 esiti coincidono con `tests/attesi.json`.
- Scelte:
  - Se la versione è nota e fuori intervallo, l'esito è `non colpito` anche quando manca il sistema: la regola non ha bisogno del sistema.
  - Se manca la versione ma la piattaforma esclude il server con certezza, l'esito è `non colpito`.
  - Il controllo sulla piattaforma vale anche per i bollettini su estensioni.
  - La gravità si legge dai bollettini. `genera_report(esiti)` senza il secondo argomento li ricarica da `data/bollettini`.
- Da notare: `output/` è un prodotto generato e non è in `.gitignore` (non l'ho aggiunto: è fuori da vuln/). I 3 test della tappa 5 passati non dimostrano nulla, perché le regole della tappa 5 non sono ancora scritte.
- Resta: tappa 3 (server MCP), poi 4 e 5.

**Tappa 1 completata** (2026-12-09): `python -m pytest -q` -> 4 passed (tappa 1), 18 failed (tappe 2-5, moduli non ancora scritti).
- Fatto: `vuln/__init__.py`, `vuln/versioni.py`, `vuln/dati.py`.
- Scelte: le versioni si confrontano come tuple di int con padding a zeri ((16,) == (16,0)); uno spec malformato solleva `ValueError` invece di dare un esito silenzioso; versione mancante -> `in_intervallo` False, sarà la correlazione a renderla "da verificare".
- Già pensando alla tappa 5: le chiavi dei bollettini sono normalizzate in modo generico, quindi `Versioni colpite (aggiornamento)` diventa `versioni_colpite_(aggiornamento)` e `Non analizzate` diventa `non_analizzate`; l'inventario conserva tutte le colonne (anche `prodotto`, `note`, parametri).
- Resta: tappa 2 (correlazione e report), poi 3, 4, 5.
