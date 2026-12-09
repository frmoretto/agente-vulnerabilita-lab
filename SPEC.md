# Specifica

## Scopo
Ogni mattina il sistema legge l'inventario dei server PostgreSQL e i bollettini di sicurezza, stabilisce quali server sono colpiti e prepara un report per chi decide. Non apre ticket e non modifica sistemi: prepara bozze.

## Dati in ingresso
- `data/inventario.csv` - colonne: server, versione, ambiente, sistema, rete, estensioni.
  - campo vuoto = dato non registrato (sconosciuto)
  - estensioni: "nessuna" oppure elenco `nome versione` separato da `;`
- `data/bollettini/*.md` - un file per bollettino, con righe `Campo: valore`:
  Id, Gravità, Prodotto (`PostgreSQL` oppure `estensione <nome>`), Versioni colpite (intervalli `A-B` o `<X`, separati da virgola), Corretta in, Piattaforma (`tutte` oppure un sistema, es. `Windows`), Condizioni. Il resto del file è testo libero.

## Esito
Per ogni coppia (server, bollettino) uno stato tra `colpito`, `non colpito`, `da verificare`, con motivo e fonte.

Regole:
1. Prodotto PostgreSQL: colpito se la versione cade in uno degli intervalli (estremi inclusi) e la piattaforma è `tutte` o compare nel campo sistema del server.
2. Prodotto estensione: colpito se il server ha quell'estensione in una versione colpita; "nessuna" = non colpito.
3. Se manca un dato che serve alla regola (versione, sistema per bollettini con piattaforma specifica, estensioni per bollettini su estensioni): `da verificare`.
4. Le versioni si confrontano come numeri (16.10 > 16.9), mai come testo.

## Tappe
### Tappa 1 - modello dati e versioni (`tests/test_tappa1.py`)
`vuln/versioni.py`: `parse_versione(s) -> tuple[int, ...] | None`, `in_intervallo(v, spec) -> bool` (spec come nel bollettino).
`vuln/dati.py`: `carica_inventario(path) -> list[dict]`, `carica_bollettini(dir) -> list[dict]` (chiavi minuscole senza accenti: id, gravita, prodotto, versioni_colpite, corretta_in, piattaforma, condizioni, testo).

### Tappa 2 - correlazione e report (`tests/test_tappa2.py`)
`vuln/correlazione.py`: `correla(inventario, bollettini) -> list[dict]` con chiavi server, bollettino, stato, motivo, fonte.
`vuln/report.py`: `genera_report(esiti) -> str` in Markdown: una sezione per bollettino (gravità decrescente), tabella Server | Stato | Motivo | Fonte, in fondo l'elenco dei "da verificare". `python -m vuln.report` scrive `output/report.md` e una bozza di ticket per bollettino colpito in `output/bozze/`.

### Tappa 3 - server MCP in sola lettura (`tests/test_tappa3.py`)
`vuln/mcp_server.py`: server MCP su stdio (JSON-RPC 2.0, solo libreria standard) con i metodi `initialize`, `tools/list`, `tools/call` e tre strumenti in sola lettura: `elenca_server`, `leggi_bollettino(id)`, `esiti_per_server(server)`. Nessuno strumento che scrive. Funzione `gestisci(richiesta: dict) -> dict` testabile senza processo.

### Tappa 4 - verificatore e registro (`tests/test_tappa4.py`)
`vuln/verificatore.py`: `verifica(esiti, attesi) -> dict` con `superata: bool` e `differenze: list`; `attesi` viene da `tests/attesi.json`, mai dall'agente. `registra(esito_verifica, path)` aggiunge una riga JSON a un registro a sola aggiunta (mai riscrivere righe esistenti) con data, versione del codice (hash dei file in vuln/) e risultato.
