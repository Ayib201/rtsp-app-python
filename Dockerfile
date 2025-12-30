# Dockerfile.dev
FROM python:3.11-alpine

# Installer FFmpeg
RUN apk add --no-cache ffmpeg

WORKDIR /app

# Copier les requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le serveur
COPY server.py .

EXPOSE 8000

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Commande de démarrage (sans -u qui cause problème)
CMD ["python3", "server.py"]