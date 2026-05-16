from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from datetime import datetime, timedelta
from django.conf import settings
from django.db.models import Q

from .models import Movie


FILTER_LANGUAGES = ["English", "Hindi", "Telugu", "Kannada", "Tamil", "Malayalam", "Marathi", "Odia"]
FILTER_GENRES = [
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
FILTER_FORMATS = ["2D", "4DX", "2D SCREEN X", "3D", "IMAX 2D", "DOLBY CINEMA 2D", "ICE", "4DX 3D", "DOLBY CINEMA 3D"]
COMMON_MOVIE_LANGUAGES = ["Kannada", "Telugu", "Tamil", "Malayalam", "Hindi", "English", "Marathi"]
COMMON_MOVIE_FORMATS = [
    "2D",
    "3D",
    "IMAX 2D",
    "IMAX 3D",
    "4DX",
    "4DX 3D",
    "Dolby Atmos",
    "DOLBY CINEMA 2D",
    "DOLBY CINEMA 3D",
    "ICE",
    "2D SCREEN X",
]

POPULAR_MOVIES = [
    {
        "slug": "ek-din",
        "title": "Ek Din",
        "certificate": "UA13+",
        "languages": ["Hindi", "Telugu", "Tamil"],
        "genres": ["Drama", "Romantic"],
        "formats": ["2D"],
        "rating": "8.7/10",
        "votes": "1K+ Votes",
        "duration": "2h 5m",
        "release_date": "1 May, 2026",
        "badge": "Promoted",
        "city": ["Bengaluru", "Mumbai", "Delhi NCR"],
        "theme": "poster-snow",
        "about": "Dinesh Kumar Srivastav, aka Dino, a sincere, socially awkward trivia-loving person, is secretly in love with his co-worker. A tender romantic drama follows the little moments that change everything.",
    },
    {
        "slug": "kara",
        "title": "Kara",
        "certificate": "UA16+",
        "languages": ["Tamil", "Telugu", "Hindi"],
        "genres": ["Action", "Drama", "Historical"],
        "formats": ["2D", "IMAX 2D"],
        "rating": "8.5/10",
        "votes": "11.8K+ Votes",
        "duration": "2h 28m",
        "release_date": "8 May, 2026",
        "badge": "",
        "city": ["Bengaluru", "Chennai", "Hyderabad"],
        "theme": "poster-earth",
        "about": "A sweeping action drama about loyalty, land, and legacy, set against a rugged countryside where every choice carries a cost.",
    },
    {
        "slug": "jetlee",
        "title": "Jetlee",
        "certificate": "UA13+",
        "languages": ["Telugu"],
        "genres": ["Action", "Comedy"],
        "formats": ["2D", "4DX"],
        "rating": "7.5K+",
        "votes": "Likes",
        "duration": "2h 16m",
        "release_date": "15 May, 2026",
        "badge": "",
        "city": ["Hyderabad"],
        "theme": "poster-neon",
        "about": "Two unlikely heroes stumble into a high-stakes chase that blends action, comedy, and a city full of surprises.",
    },
    {
        "slug": "gaayapadda-simham",
        "title": "GaayaPadda Simham",
        "certificate": "UA16+",
        "languages": ["Telugu"],
        "genres": ["Action", "Family"],
        "formats": ["2D", "3D"],
        "rating": "9.4/10",
        "votes": "2.4K+ Votes",
        "duration": "2h 32m",
        "release_date": "22 May, 2026",
        "badge": "",
        "city": ["Bengaluru", "Hyderabad"],
        "theme": "poster-sun",
        "about": "A family action entertainer about courage, pride, and the people who stand together when it matters most.",
    },
    {
        "slug": "oagza-ii",
        "title": "Oagza II",
        "certificate": "UA13+",
        "languages": ["Kannada"],
        "genres": ["Drama", "Family"],
        "formats": ["2D"],
        "rating": "8.1/10",
        "votes": "900+ Votes",
        "duration": "2h 2m",
        "release_date": "29 May, 2026",
        "badge": "",
        "city": ["Bengaluru"],
        "theme": "poster-school",
        "about": "A heartfelt school drama about friendship, growing up, and the teachers who leave lasting marks.",
    },
    {
        "slug": "michael",
        "title": "Michael",
        "certificate": "A",
        "languages": ["Hindi", "English"],
        "genres": ["Musical", "Biography"],
        "formats": ["2D", "DOLBY CINEMA 2D"],
        "rating": "8.9/10",
        "votes": "5K+ Votes",
        "duration": "2h 12m",
        "release_date": "5 Jun, 2026",
        "badge": "",
        "city": ["Mumbai", "Delhi NCR", "Pune"],
        "theme": "poster-stage",
        "about": "A music-led biography tracking an artist's rise through rehearsal rooms, restless nights, and one unforgettable stage.",
    },
    {
        "slug": "kd",
        "title": "KD",
        "certificate": "UA16+",
        "languages": ["Kannada", "Tamil", "Telugu"],
        "genres": ["Period", "Action"],
        "formats": ["2D", "4DX 3D"],
        "rating": "9.0/10",
        "votes": "17K+ Votes",
        "duration": "2h 40m",
        "release_date": "12 Jun, 2026",
        "badge": "",
        "city": ["Bengaluru", "Chennai"],
        "theme": "poster-royal",
        "about": "A period action saga of power, betrayal, and one warrior's fight to reclaim his place.",
    },
    {
        "slug": "dhurandhar",
        "title": "Dhurandhar",
        "certificate": "A",
        "languages": ["Hindi"],
        "genres": ["Thriller", "Crime"],
        "formats": ["2D", "IMAX 2D", "DOLBY CINEMA 3D"],
        "rating": "8.6/10",
        "votes": "8.8K+ Votes",
        "duration": "2h 24m",
        "release_date": "19 Jun, 2026",
        "badge": "",
        "city": ["Mumbai", "Delhi NCR"],
        "theme": "poster-fire",
        "about": "A tense crime thriller about an investigator following a trail through ambition, revenge, and a city on edge.",
    },
]

MOVIE_CAST = [
    {"name": "Aarav Mehta", "role": "Dino", "theme": "person-blue"},
    {"name": "Meera Iyer", "role": "Nisha", "theme": "person-pink"},
    {"name": "Kabir Rao", "role": "Raghav", "theme": "person-green"},
    {"name": "Naina Kapoor", "role": "Anika", "theme": "person-gold"},
]

MOVIE_CREW = [
    {"name": "Sunil Pandey", "role": "Director", "theme": "person-slate"},
    {"name": "Sneha Desai", "role": "Writer", "theme": "person-pink"},
    {"name": "Ram Sampath", "role": "Musician", "theme": "person-blue"},
]

MOVIE_REVIEWS = [
    {"name": "User", "rating": "4/10", "text": "#OneTimeWatch", "likes": "206", "time": "2 Days ago", "tag": "#AwesomeStory"},
    {"name": "Niteesh", "rating": "2/10", "text": "Worst acting by actress", "likes": "197", "time": "1 Day ago", "tag": "#GreatActing"},
    {"name": "Riya", "rating": "7/10", "text": "Simple story, lovely music, and a warm second half.", "likes": "126", "time": "Today", "tag": "#Wellmade"},
    {"name": "Arjun", "rating": "8/10", "text": "Direction keeps the film charming without making it too heavy.", "likes": "91", "time": "Today", "tag": "#SuperDirection"},
]


@login_required
def movie_list(request):
    selected_city = request.GET.get("city", "Bengaluru")
    db_movies = list(Movie.objects.prefetch_related("genres").order_by("-is_popular", "-release_date", "title")[:240])
    movies = [_movie_from_model(movie) for movie in db_movies] or POPULAR_MOVIES
    city_movies = [movie for movie in movies if selected_city in movie.get("city", [])]
    movies = city_movies or movies
    available_languages = _unique_values(movies, "languages")
    languages = [language for language in COMMON_MOVIE_LANGUAGES if language in available_languages]
    if not languages:
        languages = COMMON_MOVIE_LANGUAGES
    genres = _unique_values(movies, "genres") or FILTER_GENRES
    available_formats = _unique_values(movies, "formats")
    formats = _ordered_unique([*COMMON_MOVIE_FORMATS, *available_formats])

    return render(
        request,
        "movies/movie_list.html",
        {
            "movies": movies,
            "selected_city": selected_city,
            "using_popular_fallback": not city_movies,
            "languages": languages,
            "genres": genres,
            "formats": formats,
        },
    )


@login_required
def movie_detail(request, slug):
    db_movie = (
        Movie.objects.prefetch_related("genres", "cast", "crew", "reviews")
        .filter(slug=slug)
        .first()
    )
    if db_movie:
        movie = _movie_from_model(db_movie)
        cast = [_person_from_cast(person) for person in db_movie.cast.all()[:8]]
        crew = [_person_from_crew(person) for person in db_movie.crew.all()[:8]]
        reviews = [_review_from_model(review) for review in db_movie.reviews.all()[:8]]
        related = [_movie_from_model(item) for item in _related_movies_for(db_movie)]
    else:
        movie = next((movie for movie in POPULAR_MOVIES if movie["slug"] == slug), None)
        if movie:
            parsed_release_date = datetime.strptime(movie["release_date"], "%d %b, %Y").date()
            movie = {
                **movie,
                "release_date_value": parsed_release_date,
                "release_cta_date": _release_cta_date(parsed_release_date),
                "poster_url": "",
                "cover_url": "",
                "rating_value": movie["rating"].split("/")[0],
            }
        cast = MOVIE_CAST
        crew = MOVIE_CREW
        reviews = MOVIE_REVIEWS
        related = POPULAR_MOVIES[:6]
    if movie is None:
        raise Http404("Movie not found")

    release_date = movie["release_date_value"]
    movie = {
        **movie,
        "is_bookable": release_date <= (timezone.localdate() + timedelta(days=getattr(settings, "BOOKING_ALLOWED_DAYS", 3))),
    }

    return render(
        request,
        "movies/movie_detail.html",
        {
            "movie": movie,
            "cast": cast,
            "crew": crew,
            "reviews": reviews or MOVIE_REVIEWS,
            "related_movies": related,
        },
    )


def _movie_from_model(movie):
    genres = [genre.name for genre in movie.genres.all()]
    release_date = movie.release_date
    return {
        "slug": movie.slug,
        "title": movie.title,
        "certificate": "UA13+",
        "languages": movie.languages or ["Hindi"],
        "genres": genres or ["Drama"],
        "formats": movie.formats or ["2D"],
        "rating": f"{movie.rating}/10",
        "rating_value": str(movie.rating),
        "rating_number": float(movie.rating),
        "votes": f"{_compact_number(movie.votes)} Votes",
        "duration": _duration(movie.duration),
        "release_date": f"{release_date.day} {release_date:%b, %Y}",
        "release_date_value": release_date,
        "release_year": release_date.year,
        "release_cta_date": _release_cta_date(release_date),
        "badge": "Promoted" if movie.is_popular else "",
        "city": ["Bengaluru", "Mumbai", "Delhi NCR", "Chennai", "Hyderabad", "Kolkata", "Pune", "Ahmedabad"],
        "theme": "poster-fire",
        "about": movie.description,
        "poster_url": movie.poster.url if movie.poster else "",
        "cover_url": movie.cover_image.url if movie.cover_image else "",
    }


def _person_from_cast(person):
    return {
        "name": person.name,
        "role": person.role_name or "Actor",
        "theme": "person-slate",
        "photo_url": person.photo.url if person.photo else "",
    }


def _person_from_crew(person):
    return {
        "name": person.name,
        "role": person.role or person.department,
        "theme": "person-slate",
        "photo_url": person.photo.url if person.photo else "",
    }


def _review_from_model(review):
    return {
        "name": review.name,
        "rating": f"{review.rating}/5",
        "text": review.comment,
        "likes": "236",
        "time": "3 Days ago",
        "tag": "#DheeShows",
    }


def _duration(minutes):
    hours, mins = divmod(minutes or 120, 60)
    return f"{hours}h {mins}m"


def _release_cta_date(release_date):
    day = release_date.day
    if 10 <= day % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suffix} of {release_date:%B}"


