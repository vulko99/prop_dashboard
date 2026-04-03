from django.urls import path

from . import views

urlpatterns = [
    path("landing/", views.landing, name="landing"),
    path("", views.dashboard, name="dashboard"),
    path("api/psychology/", views.trader_psychology_json, name="trader_psychology_json"),
]
