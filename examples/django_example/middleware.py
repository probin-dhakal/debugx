"""Django integration: a middleware that captures a debug report whenever a
view raises an unhandled exception.

Add to your Django project's settings.py:

    MIDDLEWARE = [
        ...,
        "myproject.middleware.DebugXMiddleware",
    ]

This only fires `process_exception`, which Django calls for unhandled
exceptions raised inside a view -- it never runs for normal requests, so
there is no per-request overhead.
"""

from __future__ import annotations

from django.http import HttpRequest

from debugx import capture


class DebugXMiddleware:
    def __init__(self, get_response) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest):
        return self.get_response(request)

    def process_exception(self, request: HttpRequest, exception: Exception) -> None:
        capture(
            exception=exception,
            output=["json", "html"],
            output_directory="./crash_reports",
            extra={"path": request.path, "method": request.method},
        )
        return None  # let Django's normal exception handling continue
