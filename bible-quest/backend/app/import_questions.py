import csv, os, asyncio
from datetime import date
from app.db import AsyncSessionLocal, init_models
from app.models import Question

CSV_PATH = os.getenv("CSV_PATH", "data/questions_sample.csv")

async def run():
    await init_models()
    async with AsyncSessionLocal() as session:
        with open(CSV_PATH, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            cnt = 0
            for row in reader:
                q = Question(
                    date = date.fromisoformat(row["date"]),
                    index_in_day = int(row["index_in_day"]),
                    text = row["text"],
                    options = {
                        "A": row["optionA"],
                        "B": row["optionB"],
                        "C": row["optionC"],
                        "D": row["optionD"],
                    },
                    correct_key = row["correct"],
                    ref = row.get("ref") or None
                )
                session.add(q)
                cnt += 1
            await session.commit()
            print(f"Imported {cnt} questions from {CSV_PATH}")

if __name__ == "__main__":
    asyncio.run(run())
