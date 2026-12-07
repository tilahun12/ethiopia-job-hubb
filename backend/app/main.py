from contextlib import asynccontextmanager
from datetime import datetime, date
from pathlib import Path
import hashlib, re, os
from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from apscheduler.schedulers.background import BackgroundScheduler
from .config import settings
from .database import Base, engine, get_db, SessionLocal
from .models import User, Job, JobSeekerProfile, EmployerProfile, SavedJob, JobApplication, JobAlert, CrawlerSource, CrawlerLog
from .schemas import UserCreate, UserOut, Token, JobCreate, JobOut, AlertCreate, EmployerCreate
from .security import hash_password, verify_password, create_access_token, get_current_user, require_roles
from .crawler import run_source
from .cv import extract_text, extract_skills

scheduler = BackgroundScheduler(timezone="Africa/Addis_Ababa")

def expire_jobs():
    db = SessionLocal()
    try:
        today = date.today()
        db.query(Job).filter(Job.deadline.isnot(None), Job.deadline < today).update({"is_active": False})
        db.commit()
    finally:
        db.close()

def crawl_enabled_sources():
    db = SessionLocal()
    try:
        for source in db.query(CrawlerSource).filter_by(enabled=True, terms_confirmed=True).all():
            try: run_source(db, source)
            except Exception: pass
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        if not db.query(User).filter_by(email=settings.admin_email.lower()).first():
            db.add(User(email=settings.admin_email.lower(), full_name="System Administrator",
                        hashed_password=hash_password(settings.admin_password), role="admin"))
            db.commit()
    finally:
        db.close()
    scheduler.add_job(expire_jobs, "interval", hours=6, id="expire_jobs", replace_existing=True)
    scheduler.add_job(crawl_enabled_sources, "interval", minutes=max(15, settings.crawler_interval_minutes),
                      id="crawl_sources", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin, "http://localhost:3000"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok", "service": "ethiopia-job-hub-api"}

@app.post("/api/auth/register", response_model=UserOut)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if data.role not in ("job_seeker", "employer"):
        raise HTTPException(400, "Invalid account role")
    email = data.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "Email is already registered")
    user = User(email=email, full_name=data.full_name, hashed_password=hash_password(data.password), role=data.role)
    db.add(user); db.flush()
    if data.role == "job_seeker":
        db.add(JobSeekerProfile(user_id=user.id))
    else:
        db.add(EmployerProfile(user_id=user.id, company_name=data.full_name))
    db.commit(); db.refresh(user)
    return user

@app.post("/api/auth/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=form.username.lower()).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_access_token(str(user.id)), "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@app.get("/api/jobs", response_model=list[JobOut])
def list_jobs(q: str | None = None, location: str | None = None, region: str | None = None,
              category: str | None = None, employment_type: str | None = None,
              work_mode: str | None = None, experience: str | None = None,
              education: str | None = None, salary_min: float | None = None,
              published_days: int | None = Query(None, ge=1, le=365),
              sort: str = "newest", page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
              db: Session = Depends(get_db)):
    query = db.query(Job).filter(Job.is_active.is_(True))
    if q:
        terms = [x for x in re.split(r"\s+", q.strip()) if x]
        for term in terms:
            pattern = f"%{term}%"
            query = query.filter(or_(Job.title.ilike(pattern), Job.company.ilike(pattern),
                Job.description.ilike(pattern), Job.skills.ilike(pattern), Job.category.ilike(pattern)))
    if location: query = query.filter(Job.location.ilike(f"%{location}%"))
    if region: query = query.filter(Job.region.ilike(f"%{region}%"))
    if category: query = query.filter(Job.category.ilike(f"%{category}%"))
    if employment_type: query = query.filter(Job.employment_type == employment_type)
    if work_mode: query = query.filter(Job.work_mode == work_mode)
    if experience: query = query.filter(Job.experience_level.ilike(f"%{experience}%"))
    if education: query = query.filter(Job.education.ilike(f"%{education}%"))
    if salary_min is not None: query = query.filter(Job.salary_max >= salary_min)
    if published_days: query = query.filter(Job.published_at >= datetime.utcnow().replace(microsecond=0) - __import__("datetime").timedelta(days=published_days))
    if sort == "deadline": query = query.order_by(Job.deadline.asc().nullslast())
    elif sort == "company": query = query.order_by(Job.company.asc())
    else: query = query.order_by(Job.published_at.desc())
    return query.offset((page-1)*page_size).limit(page_size).all()

@app.get("/api/jobs/count")
def job_count(db: Session = Depends(get_db)):
    return {"total": db.query(Job).filter_by(is_active=True).count()}

@app.get("/api/jobs/{job_id}", response_model=JobOut)
def job_detail(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or not job.is_active: raise HTTPException(404, "Job not found")
    return job

@app.post("/api/jobs", response_model=JobOut)
def create_job(data: JobCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("employer", "admin"))):
    employer = db.query(EmployerProfile).filter_by(user_id=user.id).first()
    job = Job(**data.model_dump(), source_name=employer.company_name if employer else "Platform",
              source_key="employer", source_job_id=hashlib.sha256(f"{user.id}:{data.title}:{datetime.utcnow()}".encode()).hexdigest(),
              verification_status="unverified", employer_id=employer.id if employer else None)
    db.add(job); db.commit(); db.refresh(job); return job

@app.post("/api/jobs/{job_id}/save")
def save_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not db.get(Job, job_id): raise HTTPException(404, "Job not found")
    if not db.query(SavedJob).filter_by(user_id=user.id, job_id=job_id).first():
        db.add(SavedJob(user_id=user.id, job_id=job_id)); db.commit()
    return {"saved": True}

@app.get("/api/me/saved-jobs")
def saved_jobs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Job).join(SavedJob, SavedJob.job_id == Job.id).filter(SavedJob.user_id == user.id).all()

