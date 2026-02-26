from flask import Flask, render_template, redirect, url_for, session, request, flash, Response
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import csv
import io
from dotenv import load_dotenv
import os
load_dotenv()

def get_db():
    return mysql.connector.connect(
        host=os.getenv('DB_HOST'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME')
    )
app = Flask(__name__)
app.secret_key = 'retail_secret_key_2024'

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="sabyna@8573",
        database="retail_db"
    )

def get_cursor(db):
    return db.cursor(dictionary=True, buffered=True)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = get_cursor(db)
        cursor.execute("SELECT * FROM users WHERE Username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        db.close()
        if user and check_password_hash(user['Password'], password):
            session['user_id']   = user['UserID']
            session['username']  = user['Username']
            session['role']      = user['Role']
            session['firstname'] = user['FirstName']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = get_cursor(db)

    cursor.execute("""
        SELECT ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_sales
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
    """)
    total_sales = cursor.fetchone()['total_sales'] or 0

    cursor.execute("""
        SELECT ROUND(SUM((p.UnitPrice - p.CostPrice) * t.Quantity - t.Discount), 2) AS total_profit
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
    """)
    total_profit = cursor.fetchone()['total_profit'] or 0

    cursor.execute("SELECT COUNT(*) AS total FROM transactions")
    total_transactions = cursor.fetchone()['total'] or 0

    cursor.execute("SELECT COUNT(*) AS total FROM customers")
    total_customers = cursor.fetchone()['total'] or 0

    cursor.execute("""
        SELECT ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount) / COUNT(DISTINCT t.TransactionID), 2) AS aov
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
    """)
    avg_order_value = cursor.fetchone()['aov'] or 0

    cursor.execute("""
        SELECT ROUND(SUM(t.Discount), 2) AS total_discount
        FROM transactions t
    """)
    total_discount = cursor.fetchone()['total_discount'] or 0

    # Monthly Sales
    cursor.execute("""
        SELECT DATE_FORMAT(t.Date, '%b %Y') AS month,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS sales,
               ROUND(SUM((p.UnitPrice - p.CostPrice) * t.Quantity - t.Discount), 2) AS profit
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
        GROUP BY DATE_FORMAT(t.Date, '%Y-%m'), DATE_FORMAT(t.Date, '%b %Y')
        ORDER BY MIN(t.Date)
        LIMIT 12
    """)
    monthly = cursor.fetchall()
    monthly_labels  = [r['month'] for r in monthly]
    monthly_sales   = [float(r['sales']) for r in monthly]
    monthly_profit  = [float(r['profit']) for r in monthly]

    # Top 5 Products
    cursor.execute("""
        SELECT p.ProductName,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS sales
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
        GROUP BY p.ProductName ORDER BY sales DESC LIMIT 5
    """)
    top_products = cursor.fetchall()
    top_product_labels = [r['ProductName'] for r in top_products]
    top_product_sales  = [float(r['sales']) for r in top_products]

    # Sales by Category
    cursor.execute("""
        SELECT p.Category,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS sales
        FROM transactions t JOIN products p ON t.ProductID = p.ProductID
        GROUP BY p.Category
    """)
    categories = cursor.fetchall()
    category_labels = [r['Category'] for r in categories]
    category_sales  = [float(r['sales']) for r in categories]

    # Store Performance
    cursor.execute("""
        SELECT s.StoreName,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS sales
        FROM transactions t
        JOIN products p ON t.ProductID = p.ProductID
        JOIN stores s ON t.StoreID = s.StoreID
        GROUP BY s.StoreName ORDER BY sales DESC
    """)
    stores = cursor.fetchall()
    store_labels = [r['StoreName'] for r in stores]
    store_sales  = [float(r['sales']) for r in stores]

    # Gender Breakdown
    cursor.execute("""
        SELECT c.Gender, COUNT(DISTINCT t.TransactionID) AS total
        FROM transactions t JOIN customers c ON t.CustomerID = c.CustomerID
        GROUP BY c.Gender
    """)
    gender_data   = cursor.fetchall()
    gender_labels = [r['Gender'] for r in gender_data]
    gender_values = [r['total'] for r in gender_data]

    # Payment Method
    cursor.execute("""
        SELECT PaymentMethod, COUNT(*) AS total
        FROM transactions GROUP BY PaymentMethod
    """)
    payment_data   = cursor.fetchall()
    payment_labels = [r['PaymentMethod'] for r in payment_data]
    payment_values = [r['total'] for r in payment_data]

    # Regional Sales
    cursor.execute("""
        SELECT s.Region,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS sales
        FROM transactions t
        JOIN products p ON t.ProductID = p.ProductID
        JOIN stores s ON t.StoreID = s.StoreID
        GROUP BY s.Region ORDER BY sales DESC
    """)
    regional_data   = cursor.fetchall()
    regional_labels = [r['Region'] for r in regional_data]
    regional_sales  = [float(r['sales']) for r in regional_data]

    cursor.close()
    db.close()

    return render_template('dashboard.html',
        total_sales=total_sales,
        total_profit=total_profit,
        total_transactions=total_transactions,
        total_customers=total_customers,
        avg_order_value=avg_order_value,
        total_discount=total_discount,
        monthly_labels=monthly_labels,
        monthly_sales=monthly_sales,
        monthly_profit=monthly_profit,
        top_product_labels=top_product_labels,
        top_product_sales=top_product_sales,
        category_labels=category_labels,
        category_sales=category_sales,
        store_labels=store_labels,
        store_sales=store_sales,
        gender_labels=gender_labels,
        gender_values=gender_values,
        payment_labels=payment_labels,
        payment_values=payment_values,
        regional_labels=regional_labels,
        regional_sales=regional_sales
    )

@app.route('/stores')
@login_required
def stores():
    search = request.args.get('search', '')
    region = request.args.get('region', '')
    db = get_db()
    cursor = get_cursor(db)
    query = """
        SELECT s.StoreID, s.StoreName, s.City, s.Region,
               COUNT(t.TransactionID) AS total_transactions,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_sales
        FROM stores s
        LEFT JOIN transactions t ON s.StoreID = t.StoreID
        LEFT JOIN products p ON t.ProductID = p.ProductID
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (s.StoreName LIKE %s OR s.City LIKE %s)"
        params += [f'%{search}%', f'%{search}%']
    if region:
        query += " AND s.Region = %s"
        params.append(region)
    query += " GROUP BY s.StoreID, s.StoreName, s.City, s.Region ORDER BY total_sales DESC"
    cursor.execute(query, params)
    stores = cursor.fetchall()
    cursor.execute("SELECT DISTINCT Region FROM stores ORDER BY Region")
    regions = [r['Region'] for r in cursor.fetchall()]
    cursor.close()
    db.close()
    return render_template('stores.html', stores=stores, regions=regions,
                           search=search, region=region)

@app.route('/stores/export')
@login_required
def export_stores():
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("""
        SELECT s.StoreID, s.StoreName, s.City, s.Region,
               COUNT(t.TransactionID) AS total_transactions,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_sales
        FROM stores s
        LEFT JOIN transactions t ON s.StoreID = t.StoreID
        LEFT JOIN products p ON t.ProductID = p.ProductID
        GROUP BY s.StoreID, s.StoreName, s.City, s.Region
        ORDER BY total_sales DESC
    """)
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['StoreID','StoreName','City','Region','Transactions','Total Sales'])
    for r in rows:
        writer.writerow([r['StoreID'], r['StoreName'], r['City'], r['Region'],
                         r['total_transactions'], r['total_sales']])
    output.seek(0)
    return Response(output, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=stores.csv'})

@app.route('/customers')
@login_required
def customers():
    search = request.args.get('search', '')
    gender = request.args.get('gender', '')
    city   = request.args.get('city', '')
    db = get_db()
    cursor = get_cursor(db)
    query = """
        SELECT c.CustomerID, c.FirstName, c.LastName, c.Gender,
               c.City, c.JoinDate,
               TIMESTAMPDIFF(YEAR, c.BirthDate, CURDATE()) AS age,
               COUNT(t.TransactionID) AS total_purchases,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_spent
        FROM customers c
        LEFT JOIN transactions t ON c.CustomerID = t.CustomerID
        LEFT JOIN products p ON t.ProductID = p.ProductID
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (c.FirstName LIKE %s OR c.LastName LIKE %s OR c.CustomerID LIKE %s)"
        params += [f'%{search}%', f'%{search}%', f'%{search}%']
    if gender:
        query += " AND c.Gender = %s"
        params.append(gender)
    if city:
        query += " AND c.City LIKE %s"
        params.append(f'%{city}%')
    query += """ GROUP BY c.CustomerID, c.FirstName, c.LastName,
                 c.Gender, c.City, c.JoinDate, c.BirthDate
                 ORDER BY total_spent DESC"""
    cursor.execute(query, params)
    customers = cursor.fetchall()
    cursor.execute("SELECT DISTINCT Gender FROM customers ORDER BY Gender")
    genders = [r['Gender'] for r in cursor.fetchall()]
    cursor.close()
    db.close()
    return render_template('customers.html', customers=customers,
                           genders=genders, search=search,
                           gender=gender, city=city)

@app.route('/customers/export')
@login_required
def export_customers():
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("""
        SELECT c.CustomerID, c.FirstName, c.LastName, c.Gender, c.City, c.JoinDate,
               TIMESTAMPDIFF(YEAR, c.BirthDate, CURDATE()) AS age,
               COUNT(t.TransactionID) AS total_purchases,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_spent
        FROM customers c
        LEFT JOIN transactions t ON c.CustomerID = t.CustomerID
        LEFT JOIN products p ON t.ProductID = p.ProductID
        GROUP BY c.CustomerID, c.FirstName, c.LastName,
                 c.Gender, c.City, c.JoinDate, c.BirthDate
        ORDER BY total_spent DESC
    """)
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['CustomerID','FirstName','LastName','Gender','City',
                     'JoinDate','Age','Purchases','Total Spent'])
    for r in rows:
        writer.writerow([r['CustomerID'], r['FirstName'], r['LastName'],
                         r['Gender'], r['City'], r['JoinDate'], r['age'],
                         r['total_purchases'], r['total_spent']])
    output.seek(0)
    return Response(output, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=customers.csv'})

@app.route('/products')
@login_required
def products():
    search   = request.args.get('search', '')
    category = request.args.get('category', '')
    db = get_db()
    cursor = get_cursor(db)
    query = """
        SELECT p.ProductID, p.ProductName, p.Category, p.SubCategory,
               p.UnitPrice, p.CostPrice,
               ROUND(p.UnitPrice - p.CostPrice, 2) AS profit_per_unit,
               ROUND((p.UnitPrice - p.CostPrice) / p.UnitPrice * 100, 1) AS margin_pct,
               COALESCE(SUM(t.Quantity), 0) AS total_sold,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_revenue
        FROM products p
        LEFT JOIN transactions t ON p.ProductID = t.ProductID
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (p.ProductName LIKE %s OR p.ProductID LIKE %s)"
        params += [f'%{search}%', f'%{search}%']
    if category:
        query += " AND p.Category = %s"
        params.append(category)
    query += """ GROUP BY p.ProductID, p.ProductName, p.Category,
                 p.SubCategory, p.UnitPrice, p.CostPrice
                 ORDER BY total_revenue DESC"""
    cursor.execute(query, params)
    products = cursor.fetchall()
    cursor.execute("SELECT DISTINCT Category FROM products ORDER BY Category")
    categories = [r['Category'] for r in cursor.fetchall()]
    cursor.close()
    db.close()
    return render_template('products.html', products=products,
                           categories=categories, search=search,
                           category=category)

@app.route('/products/export')
@login_required
def export_products():
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("""
        SELECT p.ProductID, p.ProductName, p.Category, p.SubCategory,
               p.UnitPrice, p.CostPrice,
               ROUND(p.UnitPrice - p.CostPrice, 2) AS profit_per_unit,
               ROUND((p.UnitPrice - p.CostPrice) / p.UnitPrice * 100, 1) AS margin_pct,
               COALESCE(SUM(t.Quantity), 0) AS total_sold,
               ROUND(SUM(t.Quantity * p.UnitPrice - t.Discount), 2) AS total_revenue
        FROM products p
        LEFT JOIN transactions t ON p.ProductID = t.ProductID
        GROUP BY p.ProductID, p.ProductName, p.Category,
                 p.SubCategory, p.UnitPrice, p.CostPrice
        ORDER BY total_revenue DESC
    """)
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ProductID','ProductName','Category','SubCategory',
                     'UnitPrice','CostPrice','Profit/Unit','Margin%',
                     'Units Sold','Total Revenue'])
    for r in rows:
        writer.writerow([r['ProductID'], r['ProductName'], r['Category'],
                         r['SubCategory'], r['UnitPrice'], r['CostPrice'],
                         r['profit_per_unit'], r['margin_pct'],
                         r['total_sold'], r['total_revenue']])
    output.seek(0)
    return Response(output, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=products.csv'})

@app.route('/users')
@login_required
def users():
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("""
        SELECT u.UserID, u.Username, u.Role, u.FirstName, u.LastName, s.StoreName
        FROM users u
        LEFT JOIN stores s ON u.StoreID = s.StoreID
        ORDER BY u.Role, u.Username
    """)
    users = cursor.fetchall()
    cursor.execute("SELECT StoreID, StoreName FROM stores")
    stores = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template('users.html', users=users, stores=stores)

@app.route('/users/add', methods=['POST'])
@login_required
def add_user():
    username  = request.form['username']
    password  = request.form['password']
    role      = request.form['role']
    firstname = request.form['firstname']
    lastname  = request.form['lastname']
    store_id  = request.form.get('store_id') or None
    hashed    = generate_password_hash(password)
    db = get_db()
    cursor = get_cursor(db)
    try:
        cursor.execute("""
            INSERT INTO users (Username, Password, Role, FirstName, LastName, StoreID)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (username, hashed, role, firstname, lastname, store_id))
        db.commit()
        flash('User added successfully!', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    cursor.close()
    db.close()
    return redirect(url_for('users'))

@app.route('/users/delete/<int:user_id>')
@login_required
def delete_user(user_id):
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("DELETE FROM users WHERE UserID = %s", (user_id,))
    db.commit()
    cursor.close()
    db.close()
    flash('User deleted.', 'success')
    return redirect(url_for('users'))

@app.route('/profile')
@login_required
def profile():
    db = get_db()
    cursor = get_cursor(db)
    cursor.execute("""
        SELECT u.*, s.StoreName FROM users u
        LEFT JOIN stores s ON u.StoreID = s.StoreID
        WHERE u.UserID = %s
    """, (session['user_id'],))
    user = cursor.fetchone()
    cursor.close()
    db.close()
    return render_template('profile.html', user=user)

if __name__ == '__main__':
    app.run(debug=True)