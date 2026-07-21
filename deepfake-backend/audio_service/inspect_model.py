import torch

# Path to your model
MODEL_A_PATH = "models/best_model_A.pth"

print(f"--- Loading model weights from: {MODEL_A_PATH} ---")

# Load the weights dictionary from the file
state_dict = torch.load(MODEL_A_PATH, map_location=torch.device('cpu'))

print(f"--- Successfully loaded file. Printing all layer names (keys): ---")

# Print all the layer names
for key in state_dict.keys():
    print(key)

print(f"--- Finished. ---")