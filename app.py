import os
import glob
import shutil
import tempfile

from flask import Flask, request, send_file, jsonify
import yt_dlp

app = Flask(__name__)

# غيّر المفتاح ده لأي كلمة سر طويلة (أو حطه في متغير بيئة اسمه API_KEY)
API_KEY = os.environ.get("API_KEY", "CHANGE_ME_TO_A_LONG_SECRET")
COOKIES = os.path.join(os.path.dirname(__file__), "cookies.txt")


@app.route("/", methods=["GET"])
def home():
    return "OK"


@app.route("/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or request.form
    if data.get("key") != API_KEY:
        return jsonify(error="unauthorized"), 401

    url = (data.get("url") or "").strip()
    if not url.startswith("http"):
        return jsonify(error="invalid url"), 400

    tmp = tempfile.mkdtemp()
    opts = {
        "outtmpl": os.path.join(tmp, "video.%(ext)s"),
        "format": "bv*+ba/b",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if os.path.exists(COOKIES):
        opts["cookiefile"] = COOKIES

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        files = glob.glob(os.path.join(tmp, "video.*"))
        if not files:
            raise RuntimeError("no file")
        path = files[0]
        resp = send_file(path, mimetype="video/mp4", as_attachment=True,
                         download_name="video.mp4")
        resp.call_on_close(lambda: shutil.rmtree(tmp, ignore_errors=True))
        return resp
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(error=str(e)[:300]), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
