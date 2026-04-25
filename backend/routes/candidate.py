from flask import Blueprint, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.candidate import Candidate
from backend.models.result import Result
from backend.models.timetable import Timetable
from backend.models.school import School
from datetime import datetime
import io

candidate_bp = Blueprint('candidate', __name__)


def require_candidate(fn):
    """Decorator to ensure only candidates access these routes"""
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get('role') != 'candidate':
            return jsonify({'error': 'Candidate access only'}), 403
        return fn(*args, **kwargs)
    return wrapper


# ── DASHBOARD ─────────────────────────────────────────────────
@candidate_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@require_candidate
def dashboard():
    candidate_id = get_jwt_identity()
    candidate = Candidate.query.get(candidate_id)

    if not candidate:
        return jsonify({'error': 'Candidate not found'}), 404

    school = School.query.get(candidate.school_id)

    return jsonify({
        'candidate': candidate.to_dict(),
        'school': school.to_dict()
    }), 200


# ── TIMETABLE ─────────────────────────────────────────────────
@candidate_bp.route('/timetable', methods=['GET'])
@jwt_required()
@require_candidate
def get_timetable():
    entries = Timetable.query.order_by(Timetable.exam_date).all()
    now = datetime.utcnow()

    timetable = []
    for entry in entries:
        item = entry.to_dict()

        # Calculate countdown
        exam_datetime = datetime.combine(entry.exam_date, entry.start_time)
        if exam_datetime > now:
            diff = exam_datetime - now
            days = diff.days
            hours, remainder = divmod(diff.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            item['countdown'] = {
                'status': 'upcoming',
                'days': days,
                'hours': hours,
                'minutes': minutes,
                'message': f"{days}d {hours}h {minutes}m remaining"
            }
        elif entry.is_completed:
            item['countdown'] = {
                'status': 'completed',
                'message': 'Exam completed'
            }
        else:
            item['countdown'] = {
                'status': 'ongoing',
                'message': 'Exam is ongoing'
            }

        timetable.append(item)

    return jsonify({'timetable': timetable}), 200


# ── RESULTS ───────────────────────────────────────────────────
@candidate_bp.route('/results', methods=['GET'])
@jwt_required()
@require_candidate
def get_results():
    candidate_id = get_jwt_identity()
    candidate = Candidate.query.get(candidate_id)

    if not candidate:
        return jsonify({'error': 'Candidate not found'}), 404

    results = Result.query.filter_by(candidate_id=candidate_id).all()

    if not results:
        return jsonify({
            'status': 'pending',
            'message': 'Results have not been generated yet.',
            'results': []
        }), 200

    # Check release stages
    stage2_released = any(r.stage2_released for r in results)
    stage1_released = any(r.stage1_released for r in results)

    if stage2_released:
        # Full breakdown
        result_data = []
        total_score = 0
        for r in results:
            result_data.append({
                'course_code': r.course_code,
                'course_name': r.course_name,
                'final_score': r.final_score,
                'grade': r.grade,
                'status': r.get_status()
            })
            total_score += r.final_score

        average = round(total_score / len(results), 2) if results else 0
        overall_status = 'PASS' if all(
            r.final_score >= 50 for r in results
        ) else 'FAIL'

        return jsonify({
            'stage': 2,
            'overall_status': overall_status,
            'overall_average': average,
            'results': result_data,
            'message': 'Full results released.'
        }), 200

    elif stage1_released:
        # PASS/FAIL only
        total_score = sum(r.final_score for r in results)
        average = round(total_score / len(results), 2) if results else 0
        overall_status = 'PASS' if average >= 50 else 'FAIL'

        return jsonify({
            'stage': 1,
            'overall_status': overall_status,
            'results': [],
            'message': 'Results released. Score breakdown coming soon.'
        }), 200

    else:
        return jsonify({
            'stage': 0,
            'message': 'Results are being processed. Please check back later.',
            'results': []
        }), 200


# ── DOWNLOAD RESULT PDF ───────────────────────────────────────
@candidate_bp.route('/results/download', methods=['GET'])
@jwt_required()
@require_candidate
def download_result():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch

    candidate_id = get_jwt_identity()
    candidate = Candidate.query.get(candidate_id)
    results = Result.query.filter_by(candidate_id=candidate_id).all()

    if not results or not any(r.stage2_released for r in results):
        return jsonify({'error': 'Results not yet released for download'}), 403

    school = School.query.get(candidate.school_id)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=72)

    styles = getSampleStyleSheet()
    story = []

    # Header
    header_style = ParagraphStyle(
        'Header', fontSize=20, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#003d73'), alignment=1, spaceAfter=6
    )
    sub_style = ParagraphStyle(
        'Sub', fontSize=11, fontName='Helvetica',
        textColor=colors.HexColor('#3698f6'), alignment=1, spaceAfter=20
    )
    story.append(Paragraph("CUTEN PORTAL", header_style))
    story.append(Paragraph("Countries Universities Technical Examination of Nations", sub_style))
    story.append(Paragraph("TEPEN STAGE IV — OFFICIAL RESULT SLIP", header_style))
    story.append(Spacer(1, 0.3*inch))

    # Candidate info
    info_data = [
        ['Full Name:', candidate.full_name],
        ['Examination Number:', candidate.exam_number],
        ['University:', school.name],
        ['State:', school.state],
        ['Exam Stage:', 'TEPEN Stage IV (600 Level)'],
        ['Year:', '2026'],
    ]
    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#003d73')),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1),
         [colors.HexColor('#f2f4f8'), colors.white]),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d7e3')),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.3*inch))

    # Results table
    story.append(Paragraph("Examination Results", ParagraphStyle(
        'ResultHead', fontSize=14, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#003d73'), spaceAfter=10
    )))

    total_score = 0
    result_data = [['Course Code', 'Course Name', 'Score', 'Grade', 'Status']]
    for r in results:
        result_data.append([
            r.course_code,
            r.course_name,
            f"{r.final_score:.1f}",
            r.grade,
            r.get_status()
        ])
        total_score += r.final_score

    average = round(total_score / len(results), 2)
    overall = 'PASS' if average >= 50 else 'FAIL'
    result_data.append(['', 'OVERALL AVERAGE', f"{average:.1f}", '', overall])

    result_table = Table(result_data,
                         colWidths=[1*inch, 2.5*inch, 0.8*inch, 0.7*inch, 0.8*inch])
    result_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003d73')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2),
         [colors.white, colors.HexColor('#f2f4f8')]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e8f4e8')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d7e3')),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
    ]))
    story.append(result_table)
    story.append(Spacer(1, 0.3*inch))

    # Overall status
    status_color = '#006400' if overall == 'PASS' else '#8B0000'
    story.append(Paragraph(
        f"OVERALL STATUS: <font color='{status_color}'><b>{overall}</b></font>",
        ParagraphStyle('Status', fontSize=14, fontName='Helvetica-Bold',
                       textColor=colors.HexColor('#003d73'), alignment=1)
    ))
    story.append(Spacer(1, 0.5*inch))

    # Footer
    story.append(Paragraph(
        "This is an official CUTEN result document. "
        "Verify at cutenportal.org",
        ParagraphStyle('Footer', fontSize=9, fontName='Helvetica',
                       textColor=colors.grey, alignment=1)
    ))

    doc.build(story)
    buffer.seek(0)

    filename = f"CUTEN_Result_{candidate.exam_number.replace('/', '_')}.pdf"
    return send_file(buffer, as_attachment=True,
                     download_name=filename,
                     mimetype='application/pdf')
