from flask import render_template, session, url_for, redirect, request, flash
from sqlalchemy import or_, func
from sqlalchemy.orm import joinedload
from database import db
from models import User, Customer, ParkingLot, ParkingSpot, Reservation
from datetime import datetime
from main import app
from collections import Counter, defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import numpy as np 

@app.context_processor
def inject_user_data():

    user_id = session.get('user_id')
    if user_id:
        user = User.query.get(user_id)
        if user:
            user.is_authenticated = True
            return dict(current_user=user)
        else:

            session.clear()
            flash("Your previous session was invalid and has been cleared. Please log in again.", "warning")

    class AnonymousUser:
        is_authenticated = False
        role = 'guest'
    return dict(current_user=AnonymousUser())
def is_admin():
    return session.get("role") == "admin"

def is_user():
    return session.get("role") == "user"


@app.route("/")
def home():
    return render_template("home.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("home"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == "POST":
        identity = request.form.get("identity")
        password = request.form.get("password")
        user = User.query.filter(or_(User.username == identity, User.email == identity)).first()

        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role
            session["username"] = user.username
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(url_for("admin_dashboard" if user.role == "admin" else "customer_dashboard"))
  
        error = "Invalid credentials. Please try again."
        return render_template("login.html", error=error)


    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))
    if request.method == "POST":
        try:
            username = request.form.get("username")
            email = request.form.get("email")
            password = request.form.get("password")
            cpassword = request.form.get("cpassword")
            phone_no = request.form.get("phone_no")
            address = request.form.get("address")
            pincode = request.form.get("pincode")
            if password != cpassword:
                flash("Passwords do not match.", "danger")
                return redirect(url_for("register"))
            if User.query.filter(or_(User.username == username, User.email == email)).first():
                flash("Username or email already exists.", "danger")
                return redirect(url_for("register"))
            new_user = User(username=username, email=email, role="user")
            new_user.set_password(password)
            db.session.add(new_user)
            new_customer_details = Customer(user=new_user, phone_no=phone_no, address=address, pincode=pincode)
            db.session.add(new_customer_details)
            db.session.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            db.session.rollback()
            flash(f"An error occurred during registration: {e}", "danger")
            return redirect(url_for('register'))
    return render_template("register.html")


@app.route("/customer/dashboard")
def customer_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if not is_user():
        session.clear()
        return redirect(url_for('home'))

    user_id = session['user_id']
    
    active_bookings = Reservation.query.filter_by(user_id=user_id, vacated_on=None).order_by(Reservation.parked_on).all()
    
    for booking in active_bookings:
        duration = datetime.now() - booking.parked_on
        hours, remainder = divmod(duration.total_seconds(), 3600)
        minutes, _ = divmod(remainder, 60)
        booking.duration = f"{int(hours)}h {int(minutes)}m"

    parking_lots = ParkingLot.query.order_by(ParkingLot.name).all()
    
    all_completed_bookings = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.vacated_on.isnot(None)
    ).order_by(Reservation.parked_on.desc()).all()

    total_spent = sum(res.total_cost for res in all_completed_bookings if res.total_cost is not None)
    
    booking_history = all_completed_bookings[:5]

    return render_template(
        "customer_dashboard.html",
        active_bookings=active_bookings,
        parking_lots=parking_lots,
        booking_history=booking_history,
        total_spent=total_spent
    )


