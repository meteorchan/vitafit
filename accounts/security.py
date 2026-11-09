"""Fungsi bantu keamanan untuk autentikasi VitaFit."""
from django.conf import settings
from django.core.cache import cache
from django.utils.http import url_has_allowed_host_and_scheme

MAX_LOGIN_ATTEMPTS = getattr(settings, "LOGIN_MAX_ATTEMPTS", 5)
LOCKOUT_SECONDS = getattr(settings, "LOGIN_LOCKOUT_SECONDS", 15 * 60)


def safe_next_url(request, default="/"):
    """Kembalikan parameter ?next= hanya jika mengarah ke host aplikasi ini sendiri.

    Menolak URL absolut ke domain lain (https://evil.com), URL protocol-relative
    (//evil.com), dan variasi backslash (/\\evil.com).
    """
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return default


def _client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")


def _key(email, request):
    return f"login-fail:{(email or '').strip().lower()}:{_client_ip(request)}"


def is_locked_out(email, request):
    return cache.get(_key(email, request), 0) >= MAX_LOGIN_ATTEMPTS


def register_failure(email, request):
    key = _key(email, request)
    try:
        attempts = cache.incr(key)
    except ValueError:
        cache.set(key, 1, LOCKOUT_SECONDS)
        attempts = 1
    else:
        cache.touch(key, LOCKOUT_SECONDS)
    return attempts


def reset_failures(email, request):
    cache.delete(_key(email, request))
