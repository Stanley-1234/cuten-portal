# CUTEN Portal
## Countries Universities Technical Examination of Nations

UN-backed national engineering licensing examination portal.
Modelled after USMLE. Built with Flask + SQLite + HTML/CSS/JS.

### Program
- 6-year multi-discipline engineering program
- Disciplines: Chemical, Civil, AI/ML, Data Analysis, Cybersecurity
- Steps I–IV (300L–600L)
- 37 universities across Nigeria (36 states + FCT)

### Active Scope
- TEPEN Stage IV (600 Level)
- TUNIPORT pilot (Rivers State)
- 3 courses: UESA 601, NIEE 602, ENGD 603

### Tech Stack
- Backend: Python Flask
- Database: SQLite (dev) → PostgreSQL (prod)
- Frontend: HTML5 / CSS3 / Vanilla JS
- Payment: Paystack
- Email: Mailtrap (dev)

### Setup
1. Clone repo
2. Create virtual environment: python -m venv venv
3. Activate: venv\Scripts\activate (Windows)
4. Install: pip install -r requirements.txt
5. Copy .env.example to .env and fill credentials
6. Run: flask run

### Build Phases
- [x] Phase 1 — Project Structure
- [ ] Phase 2 — Database Models
- [ ] Phase 3 — Seed Script
- [ ] Phase 4 — Auth Routes
- [ ] Phase 5 — Email System
- [ ] Phase 6 — Paystack Integration
- [ ] Phase 7 — Score Engine
- [ ] Phase 8 — Result Routes
- [ ] Phase 9 — Download Routes
- [ ] Phase 10 — Frontend
- [ ] Phase 11 — Candidate Dashboard
- [ ] Phase 12 — Admin Dashboards
- [ ] Phase 13 — Connect Frontend to Backend
- [ ] Phase 14 — Testing
- [ ] Phase 15 — Deploy