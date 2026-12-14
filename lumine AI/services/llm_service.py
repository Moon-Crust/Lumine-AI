import openai
import anthropic
import requests
import re
from config import PROVIDER_CONFIGS

def format_messages_for_api(full_history, current_bot_name=None):
    messages = []
    for msg in full_history:
        role = msg.get('role', 'user')
        if role == 'system': continue
        content = msg.get('content', '')
        name = msg.get('name')
        
        if role == 'assistant' and name: 
            content = f"[{name}]: {content}"
            
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += "\n\n" + content
        else:
            messages.append({"role": role, "content": content})
            
    if messages and messages[0]["role"] == "assistant":
        messages.insert(0, {"role": "user", "content": "(Start of conversation)"})
        
    if current_bot_name:
        cue = f"(Now it is {current_bot_name}'s turn to speak. {current_bot_name}, please reply in character.)"
        if not messages:
            messages.append({"role": "user", "content": cue})
        elif messages[-1]["role"] == "user":
            messages[-1]["content"] += "\n\n" + cue
        else:
            messages.append({"role": "user", "content": cue})
    else:
        if not messages or messages[-1]["role"] != "user":
            messages.append({"role": "user", "content": "(Please reply)"})
            
    return messages

def fetch_models_for_provider(provider, api_key):
    if not api_key: return []
    try:
        if provider == "anthropic":
            if not anthropic: raise Exception("Anthropic SDK not installed")
            headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
            res = requests.get("https://api.anthropic.com/v1/models", headers=headers)
            if res.status_code == 200:
                return sorted([m['id'] for m in res.json().get('data', [])], reverse=True)
            raise Exception(f"HTTP {res.status_code}")
        else:
            if not openai: raise Exception("OpenAI SDK not installed")
            config = PROVIDER_CONFIGS.get(provider)
            client = openai.OpenAI(api_key=api_key, base_url=config["base_url"])
            models = client.models.list()
            return sorted([m.id for m in models.data], reverse=True)
    except Exception as e:
        raise e

def get_completion(provider, api_key, model_name, system_prompt, history, user_msg, current_bot_name=None):
    try:
        full_history = list(history)
        if user_msg:
            full_history.append({"role": "user", "content": user_msg})
            
        messages = format_messages_for_api(full_history, current_bot_name)
        
        if provider == "anthropic":
            if not anthropic: return "Error: Anthropic SDK missing"
            client = anthropic.Anthropic(api_key=api_key)
            response = client.messages.create(model=model_name, system=system_prompt, messages=messages, max_tokens=1024)
            return response.content[0].text
        else:
            if not openai: return "Error: OpenAI SDK missing"
            config = PROVIDER_CONFIGS.get(provider)
            client = openai.OpenAI(api_key=api_key, base_url=config["base_url"])
            sys_msg = [{"role": "system", "content": system_prompt}]
            response = client.chat.completions.create(model=model_name, messages=sys_msg + messages)
            return response.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"