from django.urls import path
from planner.views import dispatch

urlpatterns = [path("api/<str:resource>/<str:action>/", dispatch, name="api-dispatch")]
