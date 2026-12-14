PROVIDER_CONFIGS = {
    "openai": {"base_url": "https://api.openai.com/v1", "name": "OpenAI"},
    "anthropic": {"base_url": None, "name": "Anthropic"},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "name": "Gemini"},
    "deepseek": {"base_url": "https://api.deepseek.com/v1", "name": "DeepSeek"},
    "qwen": {"base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/", "name": "Qwen"}
}

CHARS_FILE_TEMPLATE = "characters.json" 
CHATS_FILE_TEMPLATE = "chats_{session_id}.json"
GROUPS_FILE_TEMPLATE = "groups_{session_id}.json"
CONFIG_FILE_TEMPLATE = "config_{session_id}.json"