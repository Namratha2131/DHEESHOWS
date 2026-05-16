from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from decimal import Decimal
from datetime import datetime, timedelta
import hashlib
import json
import random
import re
from django.conf import settings
from django.utils import timezone

from movies.views import POPULAR_MOVIES
from movies.models import Movie
from theatres.models import Screen, Show, Theatre

from .models import Booking, BookingSnack, Seat, Snack


CITY_THEATRES = {
    "Bengaluru": [
        ("PVR", "Orion Mall, Dr Rajkumar Road", "2.1 km"),
        ("INOX", "Megaplex Mall of Asia", "3.4 km"),
        ("PVR", "Superplex Forum Mall, Kanakapura Road", "5.2 km"),
        ("PVR", "Nexus Forum, Koramangala", "6.8 km"),
        ("PVR", "Vega City, Bannerghatta Road", "7.6 km"),
        ("Cinepolis", "Lulu Global Mall, Rajajinagar", "8.1 km"),
        ("Miraj", "T Galleria, JP Nagar", "9.4 km"),
        ("INOX", "Garuda Mall, Magrath Road", "10.2 km"),
    ],
    "Mumbai": [
        ("PVR", "Icon Phoenix Palladium, Lower Parel", "2.8 km"),
        ("INOX", "R-City Mall, Ghatkopar", "5.6 km"),
        ("Cinepolis", "Nexus Seawoods, Navi Mumbai", "11.3 km"),
        ("Miraj", "Cinemas Goregaon", "7.8 km"),
        ("PVR", "Juhu Dynamix Mall", "8.5 km"),
        ("INOX", "Megaplex Inorbit, Malad", "9.2 km"),
    ],
    "Delhi NCR": [
        ("PVR", "Select Citywalk, Saket", "3.1 km"),
        ("INOX", "Nehru Place Epicuria", "4.7 km"),
        ("Cinepolis", "DLF Avenue, Saket", "5.6 km"),
        ("PVR", "Vegas Dwarka", "12.3 km"),
        ("Miraj", "Pacific Mall, Subhash Nagar", "9.4 km"),
        ("PVR", "Ambience Mall, Gurugram", "14.8 km"),
    ],
    "Chennai": [
        ("PVR", "VR Mall, Anna Nagar", "3.5 km"),
        ("INOX", "The Marina Mall, OMR", "9.6 km"),
        ("AGS", "T Nagar", "5.3 km"),
        ("PVR", "Grand Galada, Pallavaram", "13.2 km"),
        ("Cinepolis", "BSR Mall, Thoraipakkam", "10.1 km"),
        ("Sathyam", "Royapettah", "4.1 km"),
    ],
    "Hyderabad": [
        ("PVR", "Nexus Mall, Kukatpally", "6.2 km"),
        ("AMB", "Cinemas, Gachibowli", "8.3 km"),
        ("INOX", "GVK One, Banjara Hills", "4.9 km"),
        ("Cinepolis", "Mantra Mall, Attapur", "9.8 km"),
        ("PVR", "Atrium Mall, Gachibowli", "7.4 km"),
        ("Asian", "M Cube Mall, Attapur", "11.1 km"),
    ],
    "Kolkata": [
        ("INOX", "South City Mall", "4.5 km"),
        ("PVR", "Mani Square Mall", "6.7 km"),
        ("Cinepolis", "Acropolis Mall", "5.9 km"),
        ("Miraj", "Newtown", "10.4 km"),
        ("PVR", "Diamond Plaza", "8.6 km"),
    ],
    "Pune": [
        ("PVR", "Phoenix Marketcity, Viman Nagar", "4.3 km"),
        ("INOX", "Amanora Mall", "6.1 km"),
        ("Cinepolis", "Seasons Mall", "7.6 km"),
        ("PVR", "Pavilion Mall, Shivajinagar", "5.2 km"),
        ("City Pride", "Kothrud", "8.4 km"),
    ],
    "Ahmedabad": [
        ("PVR", "Acropolis Mall", "3.8 km"),
        ("INOX", "Himalaya Mall", "5.5 km"),
        ("Cinepolis", "Alpha One Mall", "6.7 km"),
        ("Rajhans", "Nikol", "10.8 km"),
        ("PVR", "Arved Transcube", "7.5 km"),
    ],
}