def _unique_values(movies, key):
    values = []
    seen = set()
    for movie in movies:
        for value in movie.get(key, []):
            if value and value not in seen:
                seen.add(value)
                values.append(value)
    return values


def _ordered_unique(values):
    ordered = []
    seen = set()
    for value in values:
        if value and value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


def _related_movies_for(movie):
    genre_ids = list(movie.genres.values_list("id", flat=True))
    cast_ids = list(movie.cast.values_list("id", flat=True))
    base_qs = Movie.objects.prefetch_related("genres").exclude(pk=movie.pk)
    related_qs = base_qs.filter(
        Q(genres__id__in=genre_ids)
        | Q(cast__id__in=cast_ids)
        | Q(release_date__year=movie.release_date.year)
    ).distinct().order_by("-rating", "-votes", "title")

    related = list(related_qs[:8])
    if len(related) < 8:
        existing_ids = [item.pk for item in related]
        filler = (
            base_qs.exclude(pk__in=existing_ids)
            .order_by("-is_popular", "-rating", "-votes")[: 8 - len(related)]
        )
        related.extend(filler)
    return related


def _compact_number(value):
    if value >= 100000:
        return f"{value / 100000:.1f}L+"
    if value >= 1000:
        return f"{value / 1000:.1f}K+"
    return str(value)
