"""Concrete project board and task management API."""

from project_board_base import ProjectBoardBase
from storage import JsonStore, ROOT_DIR
from validation import (
    find_record,
    json_result,
    new_id,
    parse_request,
    required_text,
    require_id,
    timestamp,
)


class ProjectBoard(ProjectBoardBase):
    TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

    def __init__(self):
        self.boards = JsonStore("boards")
        self.tasks = JsonStore("tasks")
        self.teams = JsonStore("teams")
        self.users = JsonStore("users")

    def create_board(self, request):
        data = parse_request(
            request, ("name", "description", "team_id")
        )

        name = required_text(data, "name", 64)
        description = required_text(
            data, "description", 128, allow_empty=True
        )
        team_id = require_id(data, "team_id")

        find_record(self.teams.read(), team_id, "Team")
        boards = self.boards.read()

        for board in boards:
            if (
                board["team_id"] == team_id
                and board["name"].casefold() == name.casefold()
            ):
                raise ValueError(
                    "Board name must be unique within a team"
                )

        board_id = new_id()

        boards.append({
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "creation_time": timestamp(),
            "status": "OPEN",
            "end_time": None,
        })

        self.boards.write(boards)
        return json_result({"id": board_id})

    def close_board(self, request):
        data = parse_request(request, ("id",))
        boards = self.boards.read()

        board = find_record(
            boards, require_id(data), "Board"
        )

        if board["status"] == "CLOSED":
            raise ValueError("Board is already closed")

        tasks = self.tasks.read()

        has_incomplete_tasks = any(
            task["board_id"] == board["id"]
            and task["status"] != "COMPLETE"
            for task in tasks
        )

        if has_incomplete_tasks:
            raise ValueError(
                "Cannot close a board while tasks are incomplete"
            )

        board["status"] = "CLOSED"
        board["end_time"] = timestamp()

        self.boards.write(boards)
        return json_result({})

    def add_task(self, request):
        data = parse_request(
            request,
            ("title", "description", "user_id", "board_id"),
        )

        title = required_text(data, "title", 64)
        description = required_text(
            data, "description", 128, allow_empty=True
        )
        user_id = require_id(data, "user_id")
        board_id = require_id(data, "board_id")

        find_record(self.users.read(), user_id, "User")

        board = find_record(
            self.boards.read(), board_id, "Board"
        )

        if board["status"] != "OPEN":
            raise ValueError(
                "Tasks can only be added to an OPEN board"
            )

        team = find_record(
            self.teams.read(), board["team_id"], "Team"
        )

        team_members = team.get("user_ids", [])
        team_admin = team.get("admin")

        if user_id not in team_members and user_id != team_admin:
            raise ValueError(
                "Task assignee must belong to the board's team"
            )

        tasks = self.tasks.read()

        for task in tasks:
            if (
                task["board_id"] == board_id
                and task["title"].casefold() == title.casefold()
            ):
                raise ValueError(
                    "Task title must be unique within a board"
                )

        task_id = new_id()

        tasks.append({
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "creation_time": timestamp(),
            "status": "OPEN",
        })

        self.tasks.write(tasks)
        return json_result({"id": task_id})

    def update_task_status(self, request):
        data = parse_request(request, ("id", "status"))
        status = data["status"]

        if (
            not isinstance(status, str)
            or status not in self.TASK_STATUSES
        ):
            raise ValueError(
                "status must be OPEN, IN_PROGRESS, or COMPLETE"
            )

        tasks = self.tasks.read()
        task = find_record(tasks, require_id(data), "Task")

        board = find_record(
            self.boards.read(), task["board_id"], "Board"
        )

        if board["status"] != "OPEN":
            raise ValueError(
                "Tasks on a CLOSED board cannot be updated"
            )

        task["status"] = status

        self.tasks.write(tasks)
        return json_result({})

    def list_boards(self, request):
        data = parse_request(request, ("id",))
        team_id = require_id(data)

        find_record(self.teams.read(), team_id, "Team")

        open_boards = [
            {
                "id": board["id"],
                "name": board["name"],
            }
            for board in self.boards.read()
            if (
                board["team_id"] == team_id
                and board["status"] == "OPEN"
            )
        ]

        return json_result(open_boards)

    def export_board(self, request):
        data = parse_request(request, ("id",))
        board = find_record(
            self.boards.read(), require_id(data), "Board"
        )

        tasks = [
            task
            for task in self.tasks.read()
            if task["board_id"] == board["id"]
        ]

        users = {
            user["id"]: user
            for user in self.users.read()
        }

        output_dir = ROOT_DIR / "out"
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = (
            f"board_{board['id'].replace('-', '')[:12]}.txt"
        )

        separator = "=" * 72

        lines = [
            separator,
            f"PROJECT BOARD: {board['name']}",
            separator,
            f"Description : {board['description']}",
            f"Status      : {board['status']}",
            f"Created     : {board['creation_time']}",
            f"Closed      : {board.get('end_time') or 'Not closed'}",
            f"Task count  : {len(tasks)}",
            "",
            "TASKS",
            "-" * 72,
        ]

        if not tasks:
            lines.append("No tasks have been added to this board.")

        for index, task in enumerate(tasks, start=1):
            assignee = (
                users.get(task["user_id"], {})
                .get("display_name", "Unknown user")
            )

            lines.extend([
                f"{index}. {task['title']} [{task['status']}]",
                f"   Assigned to: {assignee}",
                f"   Description: {task['description']}",
                f"   Created: {task['creation_time']}",
                "",
            ])

        output_path = output_dir / filename
        output_path.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

        return json_result({"out_file": filename})
