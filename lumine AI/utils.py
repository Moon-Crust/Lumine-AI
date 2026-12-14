from flask import request
import uuid
import threading

# Shared in-memory database for background jobs & thread lock
jobs_db = {}
db_lock = threading.Lock()

def get_session_id():
    session_id = request.cookies.get('lumina_session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
    return session_id

def set_session_cookie(response, session_id):
    response.set_cookie('lumina_session_id', session_id, max_age=60*60*24*365*10)
    return response