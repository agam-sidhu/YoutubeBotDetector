from flask import Flask, request, jsonify, send_file
from Trained_bert import run_inference_on_video as run_bert
from Trained_cnn import run_cnn_inference_on_video
from Trained_rnn import run_rnn_inference_on_video
import re
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])  # Allow Next.js frontend during development

def extract_video_id(url):
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", url)
    return match.group(1) if match else None

@app.route("/")
def index():
    return send_file("frontend.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    video_url = data.get("url")
    model_type = data.get("model", "bert")

    video_id = extract_video_id(video_url)
    if not video_id:
        return jsonify({"error": "Invalid YouTube URL"}), 400

    if model_type == "cnn":
        result = run_cnn_inference_on_video(video_id)
    elif model_type == "rnn":
        result = run_rnn_inference_on_video(video_id)
    else:
        result = run_bert(video_id)

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5001)
