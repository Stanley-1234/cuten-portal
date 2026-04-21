from backend.app import db
from datetime import datetime
import bcrypt

class Candidate(db.Model):
    __tablename__ = 'candidates'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(100), nullable=False)  # NOT unique
    phone = db.Column(db.String(20), nullable=True)
    exam_number = db.Column(db.String(30), unique=True, nullable=True)
    school_id = db.Column(db.Integer, db.ForeignKey('schools.id'), nullable=False)
    token_id = db.Column(db.Integer, db.ForeignKey('tokens.id'), nullable=True)
    slot = db.Column(db.Integer, nullable=True)  # 1-20, randomly assigned
    is_verified = db.Column(db.Boolean, default=False)
    is_seeded = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    school = db.relationship('School', back_populates='candidates')
    results = db.relationship('Result', back_populates='candidate')

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(
            password.encode('utf-8'),
            self.password_hash.encode('utf-8')
        )

    def to_dict(self):
        return {
            'id': self.id,
            'full_name': self.full_name,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'exam_number': self.exam_number,
            'school_id': self.school_id,
            'slot': self.slot,
            'is_verified': self.is_verified,
            'is_seeded': self.is_seeded,
            'created_at': self.created_at.isoformat()
        }