"""Reusable access-control decorators for the records views."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

STAFF_ONLY_MESSAGE = "Accès réservé aux professionnels de la santé."


def patient_required(view_func):
    """Allow patients only; staff members are sent back to their dashboard."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.user.is_staff:
            return redirect('records:dashboard')
        return view_func(request, *args, **kwargs)

    return _wrapped


def staff_required(view_func):
    """Allow staff members (health professionals) only."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden(STAFF_ONLY_MESSAGE)
        return view_func(request, *args, **kwargs)

    return _wrapped
