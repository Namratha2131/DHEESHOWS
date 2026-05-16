from django.contrib import admin

from .models import Screen, Show, Theatre


class ScreenInline(admin.TabularInline):
    model = Screen
    extra = 0


@admin.register(Theatre)
class TheatreAdmin(admin.ModelAdmin):
    list_display = ("name", "location")
    search_fields = ("name", "location")
    inlines = [ScreenInline]


@admin.register(Screen)
class ScreenAdmin(admin.ModelAdmin):
    list_display = ("name", "theatre")
    list_filter = ("theatre",)
    search_fields = ("name", "theatre__name", "theatre__location")


@admin.register(Show)
class ShowAdmin(admin.ModelAdmin):
    list_display = ("movie", "screen", "show_time", "language", "format")
    list_filter = ("language", "format", "show_time", "screen__theatre")
    search_fields = ("movie__title", "screen__name", "screen__theatre__name")
    autocomplete_fields = ("movie", "screen")
