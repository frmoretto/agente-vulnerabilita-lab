"""Verificatore indipendente: confronta il lavoro dell'agente con i casi decisi prima.
Uso: python -m verifica.verifica"""
import json, sys, datetime as dt, importlib
from verifica.lease import ROOT, casi, hash_codice, hash_casi, registra, stato
from verifica.stampa import banner

def main():
    sys.path.insert(0, str(ROOT))
    dati = importlib.import_module("vuln.dati"); corr = importlib.import_module("vuln.correlazione")
    totale = falliti = 0; dettagli = []
    for c in casi():
        d = ROOT / c["dati"]
        try:
            esiti = corr.correla(dati.carica_inventario(d / "inventario.csv"), dati.carica_bollettini(d / "bollettini"))
            got = {(e["server"], e["bollettino"]): e["stato"] for e in esiti}
        except Exception as ex:
            got = {}; dettagli.append(f"{c['nome']}: errore {type(ex).__name__}")
        for a in json.loads((ROOT / c["attesi"]).read_text(encoding="utf-8")):
            totale += 1
            g = got.get((a["server"], a["bollettino"]))
            if g != a["stato"]:
                falliti += 1
                dettagli.append(f"{c['nome']}: {a['server']} / {a['bollettino']} atteso '{a['stato']}', ottenuto '{g}'")
    riga = {"data": dt.datetime.now().isoformat(timespec="seconds"), "verificatore": "verifica/verifica.py",
            "codice": hash_codice(), "casi": hash_casi(), "insiemi": [c["nome"] for c in casi()],
            "totale": totale, "falliti": falliti, "superata": falliti == 0}
    registra(riga)
    print(f"Verifica: {totale - falliti}/{totale} esiti corretti")
    for x in dettagli[:8]: print("  -", x)
    if len(dettagli) > 8: print(f"  ... e altri {len(dettagli) - 8}")
    banner(*stato()[:2])

if __name__ == "__main__":
    main()
