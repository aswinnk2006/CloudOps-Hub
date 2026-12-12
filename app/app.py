from flask import Flask, jsonify, render_template, request, redirect, url_for
from app.database import db, init_database
from app.models import Deployment
from datetime import datetime, timezone
from sqlalchemy import text

app = Flask(__name__)

init_database(app)


# Home Dashboard
@app.route("/")
def home():
    deployments = Deployment.query.order_by(
        Deployment.id.desc()
    ).limit(10).all()

    total_deployments = Deployment.query.count()

    return render_template(
        "index.html",
        deployments=deployments,
        total_deployments=total_deployments
    )


# Create Deployment
@app.route("/deploy", methods=["POST"])
def create_deployment():
    application = request.form.get("application", "").strip()
    environment = request.form.get("environment", "").strip()

    allowed_environments = ["Development", "Testing", "Production"]

    if not application or environment not in allowed_environments:
        return "Invalid application name or environment", 400

    deployment = Deployment(
        application=application,
        environment=environment,
        status="Success"
    )

    try:
        db.session.add(deployment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return "Deployment creation failed", 500

    return redirect(url_for("home"))


# Health Check
@app.route("/health")
def health():
    return jsonify({
        "application": "CloudOps Hub",
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


# Database Readiness
@app.route("/ready")
def readiness():
    try:
        db.session.execute(text("SELECT 1"))

        return jsonify({
            "status": "ready",
            "database": "connected"
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "not_ready",
            "database": "disconnected"
        }), 503


# Deployment API
@app.route("/api/deployments")
def get_deployments():
    deployments = Deployment.query.order_by(
        Deployment.id.desc()
    ).all()

    return jsonify([
        {
            "id": deployment.id,
            "application": deployment.application,
            "environment": deployment.environment,
            "status": deployment.status
        }
        for deployment in deployments
    ])


# Dashboard Statistics
@app.route("/api/stats")
def stats():
    return jsonify({
        "total_deployments": Deployment.query.count(),
        "successful": Deployment.query.filter_by(
            status="Success"
        ).count(),
        "failed": Deployment.query.filter_by(
            status="Failed"
        ).count()
    })


# Initialize Database
@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("CloudOps Hub database initialized!")


# Local Development
if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(host="127.0.0.1", port=5000, debug=False)
    