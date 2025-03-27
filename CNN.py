
import csv
import numpy

import dataset

def read_file(path:str):
    with open(path, 'r') as file:
        csv_reader = csv.reader(file)
        for row in csv_reader:
            print(row)    

if __name__ == "__main__":
    
    read_file(dataset.DATA_PATH + "/" + dataset.DATASET_NAME) 
