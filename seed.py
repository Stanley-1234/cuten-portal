import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from backend.models.payment import Payment
from backend.app import create_app, db
from backend.models.school import School
from backend.models.admin import Admin
from backend.models.candidate import Candidate
from backend.models.token import Token
from backend.models.timetable import Timetable
import random
import string
from datetime import date, time
from datetime import datetime

app = create_app()

# ─────────────────────────────────────────────
# NAME POOLS
# ─────────────────────────────────────────────

first_names_male = [
    "Chukwuemeka", "Oluwaseun", "Abdullahi", "Emeka", "Tochukwu",
    "Babatunde", "Usman", "Ifeanyi", "Kayode", "Musa", "Chigozie",
    "Adebayo", "Ibrahim", "Nnamdi", "Taiwo", "Suleiman", "Obinna",
    "Femi", "Yusuf", "Chidi", "Rotimi", "Hamza", "Uchenna", "Segun",
    "Aliyu", "Tobechukwu", "Lanre", "Bashir", "Ikenna", "Dayo"
]

first_names_female = [
    "Adaeze", "Fatimah", "Ngozi", "Aminat", "Chidinma", "Folake",
    "Hauwa", "Nneka", "Aisha", "Chiamaka", "Bukola", "Zainab",
    "Adaora", "Shade", "Maryam", "Ugochi", "Temitope", "Halima",
    "Obiageli", "Chisom", "Kemi", "Ramatu", "Ifeoma", "Yetunde",
    "Safiya", "Adannaya", "Ronke", "Bilkisu", "Amarachi", "Nkechi"
]

middle_names_male = [
    "Chukwudi", "Oluwafemi", "Abdulrahman", "Emenike", "Tochukwuka",
    "Babajide", "Usama", "Ifeanyichukwu", "Kayodeji", "Mustapha",
    "Chigozirim", "Adebisi", "Ibraheem", "Nnamdieze", "Sulaimanu",
    "Obinnaya", "Femidayo", "Yusupha", "Chidozie", "Rotimidayo",
    "Hamzat", "Uchendu", "Segunleke", "Aliyusman", "Tobenna",
    "Lanrewaju", "Bashiru", "Ikechukwu", "Dayokun", "Chukwuebuka",
    "Oluwasegun", "Abdulkadir", "Emenikechi", "Tochukwuoma",
    "Babatope", "Usamatu", "Ifeanyi", "Kayodeola", "Mustaphael", "Taiwo"
]

middle_names_female = [
    "Adaeze", "Fatimat", "Ngozichukwuka", "Ameenat", "Chidimma",
    "Folakemi", "Hauwanat", "Nnekaenyi", "Aishah", "Chiamakachi",
    "Bukolami", "Zainabu", "Adaobiageli", "Shadeola", "Maryamu",
    "Ugochisom", "Temilola", "Halimat", "Obiageli", "Chisomaga",
    "Kemilola", "Ramatulai", "Ifeomachi", "Yetundemi", "Safiyatu",
    "Adannayaoma", "Ronkemi", "Bilkisumi", "Amarachukwu", "Nkechinyere",
    "Adaobi", "Fatimatu", "Ngozika", "Aminata", "Chidinmaoge",
    "Folakelewa", "Hauwauzoma", "Nnekachi", "Aishat", "Chiamakaoge"
]

last_names = [
    "Okonkwo", "Abubakar", "Adeyemi", "Nwachukwu", "Musa",
    "Okafor", "Ibrahim", "Adeleke", "Eze", "Bello", "Obi",
    "Adewale", "Usman", "Chukwu", "Fashola", "Nwosu", "Garba",
    "Adeola", "Okeke", "Sani", "Ihejirika", "Olawale", "Dankwambo",
    "Onyekachi", "Aliyu", "Ogundimu", "Tanko", "Ezenwachi",
    "Salami", "Danjuma", "Nwankwo", "Ogundele", "Yakubu",
    "Obiora", "Lawal", "Adekunle", "Haruna", "Oduya", "Mahmoud", "Okoye"
]

# ─────────────────────────────────────────────
# ALL 37 TUNI UNIVERSITIES
# ─────────────────────────────────────────────

