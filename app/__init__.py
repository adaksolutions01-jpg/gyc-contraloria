from flask import Flask
from flask_cors import CORS
from config import config


def create_app(config_name: str = "default") -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(config[config_name])
    CORS(app)

    from app.routes.dashboard import dashboard_bp
    from app.routes.audit import audit_bp
    from app.routes.sales import sales_bp
    from app.routes.alerts import alerts_bp
    from app.routes.testing import testing_bp
    from app.routes.advisor import advisor_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(testing_bp)
    app.register_blueprint(advisor_bp)

    return app
