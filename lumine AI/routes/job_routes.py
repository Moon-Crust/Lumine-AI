from flask import Blueprint, request, jsonify
from utils import jobs_db, get_session_id, db_lock
from models import load_json, save_json, get_user_file, CONFIG_FILE_TEMPLATE, CHARS_FILE_TEMPLATE, CHATS_FILE_TEMPLATE, CharacterCard
from services.job_service import run_group_job, run_simple_chat_job
import threading
import uuid

job_bp = Blueprint('job_bp', __name__)

@job_bp.route('/api/start_job', methods=['POST'])
def start_job():
    session_id = get_session_id()
    data = request.json
    job_id = str(uuid.uuid4())
    job_type = data.get('type')
    
    jobs_db[job_id] = {"status": "running", "text": "", "error": None, "type": job_type}
    
    if job_type == 'group':
        jobs_db[job_id]["responses"] = []
        jobs_db[job_id]["current_bot"] = ""
        group_id = data.get('group_id')
        history = data.get('history', [])
        user_msg = data.get('message')
        provider = data.get('provider')
        model = data.get('model')
        
        user_cfg = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {})
        api_key = user_cfg.get(f"{provider}_key", "")
        
        thread = threading.Thread(target=run_group_job, args=(job_id, provider, api_key, model, group_id, history, user_msg, session_id))
        thread.start()
        
    else:
        chat_id = data.get('chat_id')
        char_id = data.get('char_id')
        provider = data.get('provider')
        model = data.get('model')
        history = data.get('history', [])
        user_msg = data.get('message')
        
        user_cfg = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {})
        api_key = user_cfg.get(f"{provider}_key", "")
        
        chars = load_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), [])
        characters_db = {c['id']: c for c in chars}
        
        char_dict = characters_db.get(char_id)
        char_name = char_dict['name'] if char_dict else "Assistant"
        
        sys_prompt = ""
        if char_dict:
            char_obj = CharacterCard(**char_dict)
            sys_prompt = char_obj.get_system_prompt()
            user_name = user_cfg.get("user_name", "")
            user_persona = user_cfg.get("user_persona", "")
            if user_name: sys_prompt += f"The user you are speaking to is named {user_name}. "
            if user_persona: sys_prompt += f"Their persona is: {user_persona}. "

        with db_lock:
            chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
            if chat_id not in chats: chats[chat_id] = {"messages": []}
            chats[chat_id]["messages"].append({"role": "user", "content": user_msg, "name": user_cfg.get("user_name", "User")})
            save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)

        thread = threading.Thread(target=run_simple_chat_job, args=(job_id, provider, api_key, model, sys_prompt, history, user_msg, chat_id, char_name, session_id, user_cfg))
        thread.start()
        
    return jsonify({"job_id": job_id})

@job_bp.route('/api/job_status/<job_id>')
def job_status(job_id):
    job = jobs_db.get(job_id)
    if not job: return jsonify({"status": "not_found"}), 404
    return jsonify(job)