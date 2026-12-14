import json
import os
import uuid
from config import *

# ==========================================
# 1. DATA DIRECTORY MANAGEMENT
# ==========================================
# Define the dedicated folder for all JSON data
DATA_DIR = 'data'

# Automatically create the folder if it doesn't exist on startup
os.makedirs(DATA_DIR, exist_ok=True)

def get_user_file(template, session_id):
    # Format the filename, then join it with the 'data' folder path
    filename = template.format(session_id=session_id)
    return os.path.join(DATA_DIR, filename)

# ==========================================
# 2. JSON PERSISTENCE (With UTF-8 Fix)
# ==========================================
def load_json(filepath, default):
    if os.path.exists(filepath):
        try:
            # Added utf-8 encoding to safely handle emojis and special characters
            with open(filepath, 'r', encoding='utf-8') as f: 
                return json.load(f)
        except Exception: 
            return default
    return default

def save_json(filepath, data):
    # Added utf-8 encoding and ensure_ascii=False so emojis save properly
    with open(filepath, 'w', encoding='utf-8') as f: 
        json.dump(data, f, indent=4, ensure_ascii=False)

# ==========================================
# 3. DATA MODELS
# ==========================================
class CharacterCard:
    def __init__(self, name, age, personality, appearance, backstory, greeting, image_url="", id=None):
        self.id = id or str(uuid.uuid4())
        self.name = name
        self.age = age
        self.personality = personality
        self.appearance = appearance
        self.backstory = backstory
        self.greeting = greeting
        self.image_url = image_url or f"https://api.dicebear.com/7.x/avataaars/svg?seed={name}"

    def to_dict(self):
        return {k: v for k, v in self.__dict__.items()}

    def get_system_prompt(self, is_group=False, other_bots=None):
        prompt = f"You are {self.name}, {self.age} years old. "
        prompt += f"Appearance: {self.appearance}. "
        prompt += f"Personality: {self.personality}. "
        prompt += f"Backstory: {self.backstory}. "
        if is_group and other_bots:
            prompt += f"You are with: {', '.join(other_bots)}. Interact with them naturally. never talk as another character. "
        prompt += "Stay strictly in character. Never break the fourth wall. Use actions in asterisks *like this*. "
        prompt += "Make an image based on narration on every dialogue. You MAY append an image generation prompt at the very end, middle, or top of your response in this exact format. must add : tag is anime, vibrant, masterpiece. : [IMG_PROMPT: <highly detailed visual description, lighting, style>]. Do NOT use this for casual dialogue or internal thoughts. Only use it when a visual representation would greatly enhance the narrative."
        return prompt