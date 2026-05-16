from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from urllib.parse import urlencode
import hashlib

from bookings.views import CITY_THEATRES
from bookings.views import _build_showtime_rows
from bookings.views import _date_options
from bookings.views import _display_date
from bookings.views import _movie_is_bookable
from bookings.views import _selected_date
from bookings.views import _show_from_model
from core.rotation import rotate_items
from events.models import Event
from events.views import EVENTS
from movies.models import Movie
from movies.views import POPULAR_MOVIES
from sports.models import Sport
from sports.views import SPORTS
from theatres.models import Show
from theatres.models import Theatre


TRENDING_SEARCH_LIMIT = 8

DEFAULT_RECENT_SEARCHES = [
    "PVR: Superplex Forum Mall, Kanakapura Road",
    "Bhooth Bangla",
    "PVR: Vega City, Bannerghatta Road",
]

THEATRE_MOVIES = [
    {
        "title": "Michael",
        "certificate": "UA13+",
        "language": "English",
        "format": "ICE",
        "times": ["06:55 PM", "09:45 PM"],
    },
    {
        "title": "Michael",
        "certificate": "UA13+",
        "language": "English",
        "format": "4DX",
        "times": ["07:50 PM"],
    },
    {
        "title": "Patriot",
        "certificate": "UA16+",
        "language": "Malayalam",
        "format": "2D",
        "times": ["06:55 PM", "10:00 PM", "10:30 PM"],
    },
    {
        "title": "Kara",
        "certificate": "UA16+",
        "language": "Tamil",
        "format": "2D",
        "times": ["07:05 PM", "10:30 PM"],
    },
    {
        "title": "The Devil Wears Prada 2",
        "certificate": "A",
        "language": "English",
        "format": "2D",
        "times": ["07:05 PM", "07:30 PM", "10:00 PM"],
    },
    {
        "title": "Ek Din",
        "certificate": "UA13+",
        "language": "Hindi",
        "format": "2D",
        "times": ["07:25 PM", "10:10 PM"],
    },
    {
        "title": "KD",
        "certificate": "A",
        "language": "Kannada",
        "format": "2D",
        "times": ["07:35 PM", "09:30 PM", "10:20 PM"],
    },
    {
        "title": "Bhooth Bangla",
        "certificate": "UA16+",
        "language": "Hindi",
        "format": "2D",
        "times": ["10:00 PM"],
    },
    {
        "title": "Dhurandhar The Revenge",
        "certificate": "A",
        "language": "Hindi",
        "format": "2D",
        "times": ["10:10 PM"],
    },
    {
        "title": "Jetlee",
        "certificate": "UA13+",
        "language": "Telugu",
        "format": "2D",
        "times": ["10:15 PM"],
    },
]


@login_required
def home(request):
    movies = list(Movie.objects.prefetch_related("genres").order_by("id"))
    recommended_source = [movie for movie in movies if movie.is_popular] or movies
    premier_source = [movie for movie in movies if movie.is_premiere] or movies

    recommended_movies = _movie_cards(rotate_items(recommended_source, 10, multiplier=1), "Movie")
    premier_movies = _movie_cards(rotate_items(premier_source, 6, multiplier=2), "Premiere")
    hero_movies = _movie_cards(rotate_items(movies, 4, multiplier=3), "Now on DheeShows")

    return render(
        request,
        "core/home.html",
        {
            "recommended_movies": recommended_movies,
            "premier_movies": premier_movies,
            "recommended_pages": _chunk_cards(recommended_movies, 4),
            "premier_pages": _chunk_cards(premier_movies, 4),
            "recommended_max": max(_page_count(recommended_movies, 4) - 1, 0),
            "premier_max": max(_page_count(premier_movies, 4) - 1, 0),
            "hero_slides": _hero_slides(hero_movies),
        },
    )


def _chunk_cards(cards, size):
    return [cards[index : index + size] for index in range(0, len(cards), size)]


