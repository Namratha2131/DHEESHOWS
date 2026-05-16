# Generated manually for the DheeShows bookings app scaffold.

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("theatres", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("locked", "Locked"), ("confirmed", "Confirmed"), ("cancelled", "Cancelled"), ("expired", "Expired")], default="locked", max_length=20)),
                ("total_amount", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ("expires_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("show", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to="theatres.show")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["user", "status"], name="bookings_bo_user_id_189d65_idx"),
                    models.Index(fields=["show", "status"], name="bookings_bo_show_id_8efe85_idx"),
                    models.Index(fields=["expires_at"], name="bookings_bo_expires_115c22_idx"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Seat",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("row", models.CharField(max_length=5)),
                ("number", models.PositiveIntegerField()),
                ("category", models.CharField(max_length=80)),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("status", models.CharField(choices=[("available", "Available"), ("locked", "Locked"), ("booked", "Booked")], default="available", max_length=20)),
                ("locked_until", models.DateTimeField(blank=True, null=True)),
                ("locked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="locked_seats", to=settings.AUTH_USER_MODEL)),
                ("show", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="seats", to="theatres.show")),
            ],
            options={
                "ordering": ["row", "number"],
                "indexes": [
                    models.Index(fields=["show", "status"], name="bookings_se_show_id_35380f_idx"),
                    models.Index(fields=["locked_until"], name="bookings_se_locked__88bfa5_idx"),
                ],
                "constraints": [models.UniqueConstraint(fields=("show", "row", "number"), name="unique_seat_per_show")],
            },
        ),
        migrations.CreateModel(
            name="BookingSeat",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("booking", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="seat_links", to="bookings.booking")),
                ("seat", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="booking_links", to="bookings.seat")),
            ],
            options={
                "constraints": [models.UniqueConstraint(fields=("booking", "seat"), name="unique_seat_per_booking")],
            },
        ),
    ]
