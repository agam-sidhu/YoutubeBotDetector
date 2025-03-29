import json
import os
import re
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import DistilBertTokenizer
from sklearn.preprocessing import StandardScaler
from dotenv import load_dotenv
from bert import BERTWithMetadata
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors
from tqdm import tqdm

# Load environment variables (e.g., API keys)
load_dotenv()
YOUTUBE_API_KEY = os.getenv("API-KEY")  # Your YouTube API key
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

def heuristic_label(comment_dict):
    """
    Apply heuristic rules to determine a label for a comment.
    For instance, if the comment text contains spam-related keywords or if it contains a link but no likes,
    we label it as 1 (potential spam/bot). Otherwise, label it as 0.
    """
    text = comment_dict["text"].lower()
    # List of keywords that might indicate spam or bot activity.
        
    score = 0
    spam_patterns = {
        r'\b(?:click|subscribe|free|giveaway|bot)\b': 2,
        r'\b(?:crypto|bitcoin|ethereum|nft|blockchain|dogecoin|altcoin|solana|shiba inu|meme)\b': 3,
        r'(?:check out|visit) (?:my|our) (?:channel|site|website)': 3,
        r'\b(?:win|winner|limited offer|discount|promo)\b': 2
    }
    partition_value = 3
    
    has_link = comment_dict["has_link"] == 1
    has_likes = comment_dict["like_count"] > 0
    has_crypto_address = re.search(r"(0x[a-fA-F0-9]{40}|bc1[a-zA-Z0-9]{39}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})", text)
    
    for pattern, weight in spam_patterns.items():
        if re.search(pattern, text):
            score += weight
            
    if has_crypto_address:
        score += 5
        
    if has_link:
        score += 2
        if not has_likes:
            score += 3
        # shortened links
        if re.search(r"(bit\.ly|goo\.gl|tinyurl|t\.co|ow\.ly)", text):
            score += 2
        # multiple links
        if len(re.findall(r"http[s]?://", text)) > 1:
            score += 1
    
    if comment_dict["like_count"] == 0:
        score += 1
    elif comment_dict["like_count"] > 10:  # Highly liked comments less likely to be spam
        score -= 2
        
    # late night
    if 2 <= comment_dict["hour"] <= 5: 
        score += 1
      
    # excessive emojis
    if comment_dict["emoji_count"] > 3:  
        score += 1
    # # repeated emojis
    # if re.search(r"(\p{Emoji})\1{3}", text):  
    #     score += 2
   
    if len(text) > 150:  # long comments
        score += 1
    if len(text) < 15:   # short comments
        score += 1
    if len(re.findall(r"\!{2,}", text)) > 2:  # multiple exclamation marks
        score += 1
        
    if re.search(r"\b(\w+)\b.*\b\1\b", text):  # rpeated words
        score += 1
    
    # users detected it's bot and gave it a low rating
    if comment_dict["viewer_rating"] < 2 and "great" in text:
        score += 1 
        
    print(score)
    
    return 1 if score >= partition_value else 0

