from django.urls import path

from . import views


app_name = "sports"

urlpatterns = [
    path("", views.sports_home, name="home"),
    path("<slug:slug>/", views.sport_detail, name="detail"),
]
