import os
from datetime import date
from typing import Annotated, List
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_session, init_models
from .models import User, Tap, Question, Answer
from .security import _check_signature, mint_jwt, verify_jwt
from .scheduler import setup_scheduler

app = FastAPI(title="Bible Quest API")

origins = os.getenv("CORS_ORIGINS", "").split(",") if os.getenv("CORS_ORIGINS") else ["*"]
app.add_middleware(
    CORSMiddleware, allow_origins=[o.strip() for o in origins if o.strip()], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

@app.on_event("startup")
async def startup():
    await init_models()
    setup_scheduler()

class AuthIn(BaseModel):
    initData: str

class AuthOut(BaseModel):
    token: str

@app.post("/auth/telegram", response_model=AuthOut)
async def auth_telegram(payload: AuthIn, session: AsyncSession = Depends(get_session)):
    pairs = _check_signature(payload.initData)
    from .security import parse_user_from_pairs
    tg_id, username, first_name = parse_user_from_pairs(pairs)
    res = await session.execute(select(User).where(User.tg_id == tg_id))
    user = res.scalar_one_or_none()
    if not user:
        user = User(tg_id=tg_id, username=username, first_name=first_name)
        session.add(user)
        await session.commit()
    token = mint_jwt(tg_id)
    return AuthOut(token=token)

def _user_dep(authorization: Annotated[str | None, Header()] = None) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "No bearer token")
    token = authorization.split(" ", 1)[1]
    return verify_jwt(token)

class MeOut(BaseModel):
    coins: int
    energy: int
    energy_max: int
    streak_cur: int
    streak_best: int
    today: str

@app.get("/me", response_model=MeOut)
async def me(tg_id: int = Depends(_user_dep), session: AsyncSession = Depends(get_session)):
    user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one()
    return MeOut(
        coins=user.coins, energy=user.energy, energy_max=user.energy_max,
        streak_cur=user.streak_cur, streak_best=user.streak_best,
        today=date.today().isoformat()
    )

class TapItem(BaseModel):
    ts: int
    amt: int = Field(ge=1, le=20)
    nonce: str

class TapBatchIn(BaseModel):
    taps: List[TapItem]

class TapBatchOut(BaseModel):
    coins: int
    energy: int

@app.post("/tap/batch", response_model=TapBatchOut)
async def tap_batch(payload: TapBatchIn, tg_id: int = Depends(_user_dep), session: AsyncSession = Depends(get_session)):
    user = (await session.execute(select(User).where(User.tg_id == tg_id).with_for_update())).scalar_one()
    spend = sum(t.amt for t in payload.taps)
    if spend > user.energy:
        raise HTTPException(400, "Not enough energy")
    user.energy -= spend
    user.coins += spend
    session.add(Tap(user_id=user.id, amount=spend))
    await session.commit()
    return TapBatchOut(coins=user.coins, energy=user.energy)

class QuizQ(BaseModel):
    id: int
    index_in_day: int
    text: str
    options: dict

class QuizTodayOut(BaseModel):
    date: str
    questions: List[QuizQ]

@app.get("/quiz/today", response_model=QuizTodayOut)
async def quiz_today(tg_id: int = Depends(_user_dep), session: AsyncSession = Depends(get_session)):
    today = date.today()
    res = await session.execute(select(Question).where(Question.date == today).order_by(Question.index_in_day))
    qs = res.scalars().all()
    return QuizTodayOut(
        date=today.isoformat(),
        questions=[QuizQ(id=q.id, index_in_day=q.index_in_day, text=q.text, options=q.options) for q in qs]
    )

class QuizAnswerIn(BaseModel):
    question_id: int
    chosen_key: str

class QuizAnswerOut(BaseModel):
    correct: bool
    coins: int
    energy: int
    ref: str | None = None

@app.post("/quiz/answer", response_model=QuizAnswerOut)
async def quiz_answer(payload: QuizAnswerIn, tg_id: int = Depends(_user_dep), session: AsyncSession = Depends(get_session)):
    user = (await session.execute(select(User).where(User.tg_id == tg_id).with_for_update())).scalar_one()
    q = (await session.execute(select(Question).where(Question.id == payload.question_id))).scalar_one_or_none()
    if not q:
        raise HTTPException(404, "Question not found")
    exists = (await session.execute(select(Answer).where(and_(Answer.user_id == user.id, Answer.question_id == q.id)))).scalar_one_or_none()
    if exists:
        raise HTTPException(400, "Already answered")
    is_correct = (payload.chosen_key.upper() == q.correct_key.upper())
    if is_correct:
        user.coins += 1
        user.energy = min(user.energy_max, user.energy + 5)
    session.add(Answer(user_id=user.id, question_id=q.id, chosen_key=payload.chosen_key.upper(), is_correct=is_correct))
    await session.commit()
    return QuizAnswerOut(correct=is_correct, coins=user.coins, energy=user.energy, ref=q.ref)
