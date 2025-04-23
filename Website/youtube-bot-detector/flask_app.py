from flask import Flask, request, jsonify
import re
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import numpy as np

# Initialize Flask app
app = Flask(__name__)

# Download NLTK resources (uncomment first time)
# nltk.download('punkt')
# nltk.download('stopwords')

# CNN model for bot detection (pattern-based)
def detect_bot_cnn(comment_text):
    # Remove HTML tags for analysis
    plain_text = re.sub(r'<[^>]*>', '', comment_text)
    
    # Initialize score (0-100, higher means more likely to be a bot)
    bot_score = 0
    reason = ""
    
    # Check for very short comments
    if len(plain_text) < 5:
        bot_score += 30
        reason = "Very short comment"
    
    # Check for excessive emojis or special characters
    emoji_pattern = re.compile("["
        u"\U0001F600-\U0001F64F"  # emoticons
        u"\U0001F300-\U0001F5FF"  # symbols & pictographs
        u"\U0001F680-\U0001F6FF"  # transport & map symbols
        u"\U0001F700-\U0001F77F"  # alchemical symbols
        u"\U0001F780-\U0001F7FF"  # Geometric Shapes
        u"\U0001F800-\U0001F8FF"  # Supplemental Arrows-C
        u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
        u"\U0001FA00-\U0001FA6F"  # Chess Symbols
        u"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
        u"\U00002600-\U000026FF"  # Miscellaneous Symbols
        u"\U00002700-\U000027BF"  # Dingbats
        "]+", flags=re.UNICODE)
    
    emoji_count = len(emoji_pattern.findall(plain_text))
    text_length = len(plain_text)
    
    if emoji_count > 0 and emoji_count / text_length > 0.3:
        bot_score += 25
        reason = reason + ", Excessive emojis" if reason else "Excessive emojis"
    
    # Check for suspicious links or spam patterns
    spam_patterns = [
        r'check out my channel',
        r'subscribe to my',
        r'follow me on',
        r'check my profile',
        r'make money',
        r'earn \$\d+',
        r'click here',
        r'bit\.ly',
        r'goo\.gl',
        r't\.co',
        r'cutt\.ly',
        r'tinyurl'
    ]
    
    for pattern in spam_patterns:
        if re.search(pattern, plain_text, re.IGNORECASE):
            bot_score += 35
            reason = reason + ", Contains spam patterns" if reason else "Contains spam patterns"
            break
    
    return {
        "isBot": bot_score >= 50,
        "confidence": bot_score,
        "reason": reason if reason else "No specific patterns detected"
    }

# RNN model for bot detection (statistical)
def detect_bot_rnn(comment_text, like_count=0, reply_count=0):
    # Remove HTML tags for analysis
    plain_text = re.sub(r'<[^>]*>', '', comment_text)
    
    # Initialize score (0-100, higher means more likely to be a bot)
    bot_score = 0
    reason = ""
    
    # Check comment length (very long comments might be spam)
    if len(plain_text) > 500:
        bot_score += 20
        reason = "Unusually long comment"
    
    # Check engagement metrics
    if like_count == 0 and reply_count == 0 and len(plain_text) > 20:
        bot_score += 25
        reason = reason + ", No engagement" if reason else "No engagement"
    
    # Check for repetitive characters
    if re.search(r'(.)\1{5,}', plain_text):
        bot_score += 30
        reason = reason + ", Repetitive characters" if reason else "Repetitive characters"
    
    # Check for ALL CAPS
    if len(plain_text) > 10 and plain_text == plain_text.upper():
        bot_score += 25
        reason = reason + ", ALL CAPS comment" if reason else "ALL CAPS comment"
    
    return {
        "isBot": bot_score >= 50,
        "confidence": bot_score,
        "reason": reason if reason else "No statistical anomalies detected"
    }

