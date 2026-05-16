from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "date_of_birth", "created_at")
    search_fields = ("user__email", "user__first_name", "user__last_name")
    list_filter = ("city", "terms_accepted")
