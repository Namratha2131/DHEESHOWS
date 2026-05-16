from django.urls import path

from . import views


app_name = "bookings"

urlpatterns = [
    path("tickets/", views.my_tickets, name="my_tickets"),
    path("tickets/<int:booking_id>/", views.ticket_detail, name="ticket_detail"),
    path("tickets/<int:booking_id>/cancel/", views.cancel_ticket, name="cancel_ticket"),
    path("movie/<slug:movie_slug>/", views.language_format, name="language_format"),
    path("movie/<slug:movie_slug>/theatres/", views.theatre_timings, name="theatre_timings"),
    path("movie/<slug:movie_slug>/show/<slug:show_id>/seats/", views.seat_count, name="seat_count"),
    path("movie/<slug:movie_slug>/show/<slug:show_id>/layout/", views.seat_layout, name="seat_layout"),
    path("cancel/", views.cancel_booking, name="cancel"),
]
