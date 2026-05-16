import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from bookings.models import Seat, Snack
from events.models import Event
from movies.models import Cast, Crew, Genre, Movie, Review
from sports.models import Sport
from theatres.models import Screen, Show, Theatre


MOVIE_COUNT = 240
EVENT_COUNT = 90
SPORT_COUNT = 50
THEATRE_COUNT = 24
SCREEN_COUNT = 3
SHOW_DAYS = 5

GENRES = [
    "Drama",
    "Action",
    "Thriller",
    "Comedy",
    "Adventure",
    "Family",
    "Romantic",
    "Fantasy",
    "Musical",
    "Animation",
    "Horror",
    "Biography",
    "Crime",
    "Documentary",
    "Historical",
    "Mystery",
    "Period",
    "Psychological",
    "Sci-Fi",
]

LANGUAGES = ["English", "Hindi", "Kannada", "Tamil", "Telugu", "Malayalam", "Marathi", "Odia"]
FORMATS = ["2D", "3D", "4DX", "IMAX 2D", "Dolby Cinema 2D"]
MOVIE_PREFIXES = [
    "Midnight",
    "Solar",
    "Captain",
    "Monsoon",
    "Velvet",
    "Crimson",
    "Silent",
    "Project",
    "Metro",
    "Neon",
    "Golden",
    "River",
    "City",
    "Final",
    "Starlight",
    "Hidden",
    "Royal",
    "Signal",
    "Rainfall",
    "Blue",
]
MOVIE_SUFFIXES = [
    "Saga",
    "Hearts",
    "Kavach",
    "Notes",
    "Screen",
    "Echoes",
    "Interval",
    "Nights",
    "Files",
    "Run",
    "Kingdom",
    "Promise",
    "Dream",
    "Code",
    "Trail",
    "Signal",
    "Club",
    "Frontier",
    "Legacy",
    "Chronicle",
]
EVENT_TYPES = [
    "Live Concert",
    "Comedy Night",
    "Food Carnival",
    "Art Workshop",
    "Startup Meetup",
    "Classical Evening",
    "Theatre Festival",
    "Kids Carnival",
    "Book Talk",
    "Dance Showcase",
]
SPORT_TYPES = [
    "5K Challenge Run",
    "Football Screening",
    "Cricket Fan Park",
    "Badminton League",
    "Cycling Sprint",
    "Chess Masters",
    "Basketball Jam",
    "Marathon Expo",
    "Pool Championship",
    "Mixed Martial Arts Night",
]
CITY_AREAS = [
    "Bengaluru",
    "Mumbai",
    "Delhi NCR",
    "Chennai",
    "Hyderabad",
    "Pune",
    "Kolkata",
    "Ahmedabad",
]
THEATRE_BRANDS = ["PVR", "INOX", "Cinepolis", "Miraj", "DheePlex", "Galaxy", "Carnival", "Sangam"]
THEATRE_AREAS = [
    "Orion Mall",
    "Forum South",
    "Vega City",
    "Phoenix Marketcity",
    "Nexus Mall",
    "MG Road",
    "Whitefield",
    "Koramangala",
    "Indiranagar",
    "Hebbal",
    "Jayanagar",
    "Electronic City",
]
CAST_NAMES = [
    "Aarav Kapoor",
    "Ishaan Rao",
    "Meera Nair",
    "Kavya Menon",
    "Rohan Shetty",
    "Diya Sharma",
    "Arjun Varma",
    "Nila Krishnan",
    "Vikram Sethi",
    "Tara Iyer",
    "Kabir Das",
    "Ananya Bose",
    "Samar Khan",
    "Ira Sen",
    "Dev Malhotra",
    "Maya Fernandes",
]
CREW_NAMES = [
    "Ritu Anand",
    "Naveen Bhat",
    "Farah Qureshi",
    "Prakash Nambiar",
    "Leela Thomas",
    "Manav Chopra",
    "Sonia Pillai",
    "Harish Kulkarni",
    "Asha Dutta",
    "Rehan Mirza",
]
REVIEW_LINES = [
    "A stylish entertainer with strong moments.",
    "The second half lands beautifully.",
    "Great music, crisp pacing, and memorable scenes.",
    "A crowd-friendly watch with polished visuals.",
    "The performances make the story work.",
]