@app.route('/book/parking/spot/<int:lot_id>', methods=['POST'])
def book_parking_spot(lot_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_user():
        session.clear()
        return redirect(url_for('home'))
    
    user_id = session['user_id']
    vehicle_number = request.form.get('vehicle_number')
    
    if not vehicle_number:
        flash("Vehicle number is required.", "danger")
        return redirect(url_for('find_parking'))
        
    spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='available').first()
    
    if not spot:
        flash("Sorry, no spots are available in this lot right now.", "danger")
        return redirect(url_for('find_parking'))
        
    try:
        new_reservation = Reservation(
            user_id=user_id,
            spot_id=spot.id,
            vehicle_number=vehicle_number.upper(),
            parked_on=datetime.now(),
            booking_cost=spot.parking_lot.price
        )
        spot.status = 'occupied'
        db.session.add(new_reservation)
        db.session.commit()
        flash(f"Successfully booked spot {spot.spot_number} for vehicle your {vehicle_number.upper()}!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"An error occurred while booking: {e}", "danger")

    return redirect(url_for('customer_dashboard'))

@app.route('/release/parking/spot/<int:reservation_id>', methods=['POST'])
def release_parking_spot(reservation_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_user():
        session.clear()
        return redirect(url_for('home'))
        
    reservation = Reservation.query.get_or_404(reservation_id)
    
    if reservation.user_id != session['user_id']:
        flash("You are not authorized to perform this action.", "danger")
        return redirect(url_for('customer_dashboard'))
        
    try:
        reservation.vacated_on = datetime.now()
        duration_min = int((reservation.vacated_on - reservation.parked_on).total_seconds() / 60)
        hours_parked = (duration_min + 59) // 60
        cost = hours_parked * reservation.booking_cost
        
        reservation.duration_min = duration_min
        reservation.total_cost = round(cost, 2)
        
        reservation.parking_spot.status = 'available'
        
        db.session.commit()
        flash(f"Successfully released your spot. Your total billing amount is: ₹{reservation.total_cost:.2f}", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"An error occurred while releasing the spot: {e}", "danger")

    return redirect(url_for('customer_dashboard'))


@app.route("/admin/dashboard", methods=['GET', 'POST'])
def admin_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if not is_admin():
        session.clear()
        flash("Unauthorized access. You have been logged out.", "danger")
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        try:
            new_lot = ParkingLot(
                name=request.form.get('name'),
                address=request.form.get('address'),
                pincode=request.form.get('pincode'),
                price=float(request.form.get('price')),
                total_spots=int(request.form.get('total_spots'))
            )
            db.session.add(new_lot)
            db.session.flush()
            for i in range(1, new_lot.total_spots + 1):
                spot_number = f"P-{i:03d}"
                new_spot = ParkingSpot(lot_id=new_lot.id, spot_number=spot_number, status='available')
                db.session.add(new_spot)
            db.session.commit()
            flash(f'Parking lot "{new_lot.name}" created successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating parking lot: {e}', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    all_lots = ParkingLot.query.order_by(ParkingLot.name).all()
    
    users = User.query.filter_by(role='user').order_by(User.username).all()
    
    stats = {
        'available_spots': ParkingSpot.query.filter_by(status='available').count(),
        'occupied_spots': ParkingSpot.query.filter_by(status='occupied').count()
    }
    
    return render_template("admin_dashboard.html", all_lots=all_lots, users=users, stats=stats)

@app.route('/admin/lot/edit/<int:lot_id>', methods=['POST'])
def parking_lot_edit(lot_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_admin():
        session.clear()
        return redirect(url_for('home'))
    
    parking_lot = ParkingLot.query.get_or_404(lot_id)
    try:
        parking_lot.name = request.form.get('name')
        parking_lot.address = request.form.get('address')
        parking_lot.pincode = request.form.get('pincode')
        parking_lot.price = float(request.form.get('price'))
        db.session.commit()
        flash(f'Successfully updated "{parking_lot.name}".', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating lot: {e}', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/lot/delete/<int:lot_id>', methods=['POST'])
def parking_lot_delete(lot_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_admin():
        session.clear()
        return redirect(url_for('home'))
        
    lot_to_delete = ParkingLot.query.get_or_404(lot_id)
    

    spot_ids = [spot.id for spot in lot_to_delete.parking_spots]
    
    active_reservations_count = 0
    if spot_ids:
        active_reservations_count = Reservation.query.filter(
            Reservation.spot_id.in_(spot_ids),
            Reservation.vacated_on.is_(None)
        ).count()

    if active_reservations_count > 0:
        flash(f'Cannot delete "{lot_to_delete.name}". It has currently parked vehicles.', 'danger')
        return redirect(url_for('admin_dashboard'))

    try:
        if spot_ids:
            Reservation.query.filter(Reservation.spot_id.in_(spot_ids)).delete()

        db.session.delete(lot_to_delete)
        db.session.commit()
        flash(f'Successfully deleted parking lot "{lot_to_delete.name}".', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred while deleting the lot: {e}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/users')
def view_users():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_admin():
        session.clear()
        return redirect(url_for('home'))
    
    users = User.query.filter(User.role != 'admin').order_by(User.username).all()
    return render_template('registered_users.html', users=users)

@app.route('/admin/occupied-spots')
def view_occupied_spots():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_admin():
        session.clear()
        return redirect(url_for('home'))
        
    active_reservations = Reservation.query.filter(
        Reservation.vacated_on.is_(None)
    ).order_by(Reservation.parked_on.desc()).all()
    
    for res in active_reservations:
        duration = datetime.now() - res.parked_on
        hours, remainder = divmod(duration.total_seconds(), 3600)
        minutes, _ = divmod(remainder, 60)
        res.duration = f"{int(hours)}h {int(minutes)}m"
        
    return render_template('occupied_spots.html', reservation_details=active_reservations)


@app.route('/booking/history')
def customer_booking_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_user():
        session.clear()
        return redirect(url_for('home'))

    user_id = session['user_id']
    
    all_completed_bookings = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.vacated_on.isnot(None)
    ).order_by(Reservation.parked_on.desc()).all()

    return render_template(
        'booking_history.html', 
        booking_history=all_completed_bookings
    )


@app.route("/find-parking")
def find_parking():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_user():
        session.clear()
        return redirect(url_for('home'))
    
    parking_lots = ParkingLot.query.order_by(ParkingLot.name).all()
    
    return render_template("find_parking.html", parking_lots=parking_lots)


@app.route('/admin/charts')
def admin_charts():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_admin():
        session.clear()
        return redirect(url_for('home'))

    status_chart_filename = None
    lot_chart_filename = None

    available_spots = ParkingSpot.query.filter_by(status='available').count()
    occupied_spots = ParkingSpot.query.filter_by(status='occupied').count()
    total_spots = available_spots + occupied_spots

    if total_spots > 0:
        plt.figure(figsize=(5, 5))
        plt.pie(
            [available_spots, occupied_spots],
            labels=['Available Spots', 'Occupied Spots'],
            autopct='%1.1f%%',
            startangle=90,
            colors=["#9EBCFF", "#5EC6C6"]
        )
        plt.title('Overall Spot Status')
        plt.tight_layout()
        status_chart_filename = 'admin_status_doughnut.png'
        plt.savefig(os.path.join('static', status_chart_filename))
        plt.close()

    lots = ParkingLot.query.all()

    if lots:
        lot_names = []
        occupied_counts = []
        available_counts = []

        for lot in lots:
            lot_names.append(lot.name)
            occupied = len([spot for spot in lot.parking_spots if spot.status == 'occupied'])
            available = lot.total_spots - occupied
            occupied_counts.append(occupied)
            available_counts.append(available)

        y = np.arange(len(lot_names))
        plt.figure(figsize=(10, 6))
        plt.barh(y, occupied_counts, color="#7A9E9F", label='Occupied Spots')
        plt.barh(y, available_counts, left=occupied_counts, color="#A9E5BB", label='Available Spots')
        plt.yticks(y, lot_names)
        plt.xlabel("Number of Spots")
        plt.title("Occupancy per Parking Lot")
        plt.legend()
        plt.tight_layout()
        lot_chart_filename = 'admin_lot_occupancy_bar.png'
        plt.savefig(os.path.join('static', lot_chart_filename))
        plt.close()

    return render_template(
        'admin_charts.html',
        status_chart_filename=status_chart_filename,
        lot_chart_filename=lot_chart_filename
    )

@app.route('/customer/charts')
def customer_charts():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if not is_user():
        session.clear()
        return redirect(url_for('home'))

    user_id = session['user_id']
    username = session['username']

    reservation_details = Reservation.query.filter_by(user_id=user_id).all()

    total_bookings = len(reservation_details)

    durations = [r.duration_min for r in reservation_details if r.duration_min]
    avg_duration = sum(durations) / len(durations) if durations else 0
    avg_hours = int(avg_duration) // 60
    avg_min = int(avg_duration) % 60
    avg_duration_str = f"{avg_hours}h {avg_min}m" if durations else "N/A"

    total_spent = sum(r.total_cost for r in reservation_details if r.total_cost)

    lot_counter = Counter()
    lot_name_map = {}
    for r in reservation_details:
        if r.parking_spot and r.parking_spot.parking_lot:
            lot = r.parking_spot.parking_lot
            lot_counter[lot.id] += 1
            lot_name_map[lot.id] = lot.name

    lot_labels = [lot_name_map[k] for k in lot_counter]
    lot_counts = [lot_counter[k] for k in lot_counter]

    plt.figure(figsize=(6, 6))
    plt.pie(lot_counts, labels=lot_labels, autopct='%1.1f%%', startangle=140)
    plt.title('Most Visited Lots')
    plt.tight_layout()
    lot_chart_filename = f"{username}_lots_doughnut.png"
    plt.savefig(os.path.join("static", lot_chart_filename))
    plt.close()

    lot_spending = defaultdict(float)
    for r in reservation_details:
        if r.total_cost and r.parking_spot and r.parking_spot.parking_lot:
            lot = r.parking_spot.parking_lot
            lot_spending[lot.name] += r.total_cost

    spending_labels = list(lot_spending.keys())
    spending_data = list(lot_spending.values())

    plt.figure(figsize=(8, 6))
    y_pos = np.arange(len(spending_labels))
    plt.barh(y_pos, spending_data, color='skyblue')
    plt.yticks(y_pos, spending_labels)
    plt.xlabel('₹ Amount')
    plt.title('Spending per Lot')
    plt.tight_layout()
    spending_chart_filename = f"{username}_spending_bar.png"
    plt.savefig(os.path.join("static", spending_chart_filename))
    plt.close()

    return render_template("customer_charts.html",
                           total_bookings=total_bookings,
                           avg_duration_str=avg_duration_str,
                           total_spent=total_spent,
                           lot_chart_filename=lot_chart_filename,
                           spending_chart_filename=spending_chart_filename)


@app.route('/search')
def customer_search():
    query = request.args.get('query', '')
    
    if not query:
        return redirect(url_for('find_parking'))

    search_all = f"%{query}%"
    results = ParkingLot.query.filter(
        or_(
            ParkingLot.name.ilike(search_all),
            ParkingLot.address.ilike(search_all),
            ParkingLot.pincode.ilike(search_all)
        )
    ).order_by(ParkingLot.name).all()

    return render_template(
        'search_results.html', 
        query=query, 
        results=results,
        results_count=len(results)
    )

