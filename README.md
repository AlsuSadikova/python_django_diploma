# Megano - Django REST API Backend

Бэкенд интернет-магазина Megano на Django + DRF для дипломного проекта Skillbox

## Структура проекта

```
python_django_diploma/
├── diploma-frontend/          # Фронтенд-пакет от Skillbox (устанавливается через pip)
└── diploma-backend/           # Django REST API бэкенд
    ├── shop/                  # Приложение интернет-магазина
    ├── users/                 # Приложение пользователей
    ├── megano/                # Настройки проекта
    ├── manage.py
    ├── requirements.txt
    └── README.md
```

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone https://gitlab.skillbox.ru/alsu_sadykova/python_django_diploma.git
cd python_django_diploma/diploma-backend
```

### 2. Создание виртуального окружения

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Установка frontend-пакета

Frontend устанавливается как pip-пакет из папки `diploma-frontend`:

```bash
cd ../diploma-frontend
python setup.py sdist
cd ../diploma-backend
pip install ../diploma-frontend/dist/diploma_frontend-0.6.tar.gz
```

### 5. Настройка окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env` и укажите свои настройки:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 6. Применение миграций

```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Создание суперпользователя

```bash
python manage.py createsuperuser
```

Введите данные администратора:
- Username: `admin`
- Email: `admin@megano.com`
- Password: `admin123`

### 8. Загрузка тестовых данных

```bash
python manage.py load_testdata_simple
```

Команда создаст:
- 5 пользователей (user1-5@example.com, пароль: 123456)
- 10 категорий товаров
- 4 товара
- Отзывы на товары
- 4 тега (Новинка, Хит продаж, Скидка, Лимитированная серия)
- 2 активные распродажи
- 3 баннера для главной страницы

### 9. Запуск Redis (для Celery)

**Windows:**
```bash
# Скачайте Redis для Windows
# https://github.com/microsoftarchive/redis/releases
redis-server.exe
```

**Linux/Mac:**
```bash
sudo apt-get install redis-server  # Ubuntu/Debian
brew install redis                  # macOS
redis-server
```

### 10. Запуск Celery Worker

В отдельном терминале:

**Windows:**
```bash
celery -A megano worker -l info --pool=solo
```

**Linux/Mac:**
```bash
celery -A megano worker -l info
```

### 11. Запуск сервера разработки

```bash
python manage.py runserver
```

## Доступ к приложению

- **Главная страница:** http://127.0.0.1:8000/
- **Админ-панель:** http://127.0.0.1:8000/admin/
- **API корневой эндпоинт:** http://127.0.0.1:8000/catalog/

### Тестовые учетные данные

**Администратор:**
- Email: admin@megano.com
- Пароль: admin123

**Пользователи:**
- Email: user1@example.com (до user5@example.com)
- Пароль: 123456

## API Endpoints

Все endpoints работают **БЕЗ** префикса `/api/`:

### Каталог и товары
```
GET  /categories/               # Список категорий
GET  /catalog/                  # Каталог с фильтрацией и сортировкой
GET  /product/{id}/             # Детали товара
GET  /products/popular/         # Топ-8 популярных товаров
GET  /products/limited/         # Ограниченный тираж (до 16)
POST /product/{id}/review/      # Добавить отзыв
```

### Корзина
```
GET    /basket/                 # Получить корзину текущего пользователя
POST   /basket/                 # Добавить товар в корзину
DELETE /basket/                 # Удалить товар из корзины
```

### Заказы
```
GET  /orders/                   # История заказов пользователя
POST /orders/                   # Создать новый заказ
GET  /orders/{id}/              # Детали заказа
```

### Оплата
```
POST /payment/{order_id}/       # Оплатить заказ
GET  /payment/{order_id}/       # Статус оплаты
```

### Новые endpoints (для фронтенда)
```
GET /tags/                      # Список всех тегов
GET /sales/                     # Активные распродажи
GET /banners/                   # Баннеры для главной страницы
```

### Авторизация
```
POST /sign-in/                  # Вход
POST /sign-up/                  # Регистрация
POST /sign-out/                 # Выход
```

### Профиль
```
GET  /profile/                  # Получить профиль
POST /profile/                  # Обновить профиль
POST /profile/avatar/           # Загрузить аватар
POST /profile/password/         # Сменить пароль
```

## Технологии

- **Python 3.10+**
- **Django 4.2+**
- **Django REST Framework 3.14+**
- **PostgreSQL** (production) / **SQLite** (development)
- **Celery 5.3+** для асинхронных задач
- **Redis 5.0+** как брокер сообщений
- **Pillow** для работы с изображениями
- **django-filter** для фильтрации
- **django-cors-headers** для CORS

## Особенности реализации

### Soft Delete
Все модели используют паттерн Soft Delete - объекты помечаются как удаленные через флаг `is_deleted`, но физически остаются в БД.

### Celery для оплаты
Процесс оплаты заказа выполняется асинхронно через Celery task с задержкой 30 секунд (имитация банковской обработки).

### Фиктивная валидация карт
Номер карты считается валидным, если:
- Состоит из четных цифр
- Последняя цифра не равна 0

### Логика доставки
- **Обычная доставка:** 200₽ (бесплатно при заказе ≥ 2000₽)
- **Экспресс доставка:** +500₽

### Структура проекта по GitFlow
```
master (main)           # Стабильная версия
  └── release          # Релизная ветка
        └── feature/*  # Ветки для разработки фич
```

## Документация

- **Swagger спецификация:** `../diploma-frontend/swagger/swagger.yaml`
- **README фронтенда:** `../diploma-frontend/README.md`
- **Техническое задание:** см. в репозитории Skillbox

## Поддержка

При возникновении вопросов обращайтесь к куратору Александру Ольховику.

## Автор

Алсу Садыкова  
Email: alsu_sadykova@skillbox.ru  
GitLab: https://gitlab.skillbox.ru/alsu_sadykova/python_django_diploma
