from flask import Blueprint, request, jsonify
from utils import get_session_id, db_lock
from models import load_json, save_json, get_user_file, CHATS_FILE_TEMPLATE

chat_bp = Blueprint('chat_bp', __name__)

@chat_bp.route('/api/get_chat_history')
def get_chat_history():
    session_id = get_session_id()
    chat_id = request.args.get('chat_id')
    chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
    return jsonify({"messages": chats.get(chat_id, {}).get("messages", [])})

@chat_bp.route('/api/save_message', methods=['POST'])
def save_message():
    session_id = get_session_id()
    data = request.json
    chat_id = data.get('chat_id')
    with db_lock:
        chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
        if chat_id not in chats: chats[chat_id] = {"messages": []}
        msg_data = {"role": data['role'], "content": data['content'], "name": data.get('name')}
        if data.get('scene_image'): msg_data["scene_image"] = data['scene_image']
        chats[chat_id]["messages"].append(msg_data)
        save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)
    return jsonify({"status": "saved"})

@chat_bp.route('/api/clear_chat', methods=['POST'])
def clear_chat():
    session_id = get_session_id()
    data = request.json
    chat_id = data.get('chat_id')
    with db_lock:
        chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
        if chat_id in chats:
            chats[chat_id]["messages"] = []
            save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)
    return jsonify({"status": "cleared"})

# ==========================================
# NEW: TRUNCATE CHAT (For Edit & Regenerate)
# ==========================================
@chat_bp.route('/api/truncate_chat', methods=['POST'])
def truncate_chat():
    session_id = get_session_id()
    data = request.json
    chat_id = data.get('chat_id')
    index = data.get('index') # The index of the message being edited
    
    with db_lock:
        chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
        if chat_id in chats:
            # Keep only the messages BEFORE the edited message
            if index is not None and 0 <= index <= len(chats[chat_id]["messages"]):
                chats[chat_id]["messages"] = chats[chat_id]["messages"][:index]
            save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)
    return jsonify({"status": "truncated"})