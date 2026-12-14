from flask import Blueprint, request, jsonify
from utils import get_session_id, db_lock
from models import load_json, save_json, get_user_file, GROUPS_FILE_TEMPLATE, CHATS_FILE_TEMPLATE
import uuid

group_bp = Blueprint('group_bp', __name__)

@group_bp.route('/api/groups', methods=['GET'])
def list_groups(): 
    session_id = get_session_id()
    groups = load_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), {})
    return jsonify(list(groups.values()))

@group_bp.route('/api/create_group', methods=['POST'])
def create_group():
    session_id = get_session_id()
    data = request.json
    name = data.get('name')
    members = data.get('members')
    greeting = data.get('greeting', '') # NEW: Group Greeting Feature
    if not name or not members or len(members) < 2:
        return jsonify({"error": "Name and at least 2 members required"}), 400
        
    groups = load_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), {})
    group_id = str(uuid.uuid4())
    groups[group_id] = {"id": group_id, "name": name, "members": members, "greeting": greeting}
    save_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), groups)
    return jsonify({"status": "success", "group_id": group_id})

@group_bp.route('/api/delete_group', methods=['POST'])
def delete_group():
    session_id = get_session_id()
    data = request.json
    group_id = data.get('id')
    with db_lock:
        groups = load_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), {})
        if group_id in groups:
            del groups[group_id]
            save_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), groups)
        chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
        if group_id in chats:
            del chats[group_id]
            save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats)
    return jsonify({"status": "success"})