# ── CERTIFICATE DOWNLOAD ──────────────────────────────────────
@candidate_bp.route('/certificate/download', methods=['GET'])
@jwt_required()
@require_candidate
def download_certificate():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.graphics.shapes import Drawing, Rect, Circle, Line
    from reportlab.graphics import renderPDF

    candidate_id = get_jwt_identity()
    candidate = Candidate.query.get(candidate_id)

    if not candidate:
        return jsonify({'error': 'Candidate not found'}), 404

    # Check results released and passed
    results = Result.query.filter_by(
        candidate_id=candidate_id,
        stage2_released=True
    ).all()

    if not results or len(results) < 3:
        return jsonify({
            'error': 'Certificate not available. Results not yet fully released.'
        }), 403

    total_score = sum(r.final_score for r in results)
    average = round(total_score / len(results), 2)

    if not all(r.final_score >= 50 for r in results):
       return jsonify({
         'error': 'Certificate not available. '
                 'A score of 50% or above in every paper is required.'
    }), 403

    school = School.query.get(candidate.school_id)

    # ── BUILD CERTIFICATE PDF ─────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=0,
        leftMargin=0,
        topMargin=0,
        bottomMargin=0
    )

    elements = []
    W, H = landscape(A4)

    # Custom page with full design
    class CertificatePage:
        def __init__(self, candidate, school, results, average):
            self.candidate = candidate
            self.school = school
            self.results = results
            self.average = average

        def build(self, canvas, doc):
            c = canvas
            c.saveState()

            # ── BACKGROUND ────────────────────────────────────
            c.setFillColorRGB(0.98, 0.98, 1.0)
            c.rect(0, 0, W, H, fill=1, stroke=0)

            # Dark navy top bar
            c.setFillColorRGB(0, 0.24, 0.45)
            c.rect(0, H - 80, W, 80, fill=1, stroke=0)

            # Blue bottom bar
            c.setFillColorRGB(0.21, 0.60, 0.96)
            c.rect(0, 0, W, 50, fill=1, stroke=0)

            # Left accent bar
            c.setFillColorRGB(0, 0.24, 0.45)
            c.rect(0, 0, 16, H, fill=1, stroke=0)

            # Right accent bar
            c.rect(W - 16, 0, 16, H, fill=1, stroke=0)

            # Decorative circle top right
            c.setFillColorRGB(0.21, 0.60, 0.96)
            c.setFillAlpha(0.1)
            c.circle(W - 80, H - 40, 200, fill=1, stroke=0)
            c.setFillAlpha(1)

            # Decorative circle bottom left
            c.setFillColorRGB(0, 0.24, 0.45)
            c.setFillAlpha(0.08)
            c.circle(80, 80, 160, fill=1, stroke=0)
            c.setFillAlpha(1)

            # ── HEADER ────────────────────────────────────────
            # CUTEN text in top bar
            c.setFillColorRGB(1, 1, 1)
            c.setFont('Helvetica-Bold', 28)
            c.drawCentredString(W / 2, H - 52, 'CUTEN®')

            c.setFont('Helvetica', 11)
            c.setFillColorRGB(0.7, 0.85, 1.0)
            c.drawCentredString(
                W / 2, H - 70,
                'Countries Universities Technical Examination of Nations'
            )

            # UN Badge text top left
            c.setFillColorRGB(1, 1, 1)
            c.setFont('Helvetica-Bold', 9)
            c.drawString(32, H - 35, 'UNITED NATIONS')
            c.setFont('Helvetica', 8)
            c.drawString(32, H - 48, 'Special Engineering Program')

            # ── CERTIFICATE TITLE ─────────────────────────────
            c.setFillColorRGB(0, 0.24, 0.45)
            c.setFont('Helvetica', 13)
            c.drawCentredString(W / 2, H - 110, 'This is to certify that')

            # Candidate Name
            c.setFont('Helvetica-Bold', 36)
            c.setFillColorRGB(0, 0.24, 0.45)
            c.drawCentredString(W / 2, H - 155, self.candidate.full_name)

            # Underline name
            name_width = c.stringWidth(
                self.candidate.full_name, 'Helvetica-Bold', 36
            )
            c.setStrokeColorRGB(0.21, 0.60, 0.96)
            c.setLineWidth(2)
            c.line(
                W / 2 - name_width / 2, H - 162,
                W / 2 + name_width / 2, H - 162
            )

            # ── BODY TEXT ─────────────────────────────────────
            c.setFont('Helvetica', 13)
            c.setFillColorRGB(0.2, 0.2, 0.3)
            c.drawCentredString(
                W / 2, H - 185,
                'has successfully completed the CUTEN TEPEN Stage IV '
                'Final Licensing Examination'
            )
            c.drawCentredString(
                W / 2, H - 202,
                f'at {self.school.name}, {self.school.state} State, '
                'and is hereby awarded the designation of'
            )

            # ── CERTIFICATION TITLE ───────────────────────────
            c.setFont('Helvetica-Bold', 22)
            c.setFillColorRGB(0.21, 0.60, 0.96)
            c.drawCentredString(
                W / 2, H - 240,
                'UN CERTIFIED TECHNOLOGICAL ENGINEER (UN-TE)'
            )

            # ── SCORES TABLE ──────────────────────────────────
            table_y = H - 290
            table_x = W / 2 - 280
            table_w = 560
            row_h = 28

            # Table header
            c.setFillColorRGB(0, 0.24, 0.45)
            c.rect(table_x, table_y, table_w, row_h, fill=1, stroke=0)

            cols = ['Course Code', 'Course Name', 'Score', 'Grade', 'Status']
            col_widths = [90, 270, 70, 65, 65]
            col_x = table_x

            c.setFillColorRGB(1, 1, 1)
            c.setFont('Helvetica-Bold', 9)
            for i, col in enumerate(cols):
                c.drawCentredString(
                    col_x + col_widths[i] / 2,
                    table_y + 9,
                    col
                )
                col_x += col_widths[i]

            # Table rows
            for idx, r in enumerate(self.results):
                row_y = table_y - (idx + 1) * row_h
                bg = 0.97 if idx % 2 == 0 else 1.0
                c.setFillColorRGB(bg, bg, bg)
                c.rect(table_x, row_y, table_w, row_h, fill=1, stroke=0)

                # Border
                c.setStrokeColorRGB(0.85, 0.88, 0.94)
                c.setLineWidth(0.5)
                c.rect(table_x, row_y, table_w, row_h, fill=0, stroke=1)

                col_x = table_x
                values = [
                    r.course_code,
                    r.course_name[:42] + '...' if len(r.course_name) > 42
                    else r.course_name,
                    f'{r.final_score:.1f}',
                    r.grade,
                    r.get_status()
                ]
                c.setFillColorRGB(0.15, 0.15, 0.25)
                for i, val in enumerate(values):
                    c.setFont(
                        'Helvetica-Bold' if i in [0, 3, 4] else 'Helvetica',
                        9
                    )
                    if i == 1:
                        c.drawString(col_x + 6, row_y + 9, val)
                    else:
                        c.drawCentredString(
                            col_x + col_widths[i] / 2,
                            row_y + 9, val
                        )
                    col_x += col_widths[i]

            # Average row
            avg_y = table_y - 4 * row_h
            c.setFillColorRGB(0.93, 0.97, 1.0)
            c.rect(table_x, avg_y, table_w, row_h, fill=1, stroke=0)
            c.setStrokeColorRGB(0.21, 0.60, 0.96)
            c.setLineWidth(1)
            c.rect(table_x, avg_y, table_w, row_h, fill=0, stroke=1)

            c.setFillColorRGB(0, 0.24, 0.45)
            c.setFont('Helvetica-Bold', 10)
            c.drawString(table_x + 10, avg_y + 9, 'OVERALL AVERAGE')
            c.drawCentredString(
                table_x + 90 + 270 + 35, avg_y + 9,
                f'{self.average:.1f}%'
            )
            status_color = (0, 0.50, 0.27) if self.average >= 50 \
                else (0.86, 0.15, 0.15)
            c.setFillColorRGB(*status_color)
            c.drawCentredString(
                table_x + 90 + 270 + 70 + 32, avg_y + 9,
                'PASS' if self.average >= 50 else 'FAIL'
            )

            # ── EXAM NUMBER ───────────────────────────────────
            exam_y = H - 400
            c.setFont('Helvetica', 10)
            c.setFillColorRGB(0.4, 0.4, 0.5)
            c.drawCentredString(
                W / 2, exam_y,
                f'Examination Number: {self.candidate.exam_number}'
            )

            # ── SIGNATURES ────────────────────────────────────
            sig_y = 80
            sig_positions = [
                (W * 0.25, 'CUTEN Super Administrator'),
                (W * 0.5,  'UN Engineering Board'),
                (W * 0.75, 'Director, Certification Authority'),
            ]

            for sig_x, sig_label in sig_positions:
                c.setStrokeColorRGB(0, 0.24, 0.45)
                c.setLineWidth(1)
                c.line(sig_x - 70, sig_y + 20, sig_x + 70, sig_y + 20)
                c.setFont('Helvetica', 8)
                c.setFillColorRGB(0.4, 0.4, 0.5)
                c.drawCentredString(sig_x, sig_y + 8, sig_label)

            # ── DATE & YEAR ───────────────────────────────────
            c.setFont('Helvetica', 9)
            c.setFillColorRGB(1, 1, 1)
            c.drawCentredString(
                W / 2, 20,
                f'Issued: {datetime.utcnow().strftime("%d %B %Y")} | '
                f'CUTEN TEPEN Stage IV — 2026 Examination Cycle | '
                'Verify at cutenportal.org'
            )

            c.restoreState()

    # Build with custom canvas
    from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame

    buffer2 = io.BytesIO()
    c_obj = __import__(
        'reportlab.pdfgen.canvas', fromlist=['canvas']
    ).canvas.Canvas(buffer2, pagesize=landscape(A4))

    cert = CertificatePage(candidate, school, results, average)
    cert.build(c_obj, None)
    c_obj.save()
    buffer2.seek(0)

    filename = (
        f"CUTEN_Certificate_"
        f"{candidate.exam_number.replace('/', '_')}.pdf"
    )
    return send_file(
        buffer2,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )


