
import kagglehub

def get_data_path() -> str:
    return kagglehub.dataset_download("ahsenwaheed/youtube-comments-spam-dataset")


DATA_PATH = get_data_path()
DATASET_NAME = "Youtube-Spam-Dataset.csv"
   
