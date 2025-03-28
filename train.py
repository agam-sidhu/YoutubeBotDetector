import json
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import DistilBertTokenizer
from transformers import AdamW
from sklearn.preprocessing import StandardScaler
from dotenv import load_dotenv
from bert import BERTWithMetadata
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors
from tqdm import tqdm
from datetime import datetime, timezone, timedelta
from sklearn.metrics import classification_report, accuracy_score, precision_score, recall_score, f1_score
import numpy as np

# Load environment variables (e.g., API keys)
load_dotenv()
YOUTUBE_API_KEY = os.getenv("API-KEY")  # Your YouTube API key
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

def heuristic_label(comment_dict):
    """
    Apply heuristic rules to determine a label for a comment.
    This example checks if spam keywords appear or if the comment has a link but zero likes.
    """
    text = comment_dict["text"].lower()
    spam_keywords = ["click", "subscribe", "free", "crypto", "giveaway", "bot"]
    if any(keyword in text for keyword in spam_keywords):
        return 1
    if comment_dict["has_link"] == 1 and comment_dict["like_count"] == 0:
        return 1
    return 0

def fetch_youtube_comments(video_id, max_results):
    """
    Fetch comments from a given YouTube video, check the age of the author’s channel,
    and write each parsed comment (with a bot label if the channel is less than a month old)
    to a txt file. Returns a pandas DataFrame of the comments.
    """
    youtube = googleapiclient.discovery.build(API_SERVICE_NAME, API_VERSION, developerKey="AIzaSyAiPecVj0SD41x480zXT-nTVSVtm3RY8rs")
    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        textFormat="plainText",
        maxResults=max_results,
        order="relevance"
    )
    response = request.execute()
    
    # Cache to avoid duplicate channel API calls.
    channel_cache = {}

    def is_new_channel(channel_id):
        """Return True if the channel was created less than 30 days ago."""
        if channel_id in channel_cache:
            return channel_cache[channel_id]
        try:
            channel_request = youtube.channels().list(
                part="snippet",
                id=channel_id
            )
            channel_response = channel_request.execute()
            if not channel_response.get("items"):
                result = False
            else:
                publishedAt = channel_response["items"][0]["snippet"]["publishedAt"]
                published_date = datetime.strptime(publishedAt, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                result = (now - published_date) < timedelta(days=30)
            channel_cache[channel_id] = result
            return result
        except Exception as e:
            print(f"Error fetching channel {channel_id}: {e}")
            channel_cache[channel_id] = False
            return False

    comments_data = []
    
    # Open the file in write mode.
    with open("comments.txt", "w", encoding="utf-8") as f:
        for item in tqdm(response.get("items", []), desc="Parsing Comments"):
            snippet = item['snippet']['topLevelComment']['snippet']
            text = snippet.get("textDisplay", "")
            like_count = snippet.get("likeCount", 0)
            
            # Placeholder values for additional metadata.
            published_at = snippet.get("publishedAt", "")  # New: Capture date & time the comment was posted.
            viewer_rating = 0     # Placeholder: requires additional logic.
            emoji_count = 0       # Placeholder: you could count emojis in text.
            has_link = 1 if "http" in text else 0
            # if is_new_channel == True: new_channel = 1
            
            # Extract the channel ID from the snippet.
            channel_info = snippet.get("authorChannelId", {})
            channel_id = channel_info.get("value")
            
            # Build the comment dictionary.
            comment_dict = {
                'text': text,
                'like_count': like_count,
                'hour': hour,
                'viewer_rating': viewer_rating,
                # 'emoji_count': emoji_count,
                'has_link': has_link,
                # 'new_channel': new_channel
                # 'label' will be set below.
            }
            
            # If we have a channel_id and it's a new channel (< 30 days old),
            # then mark it as a bot. Otherwise, use our heuristic.
            if channel_id and is_new_channel(channel_id):
                comment_dict['new_channel'] = 1
            # else:
            #     comment_dict['label'] = heuristic_label(comment_dict)
            
            comments_data.append(comment_dict)
            
            # Write the comment as formatted JSON to the file.
            f.write(json.dumps(comment_dict, indent=4))
            f.write("\n\n--- NEW COMMENT ---\n\n")
        
    return pd.DataFrame(comments_data)

# Fetch data from YouTube for a specific video.
video_id = "CH1XGdu-hzQ"  # Gandum style video
data = fetch_youtube_comments(video_id, max_results=800)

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
optimizer = Adamw(model.parameters(), lr=2e-5)

# Training loop
xount = 1
num_epochs = 5

model.train()
for epoch in range(num_epochs):
    print(xount, f"Epoch {epoch+1}/{num_epochs}")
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
        print(f"Batch Loss: {loss.item():.4f}")
    print("----- End of Epoch -----\n")


# Switch to evaluation mode
model.eval()

all_preds = []
all_labels = []

# Disable gradient calculations for inference
with torch.no_grad():
    for batch in loader:  # ideally a test or validation DataLoader
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        metadata = batch['metadata'].to(device)
        labels_batch = batch['label'].to(device)
        
        # Forward pass
        outputs = model(input_ids, attention_mask, metadata)
        
        # Convert outputs to binary predictions using a threshold (e.g., 0.5)
        preds = (outputs > 0.5).float()
        
        # Collect predictions and true labels
        all_preds.extend(preds.cpu().numpy())
        all_labels.extend(labels_batch.cpu().numpy())

# Convert lists to numpy arrays and reshape
all_preds = np.array(all_preds).reshape(-1)
all_labels = np.array(all_labels).reshape(-1)

# Compute and print various metrics
print("Accuracy:", accuracy_score(all_labels, all_preds))
print("Precision:", precision_score(all_labels, all_preds, zero_division=0))
print("Recall:", recall_score(all_labels, all_preds, zero_division=0))
print("F1 Score:", f1_score(all_labels, all_preds, zero_division=0))

# Print a detailed classification report
print("\nClassification Report:\n", classification_report(all_labels, all_preds, zero_division=0))