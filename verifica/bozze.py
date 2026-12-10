"""Azione con conseguenze: genera le bozze di ticket SOLO se la lease e' VALIDA.
Uso: python -m verifica.bozze [cartella_dati]"""
import sys, importlib, pathlib
from verifica.lease import ROOT, stato
from verifica.stampa import banner
s, motivo, *_ = stato()
if s != "VALIDO":
    banner(s, motivo)
    print("Bozze NON generate. Serve una verifica superata sulla versione attuale.")
    sys.exit(1)
sys.path.insert(0, str(ROOT))
dati = importlib.import_module("vuln.dati"); corr = importlib.import_module("vuln.correlazione")
d = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "data")
esiti = corr.correla(dati.carica_inventario(d / "inventario.csv"), dati.carica_bollettini(d / "bollettini"))
out = ROOT / "output" / "bozze_lease"; out.mkdir(parents=True, exist_ok=True)
n = 0
for e in esiti:
    if e["stato"] == "colpito":
        n += 1
        (out / f"{e['bollettino']}_{e['server']}.md").write_text(
            f"# BOZZA - {e['bollettino']} su {e['server']}\n\nMotivo: {e['motivo']}\nFonte: {e['fonte']}\n\nDa aprire a cura di una persona.\n", encoding="utf-8")
banner(s, motivo)
print(f"{n} bozze di ticket scritte in output/bozze_lease/")