def write_svg(relative_path, title, hue):
    media_root = Path(settings.MEDIA_ROOT)
    path = media_root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    escaped = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1300" viewBox="0 0 900 1300">
<defs>
<linearGradient id="bg" x1="0" x2="1" y1="0" y2="1">
<stop stop-color="hsl({hue}, 88%, 18%)"/>
<stop offset="0.55" stop-color="hsl({(hue + 30) % 360}, 82%, 34%)"/>
<stop offset="1" stop-color="hsl({(hue + 65) % 360}, 90%, 48%)"/>
</linearGradient>
</defs>
<rect width="900" height="1300" rx="42" fill="url(#bg)"/>
<circle cx="690" cy="280" r="190" fill="rgba(255,255,255,.08)"/>
<circle cx="130" cy="1080" r="260" fill="rgba(0,0,0,.22)"/>
<text x="70" y="1020" fill="#fff" font-family="Arial, sans-serif" font-size="72" font-weight="800">{escaped}</text>
<text x="72" y="1100" fill="rgba(255,255,255,.78)" font-family="Arial, sans-serif" font-size="34">DheeShows</text>
</svg>"""
    path.write_text(svg, encoding="utf-8")
    return relative_path.replace("\\", "/")


def make_aware(days, hour, minute=0):
    base = date.today() + timedelta(days=days)
    return timezone.make_aware(datetime.combine(base, time(hour, minute)))


def movie_title(index):
    return f"{MOVIE_PREFIXES[index % len(MOVIE_PREFIXES)]} {MOVIE_SUFFIXES[(index * 7) % len(MOVIE_SUFFIXES)]}"


class Command(BaseCommand):
    help = "Seed DheeShows with realistic dummy movies, events, sports, theatres, shows, seats, snacks, and generated images."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Clear generated seed data before rebuilding it.")
        parser.add_argument("--force", action="store_true", help="Rebuild seed records even if enough data already exists.")

    def handle(self, *args, **options):
        rng = random.Random(20260510)
        if not options["reset"] and not options["force"] and self._has_enough_data():
            self.stdout.write(self.style.SUCCESS("Seed data already exists. Use --force to refresh generated records."))
            return

        with transaction.atomic():
            if options["reset"]:
                self._reset_seed_data()
            genre_map = self._seed_genres()
            cast_members = self._seed_cast(rng)
            crew_members = self._seed_crew(rng)
            movies = self._seed_movies(rng, genre_map, cast_members, crew_members)
            self._seed_reviews(rng, movies)
            self._seed_events(rng)
            self._seed_sports(rng)
            shows = self._seed_theatres_and_shows(rng, movies)
            self._seed_seats(shows)
            self._seed_snacks()

        self.stdout.write(self.style.SUCCESS("DheeShows seed data is ready."))

    def _has_enough_data(self):
        return (
            Movie.objects.count() >= 200
            and Event.objects.count() >= 80
            and Sport.objects.count() >= 40
            and Theatre.objects.count() >= 20
            and Show.objects.count() >= 300
        )

    def _reset_seed_data(self):
        Seat.objects.filter(show__screen__theatre__name__contains=":").delete()
        Show.objects.filter(screen__theatre__name__contains=":").delete()
        Screen.objects.filter(theatre__name__contains=":").delete()
        Theatre.objects.filter(name__contains=":").delete()
        Review.objects.filter(movie__slug__startswith="seed-movie-").delete()
        Movie.objects.filter(slug__startswith="seed-movie-").delete()
        Event.objects.filter(slug__startswith="seed-event-").delete()
        Sport.objects.filter(slug__startswith="seed-sport-").delete()

    def _seed_genres(self):
        genres = {}
        for name in GENRES:
            genre, _ = Genre.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
            genres[name] = genre
        return genres

    def _seed_cast(self, rng):
        people = []
        for index in range(72):
            name = f"{CAST_NAMES[index % len(CAST_NAMES)]} {index // len(CAST_NAMES) + 1}"
            person, _ = Cast.objects.get_or_create(
                name=name,
                defaults={
                    "role_name": rng.choice(["Lead", "Supporting", "Special Appearance"]),
                    "photo": write_svg(f"dummy/cast/cast-{index + 1}.svg", name, (index * 23) % 360),
                },
            )
            people.append(person)
        return people

    def _seed_crew(self, rng):
        people = []
        departments = ["Director", "Writer", "Musician", "Cinematographer", "Editor"]
        for index in range(45):
            department = departments[index % len(departments)]
            name = f"{CREW_NAMES[index % len(CREW_NAMES)]} {index // len(CREW_NAMES) + 1}"
            person, _ = Crew.objects.get_or_create(
                name=name,
                department=department,
                defaults={
                    "role": department,
                    "photo": write_svg(f"dummy/crew/crew-{index + 1}.svg", name, (index * 31) % 360),
                },
            )
            people.append(person)
        return people

    def _seed_movies(self, rng, genre_map, cast_members, crew_members):
        movies = []
        for index in range(MOVIE_COUNT):
            title = movie_title(index)
            slug = f"seed-movie-{index + 1:03d}-{slugify(title)}"
            language_count = rng.randint(1, 3)
            format_count = rng.randint(1, 3)
            release_offset = rng.randint(-90, 45)
            movie, _ = Movie.objects.update_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "description": f"{title} follows a memorable journey packed with emotion, spectacle, and city-sized entertainment.",
                    "duration": rng.randint(105, 175),
                    "release_date": date.today() + timedelta(days=release_offset),
                    "rating": Decimal(str(round(rng.uniform(6.8, 9.6), 1))),
                    "votes": rng.randint(800, 25000),
                    "poster": write_svg(f"dummy/movies/posters/movie-{index + 1:03d}.svg", title, (index * 17) % 360),
                    "cover_image": write_svg(f"dummy/movies/covers/movie-{index + 1:03d}.svg", title, (index * 17 + 45) % 360),
                    "languages": rng.sample(LANGUAGES, language_count),
                    "formats": rng.sample(FORMATS, format_count),
                    "is_popular": index % 3 != 0,
                    "is_premiere": index % 5 == 0,
                },
            )
            movie.genres.set(rng.sample(list(genre_map.values()), rng.randint(2, 3)))
            movie.cast.set(rng.sample(cast_members, 4))
            movie.crew.set(rng.sample(crew_members, 3))
            movies.append(movie)
        return movies

    def _seed_reviews(self, rng, movies):
        Review.objects.filter(movie__slug__startswith="seed-movie-").delete()
        for movie in movies[:160]:
            for number in range(2):
                Review.objects.create(
                    movie=movie,
                    name=rng.choice(CAST_NAMES),
                    rating=Decimal(str(round(rng.uniform(3.0, 5.0), 1))),
                    comment=rng.choice(REVIEW_LINES),
                )

    def _seed_events(self, rng):
        for index in range(EVENT_COUNT):
            event_type = EVENT_TYPES[index % len(EVENT_TYPES)]
            city = CITY_AREAS[index % len(CITY_AREAS)]
            title = f"{event_type}: {MOVIE_PREFIXES[index % len(MOVIE_PREFIXES)]} Edition"
            Event.objects.update_or_create(
                slug=f"seed-event-{index + 1:03d}-{slugify(title)}",
                defaults={
                    "title": title,
                    "location": f"{rng.choice(THEATRE_AREAS)}, {city}",
                    "date": make_aware(rng.randint(1, 30), rng.randint(10, 21), rng.choice([0, 15, 30])),
                    "price": Decimal(rng.choice(["199.00", "299.00", "499.00", "799.00", "999.00"])),
                    "image": write_svg(f"dummy/events/event-{index + 1:03d}.svg", title, (index * 29) % 360),
                },
            )

    def _seed_sports(self, rng):
        for index in range(SPORT_COUNT):
            sport_type = SPORT_TYPES[index % len(SPORT_TYPES)]
            city = CITY_AREAS[(index * 2) % len(CITY_AREAS)]
            title = f"{sport_type} {index + 1}"
            Sport.objects.update_or_create(
                slug=f"seed-sport-{index + 1:03d}-{slugify(title)}",
                defaults={
                    "title": title,
                    "location": f"{rng.choice(THEATRE_AREAS)}, {city}",
                    "date": make_aware(rng.randint(1, 28), rng.randint(6, 20), rng.choice([0, 30])),
                    "price": Decimal(rng.choice(["149.00", "249.00", "399.00", "599.00", "799.00"])),
                    "image": write_svg(f"dummy/sports/sport-{index + 1:03d}.svg", title, (index * 37) % 360),
                },
            )

    def _seed_theatres_and_shows(self, rng, movies):
        shows = []
        show_slots = [(10, 30), (13, 45), (16, 30), (19, 30), (22, 10)]
        bookable_movies = [movie for movie in movies if movie.release_date <= date.today()]

        for city_index, city in enumerate(CITY_AREAS):
            for index in range(max(5, THEATRE_COUNT // 4)):
                theatre, _ = Theatre.objects.get_or_create(
                    name=f"{THEATRE_BRANDS[(index + city_index) % len(THEATRE_BRANDS)]}: {THEATRE_AREAS[(index * 2 + city_index) % len(THEATRE_AREAS)]}",
                    location=city,
                )
                for screen_number in range(1, SCREEN_COUNT + 1):
                    screen, _ = Screen.objects.get_or_create(theatre=theatre, name=f"Screen {screen_number}")
                    for day_offset in range(SHOW_DAYS):
                        for slot_index, (hour, minute) in enumerate(show_slots[:3]):
                            movie = bookable_movies[
                                (city_index * 31 + index * 17 + screen_number * 5 + day_offset * 3 + slot_index)
                                % len(bookable_movies)
                            ]
                            language = rng.choice(movie.languages or ["Hindi"])
                            show_format = rng.choice(movie.formats or ["2D"])
                            show_time = make_aware(day_offset, hour, minute)
                            show, _ = Show.objects.update_or_create(
                                screen=screen,
                                show_time=show_time,
                                defaults={
                                    "movie": movie,
                                    "language": language,
                                    "format": show_format,
                                },
                            )
                            shows.append(show)
        return shows

    def _seed_seats(self, shows):
        rows = [
            ("A", "Classic", Decimal("200.00"), 12),
            ("B", "Classic", Decimal("200.00"), 12),
            ("C", "Classic Plus", Decimal("220.00"), 14),
            ("D", "Classic Plus", Decimal("220.00"), 14),
            ("E", "Prime", Decimal("250.00"), 16),
            ("F", "Prime", Decimal("250.00"), 16),
            ("G", "Recliner", Decimal("430.00"), 10),
        ]
        seats_to_create = []
        for show in shows:
            if show.seats.exists():
                continue
            for row, category, price, count in rows:
                for number in range(1, count + 1):
                    seats_to_create.append(
                        Seat(show=show, row=row, number=number, category=category, price=price)
                    )
        Seat.objects.bulk_create(seats_to_create, ignore_conflicts=True, batch_size=1000)

    def _seed_snacks(self):
        snacks = [
            ("Classic Popcorn", "Salted popcorn tub", "180.00"),
            ("Cheese Popcorn", "Cheesy popcorn tub", "220.00"),
            ("Caramel Popcorn", "Caramel glazed popcorn", "240.00"),
            ("Cold Coffee", "Chilled coffee", "160.00"),
            ("Nachos Combo", "Nachos with salsa", "260.00"),
            ("Soft Drink", "Choice of cola", "120.00"),
            ("Fries", "Crispy potato fries", "150.00"),
            ("Movie Combo", "Popcorn and drink", "299.00"),
        ]
        for index, (name, description, price) in enumerate(snacks, start=1):
            Snack.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                    "price": Decimal(price),
                    "image": write_svg(f"dummy/snacks/snack-{index}.svg", name, (index * 41) % 360),
                },
            )
