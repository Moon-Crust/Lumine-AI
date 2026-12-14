from flask import Flask, render_template, make_response
from utils import get_session_id, set_session_cookie
from routes.config_routes import config_bp
from routes.character_routes import character_bp
from routes.chat_routes import chat_bp
from routes.group_routes import group_bp
from routes.job_routes import job_bp

def create_app():
    app = Flask(__name__, template_folder='templates')

    @app.after_request
    def add_header(response):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'
        return response

    # Register Blueprints
    app.register_blueprint(config_bp)
    app.register_blueprint(character_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(group_bp)
    app.register_blueprint(job_bp)

    @app.route('/')
    def index(): 
        session_id = get_session_id()
        resp = make_response(render_template('index.html'))
        return set_session_cookie(resp, session_id)

    return app

app = create_app()

if __name__ == '__main__':
    app.run(threaded=True, debug=False,  host='0.0.0.0', port='80')
    