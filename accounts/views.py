import logging
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegistrationForm, ProfileForm
from .security import safe_next_url, is_locked_out, register_failure, reset_failures, LOCKOUT_SECONDS

logger = logging.getLogger(__name__)


def signin(request):
    if request.user.is_authenticated:
        return redirect("/")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]
            remember_me = form.cleaned_data["remember_me"]

            # keamanan: batasi percobaan login yang gagal (brute force)
            if is_locked_out(email, request):
                messages.error(
                    request,
                    f"Terlalu banyak percobaan login yang gagal. Silakan coba lagi dalam {LOCKOUT_SECONDS // 60} menit.",
                )
                return render(request, "registration/login.html", {"form": form}, status=429)

            user = authenticate(request, username=email, password=password)
            if user is not None:
                reset_failures(email, request)
                login(request, user)
                if remember_me:
                    request.session.set_expiry(timedelta(days=7))
                else:
                    request.session.set_expiry(0)
                # keamanan: next hanya boleh mengarah ke halaman di aplikasi ini
                return redirect(safe_next_url(request))
            register_failure(email, request)

        messages.error(request, "Email atau password yang Anda masukkan tidak valid.")
    else:
        form = LoginForm()

    return render(request, "registration/login.html", {"form": form})


def signup(request):
    if request.user.is_authenticated:
        return redirect("/")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save(commit=False)
                password = form.cleaned_data["password"]
                # jalankan validasi password Django (panjang, umum, mirip username)
                try:
                    validate_password(password, user)
                except ValidationError as e:
                    form.add_error("password", e)
                    return render(request, "registration/signup.html", {"form": form})
                user.set_password(password)
                user.save()
                login(request, user, backend="accounts.backends.EmailBackend")
                request.session.set_expiry(timedelta(days=1))
                messages.success(request, f"Selamat datang, {user.get_first_name}! Akun Anda berhasil dibuat.")
                return redirect(safe_next_url(request))
            except Exception as e:
                logger.error(f"Error saving user: {e}")
                messages.error(request, "Terjadi kesalahan saat membuat akun. Silakan coba lagi.")
        else:
            messages.error(request, "Mohon perbaiki kesalahan di bawah ini.")
    else:
        form = RegistrationForm()

    return render(request, "registration/signup.html", {"form": form})


@login_required
@require_POST
def signout(request):
    """Sign out harus POST untuk mencegah CSRF logout attack."""
    logout(request)
    messages.success(request, "Anda telah berhasil keluar.")
    return redirect("/")


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil berhasil diperbarui.")
            return redirect("profile")
        messages.error(request, "Mohon perbaiki kesalahan di bawah ini.")
    else:
        form = ProfileForm(instance=request.user)

    return render(request, "registration/profile.html", {"form": form})