@app.post("/api/jobs/{job_id}/apply")
def apply_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles("job_seeker"))):
    if not db.get(Job, job_id): raise HTTPException(404, "Job not found")
    existing = db.query(JobApplication).filter_by(user_id=user.id, job_id=job_id).first()
    if existing: return {"status": existing.status, "message": "Application already recorded"}
    db.add(JobApplication(user_id=user.id, job_id=job_id)); db.commit()
    return {"status": "submitted", "message": "Application tracking entry created. Follow the employer's application instructions."}

@app.post("/api/me/alerts")
def create_alert(data: AlertCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if data.frequency not in ("daily", "weekly"): raise HTTPException(400, "Frequency must be daily or weekly")
    alert = JobAlert(user_id=user.id, **data.model_dump()); db.add(alert); db.commit(); db.refresh(alert)
    return {"id": alert.id, "message": "Job alert saved"}

@app.post("/api/me/cv")
async def upload_cv(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(require_roles("job_seeker"))):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".pdf", ".docx"): raise HTTPException(400, "Upload a PDF or DOCX file")
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "CV exceeds upload limit")
    safe_name = f"user_{user.id}_{hashlib.sha256(content).hexdigest()[:16]}{suffix}"
    path = Path(settings.upload_dir) / safe_name
    path.write_bytes(content)
    try:
        text = extract_text(str(path))
    except Exception:
        path.unlink(missing_ok=True); raise HTTPException(400, "Could not read CV document")
    skills = extract_skills(text)
    profile = db.query(JobSeekerProfile).filter_by(user_id=user.id).first()
    profile.cv_filename = safe_name
    profile.skills = ", ".join(skills)
    db.commit()
    return {"filename": safe_name, "detected_skills": skills, "note": "Review extracted skills for accuracy."}

@app.get("/api/me/recommendations")
def recommendations(db: Session = Depends(get_db), user: User = Depends(require_roles("job_seeker"))):
    profile = db.query(JobSeekerProfile).filter_by(user_id=user.id).first()
    skills = {s.strip().lower() for s in (profile.skills or "").split(",") if s.strip()}
    jobs = db.query(Job).filter_by(is_active=True).order_by(Job.published_at.desc()).limit(300).all()
    ranked = []
    for job in jobs:
        job_skills = {s.strip().lower() for s in (job.skills or "").split(",") if s.strip()}
        text = f"{job.title} {job.description}".lower()
        overlap = len(skills & job_skills)
        inferred = sum(1 for s in skills if s in text)
        score = min(100, round(100 * (overlap + inferred * 0.5) / max(1, len(skills)))) if skills else 0
        ranked.append({"job": job, "match_score": score})
    ranked.sort(key=lambda x: (x["match_score"], x["job"].published_at), reverse=True)
    return ranked[:30]

@app.post("/api/employer/profile")
def employer_profile(data: EmployerCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("employer"))):
    profile = db.query(EmployerProfile).filter_by(user_id=user.id).first()
    profile.company_name = data.company_name; profile.website = data.website; profile.description = data.description
    db.commit(); return {"message": "Employer profile updated"}

@app.get("/api/admin/stats")
def admin_stats(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return {"users": db.query(User).count(), "employers": db.query(EmployerProfile).count(),
            "active_jobs": db.query(Job).filter_by(is_active=True).count(),
            "expired_jobs": db.query(Job).filter_by(is_active=False).count(),
            "sources": db.query(CrawlerSource).count(), "crawler_errors": db.query(CrawlerLog).filter_by(status="error").count()}

@app.post("/api/admin/sources")
def add_source(name: str = Form(...), url: str = Form(...), source_type: str = Form("rss"),
               terms_confirmed: bool = Form(False), db: Session = Depends(get_db),
               user: User = Depends(require_roles("admin"))):
    if source_type not in ("rss", "json"): raise HTTPException(400, "Supported types: rss, json")
    if not url.startswith("https://"): raise HTTPException(400, "Only HTTPS source URLs are accepted")
    if not terms_confirmed: raise HTTPException(400, "Confirm that you have permission to collect from this source")
    src = CrawlerSource(name=name, url=url, source_type=source_type, terms_confirmed=True, enabled=True)
    db.add(src); db.commit(); db.refresh(src); return {"id": src.id, "message": "Source registered"}

@app.post("/api/admin/sources/{source_id}/run")
def run_crawler(source_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    source = db.get(CrawlerSource, source_id)
    if not source: raise HTTPException(404, "Source not found")
    try: count = run_source(db, source)
    except Exception as exc: raise HTTPException(400, str(exc))
    return {"jobs_added": count}

@app.get("/api/admin/sources")
def list_sources(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return db.query(CrawlerSource).all()
