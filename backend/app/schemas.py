from datetime import datetime, date
from pydantic import BaseModel, EmailStr, ConfigDict, Field

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8)
    role: str = "job_seeker"

class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class JobCreate(BaseModel):
    title: str
    company: str
    location: str = "Ethiopia"
    region: str | None = None
    category: str | None = None
    employment_type: str = "Full-time"
    work_mode: str = "Onsite"
    experience_level: str | None = None
    education: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    description: str
    responsibilities: str | None = None
    requirements: str | None = None
    skills: str = ""
    application_url: str
    deadline: date | None = None

class JobOut(JobCreate):
    id: int
    source_name: str
    source_url: str | None
    verification_status: str
    published_at: datetime
    is_active: bool
    model_config = ConfigDict(from_attributes=True)

class AlertCreate(BaseModel):
    query: str = ""
    location: str | None = None
    frequency: str = "daily"

class EmployerCreate(BaseModel):
    company_name: str
    website: str | None = None
    description: str | None = None
