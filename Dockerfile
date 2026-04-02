FROM python:3.11-slim

WORKDIR /app

# Dependances systeme
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Installer les dependances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Telecharger les modeles spaCy
RUN python -m spacy download en_core_web_lg && \
    python -m spacy download fr_core_news_lg

# Copier le code
COPY . .

# Exposer les ports
EXPOSE 8000 8501

# Commande par defaut
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
