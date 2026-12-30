"""Database SQLite locale: listino, formati e ricette."""
import json, sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name("spesa.db")
NEGOZI = {"Famila": {"indirizzo": "Via Re David", "distanza_m": 350},
          "Conad": {"indirizzo": "Via Amendola", "distanza_m": 600},
          "MD": {"indirizzo": "Via Guglielmo Oberdan", "distanza_m": 1200}}
INFO = {  # ingrediente: (emoji, unità). Prezzi online con cache locale degli ultimi reali.
 "pasta":("🍝","g"),"olio":("🫒","ml"),"pomodoro":("🍅","g"),"latte":("🥛","ml"),"uova":("🥚","pz"),
 "pane":("🍞","g"),"farina":("🌾","g"),"zucchero":("🍬","g"),"burro":("🧈","g"),"patate":("🥔","g"),
 "cipolla":("🧅","g"),"tonno":("🐟","g"),"riso":("🍚","g"),"parmigiano":("🧀","g")}

def _r(cat, tempo, veg, vegana, allergeni, dosi, passi):
    return dict(categoria=cat, tempo=tempo, vegetariana=veg, vegana=vegana, allergeni=allergeni,
                dosi=dosi, passi=[{"testo": t, "sec": s} for t, s in passi])

# dosi per 1 porzione
RICETTE = {
 "Pasta al pomodoro": _r("Primo",20,True,True,["glutine"],{"pasta":90,"pomodoro":120,"olio":10},[
   ("Porta a ebollizione l'acqua salata.",480),("Scalda olio e pomodoro in padella.",480),("Cuoci la pasta.",600),("Scola e manteca nel sugo.",60)]),
 "Pasta al tonno": _r("Primo",20,False,False,["glutine","pesce"],{"pasta":90,"tonno":60,"pomodoro":100,"olio":8},[
   ("Porta a ebollizione l'acqua salata.",480),("Cuoci pomodoro e olio, poi unisci il tonno.",420),("Cuoci la pasta.",600),("Scola e condisci.",0)]),
 "Risotto al parmigiano": _r("Primo",30,True,False,["lattosio"],{"riso":80,"burro":15,"parmigiano":25,"cipolla":40},[
   ("Trita la cipolla e falla appassire in metà burro.",300),("Tosta il riso.",120),("Cuoci aggiungendo acqua calda salata poco alla volta.",1020),("Manteca con burro e parmigiano e lascia riposare.",120)]),
 "Frittata di patate": _r("Secondo",30,True,False,["uova"],{"uova":2,"patate":150,"cipolla":40,"olio":10},[
   ("Taglia sottili patate e cipolla.",0),("Cuocile con l'olio in padella coperta.",900),("Unisci le uova sbattute e cuoci il primo lato.",360),("Gira e completa la cottura.",240)]),
 "Pane e frittata": _r("Secondo",15,True,False,["glutine","uova"],{"uova":2,"pane":100,"olio":8},[
   ("Sbatti le uova con un pizzico di sale.",0),("Scalda l'olio e cuoci il primo lato.",240),("Gira e cuoci ancora.",120),("Farcisci il pane.",0)]),
 "Riso e tonno": _r("Secondo",20,False,False,["pesce"],{"riso":80,"tonno":80,"olio":8},[
   ("Porta a ebollizione l'acqua salata.",480),("Cuoci il riso.",720),("Scola e condisci con tonno e olio.",0)]),
 "Riso, patate e cipolla": _r("Primo",30,True,True,[],{"riso":80,"patate":120,"cipolla":40,"olio":10},[
   ("Fai appassire la cipolla nell'olio.",300),("Aggiungi le patate a cubetti e acqua salata.",420),("Unisci il riso e cuoci.",900)]),
 "Pancake": _r("Dolce",25,True,False,["glutine","uova","lattosio"],{"farina":50,"uova":.5,"latte":80,"zucchero":10,"burro":8},[
   ("Mescola tutti gli ingredienti con il burro fuso.",0),("Fai riposare la pastella.",600),("Cuoci il primo lato di ogni pancake.",90),("Gira e cuoci.",60)])}

def carica() -> dict[str, dict]:
    """Ricette dal database SQLite locale (riscrive solo se cambiano)."""
    try:
        with closing(sqlite3.connect(DB)) as c, c:  # commit e chiusura
            c.execute("CREATE TABLE IF NOT EXISTS ricette(nome TEXT PRIMARY KEY, dati TEXT)")
            attuali = dict(c.execute("SELECT nome, dati FROM ricette").fetchall())
            attesi = {n: json.dumps(r) for n, r in RICETTE.items()}
            if attuali != attesi:
                c.execute("DELETE FROM ricette")
                c.executemany("INSERT INTO ricette VALUES(?,?)", attesi.items())
                attuali = attesi
            return {n: json.loads(d) for n, d in attuali.items()}
    except (sqlite3.Error, json.JSONDecodeError):
        return RICETTE  # es. disco in sola lettura
