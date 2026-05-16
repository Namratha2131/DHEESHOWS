from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from datetime import timedelta


class Seat(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        LOCKED = "locked", "Locked"
        BOOKED = "booked", "Booked"

    show = models.ForeignKey("theatres.Show", on_delete=models.CASCADE, related_name="seats")
    row = models.CharField(max_length=5)
    number = models.PositiveIntegerField()
    category = models.CharField(max_length=80)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    locked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="locked_seats")
    locked_until = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["row", "number"]
        constraints = [
            models.UniqueConstraint(fields=["show", "row", "number"], name="unique_seat_per_show"),
        ]
        indexes = [
            models.Index(fields=["show", "status"]),
            models.Index(fields=["locked_until"]),
        ]

    def __str__(self):
        return f"{self.show} - {self.row}{self.number:02d}"

    @property
    def is_lock_expired(self):
        return self.status == self.Status.LOCKED and self.locked_until and self.locked_until <= timezone.now()

    def release_if_expired(self):
        if self.is_lock_expired:
            self.status = self.Status.AVAILABLE
            self.locked_by = None
            self.locked_until = None
            self.save(update_fields=["status", "locked_by", "locked_until"])

    def lock_for(self, user):
        self.release_if_expired()
        if self.status == self.Status.BOOKED:
            raise ValidationError("Seat is already booked.")
        if self.status == self.Status.LOCKED and self.locked_by_id != user.id:
            raise ValidationError("Seat is temporarily locked.")
        self.status = self.Status.LOCKED
        self.locked_by = user
        self.locked_until = timezone.now() + timedelta(minutes=10)
        self.save(update_fields=["status", "locked_by", "locked_until"])

    def release_lock(self):
        if self.status == self.Status.LOCKED:
            self.status = self.Status.AVAILABLE
            self.locked_by = None
            self.locked_until = None
            self.save(update_fields=["status", "locked_by", "locked_until"])


class Booking(models.Model):
    CANCELLATION_CUTOFF_HOURS = 3

    class Status(models.TextChoices):
        LOCKED = "locked", "Locked"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    show = models.ForeignKey("theatres.Show", on_delete=models.CASCADE, related_name="bookings")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LOCKED)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["show", "status"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return f"Booking #{self.pk} - {self.user} - {self.status}"

    @property
    def is_expired(self):
        return self.status == self.Status.LOCKED and self.expires_at <= timezone.now()

    @property
    def can_cancel(self):
        if self.status not in [self.Status.LOCKED, self.Status.CONFIRMED]:
            return False
        return self.show.show_time - timezone.now() >= timedelta(hours=self.CANCELLATION_CUTOFF_HOURS)

    @property
    def seats_display(self):
        return ", ".join(
            f"{link.seat.row}{link.seat.number:02d}" for link in self.seat_links.select_related("seat")
        )

    @property
    def snacks_total(self):
        return sum(link.line_total for link in self.snack_links.all())

    @property
    def grand_total(self):
        return self.total_amount + self.snacks_total

    @classmethod
    def create_locked_booking(cls, *, user, show, seats):
        allowed_until = timezone.localdate() + timedelta(days=getattr(settings, "BOOKING_ALLOWED_DAYS", 3) - 1)
        if timezone.localdate(show.show_time) > allowed_until:
            raise ValidationError("Booking is allowed only for shows within the next 3 days.")
        if show.show_time <= timezone.now():
            raise ValidationError("This showtime has already passed.")
        if len(seats) > 8:
            raise ValidationError("A maximum of 8 seats can be booked at once.")

        with transaction.atomic():
            locked_seats = Seat.objects.select_for_update().filter(pk__in=[seat.pk for seat in seats])
            booking = cls.objects.create(
                user=user,
                show=show,
                expires_at=timezone.now() + timedelta(minutes=10),
            )
            total = 0
            for seat in locked_seats:
                seat.lock_for(user)
                BookingSeat.objects.create(booking=booking, seat=seat, price=seat.price)
                total += seat.price
            booking.total_amount = total
            booking.save(update_fields=["total_amount"])
            return booking

    def confirm(self):
        with transaction.atomic():
            locked_seats = Seat.objects.select_for_update().filter(booking_links__booking=self)
            for seat in locked_seats:
                seat.release_if_expired()
                if seat.status != Seat.Status.LOCKED or seat.locked_by_id != self.user_id:
                    raise ValidationError("One or more seats are no longer available.")
                seat.status = Seat.Status.BOOKED
                seat.locked_until = None
                seat.save(update_fields=["status", "locked_until"])
            self.status = self.Status.CONFIRMED
            self.save(update_fields=["status", "updated_at"])

    def cancel(self):
        with transaction.atomic():
            seats = Seat.objects.select_for_update().filter(booking_links__booking=self)
            for seat in seats:
                if seat.status == Seat.Status.LOCKED and seat.locked_by_id == self.user_id:
                    seat.release_lock()
                elif seat.status == Seat.Status.BOOKED:
                    seat.status = Seat.Status.AVAILABLE
                    seat.locked_by = None
                    seat.locked_until = None
                    seat.save(update_fields=["status", "locked_by", "locked_until"])
            self.status = self.Status.CANCELLED
            self.save(update_fields=["status", "updated_at"])

    def expire_if_needed(self):
        if self.is_expired:
            self.cancel()
            self.status = self.Status.EXPIRED
            self.save(update_fields=["status", "updated_at"])


class BookingSeat(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="seat_links")
    seat = models.ForeignKey(Seat, on_delete=models.PROTECT, related_name="booking_links")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["booking", "seat"], name="unique_seat_per_booking"),
        ]

    def __str__(self):
        return f"{self.booking} - {self.seat}"


class Snack(models.Model):
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=220, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to="bookings/snacks/", blank=True, null=True)
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class BookingSnack(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="snack_links")
    snack = models.ForeignKey(Snack, on_delete=models.PROTECT, related_name="booking_links")
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["booking", "snack"], name="unique_snack_per_booking"),
        ]

    @property
    def line_total(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.booking} - {self.snack} x {self.quantity}"
