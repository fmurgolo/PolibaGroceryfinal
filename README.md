# Poliba Grocery Assistant

Prototipo web che propone ricette in base a dieta, tempo e costo della spesa, confronta i prezzi online e guida la preparazione con un timer.

Progetto di Ingegneria del Software, Politecnico di Bari, A.A. 2026/2027. Gruppo 23: Elena Maldera, Francesco Murgolo.

## Avvio

Serve Python 3.12 o successivo.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py --server.address localhost
```

Su Linux e macOS l'ambiente si attiva con `source .venv/bin/activate`.

## Chiavi API

Le chiavi non sono nel repository. Per prezzi online e Chef AI creare il file `.streamlit/secrets.toml`:

```
SERPAPI_KEY = "..."
GEMINI_API_KEY = "..."
```

Le chiavi sono personali: non vanno caricate su Git né condivise. Con `--server.address localhost` l'app è raggiungibile solo dal proprio computer, così altri sulla stessa rete non possono consumare le ricerche.

Senza chiavi l'app si avvia, ma non può cercare nuovi prezzi né generare ricette.

## Struttura

| File | Contenuto |
|---|---|
| `app.py` | Interfaccia, filtri e punteggio delle ricette |
| `prezzi_online.py` | Formati e pertinenza delle offerte |
| `optimizer.py` | Scelta dei negozi |
| `ai_matcher.py` | Abbinamento tra prodotto e ingrediente (TF-IDF) |
| `servizi.py` | SerpAPI, Google Gemini, Open Food Facts |
| `database.py` | Ricette, ultimi prezzi salvati, distanze |
| `guida.py` | Guida di cottura con timer |
| `relazione/` | Relazione finale |

Accuratezza dell'abbinamento: `python ai_matcher.py test_matching.csv`
