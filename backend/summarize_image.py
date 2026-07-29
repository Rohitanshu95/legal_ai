import os
import sys
from PIL import Image

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from app.core.config import get_settings
from google import genai
from google.genai import types

settings = get_settings()

def summarize_image(image_path: str):
    print(f"Summarizing image: {image_path}")
    api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    
    client = genai.Client(api_key=api_key)
    
    with open(image_path, "rb") as img_file:
        image_bytes = img_file.read()
        
    prompt = "Please summarize the contents of this image. If it's a document, describe what it is about and extract the main points. Also mention if there is any Odia text visible."
    
    try:
        resp = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=[
                prompt,
                genai.types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
            ]
        )
        print("\n--- GEMINI SUMMARY ---")
        with open("summary_output.txt", "w", encoding="utf-8") as f:
            f.write(resp.text)
        print("Summary written to summary_output.txt")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    image_path = r"c:\Users\rohitanshu.dhar\Desktop\projects\01_legal_ai\page-07-5034183.jpg"
    summarize_image(image_path)
