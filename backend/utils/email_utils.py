from flask_mail import Message
from backend.app import mail
from datetime import datetime

def send_otp_email(recipient_email, otp_code, candidate_name):
    msg = Message(
        subject="CUTEN Portal — Your OTP Verification Code",
        recipients=[recipient_email]
    )
    msg.html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background-color: #003d73; padding: 30px; text-align: center;">
            <h1 style="color: white; margin: 0;">CUTEN Portal</h1>
            <p style="color: #a8c8f0; margin: 5px 0;">Countries Universities Technical Examination of Nations</p>
        </div>
        <div style="padding: 30px; background-color: #f8faff;">
            <h2 style="color: #003d73;">Email Verification</h2>
            <p>Dear <strong>{candidate_name}</strong>,</p>
            <p>Your One-Time Password (OTP) for CUTEN Portal registration is:</p>
            <div style="background-color: #003d73; color: white; font-size: 32px;
                        font-weight: bold; text-align: center; padding: 20px;
                        letter-spacing: 8px; border-radius: 8px; margin: 20px 0;">
                {otp_code}
            </div>
            <p>This OTP expires in <strong>30 minutes</strong>.</p>
            <p>If you did not request this, please ignore this email.</p>
            <hr style="border: 1px solid #d0d7e3; margin: 20px 0;">
            <p style="color: #888; font-size: 12px;">
                CUTEN Portal — UN Special Engineering Program<br>
                This is an automated message. Do not reply.
            </p>
        </div>
    </div>
    """
    mail.send(msg)


def send_credentials_email(recipient_email, candidate_name, exam_number,
                            username, password, school_name):
    msg = Message(
        subject="CUTEN Portal — Your Registration is Complete",
        recipients=[recipient_email]
    )
    msg.html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background-color: #003d73; padding: 30px; text-align: center;">
            <h1 style="color: white; margin: 0;">CUTEN Portal</h1>
            <p style="color: #a8c8f0; margin: 5px 0;">Countries Universities Technical Examination of Nations</p>
        </div>
        <div style="padding: 30px; background-color: #f8faff;">
            <h2 style="color: #003d73;">Registration Successful</h2>
            <p>Dear <strong>{candidate_name}</strong>,</p>
            <p>Your registration for <strong>TEPEN Stage IV</strong> has been completed successfully.</p>

            <div style="background-color: white; border: 2px solid #003d73;
                        border-radius: 8px; padding: 20px; margin: 20px 0;">
                <h3 style="color: #003d73; margin-top: 0;">Your Examination Credentials</h3>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 8px; color: #666; width: 40%;">Full Name</td>
                        <td style="padding: 8px; font-weight: bold; color: #003d73;">{candidate_name}</td>
                    </tr>
                    <tr style="background-color: #f2f4f8;">
                        <td style="padding: 8px; color: #666;">Examination Number</td>
                        <td style="padding: 8px; font-weight: bold; color: #003d73;
                                   font-size: 18px; letter-spacing: 2px;">{exam_number}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; color: #666;">University</td>
                        <td style="padding: 8px; font-weight: bold; color: #003d73;">{school_name}</td>
                    </tr>
                    <tr style="background-color: #f2f4f8;">
                        <td style="padding: 8px; color: #666;">Username</td>
                        <td style="padding: 8px; font-weight: bold; color: #003d73;">{username}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; color: #666;">Password</td>
                        <td style="padding: 8px; font-weight: bold; color: #003d73;">{password}</td>
                    </tr>
                </table>
            </div>

            <div style="background-color: #fff3cd; border: 1px solid #ffc107;
                        border-radius: 8px; padding: 15px; margin: 20px 0;">
                <strong>⚠️ Important:</strong> Keep your examination number and
                credentials safe and confidential. Do not share with anyone.
            </div>

            <h3 style="color: #003d73;">TEPEN Exam Timetable</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr style="background-color: #003d73; color: white;">
                    <th style="padding: 10px; text-align: left;">Course</th>
                    <th style="padding: 10px; text-align: left;">Date</th>
                    <th style="padding: 10px; text-align: left;">Time</th>
                </tr>
                <tr>
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">UESA 601</td>
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">10 May 2026</td>
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">9:00 AM — 12:00 PM</td>
                </tr>
                <tr style="background-color: #f2f4f8;">
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">NIEE 602</td>
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">13 May 2026</td>
                    <td style="padding: 10px; border-bottom: 1px solid #d0d7e3;">9:00 AM — 12:30 PM</td>
                </tr>
                <tr>
                    <td style="padding: 10px;">ENGD 603</td>
                    <td style="padding: 10px;">16 May 2026</td>
                    <td style="padding: 10px;">9:00 AM — 1:00 PM</td>
                </tr>
            </table>

            <hr style="border: 1px solid #d0d7e3; margin: 20px 0;">
            <p style="color: #888; font-size: 12px;">
                CUTEN Portal — UN Special Engineering Program<br>
                This is an automated message. Do not reply.
            </p>
        </div>
    </div>
    """
    mail.send(msg)