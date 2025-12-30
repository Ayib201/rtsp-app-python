# ================================
# README.md - Instructions de déploiement
# ================================

## 🚀 Déploiement GRATUIT - 3 Options

### Option 1: Render.com (RECOMMANDÉ)
✅ 750 heures gratuites/mois
✅ Déploiement automatique depuis Git
✅ Domaine HTTPS gratuit

**Étapes:**
1. Créez un compte sur https://render.com
2. Cliquez sur "New +" → "Web Service"
3. Connectez votre repo GitHub ou uploadez les fichiers
4. Render détectera automatiquement le Dockerfile
5. Plan: Free
6. Cliquez "Create Web Service"
7. Copiez l'URL: https://your-app.onrender.com

**Configuration Laravel (.env):**
```
RENDER_SERVICE_URL=https://your-app.onrender.com
```

---

### Option 2: Railway.app
✅ 5$/mois de crédit gratuit (≈500h de streaming)
✅ Déploiement ultra-rapide
✅ Meilleure performance que Render

**Étapes:**
1. Créez un compte sur https://railway.app
2. Cliquez "New Project" → "Deploy from GitHub repo"
3. Sélectionnez votre repo
4. Railway détecte automatiquement le Dockerfile
5. Déployez!
6. Copiez l'URL générée

**Configuration Laravel (.env):**
```
RAILWAY_SERVICE_URL=https://your-app.railway.app
```

---

### Option 3: Fly.io
✅ 3 VM gratuites
✅ Excellent pour l'international
✅ Auto-scaling

**Étapes:**
1. Installez flyctl: `curl -L https://fly.io/install.sh | sh`
2. Créez un compte: `fly auth signup`
3. Dans le dossier du projet: `fly launch`
4. Suivez les instructions
5. Déployez: `fly deploy`

**Configuration Laravel (.env):**
```
FLY_SERVICE_URL=https://your-app.fly.dev
```

---

### Option 4: Ngrok (développement local)
✅ 100% gratuit
✅ Parfait pour les tests
⚠️ URL change à chaque démarrage

**Étapes:**
1. Installez ngrok: https://ngrok.com/download
2. Démarrez le serveur Python: `python3 server.py`
3. Dans un autre terminal: `ngrok http 8000`
4. Copiez l'URL HTTPS affichée

**Configuration Laravel (.env):**
```
NGROK_URL=https://xxxx-xxx-xxx.ngrok-free.app
```

---

## 🧪 Test rapide

Après déploiement, testez avec curl:

```bash
# Santé du service
curl https://your-app.onrender.com/health

# Démarrer un stream
curl -X POST https://your-app.onrender.com/stream \
  -H "Content-Type: application/json" \
  -d '{"rtsp_url": "rtsp://your-camera-url"}'

# Voir dans le navigateur
open https://your-app.onrender.com/stream/stream-id
```

---

## 💰 Comparaison des options

| Service | Gratuit/mois | Temps actif | Performance | Facilité |
|---------|--------------|-------------|-------------|----------|
| Render.com | 750h | Excellent | Moyenne | ⭐⭐⭐⭐⭐ |
| Railway | 5$ crédit | Excellent | Bonne | ⭐⭐⭐⭐ |
| Fly.io | 3 VM | Excellent | Très bonne | ⭐⭐⭐ |
| Ngrok | Illimité | Variable | Excellente | ⭐⭐⭐⭐⭐ |

**Recommandation:** 
- **Tests**: Ngrok (le plus simple)
- **Production limitée**: Render.com
- **Production intensive**: Railway.app

---

## 🐛 Dépannage

**Le service ne démarre pas:**
- Vérifiez les logs dans le dashboard
- Assurez-vous que le port 8000 est exposé
- Vérifiez que FFmpeg est installé

**Stream lag ou coupures:**
- Réduisez le FPS (10-12 au lieu de 15)
- Augmentez la qualité JPEG (5-8 au lieu de 3)
- Vérifiez la connexion RTSP

**Service "dort" sur Render:**
- Normal après 15min d'inactivité (plan gratuit)
- Réveil automatique à la première requête (~30s)
- Utilisez un ping toutes les 10min si besoin

---

## 📦 Structure des fichiers

```
rtsp-streaming-service/
├── Dockerfile
├── server.py
├── requirements.txt
├── render.yaml
├── railway.json
├── fly.toml
├── .dockerignore
└── README.md
```

Uploadez tous ces fichiers sur GitHub, puis connectez à Render/Railway!