"""
Main Flask Application for Mochi
Unified entry point for all team blueprints, including Revision Games.
"""

import os
from flask import Flask, jsonify
from flask_cors import CORS
from auth_middleware import configure_auth
from neon_preview import configure_preview
from dotenv import load_dotenv


# ---------------------------------------------------------
# Import Team Blueprints 
# ---------------------------------------------------------

# 1. Dashboard & Core Student Management
from routes.routes import dashboard_bp, auth_bp
from routes.emergency_contacts import emergency_contacts_bp
from routes.medications import medications_bp
from routes.students import students_bp
from routes.classrooms import classrooms_bp  

# 2. Reinforced Learning Feature
from reinforcedLearningBackend import rl_bp

# 3. Visual Search Feature
from visualSearchBackend.services.config import get_config
from visualSearchBackend.services.gemini_service import init_gemini
from visualSearchBackend.routes import api_bp as visual_search_bp

# 4. Lesson Plans Feature
from lessonPlanBackend import lessons_bp

# 5. Revision Games Feature (Your Branch!)
from revisionGamesBackend.routes import revision_games_bp

# Load environment variables
load_dotenv()

def create_app():
    app = Flask(__name__)

    try:
        # Visual Search Config
        config_obj = get_config()
        app.config.from_object(config_obj)
    except Exception as e:
        print(f"Warning: Could not load Visual Search config: {e}")

    configure_auth(app)
    configure_preview(app)
    CORS(app, origins=[os.getenv("FRONTEND_URL", "http://localhost:8080")],
         methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
         allow_headers=["Content-Type", "Authorization"])

    # Register before feature blueprints that also define /api/health.
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "mochi-backend-unified"})

    # Initialize AI (Visual Search)
    with app.app_context():
        try:
            init_gemini()
        except Exception as e:
            print(f"Error initializing Visual Search Gemini: {e}")

    # ---------------------------------------------------------
    # Register All Blueprints 
    # ---------------------------------------------------------
    
    # Register Core Routes
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(emergency_contacts_bp)
    app.register_blueprint(medications_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(classrooms_bp)
    
    # Register Reinforced Learning
    app.register_blueprint(rl_bp, url_prefix='/api')
    
    # Register Visual Search
    app.register_blueprint(visual_search_bp, url_prefix='/api')
    
    # Register Lesson Plans
    app.register_blueprint(lessons_bp)

    # Register Revision Games
    app.register_blueprint(revision_games_bp, url_prefix="/api/revision")

    # ---------------------------------------------------------
    # Health Checks & Base Routes
    # ---------------------------------------------------------

    @app.route('/')
    def home():
        return jsonify({"message": "Mochi Backend is Running with ALL team features!"})

    return app

if __name__ == '__main__':
    app = create_app()
    print("Starting main Flask server on http://localhost:5000")
    app.run(debug=False, host="127.0.0.1", port=5000)