from app.database import db
from datetime import datetime, timezone


class Deployment(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    application = db.Column(db.String(100), nullable=False)

    environment = db.Column(db.String(50), nullable=False)

    status = db.Column(db.String(50), default="Pending")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )