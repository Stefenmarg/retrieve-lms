from functools import partial

from modules.config import settings
from nicegui import app, ui
from pages.auth.auth import auth_page
from pages.course.course import course_page
from pages.dashboard.dashboard import dashboard_page
from pages.home import main_page
from modules.endpoints.auth import logout
from modules.uilib import announce
from modules.api import get_token_payload

def root():
    with (
        ui.header(elevated=True)
        .classes("items-center justify-between")
        .style("background-color: #2E2F2F")
    ):
        ui.button(on_click=lambda: left_drawer.toggle(), icon="menu")
        ui.label(f"{settings.app_name}")

        logged_in = get_token_payload() is not None

        with ui.dropdown_button('Settings', icon='settings', auto_close=True):
            if not logged_in:
                ui.item('Login', on_click=lambda: ui.navigate.to('/dashboard'))
            if logged_in:
                ui.item('Logout', on_click=lambda: (announce(logout()), ui.navigate.to('/')))
            
    with ui.left_drawer(fixed=True, top_corner=True, bottom_corner=True) as left_drawer:
        ui.label("Navigation menu")
        
        # Dynamic navigation menu with constant links and per-page links support
        ui.separator()
        drawer_slot = ui.expansion('Links', icon='home', group="group", value=True).classes('w-full')
        with drawer_slot:
            ui.link("Home", "/")
            ui.link("Dashboard", "/dashboard")

        # Static navigation menu with helpful links
        ui.separator()
        with ui.expansion('Important links', icon='link', group="group").classes('w-full'):
            ui.link("GitLab Repo", "https://gitlab.com/stefenmarg/retrieve-lms")
            ui.link("GitHub Mirror", "https://github.com/Stefenmarg/retrieve-lms")
            ui.link("NiceGUI", "https://nicegui.io/")
            ui.link(
                "Material Icons", "https://fonts.google.com/icons?icon.set=Material+Icons"
            )

    # Slot where content is set by child page
    main_slot = ui.column().classes(
        "w-full items-center justify-center gap-2"
    )

    # URL Based routing for page access
    ui.sub_pages(
        {
            "/": partial(main_page, drawer_slot, main_slot),
            "/auth": partial(auth_page, drawer_slot, main_slot),
            "/dashboard": partial(dashboard_page, drawer_slot, main_slot),
            "/course/{course_id}": partial(course_page, drawer_slot, main_slot),
        },
        show_404=True,
    )

    with ui.footer().style("background-color: #2E2F2F"):
        with ui.row().classes("w-full justify-center gap-20"):
            ui.label("This platform is still in the Alpha phase.").classes(
                "text-xl font-large"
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
