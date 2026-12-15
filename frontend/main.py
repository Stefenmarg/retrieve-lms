import inspect
from functools import partial, wraps

import modules.proxies.download  # noqa: F401  (registers the /download proxy route)
from modules.api import get_token_payload
from modules.config import settings
from modules.endpoints.auth import logout
from modules.uilib import announce
from nicegui import app, ui
from pages.auth.auth import auth_page
from pages.course.course import course_page
from pages.course.files import course_files_page
from pages.course.flashcards import course_flashcards_page
from pages.course.quizzes import course_quizzes_page
from pages.course.requests import course_requests_page
from pages.dashboard.dashboard import dashboard_page
from pages.home import main_page

app.colors(
    # Core brand colors
    primary="#6B4C9A",
    secondary="#5B21B6",
    accent="#EC4899",
    # Accent & Other colors
    positive="#10B981",
    negative="#EF4444",
    warning="#F59E0B",
    info="#3B82F6",
    # Dark mode shades
    dark="#333333",
    dark_page="#232325",
)


async def do_logout():
    announce(await logout())
    ui.navigate.to("/")


def root():
    with (
        ui.header(elevated=False)
        .classes("items-center justify-between")
        .style("background-color: #2E2F2F")
    ):
        ui.button(on_click=lambda: left_drawer.toggle(), icon="menu")

        ui.link(settings.app_name, "/").style(
            "text-decoration: none; color: inherit; "
        ).classes("text-xl no-underline")

        # Create the dark mode controller ONCE, outside the dropdown
        dark = ui.dark_mode()

        with ui.dropdown_button("Settings", icon="settings", auto_close=True).classes(
            "items-center justify-between"
        ):
            logged_in = get_token_payload() is not None
            with ui.row().classes("justify-center w-full"):
                ui.toggle({True: "Dark Theme", False: "Light Theme"}).bind_value(
                    dark, "value"
                )
            ui.separator()
            if not logged_in:
                ui.item("Login", on_click=lambda: ui.navigate.to("/dashboard"))
            if logged_in:
                ui.item("Logout", on_click=do_logout)

    with ui.left_drawer(fixed=True, top_corner=True, bottom_corner=True) as left_drawer:
        ui.label("Navigation").style("text-decoration: none; color: inherit; ").classes(
            "text-xl no-underline"
        )

        ui.separator()

        course_nav_slot = ui.column().classes("w-full")

        ui.separator().bind_visibility_from(
            course_nav_slot.default_slot, "children", backward=bool
        )

        drawer_slot = ui.expansion(
            "Links", icon="home", group="group", value=True
        ).classes("w-full")

        with drawer_slot:
            ui.link("Home", "/").classes("no-underline")
            ui.link("Dashboard", "/dashboard").classes("no-underline")

        ui.separator()

        # Static navigation with important links for the development
        with ui.expansion("Important links", icon="link", group="group").classes(
            "w-full"
        ):
            ui.link(
                "GitLab Repo", "https://gitlab.com/stefenmarg/retrieve-lms"
            ).classes("no-underline")
            ui.link(
                "GitHub Mirror", "https://github.com/Stefenmarg/retrieve-lms"
            ).classes("no-underline")
            ui.link("NiceGUI", "https://nicegui.io/").classes("no-underline")
            ui.link(
                "Material Icons",
                "https://fonts.google.com/icons?icon.set=Material+Icons",
            ).classes("no-underline")

    # Slot where content is set by child page
    main_slot = ui.column().classes("w-full items-center justify-center gap-2")

    def clears_course_nav(page):
        @wraps(page)
        async def wrapper(*args, **kwargs):
            course_nav_slot.clear()
            result = page(*args, **kwargs)
            if inspect.isawaitable(result):
                result = await result
            return result

        return wrapper

    # URL Based routing for page access
    ui.sub_pages(
        {
            "/": clears_course_nav(partial(main_page, drawer_slot, main_slot)),
            "/auth": clears_course_nav(partial(auth_page, drawer_slot, main_slot)),
            "/dashboard": clears_course_nav(
                partial(dashboard_page, drawer_slot, main_slot)
            ),
            "/course/{course_id}": partial(course_page, main_slot, course_nav_slot),
            "/course/{course_id}/files": partial(
                course_files_page, main_slot, course_nav_slot
            ),
            "/course/{course_id}/quizzes": partial(
                course_quizzes_page, main_slot, course_nav_slot
            ),
            "/course/{course_id}/flashcards": partial(
                course_flashcards_page, main_slot, course_nav_slot
            ),
            "/course/{course_id}/requests": partial(
                course_requests_page, main_slot, course_nav_slot
            ),
        },
        show_404=True,
    )

    with ui.footer(fixed=False).style("background-color: #2E2F2F"):  # noqa: SIM117 Multiple withs complaints
        with ui.row().classes("w-full justify-center gap-20"):
            ui.label("This is a prototype platform and it may produce errors.").classes(
                "text-xl"
            )


app.add_static_files("/static", "static")


ui.run(
    root,
    host="0.0.0.0",
    port=8001,
    storage_secret=settings.storage_secret,
    favicon="./static/favicons/favicon-32x32.png",
    reload=settings.app_debug,
)
