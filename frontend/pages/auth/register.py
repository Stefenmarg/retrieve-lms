from modules.config import settings
from modules.endpoints.auth import login, register
from modules.forms.auth_rules import (
    full_name_validation_rules,
    password_validation_rules,
    username_validation_rules,
)
from modules.uilib import SIGNUP_ROLES, SIGNUP_ROLES_DEMO, announce
from nicegui import ui


def register_page(slot, redirected, redirected_to):
    # The allowed register roles, if the platform is
    # in demo mode allow admin account creation
    if settings.app_demo:
        SIGNUP_ROLES_LIST = SIGNUP_ROLES_DEMO
    else:
        SIGNUP_ROLES_LIST = SIGNUP_ROLES

    async def try_register():
        # Validate form content
        fields_valid = [
            full_name.validate(),
            username.validate(),
            password.validate(),
            verification_password.validate(),
        ]

        if not all(fields_valid):
            return

        if password.value != verification_password.value:
            ui.notify("Passwords do not match", color="negative")
            return

        # Send registration request
        response = await register(
            full_name.value.strip(),
            username.value.strip(),
            password.value,
            role.value,
        )

        announce(response)
        if not response.is_success:
            return

        # Now that the account was created, send login request
        response = await login(
            username.value.strip(),
            password.value,
        )
        announce(response)

        # Navigate to the page the user originally wanted to access
        if (
            redirected
            and redirected_to.startswith("/")
            and not redirected_to.startswith("//")
        ):
            ui.navigate.to(redirected_to)
            return

        # Else navigate to the dashboard
        ui.navigate.to("/dashboard")

    with slot:
        ui.label("Create an account")

        # The register form
        with ui.column().classes("w-full"):
            full_name = (
                ui.input(
                    placeholder="Your full name", validation=full_name_validation_rules
                )
                .props("autofocus")
                .on("keydown.enter", lambda: username.run_method("focus"))
                .classes("w-full")
            )

            username = (
                ui.input(
                    placeholder="Your username", validation=username_validation_rules
                )
                .props("autofocus")
                .on("keydown.enter", lambda: password.run_method("focus"))
                .classes("w-full")
            )

            password = (
                ui.input(
                    placeholder="Enter password",
                    password=True,
                    password_toggle_button=True,
                    validation=password_validation_rules,
                )
                .on("keydown.enter", lambda: verification_password.run_method("focus"))
                .classes("w-full")
            )

            verification_password = (
                ui.input(
                    placeholder="Re-Enter password",
                    password=True,
                    password_toggle_button=True,
                    validation=password_validation_rules,
                )
                .on("keydown.enter", try_register)
                .classes("w-full")
            )

        with ui.row().classes("justify-center gap-2 q-mt-lg"):
            role = ui.toggle(
                SIGNUP_ROLES_LIST,
                value=SIGNUP_ROLES_LIST[0],
            )

        with ui.row().classes("justify-end gap-2 q-mt-lg"):
            ui.button("Register", on_click=try_register).props("color=primary")
