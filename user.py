
"""Concrete user management API."""

from user_base import UserBase
from storage import JsonStore
from validation import (
    find_record,
    json_result,
    new_id,
    parse_request,
    required_text,
    require_id,
    timestamp,
)


class User(UserBase):

    def __init__(self):
        self.users = JsonStore("users")
        self.teams = JsonStore("teams")

    def create_user(self, request):
        data = parse_request(
            request, ("name", "display_name")
        )

        name = required_text(data, "name", 64)
        display_name = required_text(
            data, "display_name", 64
        )

        users = self.users.read()

        for user in users:
            if user["name"].casefold() == name.casefold():
                raise ValueError(
                    "User name must be unique"
                )

        user_id = new_id()

        users.append({
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "description": display_name,
            "creation_time": timestamp(),
        })

        self.users.write(users)
        return json_result({"id": user_id})

    def list_users(self):
        user_fields = (
            "name",
            "display_name",
            "creation_time",
        )

        users = [
            {
                field: user[field]
                for field in user_fields
            }
            for user in self.users.read()
        ]

        return json_result(users)

    def describe_user(self, request):
        data = parse_request(request, ("id",))

        user = find_record(
            self.users.read(),
            require_id(data),
            "User",
        )

        return json_result({
            "name": user["name"],
            "description": user.get(
                "description",
                user["display_name"],
            ),
            "creation_time": user["creation_time"],
        })

    def update_user(self, request):
        data = parse_request(request, ("id", "user"))

        if not isinstance(data["user"], dict):
            raise ValueError(
                "user must be an object"
            )

        updates = data["user"]

        if "name" in updates:
            raise ValueError(
                "User name cannot be updated"
            )

        display_name = required_text(
            updates, "display_name", 128
        )

        users = self.users.read()

        user = find_record(
            users,
            require_id(data),
            "User",
        )

        user["display_name"] = display_name
        user["description"] = display_name

        self.users.write(users)
        return json_result({})

    def get_user_teams(self, request):
        data = parse_request(request, ("id",))
        user_id = require_id(data)

        find_record(
            self.users.read(),
            user_id,
            "User",
        )

        user_teams = [
            {
                field: team[field]
                for field in (
                    "name",
                    "description",
                    "creation_time",
                )
            }
            for team in self.teams.read()
            if (
                user_id in team.get("user_ids", [])
                or team.get("admin") == user_id
            )
        ]

        return json_result(user_teams)
