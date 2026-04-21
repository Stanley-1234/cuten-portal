from flask import Blueprint, request, jsonify
from backend.app import db
from backend.models.payment import Payment
from backend.models.token import Token
from backend.models.school import School
from backend.utils.token_utils import generate_registration_token
from backend.utils.email_utils import send_otp_email
from flask_mail import Message
from backend.app import mail
import hmac
import hashlib
import os
from datetime import datetime

webhook_bp = Blueprint('webhook', __name__)


@webhook_bp.route('/paystack', methods=['POST'])
def paystack_webhook():
    # Verify Paystack signature
    paystack_secret = os.getenv('PAYSTACK_SECRET_KEY', '')
    signature = request.headers.get('X-Paystack-Signature', '')
    body = request.get_data()

    expected = hmac.new(
        paystack_secret.encode('utf-8'),
        body, hashlib.sha512
    ).hexdigest()

    if signature != expected:
        return jsonify({'error': 'Invalid signature'}), 401

    data = request.get_json()
    event = data.get('event')

    if event == 'charge.success':
        reference = data['data']['reference']
        metadata = data['data'].get('metadata', {})
        school_id = metadata.get('school_id')

        # Update payment status
        payment = Payment.query.filter_by(
            paystack_reference=reference
        ).first()

        if payment:
            payment.status = 'success'
            payment.paid_at = datetime.utcnow()
            db.session.commit()

        # Generate 20 tokens for the school
        school = School.query.get(school_id)
        if school:
            existing_tokens = Token.query.filter_by(
                school_id=school_id
            ).count()

            if existing_tokens == 0:
                tokens = []
                generated_tokens = set()

                for _ in range(20):
                    token_str = generate_registration_token()
                    while token_str in generated_tokens:
                        token_str = generate_registration_token()
                    generated_tokens.add(token_str)

                    token = Token(
                        token=token_str,
                        school_id=school_id,
                        is_used=False
                    )
                    db.session.add(token)
                    tokens.append(token_str)

                db.session.commit()

                # Email all tokens to admin
                try:
                    admin_email = metadata.get('admin_email',
                                               school.contact_email)
                    if admin_email:
                        token_list = '\n'.join(
                            [f"{i+1}. {t}" for i, t in enumerate(tokens)]
                        )
                        msg = Message(
                            subject="CUTEN Portal — Your 20 Registration Tokens",
                            recipients=[admin_email]
                        )
                        msg.html = f"""
                        <div style="font-family: Arial, sans-serif;
                                    max-width: 600px; margin: 0 auto;">
                            <div style="background-color: #003d73;
                                        padding: 30px; text-align: center;">
                                <h1 style="color: white;">CUTEN Portal</h1>
                            </div>
                            <div style="padding: 30px;">
                                <h2 style="color: #003d73;">
                                    Payment Confirmed — Registration Tokens
                                </h2>
                                <p>Payment of $4,000 confirmed for
                                   <strong>{school.name}</strong>.</p>
                                <p>Here are your 20 candidate registration
                                   tokens. Distribute one token per candidate.</p>
                                <div style="background: #f2f4f8; padding: 20px;
                                            border-radius: 8px; font-family: monospace;
                                            font-size: 14px; line-height: 2;">
                                    {"<br>".join([f"{i+1}. {t}"
                                                  for i, t in enumerate(tokens)])}
                                </div>
                                <p style="color: #e74c3c; margin-top: 20px;">
                                    <strong>⚠️ Keep these tokens confidential.
                                    Each token is single-use.</strong>
                                </p>
                            </div>
                        </div>
                        """
                        mail.send(msg)
                except Exception as e:
                    print(f"Token email error: {e}")

    return jsonify({'status': 'ok'}), 200