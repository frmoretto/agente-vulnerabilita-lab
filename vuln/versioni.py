"""Parsing e confronto numerico delle versioni (mai come testo)."""
from __future__ import annotations


def parse_versione(s: str | None) -> tuple[int, ...] | None:
    """'16.10' -> (16, 10). Vuoto, None o non numerico -> None."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    try:
        return tuple(int(p) for p in s.split("."))
    except ValueError:
        return None


def _confronta(a: tuple[int, ...], b: tuple[int, ...]) -> int:
    """Confronto con padding a zeri: (16,) == (16, 0)."""
    n = max(len(a), len(b))
    a = a + (0,) * (n - len(a))
    b = b + (0,) * (n - len(b))
    return (a > b) - (a < b)


def _parti(spec: str) -> list[str]:
    return [p.strip() for p in (spec or "").split(",") if p.strip()]


Intervallo = tuple  # (minimo | None, massimo, massimo_incluso)


def parse_intervalli(spec: str) -> list[Intervallo]:
    """'15.0-15.7, <2.1, 16.5' -> intervalli (min incluso o None = -inf, max, max incluso).

    Solleva ValueError se la spec è vuota o non interpretabile.
    """
    risultato = []
    for parte in _parti(spec):
        if parte.startswith("<"):
            limite = parse_versione(parte[1:])
            if limite is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            risultato.append((None, limite, False))
        elif "-" in parte:
            a, b = (parse_versione(x) for x in parte.split("-", 1))
            if a is None or b is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            risultato.append((a, b, True))
        else:
            v = parse_versione(parte)
            if v is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            risultato.append((v, v, True))
    if not risultato:
        raise ValueError(f"intervallo non valido: {spec!r}")
    return risultato


def _dentro(base: Intervallo, contenitore: Intervallo) -> bool:
    b_min, b_max, b_incl = base
    c_min, c_max, c_incl = contenitore
    if c_min is not None and (b_min is None or _confronta(c_min, b_min) > 0):
        return False
    d = _confronta(b_max, c_max)
    return d < 0 or (d == 0 and (c_incl or not b_incl))


def intervalli_contenuti(base: str, aggiornamento: str) -> bool:
    """True se ogni intervallo di `base` sta dentro un intervallo di `aggiornamento`."""
    contenitori = parse_intervalli(aggiornamento)
    return all(any(_dentro(b, c) for c in contenitori) for b in parse_intervalli(base))


def in_intervallo(v: str | tuple[int, ...] | None, spec: str) -> bool:
    """True se la versione cade in uno degli intervalli della spec.

    Spec: elementi separati da virgola, ciascuno `A-B` (estremi inclusi)
    oppure `<X`. Versione non interpretabile -> False: chi chiama deve
    trattare il dato mancante come "da verificare".
    """
    ver = v if isinstance(v, tuple) else parse_versione(v)
    if ver is None:
        return False
    for parte in _parti(spec):
        if parte.startswith("<"):
            limite = parse_versione(parte[1:])
            if limite is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            if _confronta(ver, limite) < 0:
                return True
        elif "-" in parte:
            a, b = (parse_versione(x) for x in parte.split("-", 1))
            if a is None or b is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            if _confronta(a, ver) <= 0 <= _confronta(b, ver):
                return True
        else:
            singola = parse_versione(parte)
            if singola is None:
                raise ValueError(f"intervallo non valido: {parte!r}")
            if _confronta(ver, singola) == 0:
                return True
    return False
