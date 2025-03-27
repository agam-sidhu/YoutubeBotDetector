import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import DistilBertTokenizer
from sklearn.preprocessing import StandardScaler
from dotenv import load_dotenv
from bert_fusion_model import BERTWithMetadata

# 1. Load .env and API key
load_dotenv()
API_KEY = os.getenv("YOUTUBE_API_KEY")

# 2. Dummy Dataset (replace with real scraped + labeled data)
data = pd.DataFrame({
    'text': [
        'Click this link now!', 'Nice video!', 'Free crypto giveaway!', 'Sub for sub?', 'Love this content!'
    ],
    'like_count': [0, 5, 0, 1, 12],
    'hour': [3, 15, 2, 5, 20],
    'viewer_rating': [1, 0, 1, 1, 0],
    'emoji_count': [3, 0, 5, 1, 0],
    'has_link': [1, 0, 1, 0, 0],
    'label': [1, 0, 1, 1, 0]
})

# 3. Normalize metadata
meta_features = ['like_count', 'hour', 'viewer_rating', 'emoji_count', 'has_link']
scaler = StandardScaler()
meta_scaled = scaler.fit_transform(data[meta_features])
meta_tensor = torch.tensor(meta_scaled, dtype=torch.float)

# 4. Tokenize text
tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
encodings = tokenizer(list(data['text']), padding=True, truncation=True, return_tensors='pt')

# 5. Labels
labels = torch.tensor(data['label'].values).float().unsqueeze(1)

# 6. Create custom dataset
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

# 7. Initialize model
model = BERTWithMetadata(metadata_dim=meta_tensor.shape[1])
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

# 8. Training setup
criterion = nn.BCELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=2e-5)

# 9. Training loop (1 epoch for demo)
model.train()
for batch in loader:
    input_ids = batch['input_ids'].to(device)
    attention_mask = batch['attention_mask'].to(device)
    metadata = batch['metadata'].to(device)
    labels = batch['label'].to(device)

    optimizer.zero_grad()
    outputs = model(input_ids, attention_mask, metadata)
    loss = criterion(outputs, labels)
    loss.backward()
    optimizer.step()

    print(f"Loss: {loss.item():.4f}")
