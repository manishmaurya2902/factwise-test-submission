"""Thin HTTP adapter for the JSON-string API classes."""
import json
from django.http import JsonResponse, HttpResponseNotAllowed
from user import User
from team import Team
from project_board import ProjectBoard

SERVICES = {"users": User(), "teams": Team(), "boards": ProjectBoard()}
NO_BODY_METHODS = {"list_users", "list_teams"}


def dispatch(request, resource, action):
    service = SERVICES.get(resource)
    method = getattr(service, action, None) if service else None
    if method is None or action.startswith("_") or not callable(method):
        return JsonResponse({"error": "Unknown API operation"}, status=404)
    if request.method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        return HttpResponseNotAllowed(["GET", "POST", "PUT", "PATCH", "DELETE"])
    try:
        if action in NO_BODY_METHODS:
            result = method()
        else:
            if not request.body:
                raise ValueError("A JSON request body is required")
    
            try:
                payload = json.loads(request.body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Request body must be valid JSON") from exc
            result = method(json.dumps(payload))
        return JsonResponse(json.loads(result), safe=not isinstance(json.loads(result), list))
    except (ValueError, TypeError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        return JsonResponse({"error": "Internal server error"}, status=500)
