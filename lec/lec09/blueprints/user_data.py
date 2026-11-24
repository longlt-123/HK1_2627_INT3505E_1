from threading import Lock


_users_lock = Lock()
USERS = {
    1: {
        "id": 1,
        "first_name": "An",
        "last_name": "Nguyen",
        "email": "an.nguyen@example.com",
    },
    2: {
        "id": 2,
        "first_name": "Binh",
        "last_name": "Tran",
        "email": "binh.tran@example.com",
    },
}


def get_user(uid):
    """Return a user dict by id, or None if not found."""
    return USERS.get(uid)


def add_user(user):
    """Assign an ID and store the user in this process."""
    with _users_lock:
        new_id = max(USERS, default=0) + 1
        user['id'] = new_id
        USERS[new_id] = user
    return user
