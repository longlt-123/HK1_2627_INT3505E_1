from flask import Blueprint, jsonify, request, url_for
from .user_data import get_user, add_user

bp = Blueprint('v2', __name__)


@bp.route('/users/<int:user_id>', methods=['GET'])
def get_user_endpoint(user_id):
    user = get_user(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({
        'id': user_id,
        'first_name': user['first_name'],
        'last_name': user['last_name'],
        'email': user['email']
    })

@bp.route('/users', methods=['POST'])
def create_user_endpoint():
    if not request.is_json:
        return jsonify({'error': 'Expected application/json'}), 415

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Expected a JSON object'}), 400

    fields = {}
    for key in ('first_name', 'last_name', 'email'):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            return jsonify({'error': f'{key} must be a non-empty string'}), 400
        fields[key] = value.strip()

    user = add_user(fields)
    location = url_for('.get_user_endpoint', user_id=user['id'])
    return jsonify({"user": user},
                   {'Location': location}), 201
