from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User


class UserRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str):
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id):
        return await self.db.get(User, user_id)

    async def create(self, email: str, password_hash: str):
        user = User(
            email=email,
            password_hash=password_hash,
        )

        self.db.add(user)
        await self.db.flush()

        return user