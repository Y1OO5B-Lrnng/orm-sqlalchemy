import os

from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base

# ---------------------------------------------------------------------
# STEP 1. 실습 01의 DB 연결 / Base / User 모델을 그대로 가져오세요.
# ---------------------------------------------------------------------
DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"
engine = create_engine(DATABASE_URL)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(120))


# ---------------------------------------------------------------------
# STEP 2. Pydantic 모델 (요청 바디 검증용)
# ---------------------------------------------------------------------
class UserCreate(BaseModel):    # User(SQLAlchemy)는 DB 테이블, UserCreate(Pydantic)는 요청 데이터 검증용
    username: str
    email: str


# ---------------------------------------------------------------------
# STEP 3. 의존성 함수 get_db
# ---------------------------------------------------------------------
def get_db():
    db = Session(bind=engine)
    try:
        yield db    # return이 아니라 yield. 요청을 처리하는 동안 세션을 빌려줌
    finally:
        db.close()    # 에러가 나도 반드시 닫히게


Base.metadata.create_all(bind=engine)

app = FastAPI()


# ---------------------------------------------------------------------
# STEP 5. 입력 API
# ---------------------------------------------------------------------
@app.get("/")
def read_root():
    return {"message": "Hello~ user sign up service!"}


@app.post("/users/")
def create_user(user: UserCreate, db : Session = Depends(get_db)):
    new_user = User(username=user.username, email=user.email)    # 객체(행) 만들기
    db.add(new_user)    # 세션에 추가
    db.commit()    # DB에 확정 저장
    db.refresh(new_user)    # DB가 만든 id를 다시 읽어 옴
    return {"id": new_user.id, "username": new_user.username, "email": new_user.email}
