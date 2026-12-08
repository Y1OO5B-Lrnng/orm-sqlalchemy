import os
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# ---------------------------------------------------------------------
# STEP 1. DB 연결 + 세션 공장 + Base
# ---------------------------------------------------------------------
DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autoflush=False, bind=engine)
Base = declarative_base()


# ---------------------------------------------------------------------
# STEP 2. SQLAlchemy 모델 — users2 (실습 01과 동일)
# ---------------------------------------------------------------------
class User(Base):
    __tablename__ = "users2"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(50), unique=True, index=True)


# ---------------------------------------------------------------------
# STEP 3. Pydantic 모델
# ---------------------------------------------------------------------
class UserCreate(BaseModel):
    username: str
    email: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)    # ORM 객체(user.id, user.username)를 읽어 응답을 만들게. 없으면 ORM 객체를 돌려줄 때 500
    id: int
    username: str
    email: str


# ---------------------------------------------------------------------
# STEP 4. 의존성 get_db — 실습 02와 같되 Session(bind=engine) 대신 SessionLocal()
# ---------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


Base.metadata.create_all(bind=engine)
app = FastAPI(title="7.1 실습 04 - 입력 + 조회")


# ---------------------------------------------------------------------
# STEP 5. 입력 — @app.post("/users/", response_model=UserOut, status_code=201)
# ---------------------------------------------------------------------
@app.post("/users/", response_model=UserOut, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)): # 의존성 주입
    new_user = User(username=user.username, email=user.email)
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError: # 무결성 위반
        db.rollback()    # 실패한 트랜잭션 취소
        raise HTTPException(status_code=409, detail="이미 존재하는 사용자 입니다.")
    db.refresh(new_user)
    return new_user    # dict로 만들지 않고 객체 그대로. response_model이 UserOut으로 바꿔 줌


# ---------------------------------------------------------------------
# STEP 6. 조회
#   ⚠️ 선언 순서: /users/ → /users/search → /users/{user_id}
#      search를 {user_id} 아래에 두면 "search"를 user_id(int)로 해석해서 422
# ---------------------------------------------------------------------
@app.get("/users/", response_model=List[UserOut])
def read_users(skip: int = 0, limit: int = 10, db:Session = Depends(get_db)):
    return db.query(User).order_by(User.id).offset(skip).limit(limit).all()


@app.get("/users/search", response_model=UserOut)
def search_user(username: str, db: Session = Depends(get_db)):    # username은 쿼리 매개변수
    # SELECT * FROM users2 WHERE username = :username LIMIT 1
    user = db.query(User).filter_by(username=username).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/users/{user_id}", response_model=UserOut)
def read_user(user_id: int, db: Session = Depends(get_db)):
    # SELECT * FROM users2 WHERE id = :user_id LIMIT 1
    user = db.query(User).filter(User.id == user_id).first()
    # 같은 결과: user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user
