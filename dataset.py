
import kagglehub

"""
This file gets the info on the dataset.
"""

def get_data_path() -> str:
    return kagglehub.dataset_download("ahsenwaheed/youtube-comments-spam-dataset")


def read_file(path:str):
    with open(path, 'r') as file:
        csv_reader = csv.reader(file)
        for row in csv_reader:
            print(row)   

def parse_file(path:str):
    with open(path, 'r') as file:
        csv_reader = csv.reader(file)
        # todo: parse out the file into an array/matrix/whatever  


DATA_PATH = get_data_path()
DATASET_NAME = "Youtube-Spam-Dataset.csv"
   