def _page_count(cards, size):
    return (len(cards) + size - 1) // size if cards else 0


def _movie_cards(movies, label):
    styles = ["card-crimson", "card-gold", "card-blue", "card-green", "card-premiere"]
    cards = []
    for index, movie in enumerate(movies):
        genres = list(movie.genres.all()[:2])
        genre_text = ", ".join(genre.name for genre in genres) or "Entertainment"
        language = movie.languages[0] if movie.languages else "Hindi"
        cards.append(
            {
                "title": movie.title,
                "label": label,
                "meta": f"{genre_text} | {language}",
                "url": f"/movies/{movie.slug}/",
                "style": styles[index % len(styles)] if label == "Movie" else "card-premiere",
                "image_url": movie.poster.url if movie.poster else "",
                "cover_url": movie.cover_image.url if movie.cover_image else "",
            }
        )
    return cards


def _hero_slides(movie_cards):
    fallback = [
        {
            "title": "Starlight Saga",
            "text": "Handpicked entertainment drops, weekend premieres, and live action near you.",
            "url": "/movies/",
        }
    ]
    if not movie_cards:
        return fallback
    return [
        {
            "title": card["title"],
            "text": f"{card['meta']} now rotating on DheeShows for this three-day window.",
            "url": card["url"],
            "image_url": card["cover_url"] or card["image_url"],
        }
        for card in movie_cards
    ]


def _search_items():
    items = []
    seen = set()

    def append(item):
        key = (item["type"], item["title"].lower(), item.get("meta", "").lower())
        if key not in seen:
            seen.add(key)
            items.append(item)

    for movie in Movie.objects.prefetch_related("genres").order_by("-is_popular", "-rating", "title")[:400]:
        genres = ", ".join(genre.name for genre in movie.genres.all()[:2])
        append(
            {
                "title": movie.title,
                "type": "Movie",
                "meta": genres or ", ".join(movie.languages[:2]) or "Movie",
                "url": reverse("movies:detail", args=[movie.slug]),
                "icon": "movie",
            }
        )
    if not items:
        for movie in POPULAR_MOVIES:
            append(
                {
                    "title": movie["title"],
                    "type": "Movie",
                    "meta": ", ".join(movie["languages"]),
                    "url": f"/movies/{movie['slug']}/",
                    "icon": "movie",
                }
            )

    for event in Event.objects.order_by("date", "title")[:180]:
        append(
            {
                "title": event.title,
                "type": "Event",
                "meta": event.location,
                "url": reverse("events:detail", args=[event.slug]),
                "icon": "event",
            }
        )
    for event in EVENTS:
        append({"title": event["title"], "type": "Event", "meta": event["location"], "url": f"/events/{event['slug']}/", "icon": "event"})

    for sport in Sport.objects.order_by("date", "title")[:120]:
        append(
            {
                "title": sport.title,
                "type": "Sport",
                "meta": sport.location,
                "url": reverse("sports:detail", args=[sport.slug]),
                "icon": "sport",
            }
        )
    for sport in SPORTS:
        append({"title": sport["title"], "type": "Sport", "meta": sport["location"], "url": f"/sports/{sport['slug']}/", "icon": "sport"})

    for theatre in _theatre_search_items():
        append(
            {
                "title": theatre["theatre"],
                "type": "Theatre",
                "meta": theatre["city"],
                "url": f"{reverse('core:theatre_movies', args=[theatre['id']])}?{urlencode({'city': theatre['city']})}",
                "icon": "theatre",
            }
        )
    return items


@login_required
def search(request):
    query = request.GET.get("q", "").strip()
    recent_searches = request.session.get("recent_searches", DEFAULT_RECENT_SEARCHES)

    if query:
        recent_searches = [query] + [item for item in recent_searches if item.lower() != query.lower()]
        request.session["recent_searches"] = recent_searches[:5]

    return render(
        request,
        "core/search.html",
        {
            "query": query,
            "recent_searches": recent_searches,
            "trending_searches": [item["title"] for item in _trending_items()],
            "search_items": _search_items(),
        },
    )