SCREEN_LABELS = ["Audi 2", "Laser", "Gold", "Dolby 7.1", "IMAX", "ICE", "4DX Hall"]
SHOW_TIME_POOL = ["09:45 AM", "10:50 AM", "01:05 PM", "03:40 PM", "06:55 PM", "07:25 PM", "07:45 PM", "10:10 PM", "10:30 PM"]
PRICE_RANGES = {
    "low": (0, 250),
    "mid": (251, 450),
    "premium": (451, 700),
}

SEAT_SECTION_CONFIG = [
    {"label": "RECLINER ROWS", "price": "430", "row_names": ["L"], "count": 15},
    {"label": "PRIME ROWS", "price": "250", "row_names": ["K", "J", "H", "G"], "count": 19},
    {"label": "CLASSIC PLUS ROWS", "price": "220", "row_names": ["F", "E", "D", "C"], "count": 15},
    {"label": "CLASSIC ROWS", "price": "200", "row_names": ["B", "A"], "count": 15},
]

DEFAULT_SNACKS = [
    {"id": "combo-popcorn", "name": "Popcorn Combo", "description": "Salted popcorn with a soft drink", "price": Decimal("299.00")},
    {"id": "nachos", "name": "Cheese Nachos", "description": "Nachos with cheese dip", "price": Decimal("249.00")},
    {"id": "cold-coffee", "name": "Cold Coffee", "description": "Chilled coffee for the interval", "price": Decimal("179.00")},
]


def _get_movie(slug):
    db_movie = Movie.objects.prefetch_related("genres").filter(slug=slug).first()
    if db_movie:
        return {
            "slug": db_movie.slug,
            "title": db_movie.title,
            "certificate": "UA13+",
            "languages": db_movie.languages or ["Hindi"],
            "genres": [genre.name for genre in db_movie.genres.all()] or ["Drama"],
            "formats": db_movie.formats or ["2D"],
            "rating": f"{db_movie.rating}/10",
            "votes": f"{db_movie.votes} Votes",
            "duration": _duration(db_movie.duration),
            "release_date": f"{db_movie.release_date.day} {db_movie.release_date:%b, %Y}",
            "release_date_value": db_movie.release_date,
            "poster_url": db_movie.poster.url if db_movie.poster else "",
            "cover_url": db_movie.cover_image.url if db_movie.cover_image else "",
        }
    movie = next((movie for movie in POPULAR_MOVIES if movie["slug"] == slug), None)
    if movie is None:
        raise Http404("Movie not found")
    movie = {
        **movie,
        "release_date_value": datetime.strptime(movie["release_date"], "%d %b, %Y").date(),
    }
    return movie


def _get_show(show_id, *, movie=None, city="Bengaluru", language=None, format_name=None, selected_date=None):
    if show_id.startswith("db-"):
        show = get_object_or_404(
            Show.objects.select_related("screen__theatre", "movie"),
            pk=show_id.removeprefix("db-"),
        )
        return _show_from_model(show)

    if movie:
        language = language or movie["languages"][0]
        format_name = format_name or movie["formats"][0]
        selected_date = selected_date or timezone.localdate()
        show = next(
            (item for item in _build_showtime_rows(movie, city, language, format_name, selected_date) if item["id"] == show_id),
            None,
        )
        if show:
            return show
    raise Http404("Show not found")


def _movie_is_bookable(movie):
    release_date = movie.get("release_date_value") or datetime.strptime(movie["release_date"], "%d %b, %Y").date()
    return release_date <= timezone.localdate() + timedelta(days=getattr(settings, "BOOKING_ALLOWED_DAYS", 3))


def _duration(minutes):
    hours, mins = divmod(minutes or 120, 60)
    return f"{hours}h {mins}m"