# ── PUBLIC RESULT CHECKER ─────────────────────────────────────
@candidate_bp.route('/public/check/<exam_number>', methods=['GET'])
def public_result_check(exam_number):
    """Public endpoint — no auth required. Returns status only."""
    candidate = Candidate.query.filter_by(
        exam_number=exam_number.upper()
    ).first()

    if not candidate:
        return jsonify({'error': 'Examination number not found.'}), 404

    results = Result.query.filter_by(
        candidate_id=candidate.id
    ).all()

    if not results:
        return jsonify({
            'exam_number': exam_number.upper(),
            'stage': 0,
            'status': 'PENDING',
            'message': 'Results not yet released.'
        }), 200

    stage2 = any(r.stage2_released for r in results)
    stage1 = any(r.stage1_released for r in results)

    if stage2:
        total = sum(r.final_score for r in results)
        avg = round(total / len(results), 2)
        overall = 'PASS' if avg >= 50 else 'FAIL'
        return jsonify({
            'exam_number': exam_number.upper(),
            'stage': 2,
            'overall_status': overall,
            'overall_average': avg,
            'results': [r.to_dict(stage=2) for r in results]
        }), 200

    elif stage1:
        total = sum(r.final_score for r in results)
        overall = 'PASS' if all(
            r.final_score >= 50 for r in results
        ) else 'FAIL'
        return jsonify({
            'exam_number': exam_number.upper(),
            'stage': 1,
            'overall_status': overall,
            'message': 'Score breakdown coming soon.'
        }), 200

    return jsonify({
        'exam_number': exam_number.upper(),
        'stage': 0,
        'status': 'PENDING',
        'message': 'Results not yet released.'
    }), 200