SCHOOLS = [
    {"name": "Technical University of Umuahia",     "short_name": "TUNIUMO",    "state": "Abia",        "code": "3847", "is_live": False},
    {"name": "Technical University of Yola",         "short_name": "TUNIYOLA",   "state": "Adamawa",     "code": "6215", "is_live": False},
    {"name": "Technical University of Uyo",          "short_name": "TUNIUYO",    "state": "Akwa Ibom",   "code": "9043", "is_live": False},
    {"name": "Technical University of Awka",         "short_name": "TUNIAWKA",   "state": "Anambra",     "code": "2761", "is_live": False},
    {"name": "Technical University of Bauchi",       "short_name": "TUNIBAUCHI", "state": "Bauchi",      "code": "5198", "is_live": False},
    {"name": "Technical University of Yenagoa",      "short_name": "TUNIYENA",   "state": "Bayelsa",     "code": "7432", "is_live": False},
    {"name": "Technical University of Makurdi",      "short_name": "TUNIMAK",    "state": "Benue",       "code": "4856", "is_live": False},
    {"name": "Technical University of Maiduguri",    "short_name": "TUNIMAID",   "state": "Borno",       "code": "1637", "is_live": False},
    {"name": "Technical University of Calabar",      "short_name": "TUNICALA",   "state": "Cross River", "code": "8924", "is_live": False},
    {"name": "Technical University of Asaba",        "short_name": "TUNISABA",   "state": "Delta",       "code": "3571", "is_live": False},
    {"name": "Technical University of Abakaliki",    "short_name": "TUNIABAK",   "state": "Ebonyi",      "code": "6089", "is_live": False},
    {"name": "Technical University of Benin",        "short_name": "TUNIBENIN",  "state": "Edo",         "code": "2345", "is_live": False},
    {"name": "Technical University of Ado-Ekiti",    "short_name": "TUNIADO",    "state": "Ekiti",       "code": "7813", "is_live": False},
    {"name": "Technical University of Enugu",        "short_name": "TUNIENUGU",  "state": "Enugu",       "code": "4502", "is_live": False},
    {"name": "Technical University of Gombe",        "short_name": "TUNIGOMBE",  "state": "Gombe",       "code": "9167", "is_live": False},
    {"name": "Technical University of Owerri",       "short_name": "TUNIOWER",   "state": "Imo",         "code": "5784", "is_live": False},
    {"name": "Technical University of Dutse",        "short_name": "TUNIDUTSE",  "state": "Jigawa",      "code": "1923", "is_live": False},
    {"name": "Technical University of Kaduna",       "short_name": "TUNIKAD",    "state": "Kaduna",      "code": "8456", "is_live": False},
    {"name": "Technical University of Kano",         "short_name": "TUNIKANO",   "state": "Kano",        "code": "3092", "is_live": False},
    {"name": "Technical University of Katsina",      "short_name": "TUNIKATS",   "state": "Katsina",     "code": "6741", "is_live": False},
    {"name": "Technical University of Birnin Kebbi", "short_name": "TUNIBIRN",   "state": "Kebbi",       "code": "2189", "is_live": False},
    {"name": "Technical University of Lokoja",       "short_name": "TUNILOKO",   "state": "Kogi",        "code": "7534", "is_live": False},
    {"name": "Technical University of Ilorin",       "short_name": "TUNIILOR",   "state": "Kwara",       "code": "4278", "is_live": False},
    {"name": "Technical University of Ikeja",        "short_name": "TUNIIKEJA",  "state": "Lagos",       "code": "9615", "is_live": False},
    {"name": "Technical University of Lafia",        "short_name": "TUNILAF",    "state": "Nasarawa",    "code": "1847", "is_live": False},
    {"name": "Technical University of Minna",        "short_name": "TUNIMINNA",  "state": "Niger",       "code": "5362", "is_live": False},
    {"name": "Technical University of Abeokuta",     "short_name": "TUNIABEO",   "state": "Ogun",        "code": "8097", "is_live": False},
    {"name": "Technical University of Akure",        "short_name": "TUNIAKURE",  "state": "Ondo",        "code": "3724", "is_live": False},
    {"name": "Technical University of Osogbo",       "short_name": "TUNIOSOG",   "state": "Osun",        "code": "6453", "is_live": False},
    {"name": "Technical University of Ibadan",       "short_name": "TUNIIBAD",   "state": "Oyo",         "code": "2916", "is_live": False},
    {"name": "Technical University of Jos",          "short_name": "TUNIJOS",    "state": "Plateau",     "code": "7281", "is_live": False},
    {"name": "Technical University of Port Harcourt","short_name": "TUNIPORT",   "state": "Rivers",      "code": "9261", "is_live": True},
    {"name": "Technical University of Sokoto",       "short_name": "TUNISOKO",   "state": "Sokoto",      "code": "4738", "is_live": False},
    {"name": "Technical University of Jalingo",      "short_name": "TUNIJAL",    "state": "Taraba",      "code": "1594", "is_live": False},
    {"name": "Technical University of Damaturu",     "short_name": "TUNIDAMA",   "state": "Yobe",        "code": "8372", "is_live": False},
    {"name": "Technical University of Gusau",        "short_name": "TUNIGUS",    "state": "Zamfara",     "code": "5049", "is_live": False},
    {"name": "Technical University of Abuja",        "short_name": "TUNIABUJA",  "state": "FCT",         "code": "3816", "is_live": False},
]

