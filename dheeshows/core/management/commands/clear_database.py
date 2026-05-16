from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile
from bookings.models import Booking, BookingSeat, BookingSnack, Seat, Snack
from events.models import Event
from movies.models import Cast, Crew, Genre, Movie, Review
from sports.models import Sport
from theatres.models import Screen, Show, Theatre


class Command(BaseCommand):
    help = "Clear all DheeShows application data, including user accounts. Migrations are not touched."

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="Required confirmation flag.")

    def handle(self, *args, **options):
        if not options["yes"]:
            raise CommandError("This deletes users and all app data. Re-run with --yes if you are sure.")

        User = get_user_model()
        with transaction.atomic():
            BookingSnack.objects.all().delete()
            BookingSeat.objects.all().delete()
            Booking.objects.all().delete()
            Seat.objects.all().delete()
            Snack.objects.all().delete()
            Show.objects.all().delete()
            Screen.objects.all().delete()
            Theatre.objects.all().delete()
            Review.objects.all().delete()
            Movie.objects.all().delete()
            Genre.objects.all().delete()
            Cast.objects.all().delete()
            Crew.objects.all().delete()
            Event.objects.all().delete()
            Sport.objects.all().delete()
            Profile.objects.all().delete()
            User.objects.all().delete()

        self.stdout.write(self.style.SUCCESS("Database cleared. Migrations/schema are still intact."))
