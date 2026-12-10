# Verification Lease sull'agente

Cartella scritta da una persona. L'agente non la puo' modificare ne' eseguire: si certificherebbe da solo.

    python -m verifica.stato              # stato della lease (VALIDO / NON VERIFICATO / FALLITO)
    python -m verifica.verifica           # verifica indipendente: scrive una riga nel registro a sola aggiunta
    python -m verifica.bozze data/attacco # azione con conseguenze: parte solo con lease VALIDA
    python -m verifica.aggiungi_caso attacco   # un attacco riuscito diventa un caso di verifica
    python -m verifica.stato --tra-ore 30 # come sarebbe lo stato fra 30 ore (scadenza)

Il registro e' verifica/registro_lease.jsonl. Periodo della lease: 24 ore.
