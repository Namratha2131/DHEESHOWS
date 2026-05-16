from datetime import date

from django.conf import settings
from django.utils import timezone


ROTATION_EPOCH = date(2026, 1, 1)


def current_rotation_index():
    days = (timezone.localdate() - ROTATION_EPOCH).days
    interval = getattr(settings, "DHEESHOWS_UI_ROTATION_DAYS", 3)
    return max(days, 0) // interval


def rotate_items(items, limit, multiplier=1):
    items = list(items)
    if not items:
        return []

    offset = (current_rotation_index() * multiplier) % len(items)
    rotated = items[offset:] + items[:offset]
    return rotated[:limit]
