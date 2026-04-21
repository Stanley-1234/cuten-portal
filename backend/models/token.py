from backend.app import db
from datetime import datetime

class Token(db.Model):
    __tablename__ = 'tokens'

    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(20), unique=True, nullable=False)
    school_id = db.Column(db.Integer, db.ForeignKey('schools.id'), nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    used_by = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    school = db.relationship('School', back_populates='tokens')

    def to_dict(self):
        return {
            'id': self.id,
            'token': self.token,
            'school_id': self.school_id,
            'is_used': self.is_used,
            'used_by': self.used_by,
            'created_at': self.created_at.isoformat()
        }