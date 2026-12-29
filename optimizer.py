"""Scelta dei supermercati e classifica ricette."""
import itertools, math

def costo(offerta: dict, quantita: float) -> float:
    return offerta["prezzo"] * max(1, math.ceil(quantita / offerta["formato"] - 1e-9))

def combina(costi: dict[str, dict[str, float]], n_max: int) -> tuple[dict[str, str], float, bool] | None:
    """costi = {ingrediente: {negozio: euro}}. Ritorna (assegnazione, totale, entro_limite)."""
    if not costi or not all(costi.values()): return None
    libero = {i: min(c, key=c.get) for i, c in costi.items()}
    tot = lambda a: sum(costi[i][s] for i, s in a.items())
    if len(set(libero.values())) <= n_max: return libero, tot(libero), True
    negozi = sorted({s for c in costi.values() for s in c})
    valide = []
    for gruppo in itertools.combinations(negozi, n_max):
        if all(any(s in c for s in gruppo) for c in costi.values()):
            a = {i: min((s for s in gruppo if s in c), key=c.get) for i, c in costi.items()}
            valide.append((tot(a), a))
    if valide:
        t, a = min(valide, key=lambda x: x[0]); return a, t, True
    return libero, tot(libero), False
def podio_soluzioni(costi: dict[str, dict[str, float]]) -> dict[str, tuple[dict[str, str], float, bool] | None]:
    """Restituisce 3 soluzioni base (Comoda, Economica, Bilanciata) per il podio."""
    return {
        "Comoda": combina(costi, 1),
        "Economica": combina(costi, 3),
        "Bilanciata": combina(costi, 2),
    }