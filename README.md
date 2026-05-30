#  Park Nest - Vehicle Parking Management System


## 📖 Overview

Park Nest is a comprehensive web application built with Python and Flask that provides a seamless solution for managing and reserving 4-wheeler parking spots. The system caters to two main roles: *Customers, who can find, book, and manage their parking, and **Admins*, who oversee the entire system, manage parking lots, and monitor activity.

---

## ✨ Key Features

### For Customers 🙋‍♂
- *User Authentication:* Secure registration and login system.
- *Find Parking:* Search for available parking lots based on name, address, or pincode.
- *Real-time Booking:* Book an available parking spot in a chosen lot.
- *Active Bookings Dashboard:* View currently active parking sessions, including duration and cost.
- *Booking History:* Access a complete history of all past parking reservations.
- *Personalized Analytics:* View charts and statistics on personal parking habits, including most visited lots and total spending.
- *Password Security:* Passwords are fully hashed and salted, never stored as plain text.

### For Admins 👨‍💼
- *Admin Dashboard:* A central hub with key statistics like total available and occupied spots.
- *Parking Lot Management (CRUD):* Admins can Create, Read, Update, and Delete entire parking lots and their details.
- *User Management:* View a list of all registered customers.
- *Live Occupancy View:* Monitor all currently occupied spots across all lots in real-time.
- *System-wide Analytics:* Generate and view charts on overall spot status and occupancy per lot.
- *Role-Based Access Control (RBAC):* The system securely separates admin and customer functionalities, preventing unauthorized access.

---

## 🛠 Tech Stack

- *Backend:* Python, Flask
- *Database:* SQLAlchemy ORM, SQLite (or your configured database)
- *Frontend:* HTML, CSS, JavaScript
- *Data Visualization:* Matplotlib
- *Environment:* Python Virtual Environment

---

## 🚀 Getting Started

Follow these instructions to set up and run the project on your local machine.

### Prerequisites

- Python 3.x
- pip (Python package installer)

### Installation

    

1.  *Create and activate a virtual environment:*
    * On Windows:
        bash
        python -m venv myenv
        .\myenv\Scripts\activate
        

2.  *Install the required packages:*
    *(You will need to create a requirements.txt file first. See note below.)*
    bash
    pip install -r requirements.txt
    

3.  *Initialize the database:*
    *(If you are using Flask-Migrate, you would run the migrate commands. If not, ensure your main.py creates the database.)*
    python
    # Example from a main.py or init script
    from database import db, app
    with app.app_context():
        db.create_all()
    

5.  *Run the application:*
    bash/powershell
    flask run
    
    The application will be available at http://127.0.0.1:5000.

---

## 📋 Usage

1.  Navigate to the application URL in your browser.
2.  *Register* as a new user. Your role will be set to 'customer'.
3.  *Log in* with your new credentials to access the customer dashboard and features.
4.  To access *Admin features*, you will need to manually change a user's role to 'admin' in the database.
    * *Admin Login:* Use the credentials of the user you promoted to 'admin'.

---

## 📁 Project Structure

.
├── myenv/
├── static/
│   └── *.png  (Generated charts are saved here)
├── templates/
│   ├── admin_dashboard.html
│   ├── customer_dashboard.html
│   ├── login.html
│   └── ... (other HTML files)
├── main.py # Flask app initializer
├── routes.py # All route definitions
├── models.py # SQLAlchemy models
├── database.py # DB setup and config
├── config.py # Secret key and DB URI
├── requirements.txt  # Project dependencies
└── README.md         # This file
---