@login_required
def search_suggest(request):
    query = request.GET.get("q", "").strip()
    should_remember = request.GET.get("commit") == "1"
    recent_searches = request.session.get("recent_searches", DEFAULT_RECENT_SEARCHES)

    if request.GET.get("clear") == "1":
        recent_searches = []
        request.session["recent_searches"] = recent_searches

    if query and should_remember:
        recent_searches = [query] + [item for item in recent_searches if item.lower() != query.lower()]
        recent_searches = recent_searches[:5]
        request.session["recent_searches"] = recent_searches

    items = _search_items()
    results = _filter_search_items(items, query) if query else []
    return JsonResponse(
        {
            "query": query,
            "recent_searches": recent_searches[:5],
            "trending_searches": _trending_items(items),
            "results": results[:80],
        }
    )


@login_required
def clear_recent_searches(request):
    request.session["recent_searches"] = []
    return redirect("core:search")


def _filter_search_items(items, query):
    words = [word.lower() for word in query.split() if word.strip()]
    if not words:
        return items
    matches = []
    for item in items:
        haystack = f"{item['title']} {item.get('meta', '')} {item.get('type', '')}".lower()
        if all(word in haystack for word in words):
            matches.append(item)
    return matches


def _trending_items(_items=None):
    items = _database_trending_source()
    seed = timezone.localdate().isoformat()
    return sorted(
        items,
        key=lambda item: hashlib.sha256(f"{seed}|{item['type']}|{item['title']}|{item['url']}".encode()).hexdigest(),
    )[:TRENDING_SEARCH_LIMIT]


def _database_trending_source():
    items = []
    for movie in Movie.objects.prefetch_related("genres").order_by("title")[:400]:
        genres = ", ".join(genre.name for genre in movie.genres.all()[:2])
        items.append(
            {
                "title": movie.title,
                "type": "Movie",
                "meta": genres or ", ".join(movie.languages[:2]) or "Movie",
                "url": reverse("movies:detail", args=[movie.slug]),
                "icon": "movie",
            }
        )
    for event in Event.objects.order_by("date", "title")[:160]:
        items.append(
            {
                "title": event.title,
                "type": "Event",
                "meta": event.location,
                "url": reverse("events:detail", args=[event.slug]),
                "icon": "event",
            }
        )
    for sport in Sport.objects.order_by("date", "title")[:120]:
        items.append(
            {
                "title": sport.title,
                "type": "Sport",
                "meta": sport.location,
                "url": reverse("sports:detail", args=[sport.slug]),
                "icon": "sport",
            }
        )
    return items


def _theatre_search_items():
    items = []
    seen = set()
    for theatre in Theatre.objects.order_by("location", "name"):
        key = (theatre.location, theatre.name)
        seen.add(key)
        items.append(
            {
                "id": slugify(f"{theatre.location}-{theatre.name}")[:80],
                "theatre": theatre.name,
                "city": theatre.location,
            }
        )
    for city, theatres in CITY_THEATRES.items():
        for brand, place, _distance in theatres:
            name = f"{brand}: {place}"
            if (city, name) not in seen:
                items.append({"id": slugify(f"{city}-{name}")[:80], "theatre": name, "city": city})
    return items


@login_required
def theatre_movies(request, theatre_id):
    theatre = next((item for item in _theatre_search_items() if item["id"] == theatre_id), None)
    if theatre is None:
        theatre = _theatre_search_items()[0]
    selected_city = request.GET.get("city") or theatre["city"]
    selected_date = _selected_date(request.GET.get("date"))
    movie_rows = _theatre_movie_rows(theatre, selected_city, selected_date)

    return render(
        request,
        "core/theatre_movies.html",
        {
            "theatre": theatre,
            "movies": movie_rows,
            "date_options": _date_options(),
            "selected_date": selected_date.isoformat(),
            "selected_date_display": _display_date(selected_date),
            "selected_city": selected_city,
        },
    )


