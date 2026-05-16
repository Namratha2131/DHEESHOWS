# Generated manually for the DheeShows movies app scaffold.

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Cast",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("role_name", models.CharField(blank=True, max_length=120)),
                ("photo", models.ImageField(blank=True, null=True, upload_to="movies/cast/")),
            ],
            options={
                "verbose_name_plural": "cast",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Crew",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("department", models.CharField(max_length=80)),
                ("role", models.CharField(blank=True, max_length=120)),
                ("photo", models.ImageField(blank=True, null=True, upload_to="movies/crew/")),
            ],
            options={
                "ordering": ["department", "name"],
            },
        ),
        migrations.CreateModel(
            name="Genre",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80, unique=True)),
                ("slug", models.SlugField(max_length=90, unique=True)),
            ],
            options={
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Movie",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=180)),
                ("slug", models.SlugField(max_length=200, unique=True)),
                ("description", models.TextField()),
                ("duration", models.PositiveIntegerField(help_text="Duration in minutes")),
                ("release_date", models.DateField()),
                ("rating", models.DecimalField(decimal_places=1, default=0, max_digits=3)),
                ("votes", models.PositiveIntegerField(default=0)),
                ("poster", models.ImageField(blank=True, null=True, upload_to="movies/posters/")),
                ("cover_image", models.ImageField(blank=True, null=True, upload_to="movies/covers/")),
                ("languages", models.JSONField(blank=True, default=list)),
                ("formats", models.JSONField(blank=True, default=list)),
                ("is_popular", models.BooleanField(default=False)),
                ("is_premiere", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("cast", models.ManyToManyField(blank=True, related_name="movies", to="movies.cast")),
                ("crew", models.ManyToManyField(blank=True, related_name="movies", to="movies.crew")),
                ("genres", models.ManyToManyField(blank=True, related_name="movies", to="movies.genre")),
            ],
            options={
                "ordering": ["-release_date", "title"],
            },
        ),
        migrations.CreateModel(
            name="Review",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("rating", models.DecimalField(decimal_places=1, max_digits=3)),
                ("comment", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reviews", to="movies.movie")),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]
