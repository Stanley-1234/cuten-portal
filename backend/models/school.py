from backend.app import db
from datetime import datetime

class School(db.Model):
    __tablename__ = 'schools'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    short_name = db.Column(db.String(20), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    code = db.Column(db.String(4), unique=True, nullable=False)
    contact_email = db.Column(db.String(100), nullable=True)
    is_live = db.Column(db.Boolean, default=False)  # True = TUNIPORT only
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    admin = db.relationship('Admin', back_populates='school', uselist=False)
    candidates = db.relationship('Candidate', back_populates='school')
    tokens = db.relationship('Token', back_populates='school')
    payments = db.relationship('Payment', back_populates='school')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'short_name': self.short_name,
            'state': self.state,
            'code': self.code,
            'contact_email': self.contact_email,
            'is_live': self.is_live,
            'created_at': self.created_at.isoformat()
        }