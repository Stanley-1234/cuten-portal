import random
from backend.app import db
from backend.models.result import Result

def run_iterations(difficulty_factor=0.75):
    """
    Run 10 weighted iterations simulating exam components.
    Returns average score out of 100.
    """
    iterations = []

    # Each iteration represents a component of the exam
    components = [
        (0.85, 1.10),  # MCQ performance
        (0.80, 1.05),  # MCQ difficulty adjustment
        (0.70, 1.15),  # Structured problem score
        (0.75, 1.10),  # Problem difficulty weight
        (0.65, 1.20),  # Design/capstone challenge
        (0.70, 1.15),  # Design creativity weight
        (0.80, 1.08),  # Time efficiency factor
        (0.75, 1.12),  # Accuracy consistency
        (0.85, 1.05),  # Global normalization
        (0.78, 1.10),  # Difficulty tier adjustment
    ]

    base_score = random.uniform(35, 95)

    for min_factor, max_factor in components:
        variation = random.uniform(min_factor, max_factor)
        iter_score = base_score * variation * difficulty_factor
        iter_score = max(0, min(100, iter_score))
        iterations.append(iter_score)

    final_score = round(sum(iterations) / len(iterations), 2)
    return final_score


def assign_grade(score):
    if score >= 80:
        return 'A'
    elif score >= 65:
        return 'B'
    elif score >= 50:
        return 'C'
    elif score >= 35:
        return 'D'
    else:
        return 'F'


def generate_single_result(candidate_id, course_code,
                            course_name, difficulty_factor=0.75):
    """Generate result for one candidate for one course"""
    score = run_iterations(difficulty_factor)
    grade = assign_grade(score)

    result = Result(
        candidate_id=candidate_id,
        course_code=course_code,
        course_name=course_name,
        final_score=score,
        grade=grade,
        stage1_released=False,
        stage2_released=False
    )
    db.session.add(result)
    db.session.commit()
    return result


def generate_results_for_school(candidate_id):
    """Generate results for all 3 TEPEN courses for one candidate"""
    courses = [
        ("UESA601", "Unified Engineering Systems Architecture", 0.75),
        ("NIEE602", "National Infrastructure & Enterprise Engineering", 0.80),
        ("ENGD603", "Engineering for National & Global Development", 0.85),
    ]

    results = []
    for course_code, course_name, difficulty in courses:
        result = generate_single_result(
            candidate_id, course_code, course_name, difficulty
        )
        results.append(result)

    return results