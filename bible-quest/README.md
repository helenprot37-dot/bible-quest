# Bible Quest — Python Mini App MVP

Mini App (FastAPI) + Telegram Bot (aiogram) для квиз‑кликер игры о Библии.

## Быстрый старт локально
1) Скопируйте `.env.example` → `.env` и заполните `BOT_TOKEN`, `WEBAPP_URL`.
2) API: `cd backend && pip install -r requirements.txt && uvicorn backend.app.main:app --reload`
3) Импорт вопросов: `export CSV_PATH=../data/questions_sample.csv && python -m app.import_questions`
4) Бот: `cd ../bot && python bot.py`
5) Фронт: `python -m http.server 5500` и `http://localhost:5500/frontend/index.html?api=http://localhost:8000`

## Деплой
- Фронтенд (Netlify): залить папку `frontend/`.
- API (Railway): команда `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`.
- Бот (Railway worker): `python bot/bot.py`.
- `WEBAPP_URL` = `https://ВАШ-НЕТЛИФАЙ/index.html?api=https://ВАШ-РАЙЛУЭЙ`.
