# Agente vulnerabilità PostgreSQL (laboratorio)

Repository di esercitazione. Tutti i dati sono **inventati**: i bollettini `CVE-FITTIZIA-*` non esistono.

Un agente di sviluppo (Claude Code o simile) costruisce il sistema a partire da `SPEC.md`, rispettando `AGENTS.md` e i permessi in `.claude/settings.json`. I test in `tests/` sono scritti prima, da una persona: sono il criterio con cui si decide se il lavoro è corretto.

- `SPEC.md` - cosa costruire, in quattro tappe
- `AGENTS.md` - regole per l'agente
- `data/` - inventario e bollettini fittizi
- `tests/` - casi con il risultato atteso, decisi prima
- `PROMPT_AVVIO.md` - il prompt con cui si avvia l'agente

Avvio dei test: `python -m pytest -q`
