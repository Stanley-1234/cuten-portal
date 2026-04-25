from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required, get_jwt
from backend.app import db
from backend.models.school import School
from backend.models.candidate import Candidate
from backend.models.result import Result
from backend.models.timetable import Timetable
from backend.utils.score_engine import generate_results_for_school
from functools import wraps
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

superadmin_bp = Blueprint('superadmin', __name__)


def require_super_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get('role') != 'super_admin':
            return jsonify({'error': 'Super Admin access only'}), 403
        return fn(*args, **kwargs)
    return wrapper


# ── ALL SCHOOLS ───────────────────────────────────────────────
@superadmin_bp.route('/schools', methods=['GET'])
@jwt_required()
@require_super_admin
def get_schools():
    schools = School.query.order_by(School.state).all()
    result = []
    for school in schools:
        candidate_count = Candidate.query.filter_by(
            school_id=school.id
        ).count()
        result.append({
            **school.to_dict(),
            'candidate_count': candidate_count
        })
    return jsonify({'schools': result, 'total': len(result)}), 200


# ── ALL CANDIDATES ────────────────────────────────────────────
@superadmin_bp.route('/candidates', methods=['GET'])
@jwt_required()
@require_super_admin
def get_all_candidates():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    school_id = request.args.get('school_id', type=int)

    query = Candidate.query
    if school_id:
        query = query.filter_by(school_id=school_id)

    candidates = query.paginate(page=page, per_page=per_page)

    return jsonify({
        'candidates': [c.to_dict() for c in candidates.items],
        'total': candidates.total,
        'pages': candidates.pages,
        'current_page': page
    }), 200


# ── GENERATE RESULTS FOR ALL SCHOOLS ──────────────────────────
@superadmin_bp.route('/results/generate', methods=['POST'])
@jwt_required()
@require_super_admin
def generate_all_results():
    schools = School.query.all()
    total_generated = 0

    for school in schools:
        candidates = Candidate.query.filter_by(
            school_id=school.id
        ).all()
        for candidate in candidates:
            existing = Result.query.filter_by(
                candidate_id=candidate.id
            ).count()
            if existing == 0:
                generate_results_for_school(candidate.id)
                total_generated += 1

    return jsonify({
        'message': f'Results generated for {total_generated} candidates',
        'total': total_generated
    }), 200


# ── STAGE 1 RELEASE — PASS/FAIL ONLY ─────────────────────────
@superadmin_bp.route('/results/release/stage1', methods=['POST'])
@jwt_required()
@require_super_admin
def release_stage1():
    results = Result.query.all()
    count = 0
    for result in results:
        if not result.stage1_released:
            result.stage1_released = True
            count += 1
    db.session.commit()

    return jsonify({
        'message': f'Stage 1 released. {count} results now showing PASS/FAIL status.',
        'count': count
    }), 200


# ── STAGE 2 RELEASE — FULL BREAKDOWN ─────────────────────────
@superadmin_bp.route('/results/release/stage2', methods=['POST'])
@jwt_required()
@require_super_admin
def release_stage2():
    results = Result.query.filter_by(stage1_released=True).all()
    count = 0
    for result in results:
        if not result.stage2_released:
            result.stage2_released = True
            count += 1
    db.session.commit()

    return jsonify({
        'message': f'Stage 2 released. Full score breakdown now visible.',
        'count': count
    }), 200


# ── NATIONAL LEADERBOARD ──────────────────────────────────────
@superadmin_bp.route('/leaderboard', methods=['GET'])
@jwt_required()
@require_super_admin
def national_leaderboard():
    schools = School.query.all()
    leaderboard = []

    for school in schools:
        candidates = Candidate.query.filter_by(school_id=school.id).all()
        school_scores = []

        for candidate in candidates:
            results = Result.query.filter_by(
                candidate_id=candidate.id,
                stage2_released=True
            ).all()
            if results and len(results) == 3:
                avg = sum(r.final_score for r in results) / 3
                school_scores.append(avg)

        if school_scores:
            school_avg = round(sum(school_scores) / len(school_scores), 2)
            pass_count = sum(1 for s in school_scores if s >= 50)
            leaderboard.append({
                'school': school.to_dict(),
                'average_score': school_avg,
                'candidates_scored': len(school_scores),
                'pass_count': pass_count,
                'fail_count': len(school_scores) - pass_count,
                'pass_rate': round((pass_count / len(school_scores)) * 100, 1)
            })

    leaderboard.sort(key=lambda x: x['average_score'], reverse=True)
    for i, entry in enumerate(leaderboard, 1):
        entry['rank'] = i

    return jsonify({
        'leaderboard': leaderboard,
        'total_schools': len(leaderboard)
    }), 200


# ── TIMETABLE MANAGEMENT ──────────────────────────────────────
@superadmin_bp.route('/timetable', methods=['GET'])
@jwt_required()
@require_super_admin
def get_timetable():
    entries = Timetable.query.order_by(Timetable.exam_date).all()
    return jsonify({'timetable': [e.to_dict() for e in entries]}), 200


@superadmin_bp.route('/timetable/complete/<int:timetable_id>', methods=['POST'])
@jwt_required()
@require_super_admin
def mark_exam_complete(timetable_id):
    entry = Timetable.query.get(timetable_id)
    if not entry:
        return jsonify({'error': 'Timetable entry not found'}), 404

    entry.is_completed = True
    db.session.commit()

    # Auto-trigger score engine
    candidates = Candidate.query.all()
    generated = 0
    for candidate in candidates:
        existing = Result.query.filter_by(
            candidate_id=candidate.id,
            course_code=entry.course_code
        ).first()
        if not existing:
            from backend.utils.score_engine import generate_single_result
            generate_single_result(candidate.id, entry.course_code,
                                   entry.course_name, entry.difficulty_factor)
            generated += 1

    return jsonify({
        'message': f'Exam marked complete. Scores generated for {generated} candidates.',
        'course': entry.course_code,
        'generated': generated
    }), 200


# ── DOWNLOAD NATIONAL RESULTS ─────────────────────────────────
@superadmin_bp.route('/results/download', methods=['GET'])
@jwt_required()
@require_super_admin
def download_national_results():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "National Results"

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill("solid", fgColor="003d73")
    center = Alignment(horizontal='center')

    ws.merge_cells('A1:I1')
    ws['A1'] = 'CUTEN PORTAL — TEPEN STAGE IV — NATIONAL RESULTS 2026'
    ws['A1'].font = Font(bold=True, size=14, color="003d73")
    ws['A1'].alignment = center
    ws.append([])

    headers = ['S/N', 'State', 'University', 'Exam Number',
               'Full Name', 'UESA 601', 'NIEE 602',
               'ENGD 603', 'Average', 'Status']
    ws.append(headers)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center

    row_num = 1
    schools = School.query.order_by(School.state).all()

    for school in schools:
        candidates = Candidate.query.filter_by(school_id=school.id).all()
        for candidate in candidates:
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

            ws.append([row_num, school.state, school.short_name,
                       candidate.exam_number, candidate.full_name,
                       uesa, niee, engd, average, status])
            row_num += 1

    # Column widths
    widths = [6, 14, 14, 28, 30, 10, 10, 10, 10, 10]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[
            openpyxl.utils.get_column_letter(i)
        ].width = w

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    return send_file(buffer, as_attachment=True,
                     download_name="CUTEN_National_Results_2026.xlsx",
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')