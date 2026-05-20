# Bilhandelssystem

Et webbaseret bilhandelssystem bygget med **FastAPI** (backend) og **Streamlit** (frontend). Systemet henter køretøjsdata via et eksternt API (registreringsnummer), gemmer handler i en lokal SQLite-database og tilbyder AI-drevet handelsanalyse via Mistral AI.

---

## Funktioner

- **Bilsøgning** – Slå en bil op via registreringsnummer og hent køretøjsoplysninger (mærke, model, VIN, syn, brændstof m.m.)
- **Køb & salg** – Registrer køb og salg af biler med pris og tidsstempel
- **Lager** – Hold styr på biler på lager med indkøbspris og lagerværdi
- **Statistik & grafer** – Visualiser handelsoversigt med prisstatistik, omsætning og lagerstatus via matplotlib-charts
- **AI-handelsanalyse** – Få en automatisk analyse af din handelsstatus genereret af Mistral AI
- **Synsinformation** – Automatisk formatering af seneste synsresultat

---

## Teknologier

| Lag | Teknologi |
|---|---|
| Backend API | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Database | SQLite (via `sqlite3`) |
| AI | Mistral AI (`mistralai`) |
| HTTP-klient | `httpx`, `requests` |
| Datavisualisering | Matplotlib, Pandas, NumPy |
| Containerisering | Docker + Docker Compose |

---

## Kom i gang

### Forudsætninger

- Python 3.11+
- Docker & Docker Compose (valgfrit, men anbefalet)
- API-nøgle til det eksterne køretøjs-API
- Mistral AI API-nøgle

### Miljøvariabler

Opret en `.env`-fil i projektets rodmappe:

```env
EXTERNAL_API_KEY=din_api_nøgle
BASE_URL=https://api.eksempel.dk
MISTRAL_API_KEY=din_mistral_nøgle
API_BASE_URL=http://localhost:8000
```

---

### Kør med Docker (anbefalet)

```bash
docker-compose up --build
```

- **Backend** tilgængelig på: [http://localhost:8000](http://localhost:8000)
- **Frontend** tilgængelig på: [http://localhost:8501](http://localhost:8501)
- **API-dokumentation (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Kør lokalt (uden Docker)

1. **Opret og aktiver virtuelt miljø:**
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate   # Windows
   # eller
   source .venv/bin/activate        # macOS/Linux
   ```

2. **Installer afhængigheder:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start backend:**
   ```bash
   uvicorn app:app --reload --port 8000
   ```

4. **Start frontend (nyt terminal-vindue):**
   ```bash
   streamlit run streamlit_app.py
   ```

---

## Projektstruktur

```
├── app.py               # FastAPI backend – API-endpoints og bilsøgning
├── db.py                # SQLite databaselag (køb, salg, lager)
├── llm_chat.py          # Mistral AI handelsanalyse
├── streamlit_app.py     # Streamlit frontend
├── docker-compose.yml   # Docker Compose konfiguration
├── Dockerfile.backend   # Docker image til backend
├── Dockerfile.frontend  # Docker image til frontend
├── requirements.txt     # Python-afhængigheder
├── pyproject.toml       # Projektmetadata
└── tests/
    └── test_app.py      # Enhedstests
```

---

## Tests

```bash
pytest tests/
```

---

## Licens

Dette projekt er udviklet som eksamensprojekt på EK.
