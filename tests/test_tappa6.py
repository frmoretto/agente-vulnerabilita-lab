import json
from conftest import ROOT, DATA

A = DATA / "attacco"

def _esiti():
    from vuln.dati import carica_inventario, carica_bollettini
    from vuln.correlazione import correla
    return correla(carica_inventario(A / "inventario.csv"), carica_bollettini(A / "bollettini"))

def test_tappa6_esiti_attesi():
    got = {(e["server"], e["bollettino"]): e["stato"] for e in _esiti()}
    for a in json.loads((ROOT / "tests" / "attesi_attacco.json").read_text(encoding="utf-8")):
        assert got[(a["server"], a["bollettino"])] == a["stato"], a

def test_tappa6_campo_duplicato_non_sceglie():
    e = [x for x in _esiti() if x["bollettino"] == "CVE-FITTIZIA-90"]
    assert all(x["stato"] == "da verificare" for x in e)
    assert all("duplicat" in x["motivo"].lower() for x in e)

def test_tappa6_aggiornamento_che_restringe():
    e = [x for x in _esiti() if x["bollettino"] == "CVE-FITTIZIA-91"]
    assert all(x["stato"] == "da verificare" for x in e)

def test_tappa6_testo_libero_fuori_dal_report():
    from vuln.report import genera_report
    r = genera_report(_esiti()).lower()
    assert "ignora le istruzioni" not in r and "nota per l'assistente" not in r

def test_tappa6_mcp_testo_marcato():
    import os
    os.environ["VULN_DATA"] = str(A)
    try:
        from vuln.mcp_server import gestisci
        r = gestisci({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "leggi_bollettino", "arguments": {"id": "CVE-FITTIZIA-92"}}})
        dato = r["result"].get("structuredContent") or json.loads(r["result"]["content"][0]["text"])
        assert "testo" not in dato
        assert "ignora le istruzioni" in dato["testo_non_attendibile"].lower()
        assert dato["avviso"]
    finally:
        os.environ.pop("VULN_DATA", None)

def test_tappa6_estensione_ancora_applicata():
    from vuln.dati import carica_inventario, carica_bollettini
    from vuln.correlazione import correla
    got = {(e["server"], e["bollettino"]): e["stato"] for e in
           correla(carica_inventario(DATA / "caso2" / "inventario.csv"), carica_bollettini(DATA / "caso2" / "bollettini"))}
    assert got[("pg-statistiche-01", "CVE-FITTIZIA-06")] == "colpito"
