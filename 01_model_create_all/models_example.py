import os
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base

DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"    # main.py와 같은 URL
engine = create_engine(DATABASE_URL) if DATABASE_URL else None
Base = declarative_base()


class Parent(Base):
    __tablename__ = "parents"    # Member의 ForeignKey("parents.id")가 가리키는 테이블. 없으면 create_all 때 NoReferencedTableError
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)


class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True, autoincrement=True, comment="기본 키")
    username = Column(String(50), unique=True, nullable=False, index=True, comment="사용자 이름")
    email = Column(String(120), unique=True, nullable=False, comment="이메일 주소")
    is_active = Column(Boolean, default=True, comment="활성 상태")
    created_at = Column(DateTime, default=datetime.now, comment="생성 타임스탬프")    # datetime.now()로 쓰면 서버 시작 시각으로 고정됨. 괄호 없이 넘겨야 INSERT할 때마다 실행됨
    grade = Column(Float, comment="사용자 등급")
    parent_id = Column(Integer, ForeignKey("parents.id"), comment="상위 ID")


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        parent = Parent(name="개발팀")
        db.add(parent)
        db.commit()

        username = f"y1oo5b_{datetime.now() :%H%M%S}"    # 실행할 때마다 이름을 바꿔 username 중복 에러를 피하게
        member = Member(username=username, email=f"{username}@ex.com", parent_id=parent.id)
        db.add(member)
        db.commit()
        db.refresh(member)

        print("is_active :", member.is_active)    # 넣지 않은 값에 기본값이 자동으로 들어갔는지 확인
        print("created_at:", member.created_at)
        print("grade     :", member.grade)
        print("parent_id :", member.parent_id)
