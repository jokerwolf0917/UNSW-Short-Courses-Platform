from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(128), unique=True, index=True, nullable=False)
    email = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    enrollments = relationship("Enrollment", back_populates="user")
    user_credentials = relationship("UserCredential", back_populates="user")

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, index=True, nullable=False)
    name = Column(String(256), nullable=False)
    tags = Column(String(256), nullable=True)  # comma-separated
    created_at = Column(DateTime, default=datetime.utcnow)

    enrollments = relationship("Enrollment", back_populates="course")

class Enrollment(Base):
    __tablename__ = "enrollments"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), index=True, nullable=False)
    status = Column(String(32), default="In progress")  # In progress / Complete / Not started
    progress = Column(Float, default=0.0)               # 0–100
    term_registered = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_user_course"),)

class Credential(Base):
    __tablename__ = "credentials"
    id = Column(Integer, primary_key=True)
    title = Column(String(256), nullable=False)
    issuer = Column(String(256), nullable=True)
    issue_date = Column(String(32), nullable=True)      # simplified
    pdf_path = Column(String(512), nullable=False)      # e.g. static/files/<username>/c1.pdf
    created_at = Column(DateTime, default=datetime.utcnow)

    holders = relationship("UserCredential", back_populates="credential")

class UserCredential(Base):
    __tablename__ = "user_credentials"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    credential_id = Column(Integer, ForeignKey("credentials.id", ondelete="CASCADE"), index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="user_credentials")
    credential = relationship("Credential", back_populates="holders")
    __table_args__ = (UniqueConstraint("user_id", "credential_id", name="uq_user_cred"),)
