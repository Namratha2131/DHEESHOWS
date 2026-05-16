from django.contrib import admin

from .models import Cast, Crew, Genre, Movie, Review


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "release_date", "rating", "votes", "is_popular", "is_premiere")
    list_filter = ("genres", "is_popular", "is_premiere", "release_date")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Cast)
class CastAdmin(admin.ModelAdmin):
    list_display = ("name", "role_name")
    search_fields = ("name", "role_name")


@admin.register(Crew)
class CrewAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "role")
    list_filter = ("department",)
    search_fields = ("name", "department", "role")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("movie", "name", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("movie__title", "name", "comment")
