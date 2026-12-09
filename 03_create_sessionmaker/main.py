import os

from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI()

DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"
engine = create_engine(DATABASE_URL)

# ---------------------------------------------------------------------
# STEP 1. 세션 공장
# ---------------------------------------------------------------------
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)    # autocommit=False: commit()을 직접 해야 저장 / autoflush=False: 쿼리 전에 자동 flush 안 함


# ---------------------------------------------------------------------
# STEP 2. Base / User / UserCreate / create_all  (실습 02와 동일)
# ---------------------------------------------------------------------
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(120))


class UserCreate(BaseModel):
    username: str
    email: str


Base.metadata.create_all(bind=engine)


# ---------------------------------------------------------------------
# STEP 3. 입력 API — 세션을 직접 만들고 닫기
# ---------------------------------------------------------------------
class UserOut(BaseModel):
    model_config = {"from_attributes": True}
    id: int
    username: str
    email: str


@app.post("/users/")
def create_user(user: UserCreate):    # Depends 없이 함수 안에서 세션을 직접 만듦
    db = SessionLocal()
    db_user = User(username=user.username, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    db.close()    # 직접 닫기
    return {"id": db_user.id, "username": db_user.username, "email": db_user.email}


# ---------------------------------------------------------------------
# STEP 4. autoflush 차이 확인 API
# ---------------------------------------------------------------------
@app.get("/autoflush-test")
def autoflush_test():
    result = {}
    for autoflush in (True, False):
        factory = sessionmaker(autoflush=autoflush, bind=engine)
        db = factory()
        try:
            db.add(User(username="__autoflush_test__", email="test@example.com"))    # commit 안 함
            found = db.query(User).filter_by(username="__autoflush_test__").first()
            result[f"autoflush={autoflush}"] = "commit 전에 조회됨" if found else "commit 전에 조회 안 됨"
            db.rollback()    # 저장하지 않고 취소
        finally:
            db.close()
    return result


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
