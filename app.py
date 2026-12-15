from flask import Flask
from flask import Blueprint , render_template, redirect, url_for, flash, request, session
from flask_sqlalchemy import SQLAlchemy  # Add this import
from flask_mysql_connector import MySQL
import mysql.connector
from mysql.connector import Error  # Import the Error class for handling exceptions
from datetime import datetime
import qrcode
from io import BytesIO
from flask import send_file
import base64
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = '@Bunny455'

# Add logs to the rest of the routes in the same way
# Configure MySQL
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host='127.0.0.1',
            user='root',
            port=3306,
            password='@Bunny455',
            database='gymmanagementsystem'
        )
        if connection.is_connected():
            print("Connection to MySQL DB successful")
            return connection
    except Error as e:
        print(f"Error: {e}")
        return None
    
conn = get_db_connection()

if conn is None:
    print("Not Connected to MySQL DB")

def get_member_id_from_username(username):
    connection = get_db_connection()  # Make sure to get a DB connection
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT Member_id FROM member WHERE username = %s", (username,))
    member = cursor.fetchone()  # Fetch the member details
    cursor.close()
    connection.close()

    if member:
        return member['Member_id']
    return None

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        
        if conn is None:
            print("Not Connected to MySQL DB")
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM admin WHERE username = %s AND password = %s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        conn.close()  # Always close the connection

        if user:
            session['username'] = username
            return redirect(url_for('admin_dashboard'))  # Redirect to admin dashboard
        else:
            flash('Invalid credentials. Please try again.', 'danger')  # Flash message for invalid login
            return redirect(url_for('admin_login'))  # Redirect back to login page

    return render_template('admin_login.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'username' in session:
        return render_template('admin_dashboard.html')
    return redirect(url_for('login'))

# Route to add new members
@app.route('/add_member', methods=['GET', 'POST'])
def add_member():
    if 'username' in session:

        cursor = conn.cursor()

        if request.method == 'POST':
            # Retrieve the maximum member ID
            
            cursor.execute("SELECT MAX(Member_id) FROM member")
            max_id = cursor.fetchone()[0]
            new_member_id = max_id + 1 if max_id is not None else 1  # Start from 1 if there are no member
            
            username = request.form['username']
            password = request.form['password']
            name = request.form['name']
            phone_number = request.form['phone_number']
            date_of_birth = request.form['date_of_birth']
            gender = request.form['gender']
            
            # Construct the address from individual fields
            address_line1 = request.form['address_line1']
            address_line2 = request.form['address_line2']
            street = request.form['street']
            city = request.form['city']
            state = request.form['state']
            pincode = request.form['pincode']
            Plan_chosen = request.form['Plan_chosen']
            address = f"{address_line1}, {address_line2}, {street}, {city}, {state}, {pincode}"

            
            date_of_joining = datetime.now().date()  # Get current date
            
            cursor.execute(
                "INSERT INTO member (Member_id, Username, Password, Name, Phone_number, Date_of_birth, Gender, Address, Date_of_joining, Plan_chosen) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s,%s)",
                (new_member_id, username, password, name, phone_number, date_of_birth, gender, address, date_of_joining, Plan_chosen)
            )
            
            conn.commit()
            cursor.close()
            return redirect(url_for('add_member'))
        
        return render_template('add_member.html')
    
    return redirect(url_for('admin_login'))

# Route to modify existing members
@app.route('/modify_member', methods=['GET', 'POST'])
def modify_member():
    if 'username' in session:
        connection = get_db_connection()  # Create a database connection
        cursor = connection.cursor(dictionary=True)

        if request.method == 'POST':
            # Get the member_id from the form input
            member_id = request.form.get('member_id')
            print("Selected member_id:", member_id)
            
            if member_id:
                # Retrieve current details of the member to be modified
                query = "SELECT * FROM member WHERE Member_id = %s"
                cursor.execute(query, (member_id,))
                current_member = cursor.fetchone()

                # If member is found, update details with form inputs
                if current_member:
                    # Retrieve form data for updates
                    name = request.form.get('name', current_member.get('name', ''))
                    phone_number = request.form.get('phone_number', current_member.get('phone_number', ''))

                    # Construct the address from individual fields
                    address_line1 = request.form.get('address_line1', '')
                    address_line2 = request.form.get('address_line2', '')
                    street = request.form.get('street', '')
                    city = request.form.get('city', '')
                    state = request.form.get('state', '')
                    pincode = request.form.get('pincode', '')
                    address = f"{address_line1}, {address_line2}, {street}, {city}, {state}, {pincode}"

                    # Execute the update query
                    cursor.execute(
                        "UPDATE member SET name = %s, address = %s, phone_number = %s WHERE member_id = %s",
                        (name, address, phone_number, member_id)
                    )

                    connection.commit()
                    flash("Member details updated successfully", "success")
                    return redirect(url_for('modify_member'))
                else:
                    flash("Member not found", "danger")
            else:
                flash("Member ID is required to modify details", "warning")

        # Fetch all members to display in the modify member form
        cursor.execute("SELECT * FROM member")
        members = cursor.fetchall()
        cursor.close()
        connection.close()
        
        return render_template('modify_member.html', members=members)
    
    return redirect(url_for('admin_login'))

# Route to manage supplements
@app.route('/manage_supplements', methods=['GET', 'POST'])
def manage_supplements():
    if 'username' in session:
        conn = get_db_connection()
        
        if conn is None:
            print("Not Connected to MySQL DB")

        cursor = conn.cursor()
        
        if request.method == 'POST':
            supplement_id = request.form['supplement_id']
            name = request.form['supplement_name']
            quantity = request.form['quantity']
            cost = request.form['cost']
            cursor.execute(
                "INSERT INTO supplements (supplement_id, supplement_name, quantity, cost) VALUES (%s, %s,%s, %s) ON DUPLICATE KEY UPDATE quantity=%s, cost = %s",
                           (supplement_id, name, quantity, cost, quantity, cost)
                )
            conn.commit()
            cursor.close()
            return redirect(url_for('manage_supplements'))
        cursor.execute("SELECT * FROM supplements")
        supplements = cursor.fetchall()
        cursor.close()
        
        return render_template('manage_supplements.html', supplements=supplements)
    
    return redirect(url_for('admin_login'))

@app.route('/admin/update_supplement', methods=['POST'])
def update_supplement():
    if 'username' in session:
        supplement_id = request.form['id']
        name = request.form['name']
        cost = request.form['cost']

        conn = get_db_connection()  # Create a database connection
        
        if conn is None:
            print("Not Connected to MySQL DB")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO supplements (id, name, cost) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE name = %s, cost = %s",
                       (supplement_id, name, cost, name, cost))
        conn.commit()
        cursor.close()
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/member_login', methods=['GET', 'POST'])
def member_login():
    if request.method == 'POST':
        username=request.form['username']
        password=request.form['password']

        conn = get_db_connection() # Create a database connection
        
        if conn is None:
            return 'Failed to connect to database',500
        
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM member WHERE username = %s AND password = %s", (username,password))
        user = cursor.fetchone()
        cursor.close
        conn.close()

        if user:
            session['username'] = username
            return redirect(url_for('member_dashboard'))  # Redirect to admin dashboard
        else:
            flash('Invalid credentials. Please try again.', 'danger')  # Flash message for invalid login
            return redirect(url_for('member_login'))  # Redirect back to login page
    return render_template('member_login.html')

