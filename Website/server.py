from flask import Flask, request, jsonify, send_file
from Trained_bert import run_inference_on_video as run_bert
from Trained_cnn import run_cnn_inference_on_video
from Trained_rnn import run_rnn_inference_on_video
import re
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])  # Allow Next.js frontend during development

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY")

if not YOUTUBE_API_KEY:
    raise RuntimeError("YOUTUBE_API_KEY environment variable not set. Please set it to your YouTube API key.")

# --- API Endpoints for Next.js frontend ---
@app.route("/api/analytics")
def analytics():
    video_id = request.args.get("videoId")
    if not video_id:
        return jsonify({"error": "Video ID is required"}), 400
    # Fetch comments from YouTube API
    comments_url = f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId={video_id}&maxResults=100&key={YOUTUBE_API_KEY}"
    resp = requests.get(comments_url)
    if resp.status_code != 200:
        return jsonify({"error": "Failed to fetch comments"}), resp.status_code
    comments = resp.json()
    # TODO: Add analytics/model logic here if needed
    return jsonify(comments)

@app.route("/api/comments")
def comments():
    video_id = request.args.get("videoId")
    if not video_id:
        return jsonify({"error": "Video ID is required"}), 400
    comments_url = f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId={video_id}&maxResults=100&key={YOUTUBE_API_KEY}"
    resp = requests.get(comments_url)
    if resp.status_code != 200:
        return jsonify({"error": "Failed to fetch comments"}), resp.status_code
    return jsonify(resp.json())

@app.route("/api/search")
def search():
    query = request.args.get("q")
    if not query:
        return jsonify({"error": "Search query is required"}), 400
    search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&maxResults=9&q={query}&type=video&key={YOUTUBE_API_KEY}"
    resp = requests.get(search_url)
    if resp.status_code != 200:
        return jsonify({"error": "Failed to fetch videos"}), resp.status_code
    return jsonify(resp.json())

@app.route("/api/video")
def video():
    video_id = request.args.get("videoId")
    if not video_id:
        return jsonify({"error": "Video ID is required"}), 400
    video_url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id={video_id}&key={YOUTUBE_API_KEY}"
    resp = requests.get(video_url)
    if resp.status_code != 200:
        return jsonify({"error": "Failed to fetch video details"}), resp.status_code
    data = resp.json()
    if not data.get("items"):
        return jsonify({"error": "Video not found"}), 404
    item = data["items"][0]
    video_details = {
        "title": item["snippet"]["title"],
        "channelTitle": item["snippet"]["channelTitle"],
        "publishedAt": item["snippet"]["publishedAt"],
        "viewCount": item["statistics"]["viewCount"],
        "likeCount": item["statistics"].get("likeCount"),
    }
    return jsonify({"videoDetails": video_details})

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
