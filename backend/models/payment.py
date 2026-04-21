from backend.app import db
from datetime import datetime

class Payment(db.Model):
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    school_id = db.Column(db.Integer, db.ForeignKey('schools.id'), nullable=False)
    paystack_reference = db.Column(db.String(100), unique=True, nullable=False)
    amount = db.Column(db.Float, nullable=False)  # Amount in NGN
    status = db.Column(db.String(20), default='pending')  # pending/success/failed
    paid_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    school = db.relationship('School', back_populates='payments')

    def to_dict(self):
        return {
            'id': self.id,
            'school_id': self.school_id,
            'paystack_reference': self.paystack_reference,
            'amount': self.amount,
            'status': self.status,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'created_at': self.created_at.isoformat()
        }