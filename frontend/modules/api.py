import base64
import json
import time

import httpx
from modules.config import settings
from nicegui import app

BASE_URL = settings.app_address
TIMEOUT = settings.timeout_time_httpx_seconds

# All API schemas to the backend are done from here where we
# make a new httpx.Client per call and per user. I tried using
# one module-level client but since NiceGUI is a multiuser server
# process it allowed sharing a client's cookie jar to be shared state
# across every other user's session. That caused one user's refresh_token
# leaking into another user's request which is a huge security risk.
# Current implementation allows passing of refresh_token explicitly
# from app.storage.user to the request.


async def _request(method: str, endpoint: str, json: dict | None, files=None):
    # Get the refresh token and attach it to the cookies sent by
    # httpx at every request
    refresh_token = app.storage.user.get("refresh_token")
    cookies = {"refresh_token": refresh_token} if refresh_token else {}

    # Make a call at that endpoint with the request type,
    # the parameters, the json data if any as well as the
    # authorization "Bearer: " auth header
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT) as http_client:
        response = await http_client.request(
            method=method.upper(),
            url=f"/api/v1{endpoint}",
            json=json,
            headers=_auth_header(),
            cookies=cookies,
            files=files,
        )

    # In debug mode enable showing the status code and the exact reply of the endpoint
    # 2026-12-12 Fun fact, if you donwload any files with this, the whole file
    # will be printed to the terrminal! After a scare, it was fixed tho!
    if settings.app_debug:
        ctype = response.headers.get("content-type", "")
        length = response.headers.get("content-length", len(response.content))
        summary = f"{response.request.method} {response.url} -> {response.status_code} ({ctype}, {length} bytes)"

        if ctype.startswith(("application/json", "text/")):
            print(f"_request: {summary}\n{response.text[:2000]}")
        else:
            print(f"_request: {summary}")

    # If the endpoint sends back a refresh token, save it
    _store_refresh_token(response)

    return response


def _store_refresh_token(response: httpx.Response):
    # Get the refresh token from the cookie and if it exists
    # save it to the secure storage
    new_refresh_token = response.cookies.get("refresh_token")
    if new_refresh_token:
        app.storage.user["refresh_token"] = new_refresh_token


# This function makes schemas to the backend and if it gets "401 Unauthorized"
# it tries to refresh the token and retries the request and if it still
# fail with "401 Unauthorized" it clears the storage
async def make_api_call(
    method: str, endpoint: str, json: dict | None = None, files=None
):
    response = await _request(method, endpoint, json, files=files)

    if response.status_code == 401:
        if await _refresh_access_token():
            # httpx consumed any file objects on the first attempt,
            # so rewind them before retrying or the body would be empty
            _rewind_files(files)
            # retry once with the new access token
            response = await _request(method, endpoint, json, files=files)
        else:
            # refresh failed thus user must log in again
            clear_session()

    return response


# Rewinds file objects in an httpx `files` dict so the request can be re-sent
def _rewind_files(files) -> None:
    for part in (files or {}).values():
        fileobj = part[1] if isinstance(part, tuple) else part
        if hasattr(fileobj, "seek"):
            fileobj.seek(0)


# Creates the Authorization Bearer header used in _request
def _auth_header() -> dict:
    token = app.storage.user.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


# Makes a request at /api/v1/auth/refresh using this user's own
# stored refresh token and returns True if a new access token was obtained
async def _refresh_access_token() -> bool:

    response = await _request("POST", "/auth/refresh", None)

    if settings.app_debug:
        print("refresh: ", response.status_code, response.text)

    if response.status_code != 200:
        return False

    app.storage.user["access_token"] = response.json()["token"]

    return True


# Makes sure the stored access token is valid for at least `min_seconds_left`
# more seconds, refreshing it with the refresh token if not. Needed before
# streamed requests (e.g. downloads) which cannot do the 401 -> refresh -> retry
# dance that make_api_call does. Returns False if the user must log in again.
async def ensure_fresh_access_token(min_seconds_left: int = 60) -> bool:
    try:
        payload = get_token_payload()
    except ValueError:
        payload = None

    if payload and payload.get("exp", 0) - time.time() > min_seconds_left:
        return True

    if await _refresh_access_token():
        return True

    clear_session()
    return False


def clear_session():
    app.storage.user.pop("access_token", None)
    app.storage.user.pop("refresh_token", None)


# This function takes the part needed
def get_token_payload(part: int = 1) -> dict:
    # A JWT token has 3 parts
    # Part 1 contains information like the algorithm used
    # to generate the token and what type of token this is.
    # Commonly is { "alg": "HS256", "typ": "JWT" }
    # Part 2 contains the payload given from the server and
    # contains the sub, iat as well as any other properties attached
    # Part 3 contains the verification signature of the JWT token
    token = app.storage.user.get("access_token")
    if not token:
        return None

    token_parts = token.split(".")

    if len(token_parts) != 3:
        raise ValueError("Invalid token part count")

    if len(token_parts) <= part:
        raise ValueError("Access of invalid token part allowed parts are 0-2")

    def decode_part(part):
        padding = 4 - len(part) % 4
        if padding != 4:
            part += "=" * padding

        decoded = base64.urlsafe_b64decode(part)
        return json.loads(decoded)

    return decode_part(token_parts[part])
