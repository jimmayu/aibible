"""HTTP opener that refuses redirects so credentials cannot follow them."""

from __future__ import annotations

from urllib.request import HTTPRedirectHandler, Request, build_opener


class RedirectRefused(RuntimeError):
    """A provider tried to redirect the request."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RedirectRefused(f"provider redirect to another URL was refused ({code})")


_OPENER = build_opener(_NoRedirect)


def urlopen_no_redirect(request: Request, timeout: int):
    return _OPENER.open(request, timeout=timeout)
