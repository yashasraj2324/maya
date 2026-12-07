from sqlalchemy.exc import IntegrityError

from app.modules.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.modules.users.repository import UserRepository


class AuthService:

    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def register(self, email: str, password: str):
        email = email.strip().lower()

        existing = await self.repository.get_by_email(email)

        if existing:
            raise ValueError("Email already registered")

        hashed = hash_password(password)

        try:
            user = await self.repository.create(email, hashed)
            await self.repository.db.commit()
            await self.repository.db.refresh(user)
            return user

        except IntegrityError:
            await self.repository.db.rollback()
            raise ValueError("Email already registered")

    async def login(self, email: str, password: str):
        email = email.strip().lower()

        user = await self.repository.get_by_email(email)

        if not user or not verify_password(
            password,
            user.password_hash
        ):
            return None

        token = create_access_token(str(user.id))

        return token