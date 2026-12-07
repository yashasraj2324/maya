from app.modules.auth.security import (
    hash_password,
    verify_password,
)


def test_password_is_hashed():
    password = "MayaSecure123!"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_wrong_password_fails():
    hashed = hash_password("MayaSecure123!")

    assert not verify_password(
        "WrongPassword123!",
        hashed,
    )