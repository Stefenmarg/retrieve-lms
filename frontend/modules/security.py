import functools
from urllib.parse import quote

from modules.endpoints.auth import get_status
from modules.uilib import announce
from nicegui import ui


# This is a decorator that gets used when defining a protected route.
# It checks the current authentication status of user and if the user
# is not authenticated it sends them to the /auth page to login
# or register.
#   It also provides the auth page with information
# about the redirection (what page they were originally trying to access)
# so when they log-in or register they get sent back to
# the page they where trying to access
def needs_authentication(path: str):
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            response = await get_status()
            announce(response, notify_success=False)
            if response.status_code != 200:
                redirected_to = quote(path, safe="")
                ui.navigate.to(f"/auth?redirected=true&redirected_to={redirected_to}")
                return None
            return await func(*args, **kwargs)

        return wrapper

    return decorator
