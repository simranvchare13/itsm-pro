import os
from app import create_app, db

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        # Ensure database tables exist
        db.create_all()
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting ITSM-Pro on http://127.0.0.1:{port}")
    app.run(host='127.0.0.1', port=port, debug=True)