def salva_prezzi(ing: str, var: str, offerte: dict[str, dict]) -> None:
    """Salva in SQLite gli ultimi prezzi reali trovati online."""
    if not offerte: return
    try:
        with closing(sqlite3.connect(DB)) as c, c:
            c.execute("CREATE TABLE IF NOT EXISTS prezzi_cache(ing TEXT, var TEXT, dati TEXT, data TEXT, PRIMARY KEY(ing, var))")
            c.execute("INSERT OR REPLACE INTO prezzi_cache VALUES(?,?,?,?)",
                      (ing, var, json.dumps(offerte), date.today().strftime("%d/%m/%Y")))
    except sqlite3.Error:
        pass

def leggi_prezzi(ing: str, var: str) -> dict[str, dict]:
    """Recupera gli ultimi prezzi reali salvati localmente, con la data."""
    try:
        with closing(sqlite3.connect(DB)) as c:
            riga = c.execute("SELECT dati, data FROM prezzi_cache WHERE ing=? AND var=?", (ing, var)).fetchone()
        if not riga: return {}
        return {n: {**o, "data_cache": riga[1]} for n, o in json.loads(riga[0]).items()}
    except (sqlite3.Error, json.JSONDecodeError, TypeError, AttributeError):
        return {}

# tipologie disponibili; la prima è quella del listino locale
VARIANTI = {
 "pasta":["spaghetti","penne rigate","fusilli","rigatoni","integrale","fresca all'uovo","senza glutine"],
 "farina":["00","0","integrale","semola","manitoba","di riso"],
 "riso":["arborio","carnaroli","parboiled","basmati","integrale"],
 "latte":["intero","parzialmente scremato","senza lattosio","di riso"],
 "pane":["comune","integrale","in cassetta","senza glutine"],
 "olio":["extravergine","di oliva","di semi di girasole"],
 "pomodoro":["passata","pelati","polpa","pomodorini"],
 "uova":["da allevamento a terra","biologiche"],
 "zucchero":["bianco","di canna"],
 "burro":["classico","senza lattosio","vegetale"],
 "patate":["pasta gialla","novelle","rosse"],
 "cipolla":["dorata","rossa di Tropea","bianca"],
 "tonno":["all'olio di oliva","al naturale"],
 "parmigiano":["Parmigiano Reggiano","Grana Padano"]}
ALLERGENE = {"pasta":"glutine","pane":"glutine","farina":"glutine","latte":"lattosio","burro":"lattosio",
             "parmigiano":"lattosio","uova":"uova","tonno":"pesce"}
SICURE = {("pasta","senza glutine"),("pane","senza glutine"),("farina","di riso"),
          ("latte","senza lattosio"),("latte","di riso"),("burro","senza lattosio"),("burro","vegetale")}

EXTRA_ALLERGENE = {("pasta", "fresca all'uovo"): "uova"}
NON_VEGANI = {"uova", "lattosio", "pesce"}

def allergeni(dosi: dict, scelte: dict[str, str]) -> set[str]:
    out = {ALLERGENE[i] for i in dosi if i in ALLERGENE and (i, scelte.get(i)) not in SICURE}
    out.update(a for i in dosi if (a := EXTRA_ALLERGENE.get((i, scelte.get(i)))))
    return out


def pulisci_sessioni_scadute(giorni: int = 30) -> int:
    """Rimuove i dati di sessione inattivi da più di `giorni` giorni (RNF-9)."""
    try:
        with closing(sqlite3.connect(DB)) as c, c:
            c.execute(
                "CREATE TABLE IF NOT EXISTS sessioni (sid TEXT PRIMARY KEY, dati TEXT, ultimo_accesso TEXT)"
            )
            cur = c.execute(
                "DELETE FROM sessioni WHERE julianday('now') - julianday(ultimo_accesso) > ?",
                (giorni,),
            )
            return cur.rowcount
    except sqlite3.Error:
        return 0


_COORD_CACHE: dict[str, tuple[float, float]] = {}

def _coord_nominatim(query: str) -> tuple[float, float] | None:
    if query in _COORD_CACHE:
        return _COORD_CACHE[query]
    try:
        import requests
        hdr = {"User-Agent": "PolibaGroceryAssistant/1.0 (+https://github.com/fmurgolo/PolibaGroceryfinal)"}
        res = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1},
            headers=hdr,
            timeout=3,
        )
        res.raise_for_status()
        dati = res.json()
        if not dati:
            return None
        coord = (float(dati[0]["lat"]), float(dati[0]["lon"]))
        _COORD_CACHE[query] = coord
        return coord
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None


def distanza_negozio_m(nome: str, cap: str = "70125") -> int | None:
    """Ritorna la distanza in metri dal CAP (UC5), con fallback su NEGOZI."""
    base = NEGOZI.get(nome)
    if not base:
        return None
    import math
    c1 = _coord_nominatim(f"{cap}, Bari, Italy")
    if not c1:
        return base["distanza_m"]
    c2 = _coord_nominatim(f"{base['indirizzo']}, Bari, Italy")
    if c2:
        lat1, lon1 = c1
        lat2, lon2 = c2
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lon2 - lon1)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(d_lon / 2) ** 2
        )
        return int(round(2 * 6371000 * math.asin(math.sqrt(min(1.0, a)))))
    return base["distanza_m"]