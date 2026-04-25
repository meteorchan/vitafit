from django.shortcuts import redirect


def redirect_back(request, default="/"):
    referer = request.META.get("HTTP_REFERER", default)
    return redirect(referer)
