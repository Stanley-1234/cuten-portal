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
        overall_status = 'PASS' if average >= 50 else 'FAIL'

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