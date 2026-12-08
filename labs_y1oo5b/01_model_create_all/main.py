import os

from fastapi import FastAPI
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base

# ---------------------------------------------------------------------
# STEP 1. DB 연결
# ---------------------------------------------------------------------
DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"    # DB종류+드라이버://계정:비밀번호@주소:포트/DB이름
engine = create_engine(DATABASE_URL)


# ---------------------------------------------------------------------
# STEP 2. 모델의 부모 클래스
# ---------------------------------------------------------------------
Base = declarative_base()


# ---------------------------------------------------------------------
# STEP 3. 모델(테이블) 정의
# ---------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"    # 빠뜨리면 InvalidRequestError
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(120))    # MySQL은 String에 길이가 꼭 있어야 함. 없으면 CompileError


# ---------------------------------------------------------------------
# STEP 4. 테이블 생성
# ---------------------------------------------------------------------
Base.metadata.create_all(bind=engine)    # 테이블이 없으면 만들고, 있으면 아무것도 안 함


# ---------------------------------------------------------------------
# STEP 5. FastAPI 앱
# ---------------------------------------------------------------------
app = FastAPI()


@app.get("/")
def read_root():
    return {"message": "Hello, World!"}