@app.route('/member_dashboard')
def member_dashboard():
    if 'username' in session:
        return render_template('member_dashboard.html')
    return redirect(url_for('home'))

app.route('/view_plan', methods=['GET', 'POST'])
def view_plan():
    if 'username' in session:
        conn = get_db_connection()
        if conn is None:
            print("Not Connected to MySQL DB")
            return redirect(url_for('member_dashboard'))

        cursor = conn.cursor(dictionary=True)
        
        # Query to fetch all supplements
        if request.method == 'POST':
            search_query = request.form.get('search_query', '')
            cursor.execute("SELECT plan_id, plan, amount FROM plan WHERE plan_name LIKE %s", (f"%{search_query}%",))
        else:
            cursor.execute("SELECT plan_id, plan, amount FROM plan")
        
        # Fetch all results
        plan = cursor.fetchall()
        cursor.close()
        conn.close()

        return render_template('view_plan.html', plan=plan)
    return redirect(url_for('member_login'))


@app.route('/track_plan')
def track_plan():
    if 'username' in session:
        return render_template('track_plan.html')  # Make sure track_plan.html exists
    return redirect(url_for('member_login'))


@app.route('/view_supplements', methods=['GET', 'POST'])
def view_supplements():
    if 'username' in session:
        conn = get_db_connection()
        if conn is None:
            print("Not Connected to MySQL DB")
            return redirect(url_for('member_dashboard'))

        cursor = conn.cursor(dictionary=True)
        
        # Query to fetch all supplements
        if request.method == 'POST':
            search_query = request.form.get('search_query', '')
            cursor.execute("SELECT Supplement_ID, Supplement_Name, Cost FROM supplements WHERE Supplement_Name LIKE %s", (f"%{search_query}%",))
        else:
            cursor.execute("SELECT Supplement_ID, Supplement_Name, Cost FROM supplements")
        
        # Fetch all results
        supplements = cursor.fetchall()
        cursor.close()
        conn.close()

        return render_template('view_supplements.html', supplements=supplements)
    return redirect(url_for('member_login'))


