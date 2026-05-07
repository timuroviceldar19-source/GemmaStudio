import os
import json
import urllib.request
import urllib.error
import base64
from studio.config import get_config_value

class ImageGenerationError(Exception):
    pass

def generate_image_with_together(prompt):
    api_key = get_config_value("TOGETHER_API_KEY")
    if not api_key:
        raise ImageGenerationError("TOGETHER_API_KEY is not set.")

    # Enhance the prompt to discourage text, since models often generate gibberish
    # Scrub specific problem words out first
    clean_prompt = prompt.replace("infographic", "visual diagram").replace("Infographic", "Visual diagram").replace("typography", "clean shapes")
    
    enhanced_prompt = f"{clean_prompt}, high quality, visual illustration, clean design, NO TEXT, no words, no letters, no typography"

    url = "https://api.together.xyz/v1/images/generations"

    payload = {
        "model": "black-forest-labs/FLUX.1-schnell",
        "prompt": enhanced_prompt,
        "width": 1024,
        "height": 1024,        "steps": 4,
        "n": 1,
        "response_format": "b64_json"
    }

    data = json.dumps(payload).encode('utf-8')
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    req = urllib.request.Request(url, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            response_data = json.loads(response.read().decode('utf-8'))
            if 'data' in response_data and len(response_data['data']) > 0:
                b64_image = response_data['data'][0].get('b64_json')
                if b64_image:
                    return base64.b64decode(b64_image)
            raise ImageGenerationError("No image data returned from API.")
    except urllib.error.URLError as e:
        error_message = str(e)
        if hasattr(e, 'read'):
            try:
                error_body = e.read().decode('utf-8')
                parsed_error = json.loads(error_body)
                if 'error' in parsed_error and 'message' in parsed_error['error']:
                    error_message = parsed_error['error']['message']
            except:
                pass
        raise ImageGenerationError(f"Together AI API error: {error_message}")
    except Exception as e:
         raise ImageGenerationError(f"Unexpected error during image generation: {str(e)}")
