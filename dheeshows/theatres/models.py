from django.db import models


class Theatre(models.Model):
    name = models.CharField(max_length=180)
    location = models.CharField(max_length=220)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["name", "location"], name="unique_theatre_name_location"),
        ]

    def __str__(self):
        return f"{self.name} - {self.location}"


class Screen(models.Model):
    theatre = models.ForeignKey(Theatre, on_delete=models.CASCADE, related_name="screens")
    name = models.CharField(max_length=120)

    class Meta:
        ordering = ["theatre__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["theatre", "name"], name="unique_screen_per_theatre"),
        ]

    def __str__(self):
        return f"{self.theatre.name} - {self.name}"


class Show(models.Model):
    movie = models.ForeignKey("movies.Movie", on_delete=models.CASCADE, related_name="shows")
    screen = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name="shows")
    show_time = models.DateTimeField()
    language = models.CharField(max_length=80)
    format = models.CharField(max_length=80)

    class Meta:
        ordering = ["show_time"]
        indexes = [
            models.Index(fields=["show_time"]),
            models.Index(fields=["language", "format"]),
        ]
        constraints = [
            models.UniqueConstraint(fields=["screen", "show_time"], name="unique_show_time_per_screen"),
        ]

    def __str__(self):
        return f"{self.movie.title} at {self.screen} on {self.show_time:%Y-%m-%d %H:%M}"
