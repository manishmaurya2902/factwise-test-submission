# Team Project Planner

## About the Project

This project is a simple team project planner built using Python and Django. It provides APIs to manage users, teams, project boards, and tasks. It also allows tasks to be assigned to team members and tracks their status.

## Features

- Create and manage users and teams.
- Add or remove users from teams.
- Create and close project boards.
- Add tasks, assign users, and update task status.
- Export board details to a text file.
- Store application data locally using JSON files.

## Technologies Used

- Python
- Django
- JSON file storage

## How to Run

1. Clone or download the project.
2. Create and activate a virtual environment.
3. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the Django server:

   ```bash
   python manage.py runserver
   ```

5. Use `curl` or any API testing tool to test the endpoints.

## Design Decisions

I used JSON files for storage because the assignment requires local file-based persistence. I kept the code modular by separating user, team, and board operations from validation and storage logic. Django is used to expose these operations through HTTP APIs, while Python's built-in libraries handle JSON processing, IDs, and timestamps.

## Assumptions

- Usernames and team names must be unique.
- A team can have a maximum of 50 members.
- Tasks can only be added to open boards.
- A board can be closed only when all its tasks are complete.
- Task assignees must belong to the board's team.
