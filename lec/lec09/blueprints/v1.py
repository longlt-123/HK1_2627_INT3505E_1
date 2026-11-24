from flask import Blueprint, current_app, jsonify
from werkzeug.http import http_date
from .user_data import get_user

bp = Blueprint('v1', __name__)


@bp.after_request
def add_sunset_header(response):
    sunset_date = current_app.config['V1_SUNSET_DATE']
    if sunset_date:
        response.headers['Sunset'] = http_date(sunset_date)
    return response


@bp.route('/users/<int:user_id>', methods=['GET'])
def get_user_endpoint(user_id):
    user = get_user(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({
        'id': user_id, 
        'name': f"{user['first_name']} {user['last_name']}", 
        'email': user['email']
    })
