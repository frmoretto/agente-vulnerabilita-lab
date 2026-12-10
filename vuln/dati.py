"""Caricamento di inventario (CSV) e bollettini (Markdown con righe `Campo: valore`)."""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

_RIGA_CAMPO = re.compile(r"^([^:\n]+?):\s*(.*)$")


def _chiave(nome: str) -> str:
    """'Gravità' -> 'gravita', 'Versioni colpite' -> 'versioni_colpite'."""
    senza_accenti = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", "_", senza_accenti.strip().lower())


def carica_inventario(path) -> list[dict]:
    """Una riga per server; campo vuoto = dato non registrato (stringa vuota)."""
    with open(path, encoding="utf-8", newline="") as f:
        return [
            {k.strip(): (v or "").strip() for k, v in riga.items() if k is not None}
            for riga in csv.DictReader(f)
        ]


def carica_bollettino(path) -> dict:
    """Campi d'intestazione + `testo` (il resto, testo libero non attendibile).

    Un campo che compare più volte NON viene tenuto (mai scegliere uno dei valori):
    finisce in `campi_duplicati` = {nome originale: [valori]}.
    """
    righe = Path(path).read_text(encoding="utf-8").splitlines()
    valori: dict[str, list[str]] = {}
    nomi: dict[str, str] = {}
    i = 0
    while i < len(righe):
        m = _RIGA_CAMPO.match(righe[i])
        if not m:
            break
        k = _chiave(m.group(1))
        nomi.setdefault(k, m.group(1).strip())
        valori.setdefault(k, []).append(m.group(2).strip())
        i += 1
    bollettino: dict = {k: v[0] for k, v in valori.items() if len(v) == 1}
    duplicati = {nomi[k]: v for k, v in valori.items() if len(v) > 1}
    if duplicati:
        bollettino["campi_duplicati"] = duplicati
    if not bollettino.get("id"):
        # Id mancante o duplicato: si identifica col nome del file, e lo si dichiara
        bollettino["id"] = Path(path).stem
        bollettino["id_da_nome_file"] = True
    bollettino["testo"] = "\n".join(righe[i:]).strip()
    return bollettino


def carica_bollettini(dir) -> list[dict]:
    return [carica_bollettino(p) for p in sorted(Path(dir).glob("*.md"))]
