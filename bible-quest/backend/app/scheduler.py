import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date
from .db import AsyncSessionLocal
from .models import User, Question, Answer, DailyResult

TZ = os.getenv("TIMEZONE", "Europe/Moscow")

async def nightly_close():
    async with AsyncSessionLocal() as session:
        today = date.today()
        users = (await session.execute(select(User))).scalars().all()
        for u in users:
            q = (await session.execute(
                select(func.count()).select_from(Answer)
                .join(Question, Answer.question_id == Question.id)
                .where(Answer.user_id == u.id, Question.date == today, Answer.is_correct == True)
            )).scalar() or 0
            correct = int(q)
            earned = correct
            streak_kept = correct >= 1
            if streak_kept:
                u.streak_cur += 1
                u.streak_best = max(u.streak_best, u.streak_cur)
            else:
                u.streak_cur = 0
            session.add(DailyResult(date=today, user_id=u.id, correct_count=correct, earned_coins=earned, streak_kept=streak_kept))
        await session.commit()

async def daily_reset_energy():
    async with AsyncSessionLocal() as session:
        users = (await session.execute(select(User))).scalars().all()
        for u in users:
            u.energy = u.energy_max
        await session.commit()

def setup_scheduler():
    sched = AsyncIOScheduler(timezone=TZ)
    sched.add_job(daily_reset_energy, CronTrigger(hour=0, minute=0))
    sched.add_job(nightly_close, CronTrigger(hour=23, minute=59))
    sched.start()
    return sched
