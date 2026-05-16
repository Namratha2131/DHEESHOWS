import json
import os
import random
import time
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from movies.models import Cast, Crew, Genre, Movie, Review


TMDB_API_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p"
DEFAULT_LANGUAGES = ["hi", "ta", "te", "kn", "ml", "en"]
LANGUAGE_NAMES = {
    "bn": "Bengali",
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "ta": "Tamil",
    "te": "Telugu",
}
REVIEW_LINES = [
    "Strong performances and a polished theatrical experience.",
    "A crowd-friendly watch with memorable moments.",
    "The pacing works well and the visuals stand out.",
    "A solid pick for a weekend show.",
    "The music and staging make it feel big on screen.",
]


class TmdbClient:
    def __init__(self, *, access_token=None, api_key=None, timeout=30):
        self.access_token = access_token
        self.api_key = api_key
        self.timeout = timeout

    def get_json(self, path, params=None):
        params = params or {}
        if self.api_key:
            params["api_key"] = self.api_key
        url = f"{TMDB_API_BASE}{path}"
        if params:
            url = f"{url}?{urlencode(params, doseq=True)}"
        headers = {"Accept": "application/json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return self._request_json(url, headers)

    def download_image(self, image_path, relative_path, size="w500"):
        if not image_path:
            return ""
        url = f"{TMDB_IMAGE_BASE}/{size}{image_path}"
        media_root = Path(settings.MEDIA_ROOT)
        target = media_root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size > 0:
            return relative_path.replace("\\", "/")
        headers = {"User-Agent": "DheeShows local importer"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                target.write_bytes(response.read())
        except (HTTPError, URLError, TimeoutError) as exc:
            raise CommandError(f"Failed to download TMDb image {image_path}: {exc}") from exc
        return relative_path.replace("\\", "/")

    def _request_json(self, url, headers):
        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise CommandError(f"TMDb request failed ({exc.code}): {body}") from exc
        except (URLError, TimeoutError) as exc:
            raise CommandError(f"TMDb request failed: {exc}") from exc


class Command(BaseCommand):
    help = "Import real movie metadata and images from TMDb into the local DheeShows database."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=300, help="Number of movies to import. Default: 300.")
        parser.add_argument("--region", default="IN", help="TMDb region code. Default: IN.")
        parser.add_argument(
            "--languages",
            default=",".join(DEFAULT_LANGUAGES),
            help="Comma-separated original-language codes. Default: hi,ta,te,kn,ml,en.",
        )
        parser.add_argument("--token", default=os.environ.get("TMDB_ACCESS_TOKEN"), help="TMDb v4 access token.")
        parser.add_argument("--api-key", default=os.environ.get("TMDB_API_KEY"), help="TMDb v3 API key.")
        parser.add_argument("--reset-tmdb", action="store_true", help="Delete previously imported TMDb movies before importing.")
        parser.add_argument(
            "--demo-dates",
            action="store_true",
            help="Replace original release dates with dates around today for the booking demo.",
        )
        parser.add_argument("--sleep", type=float, default=0.08, help="Delay between TMDb requests. Default: 0.08 seconds.")

    def handle(self, *args, **options):
        if not options["token"] and not options["api_key"]:
            raise CommandError(
                "Provide a TMDb credential with --token, --api-key, TMDB_ACCESS_TOKEN, or TMDB_API_KEY."
            )

        client = TmdbClient(access_token=options["token"], api_key=options["api_key"])
        languages = [item.strip() for item in options["languages"].split(",") if item.strip()]
        rng = random.Random(20260510)

        if options["reset_tmdb"]:
            self.stdout.write("Removing previously imported TMDb movies...")
            Movie.objects.filter(slug__startswith="tmdb-").delete()

        self.stdout.write(f"Collecting up to {options['limit']} TMDb movies...")
        candidates = self._collect_candidates(client, languages, options["region"], options["limit"], options["sleep"])
        if not candidates:
            raise CommandError("No TMDb movies were found. Check the API key and filters.")

        imported = 0
        for index, tmdb_id in enumerate(candidates[: options["limit"]], start=1):
            detail = client.get_json(
                f"/movie/{tmdb_id}",
                {
                    "append_to_response": "credits",
                    "language": "en-US",
                },
            )
            if not detail.get("poster_path") or not detail.get("backdrop_path"):
                continue
            self._save_movie(client, detail, index, options["demo_dates"], rng)
            imported += 1
            if imported % 25 == 0:
                self.stdout.write(f"Imported {imported} movies...")
            time.sleep(options["sleep"])

        self.stdout.write(self.style.SUCCESS(f"Imported {imported} TMDb movies with local images."))
        self.stdout.write(
            "Add this attribution somewhere in the app before publishing: "
            "This product uses the TMDB API but is not endorsed or certified by TMDB."
        )

    def _collect_candidates(self, client, languages, region, limit, sleep_seconds):
        candidates = []
        seen = set()
        per_language_target = max(1, (limit // max(len(languages), 1)) + 8)

        for language in languages:
            page = 1
            language_count = 0
            while language_count < per_language_target and page <= 25 and len(candidates) < limit * 2:
                data = client.get_json(
                    "/discover/movie",
                    {
                        "include_adult": "false",
                        "include_video": "false",
                        "language": "en-US",
                        "page": page,
                        "region": region,
                        "sort_by": "popularity.desc",
                        "vote_count.gte": 20,
                        "with_original_language": language,
                    },
                )
                results = data.get("results", [])
                if not results:
                    break
                for item in results:
                    tmdb_id = item.get("id")
                    if not tmdb_id or tmdb_id in seen or not item.get("poster_path"):
                        continue
                    seen.add(tmdb_id)
                    candidates.append(tmdb_id)
                    language_count += 1
                    if language_count >= per_language_target or len(candidates) >= limit * 2:
                        break
                page += 1
                time.sleep(sleep_seconds)

        page = 1
        while len(candidates) < limit and page <= 20:
            data = client.get_json(
                "/movie/popular",
                {"language": "en-US", "region": region, "page": page},
            )
            for item in data.get("results", []):
                tmdb_id = item.get("id")
                if tmdb_id and tmdb_id not in seen and item.get("poster_path"):
                    seen.add(tmdb_id)
                    candidates.append(tmdb_id)
                    if len(candidates) >= limit:
                        break
            page += 1
            time.sleep(sleep_seconds)

        return candidates

    @transaction.atomic
    def _save_movie(self, client, detail, index, demo_dates, rng):
        tmdb_id = detail["id"]
        title = detail.get("title") or detail.get("original_title") or f"TMDb Movie {tmdb_id}"
        release_date = self._release_date(detail.get("release_date"), index, demo_dates)
        slug = f"tmdb-{tmdb_id}-{slugify(title)[:140]}"
        poster = client.download_image(
            detail.get("poster_path"),
            f"tmdb/movies/posters/{tmdb_id}.jpg",
            size="w500",
        )
        cover = client.download_image(
            detail.get("backdrop_path"),
            f"tmdb/movies/covers/{tmdb_id}.jpg",
            size="w1280",
        )
        languages = self._languages(detail)
        formats = self._formats(detail, rng)

        movie, _ = Movie.objects.update_or_create(
            slug=slug,
            defaults={
                "title": title,
                "description": detail.get("overview") or f"{title} is now available on DheeShows.",
                "duration": detail.get("runtime") or rng.randint(105, 175),
                "release_date": release_date,
                "rating": Decimal(str(round(float(detail.get("vote_average") or 0), 1))),
                "votes": int(detail.get("vote_count") or 0),
                "poster": poster,
                "cover_image": cover,
                "languages": languages,
                "formats": formats,
                "is_popular": index % 3 != 0,
                "is_premiere": index % 5 == 0,
            },
        )
        movie.genres.set(self._genres(detail))
        movie.cast.set(self._cast(client, detail))
        movie.crew.set(self._crew(client, detail))
        self._reviews(movie, rng)

    def _release_date(self, value, index, demo_dates):
        if demo_dates:
            return date.today() + timedelta(days=(index % 105) - 60)
        if not value:
            return date.today()
        try:
            year, month, day = [int(part) for part in value.split("-")]
            return date(year, month, day)
        except ValueError:
            return date.today()

    def _languages(self, detail):
        spoken = detail.get("spoken_languages") or []
        names = [item.get("english_name") for item in spoken if item.get("english_name")]
        if names:
            return names[:4]
        original = detail.get("original_language")
        return [LANGUAGE_NAMES.get(original, original.upper() if original else "Hindi")]

    def _formats(self, detail, rng):
        formats = ["2D"]
        if (detail.get("budget") or 0) > 50000000 or rng.random() > 0.65:
            formats.append("IMAX 2D")
        if rng.random() > 0.72:
            formats.append("4DX")
        return formats

    def _genres(self, detail):
        genres = []
        for item in detail.get("genres", []):
            name = item.get("name")
            if not name:
                continue
            genre, _ = Genre.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
            genres.append(genre)
        return genres

    def _cast(self, client, detail):
        people = []
        cast_items = (detail.get("credits") or {}).get("cast", [])[:6]
        for item in cast_items:
            name = item.get("name")
            if not name:
                continue
            photo = ""
            if item.get("profile_path"):
                photo = client.download_image(
                    item["profile_path"],
                    f"tmdb/cast/{item['id']}.jpg",
                    size="w185",
                )
            person, _ = Cast.objects.update_or_create(
                name=name,
                defaults={
                    "role_name": item.get("character") or "",
                    "photo": photo,
                },
            )
            people.append(person)
        return people

    def _crew(self, client, detail):
        important_jobs = {"Director", "Writer", "Screenplay", "Original Music Composer", "Director of Photography"}
        crew_items = [
            item for item in (detail.get("credits") or {}).get("crew", []) if item.get("job") in important_jobs
        ][:5]
        people = []
        for item in crew_items:
            name = item.get("name")
            if not name:
                continue
            photo = ""
            if item.get("profile_path"):
                photo = client.download_image(
                    item["profile_path"],
                    f"tmdb/crew/{item['id']}.jpg",
                    size="w185",
                )
            person, _ = Crew.objects.update_or_create(
                name=name,
                department=item.get("department") or item.get("job") or "Crew",
                defaults={
                    "role": item.get("job") or "",
                    "photo": photo,
                },
            )
            people.append(person)
        return people

    def _reviews(self, movie, rng):
        if movie.reviews.exists():
            return
        for _ in range(2):
            Review.objects.create(
                movie=movie,
                name=rng.choice(["Aarav", "Meera", "Rohan", "Diya", "Kabir", "Tara"]),
                rating=Decimal(str(round(rng.uniform(3.2, 5.0), 1))),
                comment=rng.choice(REVIEW_LINES),
            )
