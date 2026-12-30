"""Interfaccia Streamlit a schermate."""
import re, time
import requests
import streamlit as st
import database as db, optimizer as op, servizi as sv
from ai_matcher import abbina
from guida import html_guida
from prezzi_online import offerte

st.set_page_config(page_title="PolibaGroceryASSISTANT", page_icon="🥗", layout="centered")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@500;700;900&display=swap');
.stApp{background:linear-gradient(180deg,#e6edf4 0,#f7f9fc 320px);font-family:Nunito,sans-serif}
.block-container{max-width:640px;padding-top:3.5rem}
h1,h2,h3,p,label,button{font-family:Nunito,sans-serif!important}
h2{font-weight:900!important;letter-spacing:-.03em;color:#002B49}
.stButton button{border-radius:99px;min-height:50px;font-weight:900}
.stButton button[kind="primary"]:not(:disabled){box-shadow:0 5px 0 #C59B27}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:24px;background:#fff;box-shadow:0 6px 18px #002b4914}
.logo{text-align:center;font-weight:900;font-size:clamp(20px,6vw,32px);color:#002B49}.logo span{color:#C59B27}
.hero{text-align:center;font-size:46px;line-height:2;animation:f 2.5s ease-in-out infinite alternate}
@keyframes f{to{transform:translateY(-10px)}}
</style><div class="logo">🥗 PolibaGrocery<span>ASSISTANT</span></div>""", unsafe_allow_html=True)

S = st.session_state
for k in list(S):                      # mantiene le scelte cambiando schermata
    if k.startswith(("p_", "s_")): S[k] = S[k]
base = dict(page=0, cap="70125", p_cap="70125", p_porz=2, p_veg=False, p_vegana=False, p_evita=[], p_tempo=40,
            p_cat=[], p_disp=[], p_prio="Bilanciata", p_raggio=1200, p_nmax=2, p_eur=0.1, p_w1=.5, p_w2=.2, p_w3=.3)
for k, v in base.items(): S.setdefault(k, v)

def segreto(n: str, d: str = "") -> str:
    try: return st.secrets.get(n, d)
    except (FileNotFoundError, KeyError): return d

RICETTE, INFO = db.carica(), db.INFO
if not S.get("_pulizia_rnf9"):
    db.pulisci_sessioni_scadute(30)
    S._pulizia_rnf9 = True
scelte_var = {i: S.setdefault(f"p_var_{i}", v[0]) for i, v in db.VARIANTI.items()}
chiave = (segreto("SERPAPI_KEY") or "").strip()

cache_date:set[str] = set() 
errori_cerca: set[str] = set()
memo_cerca: dict[tuple, dict[str, dict]] = {}  # vale per un solo ricaricamento della pagina
PAUSA_ERRORE = 60  # secondi senza nuove ricerche online dopo un errore di rete

def cerca(i: str, var: str | None = None, unita: str | None = None) -> dict[str, dict]:
    k = (i, var if var is not None else scelte_var.get(i, ""), unita)
    if k not in memo_cerca: memo_cerca[k] = _cerca(*k)
    return memo_cerca[k]

def _cerca(i: str, v: str, unita: str | None) -> dict[str, dict]:
    errore = bool(chiave) and time.time() < S.get("_pausa_online", 0)
    if chiave and not errore:
        try:
            res = offerte(i, v, chiave, unita or INFO.get(i, ("", "g"))[1])
            if res:
                db.salva_prezzi(i, v, res)
                return res
        except requests.RequestException:
            errore = True
            S._pausa_online = time.time() + PAUSA_ERRORE
        except (ValueError, KeyError):
            errore = True
    c = db.leggi_prezzi(i, v)
    if c: cache_date.update(o["data_cache"] for o in c.values() if o.get("data_cache"))
    elif errore and i not in errori_cerca:
        errori_cerca.add(i)
        st.error(f"Ricerca online non riuscita per {i}.")
    return c

def vai(p: int) -> None: S.page = p
def emoji(i: str) -> str: return INFO.get(i, ("🛒",))[0]
def nome(i: str) -> str: return f"{i} {scelte_var[i]}" if i in scelte_var else i
def unitario(i: str, o: dict) -> str:
    u = INFO.get(i, ("", "g"))[1]
    return f"{o['prezzo']/o['formato']:.2f} €/pz" if u == "pz" else f"{o['prezzo']/o['formato']*1000:.2f} €/{'l' if u=='ml' else 'kg'}"

PAGINE = ["Home","Preferenze","Ingredienti","Ricette","Spesa","Cucina","Chef AI","Prodotti"]
page = S.page
if page:
    c = st.columns(5)
    for k, (col, ic) in enumerate(zip(c, ["🏠","✨","🔍","🛒","🍳"])):
        p = [0,6,7,4,5][k]
        col.button(f"{ic} {PAGINE[p]}", key=f"nav{k}", on_click=vai, args=(p,), width="stretch")
if 1 <= page <= 5: st.progress(page / 5, text=f"Passo {page} di 5 · {PAGINE[page]}")

w = [S.p_w1, S.p_w2, S.p_w3]; pesi = [x / (sum(w) or 1) for x in w]
dispensa = set(S.p_disp)
def link_sicuro(url: str) -> str:
    u = (url or "").strip()
    if not u.startswith(("https://", "http://")):
        return "#"
    return u.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def titolo_sicuro(testo: str) -> str:
    return re.sub(r"\s+", " ", (testo or "")).replace("[", "(").replace("]", ")").strip() or "Offerta"
def dosi_di(nomi: list[str]) -> dict[str, float]:
    dosi = {}
    for n in nomi:
        for i, q in RICETTE[n]["dosi"].items():
            if i not in dispensa: dosi[i] = dosi.get(i, 0) + q * S.p_porz
    return dosi

def distanza_m(n: str) -> int | None:
    if n not in db.NEGOZI:
        return None
    cache = S.setdefault("_dist_cache", {})
    chiave_d = (n, S.cap)
    if chiave_d not in cache:
        cache[chiave_d] = db.distanza_negozio_m(n, S.cap)
    return cache[chiave_d]

def entro_raggio(n: str) -> bool:
    d = distanza_m(n)
    return d is None or d <= S.p_raggio

def costi_di(dosi: dict[str, float]) -> tuple[dict, dict]:
    trovate = {i: {n: o for n, o in cerca(i).items() if entro_raggio(n)} for i in dosi}
    return trovate, {i: {n: op.costo(o, dosi[i]) for n, o in f.items()} for i, f in trovate.items()}

def classifica() -> list[dict]:
    out = []
    for n, r in RICETTE.items():
        presenti = db.allergeni(r["dosi"], scelte_var)
        if (S.p_veg and not r["vegetariana"]) or r["tempo"] > S.p_tempo or presenti & set(S.p_evita) \
           or (S.p_vegana and (not r["vegana"] or presenti & db.NON_VEGANI)): continue
        d = dosi_di([n]); res = op.combina(costi_di(d)[1], S.p_nmax) if d else ({}, 0.0, True)
        if res:
            pref = .5 * (not S.p_cat or r["categoria"] in S.p_cat) + .5 * (1 - r["tempo"] / S.p_tempo)
            out.append(dict(nome=n, r=r, spesa=res[1], pref=pref, disp=1 - len(d) / len(r["dosi"])))
    if out:
        lo, hi = min(g["spesa"] for g in out), max(g["spesa"] for g in out)
        for g in out:
            g["score"] = pesi[0] * (1 - (g["spesa"] - lo) / ((hi - lo) or 1)) + pesi[1] * g["pref"] + pesi[2] * g["disp"]
    return sorted(out, key=lambda g: g["score"], reverse=True)[:5]

def scelte(top: list[dict] | None = None) -> list[str]:
    return [g["nome"] for g in (classifica() if top is None else top) if S.get(f"p_sel_{g['nome']}")]

def spesa(dosi: dict[str, float], key: str) -> None:
    trovate, costi = costi_di(dosi)
    dc = sorted({o["data_cache"] for f in trovate.values() for o in f.values() if o.get("data_cache")})
    if dc: st.warning(f"Ultimi prezzi salvati in cache locale ({', '.join(dc)}).")
    mancanti = [i for i in dosi if not costi[i]]
    if mancanti:
        st.warning(
            "Nessuna offerta trovata entro il raggio scelto per: "
            + ", ".join(nome(i) for i in mancanti)
            + ". Prova ad ampliare il raggio a piedi o a verificare il prodotto in negozio."
        )
    res = op.combina({i: c for i, c in costi.items() if c}, S.p_nmax)
    if not res: return
    ass, totale, entro = res
    st.metric("Totale", f"{totale:.2f} €")
    podio = op.podio_soluzioni({i: c for i, c in costi.items() if c})
    comoda = podio.get("Comoda")
    base_singolo = comoda[1] if (comoda and comoda[2]) else None
    cols = st.columns(3)
    for col, etichetta in zip(cols, ("Comoda", "Bilanciata", "Economica")):
        voce = podio.get(etichetta)
        if voce and (voce[2] or etichetta == "Economica"):
            negozi_usati = ", ".join(sorted(set(voce[0].values())))
            delta = (base_singolo - voce[1]) if (base_singolo is not None and etichetta != "Comoda") else 0.0
            col.metric(
                etichetta,
                f"{voce[1]:.2f} €",
                delta=f"-{delta:.2f} €" if delta > 0.005 else None,
                delta_color="inverse",
            )
            col.caption(negozi_usati if voce[2] else f"{negozi_usati} (>3)")
        else:
            col.metric(etichetta, "n/d")
    if not entro: st.info(f"Impossibile restare entro {S.p_nmax} supermercati: mostro il più economico per ogni prodotto.")
    for n in sorted(set(ass.values())):
        with st.container(border=True):
            st.markdown(f"### 🏪 {n}")
            d = db.NEGOZI.get(n)
            dist = distanza_m(n)
            st.caption(f"{d['indirizzo']} · {dist} m dal CAP {S.cap}" if d and dist is not None else "Distanza non disponibile")
            for i, dove in ass.items():
                if dove == n:
                    o = trovate[i][n]
                    st.checkbox(f"{emoji(i)} **{nome(i)}** · {costi[i][n]:.2f} € · {unitario(i,o)}", key=f"s_{key}{n}{i}")
                    st.caption(f"[{titolo_sicuro(o['titolo'])}]({link_sicuro(o['link'])}) · {o['prezzo']:.2f} € a confezione")
def avanti(testo: str, p: int, **kw) -> None:
    st.button(testo, type="primary", on_click=vai, args=(p,), width="stretch", **kw)

if page == 0:
    st.markdown('<div class="hero">🍅 🥑 🧀<br>🍝 🥗 🍳<br>🌾 🧅 🥚</div>', unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center'>Cosa si mangia questa settimana?</h2><p style='text-align:center'>Ricette, spesa e cottura in cinque passi, vicino al Campus.</p>", unsafe_allow_html=True)
    avanti("Iniziamo →", 1)
    st.button("✨ Chiedi allo Chef AI", on_click=vai, args=(6,), width="stretch")
elif page == 1:
    st.header("Raccontaci di te")
    def valida() -> None:
        v = S.p_cap.strip()
        S.err = not re.fullmatch(r"[0-9]{5}", v)
        if S.err: S.p_cap = S.cap
        else: S.cap = v
    with st.container(border=True):
        st.text_input("📍 CAP", key="p_cap", on_change=valida, max_chars=10)
        if S.get("err"): st.error(f"CAP non valido: servono 5 cifre. Resta {S.cap}.")
        st.caption("I prezzi vengono cercati online per la zona di Bari.")
        st.number_input("👥 Porzioni", 1, 12, key="p_porz")
        a, b = st.columns(2); a.toggle("🥕 Solo vegetariane", key="p_veg"); b.toggle("🌱 Solo vegane", key="p_vegana")
        st.multiselect("⚠️ Allergeni da evitare", ["glutine","lattosio","uova","pesce"], key="p_evita")
        st.slider("⏱ Tempo massimo (min)", 15, 60, step=5, key="p_tempo")
        st.multiselect("Categorie preferite", ["Primo","Secondo","Dolce"], key="p_cat")
    with st.expander("🚶 Spostamenti e punteggio"):
        st.slider("Raggio a piedi dal tuo CAP (m)", 200, 2000, step=50, key="p_raggio")
        st.caption("Il raggio filtra i negozi mappati (Famila, Conad, MD) in base alla distanza dal CAP inserito; i venditori online restano visibili.")
        st.slider("Supermercati massimi", 1, 3, key="p_nmax")
        for k, n in (("p_w1","Costo"),("p_w2","Preferenze"),("p_w3","Dispensa")): st.slider(f"Peso {n}", 0.0, 1.0, step=0.05, key=k)
    avanti("Continua →", 2)
elif page == 2:
    st.header("Scegli i tuoi ingredienti")
    st.caption("Quale tipo preferisci? Segna anche quello che hai già a casa.")
    col = st.columns(2)
    for k, (i, v) in enumerate(db.VARIANTI.items()):
        with col[k % 2].container(border=True):
            st.selectbox(f"{emoji(i)} {i.capitalize()}", v, key=f"p_var_{i}")
    st.multiselect("🏠 Già in dispensa", sorted(INFO), key="p_disp")
    st.caption("Controlla sempre le etichette per gli allergeni.")
    avanti("Trova le ricette →", 3)
elif page == 3:
    if not chiave: st.warning("Servizio prezzi non configurato al momento.")
    cache_date.clear()
    errori_cerca.clear()
    top = classifica()
    st.header("Le migliori per te")
    if cache_date: st.warning(f"Ultimi prezzi salvati in cache locale ({', '.join(sorted(cache_date))}).")
    if not top: st.warning("Nessuna ricetta disponibile: controlla i filtri e riprova.")
    for g in top:
        with st.container(border=True):
            st.markdown(f"<div style='font-size:34px'>{' '.join(emoji(i) for i in g['r']['dosi'])}</div>", unsafe_allow_html=True)
            st.markdown(f"### {g['nome']}")
            st.caption(f"{g['r']['categoria']} · ⏱ {g['r']['tempo']} min · 👥 {S.p_porz} · 💶 {g['spesa']:.2f} €")
            st.toggle("Aggiungi al menu", key=f"p_sel_{g['nome']}")
    n = len(scelte(top))
    avanti(f"Crea la lista ({n}) →", 4, disabled=not n)
    st.button("← Modifica ingredienti", on_click=vai, args=(2,), width="stretch")
elif page == 4:
    st.header("La tua lista della spesa")
    if not scelte():
        st.info("Non hai ancora scelto ricette."); avanti("Vai alle ricette", 3)
    else:
        if not S.get("fatto") == (tuple(scelte()), S.p_porz):
            with st.spinner("🥑 🍅 🧀 Stiamo preparando la tua spesa…"): time.sleep(1.2)
            S.fatto = (tuple(scelte()), S.p_porz)
        d = dosi_di(scelte())
        if d: spesa(d, "cat")
        else: st.success("Hai già tutto in dispensa 🎉")
        avanti("Cuciniamo →", 5)
elif page == 5:
    st.header("Guida alla preparazione")
    if not scelte():
        st.info("Scegli prima una ricetta."); avanti("Vai alle ricette", 3)
    else:
        r = st.selectbox("Cosa cucini ora?", scelte())
        st.write(" · ".join(f"{emoji(i)} {nome(i)}" for i in RICETTE[r]["dosi"]))
        st.caption("Tempi indicativi: segui quelli sulla confezione. Cambiando passo il timer si azzera.")
        st.iframe(html_guida(RICETTE[r]["passi"]), height=330)
elif page == 6:
    st.header("Chef AI ✨")
    gem = (segreto("GEMINI_API_KEY") or "").strip()
    q = st.text_input("Cosa ti va oggi?", placeholder="es. pasta veloce con zucchine")
    if st.button("Genera ricetta", type="primary", width="stretch"):
        if not q.strip(): st.warning("Scrivi cosa ti va di cucinare.")
        elif not (sv.GENAI_DISPONIBILE and gem): st.warning("Chef AI non configurato al momento.")
        else:
            try:
                with st.spinner("Lo chef sta pensando…"):
                    S.ricetta_ai = r = sv.genera_ricetta_ai(gem, q, dispensa, S.p_veg, S.p_evita, S.p_tempo, S.p_vegana)
            except Exception as e: st.error(f"Lo Chef AI non risponde in questo momento. Riprova tra poco. ({type(e).__name__})")
    if r := S.get("ricetta_ai"):
        st.subheader(r["nome"]); st.write(r.get("descrizione", ""))
        vietati = set(S.p_evita) | (db.NON_VEGANI if S.p_vegana else set())
        conflitti = db.allergeni(r["ingredienti"], scelte_var) & vietati
        if conflitti: st.error(f"Attenzione: la ricetta non rispetta le tue preferenze ({', '.join(sorted(conflitti))}). Generane un'altra.")
        st.caption("Ricetta generata da AI: controlla gli allergeni. Quantità stimate (80 g, 100 ml o 1 pezzo a porzione).")
        d = {i: S.p_porz * {"g":80,"ml":100,"pz":1}[INFO.get(i, ("","g"))[1]] for i in r["ingredienti"] if i not in dispensa}
        spesa(d, "ai")
        if r.get("passaggi"): st.iframe(html_guida(r["passaggi"]), height=330)
else:
    st.header("Confronta un prodotto")
    i = st.selectbox("Prodotto", list(INFO), format_func=lambda i: f"{emoji(i)} {nome(i)}")
    ff = {n: o for n, o in cerca(i).items() if entro_raggio(n)}
    dc = sorted({o["data_cache"] for o in ff.values() if o.get("data_cache")})
    if dc: st.warning(f"Ultimi prezzi salvati in cache locale ({', '.join(dc)}).")
    if not ff: st.info("Nessuna offerta online trovata al momento.")
    for n, o in sorted(ff.items(), key=lambda x: x[1]["prezzo"] / x[1]["formato"]):
        with st.container(border=True):
            st.markdown(f"**🏪 {n}** · {o['prezzo']:.2f} € · {unitario(i,o)}")
            st.caption(f"[{titolo_sicuro(o['titolo'])}]({link_sicuro(o['link'])})")
    if st.button("Schede Open Food Facts", width="stretch"):
        res = sv.schede_open_food_facts(i, segreto("CONTACT_EMAIL", "contatto-non-configurato"))
        if not res: st.info("Nessun risultato o servizio non disponibile.")
        for nm, marca in res or []:
            t, sim = abbina(nm); st.write(f"{nm} ({marca}) → {t or 'nessun abbinamento'} · {sim:.2f}")