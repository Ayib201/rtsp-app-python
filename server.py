#!/usr/bin/env python3
"""
Serveur FFmpeg gratuit pour convertir RTSP en MJPEG
À déployer sur Render.com, Railway.app ou Fly.io (GRATUIT)
"""

from flask import Flask, Response, request, jsonify
import subprocess
import threading
import uuid
import time
import logging

app = Flask(__name__)

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Stockage des streams actifs
active_streams = {}
stream_lock = threading.Lock()


class RTSPToMJPEGConverter:
    def __init__(self, rtsp_url, fps=15, quality=3):
        self.rtsp_url = rtsp_url
        self.fps = fps
        self.quality = quality
        self.process = None
        self.is_running = False
        self.ready = False
        self.error = None

    def start(self):
        """Démarre le processus FFmpeg"""
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-rtsp_transport", "tcp",
            "-i", self.rtsp_url,
            "-vf", f"fps={self.fps}",
            "-q:v", str(self.quality),
            "-f", "mjpeg",
            "pipe:1",
        ]

        logger.info(f"Démarrage FFmpeg: {' '.join(cmd)}")

        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0
            )
            self.is_running = True

            time.sleep(2)

            if self.process.poll() is not None:
                stderr_output = self.process.stderr.read().decode(
                    "utf-8", errors="ignore"
                )
                self.error = stderr_output or "FFmpeg s'est arrêté sans message"
                raise Exception(f"FFmpeg failed to start: {self.error}")

            self.ready = True
            logger.info("FFmpeg démarré avec succès")

        except Exception as e:
            self.is_running = False
            self.error = str(e)
            raise

    def generate_frames(self):
        """Génère les frames MJPEG"""
        if not self.process or not self.ready:
            logger.error("Processus FFmpeg non prêt")
            return

        buffer = b""
        in_frame = False
        frame_count = 0
        no_data_count = 0

        try:
            while self.is_running and self.process.poll() is None:
                chunk = self.process.stdout.read(4096)

                if not chunk:
                    no_data_count += 1
                    if no_data_count > 100:
                        logger.warning("Pas de données pendant 10 secondes")
                        break
                    time.sleep(0.1)
                    continue

                no_data_count = 0
                buffer += chunk

                # Recherche début JPEG (0xFFD8)
                if not in_frame:
                    start_pos = buffer.find(b"\xff\xd8")
                    if start_pos != -1:
                        buffer = buffer[start_pos:]
                        in_frame = True
                    elif len(buffer) > 10000:
                        buffer = buffer[-2:]

                # Recherche fin JPEG (0xFFD9)
                if in_frame:
                    end_pos = buffer.find(b"\xff\xd9")
                    if end_pos != -1:
                        frame = buffer[: end_pos + 2]
                        frame_count += 1

                        if frame_count == 1 or frame_count % 100 == 0:
                            logger.info(
                                f"Frame {frame_count} générée ({len(frame)} bytes)"
                            )

                        yield (
                            b"--frame\r\n"
                            b"Content-Type: image/jpeg\r\n"
                            b"Content-Length: "
                            + str(len(frame)).encode()
                            + b"\r\n\r\n"
                            + frame
                            + b"\r\n"
                        )

                        buffer = buffer[end_pos + 2 :]
                        in_frame = False

        except Exception as e:
            logger.error(f"Erreur génération frames: {e}")
        finally:
            logger.info(f"Fin du stream après {frame_count} frames")

    def stop(self):
        """Arrête le processus FFmpeg"""
        logger.info("Arrêt du converter")
        self.is_running = False
        self.ready = False
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
                logger.info("Processus FFmpeg terminé")
            except subprocess.TimeoutExpired:
                logger.warning("Timeout - kill forcé du processus")
                self.process.kill()


@app.route("/")
def index():
    """Page d'accueil"""
    return jsonify(
        {
            "service": "RTSP to MJPEG Converter",
            "version": "1.2",
            "endpoints": {
                "health": "/health",
                "start_stream": "/start-stream (POST)",
                "stream_by_id": "/stream/<stream_id>",
                "stop_stream": "/stop-stream/<stream_id> (POST)",
                "test_connection": "/test-rtsp (POST)",
            },
        }
    )


@app.route("/health")
def health():
    """Endpoint de santé"""
    return jsonify(
        {
            "status": "ok",
            "active_streams": len(active_streams),
            "timestamp": time.time(),
        }
    )


