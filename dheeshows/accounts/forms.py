from datetime import date

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from .models import Profile


User = get_user_model()


class EmailLoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "auth-input",
                "placeholder": "Enter your email",
                "autocomplete": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "auth-input",
                "placeholder": "Enter your password",
                "autocomplete": "new-password",
            }
        )
    )


class SignUpForm(forms.Form):
    CITY_CHOICES = [("", "Select your city")] + Profile.CITY_CHOICES

    name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "auth-input",
                "id": "fullName",
                "placeholder": "Enter your name",
                "autocomplete": "off",
                "autocapitalize": "words",
                "spellcheck": "false",
            }
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "auth-input",
                "id": "email",
                "placeholder": "Enter your email",
                "autocomplete": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "auth-input",
                "id": "password",
                "placeholder": "Create a password",
                "autocomplete": "new-password",
            }
        )
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "auth-input",
                "id": "confirmPassword",
                "placeholder": "Confirm your password",
                "autocomplete": "new-password",
            }
        )
    )
    date_of_birth = forms.DateField(
        input_formats=["%d / %m / %Y", "%d/%m/%Y"],
        widget=forms.TextInput(
            attrs={
                "class": "auth-input",
                "id": "dob",
                "placeholder": "DD / MM / YYYY",
                "maxlength": "14",
                "autocomplete": "off",
                "inputmode": "numeric",
            }
        ),
    )
    city = forms.ChoiceField(
        choices=CITY_CHOICES,
        widget=forms.Select(
            attrs={
                "class": "auth-input",
                "id": "city",
                "autocomplete": "off",
            }
        ),
    )
    terms_accepted = forms.BooleanField(
        required=True,
        error_messages={"required": "Please agree to the Terms & Conditions."},
        widget=forms.CheckboxInput(attrs={"id": "terms", "autocomplete": "off"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 3:
            raise forms.ValidationError("Name must be at least 3 characters.")
        return name

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]
        today = date.today()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if age < 13:
            raise forms.ValidationError("Enter a valid DOB. Minimum age is 13.")
        return dob

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", "Passwords do not match.")

        if password:
            validate_password(password)
            if not any(char.isupper() for char in password) or not any(char.isdigit() for char in password):
                self.add_error("password", "Use at least one uppercase letter and one number.")

        return cleaned_data

    def save(self):
        name = self.cleaned_data["name"].strip()
        email = self.cleaned_data["email"]
        password = self.cleaned_data["password"]
        first_name, _, last_name = name.partition(" ")

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        Profile.objects.create(
            user=user,
            date_of_birth=self.cleaned_data["date_of_birth"],
            city=self.cleaned_data["city"],
            terms_accepted=self.cleaned_data["terms_accepted"],
        )
        return user


class AccountForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "account-input",
                "placeholder": "Enter your full name",
                "autocomplete": "off",
                "spellcheck": "false",
            }
        ),
    )
    email = forms.EmailField(
        disabled=True,
        required=False,
        widget=forms.EmailInput(
            attrs={
                "class": "account-input is-readonly",
                "readonly": "readonly",
                "autocomplete": "off",
            }
        ),
    )
    avatar = forms.FileField(
        required=False,
        widget=forms.FileInput(
            attrs={
                "accept": "image/jpeg,image/png,image/gif",
                "class": "account-avatar-input",
            }
        ),
    )
    current_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "account-input",
                "placeholder": "Current password",
                "autocomplete": "new-password",
            }
        ),
    )
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "account-input",
                "placeholder": "New password",
                "autocomplete": "new-password",
            }
        ),
    )
    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "account-input",
                "placeholder": "Confirm new password",
                "autocomplete": "new-password",
            }
        ),
    )
    date_of_birth = forms.DateField(
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "class": "account-input",
                "type": "date",
                "autocomplete": "off",
            }
        ),
    )

    def __init__(self, *args, user=None, profile=None, **kwargs):
        self.user = user
        self.profile = profile
        initial = kwargs.pop("initial", {})
        if user is not None:
            full_name = user.get_full_name().strip() or user.first_name or user.username
            initial.setdefault("full_name", full_name)
            initial.setdefault("email", user.email)
        if profile is not None and profile.date_of_birth:
            initial.setdefault("date_of_birth", profile.date_of_birth)
        super().__init__(*args, initial=initial, **kwargs)

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if not avatar:
            return avatar

        if avatar.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Avatar image must be 2MB or smaller.")

        allowed_types = {"image/jpeg", "image/png", "image/gif"}
        content_type = getattr(avatar, "content_type", "")
        if content_type not in allowed_types:
            raise forms.ValidationError("Upload a JPG, PNG, or GIF image.")

        return avatar

    def clean_full_name(self):
        full_name = self.cleaned_data["full_name"].strip()
        if len(full_name) < 2:
            raise forms.ValidationError("Enter your full name.")
        return full_name

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if not dob:
            return dob
        if dob > date.today():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return dob

    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get("current_password")
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        password_fields = [current_password, new_password, confirm_password]
        if any(password_fields):
            if not all(password_fields):
                raise forms.ValidationError("Fill all password fields to change your password.")
            if self.user is not None and not self.user.check_password(current_password):
                self.add_error("current_password", "Current password is incorrect.")
            if new_password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            if self.user is not None and new_password:
                password_validation.validate_password(new_password, self.user)

        return cleaned_data

    def save(self):
        full_name = self.cleaned_data["full_name"].strip()
        first_name, _, last_name = full_name.partition(" ")

        self.user.first_name = first_name
        self.user.last_name = last_name
        self.user.save(update_fields=["first_name", "last_name"])

        avatar = self.cleaned_data.get("avatar")
        if avatar:
            self.profile.avatar = avatar
        self.profile.date_of_birth = self.cleaned_data.get("date_of_birth")
        self.profile.save()

        new_password = self.cleaned_data.get("new_password")
        if new_password:
            self.user.set_password(new_password)
            self.user.save(update_fields=["password"])
            return True

        return False
