from modules.api import clear_session, make_api_call
from nicegui import app


async def register(full_name: str, username: str, password: str, role: str):
    return await make_api_call(
        "POST",
        "/auth/register",
        {
            "full_name": full_name,
            "username": username,
            "password": password,
            "role": role,
        },
    )


async def login(username: str, password: str):
    response = await make_api_call(
        "POST",
        "/auth/login",
        {
            "username": username,
            "password": password,
        },
    )

    if response.status_code == 200:
        app.storage.user["access_token"] = response.json()["token"]

    return response


async def logout():
    # server-side: revokes tokens + clear cookie in the jar
    response = await make_api_call("POST", "/auth/logout")
    clear_session()
    return response


async def get_status():
    return await make_api_call("GET", "/auth/status")
