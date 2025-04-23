# YouTube Bot Detector - Flask Backend

This is a Flask application that provides bot detection functionality for YouTube comments. It uses three different models to analyze comments and determine if they were likely posted by bots.

## Setup Instructions

1. Install the required dependencies:
   \`\`\`
   pip install -r requirements.txt
   \`\`\`

2. Download NLTK resources (first time only):
   ```python
   import nltk
   nltk.download('punkt')
   nltk.download('stopwords')
   \`\`\`

3. Run the Flask application:
   \`\`\`
   python flask_app.py
   \`\`\`

4. The server will start at `http://localhost:5000`

## API Endpoints

### 1. Analyze a Single Comment
- **URL**: `/analyze-comment`
- **Method**: POST
- **Request Body**:
  \`\`\`json
  {
    "text": "Comment text to analyze",
    "likeCount": 0,
    "replyCount": 0
  }
  \`\`\`
- **Response**:
  \`\`\`json
  {
    "isLikelyBot": true,
    "botVotes": 2,
    "modelResults": {
      "cnnModel": { "isBot": true, "confidence": 70, "reason": "Contains spam patterns" },
      "rnnModel": { "isBot": true, "confidence": 55, "reason": "No engagement" },
      "bertModel": { "isBot": false, "confidence": 30, "reason": "No NLP indicators detected" }
    }
  }
  \`\`\`

### 2. Analyze Multiple Comments
- **URL**: `/analyze-comments`
- **Method**: POST
- **Request Body**:
  \`\`\`json
  {
    "comments": [
      {
        "snippet": {
          "topLevelComment": {
            "snippet": {
              "textDisplay": "Comment text",
              "likeCount": 0
            }
          },
          "totalReplyCount": 0
        }
      }
    ]
  }
  \`\`\`
- **Response**: Returns the same comments with added `modelResults` field for each comment.

### 3. Get Analytics
- **URL**: `/analytics`
- **Method**: GET
- **Query Parameters**: `videoId`
- **Response**:
  \`\`\`json
  {
    "analytics": [
      {
        "name": "CNN Model",
        "bots": 35,
        "humans": 65
      },
      {
        "name": "RNN Model",
        "bots": 28,
        "humans": 72
      },
      {
        "name": "BERT Model",
        "bots": 42,
        "humans": 58
      }
    ]
  }
  \`\`\`

## Testing

You can test the API using the included `test_flask_app.py` script:

\`\`\`
python test_flask_app.py
\`\`\`

## Bot Detection Models

1. **CNN Model**: Pattern-based detection that looks for spam patterns, excessive emojis, and very short comments.
2. **RNN Model**: Statistical analysis that examines engagement metrics, comment length, repetitive characters, and ALL CAPS usage.
3. **BERT Model**: NLP-based detection that looks for bot phrases, unnatural language patterns, and excessive punctuation.

A comment is considered a likely bot if at least 2 out of 3 models classify it as a bot.
\`\`\`

Let's create a simple script to integrate with the Next.js app:

```python file="integration_example.py" type="code"
"""
This script demonstrates how to integrate the Flask backend with the Next.js frontend.

In your Next.js app, you would set FLASK_API_ENABLED to true and make sure
FLASK_API_URL points to where this Flask app is running (default: http://localhost:5000).
"""

import requests
import json
from flask_app import app

def example_integration():
    # Start the Flask app in a separate thread (for demonstration purposes)
    import threading
    threading.Thread(target=lambda: app.run(debug=False)).start()
    
    print("Flask server started at http://localhost:5000")
    print("\nExample integration with Next.js app:")
    print("1. In your Next.js app, set FLASK_API_ENABLED to true")
    print("2. Set FLASK_API_URL to http://localhost:5000")
    print("3. The Next.js app will now use this Flask backend for bot detection\n")
    
    # Example of how the Next.js app would call the Flask API
    print("Example API call from Next.js to Flask:")
    
    url = "http://localhost:5000/analyze-comment"
    payload = {
        "text": "Check out my channel for more great content!",
        "likeCount": 0,
        "replyCount": 0
    }
    
    try:
        response = requests.post(url, json=payload)
        result = response.json()
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}")
    
    print("\nPress Ctrl+C to exit")

if __name__ == "__main__":
    example_integration()
