"""Test newer Gemini models to find which one works for generation."""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY", "")
from google import genai
client = genai.Client(api_key=api_key)

# Test newer models for text generation
models_to_test = [
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3-flash-preview",
    "gemini-3-pro-preview",
    "gemini-2.5-flash-lite",
]

for model_name in models_to_test:
    print(f"\nTesting: {model_name}")
    try:
        response = client.models.generate_content(
            model=model_name,
            contents="Say hello in Odia language. Just one sentence."
        )
        print(f"  ✅ SUCCESS: {response.text.strip()[:100]}")
    except Exception as e:
        err_msg = str(e)[:120]
        print(f"  ❌ FAILED: {err_msg}")

# Test image with working model
print("\n\n=== Image OCR Test ===")
# Create a simple test - use the media image from artifact
test_image_path = r"C:\Users\rohitanshu.dhar\.gemini\antigravity-ide\brain\2dac305c-6bfc-47a9-8556-8cbdb4d81837\media__1785223596215.jpg"
if os.path.exists(test_image_path):
    with open(test_image_path, "rb") as f:
        image_bytes = f.read()
    
    for model_name in ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-2.5-flash-lite"]:
        print(f"\nImage OCR with {model_name}:")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    "Transcribe all Odia text in this image. Output ONLY the transcribed text.",
                    genai.types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
                ]
            )
            print(f"  ✅ SUCCESS: {response.text.strip()[:200]}")
            break  # Stop on first success
        except Exception as e:
            print(f"  ❌ FAILED: {str(e)[:120]}")
else:
    print(f"  Test image not found: {test_image_path}")
