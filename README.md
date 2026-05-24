# 🎰 NeonCasino

Онлайн-казино на Node.js с подключением к Neon PostgreSQL.

## Функции

- **Регистрация и авторизация** — JWT токены, bcrypt хеширование паролей
- **Слоты** — 8 символов, 3 барабана, таблица выплат от x2 до x25
- **Рулетка** — ставки на цвет, число, чёт/нечёт, половину, дюжину
- **История игр** — все ставки и выигрыши сохраняются в базе данных
- **Баланс** — стартовый баланс 10 000 ₽ при регистрации

## Стек технологий

- **Backend**: Node.js + Express
- **Database**: Neon PostgreSQL (serverless)
- **Frontend**: Vanilla HTML/CSS/JS
- **Auth**: JWT + bcryptjs

## Установка

```bash
# 1. Клонируйте репозиторий
git clone <repo-url>
cd casino-site

# 2. Установите зависимости
npm install

# 3. Создайте .env файл
cp .env.example .env
# Заполните DATABASE_URL вашим Neon connection string

# 4. Запустите миграции
npm run migrate

# 5. Запустите сервер
npm start
```

Сервер запустится на `http://localhost:3000`

## Переменные окружения

| Переменная | Описание |
|---|---|
| `DATABASE_URL` | Connection string от Neon PostgreSQL |
| `JWT_SECRET` | Секретный ключ для JWT токенов |
| `PORT` | Порт сервера (по умолчанию 3000) |

## Структура проекта

```
casino-site/
├── server.js          # Точка входа
├── db/
│   ├── pool.js        # PostgreSQL connection pool
│   ├── schema.sql     # SQL схема таблиц
│   └── migrate.js     # Скрипт миграций
├── routes/
│   ├── auth.js        # Регистрация / вход / выход
│   ├── games.js       # API слотов и рулетки
│   └── user.js        # Профиль и история
├── middleware/
│   └── auth.js        # JWT middleware
└── public/
    ├── index.html      # SPA страница
    ├── css/style.css   # Стили
    └── js/app.js       # Клиентский JavaScript
```