def fetch_youtube_comments(video_id, max_results):
    """
    Fetch comments from a given YouTube video, apply heuristic labeling,
    write each parsed comment to a txt file, and return the results as a pandas DataFrame.
    """
    youtube = googleapiclient.discovery.build(API_SERVICE_NAME, API_VERSION, developerKey="AIzaSyAiPecVj0SD41x480zXT-nTVSVtm3RY8rs")
    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        textFormat="plainText",
        maxResults=max_results,
        order="time"
    )
    response = request.execute()

    comments_data = []
    
    # Open the file in write mode.
    with open("comments.txt", "w", encoding="utf-8") as f:
        for item in tqdm(response.get("items", []), desc="Parsing Comments"):
            # Extract the snippet of the top-level comment.
            snippet = item['snippet']['topLevelComment']['snippet']
            text = snippet.get("textDisplay", "")
            like_count = snippet.get("likeCount", 0)
            
            # Placeholder values for additional metadata.
            hour = 0              # Placeholder: derive from snippet.get("publishedAt") if needed.
            viewer_rating = 0     # Placeholder: requires additional info or logic.
            emoji_count = 0       # Placeholder: could count emojis in text.
            has_link = 1 if "http" in text else 0

            # Build the comment dictionary.
            comment_dict = {
                'text': text,
                'like_count': like_count,
                'hour': hour,
                'viewer_rating': viewer_rating,
                'emoji_count': emoji_count,
                'has_link': has_link,
                # Initially, label is not set.
            }
            
            # Apply heuristic-based labeling.
            comment_dict['label'] = heuristic_label(comment_dict)
            
            comments_data.append(comment_dict)
            
            # Write the comment as formatted JSON to the file.
            f.write(json.dumps(comment_dict, indent=4))
            f.write("\n\n--- NEW COMMENT ---\n\n")
        
    return pd.DataFrame(comments_data)

# Fetch data from YouTube for a specific video.
video_id = "CH1XGdu-hzQ"  # Gandum style video
data = fetch_youtube_comments(video_id, max_results=100)

# (Optional) Print the DataFrame to inspect the fetched data.
print(data.head())

# Preprocess metadata features.
meta_features = ['like_count', 'hour', 'viewer_rating', 'emoji_count', 'has_link']
scaler = StandardScaler()
meta_scaled = scaler.fit_transform(data[meta_features])
meta_tensor = torch.tensor(meta_scaled, dtype=torch.float)

# Tokenize text using the DistilBertTokenizer.
tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
encodings = tokenizer(list(data['text']), padding=True, truncation=True, return_tensors='pt')

# Prepare labels.
labels = torch.tensor(data['label'].values).float().unsqueeze(1)

# Create a custom Dataset class.
class YouTubeCommentDataset(Dataset):
    def __init__(self, encodings, metadata, labels):
        self.encodings = encodings
        self.metadata = metadata
        self.labels = labels

    def __getitem__(self, idx):
        return {
            'input_ids': self.encodings['input_ids'][idx],
            'attention_mask': self.encodings['attention_mask'][idx],
            'metadata': self.metadata[idx],
            'label': self.labels[idx]
        }

    def __len__(self):
        return len(self.labels)

dataset = YouTubeCommentDataset(encodings, meta_tensor, labels)
loader = DataLoader(dataset, batch_size=2, shuffle=True)

# Initialize your BERT-based model.
model = BERTWithMetadata(metadata_dim=meta_tensor.shape[1])
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

# Set up loss function and optimizer.
criterion = nn.BCELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=2e-5)

# Training loop (1 epoch for demonstration).
xount = 0
epochs = 5

model.train()
for epoch in range(epochs):
    print(f"Epoch {epoch+1}/{epochs}")
    for batch in tqdm(loader, desc="Training"):
        xount += 1
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        metadata = batch['metadata'].to(device)
        labels_batch = batch['label'].to(device)

        optimizer.zero_grad()
        outputs = model(input_ids, attention_mask, metadata)
        loss = criterion(outputs, labels_batch)
        loss.backward()
        optimizer.step()

    print(xount, f"Loss: {loss.item():.4f}")


# Set the model to training mode
# model.train()

# # Use tqdm to wrap the DataLoader so you see progress bar
# for batch in tqdm(loader, desc="Training"):
#     # Move data to the appropriate device
#     input_ids = batch['input_ids'].to(device)
#     attention_mask = batch['attention_mask'].to(device)
#     metadata = batch['metadata'].to(device)
#     labels_batch = batch['label'].to(device)

#     optimizer.zero_grad()           # Reset gradients
#     outputs = model(input_ids, attention_mask, metadata)
#     loss = criterion(outputs, labels_batch)
#     loss.backward()                 # Backpropagation
#     optimizer.step()                # Update model parameters
    
#     print(f"\nLoss: {loss.item():.4f}")