from django.db import models


class Genre(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Cast(models.Model):
    name = models.CharField(max_length=120)
    role_name = models.CharField(max_length=120, blank=True)
    photo = models.ImageField(upload_to="movies/cast/", blank=True, null=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "cast"

    def __str__(self):
        return self.name


class Crew(models.Model):
    name = models.CharField(max_length=120)
    department = models.CharField(max_length=80)
    role = models.CharField(max_length=120, blank=True)
    photo = models.ImageField(upload_to="movies/crew/", blank=True, null=True)

    class Meta:
        ordering = ["department", "name"]

    def __str__(self):
        return f"{self.name} - {self.department}"


class Movie(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField()
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    release_date = models.DateField()
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    votes = models.PositiveIntegerField(default=0)
    poster = models.ImageField(upload_to="movies/posters/", blank=True, null=True)
    cover_image = models.ImageField(upload_to="movies/covers/", blank=True, null=True)
    languages = models.JSONField(default=list, blank=True)
    formats = models.JSONField(default=list, blank=True)
    genres = models.ManyToManyField(Genre, related_name="movies", blank=True)
    cast = models.ManyToManyField(Cast, related_name="movies", blank=True)
    crew = models.ManyToManyField(Crew, related_name="movies", blank=True)
    is_popular = models.BooleanField(default=False)
    is_premiere = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-release_date", "title"]

    def __str__(self):
        return self.title


class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="reviews")
    name = models.CharField(max_length=120)
    rating = models.DecimalField(max_digits=3, decimal_places=1)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.movie.title} review by {self.name}"
