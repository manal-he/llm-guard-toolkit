# LLM Guard - AI Safety & Compliance Toolkit

Toolkit de securite pour LLMs : detection de prompt injection, scoring d'hallucinations, detection/masquage de PII, et conformite EU AI Act.

## Architecture

```
CLIENT (Streamlit Dashboard)
        |
   API GATEWAY (FastAPI)
        |
+-------+-------+-------+--------+
|       |       |       |        |
Module1 Module2 Module3 Module4  |
Prompt  Halluc. PII     Compliance
Inject. Scoring Detect. EU AI Act
+-------+-------+-------+--------+
        |
  COUCHE COMMUNE
  (LLM Provider + DB + Logging)
```

## Modules

1. **Prompt Injection Detection** - Pipeline multi-methodes (heuristique + ML + embeddings + LLM juge)
2. **Hallucination Scoring** - Self-consistency, groundedness, cross-reference
3. **PII Detection & Redaction** - Microsoft Presidio + reconnaisseurs personnalises (FR/MA)
4. **Compliance Dashboard** - EU AI Act, classification des risques, audit logger

## Installation

```bash
# Creer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Installer les dependances
pip install -r requirements.txt

# Copier la configuration
cp .env.example .env
```

## Lancement

```bash
# API FastAPI
uvicorn app.main:app --reload --port 8000

# Dashboard Streamlit
streamlit run dashboard/app.py

# Avec Docker
docker-compose up -d
```

## Endpoints API

| Methode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/v1/injection/analyze` | Analyse de prompt injection |
| POST | `/api/v1/hallucination/score` | Scoring d'hallucination |
| POST | `/api/v1/pii/detect` | Detection de PII |
| POST | `/api/v1/pii/redact` | Masquage de PII |
| POST | `/api/v1/compliance/classify-risk` | Classification EU AI Act |
| POST | `/api/v1/compliance/assess` | Evaluation de conformite |
| POST | `/api/v1/analyze` | Analyse complete (tous modules) |
| GET | `/health` | Sante de l'API |
| GET | `/metrics` | Metriques systeme |

## Tests

```bash
pytest tests/ -v
```

## Stack

- Python 3.11+
- FastAPI
- Presidio (Microsoft)
- Streamlit
- Docker & Docker Compose
- Transformers (Hugging Face)
- sentence-transformers
