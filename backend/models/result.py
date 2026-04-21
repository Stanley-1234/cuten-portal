from backend.app import db
from datetime import datetime

class Result(db.Model):
    __tablename__ = 'results'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False)
    course_code = db.Column(db.String(10), nullable=False)
    course_name = db.Column(db.String(100), nullable=False)
    final_score = db.Column(db.Float, nullable=False)
    grade = db.Column(db.String(1), nullable=False)  # A/B/C/D/F
    stage1_released = db.Column(db.Boolean, default=False)  # PASS/FAIL only
    stage2_released = db.Column(db.Boolean, default=False)  # Full breakdown
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    candidate = db.relationship('Candidate', back_populates='results')

    def get_status(self):
        if self.grade in ['A', 'B', 'C']:
            return 'PASS'
        return 'FAIL'

    def to_dict(self, stage=0):
        base = {
            'course_code': self.course_code,
            'course_name': self.course_name,
        }
        if stage >= 1:
            base['status'] = self.get_status()
        if stage >= 2:
            base['final_score'] = self.final_score
            base['grade'] = self.grade
        return base

    def to_full_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'course_code': self.course_code,
            'course_name': self.course_name,
            'final_score': self.final_score,
            'grade': self.grade,
            'status': self.get_status(),
            'stage1_released': self.stage1_released,
            'stage2_released': self.stage2_released,
            'generated_at': self.generated_at.isoformat()
        }