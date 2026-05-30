from flask import Flask
from database import db
from config import Config
from models import User
from werkzeug.security import generate_password_hash

def create_app():
    app = Flask(__name__, template_folder="templates")
    app.config.from_object(Config)
    
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")
        
        create_admin()
    
    return app

def create_admin():
    email = "admin@gmail.com"
    username = "admin"
    password = "1111"
    role = "admin"
    
    if not User.query.filter_by(email=email).first():
        hashed_password = generate_password_hash(password)
        admin = User(
            username=username,
            email=email,
            password=hashed_password,
            role=role
        )
        db.session.add(admin)
        db.session.commit()
        print(f"Admin user '{username}' created successfully!")
    else:
        print("Admin user already exists.")

app = create_app()

try:
    from routes import *
    print("Routes imported successfully!")
except ImportError as e:
    print(f"Warning: Could not import routes - {e}")

if __name__ == "__main__":
    app.run(debug=True)


