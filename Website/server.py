from flask import Flask, request, jsonify, render_template
from Trained_bert import run_inference_on_video 
import re

app = Flask(__name__)

def extract_video_id(url):
    # Regex handles common YouTube URL formats
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", url)
    return match.group(1) if match else None

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    video_url = data.get("url")
    video_id = extract_video_id(video_url)
    if not video_id:
        return jsonify({"error": "Invalid YouTube URL"}), 400

    result = run_inference_on_video(video_id)
    return jsonify(result)

@app.route("/")
def frontend():
    return render_template("frontend.html")

if __name__ == "__main__":
    app.run(debug=True)
