import torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader
from Model_RNN import (
    build_vocabulary, clean_text, extract_features, CommentDataset,
    BotCommentClassifier, MAX_LEN, feature_names
)
from Trained_bert import fetch_api_comments, save_plot_to_base64, youtube_api_request

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Inference function
def run_rnn_inference_on_video(video_id, max_results=5000):
    # Get video title
    try:
        video_response = youtube_api_request("videos", {"part": "snippet", "id": video_id})
        items = video_response.get('items', [])
        video_title = items[0]['snippet']['title'] if items else "Unknown Title"
    except Exception as e:
        print(f"Error fetching video info: {e}")
        video_title = "Unknown Title"

    # Fetch and clean data
    df = fetch_api_comments(video_id, max_results)
    df['CONTENT'] = df['text'].apply(clean_text)

    # Build vocab based on current input (for tokenization only)
    vocab = build_vocabulary(df)

    # Load the checkpoint to get the correct vocab size for the embedding
    checkpoint = torch.load("best_RNN_model.pth", map_location=device)
    vocab_size = checkpoint['embedding.weight'].shape[0]

    # Prepare features
    features = df['CONTENT'].apply(extract_features)
    for i, name in enumerate(feature_names):
        df[name] = [f[i] for f in features]

    # Initialize and load model
    model = BotCommentClassifier(
        vocab_size=vocab_size,
        embedding_dim=200,
        hidden_dim=256,
        num_features=len(feature_names),
        dropout_rate=0.3
    )
    model.load_state_dict(checkpoint)
    model.to(device)
    model.eval()

    # Prepare dataset
    dataset = CommentDataset(df, vocab, MAX_LEN, feature_names)
    loader = DataLoader(dataset, batch_size=32, shuffle=False)

    # Predict
    all_preds = []
    with torch.no_grad():
        for batch in loader:
            text = batch['text'].to(device)
            features = batch['features'].to(device) if batch['features'] is not None else None
            outputs = model(text, features)
            probs = torch.softmax(outputs, dim=1)
            preds = torch.argmax(probs, dim=1)
            all_preds.extend(preds.cpu().numpy())

    df['predicted_label'] = all_preds
    label_counts = df['predicted_label'].value_counts().sort_index()

    # Plot
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(label_counts.index.astype(str), label_counts.values, color=['green', 'red'])
    ax.set_xlabel("Predicted Label (0 = non-bot, 1 = bot)")
    ax.set_ylabel("Number of Comments")
    ax.set_title("Distribution of Predicted Labels (RNN)")
    plt.tight_layout()
    label_plot_base64 = save_plot_to_base64(fig)
    plt.close(fig)

    # Build enriched comments array
    comments = []
    for idx, row in df.iterrows():
        comment_obj = {
            'id': str(idx),
            'text': row.get('text', row.get('CONTENT', '')),
            'modelResults': {
                'rnnModel': {
                    'isBot': bool(row['predicted_label']),
                    'confidence': 1.0,  # Placeholder, update if you have probability
                    'reason': ''  # Optionally add explanation if available
                }
            },
            'snippet': row.get('snippet', None)
        }
        comments.append(comment_obj)

    return {
        "video_title": video_title,
        "total": int(len(df)),
        "non_bots": int(label_counts.get(0, 0)),
        "bots": int(label_counts.get(1, 0)),
        "label_plot": label_plot_base64,
        "conf_matrix_plot": None,
        "comments": comments
    }