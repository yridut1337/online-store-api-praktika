# Online Store REST API

Серверная часть интернет-магазина на базе **FastAPI**, **SQLAlchemy** и **SQLite**.  
Реализованы регистрация и JWT-авторизация, каталог товаров с поиском и фильтрацией, корзина с расчётом суммы на сервере, оформление заказов с фиксацией цен на момент покупки и история заказов.

## Стек технологий
- Python 3.10+
- FastAPI
- SQLAlchemy + SQLite
- Pydantic
- JWT (python-jose) + bcrypt

## Установка и запуск
1. Клонируйте репозиторий и перейдите в папку проекта:
```bash
git clone <(https://github.com/yridut1337/online-store-api-praktika.git)>
cd shop_api
```
2. Создайте и активируйте виртуальное окружение:
```bash
python -m venv venv
```
Windows:
```bash
venv\Scripts\activate
```
macOS / Linux:
```bash
source venv/bin/activate
```
3. Установите зависимости:
```bash
pip install -r requirements.txt
```
4. Загрузите тестовые категории и товары:
```bash
python seed.py
```
5. Запустите сервер:
```bash
python -m uvicorn main:app --reload
```
6. Откройте документацию Swagger UI в браузере:
```bash
http://127.0.0.1:8000/docs
Спецификация OpenAPI (JSON): http://127.0.0.1:8000/openapi.json (также сохранена в файле openapi.json).
```
7. Основные эндпоинты
```bash
- Auth
- POST /auth/register — регистрация пользователя
- POST /auth/login — авторизация (получение JWT-токена)

- Catalog
- GET /categories — список категорий
- POST /categories — создание категории
- GET /products — список товаров (параметры search и category_id)
- GET /products/{product_id} — просмотр товара
- POST /products — создание товара
- PATCH /products/{product_id} — обновление товара (например, цены)

- Cart (требуется авторизация)
- GET /cart — просмотр корзины и расчёт итоговой стоимости на сервере
- POST /cart/items — добавление товара в корзину
- DELETE /cart/items/{item_id} — удаление позиции из корзины

- Orders (требуется авторизация)
- POST /orders — оформление заказа (фиксация цен price_at_purchase, очистка корзины)
- GET /orders — история заказов текущего пользователя
```