@app.route("/start-stream", methods=["POST"])
def start_stream():
    """Démarre un nouveau stream"""
    try:
        data = request.json
        rtsp_url = data.get("rtsp_url")

        if not rtsp_url:
            return jsonify({"error": "rtsp_url requis"}), 400

        fps = data.get("fps", 15)
        quality = data.get("quality", 3)

        # Créer un ID unique
        stream_id = str(uuid.uuid4())

        # Créer et DÉMARRER le converter immédiatement
        converter = RTSPToMJPEGConverter(rtsp_url, fps, quality)

        try:
            converter.start()  # Démarrage avec -loglevel error
        except Exception as e:
            logger.error(f"Erreur démarrage converter: {e}")
            return (
                jsonify(
                    {"error": "Impossible de démarrer le stream", "details": str(e)}
                ),
                500,
            )

        with stream_lock:
            active_streams[stream_id] = converter

        logger.info(f"Stream créé et démarré: {stream_id}")

        return jsonify(
            {
                "stream_id": stream_id,
                "stream_url": f"/stream/{stream_id}",
                "status": "ready",
            }
        )

    except Exception as e:
        logger.error(f"Erreur start_stream: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/stream/<stream_id>")
def stream_video(stream_id):
    """Endpoint de streaming MJPEG"""
    with stream_lock:
        converter = active_streams.get(stream_id)

        if not converter:
            logger.error(f"Stream non trouvé: {stream_id}")
            return jsonify({"error": "Stream non trouvé"}), 404

        if not converter.ready:
            logger.error(f"Stream pas prêt: {stream_id}")
            return (
                jsonify(
                    {"error": "Stream pas encore prêt", "details": converter.error}
                ),
                503,
            )

    try:
        logger.info(f"Début streaming pour: {stream_id}")

        return Response(
            converter.generate_frames(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
                "Connection": "close",
                "X-Accel-Buffering": "no",
            },
        )

    except Exception as e:
        logger.error(f"Erreur streaming {stream_id}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/stop-stream/<stream_id>", methods=["POST"])
def stop_stream(stream_id):
    """Arrête un stream spécifique"""
    with stream_lock:
        converter = active_streams.get(stream_id)

        if not converter:
            return jsonify({"error": "Stream non trouvé"}), 404

        converter.stop()
        del active_streams[stream_id]

    logger.info(f"Stream arrêté: {stream_id}")
    return jsonify({"success": True, "stream_id": stream_id})


@app.route("/test-rtsp", methods=["POST"])
def test_connection():
    """Test de connexion RTSP"""
    data = request.json
    rtsp_url = data.get("rtsp_url")

    if not rtsp_url:
        return jsonify({"success": False, "message": "rtsp_url est requis"}), 400

    # Vérifier ffmpeg
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"], capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            return (
                jsonify({"success": False, "message": "FFmpeg n'est pas installé"}),
                500,
            )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return (
            jsonify(
                {
                    "success": False,
                    "message": "FFmpeg n'est pas installé ou ne répond pas",
                }
            ),
            500,
        )

    # Test de capture
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",  # Même correction ici
        "-rtsp_transport",
        "tcp",
        "-i",
        rtsp_url,
        "-frames:v",
        "1",
        "-f",
        "null",
        "-",
    ]

    try:
        result_capture = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        return (
            jsonify({"success": False, "message": "Timeout lors de la connexion RTSP"}),
            500,
        )

    if result_capture.returncode == 0:
        # Essayer d'obtenir les infos du stream
        try:
            cmd_probe = [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_streams",
                rtsp_url,
            ]
            result_probe = subprocess.run(
                cmd_probe, capture_output=True, text=True, timeout=10
            )
            import json

            stream_data = (
                json.loads(result_probe.stdout)
                if result_probe.returncode == 0
                else None
            )
        except Exception:
            stream_data = None

        return jsonify(
            {
                "success": True,
                "message": "Connexion RTSP réussie",
                "rtsp_url": rtsp_url,
                "stream_info": stream_data.get("streams") if stream_data else None,
            }
        )
    else:
        error_lines = (
            result_capture.stderr.splitlines()[-10:] if result_capture.stderr else []
        )
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Échec de connexion au flux RTSP",
                    "rtsp_url": rtsp_url,
                    "error_output": "\n".join(error_lines),
                }
            ),
            500,
        )


# Nettoyage automatique des vieux streams
def cleanup_old_streams():
    """Nettoie les streams inactifs toutes les 5 minutes"""
    while True:
        time.sleep(300)
        with stream_lock:
            to_remove = []
            for stream_id, converter in active_streams.items():
                if not converter.is_running or (
                    converter.process and converter.process.poll() is not None
                ):
                    to_remove.append(stream_id)

            for stream_id in to_remove:
                converter = active_streams.pop(stream_id)
                converter.stop()
                logger.info(f"Stream nettoyé: {stream_id}")


# Démarrer le thread de nettoyage
cleanup_thread = threading.Thread(target=cleanup_old_streams, daemon=True)
cleanup_thread.start()


if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", 8000))
    logger.info(f"Démarrage serveur sur port {port}")
    app.run(host="0.0.0.0", port=port, threaded=True)
