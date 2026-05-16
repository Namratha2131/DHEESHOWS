from django.conf import settings
from django.db import models


class Profile(models.Model):
    CITY_CHOICES = [
        ("Bengaluru", "Bengaluru"),
        ("Hyderabad", "Hyderabad"),
        ("Chennai", "Chennai"),
        ("Mumbai", "Mumbai"),
        ("Delhi", "Delhi"),
        ("Pune", "Pune"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.FileField(upload_to="avatars/", blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    city = models.CharField(max_length=40, choices=CITY_CHOICES, default="Bengaluru")
    terms_accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} profile"
