from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.admin import Admin
from backend.models.school import School
from backend.models.candidate import Candidate
from backend.models.token import Token
from backend.models.payment import Payment
from backend.models.result import Result
from backend.utils.token_utils import generate_registration_token
from functools import wraps
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import datetime
import requests as http_requests
import os

admin_bp = Blueprint('admin', __name__)


def require_tuni_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get('role') not in ['tuni_admin', 'super_admin']:
            return jsonify({'error': 'Admin access only'}), 403
        return fn(*args, **kwargs)
    return wrapper


# ── SCHOOL INFO ───────────────────────────────────────────────
@admin_bp.route('/school', methods=['GET'])
@jwt_required()
@require_tuni_admin
def get_school():
    claims = get_jwt()
    school_id = claims.get('school_id')

    if not school_id:
        return jsonify({'error': 'No school assigned to this admin'}), 400

    school = School.query.get(school_id)
    if not school:
        return jsonify({'error': 'School not found'}), 404

    candidates = Candidate.query.filter_by(school_id=school_id).all()
    tokens = Token.query.filter_by(school_id=school_id).all()
    payments = Payment.query.filter_by(school_id=school_id).all()

    return jsonify({
        'school': school.to_dict(),
        'candidate_count': len(candidates),
        'token_count': len(tokens),
        'tokens_used': sum(1 for t in tokens if t.is_used),
        'payment_status': payments[-1].status if payments else 'unpaid'
    }), 200


# ── INITIATE PAYMENT ──────────────────────────────────────────
@admin_bp.route('/payment/initiate', methods=['POST'])
@jwt_required()
@require_tuni_admin
def initiate_payment():
    claims = get_jwt()
    school_id = claims.get('school_id')
    admin_id = get_jwt_identity()

    school = School.query.get(school_id)
    admin = Admin.query.get(admin_id)

    if not school or not school.is_live:
        return jsonify({'error': 'Payment only available for live schools'}), 400

    # Check if already paid
    existing = Payment.query.filter_by(
        school_id=school_id, status='success'
    ).first()
    if existing:
        return jsonify({'error': 'Payment already completed for this school'}), 400

    # Initiate Paystack payment
    paystack_secret = os.getenv('PAYSTACK_SECRET_KEY')
    amount = 40000000  # NGN in kobo (400,000 NGN = $4,000 equivalent)

    headers = {
        'Authorization': f'Bearer {paystack_secret}',
        'Content-Type': 'application/json'
    }
    payload = {
        'email': admin.email,
        'amount': amount,
        'currency': 'NGN',
        'metadata': {
            'school_id': school_id,
            'school_name': school.name,
            'admin_id': admin_id
        },
        'callback_url': f"{os.getenv('BASE_URL')}/api/webhook/paystack"
    }

    try:
        response = http_requests.post(
            'https://api.paystack.co/transaction/initialize',
            json=payload, headers=headers
        )
        data = response.json()

        if data.get('status'):
            # Save pending payment
            payment = Payment(
                school_id=school_id,
                paystack_reference=data['data']['reference'],
                amount=400000,
                status='pending'
            )
            db.session.add(payment)
            db.session.commit()

            return jsonify({
                'payment_url': data['data']['authorization_url'],
                'reference': data['data']['reference']
            }), 200
        else:
            return jsonify({'error': 'Payment initialization failed'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ── VIEW TOKENS ───────────────────────────────────────────────
@admin_bp.route('/tokens', methods=['GET'])
@jwt_required()
@require_tuni_admin
def get_tokens():
    claims = get_jwt()
    school_id = claims.get('school_id')

    tokens = Token.query.filter_by(school_id=school_id).all()

    return jsonify({
        'tokens': [t.to_dict() for t in tokens],
        'total': len(tokens),
        'used': sum(1 for t in tokens if t.is_used),
        'available': sum(1 for t in tokens if not t.is_used)
    }), 200


# ── VIEW CANDIDATES ───────────────────────────────────────────
@admin_bp.route('/candidates', methods=['GET'])
@jwt_required()
@require_tuni_admin
def get_candidates():
    claims = get_jwt()
    school_id = claims.get('school_id')

    candidates = Candidate.query.filter_by(
        school_id=school_id, is_seeded=False
    ).all()

    return jsonify({
        'candidates': [c.to_dict() for c in candidates],
        'total': len(candidates)
    }), 200


# ── DOWNLOAD SCHOOL RESULTS AS EXCEL ─────────────────────────
@admin_bp.route('/results/download', methods=['GET'])
@jwt_required()
@require_tuni_admin
def download_results():
    claims = get_jwt()
    school_id = claims.get('school_id')
    school = School.query.get(school_id)

    candidates = Candidate.query.filter_by(school_id=school_id).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{school.short_name} Results"

    # Styles
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill("solid", fgColor="003d73")
    center = Alignment(horizontal='center')

    # Title rows
    ws.merge_cells('A1:H1')
    ws['A1'] = 'CUTEN PORTAL — TEPEN STAGE IV RESULTS'
    ws['A1'].font = Font(bold=True, size=14, color="003d73")
    ws['A1'].alignment = center

    ws.merge_cells('A2:H2')
    ws['A2'] = f"{school.name} ({school.state} State) — Code: {school.code}"
    ws['A2'].font = Font(bold=True, size=11)
    ws['A2'].alignment = center

    ws.append([])  # Empty row

    # Headers
    headers = ['S/N', 'Exam Number', 'Full Name',
               'UESA 601', 'NIEE 602', 'ENGD 603',
               'Average', 'Status']
    ws.append(headers)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center

    # Data rows
    for i, candidate in enumerate(candidates, 1):
        results = Result.query.filter_by(
            candidate_id=candidate.id,
            stage2_released=True
        ).all()

        scores = {r.course_code: r.final_score for r in results}
        uesa = scores.get('UESA601', 'N/A')
        niee = scores.get('NIEE602', 'N/A')
        engd = scores.get('ENGD603', 'N/A')

        if all(isinstance(s, float) for s in [uesa, niee, engd]):
            average = round((uesa + niee + engd) / 3, 2)
            status = 'PASS' if all(
                s >= 50 for s in [uesa, niee, engd]
        ) else 'FAIL'
        else:
            average = 'N/A'
            status = 'PENDING'

        row = [i, candidate.exam_number, candidate.full_name,
               uesa, niee, engd, average, status]
        ws.append(row)

        # Color status
        status_cell = ws.cell(row=ws.max_row, column=8)
        if status == 'PASS':
            status_cell.font = Font(bold=True, color="006400")
        elif status == 'FAIL':
            status_cell.font = Font(bold=True, color="8B0000")

    # Column widths
    ws.column_dimensions['A'].width = 6
    ws.column_dimensions['B'].width = 28
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 12
    ws.column_dimensions['H'].width = 12

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"CUTEN_{school.short_name}_Results_2026.xlsx"
    return send_file(buffer, as_attachment=True,
                     download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')