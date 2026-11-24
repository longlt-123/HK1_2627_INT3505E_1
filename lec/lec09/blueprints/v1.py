from datetime import datetime, time, timezone

from flask import Blueprint, current_app, jsonify
from sunset import deprecate_at
from .user_data import get_user

bp = Blueprint('v1', __name__)


def v1_deadline():
    sunset_date = current_app.config['V1_SUNSET_DATE']
    if sunset_date is None:
        return None
    return datetime.combine(sunset_date, time(23, 59, 59), tzinfo=timezone.utc)


@bp.route('/users/<int:user_id>', methods=['GET'])
@deprecate_at(v1_deadline, replacement='/api/v2/users')
def get_user_endpoint(user_id):
    user = get_user(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({
        'id': user_id, 
        'name': f"{user['first_name']} {user['last_name']}", 
        'email': user['email']
    })
