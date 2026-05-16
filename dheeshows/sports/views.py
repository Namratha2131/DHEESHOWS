from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from .models import Sport


SPORT_TYPES = [
    "Running",
    "Chess",
    "Card Games",
    "Walking",
    "Cricket",
    "Shooting",
    "Basketball",
    "Cycling",
    "Mixed Martial Arts",
    "Motorsports",
    "Pool",
]

SPORTS = [
    {
        "slug": "walkathon-step-forward",
        "title": "Walkathon - Step Forward, Give back!",
        "location": "St Josephs School CBSE: Bengaluru",
        "date": "Sun, 10 May",
        "date_long": "Sun 10 May 2026",
        "price": "499",
        "category": "Walkathon",
        "tags": ["Walking", "Running"],
        "theme": "sport-walk",
        "description": "A community walkathon for fitness, friendship, and giving back to the city.",
    },
    {
        "slug": "10k-pro-run",
        "title": "10K Pro Run",
        "location": "Decathlon Sports Arena",
        "date": "Sun, 31 May",
        "date_long": "Sun 31 May 2026",
        "price": "799",
        "category": "5k",
        "tags": ["Running"],
        "theme": "sport-run",
        "description": "A timed 10K race experience with hydration zones, route support, and finish-line energy.",
    },
    {
        "slug": "green-blr-2",
        "title": "Green BLR 2.0",
        "location": "Cubbon Park: Bengaluru",
        "date": "Sun, 16 Aug",
        "date_long": "Sun 16 Aug 2026",
        "price": "590",
        "category": "Marathon",
        "tags": ["Running", "Walking"],
        "theme": "sport-green",
        "description": "Run for a greener Bengaluru with every registration supporting urban tree planting.",
    },
    {
        "slug": "5k-challenge-run",
        "title": "5K Challenge Run",
        "location": "Decathlon Sports Arena",
        "date": "Sun, 31 May",
        "date_long": "Sun 31 May 2026",
        "price": "699",
        "category": "5k",
        "tags": ["Running"],
        "theme": "sport-5k",
        "description": "A beginner-friendly 5K challenge with race bibs, medals, and group warmups.",
    },
]


@login_required
def sports_home(request):
    db_sports = list(Sport.objects.filter(date__gte=timezone.now()).order_by("date")[:80])
    sports = [_sport_from_model(sport) for sport in db_sports] or SPORTS
    sport_types = _unique_values(sports, "tags") or SPORT_TYPES
    max_price = max((sport["price_number"] for sport in sports), default=5000)
    return render(
        request,
        "sports/sport_list.html",
        {
            "sports": sports,
            "sport_types": sport_types,
            "max_price": max_price,
            "city": "Bengaluru",
        },
    )


@login_required
def sport_detail(request, slug):
    db_sport = Sport.objects.filter(slug=slug).first()
    if db_sport:
        sport = _sport_from_model(db_sport)
        source_sports = [_sport_from_model(item) for item in Sport.objects.filter(date__gte=timezone.now()).exclude(slug=slug).order_by("date")[:24]]
    else:
        sport = next((sport for sport in SPORTS if sport["slug"] == slug), None)
        source_sports = [item for item in SPORTS if item["slug"] != slug]
    if sport is None:
        raise Http404("Sport not found")
    sport = _detail_item(sport)
    return render(
        request,
        "events/event_detail.html",
        {
            "item": sport,
            "kind": "Sport",
            "related_items": _related_items(sport, source_sports),
        },
    )


def _sport_from_model(sport):
    category = _sport_category(sport.title)
    return {
        "slug": sport.slug,
        "title": sport.title,
        "location": sport.location,
        "date": _short_date(sport.date),
        "date_long": _long_date(sport.date),
        "date_iso": sport.date.date().isoformat() if hasattr(sport.date, "date") else "",
        "day": f"{sport.date:%a}".upper() if hasattr(sport.date, "strftime") else "",
        "day_num": f"{sport.date.day:02d}" if hasattr(sport.date, "strftime") else "",
        "month": f"{sport.date:%b}".upper() if hasattr(sport.date, "strftime") else "",
        "price": f"{sport.price:.0f}",
        "price_number": float(sport.price),
        "category": category,
        "tags": [category] if category in SPORT_TYPES else ["Running"],
        "duration": "2 Hours",
        "age": "All age groups",
        "languages": ["English"],
        "badge": "Promoted" if sport.id % 6 == 0 else "",
        "theme": "sport-run",
        "image_url": sport.image.url if sport.image else "",
        "description": f"{sport.title} is available for booking at {sport.location}.",
    }


def _detail_item(item):
    item = item.copy()
    item.setdefault("image_url", "")
    item.setdefault("duration", "2 Hours")
    item.setdefault("age", "All age groups")
    item.setdefault("languages", ["English"])
    item.setdefault("tags", [item.get("category", "Sports")])
    item["language_text"] = ", ".join(item.get("languages") or [])
    return item


def _related_items(item, items):
    item_tags = set(item.get("tags") or [])
    related = []
    fallback = []
    for candidate in items:
        candidate = _detail_item(candidate)
        if candidate["slug"] == item["slug"]:
            continue
        if item_tags.intersection(candidate.get("tags") or []):
            related.append(candidate)
        else:
            fallback.append(candidate)
    return (related + fallback)[:4]


def _sport_category(title):
    title_lower = title.lower()
    if "cricket" in title_lower:
        return "Cricket"
    if "basketball" in title_lower:
        return "Basketball"
    if "chess" in title_lower:
        return "Chess"
    if "cycling" in title_lower:
        return "Cycling"
    if "walk" in title_lower:
        return "Walking"
    if "motor" in title_lower:
        return "Motorsports"
    if "pool" in title_lower:
        return "Pool"
    return "Running"


def _unique_values(items, key):
    values = []
    seen = set()
    for item in items:
        raw_values = item.get(key, [])
        if isinstance(raw_values, str):
            raw_values = [raw_values]
        for value in raw_values:
            if value and value not in seen:
                seen.add(value)
                values.append(value)
    return values


def _short_date(value):
    return f"{value:%a}, {value.day} {value:%b}" if hasattr(value, "strftime") else ""


def _long_date(value):
    return f"{value:%a} {value.day} {value:%B %Y, %I:%M %p}" if hasattr(value, "strftime") else ""
