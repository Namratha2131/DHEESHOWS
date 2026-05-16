from django.urls import path

from . import views


app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("account/", views.manage_account, name="manage_account"),
    path("logout/", views.logout_view, name="logout"),
]
