import openai
import requests
import time
from config import PROVIDER_CONFIGS

def fetch_image_models_for_provider(provider, api_key):
    """Dynamically fetches image generation models with smarter filtering."""
    if not api_key: return []
    if provider == "anthropic": return []
        
    try:
        if not openai: raise Exception("OpenAI SDK not installed")
        config = PROVIDER_CONFIGS.get(provider)
        if not config or not config.get("base_url"):
            raise Exception(f"No base URL configured for provider: {provider}")
            
        client = openai.OpenAI(api_key=api_key, base_url=config["base_url"])
        models = client.models.list()
        
        image_keywords = [
            'dall-e', 'imagen', 'wanx', 'wan2', 'flux', 'sdxl', 'stable-diffusion', 
            'kolors', 'ideogram', 'midjourney', 'text2image', 'image-synthesis', 'z-image'
        ]
        
        known_working = {
            "qwen": ["wanx-v1", "wanx2.1-t2i-turbo", "wanx2.1-t2i-plus", "flux-schnell", "flux-dev", "z-image-turbo"],
            "openai": ["dall-e-3", "dall-e-2"],
            "gemini": ["imagen-3.0-generate-001", "imagen-3.0-fast-generate-001"]
        }
        
        img_models = []
        api_model_ids = [str(m.id).lower() for m in models.data] if hasattr(models, 'data') else []
        
        if provider in known_working:
            for known in known_working[provider]:
                if known.lower() in api_model_ids:
                    img_models.append(known)
        
        if hasattr(models, 'data'):
            for m in models.data:
                model_id = str(m.id).lower()
                if model_id not in [im.lower() for im in img_models]:
                    if any(kw in model_id for kw in image_keywords):
                        img_models.append(m.id)
                        
        return sorted(list(set(img_models)), reverse=True)
    except Exception as e:
        print(f"Image fetch error for {provider}: {e}")
        return []

def generate_image(prompt, user_cfg):
    img_provider = user_cfg.get("image_provider", "openai")
    img_key = user_cfg.get(f"{img_provider}_key") or user_cfg.get("openai_key")
    img_model = user_cfg.get("image_model", "")
    
    if not img_key or not img_model:
        print("Image Gen skipped: missing key or model")
        return None
        
    try:
        config = PROVIDER_CONFIGS.get(img_provider, PROVIDER_CONFIGS["openai"])
        base_url = config["base_url"]
        
        # ==========================================
        # TIER 1: OpenAI Compatible Endpoint
        # (Works for OpenAI, Gemini, DeepSeek, and SOME Qwen models)
        # ==========================================
        try:
            if openai:
                client = openai.OpenAI(api_key=img_key, base_url=base_url)
                res_img = client.images.generate(model=img_model, prompt=prompt, size="1024x1024", n=1)
                url = res_img.data[0].url
                if url:
                    print(f"✅ Image generated via Compatible API ({img_model})")
                    return url
        except Exception as e:
            print(f"⚠️ Compatible endpoint failed for {img_model}: {e}. Trying Qwen native fallbacks...")

        # ==========================================
        # QWEN SPECIFIC FALLBACKS (Tiers 2 & 3)
        # ==========================================
        if img_provider == "qwen":
            native_base = "https://dashscope-intl.aliyuncs.com/api/v1"
            headers = {
                "Authorization": f"Bearer {img_key}",
                "Content-Type": "application/json"
            }
            
            # TIER 2: Native Multimodal (Synchronous)
            try:
                print(f"🔄 Trying native multimodal endpoint for {img_model}...")
                url_mm = f"{native_base}/services/aigc/multimodal-generation/generation"
                payload_mm = {
                    "model": img_model,
                    "input": {
                        "messages": [{"role": "user", "content": [{"text": prompt}]}]
                    },
                    "parameters": {"size": "1024*1024"} # Note the asterisk for native API
                }
                res_mm = requests.post(url_mm, headers=headers, json=payload_mm, timeout=60)
                if res_mm.status_code == 200:
                    result = res_mm.json()
                    choices = result.get("output", {}).get("choices", [])
                    if choices:
                        content = choices[0].get("message", {}).get("content", [])
                        for item in content:
                            if "image" in item:
                                print(f"✅ Image generated via Native Multimodal API ({img_model})")
                                return item["image"]
            except Exception as e:
                print(f"⚠️ Native multimodal failed: {e}")

            # TIER 3: Native Async Text2Image
            try:
                print(f"🔄 Trying native async text2image endpoint for {img_model}...")
                url_async = f"{native_base}/services/aigc/text2image/image-synthesis"
                headers_async = headers.copy()
                headers_async["X-DashScope-Async"] = "enable"
                
                payload_async = {
                    "model": img_model,
                    "input": {"prompt": prompt},
                    "parameters": {"size": "1024*1024", "n": 1}
                }
                res_async = requests.post(url_async, headers=headers_async, json=payload_async, timeout=30)
                if res_async.status_code == 200:
                    task_data = res_async.json()
                    task_id = task_data.get("output", {}).get("task_id")
                    if task_id:
                        print(f"📌 Task submitted: {task_id}. Polling...")
                        task_url = f"{native_base}/tasks/{task_id}"
                        # Poll for up to 60 seconds
                        for _ in range(20): 
                            time.sleep(3)
                            task_res = requests.get(task_url, headers=headers, timeout=10)
                            if task_res.status_code == 200:
                                status_data = task_res.json()
                                status = status_data.get("output", {}).get("task_status")
                                if status == "SUCCEEDED":
                                    url = status_data["output"]["results"][0]["url"]
                                    print(f"✅ Image generated via Native Async API ({img_model})")
                                    return url
                                elif status in ["FAILED", "CANCELED"]:
                                    print(f"❌ Task failed: {status_data['output'].get('message')}")
                                    break
            except Exception as e:
                print(f"⚠️ Native async failed: {e}")

        return None
        
    except Exception as e:
        print(f"❌ Image Gen Error for {img_provider} ({img_model}): {e}")
        return None