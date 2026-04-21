from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from backend.app import db
from backend.models.candidate import Candidate
from backend.models.admin import Admin
from backend.models.token import Token
from backend.models.otp import OTP
from backend.models.school import School
from backend.utils.email_utils import send_otp_email, send_credentials_email
from backend.utils.token_utils import generate_otp, assign_random_slot
from datetime import datetime, timedelta

auth_bp = Blueprint('auth', __name__)


# ── CANDIDATE LOGIN ───────────────────────────────────────────
@auth_bp.route('/candidate/login', methods=['POST'])
def candidate_login():
    data = request.get_json()

    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': 'Username and password required'}), 400

    candidate = Candidate.query.filter_by(username=data['username']).first()

    if not candidate:
        return jsonify({'error': 'Invalid username or password'}), 401

    if not candidate.is_verified:
        return jsonify({'error': 'Account not verified. Please complete OTP verification.'}), 401

    if candidate.is_seeded:
        return jsonify({'error': 'This account is not enabled for login.'}), 401

    if not candidate.check_password(data['password']):
        return jsonify({'error': 'Invalid username or password'}), 401

    access_token = create_access_token(
        identity=str(candidate.id),
        additional_claims={'role': 'candidate', 'school_id': candidate.school_id}
    )

    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'candidate': candidate.to_dict()
    }), 200


# ── ADMIN LOGIN ───────────────────────────────────────────────
@auth_bp.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json()

    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': 'Username and password required'}), 400

    admin = Admin.query.filter_by(username=data['username']).first()

    if not admin or not admin.check_password(data['password']):
        return jsonify({'error': 'Invalid username or password'}), 401

    access_token = create_access_token(
        identity=str(admin.id),
        additional_claims={
            'role': admin.role,
            'school_id': admin.school_id
        }
    )

    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'admin': admin.to_dict()
    }), 200


# ── VALIDATE TOKEN ────────────────────────────────────────────
@auth_bp.route('/register/validate-token', methods=['POST'])
def validate_token():
    data = request.get_json()

    if not data or not data.get('token'):
        return jsonify({'error': 'Token is required'}), 400

    token = Token.query.filter_by(token=data['token']).first()

    if not token:
        return jsonify({'error': 'Invalid token. Please check and try again.'}), 404

    if token.is_used:
        return jsonify({'error': 'This token has already been used.'}), 400

    school = School.query.get(token.school_id)

    return jsonify({
        'message': 'Token is valid',
        'school': school.to_dict()
    }), 200


# ── REGISTER ──────────────────────────────────────────────────
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    required = ['token', 'full_name', 'username', 'password', 'email']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    # Validate token
    token = Token.query.filter_by(token=data['token']).first()
    if not token or token.is_used:
        return jsonify({'error': 'Invalid or already used token'}), 400

    # Check username uniqueness
    if Candidate.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already taken. Please choose another.'}), 400

    # Check Admin usernames too
    if Admin.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already taken. Please choose another.'}), 400

    # Check slot availability
    school = School.query.get(token.school_id)
    used_slots = [
        c.slot for c in Candidate.query.filter_by(
            school_id=token.school_id
        ).all() if c.slot is not None
    ]

    if len(used_slots) >= 20:
        return jsonify({'error': 'Maximum candidates reached for this school.'}), 400

    # Generate and send OTP
    otp_code = generate_otp()
    otp_entry = OTP(
        email=data['email'],
        otp_code=otp_code,
        expires_at=datetime.utcnow() + timedelta(minutes=30),
        is_used=False
    )
    db.session.add(otp_entry)
    db.session.commit()

    try:
        send_otp_email(data['email'], otp_code, data['full_name'])
    except Exception as e:
        return jsonify({'error': f'Failed to send OTP email: {str(e)}'}), 500

    return jsonify({
        'message': 'OTP sent to your email. Please verify to complete registration.',
        'email': data['email']
    }), 200


# ── VERIFY OTP & ACTIVATE ACCOUNT ─────────────────────────────
@auth_bp.route('/verify-otp', methods=['POST'])
def verify_otp():
    data = request.get_json()

    required = ['token', 'full_name', 'username', 'password',
                'email', 'otp_code']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    # Find OTP
    otp_entry = OTP.query.filter_by(
        email=data['email'],
        otp_code=data['otp_code'],
        is_used=False
    ).order_by(OTP.created_at.desc()).first()

    if not otp_entry:
        return jsonify({'error': 'Invalid OTP. Please try again.'}), 400

    if otp_entry.is_expired():
        return jsonify({'error': 'OTP has expired. Please register again.'}), 400

    # Validate token again
    token = Token.query.filter_by(token=data['token']).first()
    if not token or token.is_used:
        return jsonify({'error': 'Invalid or already used token'}), 400

    # Check username still available
    if Candidate.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already taken.'}), 400

    # Assign random slot
    used_slots = [
        c.slot for c in Candidate.query.filter_by(
            school_id=token.school_id
        ).all() if c.slot is not None
    ]
    slot = assign_random_slot(used_slots)

    if slot is None:
        return jsonify({'error': 'No slots available for this school.'}), 400

    # Get school
    school = School.query.get(token.school_id)

    # Generate exam number
    exam_number = f"CUTEN/STEP4/26/{school.code}/{str(slot).zfill(3)}"

    # Create candidate
    candidate = Candidate(
        full_name=data['full_name'],
        username=data['username'],
        email=data['email'],
        phone=data.get('phone', ''),
        exam_number=exam_number,
        school_id=token.school_id,
        token_id=token.id,
        slot=slot,
        is_verified=True,
        is_seeded=False
    )
    candidate.set_password(data['password'])

    # Mark token as used
    token.is_used = True

    # Mark OTP as used
    otp_entry.is_used = True

    db.session.add(candidate)
    db.session.flush()

    token.used_by = candidate.id
    db.session.commit()

    # Send credentials email
    try:
        send_credentials_email(
            recipient_email=data['email'],
            candidate_name=data['full_name'],
            exam_number=exam_number,
            username=data['username'],
            password=data['password'],
            school_name=school.name
        )
    except Exception as e:
        print(f"Warning: Could not send credentials email: {e}")

    return jsonify({
        'message': 'Registration complete! Check your email for your credentials.',
        'exam_number': exam_number,
        'candidate': candidate.to_dict()
    }), 201