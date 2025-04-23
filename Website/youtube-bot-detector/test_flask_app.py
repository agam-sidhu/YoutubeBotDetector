import requests
import json

def test_analyze_comment():
    url = "http://localhost:5000/analyze-comment"
    
    # Test case 1: Likely bot comment
    payload = {
        "text": "Check out my channel for more great content! Subscribe now at bit.ly/12345",
        "likeCount": 0,
        "replyCount": 0
    }
    
    response = requests.post(url, json=payload)
    result = response.json()
    
    print("Test Case 1 (Bot Comment):")
    print(f"Is Likely Bot: {result['isLikelyBot']}")
    print(f"Bot Votes: {result['botVotes']}")
    print(json.dumps(result['modelResults'], indent=2))
    print("\n" + "-"*50 + "\n")
    
    # Test case 2: Likely human comment
    payload = {
        "text": "This video was really insightful. I enjoyed the part where you explained the technical details. Looking forward to your next video!",
        "likeCount": 5,
        "replyCount": 2
    }
    
    response = requests.post(url, json=payload)
    result = response.json()
    
    print("Test Case 2 (Human Comment):")
    print(f"Is Likely Bot: {result['isLikelyBot']}")
    print(f"Bot Votes: {result['botVotes']}")
    print(json.dumps(result['modelResults'], indent=2))

if __name__ == "__main__":
    test_analyze_comment()
