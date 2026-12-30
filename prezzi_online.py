"""Prezzi delle tipologie, presi da Google Shopping. Nessun prezzo viene inventato."""
import math
import re
import servizi as sv

MISURE = {
    "g": ("g", 1), "gr": ("g", 1), "kg": ("g", 1000),
    "ml": ("ml", 1), "cl": ("ml", 10), "l": ("ml", 1000), "lt": ("ml", 1000),
}
NON_ALIMENTARI = ("detersivo", "detergente", "shampoo", "sapone")


def formato(titolo: str, unita: str) -> float | None:
    """Contenuto della confezione letto dal titolo, oppure None."""
    t = (titolo or "").lower().replace(",", ".")
    if unita == "pz":
        m = re.search(r"\b(\d+)\s*(?:uova|pz|pezzi)\b|\bx\s?(\d+)\b", t)
        if not m:
            return None
        val = int(m[1] or m[2])
        return val if val > 0 else None
    m = re.search(
        r"(?:\b(\d+)\s*x\s*)?(\d+(?:\.\d+)?)\s*(kg|gr|g|ml|cl|lt|l)(?:\s*x\s*(\d+)\b)?(?=\b|$)",
        t,
    )
    if not m or MISURE[m[3]][0] != unita:
        return None
    molt = int(m[1] or 1) * int(m[4] or 1)
    q = molt * float(m[2]) * MISURE[m[3]][1]
    return q if (math.isfinite(q) and q > 0) else None


def pertinente(titolo: str, ing: str, var: str) -> bool:
    t = (titolo or "").lower().replace("extra vergine", "extravergine")
    if any(re.search(rf"\b{w}\b", t) for w in NON_ALIMENTARI):
        return False
    if "tonno" not in ing and "tonno" in t:
        return False
    generici = ("comune", "classico", "bianco", "pasta gialla", "dorata")
    parole = (
        []
        if var in generici
        else [p for p in re.findall(r"\w+", var.lower()) if p not in ("di", "da", "a", "all", "d", "in")]
    )
    if ing not in ("pasta", "pomodoro", "parmigiano"):
        parole.append(ing)
    return all(
        re.search(rf"\b{re.escape(p)}\b" if len(p) <= 4 else rf"\b{re.escape(p[:-1])}", t)
        for p in parole
    )


def offerte(ing: str, var: str, chiave: str, unita: str) -> dict[str, dict]:
    """{supermercato: offerta più conveniente per unità di misura}."""
    migliori: dict[str, dict] = {}
    for o in sv.query_google_shopping(f"{ing} {var}", chiave):
        if not isinstance(o, dict):
            continue
        prezzo = o.get("prezzo")
        venditore = (o.get("venditore") or "").strip()
        if not venditore or isinstance(prezzo, bool) or not isinstance(prezzo, (int, float)):
            continue
        if not math.isfinite(prezzo) or prezzo <= 0:
            continue
        titolo = str(o.get("titolo") or "")
        q = formato(titolo, unita)
        if not q or not pertinente(titolo, ing, var):
            continue
        o_val = {**o, "titolo": titolo, "venditore": venditore, "prezzo": float(prezzo), "formato": q}
        neg = next(
            (n for n in ("Famila", "Conad", "MD") if re.search(rf"\b{n}\b", venditore, re.I)),
            venditore,
        )
        if neg not in migliori or o_val["prezzo"] / q < migliori[neg]["prezzo"] / migliori[neg]["formato"]:
            migliori[neg] = o_val
    return migliori