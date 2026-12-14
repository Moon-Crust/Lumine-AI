from flask import Blueprint, request, jsonify
from utils import get_session_id
from models import load_json, save_json, get_user_file, CONFIG_FILE_TEMPLATE
from services.llm_service import fetch_models_for_provider
from services.image_service import fetch_image_models_for_provider

config_bp = Blueprint('config_bp', __name__)

@config_bp.route('/api/config', methods=['GET'])
def get_config():
    session_id = get_session_id()
    cfg = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {
        "openai_key": "", "anthropic_key": "", "gemini_key": "", "deepseek_key": "", "qwen_key": "",
        "default_provider": "openai", "default_model": "",
        "user_name": "", "user_persona": "",
        "narrative_gen_enabled": False, "image_provider": "openai", "image_model": ""
    })
    return jsonify(cfg)

@config_bp.route('/api/config', methods=['POST'])
def update_config():
    session_id = get_session_id()
    current_cfg = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {})
    current_cfg.update(request.json)
    save_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), current_cfg)
    return jsonify({"status": "success"})

@config_bp.route('/api/set_model', methods=['POST'])
def set_model():
    session_id = get_session_id()
    data = request.json
    provider = data.get('provider')
    model = data.get('model')
    if not provider or not model: return jsonify({"error": "Provider and model are required"}), 400
    
    current_cfg = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {})
    current_cfg['default_provider'] = provider
    current_cfg['default_model'] = model
    save_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), current_cfg)
    return jsonify({"status": "success", "provider": provider, "model": model})

@config_bp.route('/api/fetch_models', methods=['POST'])
def fetch_models():
    data = request.json
    try:
        models = fetch_models_for_provider(data['provider'], data['api_key'])
        return jsonify({"models": models})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@config_bp.route('/api/fetch_image_models', methods=['POST'])
def fetch_image_models():
    data = request.json
    try:
        models = fetch_image_models_for_provider(data['provider'], data['api_key'])
        return jsonify({"models": models})
    except Exception as e:
        return jsonify({"error": str(e)}), 400