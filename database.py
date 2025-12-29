from sqlmodel import SQLModel, Field, Relationship, create_engine
from sqlmodel import Session as SQLSession  # 重命名避免冲突
from sqlmodel import select
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid
from config import DATABASE_URL
# 在 database.py 文件顶部添加
from sqlmodel import Session, SQLModel, Field, Relationship, create_engine, select

# 创建数据库引擎
engine = create_engine(DATABASE_URL, echo=False)


# 使用 Enum 定义用户角色
class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


# 使用 Enum 定义证书状态
class CertificateStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"


# 使用 Enum 定义提取方法
class ExtractionMethod(str, Enum):
    GLM4V = "glm4v"
    BAIDU = "baidu"
    LOCAL = "local"
    MANUAL = "manual"


class User(SQLModel, table=True):
    __tablename__ = "users"

    user_id: Optional[int] = Field(default=None, primary_key=True)
    account_id: str = Field(unique=True, index=True)
    name: str
    role: UserRole
    department: str
    email: str = Field(unique=True, index=True)
    password_hash: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.now)
    created_by: str = Field(default="self_register")

    # 关系
    certificates: List["Certificate"] = Relationship(back_populates="submitter_user")
    files: List["File"] = Relationship(back_populates="user")


class Certificate(SQLModel, table=True):
    __tablename__ = "certificates"

    cert_id: Optional[int] = Field(default=None, primary_key=True)
    submitter_id: int = Field(foreign_key="users.user_id")
    submitter_role: UserRole
    student_id: str  # 13位学号
    student_name: str
    department: str  # 学生所在学院
    competition_name: str
    award_category: str
    award_level: str
    competition_type: str
    organizer: str
    award_date: str  # 格式: YYYY-MM
    advisor: str  # 指导教师
    file_path: str
    extraction_method: ExtractionMethod
    extraction_confidence: Optional[float] = None
    status: CertificateStatus = Field(default=CertificateStatus.DRAFT)
    created_at: datetime = Field(default_factory=datetime.now)
    submitted_at: Optional[datetime] = None

    # 关系
    submitter_user: Optional[User] = Relationship(back_populates="certificates")


class File(SQLModel, table=True):
    __tablename__ = "files"

    file_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.user_id")
    file_name: str
    file_path: str
    file_type: str
    file_size: int
    upload_time: datetime = Field(default_factory=datetime.now)

    # 关系
    user: Optional[User] = Relationship(back_populates="files")


class SystemConfig(SQLModel, table=True):
    __tablename__ = "system_config"

    config_id: Optional[int] = Field(default=None, primary_key=True)
    config_key: str = Field(unique=True, index=True)
    config_value: str
    description: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.now)
    updated_by: Optional[int] = Field(foreign_key="users.user_id", default=None)


# 创建所有表
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


# 数据库会话依赖
def get_session():
    return SQLSession(engine)

# 在 database.py 末尾添加以下代码
def create_session():
    """创建数据库会话（兼容性更好的方式）"""
    from sqlmodel import Session
    return Session(engine)