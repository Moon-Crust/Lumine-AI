from flask import Blueprint, request, jsonify
from utils import get_session_id, db_lock
from models import load_json, save_json, get_user_file, CHARS_FILE_TEMPLATE, CHATS_FILE_TEMPLATE, CharacterCard

character_bp = Blueprint('character_bp', __name__)

@character_bp.route('/api/characters', methods=['GET'])
def list_characters(): 
    session_id = get_session_id()
    chars = load_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), [])
    return jsonify(chars)

@character_bp.route('/api/create_character', methods=['POST'])
def create_character():
    session_id = get_session_id()
    data = request.json
    chars = load_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), [])
    new_char = CharacterCard(**data).to_dict()
    chars.append(new_char)
    save_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), chars)
    return jsonify({"status": "success", "id": new_char['id']})

@character_bp.route('/api/delete_character', methods=['POST'])
def delete_character():
    session_id = get_session_id()
    data = request.json
    char_id = data.get('id')
    with db_lock:
        chars = load_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), [])
        chars = [c for c in chars if c.get('id') != char_id]
        save_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), chars)
        chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
        if char_id in chats:
            del chats[char_id]
            save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)
    return jsonify({"status": "success"})