# ─────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────

generated_names = set()

def generate_unique_name():
    attempts = 0
    while attempts < 1000:
        gender = random.choice(['male', 'female'])
        if gender == 'male':
            first = random.choice(first_names_male)
            middle = random.choice(middle_names_male)
        else:
            first = random.choice(first_names_female)
            middle = random.choice(middle_names_female)
        last = random.choice(last_names)
        full_name = f"{first} {middle} {last}"
        if full_name not in generated_names:
            generated_names.add(full_name)
            return full_name
        attempts += 1
    # Fallback with random suffix
    return f"{first} {middle} {last} {random.randint(1,99)}"

def generate_token():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=20))

def generate_exam_number(school_code, slot):
    return f"CUTEN/STEP4/26/{school_code}/{str(slot).zfill(3)}"

def generate_username(full_name, existing_usernames):
    parts = full_name.lower().split()
    base = parts[0] + parts[-1]
    base = ''.join(c for c in base if c.isalnum())
    username = base
    counter = 1
    while username in existing_usernames:
        username = f"{base}{counter}"
        counter += 1
    existing_usernames.add(username)
    return username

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

# ─────────────────────────────────────────────
# SEED FUNCTION
# ─────────────────────────────────────────────

def seed():
    with app.app_context():
        print("🗑️  Clearing existing data...")
        db.drop_all()
        db.create_all()
        print("✅ Tables created fresh")

        existing_usernames = set()

        # ── SUPER ADMIN ──────────────────────────────
        print("\n👤 Creating Super Admin...")
        super_admin = Admin(
            username="cuten_superadmin",
            email="superadmin@cuten.org",
            role="super_admin",
            school_id=None
        )
        super_admin.set_password("CutenAdmin@2026")
        db.session.add(super_admin)
        db.session.flush()
        existing_usernames.add("cuten_superadmin")
        print("   ✅ Super Admin created")
        print("   Username: cuten_superadmin")
        print("   Password: CutenAdmin@2026")

        # ── SCHOOLS + ADMINS + CANDIDATES ────────────
        print("\n🏫 Seeding 37 schools...")

        for school_data in SCHOOLS:
            # Create school
            school = School(
                name=school_data["name"],
                short_name=school_data["short_name"],
                state=school_data["state"],
                code=school_data["code"],
                is_live=school_data["is_live"]
            )
            db.session.add(school)
            db.session.flush()

            # Create TUNI admin for this school
            admin_username = f"admin_{school_data['short_name'].lower()}"
            tuni_admin = Admin(
                username=admin_username,
                email=f"{school_data['short_name'].lower()}@cuten.org",
                role="tuni_admin",
                school_id=school.id
            )
            tuni_admin.set_password("TuniAdmin@2026")
            db.session.add(tuni_admin)
            existing_usernames.add(admin_username)

            # Skip seeding candidates for TUNIPORT (live school)
           # TUNIPORT — live school, no seeding
            if school_data["is_live"]:
                print(f"   🔴 {school_data['short_name']} — LIVE school, skipping candidate seed")
                continue

            # ── Seeded schools — mark as paid + generate tokens ──
            payment = Payment(
                school_id=school.id,
                paystack_reference=f"SEEDED_REF_{school_data['code']}",
                amount=400000,
                status='success',
                paid_at=datetime.utcnow()
            )
            db.session.add(payment)
            db.session.flush()

            # Generate 20 tokens (pre-used)
            token_list = []
            for _ in range(20):
                tok_str = generate_token()
                tok = Token(
                    token=tok_str,
                    school_id=school.id,
                    is_used=True
                )
                db.session.add(tok)
                db.session.flush()
                token_list.append(tok)

            # Generate 20 candidates
            slots = random.sample(range(1, 21), 20)
            for i, slot in enumerate(slots):
                full_name = generate_unique_name()
                username = generate_username(full_name, existing_usernames)
                exam_number = generate_exam_number(school_data["code"], slot)

                candidate = Candidate(
                    full_name=full_name,
                    username=username,
                    password_hash="seeded_no_login",
                    email=f"{school_data['short_name'].lower()}@cuten.org",
                    phone=None,
                    exam_number=exam_number,
                    school_id=school.id,
                    token_id=token_list[i].id,
                    slot=slot,
                    is_verified=True,
                    is_seeded=True
                )
                db.session.add(candidate)
                db.session.flush()
                token_list[i].used_by = candidate.id

            print(f"   ✅ {school_data['short_name']} ({school_data['state']}) — 20 candidates + PAID")

        # ── TIMETABLE ─────────────────────────────────
        print("\n📅 Creating exam timetable...")

        timetable_entries = [
            {
                "course_code": "UESA601",
                "course_name": "Unified Engineering Systems Architecture",
                "exam_date": date(2026, 5, 10),
                "start_time": time(9, 0),
                "end_time": time(12, 0),
                "difficulty_factor": 0.75
            },
            {
                "course_code": "NIEE602",
                "course_name": "National Infrastructure & Enterprise Engineering",
                "exam_date": date(2026, 5, 13),
                "start_time": time(9, 0),
                "end_time": time(12, 30),
                "difficulty_factor": 0.80
            },
            {
                "course_code": "ENGD603",
                "course_name": "Engineering for National & Global Development",
                "exam_date": date(2026, 5, 16),
                "start_time": time(9, 0),
                "end_time": time(13, 0),
                "difficulty_factor": 0.85
            },
        ]

        for entry in timetable_entries:
            timetable = Timetable(
                course_code=entry["course_code"],
                course_name=entry["course_name"],
                exam_date=entry["exam_date"],
                start_time=entry["start_time"],
                end_time=entry["end_time"],
                difficulty_factor=entry["difficulty_factor"]
            )
            db.session.add(timetable)
            print(f"   ✅ {entry['course_code']} — {entry['exam_date']}")

        # ── COMMIT ────────────────────────────────────
        db.session.commit()

        # ── SUMMARY ───────────────────────────────────
        print("\n" + "="*50)
        print("🎉 CUTEN DATABASE SEEDED SUCCESSFULLY")
        print("="*50)
        print(f"✅ Schools:     {School.query.count()}")
        print(f"✅ Admins:      {Admin.query.count()}")
        print(f"✅ Candidates:  {Candidate.query.count()}")
        print(f"✅ Timetable:   {Timetable.query.count()} entries")
        print("="*50)
        print("\n🔑 SUPER ADMIN CREDENTIALS")
        print("   Username: cuten_superadmin")
        print("   Password: CutenAdmin@2026")
        print("\n🔑 TUNI ADMIN CREDENTIALS (all schools)")
        print("   Username: admin_[shortname] e.g. admin_tuniport")
        print("   Password: TuniAdmin@2026")
        print("\n⚠️  Change all passwords before going live!")
        print("="*50)

if __name__ == '__main__':
    seed()