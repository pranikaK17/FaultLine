import asyncio
from passlib.context import CryptContext
from sqlalchemy import insert
from db.postgres import User, engine, init_db

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def main():
    await init_db()
    async with engine.begin() as conn:
        hashed = pwd_ctx.hash("password123")
        await conn.execute(
            insert(User).values(
                email="admin@faultline.ai",
                hashed_password=hashed,
                role="analyst",
                bank_id="DEMO_BANK_001"
            )
        )
    print("User admin@faultline.ai created.")

if __name__ == "__main__":
    asyncio.run(main())
