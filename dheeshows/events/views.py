from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from .models import Event


EVENT_CATEGORIES = [
    "Workshops",
    "Music Shows",
    "Comedy Shows",
    "Kids",
    "Performances",
    "Meetups",
    "Conferences",
    "Exhibitions",
    "Screening",
    "Award shows",
    "Talks",
]

EVENTS = [
    {
        "slug": "kumar-sanu-live",
        "title": "Kumar Sanu Live in Bengaluru",
        "location": "Phoenix Market City: Bengaluru",
        "date": "Sat, 9 May",
        "date_long": "Sat 9 May 2026",
        "price": "599",
        "category": "Concerts",
        "tags": ["Music Shows", "Performances"],
        "badge": "Promoted",
        "theme": "event-fire",
        "description": "A nostalgic night of timeless melodies, live band arrangements, and crowd-favorite classics.",
    },
    {
        "slug": "happily-never-after",
        "title": "Happily Never After! (HSR Indiranagar...)",
        "location": "Bloom Creative Zone, HSR Layout",
        "date": "Sun, 3 May onwards",
        "date_long": "Sun 3 May 2026 onwards",
        "price": "149",
        "category": "Stand up Comedy",
        "tags": ["Comedy Shows", "Performances"],
        "badge": "Promoted",
        "theme": "event-pink",
        "description": "A sharp comedy evening about modern relationships, bad dates, and happy endings gone sideways.",
    },
    {
        "slug": "rambo-circus",
        "title": "Rambo Circus - Bengaluru",
        "location": "St. John's Auditorium: Bengaluru",
        "date": "Sun, 3 May",
        "date_long": "Sun 3 May 2026",
        "price": "350",
        "category": "Entertainment",
        "tags": ["Kids", "Performances"],
        "badge": "",
        "theme": "event-circus",
        "description": "A family-friendly circus show with acrobatics, lights, laughter, and stage spectacle.",
    },
    {
        "slug": "moor-jana",
        "title": "Moor Jana - Kannada Crowdwork Show",
        "location": "Vyoma ArtSpace and Studio",
        "date": "Sat, 9 May onwards",
        "date_long": "Sat 9 May 2026 onwards",
        "price": "399",
        "category": "Stand up Comedy",
        "tags": ["Comedy Shows"],
        "badge": "",
        "theme": "event-yellow",
        "description": "Kannada crowdwork packed with local flavor, quick wit, and completely unscripted moments.",
    },
    {
        "slug": "parsec-whitefield",
        "title": "Param Science Experience Centre(ParSEC Whitefield)",
        "location": "Param Science Experience Centre: Bengaluru",
        "date": "Tue, 5 May - Fri, 8 May",
        "date_long": "Tue 5 May 2026 - Fri 8 May 2026",
        "price": "450",
        "category": "Education",
        "tags": ["Kids", "Workshops", "Exhibitions"],
        "badge": "",
        "theme": "event-parsec",
        "description": "Welcome to PARSEC Whitefield, a science experience centre that breaks all the rules of a traditional museum.",
    },
    {
        "slug": "choco-cake-festival",
        "title": "Choco Cake Festival",
        "location": "Palace Grounds: Bengaluru",
        "date": "Fri, 1 May - Tue, 12 May",
        "date_long": "Fri 1 May 2026 - Tue 12 May 2026",
        "price": "299",
        "category": "Food Festival",
        "tags": ["Kids", "Exhibitions"],
        "badge": "",
        "theme": "event-sweet",
        "description": "Dessert counters, chef demos, tasting passes, and a weekend built for chocolate fans.",
    },
]


@login_required
def event_list(request):
    db_events = list(Event.objects.filter(date__gte=timezone.now()).order_by("date")[:120])
    events = [_event_from_model(event) for event in db_events] or EVENTS
    categories = _unique_values(events, "tags") or EVENT_CATEGORIES
    languages = _unique_values(events, "languages") or ["English"]
    max_price = max((event["price_number"] for event in events), default=5000)
    return render(
        request,
        "events/event_list.html",
        {
            "events": events,
            "categories": categories,
            "languages": languages,
            "max_price": max_price,
            "city": "Bengaluru",
        },
    )


@login_required
def event_detail(request, slug):
    db_event = Event.objects.filter(slug=slug).first()
    if db_event:
        event = _event_from_model(db_event)
        source_events = [_event_from_model(item) for item in Event.objects.filter(date__gte=timezone.now()).exclude(slug=slug).order_by("date")[:24]]
    else:
        event = next((event for event in EVENTS if event["slug"] == slug), None)
        source_events = [item for item in EVENTS if item["slug"] != slug]
    if event is None:
        raise Http404("Event not found")
    event = _detail_item(event, "Event")
    return render(
        request,
        "events/event_detail.html",
        {
            "item": event,
            "kind": "Event",
            "related_items": _related_items(event, source_events),
        },
    )


def _event_from_model(event):
    category = _event_category(event.title)
    return {
        "slug": event.slug,
        "title": event.title,
        "location": event.location,
        "date": _short_date(event.date),
        "date_long": _long_date(event.date),
        "date_iso": event.date.date().isoformat() if hasattr(event.date, "date") else "",
        "day": f"{event.date:%a}".upper() if hasattr(event.date, "strftime") else "",
        "day_num": f"{event.date.day:02d}" if hasattr(event.date, "strftime") else "",
        "month": f"{event.date:%b}".upper() if hasattr(event.date, "strftime") else "",
        "price": f"{event.price:.0f}",
        "price_number": float(event.price),
        "category": category,
        "tags": [category] if category in EVENT_CATEGORIES else ["Performances"],
        "languages": [_event_language(event.title)],
        "duration": "2 Hours",
        "age": "All age groups",
        "badge": "Promoted" if event.id % 7 == 0 else "",
        "theme": "event-fire",
        "image_url": event.image.url if event.image else "",
        "description": f"{event.title} is available for booking at {event.location}.",
    }


def _detail_item(item, kind):
    item = item.copy()
    item.setdefault("image_url", "")
    item.setdefault("duration", "2 Hours")
    item.setdefault("age", "All age groups")
    item.setdefault("languages", ["English", "Kannada"] if kind == "Event" else ["English"])
    item.setdefault("tags", [item.get("category", kind)])
    item["language_text"] = ", ".join(item.get("languages") or [])
    return item


def _related_items(item, items):
    item_tags = set(item.get("tags") or [])
    related = []
    fallback = []
    for candidate in items:
        candidate = _detail_item(candidate, "Event")
        if candidate["slug"] == item["slug"]:
            continue
        if item_tags.intersection(candidate.get("tags") or []):
            related.append(candidate)
        else:
            fallback.append(candidate)
    return (related + fallback)[:4]


def _event_category(title):
    title_lower = title.lower()
    if "comedy" in title_lower:
        return "Comedy Shows"
    if "concert" in title_lower or "music" in title_lower:
        return "Music Shows"
    if "workshop" in title_lower:
        return "Workshops"
    if "conference" in title_lower:
        return "Conferences"
    if "exhibition" in title_lower:
        return "Exhibitions"
    if "kids" in title_lower:
        return "Kids"
    return "Performances"


def _event_language(title):
    title_lower = title.lower()
    if "kannada" in title_lower:
        return "Kannada"
    if "hindi" in title_lower:
        return "Hindi"
    if "tamil" in title_lower:
        return "Tamil"
    if "telugu" in title_lower:
        return "Telugu"
    if "malayalam" in title_lower:
        return "Malayalam"
    return "English"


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
