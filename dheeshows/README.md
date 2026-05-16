# DheeShows

DheeShows is a Django MVT ticket-booking project with modular apps for accounts, movies, events, sports, theatres, bookings, and core pages.

## Fresh Setup With Virtual Environment

Open PowerShell in the project folder:

```powershell
cd C:\Users\shree\OneDrive\Desktop\Projects\dheeshows
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install django pillow
```

Run migrations:

```powershell
python manage.py migrate
```

Seed the development data:

```powershell
python manage.py seed_data
```

Create an admin user:

```powershell
python manage.py createsuperuser
```

Start the server:

```powershell
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## Dummy Data

The project uses an explicit seed command instead of touching the database while the server starts.

After migrations are complete, run:

```powershell
python manage.py seed_data
```

This creates:

- 200+ movies
- 80+ events
- 40+ sports
- theatres
- screens
- shows
- seats
- snacks and drinks
- dummy SVG images under `media/dummy/`

If you want to rebuild all generated dummy records:

```powershell
python manage.py seed_data --reset
```

The homepage rotates recommended movies, premier movies, and hero banners every 3 days in the UI. That rotation is calculated from the current date and does not write to the database on server start.

## TMDb Movie Import

To import real movie details and posters/backdrops from TMDb, set your key in PowerShell:

```powershell
$env:TMDB_ACCESS_TOKEN="your_tmdb_access_token"
```

Then run:

```powershell
python manage.py import_tmdb_movies --limit 300
```

If you receive a v3 API key instead of a v4 access token:

```powershell
$env:TMDB_API_KEY="your_tmdb_api_key"
python manage.py import_tmdb_movies --limit 300
```

Useful options:

```powershell
python manage.py import_tmdb_movies --limit 300 --demo-dates
python manage.py import_tmdb_movies --limit 300 --languages hi,ta,te,kn,ml,en
python manage.py import_tmdb_movies --limit 300 --reset-tmdb
```

Imported images are downloaded locally under:

```text
media/tmdb/
```

After the import completes, the app can display those movies and images from SQLite/media without calling TMDb on every server start.

TMDb attribution required before publishing:

```text
This product uses the TMDB API but is not endorsed or certified by TMDB.
```

## Ticketmaster Events And Sports Import

Set your Ticketmaster API key:

```powershell
$env:TICKETMASTER_API_KEY="your_ticketmaster_api_key"
```

Import events and sports:

```powershell
python manage.py import_ticketmaster_events --kind both --event-limit 100 --sport-limit 50 --demo-dates
```

CMD version:

```cmd
set TICKETMASTER_API_KEY=your_ticketmaster_api_key
python manage.py import_ticketmaster_events --kind both --event-limit 100 --sport-limit 50 --demo-dates
```

Imported images are downloaded locally under:

```text
media/ticketmaster/
```

## Clear Database

This deletes all project data, including users, bookings, movies, events, sports, theatres, seats, cast, crew, and snacks. It keeps the database schema/migrations intact.

```powershell
python manage.py clear_database --yes
```

After clearing, rebuild data with the import/seed commands you need.

## Booking Rule

Movies can be visible in the UI before they are bookable.

Booking is allowed only for shows within the next 3 days. Future movies remain visible, but their booking button is disabled until the booking window opens.

## Useful Commands

Run the development server:

```powershell
python manage.py runserver
```

Create migrations after model changes:

```powershell
python manage.py makemigrations
python manage.py migrate
```

Open Django shell:

```powershell
python manage.py shell
```

Create another superuser:

```powershell
python manage.py createsuperuser
```

## App Structure

```text
accounts   - login, signup, logout
movies     - movie models, listing, detail
events     - event models, listing, detail
sports     - sports models, listing, detail
theatres   - theatres, screens, shows
bookings   - seats, bookings, tickets, snacks
core       - home, search, dummy data
```

## Notes

- Database: SQLite3
- Templates use inheritance from `templates/base.html`
- Alpine.js is loaded in the base template
- Static files live in `static/`
- Uploaded/generated media lives in `media/`
