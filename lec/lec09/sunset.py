from datetime import datetime, timezone
from email.utils import format_datetime
from functools import wraps

from flask import current_app, jsonify, make_response, request


def deprecate_at(sunset_date, replacement=None):
    """Retire a view at an aware datetime, or resolve its deadline per request."""
    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            deadline = sunset_date() if callable(sunset_date) else sunset_date
            if deadline is None:
                return view(*args, **kwargs)

            current_app.logger.warning('deprecated_call %s %s', request.path, request.remote_addr)
            sunset = format_datetime(deadline.astimezone(timezone.utc), usegmt=True)
            if datetime.now(timezone.utc) >= deadline:
                response = jsonify(error='gone', sunset=sunset, use_instead=replacement)
                response.status_code = 410
            else:
                response = make_response(view(*args, **kwargs))

            response.headers['Sunset'] = sunset
            response.headers['Deprecation'] = 'true'
            if replacement:
                response.headers.add('Link', f'<{replacement}>; rel="successor-version"')
            return response

        return wrapper
    return decorate
