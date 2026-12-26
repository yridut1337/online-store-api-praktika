from database import Base, engine, SessionLocal
import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if not db.query(models.Category).first():
    c1 = models.Category(name="Электроника")
    c2 = models.Category(name="Аксессуары")
    db.add_all([c1, c2])
    db.flush()

    products = [
        models.Product(name="Беспроводная мышь", description="2.4 ГГц + Bluetooth", price=1990.0, stock=15, category_id=c1.id),
        models.Product(name="Механическая клавиатура", description="Red switches", price=4990.0, stock=8, category_id=c1.id),
        models.Product(name="Коврик для мыши XL", description="900x400 мм", price=890.0, stock=25, category_id=c2.id),
    ]
    db.add_all(products)
    db.commit()
    print("Тестовые данные успешно добавлены!")
else:
    print("База уже содержит данные.")
db.close()