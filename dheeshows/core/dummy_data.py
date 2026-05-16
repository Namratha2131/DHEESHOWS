import random
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import OperationalError, ProgrammingError, transaction
from django.utils import timezone


MOVIE_PREFIXES = [
    "Midnight",
    "Solar",
    "Velvet",
    "Neon",
    "Monsoon",
    "Crimson",
    "Golden",
    "Silent",
    "Electric",
    "Royal",
    "Metro",
    "Hidden",
    "Last",
    "First",
    "Blue",
    "Burning",
    "Glass",
    "Paper",
    "Ocean",
    "Wild",
]
MOVIE_SUFFIXES = [
    "Hearts",
    "Bazaar",
    "Saga",
    "Interval",
    "Dreams",
    "Revenge",
    "Empire",
    "Notes",
    "Promise",
    "Run",
    "Signal",
    "Circle",
    "Road",
    "Season",
    "City",
    "Kingdom",
    "Story",
    "Night",
    "Echoes",
    "Quest",
]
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
LANGUAGES = ["English", "Hindi", "Telugu", "Kannada", "Tamil", "Malayalam", "Marathi", "Odia"]
FORMATS = ["2D", "3D", "4DX", "IMAX 2D", "DOLBY CINEMA 2D", "ICE"]
EVENT_TYPES = ["Live", "Comedy", "Music", "Kids", "Workshop", "Talks", "Fest", "Expo"]
SPORT_TYPES = ["Run", "Walkathon", "Cricket", "Chess", "Cycling", "Basketball", "Pool"]
CITY_AREAS = [
    "Bengaluru",
    "Mumbai",
    "Delhi NCR",
    "Chennai",
    "Hyderabad",
    "Kolkata",
    "Pune",
    "Ahmedabad",
]
THEATRE_BRANDS = ["PVR", "INOX", "Cinepolis", "Miraj", "Galaxy", "Carnival", "Mukta"]
THEATRE_AREAS = ["Orion Mall", "Forum South", "Vega City", "Nexus", "Phoenix Marketcity", "City Centre"]


def _marker_path():
    return Path(settings.BASE_DIR) / ".dummy_data_state"


def _should_refresh():
    marker = _marker_path()
    if not marker.exists():
        return True
    try:
        last_run = timezone.datetime.fromisoformat(marker.read_text().strip())
        if timezone.is_naive(last_run):
            last_run = timezone.make_aware(last_run)
    except ValueError:
        return True
    return timezone.now() - last_run >= timedelta(days=getattr(settings, "DUMMY_DATA_REFRESH_DAYS", 3))


def _write_marker():
    _marker_path().write_text(timezone.now().isoformat())


def _slugify(value):
    return "".join(char.lower() if char.isalnum() else "-" for char in value).strip("-").replace("--", "-")


