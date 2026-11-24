import os
from datetime import date

from flask import Flask
from blueprints.v1 import bp as v1_bp
from blueprints.v2 import bp as v2_bp

app = Flask(__name__)
sunset_date = os.getenv('V1_SUNSET_DATE', '2026-12-31')
app.config['V1_SUNSET_DATE'] = date.fromisoformat(sunset_date) if sunset_date else None
app.register_blueprint(v1_bp, url_prefix='/api/v1')
app.register_blueprint(v2_bp, url_prefix='/api/v2')

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True)
