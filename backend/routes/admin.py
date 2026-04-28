from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from flask_cors import cross_origin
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
@cross_origin()
@require_tuni_admin
def initiate_payment():
    claims = get_jwt()
    school_id = claims.get('school_id')
    admin_id = get_jwt_identity()

    school = School.query.get(school_id)
    admin = Admin.query.get(admin_id)

    #if not school or not school.is_live:
        #return jsonify({'error': 'Payment only available for live schools'}), 400

    # Check if already successfully paid
    existing = Payment.query.filter_by(
        school_id=school_id, status='success'
    ).first()
    if existing:
        return jsonify({'error': 'Payment already completed for this school'}), 400

    # Delete any old pending payments to start fresh
    old_pending = Payment.query.filter_by(
        school_id=school_id, status='pending'
    ).all()
    for old in old_pending:
        db.session.delete(old)
    db.session.commit()

    paystack_secret = os.getenv('PAYSTACK_SECRET_KEY')
    amount = 40000000  # kobo

    headers = {
        'Authorization': f'Bearer {paystack_secret}',
        'Content-Type': 'application/json'
    }

    callback_url = "http://127.0.0.1:5500/frontend/payment-success.html"

    payload = {
        'email': admin.email,
        'amount': amount,
        'currency': 'NGN',
        'metadata': {
            'school_id': school_id,
            'school_name': school.name,
            'admin_id': admin_id
        },
        'callback_url': callback_url
    }

    try:
        response = http_requests.post(
        'https://api.paystack.co/transaction/initialize',
        json=payload,
        headers=headers,
        timeout=15  # ← add this
    )
        data = response.json()

        if data.get('status'):
            reference = data['data']['reference']

            # Save new pending payment
            payment = Payment(
                school_id=school_id,
                paystack_reference=reference,
                amount=400000,
                status='pending'
            )
            db.session.add(payment)
            db.session.commit()

            return jsonify({
                'payment_url': data['data']['authorization_url'],
                'reference': reference
            }), 200
        else:
            return jsonify({
                'error': f"Paystack error: {data.get('message', 'Unknown error')}"
            }), 500

    except http_requests.exceptions.Timeout:
        return jsonify({'error': 'Paystack request timed out. Check your internet connection.'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500
# ── VERIFY PAYMENT MANUALLY ───────────────────────────────────
@admin_bp.route('/payment/verify/<reference>', methods=['GET'])
@jwt_required()
@require_tuni_admin
def verify_payment(reference):
    import requests as http_requests
    paystack_secret = os.getenv('PAYSTACK_SECRET_KEY')

    headers = {'Authorization': f'Bearer {paystack_secret}'}

    try:
        res = http_requests.get(
            f'https://api.paystack.co/transaction/verify/{reference}',
            headers=headers
        )
        data = res.json()

        if data.get('status') and data['data']['status'] == 'success':
            claims = get_jwt()
            school_id = claims.get('school_id')

            # Update payment
            payment = Payment.query.filter_by(
                paystack_reference=reference
            ).first()

            if payment and payment.status != 'success':
                payment.status = 'success'
                payment.paid_at = datetime.utcnow()
                db.session.commit()

            # Generate tokens if not already done
            existing = Token.query.filter_by(
                school_id=school_id
            ).count()

            if existing == 0:
                from backend.utils.token_utils import generate_registration_token
                tokens = []
                generated = set()

                for _ in range(20):
                    tok = generate_registration_token()
                    while tok in generated:
                        tok = generate_registration_token()
                    generated.add(tok)

                    token = Token(
                        token=tok,
                        school_id=school_id,
                        is_used=False
                    )
                    db.session.add(token)
                    tokens.append(tok)

                db.session.commit()

                # Email tokens to admin
                try:
                    from backend.app import mail
                    from flask_mail import Message
                    from backend.models.admin import Admin
                    from backend.models.school import School

                    admin_id = get_jwt_identity()
                    admin = Admin.query.get(admin_id)
                    school = School.query.get(school_id)

                    msg = Message(
                        subject="CUTEN Portal — Your 20 Registration Tokens",
                        recipients=[admin.email]
                    )
                    msg.html = f"""
                    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
                        <div style="background:#003d73;padding:30px;text-align:center;">
                            <h1 style="color:white;margin:0;">CUTEN Portal</h1>
                        </div>
                        <div style="padding:30px;">
                            <h2 style="color:#003d73;">Payment Confirmed — Registration Tokens</h2>
                            <p>Payment of <strong>$4,000</strong> confirmed for
                            <strong>{school.name}</strong>.</p>
                            <p>Here are your 20 candidate registration tokens.
                            Distribute one token per candidate.</p>
                            <div style="background:#f2f4f8;padding:20px;
                                        border-radius:8px;font-family:monospace;
                                        font-size:14px;line-height:2.2;">
                                {"<br>".join([f"{i+1}. {t}" for i, t in enumerate(tokens)])}
                            </div>
                            <p style="color:#e74c3c;margin-top:20px;">
                                <strong>⚠️ Keep these tokens confidential.
                                Each token is single-use.</strong>
                            </p>
                        </div>
                    </div>
                    """
                    mail.send(msg)
                except Exception as e:
                    print(f"Token email error: {e}")

            return jsonify({
                'message': 'Payment verified successfully.',
                'status': 'success',
                'tokens_generated': existing == 0
            }), 200

        else:
            return jsonify({
                'error': 'Payment not confirmed by Paystack.',
                'status': data.get('data', {}).get('status', 'unknown')
            }), 400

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