# BERT model for bot detection (NLP-based)
def detect_bot_bert(comment_text):
    # Remove HTML tags for analysis
    plain_text = re.sub(r'<[^>]*>', '', comment_text)
    
    # Initialize score (0-100, higher means more likely to be a bot)
    bot_score = 0
    reason = ""
    
    # Check for common bot phrases (simulating NLP analysis)
    bot_phrases = [
        "check this out",
        "you won't believe",
        "click now",
        "free money",
        "make money fast",
        "work from home",
        "thank you for sharing",
        "nice video",
        "great content"
    ]
    
    for phrase in bot_phrases:
        if phrase in plain_text.lower():
            bot_score += 15
            reason = reason + ", Contains bot phrases" if reason else "Contains bot phrases"
    
    # Check for unnatural language patterns (simulating NLP)
    words = plain_text.lower().split()
    
    # Check for lack of stopwords (might indicate non-human text)
    stop_words = set(stopwords.words('english'))
    has_stopwords = any(word in stop_words for word in words)
    
    if len(words) > 5 and not has_stopwords:
        bot_score += 20
        reason = reason + ", Unnatural language" if reason else "Unnatural language"
    
    # Check for excessive punctuation
    punctuation_count = len(re.findall(r'[!?.]', plain_text))
    if len(plain_text) > 0 and punctuation_count / len(plain_text) > 0.15:
        bot_score += 20
        reason = reason + ", Excessive punctuation" if reason else "Excessive punctuation"
    
    return {
        "isBot": bot_score >= 40,  # Lower threshold for BERT model
        "confidence": bot_score,
        "reason": reason if reason else "No NLP indicators detected"
    }

@app.route('/analyze-comment', methods=['POST'])
def analyze_comment():
    data = request.json
    if not data or 'text' not in data:
        return jsonify({"error": "Comment text is required"}), 400
    
    comment_text = data['text']
    like_count = data.get('likeCount', 0)
    reply_count = data.get('replyCount', 0)
    
    # Run all three models
    cnn_result = detect_bot_cnn(comment_text)
    rnn_result = detect_bot_rnn(comment_text, like_count, reply_count)
    bert_result = detect_bot_bert(comment_text)
    
    # Determine overall bot likelihood
    bot_votes = sum([
        1 if cnn_result["isBot"] else 0,
        1 if rnn_result["isBot"] else 0,
        1 if bert_result["isBot"] else 0
    ])
    
    is_likely_bot = bot_votes >= 2
    
    return jsonify({
        "isLikelyBot": is_likely_bot,
        "botVotes": bot_votes,
        "modelResults": {
            "cnnModel": cnn_result,
            "rnnModel": rnn_result,
            "bertModel": bert_result
        }
    })

@app.route('/analyze-comments', methods=['POST'])
def analyze_comments():
    data = request.json
    if not data or 'comments' not in data:
        return jsonify({"error": "Comments data is required"}), 400
    
    comments = data['comments']
    analyzed_comments = []
    
    for comment in comments:
        comment_text = comment['snippet']['topLevelComment']['snippet']['textDisplay']
        like_count = comment['snippet']['topLevelComment']['snippet'].get('likeCount', 0)
        reply_count = comment['snippet'].get('totalReplyCount', 0)
        
        # Run all three models
        cnn_result = detect_bot_cnn(comment_text)
        rnn_result = detect_bot_rnn(comment_text, like_count, reply_count)
        bert_result = detect_bot_bert(comment_text)
        
        # Add model results to comment
        comment['modelResults'] = {
            "cnnModel": cnn_result,
            "rnnModel": rnn_result,
            "bertModel": bert_result
        }
        
        analyzed_comments.append(comment)
    
    return jsonify({"comments": analyzed_comments})

@app.route('/analytics', methods=['GET'])
def get_analytics():
    video_id = request.args.get('videoId')
    if not video_id:
        return jsonify({"error": "Video ID is required"}), 400
    
    # In a real implementation, you would fetch comments from YouTube API here
    # For this example, we'll return mock data
    
    analytics = [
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
    
    return jsonify({"analytics": analytics})

if __name__ == '__main__':
    app.run(debug=True)
