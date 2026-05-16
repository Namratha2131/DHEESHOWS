from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import AccountForm, EmailLoginForm, SignUpForm
from .models import Profile


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    form = EmailLoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        password = form.cleaned_data["password"]
        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect(request.GET.get("next") or reverse("core:home"))

        messages.error(request, "Invalid email or password.")

    return render(request, "accounts/login.html", {"form": form})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    form = SignUpForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("core:home")

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("accounts:login")

    return redirect("core:home")


@login_required
def manage_account(request):
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"city": "Bengaluru", "terms_accepted": True},
    )
    form = AccountForm(
        request.POST or None,
        request.FILES or None,
        user=request.user,
        profile=profile,
    )

    if request.method == "POST" and form.is_valid():
        password_changed = form.save()
        if password_changed:
            update_session_auth_hash(request, request.user)
        messages.success(request, "Your account details have been updated.")
        return redirect("accounts:manage_account")

    return render(
        request,
        "accounts/manage_account.html",
        {
            "form": form,
            "profile": profile,
        },
    )