def _require_bookable(movie):
    if not _movie_is_bookable(movie):
        raise Http404("This movie is visible but booking opens closer to release.")


def _date_options():
    today = timezone.localdate()
    options = []
    for offset in range(4):
        current = today + timedelta(days=offset)
        options.append(
            {
                "value": current.isoformat(),
                "weekday": current.strftime("%a").upper(),
                "day": f"{current.day:02d}",
                "month": current.strftime("%b").upper(),
                "is_bookable": offset < getattr(settings, "BOOKING_ALLOWED_DAYS", 3),
                "date": current,
            }
        )
    return options


def _selected_date(value):
    today = timezone.localdate()
    try:
        selected = datetime.strptime(value or "", "%Y-%m-%d").date()
    except ValueError:
        selected = today
    if selected < today or selected > today + timedelta(days=getattr(settings, "BOOKING_ALLOWED_DAYS", 3) - 1):
        selected = today
    return selected


def _display_date(value):
    if isinstance(value, str):
        value = datetime.strptime(value, "%Y-%m-%d").date()
    return value.strftime("%a, %d %b %Y")


def _stable_rng(*parts):
    seed = int(hashlib.sha256("|".join(str(part) for part in parts).encode()).hexdigest()[:12], 16)
    return random.Random(seed)


def _build_prices(format_name, rng):
    premium_boost = {
        "2D": 0,
        "3D": 40,
        "4DX": 120,
        "4DX 3D": 150,
        "IMAX 2D": 110,
        "IMAX 3D": 140,
        "DOLBY CINEMA 2D": 90,
        "DOLBY CINEMA 3D": 120,
        "Dolby Atmos": 70,
        "ICE": 85,
        "2D SCREEN X": 95,
    }.get(format_name, 35)
    city_boost = rng.choice([0, 10, 20, 30])
    return [
        ("RECLINER ROWS", Decimal(430 + premium_boost + city_boost)),
        ("PRIME ROWS", Decimal(250 + premium_boost // 2 + city_boost)),
        ("CLASSIC PLUS ROWS", Decimal(220 + premium_boost // 3 + city_boost)),
        ("CLASSIC ROWS", Decimal(200 + premium_boost // 4 + city_boost)),
    ]


def _show_from_model(show):
    seats = list(show.seats.all())
    if seats:
        grouped = {}
        for seat in seats:
            grouped.setdefault(seat.category.upper() + " ROWS", seat.price)
        prices = list(grouped.items())
    else:
        prices = [("PRIME ROWS", Decimal("250.00")), ("CLASSIC ROWS", Decimal("200.00"))]
    time_label = show.show_time.strftime("%I:%M %p")
    return {
        "id": f"db-{show.id}",
        "theatre": show.screen.theatre.name,
        "brand": show.screen.theatre.name.split(":")[0][:8],
        "location": show.screen.theatre.location,
        "distance": "Nearby",
        "screen": show.screen.name,
        "language": show.language,
        "format": show.format,
        "times": [time_label],
        "time_options": [
            {
                "time": time_label,
                "show_id": f"db-{show.id}",
                "screen": show.screen.name,
                "prices": prices,
            }
        ],
        "date": show.show_time.date().isoformat(),
        "prices": prices,
        "min_price": min(price for _, price in prices),
    }


def _booking_code(booking):
    return f"DSB{booking.id:05d}"


def _status_tone(booking):
    if getattr(booking, "is_over", False):
        return "over"
    return {
        Booking.Status.CONFIRMED: "confirmed",
        Booking.Status.CANCELLED: "cancelled",
        Booking.Status.LOCKED: "locked",
        Booking.Status.EXPIRED: "expired",
    }.get(booking.status, "default")


def _decorate_booking(booking, now=None):
    now = now or timezone.now()
    booking.is_over = booking.show.show_time <= now
    booking.display_status = "Over" if booking.is_over and booking.status == Booking.Status.CONFIRMED else booking.get_status_display()
    booking.status_tone = _status_tone(booking)
    booking.ticket_code = _booking_code(booking)
    return booking


def _release_stale_seats():
    now = timezone.now()
    Seat.objects.filter(status=Seat.Status.LOCKED, locked_until__lte=now).update(
        status=Seat.Status.AVAILABLE,
        locked_by=None,
        locked_until=None,
    )
    Seat.objects.filter(show__show_time__lt=now, status__in=[Seat.Status.LOCKED, Seat.Status.BOOKED]).update(
        status=Seat.Status.AVAILABLE,
        locked_by=None,
        locked_until=None,
    )
    Booking.objects.filter(status=Booking.Status.LOCKED, expires_at__lte=now).update(
        status=Booking.Status.EXPIRED,
        updated_at=now,
    )


def _show_datetime(selected_date, selected_time):
    if isinstance(selected_date, str):
        selected_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    parsed_time = datetime.strptime(selected_time, "%I:%M %p").time()
    naive = datetime.combine(selected_date, parsed_time)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def _seat_code_parts(code):
    match = re.match(r"^([A-Z]+)(\d+)$", code or "")
    if not match:
        raise ValidationError("Invalid seat selection.")
    return match.group(1), int(match.group(2))


def _section_category(label):
    return label.replace(" ROWS", "").title()


def _ensure_show_seats(show_model, sections):
    for section in sections:
        category = _section_category(section["label"])
        price = Decimal(section["price"])
        for row in section["rows"]:
            for cluster in row["clusters"]:
                for seat in cluster:
                    Seat.objects.get_or_create(
                        show=show_model,
                        row=row["name"],
                        number=int(seat["number"]),
                        defaults={
                            "category": category,
                            "price": price,
                            "status": Seat.Status.BOOKED if seat["status"] == "sold" else Seat.Status.AVAILABLE,
                        },
                    )


def _overlay_persisted_seats(show_model, sections):
    _release_stale_seats()
    statuses = {
        f"{seat.row}{seat.number:02d}": seat.status
        for seat in Seat.objects.filter(show=show_model)
    }
    for section in sections:
        available = 0
        total = 0
        for row in section["rows"]:
            for cluster in row["clusters"]:
                for seat in cluster:
                    total += 1
                    persisted = statuses.get(seat["id"])
                    if persisted in {Seat.Status.BOOKED, Seat.Status.LOCKED}:
                        seat["status"] = "sold"
                    if seat["status"] != "sold":
                        available += 1
        section["available_count"] = available
        section["total_count"] = total
        if available == 0:
            section["status"] = "full"
        elif available / total <= 0.38:
            section["status"] = "fast"
        else:
            section["status"] = "available"
    return sections


def _ensure_show_model(movie, show, selected_date, selected_time, sections=None):
    if str(show["id"]).startswith("db-"):
        show_model = get_object_or_404(Show.objects.select_related("screen__theatre", "movie"), pk=str(show["id"]).removeprefix("db-"))
        if sections is not None:
            _ensure_show_seats(show_model, sections)
        return show_model

    movie_model = get_object_or_404(Movie, slug=movie["slug"])
    theatre, _ = Theatre.objects.get_or_create(name=show["theatre"], location=show.get("location") or "Bengaluru")
    show_time = _show_datetime(selected_date, selected_time)
    screen_name = show["screen"]
    base_screen, _ = Screen.objects.get_or_create(theatre=theatre, name=screen_name)
    has_conflict = Show.objects.filter(screen=base_screen, show_time=show_time).exclude(
        movie=movie_model,
        language=show["language"],
        format=show["format"],
    ).exists()
    if has_conflict:
        screen_name = f"{show['screen']} {show['id'][-4:].upper()}"
    screen, _ = Screen.objects.get_or_create(theatre=theatre, name=screen_name)
    show_model, _ = Show.objects.update_or_create(
        screen=screen,
        show_time=show_time,
        defaults={
            "movie": movie_model,
            "language": show["language"],
            "format": show["format"],
        },
    )
    if sections is not None:
        _ensure_show_seats(show_model, sections)
    return show_model


def _prepare_seat_sections(show, show_model=None):
    sections = _seat_sections(show)
    if show_model is not None:
        _ensure_show_seats(show_model, sections)
        sections = _overlay_persisted_seats(show_model, sections)
    return sections


def _future_times_for_date(times, selected_date):
    if selected_date != timezone.localdate():
        return times
    current_time = timezone.localtime().time()
    return [
        value for value in times
        if datetime.strptime(value, "%I:%M %p").time() > current_time
    ]


def _build_showtime_rows(movie, city, language, format_name, selected_date):
    rng = _stable_rng(movie["slug"], city, language, format_name, selected_date.isoformat())
    theatres = CITY_THEATRES.get(city, CITY_THEATRES["Bengaluru"])[:]
    rng.shuffle(theatres)
    count = min(len(theatres), rng.randint(5, 7))
    rows = []
    for index, (brand, place, distance) in enumerate(theatres[:count]):
        prices = _build_prices(format_name, rng)
        times = rng.sample(SHOW_TIME_POOL, rng.randint(1, 3))
        times.sort(key=lambda value: datetime.strptime(value, "%I:%M %p").time())
        times = _future_times_for_date(times, selected_date)
        if not times:
            continue
        show_key = f"{movie['slug']}|{city}|{index}|{selected_date}"
        rows.append(
            {
                "id": f"g-{hashlib.sha1(show_key.encode()).hexdigest()[:10]}",
                "theatre": f"{brand}: {place}",
                "brand": brand[:8],
                "location": city,
                "distance": distance,
                "screen": rng.choice(SCREEN_LABELS),
                "language": language,
                "format": format_name,
                "times": times,
                "date": selected_date.isoformat(),
                "prices": prices,
                "min_price": min(price for _, price in prices),
            }
        )
    return rows


def _filter_showtime_rows(rows, price_range, sort_by):
    if price_range in PRICE_RANGES:
        low, high = PRICE_RANGES[price_range]
        rows = [
            row for row in rows
            if any(Decimal(low) <= price <= Decimal(high) for _, price in row["prices"])
        ]
    if sort_by == "price":
        rows = sorted(rows, key=lambda row: row["min_price"])
    elif sort_by == "name":
        rows = sorted(rows, key=lambda row: row["theatre"])
    return rows


def _with_time_options(rows):
    for row in rows:
        if row.get("time_options"):
            continue
        row["time_options"] = [
            {
                "time": time,
                "show_id": row["id"],
                "screen": row["screen"],
                "prices": row["prices"],
            }
            for time in row["times"]
        ]
    return rows


def _merge_showtime_rows(rows):
    grouped = {}
    for row in _with_time_options(rows):
        key = (row["theatre"], row.get("location"), row.get("language"), row.get("format"))
        target = grouped.get(key)
        if target is None:
            target = row.copy()
            target["times"] = []
            target["time_options"] = []
            grouped[key] = target
        seen_slots = {(slot["time"], slot.get("screen")) for slot in target["time_options"]}
        for slot in row["time_options"]:
            slot_key = (slot["time"], slot.get("screen"))
            if slot_key in seen_slots:
                continue
            target["times"].append(slot["time"])
            target["time_options"].append(slot)
            seen_slots.add(slot_key)
        target["min_price"] = min(target.get("min_price", row["min_price"]), row["min_price"])
    for row in grouped.values():
        row["time_options"].sort(key=lambda slot: datetime.strptime(slot["time"], "%I:%M %p").time())
        row["times"] = [slot["time"] for slot in row["time_options"]]
    return list(grouped.values())


def _layout_variant(show):
    rng = _stable_rng(show["id"], show["theatre"], show["screen"], "layout")
    variants = [
        [
            {"rows": ["M", "N"], "count": 19, "gaps": [6, 12]},
            {"rows": ["I", "J", "K", "L"], "count": 26, "gaps": [8, 15]},
            {"rows": ["E", "F", "G", "H"], "count": 25, "gaps": [10, 13]},
            {"rows": ["A", "B", "C", "D"], "count": 24, "gaps": [6, 12]},
        ],
        [
            {"rows": ["K", "L"], "count": 15, "gaps": [10]},
            {"rows": ["G", "H", "I", "J"], "count": 19, "gaps": [2, 15]},
            {"rows": ["C", "D", "E", "F"], "count": 15, "gaps": []},
            {"rows": ["A", "B"], "count": 15, "gaps": []},
        ],
        [
            {"rows": ["K", "L"], "count": 17, "gaps": [8]},
            {"rows": ["H", "I", "J"], "count": 21, "gaps": [7, 14]},
            {"rows": ["F", "G"], "count": 23, "gaps": [11]},
            {"rows": ["A", "B", "C", "D", "E"], "count": 20, "gaps": [6, 14]},
        ],
        [
            {"rows": ["N"], "count": 12, "gaps": [6]},
            {"rows": ["K", "L", "M"], "count": 18, "gaps": [5, 13]},
            {"rows": ["F", "G", "H", "I", "J"], "count": 22, "gaps": [9]},
            {"rows": ["A", "B", "C", "D", "E"], "count": 20, "gaps": [10]},
        ],
    ]
    return rng.choice(variants)


def _seat_status(show, seat_id):
    rng = _stable_rng(show["id"], show["theatre"], show["screen"], seat_id)
    roll = rng.random()
    if roll < 0.09:
        return "sold"
    if roll < 0.24:
        return "bestseller"
    return "available"


def _seat_sections(show):
    layout = _layout_variant(show)
    sections = []
    prices = show.get("prices") or [(item["label"], Decimal(item["price"])) for item in SEAT_SECTION_CONFIG]
    for index, (label, price) in enumerate(prices):
        label_lower = label.lower()
        if "recliner" in label_lower:
            icon = "recliner"
            shape_index = 0
        elif "prime" in label_lower:
            icon = "prime"
            shape_index = 1
        elif "plus" in label_lower:
            icon = "classic-plus"
            shape_index = 2
        else:
            icon = "classic"
            shape_index = 3
        shape = layout[shape_index % len(layout)]
        rows = []
        available_count = 0
        total_count = 0
        for row_name in shape["rows"]:
            seats = []
            clusters = [[]]
            for number in range(1, shape["count"] + 1):
                seat_id = f"{row_name}{number:02d}"
                status = _seat_status(show, seat_id)
                if status != "sold":
                    available_count += 1
                total_count += 1
                seat = {
                    "id": seat_id,
                    "number": f"{number:02d}",
                    "price": int(price),
                    "status": status,
                }
                clusters[-1].append(seat)
                if number in shape["gaps"] and number != shape["count"]:
                    clusters.append([])
            rows.append(
                {
                    "name": row_name,
                    "clusters": clusters,
                }
            )
        if available_count == 0:
            status = "full"
        elif available_count / total_count <= 0.38:
            status = "fast"
        else:
            status = "available"
        sections.append(
            {
                "label": label,
                "icon": icon,
                "price": int(price),
                "rows": rows,
                "status": status,
                "total_count": total_count,
                "available_count": available_count,
            }
        )
    return sections


@login_required
def language_format(request, movie_slug):
    movie = _get_movie(movie_slug)
    _require_bookable(movie)
    options = [
        {"language": language, "formats": movie["formats"]}
        for language in movie["languages"]
    ]
    return render(request, "bookings/language_format.html", {"movie": movie, "options": options})


@login_required
def theatre_timings(request, movie_slug):
    _release_stale_seats()
    movie = _get_movie(movie_slug)
    _require_bookable(movie)
    selected_city = request.GET.get("city") or "Bengaluru"
    languages = movie["languages"] or ["Hindi"]
    formats = movie["formats"] or ["2D"]
    language = request.GET.get("language") if request.GET.get("language") in languages else languages[0]
    format_name = request.GET.get("format") if request.GET.get("format") in formats else formats[0]
    selected = _selected_date(request.GET.get("date"))
    price_range = request.GET.get("price", "all")
    sort_by = request.GET.get("sort", "default")
    show_rows = _build_showtime_rows(movie, selected_city, language, format_name, selected)
    db_query = (
        Show.objects.select_related("screen__theatre", "movie")
        .prefetch_related("seats")
        .filter(
            movie__slug=movie["slug"],
            screen__theatre__location=selected_city,
            language=language,
            format=format_name,
            show_time__date=selected,
        )
    )
    if selected == timezone.localdate():
        db_query = db_query.filter(show_time__gt=timezone.now())
    db_rows = _merge_showtime_rows([_show_from_model(show) for show in db_query])
    if db_rows:
        persisted_theatres = {row["theatre"] for row in db_rows}
        show_rows = db_rows + _with_time_options([
            row for row in show_rows
            if row["theatre"] not in persisted_theatres
        ])
    else:
        show_rows = _with_time_options(show_rows)
    show_rows = _filter_showtime_rows(show_rows, price_range, sort_by)
    return render(
        request,
        "bookings/theatre_timings.html",
        {
            "movie": movie,
            "language": language,
            "format_name": format_name,
            "languages": languages,
            "formats": formats,
            "date_options": _date_options(),
            "selected_date": selected.isoformat(),
            "selected_city": selected_city,
            "price_range": price_range,
            "sort_by": sort_by,
            "theatres": show_rows,
        },
    )


@login_required
def seat_count(request, movie_slug, show_id):
    _release_stale_seats()
    movie = _get_movie(movie_slug)
    _require_bookable(movie)
    language = request.GET.get("language") or movie["languages"][0]
    format_name = request.GET.get("format") or movie["formats"][0]
    selected_city = request.GET.get("city") or "Bengaluru"
    selected_date = _selected_date(request.GET.get("date"))
    show = _get_show(show_id, movie=movie, city=selected_city, language=language, format_name=format_name, selected_date=selected_date)
    selected_time = request.GET.get("time") or show["times"][0]
    seed_sections = _seat_sections(show)
    show_model = _ensure_show_model(movie, show, selected_date, selected_time, seed_sections)
    seat_sections = _overlay_persisted_seats(show_model, seed_sections)
    return render(
        request,
        "bookings/seat_count.html",
        {
            "movie": movie,
            "show": show,
            "language": language,
            "format_name": format_name,
            "selected_city": selected_city,
            "selected_date": selected_date.isoformat(),
            "selected_date_display": _display_date(selected_date),
            "selected_time": selected_time,
            "seat_counts": range(1, 9),
            "seat_sections": seat_sections,
        },
    )


@login_required
def seat_layout(request, movie_slug, show_id):
    _release_stale_seats()
    movie = _get_movie(movie_slug)
    _require_bookable(movie)
    language = request.GET.get("language") or movie["languages"][0]
    format_name = request.GET.get("format") or movie["formats"][0]
    selected_city = request.GET.get("city") or "Bengaluru"
    selected_date = _selected_date(request.GET.get("date"))
    show = _get_show(show_id, movie=movie, city=selected_city, language=language, format_name=format_name, selected_date=selected_date)
    selected_time = request.GET.get("time") or show["times"][-1]
    count = min(int(request.GET.get("count", 2)), 8)
    seed_sections = _seat_sections(show)
    show_model = _ensure_show_model(movie, show, selected_date, selected_time, seed_sections)
    seat_sections = _overlay_persisted_seats(show_model, seed_sections)

    if request.method == "POST":
        selected_codes = request.POST.getlist("seats")
        if len(selected_codes) != count:
            messages.error(request, f"Please select exactly {count} seat{'s' if count != 1 else ''}.")
            return redirect(request.get_full_path())
        try:
            seat_filters = [_seat_code_parts(code) for code in selected_codes]
            seats = []
            for row, number in seat_filters:
                seats.append(Seat.objects.get(show=show_model, row=row, number=number))
            booking = Booking.create_locked_booking(user=request.user, show=show_model, seats=seats)
            booking.confirm()
        except (Seat.DoesNotExist, ValidationError) as exc:
            message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            messages.error(request, message or "One or more selected seats are no longer available.")
            return redirect(request.get_full_path())
        messages.success(request, "Booking confirmed. Your seats are blocked for this show.")
        return redirect("bookings:ticket_detail", booking_id=booking.id)

    return render(
        request,
        "bookings/seat_layout.html",
        {
            "movie": movie,
            "show": show,
            "language": language,
            "format_name": format_name,
            "selected_city": selected_city,
            "selected_date": selected_date.isoformat(),
            "selected_date_display": _display_date(selected_date),
            "selected_time": selected_time,
            "count": count,
            "seat_sections": seat_sections,
            "seat_sections_json": json.dumps(seat_sections),
        },
    )


@login_required
def cancel_booking(request):
    if request.method == "POST":
        request.session.pop("selected_booking_seats", None)
    return redirect("movies:list")


@login_required
def my_tickets(request):
    _release_stale_seats()
    bookings = list(
        Booking.objects.filter(user=request.user)
        .select_related("show__movie", "show__screen__theatre")
        .prefetch_related("seat_links__seat", "snack_links")
        .order_by("-created_at")
    )
    now = timezone.now()
    for booking in bookings:
        _decorate_booking(booking, now)
    upcoming_bookings = sorted(
        [booking for booking in bookings if not booking.is_over],
        key=lambda booking: (-booking.created_at.timestamp(), booking.show.show_time),
    )
    past_bookings = sorted(
        [booking for booking in bookings if booking.is_over],
        key=lambda booking: (-booking.show.show_time.timestamp(), -booking.created_at.timestamp()),
    )
    return render(
        request,
        "bookings/my_tickets.html",
        {
            "bookings": bookings,
            "upcoming_bookings": upcoming_bookings,
            "past_bookings": past_bookings,
        },
    )


@login_required
def ticket_detail(request, booking_id):
    _release_stale_seats()
    booking = get_object_or_404(
        Booking.objects.select_related("show__movie", "show__screen__theatre").prefetch_related(
            "seat_links__seat",
            "snack_links__snack",
        ),
        pk=booking_id,
        user=request.user,
    )
    _decorate_booking(booking)
    snacks = list(Snack.objects.filter(is_available=True))
    existing_snacks = {link.snack_id: link.quantity for link in booking.snack_links.all()}
    snack_cards = [
        {"snack": snack, "quantity": existing_snacks.get(snack.id, 0)}
        for snack in snacks
    ]

    if request.method == "POST" and request.POST.get("action") == "snacks":
        if snacks:
            for snack in snacks:
                quantity = int(request.POST.get(f"snack_{snack.id}", 0) or 0)
                if quantity > 0:
                    BookingSnack.objects.update_or_create(
                        booking=booking,
                        snack=snack,
                        defaults={"quantity": min(quantity, 10), "price": snack.price},
                    )
                else:
                    BookingSnack.objects.filter(booking=booking, snack=snack).delete()
            messages.success(request, "Snacks and drinks updated.")
        else:
            messages.info(request, "Add snacks in admin to enable saved snack orders.")
        return redirect("bookings:ticket_detail", booking_id=booking.id)

    return render(
        request,
        "bookings/ticket_detail.html",
        {
            "booking": booking,
            "snacks": snacks,
            "snack_cards": snack_cards,
            "default_snacks": DEFAULT_SNACKS,
            "cancel_cutoff_hours": Booking.CANCELLATION_CUTOFF_HOURS,
        },
    )


@login_required
def cancel_ticket(request, booking_id):
    booking = get_object_or_404(Booking.objects.select_related("show"), pk=booking_id, user=request.user)

    if request.method == "POST":
        if booking.can_cancel:
            booking.cancel()
            messages.success(request, "Ticket cancelled and seats released.")
        else:
            messages.error(
                request,
                f"Tickets can be cancelled only until {Booking.CANCELLATION_CUTOFF_HOURS} hours before showtime.",
            )

    return redirect("bookings:ticket_detail", booking_id=booking.id)
