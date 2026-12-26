from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import Base, engine, get_db
import models, schemas, auth

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Online Store REST API",
    description="API интернет-магазина: каталог, корзина, оформление заказов и история покупок.",
    version="1.0.0",
)

# --- АВТОРИЗАЦИЯ ---
@app.post("/auth/register", response_model=schemas.UserOut, status_code=201, tags=["Auth"])
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")
    user = models.User(
        email=user_in.email,
        password_hash=auth.hash_password(user_in.password),
        role="customer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/auth/login", response_model=schemas.Token, tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    token = auth.create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}

# --- КАТЕГОРИИ ---
@app.get("/categories", response_model=List[schemas.CategoryOut], tags=["Catalog"])
def list_categories(db: Session = Depends(get_db)):
    return db.query(models.Category).all()

@app.post("/categories", response_model=schemas.CategoryOut, status_code=201, tags=["Catalog"])
def create_category(cat_in: schemas.CategoryCreate, db: Session = Depends(get_db)):
    if db.query(models.Category).filter(models.Category.name == cat_in.name).first():
        raise HTTPException(status_code=400, detail="Категория уже существует")
    cat = models.Category(name=cat_in.name)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat

# --- ТОВАРЫ ---
@app.get("/products", response_model=List[schemas.ProductOut], tags=["Catalog"])
def list_products(
    search: Optional[str] = Query(None, description="Поиск по названию"),
    category_id: Optional[int] = Query(None, description="Фильтр по ID категории"),
    db: Session = Depends(get_db),
):
    q = db.query(models.Product)
    if search:
        q = q.filter(models.Product.name.ilike(f"%{search}%"))
    if category_id is not None:
        q = q.filter(models.Product.category_id == category_id)
    return q.all()

@app.get("/products/{product_id}", response_model=schemas.ProductOut, tags=["Catalog"])
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return product

@app.post("/products", response_model=schemas.ProductOut, status_code=201, tags=["Catalog"])
def create_product(prod_in: schemas.ProductCreate, db: Session = Depends(get_db)):
    if not db.query(models.Category).filter(models.Category.id == prod_in.category_id).first():
        raise HTTPException(status_code=404, detail="Категория не найдена")
    product = models.Product(**prod_in.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@app.patch("/products/{product_id}", response_model=schemas.ProductOut, tags=["Catalog"])
def update_product(product_id: int, prod_in: schemas.ProductUpdate, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    for k, v in prod_in.model_dump(exclude_unset=True).items():
        setattr(product, k, v)
    db.commit()
    db.refresh(product)
    return product

# --- КОРЗИНА ---
@app.get("/cart", response_model=schemas.CartOut, tags=["Cart"])
def get_cart(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    items = db.query(models.CartItem).filter(models.CartItem.user_id == current_user.id).all()
    out_items = []
    total = 0.0
    for item in items:
        subtotal = round(item.product.price * item.quantity, 2)
        total += subtotal
        out_items.append(
            schemas.CartItemOut(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name,
                unit_price=item.product.price,
                quantity=item.quantity,
                subtotal=subtotal,
            )
        )
    return schemas.CartOut(items=out_items, total_price=round(total, 2))

@app.post("/cart/items", response_model=schemas.CartOut, tags=["Cart"])
def add_to_cart(
    item_in: schemas.CartItemAdd,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(models.Product).filter(models.Product.id == item_in.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    cart_item = (
        db.query(models.CartItem)
        .filter(
            models.CartItem.user_id == current_user.id,
            models.CartItem.product_id == item_in.product_id,
        )
        .first()
    )
    if cart_item:
        cart_item.quantity += item_in.quantity
    else:
        cart_item = models.CartItem(
            user_id=current_user.id,
            product_id=item_in.product_id,
            quantity=item_in.quantity,
        )
        db.add(cart_item)
    db.commit()
    return get_cart(current_user, db)

@app.delete("/cart/items/{item_id}", status_code=204, tags=["Cart"])
def remove_from_cart(
    item_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    cart_item = (
        db.query(models.CartItem)
        .filter(models.CartItem.id == item_id, models.CartItem.user_id == current_user.id)
        .first()
    )
    if not cart_item:
        raise HTTPException(status_code=404, detail="Позиция в корзине не найдена")
    db.delete(cart_item)
    db.commit()

# --- ЗАКАЗЫ ---
@app.post("/orders", response_model=schemas.OrderOut, status_code=201, tags=["Orders"])
def create_order(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    cart_items = (
        db.query(models.CartItem).filter(models.CartItem.user_id == current_user.id).all()
    )
    if not cart_items:
        raise HTTPException(status_code=400, detail="Корзина пуста")

    total = round(sum(i.product.price * i.quantity for i in cart_items), 2)
    order = models.Order(user_id=current_user.id, total_price=total, status="created")
    db.add(order)
    db.flush()  # Получаем order.id до commit

    for i in cart_items:
        order_item = models.OrderItem(
            order_id=order.id,
            product_id=i.product_id,
            product_name=i.product.name,
            price_at_purchase=i.product.price,  # Цена фиксируется на момент покупки
            quantity=i.quantity,
        )
        db.add(order_item)
        db.delete(i)  # Очищаем корзину

    db.commit()
    db.refresh(order)
    return order

@app.get("/orders", response_model=List[schemas.OrderOut], tags=["Orders"])
def get_orders(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Order)
        .filter(models.Order.user_id == current_user.id)
        .order_by(models.Order.created_at.desc())
        .all()
    )