def _theatre_movie_rows(theatre, city, selected_date):
    rows = _theatre_movie_rows_from_db(theatre, city, selected_date)
    if rows:
        return rows
    return _generated_theatre_movie_rows(theatre, city, selected_date)


def _theatre_movie_rows_from_db(theatre, city, selected_date):
    query = (
        Show.objects.select_related("screen__theatre", "movie")
        .prefetch_related("seats", "movie__genres")
        .filter(
            screen__theatre__name=theatre["theatre"],
            screen__theatre__location=city,
            show_time__date=selected_date,
        )
    )
    if selected_date == timezone.localdate():
        query = query.filter(show_time__gt=timezone.now())

    grouped = {}
    for show in query.order_by("movie__title", "language", "format", "show_time"):
        movie_payload = _movie_payload(show.movie)
        movie_payload["release_date_value"] = show.movie.release_date
        if not _movie_is_bookable(movie_payload):
            continue
        key = (show.movie.slug, show.language, show.format)
        show_data = _show_from_model(show)
        row = grouped.setdefault(
            key,
            {
                "movie": show.movie.title,
                "movie_slug": show.movie.slug,
                "certificate": "UA13+",
                "language": show.language,
                "format": show.format,
                "genres": ", ".join(genre.name for genre in show.movie.genres.all()[:2]) or "Movie",
                "times": [],
            },
        )
        time_label = show.show_time.strftime("%I:%M %p")
        row["times"].append(
            {
                "time": time_label,
                "screen": show.screen.name,
                "prices": show_data["prices"],
                "url": _seat_count_url(show.movie.slug, show_data["id"], city, show.language, show.format, selected_date, time_label),
            }
        )
    return list(grouped.values())


def _generated_theatre_movie_rows(theatre, city, selected_date):
    movies = []
    for movie in Movie.objects.prefetch_related("genres").order_by("-is_popular", "-rating", "title")[:100]:
        movie_payload = _movie_payload(movie)
        movie_payload["release_date_value"] = movie.release_date
        if _movie_is_bookable(movie_payload):
            movies.append(movie)
    if not movies:
        return []

    rows = []
    for movie in rotate_items(movies, 24, multiplier=len(theatre["id"])):
        language = (movie.languages or ["Hindi"])[0]
        format_name = (movie.formats or ["2D"])[0]
        movie_payload = _movie_payload(movie)
        theatre_show = next(
            (row for row in _build_showtime_rows(movie_payload, city, language, format_name, selected_date) if row["theatre"] == theatre["theatre"]),
            None,
        )
        if not theatre_show:
            continue
        rows.append(
            {
                "movie": movie.title,
                "movie_slug": movie.slug,
                "certificate": "UA13+",
                "language": language,
                "format": format_name,
                "genres": ", ".join(genre.name for genre in movie.genres.all()[:2]) or "Movie",
                "times": [
                    {
                        "time": time,
                        "screen": theatre_show["screen"],
                        "prices": theatre_show["prices"],
                        "url": _seat_count_url(movie.slug, theatre_show["id"], city, language, format_name, selected_date, time),
                    }
                    for time in theatre_show["times"]
                ],
            }
        )
        if len(rows) >= 12:
            break
    return rows


def _movie_payload(movie):
    return {
        "slug": movie.slug,
        "title": movie.title,
        "certificate": "UA13+",
        "languages": movie.languages or ["Hindi"],
        "genres": [genre.name for genre in movie.genres.all()] or ["Drama"],
        "formats": movie.formats or ["2D"],
        "duration": "2h 10m",
    }


def _seat_count_url(movie_slug, show_id, city, language, format_name, selected_date, time):
    query = urlencode(
        {
            "city": city,
            "language": language,
            "format": format_name,
            "date": selected_date.isoformat(),
            "time": time,
        }
    )
    return f"{reverse('bookings:seat_count', args=[movie_slug, show_id])}?{query}"
