FROM python:3.11-alpine

# Installer FFmpeg et dépendances système
RUN apk add --no-cache \
    ffmpeg \
    gcc \
    musl-dev \
    python3-dev

# Créer le répertoire de travail
WORKDIR /app

# Copier requirements et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le serveur
COPY server.py .

# Exposer le port
EXPOSE 8000

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Démarrer avec gunicorn pour la production
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2", "--timeout", "120", "--worker-class", "gthread", "server:app"]