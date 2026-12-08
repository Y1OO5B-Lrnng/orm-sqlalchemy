# orm-sqlalchemy

> 7. AI 서비스 백엔드 개발 › 3-3 -1 databaseORM · 2026-12-01
> 실습 원본: [thatzcool/AIservice-fastapi_basic](https://github.com/thatzcool/AIservice-fastapi_basic) `step_orm_basic/`

- FastAPI와 SQLAlchemy로 MySQL 테이블을 파이썬 클래스로 만들고, 회원과 상품을 넣고 조회하는 API를 만든 실습.
- SQL을 직접 쓰지 않고 모델, 세션, commit 흐름으로 DB를 다루는 것이 목표.

## 폴더 구조

| 폴더 | 실습 내용 |
|---|---|
| labs_y1oo5b/01_model_create_all | • `create_engine`으로 MySQL 연결<br>• `User` 클래스로 users 테이블 정의, `create_all`로 생성<br>• `models_example.py`: nullable, default, ForeignKey, comment 같은 Column 옵션과 기본값이 자동으로 들어가는지 확인 |
| labs_y1oo5b/02_create_depends | • `get_db`가 요청마다 세션을 열고(yield) 끝나면 닫음<br>• `Depends(get_db)`로 세션을 받아 add → commit → refresh로 회원 저장 |
| labs_y1oo5b/03_create_sessionmaker | • `sessionmaker`로 세션 공장 `SessionLocal`을 만들고, 함수 안에서 세션을 직접 열고 닫음<br>• `/autoflush-test`로 autoflush를 켰을 때와 껐을 때 commit 전 조회가 어떻게 다른지 확인 |
| labs_y1oo5b/04_read_users | • `SessionLocal` + `Depends(get_db)`를 함께 쓰는 실무 형태<br>• 중복 입력은 `IntegrityError`를 잡아 rollback 후 409<br>• offset, limit 목록, username 검색, id 조회 (없으면 404)<br>• `response_model` + `from_attributes`로 ORM 객체를 그대로 응답 |
| labs_y1oo5b/05_practice_products | • 04 구조로 상품 관리 API를 처음부터 만든 종합 과제<br>• `Field`로 이름 1~100자, 가격 0 이상 검사 (어기면 422)<br>• `like`로 이름 부분 검색 |

### 폴더 사이 관계

코드 의존 (실선: import, 굵은 선: 같은 코드 복사)

```mermaid
flowchart LR
    subgraph F1["01_model_create_all"]
        M1["main.py<br>User 모델"]
        ME["models_example.py<br>Parent, Member 모델"]
    end
    subgraph F2["02_create_depends"]
        M2["main.py<br>get_db: Session(bind=engine)"]
    end
    subgraph F3["03_create_sessionmaker"]
        M3["main.py<br>SessionLocal"]
    end
    subgraph F4["04_read_users"]
        M4["main.py<br>SessionLocal + get_db"]
    end
    subgraph F5["05_practice_products"]
        M5["main.py<br>Product 모델"]
    end
    M1 ==>|User 모델| M2
    M1 ==>|User 모델| M3
    M2 ==>|get_db| M4
    M3 ==>|SessionLocal| M4
    M4 ==>|구조 전체| M5
```

실행할 때 접속 (점선 라벨: 포트)

```mermaid
flowchart LR
    U["Postman, 브라우저 /docs"] -.->|8000| S1["01 main:app"]
    U -.->|8000| S2["02 main:app"]
    U -.->|8000| S3["03 main:app"]
    U -.->|8000| S4["04 main:app"]
    U -.->|8000| S5["05 main:app"]
    CLI["python models_example.py"] --> DB
    S1 -.->|3306| DB[("MySQL fastapi_db")]
    S2 -.->|3306| DB
    S3 -.->|3306| DB
    S4 -.->|3306| DB
    S5 -.->|3306| DB
```

- 폴더끼리 서로 import하지 않음. 앞 lab의 모델과 세션 코드를 다음 lab에 복사해서 씀.
- 서버 다섯이 모두 8000 포트라 한 번에 하나만 켬.
- 모두 같은 DB `fastapi_db`와 환경변수 `DB_PASSWORD`를 씀.
    - 01, 02, 03은 같은 `users` 테이블, 04는 `users2`, 05는 `products`, `models_example.py`는 `parents`, `members` 테이블.
- 채점용 테스트는 없음. `/docs`에서 직접 요청해 확인함.

## [이론 요약](https://claude.ai/artifact/NGH1hQfe4Hz85TfHEHD6Qg)

### ORM이 하는 일

- ORM(Object Relational Mapping): 테이블 한 행을 파이썬 객체 하나로 다루게 해 주는 것
    - 클래스 = 테이블, 클래스 속성(`Column`) = 컬럼, 객체 = 행
        - `User(username="kim")`을 만들어 세션에 넣으면 SQLAlchemy가 `INSERT` 문을 만들어 보냄
        - `db.query(User).filter_by(username=...)`는 `SELECT ... WHERE username = ...`로 바뀜
            - 04의 조회 함수 위에 실제로 나가는 SQL을 주석으로 적어 둠
    - SQL 문자열을 직접 이어 붙이지 않아서, 값이 매개변수로 따로 넘어가 SQL injection 걱정이 줄어듦
- 연결 주소 `DATABASE_URL`
    - `mysql+pymysql://계정:비밀번호@주소:포트/DB이름`
        - `mysql`은 DB 종류, `pymysql`은 파이썬에서 MySQL과 말하는 드라이버
    - 이 저장소는 비밀번호를 코드에 쓰지 않고 환경변수 `DB_PASSWORD`에서 읽음
- `create_engine`: 연결을 만들고 모아 두는(connection pool) 엔진
    - 엔진을 만든다고 바로 접속하지는 않음. 첫 쿼리 때 연결함

### SQLAlchemy 모델과 테이블 만들기

- `Base = declarative_base()`: 모든 모델의 부모 클래스
    - Base를 상속한 클래스는 `Base.metadata`에 테이블 정보가 등록됨
        - `__tablename__`을 빠뜨리면 어느 테이블인지 몰라서 `InvalidRequestError`
- `Column` 옵션
    - `primary_key`, `unique`, `index`, `nullable=False`, `autoincrement`
    - `default=datetime.now`처럼 함수 이름만 넘기면 INSERT할 때마다 실행됨
        - `datetime.now()`처럼 괄호를 붙이면 서버가 켜질 때 한 번 계산된 값으로 고정됨
    - `ForeignKey("parents.id")`: 다른 테이블의 기본 키를 가리킴
        - 가리키는 테이블 모델이 없으면 `create_all` 때 `NoReferencedTableError`
    - MySQL은 `String`에 길이가 있어야 함 (`String(50)`). 없으면 VARCHAR 길이를 못 정해서 `CompileError`
- `Base.metadata.create_all(bind=engine)`
    - 등록된 테이블 중 DB에 없는 것만 만듦 (`checkfirst=True`가 기본)
        - 이미 있는 테이블은 컬럼이 달라도 건드리지 않음
            - 그래서 모델에 컬럼을 더하면 DB와 모델이 어긋남 (아래 생각해 본 것 10번)
    - DB(`fastapi_db`) 자체는 만들어 주지 않음. 처음 한 번 `CREATE DATABASE`가 필요함

### 세션과 commit 흐름

- 세션(Session): DB와 한 번 대화하는 작업 공간
    - 객체를 세션에 넣고(add) 확정(commit)할 때까지 바뀐 것을 모아 둠
- 저장 흐름: `add` → `commit` → `refresh`
    - `add`: 세션에 올려 둠. 아직 DB에는 없음
    - `commit`: 모아 둔 변경을 DB에 확정함 (트랜잭션 끝)
        - 실패하면 `rollback`으로 그 트랜잭션을 취소해야 세션을 다시 쓸 수 있음
    - `refresh`: DB가 만든 값(AUTO_INCREMENT id, 기본값)을 다시 읽어 옴
        - commit 전에 부르면 아직 DB에 없는 객체라 `InvalidRequestError`
- flush: 모아 둔 변경을 SQL로 DB에 보내되 아직 확정은 안 하는 것
    - autoflush가 켜져 있으면 조회하기 직전에 자동으로 flush함
        - 그래서 03의 `/autoflush-test`에서 True는 commit 전에 방금 add한 행이 조회되고, False는 안 됨
    - flush한 내용도 commit 전에 `rollback`하면 사라짐
- `sessionmaker`: 같은 설정으로 세션을 찍어 내는 공장
    - `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`
        - 세션이 필요할 때마다 `SessionLocal()`로 새로 만듦
    - SQLAlchemy 2.0은 `autocommit=False`만 됨. commit을 직접 불러야 저장됨

### 의존성 주입으로 세션 관리

- 요청마다 세션을 따로 열고 끝나면 닫아야 함
    - 웹 서버는 요청을 여러 스레드에서 동시에 처리함
        - 세션 하나를 여러 요청이 같이 쓰면 한 요청의 commit, rollback이 다른 요청의 작업까지 건드림
- `get_db`를 yield 함수로 만들고 `Depends(get_db)`로 받음
    - FastAPI가 경로 함수 전에 `yield`까지 실행해 세션을 넘겨주고, 응답 뒤에 나머지(`finally: db.close()`)를 실행함
        - 경로 함수에서 예외가 나도 `finally`라 세션이 꼭 닫힘
    - 03처럼 함수 안에서 `db.close()`를 직접 부르면 그 앞에서 예외가 났을 때 닫히지 않음 (아래 생각해 본 것 7번)
- 실무 형태는 04: `SessionLocal`(공장) + `get_db`(Depends)
    - 세션 설정은 한곳에, 열고 닫기는 FastAPI가 맡음

### CRUD와 응답 모델

- 조회
    - `db.query(User).order_by(User.id).offset(skip).limit(limit).all()`: 목록 (페이지 나누기)
    - `.filter_by(username=...)`, `.filter(User.id == user_id)`: 조건
        - `.first()`는 하나 또는 None, `.all()`은 리스트
    - `db.get(User, id)`: 기본 키로 하나 찾기
    - `Product.name.like(f"%{name}%")`: 이름에 글자가 들어 있는지 (05 검색)
- 중복 입력
    - unique 컬럼에 같은 값을 넣으면 commit에서 `IntegrityError` (MySQL 1062 Duplicate entry)
        - 04는 이걸 잡아 `rollback` 후 409로 응답함. 안 잡으면 500
- 응답 모델
    - Pydantic 모델(`UserCreate`, `UserOut`)과 SQLAlchemy 모델(`User`)은 역할이 다름
        - SQLAlchemy 모델은 테이블, Pydantic 모델은 요청과 응답 데이터 검증
    - `response_model=UserOut` + `from_attributes=True`면 ORM 객체를 그대로 return해도 됨
        - Pydantic이 `user.id`, `user.username`처럼 속성으로 읽어 응답을 만듦
        - `from_attributes`가 없으면 dict가 아닌 객체를 못 읽어서 500
- 주소 선언 순서
    - `/users/search`를 `/users/{user_id}`보다 위에 둬야 함
        - 아래에 두면 `search`를 user_id(int)로 바꾸려다 422

## 생각해 본 것

**1. (/01_model_create_all) 서버를 껐다 켜도 에러가 나지 않는 이유는?**

create_all은 테이블이 있는지 먼저 확인하고 없는 것만 CREATE함 (`checkfirst=True`가 기본).
이미 있는 users는 건너뜀. 그래서 몇 번 재시작해도 오류가 없음. create_all을 두 번 연속 불러서 확인함.

**2. (/01_model_create_all) User에 phone = Column(String(20))을 추가하고 재시작하면 users 테이블에 phone이 생길까?**

안 생김. create_all은 테이블 단위로 "없으면 만들기"만 하고, 있는 테이블의 컬럼은 비교하거나 고치지 않음.
phone을 넣고 create_all을 해 보니 컬럼은 `['id', 'username', 'email']` 그대로였음.
반영하려면 `ALTER TABLE users ADD COLUMN phone VARCHAR(20);`을 하거나 테이블을 DROP하고 다시 만듦(데이터가 사라짐). 실무에서는 Alembic 같은 마이그레이션 도구로 처리함.

**3. (/01_model_create_all) models_example.py에서 넣지 않은 값에 기본값이 자동으로 들어갔을까?**

들어감. username, email, parent_id만 넣었는데 `is_active : True`, `created_at`에는 실행한 시각이 들어감.
`grade`는 기본값이 없어서 `None`.

**4. (/02_create_depends) 같은 요청을 한 번 더 보내면? 응답 코드와 서버 터미널의 에러 메시지는?**

username이 unique라 두 번째 commit에서 `IntegrityError`가 남. MySQL은 `1062 Duplicate entry`.
02는 이 예외를 잡지 않아서 응답은 500 Internal Server Error, 서버 터미널에 IntegrityError 전체 로그가 찍힘.
SQLite로 같은 흐름을 돌려 보니 첫 번째는 성공, 두 번째는 `IntegrityError UNIQUE constraint failed: users.username`.
04에서 이걸 잡아 rollback 후 409로 바꿈.

**5. (/02_create_depends) commit()을 지우고 요청하면 응답은 오는데 DB에는?**

commit만 지우면 바로 다음 줄 `refresh`에서 `InvalidRequestError: ... is not persistent within this Session`이 나서 응답도 500이 됨. 아직 DB에 없는 객체를 다시 읽으려 해서.
DB에도 저장되지 않음. 세션이 닫힐 때 확정되지 않은 변경은 버려짐. 새 세션에서 찾아보니 `None`이었음 (SQLite로 확인).

**6. (/02_create_depends) refresh()를 지우면 응답의 id는?**

그래도 id가 나옴. commit하면 세션이 객체의 값을 만료(expire)시켜 둠(`expire_on_commit=True`가 기본).
그래서 `new_user.id`를 읽는 순간 SQLAlchemy가 알아서 SELECT를 한 번 보내 다시 읽어 옴. 실험에서 id를 읽을 때 `SELECT`가 나간 것을 확인함.
refresh는 이 다시 읽기를 명시적으로 미리 하는 것.

**7. (/03_create_sessionmaker) 같은 username으로 두 번 요청하면 db.close()는 실행될까? 왜 문제일까?**

실행 안 됨. 두 번째 요청은 `db.commit()`에서 IntegrityError가 나서 함수가 거기서 끝나고, 아래 `db.close()` 줄까지 가지 않음.
세션이 닫히지 않으면 그 세션이 쥔 DB 연결이 연결 풀로 돌아가지 않음. 이런 요청이 쌓이면 풀이 바닥나 다른 요청이 연결을 못 얻음.
풀 크기를 1로 줄여 돌려 보니, 예외 뒤 다음 세션이 `QueuePool limit of size 1 overflow 0 reached, connection timed out`으로 멈춤 (SQLite로 확인).
`try/finally`나 02, 04처럼 `Depends(get_db)`를 쓰면 예외가 나도 닫힘.

**8. (/03_create_sessionmaker) 실습 02(Depends) 방식과 비교해 장단점은?**

03 sessionmaker 직접 방식은 세션이 언제 열리고 닫히는지 함수 안에서 다 보여서 흐름을 따라가기 쉬움. FastAPI 밖(배치 스크립트, 테스트)에서도 같은 공장을 쓸 수 있음.
대신 경로 함수마다 열고 닫는 코드를 반복해야 하고, 위 7번처럼 예외가 나면 close를 놓침.
02 Depends 방식은 세션을 여닫는 코드가 `get_db` 한곳에 있고 예외가 나도 `finally`로 닫힘. 테스트할 때 `get_db`만 바꿔 끼우면 다른 DB를 쓸 수 있음.
그래서 04처럼 둘을 합쳐 씀. 설정은 `sessionmaker`에, 열고 닫기는 `Depends(get_db)`에.

**9. (/04_read_users) 중복 입력으로 409가 난 뒤 다른 username을 넣으면 id가 하나 건너뛰는 이유는?**

MySQL(InnoDB)은 INSERT를 시도할 때 AUTO_INCREMENT 번호를 먼저 받아 감. INSERT가 중복으로 실패하고 rollback해도 받아 간 번호는 돌려주지 않음.
그래서 실패한 시도가 쓴 번호를 건너뛰고 다음 번호가 붙음. id는 행을 구별하는 값이지 개수를 세는 값이 아니라서 문제는 아님.
회원관리 MySQL 실습에서 중복 가입(409) 뒤 다음 가입자 번호가 하나 건너뛰는 것을 직접 봄.

**10. (/05_practice_products) 모델에 stock = Column(Integer, default=0)을 추가하고 재시작하면? /products/를 부르면 어떻게 되나? 이유와 해결 방법은?**

stock은 테이블에 안 생김. `SHOW COLUMNS` 결과가 `id, name, price, is_sold_out, created_at` 그대로였음.
`/products/`를 부르면 500. 서버 로그에 `(1054, "Unknown column 'products.stock' in 'field list'")`.
create_all은 이미 있는 products의 컬럼을 고치지 않는데, 모델에는 stock이 있어서 SELECT에 `products.stock`을 넣어 보내기 때문.
해결은 `ALTER TABLE products ADD COLUMN stock INT DEFAULT 0;`으로 직접 컬럼을 더하는 것(이건 직접 해 보진 않음). 개발 중이면 테이블을 DROP하고 다시 켜도 되지만 데이터가 사라짐. 실무는 Alembic 같은 마이그레이션 도구로 모델 변경을 DB에 옮김.

## 실행 방법

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# MySQL에서 처음 한 번
#   CREATE DATABASE IF NOT EXISTS fastapi_db DEFAULT CHARACTER SET utf8mb4;

$env:DB_PASSWORD = "내 MySQL root 비밀번호"

cd labs_y1oo5b\04_read_users          # 01~05 모두 같은 방법
uvicorn main:app --reload             # http://127.0.0.1:8000/docs

cd labs_y1oo5b\01_model_create_all
python models_example.py              # Column 옵션 모델 테이블 생성 + 기본값 확인
```

- 계정은 `root@localhost:3306`, DB 이름은 `fastapi_db`로 코드에 정해져 있음. 비밀번호만 `DB_PASSWORD`로 받음.
    - `DB_PASSWORD`가 없으면 서버가 켜질 때 `(1045, "Access denied for user 'root'@'localhost' (using password: NO)")`.
- 테이블은 서버가 켜질 때 `create_all`이 만듦.
- 05 확인용 입력: `{"name": "무선 키보드", "price": 30000}`, `{"name": "기계식 키보드", "price": 89000, "is_sold_out": true}`, `{"name": "마우스", "price": 15000}`
    - `/products/search?name=키보드` → 2개, `{"name": "", "price": -1}` → 422 (에러 2개)

## 헷갈렸던 개념

- **의존성 주입(Dependency Injection)**
    - 함수가 필요한 값(DB 세션, 로그인 정보)을 직접 만들지 않고 바깥(FastAPI)이 만들어 넣어 주는 방식. `Depends()`로 선언함.
        - 이 저장소에서는 `db: Session = Depends(get_db)`로 요청마다 세션을 받음.
        - 인증 실습에서는 같은 방법으로 로그인한 사용자를 받음 (`Depends(get_current_user)`).
- **ORM 수업에서 스레드가 중요한 까닭**
    - 웹 서버는 요청마다 스레드로 처리함. DB 세션과 연결은 스레드끼리 같이 쓰면 안 됨.
        - 그래서 요청마다 세션을 따로 만들고 응답 뒤 닫음. 이게 `get_db`.
        - 세션 하나를 전역으로 두고 모두 쓰면, 한 요청의 rollback이 다른 요청이 넣던 데이터까지 취소할 수 있음.
- **`@`(데코레이터)와 `def` 끝 콜론**
    - `@`는 바로 아래 함수를 다른 함수에 넘겨 기능을 덧붙이는 문법.
        - FastAPI에서는 `@app.get("/users/")`가 아래 함수를 그 주소의 처리 함수로 등록함.
    - 콜론은 함수 머리가 끝나고 들여 쓴 본문이 시작된다는 표시.
- **yield**
    - 함수가 값을 넘겨주고 그 자리에서 멈췄다가, 나중에 이어서 실행되게 하는 키워드.
        - `get_db`는 `yield db`에서 멈춰 세션을 빌려주고, 응답이 끝나면 이어서 `finally: db.close()`를 실행함.
        - 스레드 설명에서도 나오는 까닭은 실행 흐름이 스스로 멈췄다 이어 가는 개념이라서.
