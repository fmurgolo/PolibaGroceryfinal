"""Scelta dei negozi dove fare la spesa."""
import itertools, math

# quanto "costa" un chilometro a piedi, in euro, secondo la priorità scelta dall'utente
PRIORITA = {"Spendere meno": 0, "Compromesso": 1, "Camminare meno": 10}

def costo(offerta: dict, quantita: float) -> float:
    """Prezzo delle confezioni intere che servono per coprire la quantità."""
    return offerta["prezzo"] * max(1, math.ceil(quantita / offerta["formato"] - 1e-9))

def negozi_utili(costi: dict[str, dict[str, float]], km: dict[str, float]) -> list[str]:
    """Scarta i negozi battuti da un altro su tutti i prodotti e sulla distanza."""
    negozi = sorted({n for prezzi in costi.values() for n in prezzi})
    def batte(a: str, b: str) -> bool:
        return km.get(a, 0) <= km.get(b, 0) and all(
            a in prezzi and prezzi[a] <= prezzi[b] for prezzi in costi.values() if b in prezzi)
    return [b for b in negozi
            if not any(batte(a, b) and (a < b or not batte(b, a)) for a in negozi if a != b)]

def combina(costi: dict[str, dict[str, float]], n_max: int, km: dict[str, float] | None = None,
            euro_km: float = 0) -> tuple[dict[str, str], float, bool] | None:
    """Prova tutti i gruppi di negozi e tiene quello con il punteggio più basso.

    costi = {ingrediente: {negozio: euro}}, km = {negozio: distanza}.
    Punteggio = euro della spesa + euro_km * chilometri dei negozi visitati.
    Ritorna (dove comprare ogni ingrediente, euro, limite di negozi rispettato)."""
    if not costi or not all(costi.values()): return None
    km = km or {}
    migliore = None
    negozi = negozi_utili(costi, km)
    for quanti in range(1, n_max + 1):
        for gruppo in itertools.combinations(negozi, quanti):
            # 1. ogni ingrediente si compra nel negozio del gruppo dove costa meno
            scelta = {}
            for ing, prezzi in costi.items():
                disponibili = [n for n in gruppo if n in prezzi]
                if not disponibili: break          # il gruppo non vende questo ingrediente
                scelta[ing] = min(disponibili, key=prezzi.get)
            else:
                # 2. punteggio del gruppo: soldi più strada
                euro = sum(costi[ing][n] for ing, n in scelta.items())
                strada = sum(km.get(n, 0) for n in set(scelta.values()))
                punteggio = euro + euro_km * strada
                # 3. si tiene il migliore
                if migliore is None or punteggio < migliore[0] - 1e-9:
                    migliore = (punteggio, scelta, euro)
    if migliore: return migliore[1], migliore[2], True
    # nessun gruppo vende tutto: si prende il negozio più economico per ogni prodotto
    libero = {ing: min(prezzi, key=prezzi.get) for ing, prezzi in costi.items()}
    return libero, sum(costi[ing][n] for ing, n in libero.items()), False

def soluzioni(costi: dict[str, dict[str, float]], n_max: int, km: dict[str, float]) -> dict[str, tuple | None]:
    """Le tre proposte mostrate all'utente."""
    return {
        "Comoda": combina(costi, 1, km, PRIORITA["Camminare meno"]),
        "Bilanciata": combina(costi, min(2, n_max), km, PRIORITA["Compromesso"]),
        "Economica": combina(costi, n_max, km, PRIORITA["Spendere meno"]),
    }
