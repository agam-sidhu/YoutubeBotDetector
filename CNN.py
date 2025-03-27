
import csv
import numpy
import torch

import dataset

class CNN(torch.nn.Module):
    """
    CNN model to test.
    """

    def __init__(self):
        super(CNN, self).__init__()

        self.linear1 = torch.nn.Linear(100, 200)
        self.activation = torch.nn.ReLU()
        self.linear2 = torch.nn.Linear(200, 10)
        self.softmax = torch.nn.Softmax()

    def forward(self, x):
        x = self.linear1(x)
        x = self.activation(x)
        x = self.linear2(x)
        x = self.softmax(x)
        return x

if __name__ == "__main__":
    model = CNN() 

