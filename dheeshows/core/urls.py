from django.urls import path

from . import views


app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("search/", views.search, name="search"),
    path("search/suggest/", views.search_suggest, name="search_suggest"),
    path("search/clear/", views.clear_recent_searches, name="clear_searches"),
    path("search/theatres/<slug:theatre_id>/", views.theatre_movies, name="theatre_movies"),
]
