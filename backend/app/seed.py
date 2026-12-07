from datetime import datetime, timedelta
from .database import Base, engine, SessionLocal
from .models import Job
Base.metadata.create_all(bind=engine)
db = SessionLocal()
samples = [
("Finance Officer", "Example Development Organization", "Addis Ababa", "Finance", "Full-time", "BA in Accounting or Finance", "3 years", "Accounting, Excel, budgeting", "Manage financial records, prepare reports and support budgeting."),
("Junior Software Developer", "Example Technology PLC", "Hawassa", "Information Technology", "Full-time", "BSc in Computer Science or related field", "0-2 years", "Python, JavaScript, SQL, Git", "Build and maintain web applications and collaborate with the development team."),
("Project Officer", "Example NGO", "Bahir Dar", "NGO", "Contract", "BA in Development Studies or related field", "2 years", "Project management, reporting, communication", "Coordinate project activities, monitor implementation and prepare reports.")
]
for title, company, loc, cat, typ, edu, exp, skills, desc in samples:
    if not db.query(Job).filter_by(title=title, company=company).first():
        db.add(Job(title=title, company=company, location=loc, category=cat, employment_type=typ,
                   education=edu, experience_level=exp, skills=skills, description=desc,
                   application_url="https://example.com/careers", source_name="Demo data",
                   source_key="seed", source_job_id=title, verification_status="unverified",
                   published_at=datetime.utcnow()-timedelta(days=1)))
db.commit(); db.close()
print("Sample jobs inserted. They are clearly marked as unverified demo data.")
