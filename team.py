"""Concrete team management API."""
from team_base import TeamBase
from storage import JsonStore
from validation import find_record, json_result, new_id, parse_request, required_text, require_id, timestamp

class Team(TeamBase):
    MAX_USERS = 50
    def __init__(self): self.teams, self.users = JsonStore("teams"), JsonStore("users")
    def create_team(self, request):
        d = parse_request(request, ("name", "description", "admin")); name = required_text(d, "name", 64)
        desc = required_text(d, "description", 128, allow_empty=True); admin = require_id(d, "admin")
        find_record(self.users.read(), admin, "Admin user"); teams = self.teams.read()
        if any(t["name"].casefold() == name.casefold() for t in teams): raise ValueError("Team name must be unique")
        tid = new_id(); teams.append({"id": tid, "name": name, "description": desc, "creation_time": timestamp(), "admin": admin, "user_ids": [admin]})
        self.teams.write(teams); return json_result({"id": tid})
    def list_teams(self): return json_result([{k:t[k] for k in ("name", "description", "creation_time", "admin")} for t in self.teams.read()])
    def describe_team(self, request):
        d = parse_request(request, ("id",)); t = find_record(self.teams.read(), require_id(d), "Team")
        return json_result({k:t[k] for k in ("name", "description", "creation_time", "admin")})
    def update_team(self, request):
        d = parse_request(request, ("id", "team"))
        if not isinstance(d["team"], dict): raise ValueError("team must be an object")
        p = d["team"]; teams = self.teams.read(); t = find_record(teams, require_id(d), "Team")
        name = required_text(p, "name", 64); desc = required_text(p, "description", 128, allow_empty=True); admin = require_id(p, "admin")
        find_record(self.users.read(), admin, "Admin user")
        if any(x["id"] != t["id"] and x["name"].casefold() == name.casefold() for x in teams): raise ValueError("Team name must be unique")
        t.update(name=name, description=desc, admin=admin)
        if admin not in t["user_ids"]: t["user_ids"].append(admin)
        self.teams.write(teams); return json_result({})
    def add_users_to_team(self, request):
        d = parse_request(request, ("id", "users"))
        if not isinstance(d["users"], list) or len(d["users"]) > self.MAX_USERS: raise ValueError("users must be a list containing at most 50 user IDs")
        teams = self.teams.read(); t = find_record(teams, require_id(d), "Team"); users = self.users.read()
        for uid in d["users"]:
            if not isinstance(uid, str) or not any(u["id"] == uid for u in users): raise ValueError(f"User not found: {uid}")
        merged = list(dict.fromkeys(t["user_ids"] + d["users"]))
        if len(merged) > self.MAX_USERS: raise ValueError("A team cannot contain more than 50 users")
        t["user_ids"] = merged; self.teams.write(teams); return json_result({})
    def remove_users_from_team(self, request):
        d = parse_request(request, ("id", "users"))
        if not isinstance(d["users"], list) or len(d["users"]) > self.MAX_USERS: raise ValueError("users must be a list containing at most 50 user IDs")
        teams = self.teams.read(); t = find_record(teams, require_id(d), "Team")
        if t["admin"] in d["users"]: raise ValueError("The team admin cannot be removed from the team")
        known_ids = {u["id"] for u in self.users.read()}
        for uid in d["users"]:
            if not isinstance(uid, str): raise ValueError("Each user ID must be a string")
            if uid not in known_ids: raise ValueError(f"User not found: {uid}")
        t["user_ids"] = [uid for uid in t["user_ids"] if uid not in d["users"]]
        self.teams.write(teams); return json_result({})
    def list_team_users(self, request):
        d = parse_request(request, ("id",)); t = find_record(self.teams.read(), require_id(d), "Team")
        users = {u["id"]:u for u in self.users.read()}
        return json_result([{"id":uid, "name":users[uid]["name"], "display_name":users[uid]["display_name"]} for uid in t["user_ids"] if uid in users])
