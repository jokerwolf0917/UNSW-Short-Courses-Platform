from pydantic import BaseModel

class CredentialOut(BaseModel):
    id: int
    title: str
    issuer: str | None = None
    issueDate: str | None = None
    pdfUrl: str
    class Config:
        from_attributes = True

class ProgressSummaryOut(BaseModel):
    activeCourses: int
    completedCourses: int
    avgProgress: float

class CourseTileOut(BaseModel):
    code: str
    name: str
    progress: float
    status: str
    term: str | None = None

class RecommendationOut(BaseModel):
    code: str
    name: str
    reason: str

