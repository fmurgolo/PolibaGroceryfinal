"""Prezzi delle tipologie, presi da Google Shopping. Nessun prezzo viene inventato."""
import math
import re
import requests
import servizi as sv

MISURE = {
    "g": ("g", 1), "gr": ("g", 1), "kg": ("g", 1000),
    "ml": ("ml", 1), "cl": ("ml", 10), "l": ("ml", 1000), "lt": ("ml", 1000),
    "grammi": ("g", 1), "litro": ("ml", 1000), "litri": ("ml", 1000),
}
NON_ALIMENTARI = ("detersivo", "detergente", "shampoo", "sapone")
# come riconoscere nel titolo gli ingredienti che non si chiamano sempre per nome
NOMI_INGREDIENTE = {
    "pasta": r"\b(?:past[ae]\b|spaghett|penn[ae]\b|fusill|rigaton|tagliatell|linguin|farfall|maccheron"
             r"|lasagn|orecchiett|bucatin|fettuccin|pappardell|tortiglion)",
    "pomodoro": r"\b(?:pomodor|passata|pelati|polpa)",
    "parmigiano": r"\b(?:parmigian|grana)",
    "latte": r"\blatte\b",
    "patate": r"\bpatat[ae]\b",
}
# se precedono l'ingrediente, il prodotto è un altro ("biscotti al burro", "farina di riso")
ALTRI_PRODOTTI = re.compile(
    r"\b(?:biscott|frollin|marmellat|confettur|panna\b|yogurt|mozzarell|gallett|cracker|cioccolat|crema\b"
    r"|sugo\b|sughi\b|rag[uù]|merend|torta\b|grissin|gnocchi|pur[eè]|farina\b|latte di\b|past[ae] di\b)"
    r"|\bsenza\s+$"
)


def formato(titolo: str, unita: str) -> float | None:
    """Contenuto della confezione letto dal titolo, oppure None."""
    t = (titolo or "").lower()
    t = re.sub(r"\b([1-9]\d{0,2})\.(\d{3})(?=\s*(?:g|gr|grammi|ml)\b)", r"\1\2", t)  # 1.000 g = 1000 g
    t = t.replace(",", ".")
    if unita == "pz":
        m = re.search(r"\b(\d+)\s*(?:uova|pz|pezzi)\b|\bx\s?(\d+)\b", t)
        if not m:
            return None
        val = int(m[1] or m[2])
        return val if val > 0 else None
    m = re.search(
        r"(?:\b(\d+)\s*x\s*)?(\d+(?:\.\d+)?)\s*(kg|grammi|gr|g|ml|cl|litro|litri|lt|l)(?:\s*x\s*(\d+)\b)?(?=\b|$)",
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
    nome = NOMI_INGREDIENTE.get(ing) or (rf"\b{re.escape(ing)}\b" if len(ing) <= 4 else rf"\b{re.escape(ing[:-1])}")
    m = re.search(nome, t)
    if not m or ALTRI_PRODOTTI.search(t[:m.start()]):
        return False
    if ing == "burro" and re.search(r"\b(?:arachidi|cacao)\b", t):
        return False
    if var == "biologiche":
        return bool(re.search(r"\bbio(?:logic\w*)?\b", t))
    generici = ("comune", "classico", "bianco", "pasta gialla", "dorata")
    parole = (
        []
        if var in generici
        else [p for p in re.findall(r"\w+", var.lower()) if p not in ("di", "da", "a", "all", "d", "in")]
    )
    return all(
        re.search(rf"\b{re.escape(p)}\b" if len(p) <= 4 else rf"\b{re.escape(p[:-1])}", t)
        for p in parole
    )


def prova_offerte(ing: str, var: str, chiave: str, unita: str) -> dict[str, dict] | None:
    """Come offerte(), ma restituisce None se il servizio non risponde."""
    try:
        return offerte(ing, var, chiave, unita)
    except (requests.RequestException, ValueError, KeyError):
        return None


def offerte(ing: str, var: str, chiave: str, unita: str) -> dict[str, dict]:
    """{supermercato: offerta più conveniente per unità di misura}."""
    migliori: dict[str, dict] = {}
    for o in sv.query_google_shopping(f"{ing} {var}", chiave):
        if not isinstance(o, dict):
            continue
        prezzo = o.get("prezzo")
        venditore = sv.solo_testo(o.get("venditore"), 60)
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