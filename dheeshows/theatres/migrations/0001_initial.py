# Generated manually for the DheeShows theatres app scaffold.

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("movies", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Theatre",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=180)),
                ("location", models.CharField(max_length=220)),
            ],
            options={
                "ordering": ["name"],
                "constraints": [models.UniqueConstraint(fields=("name", "location"), name="unique_theatre_name_location")],
            },
        ),
        migrations.CreateModel(
            name="Screen",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("theatre", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="screens", to="theatres.theatre")),
            ],
            options={
                "ordering": ["theatre__name", "name"],
                "constraints": [models.UniqueConstraint(fields=("theatre", "name"), name="unique_screen_per_theatre")],
            },
        ),
        migrations.CreateModel(
            name="Show",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("show_time", models.DateTimeField()),
                ("language", models.CharField(max_length=80)),
                ("format", models.CharField(max_length=80)),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="shows", to="movies.movie")),
                ("screen", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="shows", to="theatres.screen")),
            ],
            options={
                "ordering": ["show_time"],
                "indexes": [
                    models.Index(fields=["show_time"], name="theatres_sh_show_t_3ef9e0_idx"),
                    models.Index(fields=["language", "format"], name="theatres_sh_languag_4d0608_idx"),
                ],
                "constraints": [models.UniqueConstraint(fields=("screen", "show_time"), name="unique_show_time_per_screen")],
            },
        ),
    ]
