"""
DPI Web Dashboard - Flask Application

This module provides a web-based GUI for the Decentralized Private Internet project.
"""

import logging
from pathlib import Path
from flask import Flask, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app():
    """Create and configure Flask application."""
    
    # Get project root directory
    project_root = Path(__file__).parent.parent.parent
    web_dir = project_root / "web"
    
    app = Flask(
        __name__,
        static_folder=str(web_dir / "static"),
        template_folder=str(web_dir / "templates")
    )
    
    # Enable CORS for development
    CORS(app)
    
    # Configuration
    app.config['SECRET_KEY'] = 'dpi-secret-key-change-in-production'
    app.config['DATA_DIR'] = project_root / "data"
    
    # Register API routes
    from src.api.routes import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Serve frontend
    @app.route('/')
    def index():
        """Serve main dashboard."""
        return send_from_directory(app.template_folder, 'index.html')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def server_error(error):
        logger.error(f"Server error: {error}")
        return {'error': 'Internal server error'}, 500
    
    logger.info(f"DPI Web Dashboard initialized")
    logger.info(f"Data directory: {app.config['DATA_DIR']}")
    
    return app


# Run the application
if __name__ == '__main__':
    app = create_app()
    print("\n" + "="*60)
    print("  DPI Web Dashboard")
    print("  Open http://localhost:5000 in your browser")
    print("="*60 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=True)
