
import kagglehub
import csv
import numpy


def get_data_path() -> str:
    return kagglehub.dataset_download("ahsenwaheed/youtube-comments-spam-dataset")

def read_file(path:str):
    with open(path, 'r') as file:
        csv_reader = csv.reader(file)
        for row in csv_reader:
            print(row)    

if __name__ == "__main__":
    
    DATA_PATH = get_data_path()
    DATASET_NAME = "Youtube-Spam-Dataset.csv"
    print(f'data path = {DATA_PATH}')   

    read_file(DATA_PATH + "/" + DATASET_NAME) 
