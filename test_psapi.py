import photoshopapi as psapi
import numpy as np
import os

def test():
    width, height = 100, 100
    doc = psapi.LayeredFile_8bit(psapi.enum.ColorMode.rgb, width, height)
    
    # Create 4 channels (RGBA)
    r = np.full((height, width), 255, dtype=np.uint8)
    g = np.zeros((height, width), dtype=np.uint8)
    b = np.zeros((height, width), dtype=np.uint8)
    a = np.full((height, width), 255, dtype=np.uint8)
    
    data = np.stack([r, g, b, a]) # Shape (4, 100, 100)
    
    layer = psapi.ImageLayer_8bit(data, "Test Layer", width=width, height=height)
    doc.add_layer(layer)
    
    doc.write("test_output.psd")
    print("Test passed")

if __name__ == "__main__":
    test()
