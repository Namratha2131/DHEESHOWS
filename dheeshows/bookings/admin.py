from django.contrib import admin

from .models import Booking, BookingSeat, BookingSnack, Seat, Snack


class BookingSeatInline(admin.TabularInline):
    model = BookingSeat
    extra = 0
    readonly_fields = ("price", "created_at")


class BookingSnackInline(admin.TabularInline):
    model = BookingSnack
    extra = 0
    readonly_fields = ("price", "created_at")


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ("show", "row", "number", "category", "price", "status", "locked_until")
    list_filter = ("status", "category", "show")
    search_fields = ("row", "show__movie__title", "show__screen__theatre__name")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "show", "status", "total_amount", "expires_at", "created_at")
    list_filter = ("status", "show", "created_at")
    search_fields = ("user__username", "show__movie__title", "show__screen__theatre__name")
    inlines = [BookingSeatInline, BookingSnackInline]


@admin.register(BookingSeat)
class BookingSeatAdmin(admin.ModelAdmin):
    list_display = ("booking", "seat", "price", "created_at")
    list_filter = ("seat__category",)


@admin.register(Snack)
class SnackAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "is_available")
    list_filter = ("is_available",)
    search_fields = ("name", "description")


@admin.register(BookingSnack)
class BookingSnackAdmin(admin.ModelAdmin):
    list_display = ("booking", "snack", "quantity", "price", "created_at")
    list_filter = ("snack",)