def _write_svg(relative_path, title, hue):
    media_path = Path(settings.MEDIA_ROOT) / relative_path
    media_path.parent.mkdir(parents=True, exist_ok=True)
    if not media_path.exists():
        media_path.write_text(
            f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="960" viewBox="0 0 640 960">
<defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="1"><stop stop-color="hsl({hue}, 88%, 48%)"/><stop offset="1" stop-color="#111827"/></linearGradient></defs>
<rect width="640" height="960" fill="url(#g)"/>
<circle cx="480" cy="180" r="160" fill="rgba(255,255,255,.18)"/>
<text x="48" y="770" fill="#fff" font-family="Arial" font-size="64" font-weight="700">{title[:18]}</text>
<text x="48" y="830" fill="rgba(255,255,255,.78)" font-family="Arial" font-size="30">DheeShows</text>
</svg>""",
            encoding="utf-8",
        )
    return relative_path


def _ensure_table_accessible(model):
    try:
        model.objects.exists()
    except (OperationalError, ProgrammingError) as exc:
        raise ImproperlyConfigured("Database tables are not ready for dummy data.") from exc


def seed_or_rotate_dummy_data():
    from events.models import Event
    from movies.models import Genre, Movie
    from sports.models import Sport
    from theatres.models import Screen, Show, Theatre

    _ensure_table_accessible(Movie)
    if not _should_refresh():
        return

    random.seed()
    now = timezone.now()

    with transaction.atomic():
        genres = []
        for name in GENRES:
            genre, _ = Genre.objects.get_or_create(name=name, defaults={"slug": _slugify(name)})
            genres.append(genre)

        if Movie.objects.count() < 200:
            Movie.objects.all().delete()
            for index in range(240):
                title = f"{random.choice(MOVIE_PREFIXES)} {random.choice(MOVIE_SUFFIXES)} {index + 1}"
                release_offset = random.randint(-20, 45)
                movie = Movie.objects.create(
                    title=title,
                    slug=f"{_slugify(title)}-{index + 1}",
                    description=f"{title} is a DheeShows dummy movie generated for browsing, search, shows and booking tests.",
                    duration=random.randint(92, 178),
                    release_date=(now + timedelta(days=release_offset)).date(),
                    rating=Decimal(str(round(random.uniform(6.0, 9.8), 1))),
                    votes=random.randint(250, 85000),
                    poster=_write_svg(f"dummy/movies/poster-{index + 1}.svg", title, random.randint(0, 360)),
                    cover_image=_write_svg(f"dummy/movies/cover-{index + 1}.svg", title, random.randint(0, 360)),
                    languages=random.sample(LANGUAGES, random.randint(1, 3)),
                    formats=random.sample(FORMATS, random.randint(1, 3)),
                    is_popular=index < 36,
                    is_premiere=random.choice([True, False]),
                )
                movie.genres.set(random.sample(genres, random.randint(1, 3)))
        else:
            movies = list(Movie.objects.all())
            random.shuffle(movies)
            for position, movie in enumerate(movies):
                movie.rating = Decimal(str(round(random.uniform(6.0, 9.8), 1)))
                movie.votes = max(0, movie.votes + random.randint(-120, 450))
                movie.is_popular = position < 36
                movie.save(update_fields=["rating", "votes", "is_popular"])

        if Event.objects.count() < 50:
            Event.objects.all().delete()
            for index in range(64):
                title = f"{random.choice(EVENT_TYPES)} {random.choice(['Nights', 'Carnival', 'Room', 'Arena', 'Stage', 'Lab'])} {index + 1}"
                Event.objects.create(
                    title=title,
                    slug=f"{_slugify(title)}-{index + 1}",
                    location=f"{random.choice(THEATRE_AREAS)}: {random.choice(CITY_AREAS)}",
                    date=now + timedelta(days=random.randint(1, 35), hours=random.randint(8, 21)),
                    price=Decimal(random.choice(["149.00", "299.00", "450.00", "799.00", "1299.00"])),
                    image=_write_svg(f"dummy/events/event-{index + 1}.svg", title, random.randint(0, 360)),
                )

        if Sport.objects.count() < 20:
            Sport.objects.all().delete()
            for index in range(24):
                title = f"{random.choice(SPORT_TYPES)} Challenge {index + 1}"
                Sport.objects.create(
                    title=title,
                    slug=f"{_slugify(title)}-{index + 1}",
                    location=f"{random.choice(THEATRE_AREAS)}: {random.choice(CITY_AREAS)}",
                    date=now + timedelta(days=random.randint(1, 45), hours=random.randint(6, 18)),
                    price=Decimal(random.choice(["199.00", "499.00", "699.00", "999.00"])),
                    image=_write_svg(f"dummy/sports/sport-{index + 1}.svg", title, random.randint(0, 360)),
                )

        if Theatre.objects.count() < 20:
            Show.objects.all().delete()
            Screen.objects.all().delete()
            Theatre.objects.all().delete()
            theatres = []
            for index in range(28):
                theatre = Theatre.objects.create(
                    name=f"{random.choice(THEATRE_BRANDS)}: {random.choice(THEATRE_AREAS)} {index + 1}",
                    location=random.choice(CITY_AREAS),
                )
                theatres.append(theatre)
                for screen_index in range(random.randint(2, 5)):
                    Screen.objects.create(theatre=theatre, name=f"Screen {screen_index + 1}")

        Show.objects.all().delete()
        bookable_movies = list(Movie.objects.filter(release_date__lte=(now + timedelta(days=3)).date())[:90])
        if not bookable_movies:
            bookable_movies = list(Movie.objects.all()[:90])
        screens = list(Screen.objects.select_related("theatre"))
        show_times = [10, 13, 16, 19, 22]
        for screen in screens:
            for day in range(0, 14):
                for hour in random.sample(show_times, random.randint(2, 4)):
                    movie = random.choice(bookable_movies)
                    show_time = (now + timedelta(days=day)).replace(hour=hour, minute=random.choice([0, 10, 25, 35, 50]), second=0, microsecond=0)
                    Show.objects.create(
                        movie=movie,
                        screen=screen,
                        show_time=show_time,
                        language=random.choice(movie.languages or LANGUAGES),
                        format=random.choice(movie.formats or FORMATS),
                    )

    _write_marker()