def add_transaction(member_id, amount, transaction_type, description):
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            query = """
                INSERT INTO transactions (Member_ID, Amount, Transaction_Type, Description)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (member_id, amount, transaction_type, description))
            connection.commit()
            print("Transaction added successfully.")
        except Error as e:
            print(f"Error inserting transaction: {e}")
        finally:
            cursor.close()
            connection.close()

@app.route('/view_transactions')
def view_transactions():
    if 'username' in session:
        cursor = conn.cursor(dictionary=True)
        member_id = get_member_id_from_username(session['username'])
        
        if member_id:
            cursor.execute(
                "SELECT transaction_id, transaction_date, amount, description "
                "FROM transactions WHERE member_id = %s ORDER BY transaction_date DESC", (member_id,)
            )
            transactions = cursor.fetchall()
            cursor.close()
            return render_template('view_transactions.html', transactions=transactions)
        
        cursor.close()
        flash("Member not found!", "error")
        return redirect(url_for('member_dashboard'))
    return redirect(url_for('member_login'))

@app.route('/add_transaction', methods=['POST'])
def add_transaction_route():
    if 'username' in session:
        member_id = get_member_id_from_username(session['username'])  # Retrieve the member ID from session info
        amount = request.form['amount']
        transaction_type = request.form['transaction_type']
        description = request.form['description']
        add_transaction(member_id, amount, transaction_type, description)
        flash("Transaction added successfully", "success")
        return redirect(url_for('view_transactions'))
    return redirect(url_for('login'))

@app.route('/coach_login', methods=['GET', 'POST'])
def coach_login():
    if request.method == 'POST':
        username=request.form['username']
        password=request.form['password']

        conn = get_db_connection()

        if conn is None:
            print("Not Connected to MySQL DB")

        cursor = conn.cursor()
        cursor.execute("SELECT * FROM coach WHERE username = %s AND password = %s", (username,password))
        user = cursor.fetchone()
        cursor.close
        conn.close()

        if user:
            session['username'] = username
            return redirect(url_for('coach_dashboard'))  # Redirect to admin dashboard
        else:
            flash('Invalid credentials. Please try again.', 'danger')  # Flash message for invalid login
            return redirect(url_for('coach_login'))  # Redirect back to login page
    return render_template('coach_login.html')

@app.route('/coach_dashboard')
def coach_dashboard():
    if 'username' in session:
        return render_template('coach_dashboard.html')

@app.route('/coach/leave', methods=['POST'])
def coach_leave():
    if 'username' in session:
        leave_date = request.form['leave_date']

        conn = get_db_connection()

        if conn is None:
            print("Not Connected to MySQL DB")

        cursor = conn.cursor()
        cursor.execute("INSERT INTO leaves (coach_id, leave_date) VALUES (%s, %s)",
                       (session['username'], leave_date))
        
        conn.commit()
        cursor.close()
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/buy_supplements/<int:supplement_id>', methods=['GET', 'POST'])
def buy_supplements(supplement_id):
    if 'username' in session:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT Supplement_Name, Cost FROM supplements WHERE supplement_ID = %s", (supplement_id,))
        supplement = cursor.fetchone()
        cursor.close()
        
        if request.method == 'POST':
            # Proceed to purchase
            return redirect(url_for('proceed_to_purchase', item_id=supplement_id, item_type='supplement'))

        return render_template('buy_supplements.html', supplement=supplement)
    return redirect(url_for('member_login'))

@app.route('/buy_plan/<int:plan_id>', methods=['GET', 'POST'])
def buy_plan(plan_id):
    if 'username' in session:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT Plan, Amount FROM plans WHERE Plan_ID = %s", (plan_id,))
        plan = cursor.fetchone()
        cursor.close()

        if request.method == 'POST':
            # Proceed to purchase
            return redirect(url_for('proceed_to_purchase', item_id=plan_id, item_type='plan'))

        return render_template('buy_plan.html', plan=plan)
    return redirect(url_for('member_login'))

def generate_qr_code(amount, upi_id):
    # Define the UPI payment string for the QR code
    upi_string = f"upi://pay?pa={upi_id}&pn=GymManagement&am={amount}&cu=INR"

    # Generate and save the QR code
    qr = qrcode.make(upi_string)
    qr_path = f"static/qr_codes/qr_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
    os.makedirs(os.path.dirname(qr_path), exist_ok=True)
    qr.save(qr_path)
    return qr_path

@app.route('/proceed_to_purchase/<item_type>/<int:item_id>', methods=['GET', 'POST'])
def proceed_to_purchase(item_type, item_id):
    if 'username' in session:
        cursor = conn.cursor(dictionary=True)
        member_id = get_member_id_from_username(session['username'])
        upi_id = "8143233886@ybl"  # Replace with your actual UPI ID

        if item_type == 'supplement':
            cursor.execute("SELECT Supplement_Name AS Name, Cost FROM supplements WHERE Supplement_ID = %s", (item_id,))
            item = cursor.fetchone()
            description = f"Supplement Purchase: {item['Name']} (ID: {item_id})"
        elif item_type == 'plan':
            cursor.execute("SELECT Plan AS Name, Amount FROM plans WHERE Plan_ID = %s", (item_id,))
            item = cursor.fetchone()
            description = f"Plan Purchase: {item['Name']} (ID: {item_id})"

        qr_code_path = generate_qr_code(item['Cost'], upi_id)  # Generate QR code

        if request.method == 'POST':
            cursor.execute(
                "INSERT INTO transactions (member_id, transaction_date, amount, description) VALUES (%s, %s, %s, %s)",
                (member_id, datetime.now(), item['Cost'], description)
            )
            conn.commit()
            flash("Transaction successful!", "success")
            return redirect(url_for('member_dashboard'))

        cursor.close()
        return render_template('proceed_to_purchase.html', item=item, item_type=item_type, qr_code_path=qr_code_path)
    return redirect(url_for('member_login'))

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
