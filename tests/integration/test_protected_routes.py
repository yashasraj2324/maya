import pytest


@pytest.mark.asyncio
async def test_me_without_token(client):
    response = await client.get(
        "/api/v1/auth/me"
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_invalid_token(client):
    response = await client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "protected@example.com",
            "password": "MayaSecure123!",
        },
    )

    login = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "protected@example.com",
            "password": "MayaSecure123!",
        },
    )

    token = login.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "protected@example.com"