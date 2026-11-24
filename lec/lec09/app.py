import os
from datetime import date
from functools import wraps

from flask import Flask, jsonify, request
from blueprints.user_data import get_user
from blueprints.v1 import bp as v1_bp
from blueprints.v2 import bp as v2_bp

app = Flask(__name__)
sunset_date = os.getenv('V1_SUNSET_DATE', '2026-12-31')
app.config['V1_SUNSET_DATE'] = date.fromisoformat(sunset_date) if sunset_date else None
app.register_blueprint(v1_bp, url_prefix='/api/v1')
app.register_blueprint(v2_bp, url_prefix='/api/v2')

LATEST = '2'
SUPPORTED = frozenset({'1', '2'})


def api_version(supported=SUPPORTED, default=LATEST):
    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            version = request.headers.get('X-API-Version', default)
            if version in supported:
                response = jsonify(view(version, *args, **kwargs))
                response.headers['X-API-Version-Served'] = version
            else:
                response = jsonify(error='unsupported version')
                response.status_code = 400
            response.vary.add('X-API-Version')
            return response

        return wrapper
    return decorate


@app.get('/users/<int:user_id>')
@api_version()
def get_versioned_user(version, user_id):
    user = get_user(user_id)
    if user is None:
        return {'error': 'not found'}
    if version == '1':
        return {'id': user_id, 'full_name': f"{user['first_name']} {user['last_name']}"}
    return user


if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True)
