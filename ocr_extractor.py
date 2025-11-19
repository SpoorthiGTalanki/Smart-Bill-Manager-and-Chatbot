import easyocr
import numpy as np
from PIL import Image
import io

reader = easyocr.Reader(['en'], gpu=False)

def extract_text_from_image(image_bytes):
    """Extract text from image bytes using EasyOCR"""
    image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    result = reader.readtext(np.array(image), detail=0)
    full_text = " ".join(result)
    return full_text
