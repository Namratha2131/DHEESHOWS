import json
import os
import random
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.text import slugify

from events.models import Event
from sports.models import Sport


TICKETMASTER_API_BASE = "https://app.ticketmaster.com/discovery/v2"


class TicketmasterClient:
    def __init__(self, api_key, timeout=30):
        self.api_key = api_key
        self.timeout = timeout

    def get_json(self, path, params=None):
        params = params or {}
        params["apikey"] = self.api_key
        url = f"{TICKETMASTER_API_BASE}{path}?{urlencode(params, doseq=True)}"
        request = Request(url, headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise CommandError(f"Ticketmaster request failed ({exc.code}): {body}") from exc
        except (URLError, TimeoutError) as exc:
            raise CommandError(f"Ticketmaster request failed: {exc}") from exc

    def download_image(self, image_url, relative_path):
        if not image_url:
            return ""
        media_root = Path(settings.MEDIA_ROOT)
        target = media_root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size > 0:
            return relative_path.replace("\\", "/")
        request = Request(image_url, headers={"User-Agent": "DheeShows local importer"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                target.write_bytes(response.read())
        except (HTTPError, URLError, TimeoutError) as exc:
            raise CommandError(f"Failed to download Ticketmaster image: {exc}") from exc
        return relative_path.replace("\\", "/")


class Command(BaseCommand):
    help = "Import real events and sports from Ticketmaster into local DheeShows tables."

    def add_arguments(self, parser):
        parser.add_argument("--api-key", default=os.environ.get("TICKETMASTER_API_KEY"), help="Ticketmaster API key.")
        parser.add_argument("--kind", choices=["events", "sports", "both"], default="both")
        parser.add_argument("--event-limit", type=int, default=100)
        parser.add_argument("--sport-limit", type=int, default=50)
        parser.add_argument("--country-code", default="IN")
        parser.add_argument("--city", default="", help="Optional city filter, for example Bengaluru.")
        parser.add_argument("--demo-dates", action="store_true", help="Move dates around today for the demo.")
        parser.add_argument("--reset-ticketmaster", action="store_true", help="Delete previously imported Ticketmaster records.")
        parser.add_argument(
            "--no-global-fallback",
            action="store_true",
            help="Do not retry without country/city filters when Ticketmaster has no local results.",
        )

    def handle(self, *args, **options):
        if not options["api_key"]:
            raise CommandError("Set TICKETMASTER_API_KEY or pass --api-key.")

        client = TicketmasterClient(options["api_key"])
        rng = random.Random(20260510)

        if options["reset_ticketmaster"]:
            Event.objects.filter(slug__startswith="tm-").delete()
            Sport.objects.filter(slug__startswith="tm-").delete()

        if options["kind"] in ["events", "both"]:
            count = self._import_items(
                client,
                Event,
                ["Music", "Arts & Theatre", "Miscellaneous"],
                options["event_limit"],
                options,
                rng,
            )
            self.stdout.write(self.style.SUCCESS(f"Imported {count} Ticketmaster events."))

        if options["kind"] in ["sports", "both"]:
            count = self._import_items(client, Sport, ["Sports"], options["sport_limit"], options, rng)
            self.stdout.write(self.style.SUCCESS(f"Imported {count} Ticketmaster sports."))

    def _import_items(self, client, model, segment_names, limit, options, rng):
        imported = 0
        seen = set()
        attempts = [
            {"countryCode": options["country_code"], "city": options["city"]},
            {"countryCode": options["country_code"], "city": ""},
        ]
        if not options["no_global_fallback"]:
            attempts.append({"countryCode": "", "city": ""})

        for attempt_index, filters in enumerate(attempts, start=1):
            if imported >= limit:
                break
            if attempt_index > 1 and imported:
                break
            label = ", ".join(f"{key}={value}" for key, value in filters.items() if value) or "global"
            self.stdout.write(f"Searching Ticketmaster {model.__name__.lower()} records with {label}...")
            imported = self._import_attempt(client, model, segment_names, limit, options, rng, filters, seen, imported)
        return imported

    def _import_attempt(self, client, model, segment_names, limit, options, rng, filters, seen, imported):
        for segment_name in segment_names:
            page = 0
            while imported < limit and page < 20:
                params = {
                    "classificationName": segment_name,
                    "page": page,
                    "size": min(50, limit),
                    "sort": "date,asc",
                }
                if filters.get("countryCode"):
                    params["countryCode"] = filters["countryCode"]
                if filters.get("city"):
                    params["city"] = filters["city"]
                data = client.get_json("/events.json", params)
                items = data.get("_embedded", {}).get("events", [])
                if not items:
                    break
                for item in items:
                    item_id = item.get("id")
                    if not item_id or item_id in seen:
                        continue
                    seen.add(item_id)
                    if imported >= limit:
                        break
                    if self._save_item(client, model, item, imported + 1, options["demo_dates"], rng):
                        imported += 1
                page += 1
        return imported

    def _save_item(self, client, model, item, index, demo_dates, rng):
        item_id = item.get("id")
        title = item.get("name")
        if not item_id or not title:
            return False

        venue = self._venue(item)
        event_date = self._date(item, index, demo_dates)
        price = self._price(item, rng)
        image_url = self._best_image(item)
        folder = "events" if model is Event else "sports"
        image = client.download_image(image_url, f"ticketmaster/{folder}/{item_id}.jpg") if image_url else ""

        model.objects.update_or_create(
            slug=f"tm-{item_id}-{slugify(title)[:150]}",
            defaults={
                "title": title,
                "location": venue,
                "date": event_date,
                "price": price,
                "image": image,
            },
        )
        return True

    def _venue(self, item):
        venues = item.get("_embedded", {}).get("venues", [])
        if not venues:
            return "Bengaluru"
        venue = venues[0]
        city = (venue.get("city") or {}).get("name", "")
        state = (venue.get("state") or {}).get("name", "")
        name = venue.get("name", "Venue")
        place = ", ".join(part for part in [city, state] if part)
        return f"{name}: {place}" if place else name

    def _date(self, item, index, demo_dates):
        if demo_dates:
            return timezone.now() + timedelta(days=(index % 45) + 1, hours=index % 8)
        value = (item.get("dates") or {}).get("start", {}).get("dateTime")
        if value:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        local_date = (item.get("dates") or {}).get("start", {}).get("localDate")
        if local_date:
            parsed = datetime.strptime(local_date, "%Y-%m-%d")
            return timezone.make_aware(parsed)
        return timezone.now() + timedelta(days=index + 1)

    def _price(self, item, rng):
        ranges = item.get("priceRanges") or []
        if ranges and ranges[0].get("min"):
            return Decimal(str(round(ranges[0]["min"], 2)))
        return Decimal(rng.choice(["199.00", "299.00", "499.00", "799.00", "999.00"]))

    def _best_image(self, item):
        images = item.get("images") or []
        if not images:
            return ""
        images = sorted(images, key=lambda image: image.get("width", 0) * image.get("height", 0), reverse=True)
        return images[0].get("url", "")
