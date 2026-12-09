import os
from datetime import datetime
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = f"mysql+pymysql://root:{os.getenv('DB_PASSWORD', '')}@localhost:3306/fastapi_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autoflush=False, bind=engine)
Base = declarative_base()


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    price = Column(Integer, nullable=False)
    is_sold_out = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: int = Field(ge=0)
    is_sold_out: bool = False


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: int
    is_sold_out: bool
    created_at: datetime


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


Base.metadata.create_all(bind=engine)
app = FastAPI(title="7.1 실습 05 - 상품 관리")


@app.post("/products/", response_model=ProductOut, status_code=201)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    new_product = Product(**product.model_dump())    # ProductCreate의 값을 그대로 Product에 넣음
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


@app.get("/products/", response_model=List[ProductOut])
def read_products(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    return db.query(Product).order_by(Product.id).offset(skip).limit(limit).all()


@app.get("/products/search", response_model=List[ProductOut])    # /products/{product_id}보다 위에 둬야 "search"가 id로 해석되지 않음
def search_products(name: str, db: Session = Depends(get_db)):
    return db.query(Product).filter(Product.name.like(f"%{name}%")).order_by(Product.id).all()    # 이름에 name이 들어간 상품 모두


@app.get("/products/{product_id}", response_model=ProductOut)
def read_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
