from datetime import datetime

from pydantic import BaseModel, EmailStr, HttpUrl, Field


# ---------- Auth ----------

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ApiKeyOut(BaseModel):
    api_key: str
    label: str
    note: str = "Store this key now -- it will not be shown again."


# ---------- Scans ----------

class ScanCreateRequest(BaseModel):
    url: HttpUrl
    multi_page: bool = True
    device: str = "desktop"


class ScanStatusOut(BaseModel):
    id: str
    root_url: str
    status: str
    progress_percent: int
    pages_scanned: int

    class Config:
        from_attributes = True


class IssueOut(BaseModel):
    category: str
    issue_type: str
    severity: str
    message: str
    recommendation: str | None
    page_url: str | None

    class Config:
        from_attributes = True


class ScanResultOut(BaseModel):
    id: str
    root_url: str
    status: str
    overall_score: float | None
    seo_score: float | None
    performance_score: float | None
    accessibility_score: float | None
    best_practices_score: float | None
    pages_scanned: int
    created_at: datetime
    completed_at: datetime | None
    issues: list[IssueOut] = []

    class Config:
        from_attributes = True


class ScanHistoryItem(BaseModel):
    id: str
    root_url: str
    overall_score: float | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TrendPoint(BaseModel):
    scan_id: str
    date: datetime
    overall_score: float | None
