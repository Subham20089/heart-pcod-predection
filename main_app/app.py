import sys, os
from flask import Flask, render_template

# Ensure parent folder is in path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# ✅ Import blueprints from sub-apps
from chatboat_app.app import chatboat_blueprint
from heart_app.app import heart_blueprint
from pcod_app.app import pcod_blueprint

def create_app():
    app = Flask(__name__)

    # Register Blueprints with URL prefixes
    app.register_blueprint(chatboat_blueprint, url_prefix="/chatbot")
    app.register_blueprint(heart_blueprint, url_prefix="/heart")
    app.register_blueprint(pcod_blueprint, url_prefix="/pcod")

    # Home page route
    @app.route("/")
    def home():
        return render_template("index.html")

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
