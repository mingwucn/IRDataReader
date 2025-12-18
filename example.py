import numpy as np
import os
import cv2
import pandas as pd
from tqdm import tqdm

def interpolate(x):
    # Known points
    x1_prime, x2_prime = 24.5, 236.1
    x1, x2 = 24.64407183, 236.1617513
    
    # Linear interpolation
    x_prime = x1_prime + ((x - x1) / (x2 - x1)) * (x2_prime - x1_prime)
    
    return x_prime

def get_temp_field(file_path, frame, cali_file = "./cali.csv"):
    reader = cv2.VideoCapture(file_path)
    reader.set(cv2.CAP_PROP_FORMAT, -1)

    if not reader.isOpened():
        print("Error opening video file")

    num_frames = int(reader.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(reader.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(reader.get(cv2.CAP_PROP_FRAME_HEIGHT))

    reader.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ret, data = reader.read()
    img = data
    input_view = img.view(np.int16).reshape(height, width)[1:, :]

    cali_df_0 = pd.read_csv(f"{cali_file}",index_col=0,header=None,delimiter='\s+').iloc[:,0]
    input_cali_0 = np.around(np.array([interpolate(cali_df_0.loc[f'{i}']) for i in input_view.flatten()]).reshape(height-1,width),1)
    return input_cali_0, num_frames