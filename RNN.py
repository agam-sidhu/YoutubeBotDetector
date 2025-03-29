import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split
import pandas as pd
import numpy as np
import re
from collections import Counter

# Load the dataset
df = pd.read_csv('data/Youtube Spam Dataset/Youtube-Spam-Dataset.csv')

# Define a function to clean the text
def clean_text(text):
    text = re.sub(r'http\S+', '', text)  # Remove URLs
    text = re.sub(r'\W', ' ', text)  # Remove non-word characters
    text = text.strip()
    return text

# Clean the text data
df['CONTENT'] = df['CONTENT'].apply(clean_text)

# Tokenize the text
def tokenize_text(text):
    return text.split()

# Create a vocabulary
all_tokens = []
for text in df['CONTENT']:
    tokens = tokenize_text(text)
    all_tokens.extend(tokens)

vocab = Counter(all_tokens)
vocab = {word: idx for idx, (word, _) in enumerate(vocab.most_common())}

# Create a dataset class
class CommentDataset(Dataset):
    def __init__(self, df, vocab, max_len):
        self.df = df
        self.vocab = vocab
        self.max_len = max_len

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        text = self.df.iloc[idx, 3]
        label = self.df.iloc[idx, 5]

        # Tokenize and convert to tensor
        tokens = tokenize_text(text)
        tokens = [self.vocab.get(token, 0) for token in tokens]  # Use 0 for unknown tokens
        tokens = tokens[:self.max_len]  # Truncate if necessary
        tokens += [0] * (self.max_len - len(tokens))  # Pad if necessary

        return {
            'text': torch.tensor(tokens),
            'label': torch.tensor(label, dtype=torch.long)
        }

# Create dataset and data loader
dataset = CommentDataset(df, vocab, max_len=100)
# batch_size = 32
# data_loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

# Create dataset and data loader
dataset = CommentDataset(df, vocab, max_len=100)
batch_size = 32

# Split datasets
dataset_len = len(dataset)
train_size = int(0.8 * dataset_len)
test_size = dataset_len - train_size
train_dataset, test_dataset = random_split(dataset, [train_size, test_size])

# Create data loader
train_data_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, drop_last=True)
test_data_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=True, drop_last=True)

# Define the RNN model
class BotCommentClassifier(nn.Module):
    def __init__(self, vocab_size, embedding_dim, hidden_dim, output_dim):
        super(BotCommentClassifier, self).__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        self.lstm = nn.LSTM(embedding_dim, hidden_dim, num_layers=1, bidirectional=True)
        self.fc = nn.Linear(hidden_dim * 2, output_dim)

    def forward(self, text):
        embedded = self.embedding(text)
        output, _ = self.lstm(embedded)
        output = output[:, -1, :]  # Use the last hidden state
        output = self.fc(output)
        return output

# Initialize the model, optimizer, and loss function
vocab_size = len(vocab) + 1  # +1 for padding token
model = BotCommentClassifier(vocab_size, embedding_dim=100, hidden_dim=128, output_dim=2)
optimizer = optim.Adam(model.parameters(), lr=0.001)
criterion = nn.CrossEntropyLoss()

# Train the model
# Set device
if torch.backends.mps.is_available():
    device = torch.device("mps")    # Mac GPU
elif torch.cuda.is_available():
    device = torch.device("cuda")   # NVIDIA GPU
else:
    device = torch.device("cpu")    # CPU fallback
print(f"Using device: {device}")
model.to(device)

for epoch in range(5):  # Train for 5 epochs
    model.train()
    total_loss = 0
    correct = 0
    total = 0

    for batch in train_data_loader:
        text = batch['text'].to(device)
        labels = batch['label'].to(device)

        optimizer.zero_grad()

        outputs = model(text)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()
        _, predicted = torch.max(outputs, dim=1)
        correct += (predicted == labels).sum().item()
        total += labels.size(0)

    accuracy = correct / total
    print(f'Epoch {epoch+1}, Loss: {total_loss / len(train_data_loader)}, Accuracy: {accuracy:.4f}')

# Evaluate the model
model.eval()
test_correct = 0
test_total = 0

with torch.no_grad():
    for batch in test_data_loader:
        text = batch['text'].to(device)
        labels = batch['label'].to(device)

        outputs = model(text)
        _, predicted = torch.max(outputs, dim=1)
        test_correct += (predicted == labels).sum().item()
        test_total += labels.size(0)

test_accuracy = test_correct / test_total
print(f'Test Accuracy: {test_accuracy:.4f}')
