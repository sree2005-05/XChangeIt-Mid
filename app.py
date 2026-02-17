from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# ---------------- PATH SETUP ----------------
# ---------------- PATH SETUP ----------------
BASE_DIR = os.getcwd()   # always writable
DATABASE = os.path.join(BASE_DIR, "users.db")

print("Database will be created at:", DATABASE)

UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            short_desc TEXT,
            detailed_desc TEXT,
            category TEXT,
            image1 TEXT,
            image2 TEXT,
            image3 TEXT,
            image4 TEXT,
            image5 TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            message TEXT NOT NULL,
            year TEXT NOT NULL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            product_id INTEGER
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            product_id INTEGER
        )
    ''')

    conn.commit()
    conn.close()


# ---------------- INSERT SAMPLE PRODUCTS ----------------
def insert_sample_products():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM products")
    count = c.fetchone()[0]

    if count == 0:
        sample_products = [
            ("Engineering Calculator", 1200, "Scientific calculator",
             "Best for engineering exams", "buy", None, None, None, None, None),

            ("Hostel Mattress", 800, "Comfortable mattress",
             "Single bed hostel mattress", "rent", None, None, None, None, None),

            ("Mountain Cycle", 2500, "Geared cycle",
             "Good condition mountain cycle", "buy", None, None, None, None, None),

            ("Study Table", 500, "Wooden table",
             "Perfect study table for hostel", "rent", None, None, None, None, None)
        ]

        c.executemany('''
            INSERT INTO products
            (name, price, short_desc, detailed_desc, category,
             image1, image2, image3, image4, image5)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_products)

        conn.commit()

    conn.close()


# ---------------- HOME ----------------
@app.route("/")
def home():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, message, year FROM reviews ORDER BY id DESC")
    reviews = c.fetchall()
    conn.close()

    return render_template("index.html",
                           user=session.get("user"),
                           reviews=reviews)


# ---------------- EXPLORE ----------------
@app.route("/explore")
def explore():
    category = request.args.get("category", "all")

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    if category == "buy":
        c.execute("SELECT * FROM products WHERE category='buy'")
    elif category == "rent":
        c.execute("SELECT * FROM products WHERE category='rent'")
    else:
        c.execute("SELECT * FROM products")

    products = c.fetchall()
    conn.close()

    return render_template("explore.html",
                           products=products,
                           category=category)


# ---------------- PRODUCT DETAIL ----------------
@app.route("/product/<int:product_id>")
def product_detail(product_id):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (product_id,))
    product = c.fetchone()
    conn.close()

    if not product:
        flash("Product not found.")
        return redirect(url_for("explore"))

    return render_template("product_detail.html", product=product)


# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user"):
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()

        try:
            c.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                      (name, email, password))
            conn.commit()
            flash("Account created successfully!")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("User already exists!")
        finally:
            conn.close()

    return render_template("signup.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email=?", (email,))
        user = c.fetchone()
        conn.close()

        if user:
            print("USER FOUND")
            stored_password = user[3]

            if check_password_hash(stored_password, password):
                print("PASSWORD MATCHED")
                session["user"] = user[1]
                flash("Logged in successfully!")
                return redirect(url_for("home"))
            else:
                print("PASSWORD NOT MATCHED")
                flash("Incorrect password!")
        else:
            print("NO USER FOUND")
            flash("Email not found!")

    return render_template("login.html")



# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("Logged out successfully!")
    return redirect(url_for("home"))

# ---------------- ADD REVIEW ----------------
@app.route("/add_review", methods=["GET", "POST"])
def add_review():
    if not session.get("user"):
        flash("Please login to add a review.")
        return redirect(url_for("login"))

    if request.method == "POST":
        name = session.get("user")
        message = request.form["message"]
        year = request.form["year"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute(
            "INSERT INTO reviews (name, message, year) VALUES (?, ?, ?)",
            (name, message, year)
        )
        conn.commit()
        conn.close()

        flash("Review added successfully!")
        return redirect(url_for("home"))

    return render_template("review.html")

# ---------------- ADD TO WISHLIST ----------------
@app.route("/add_to_wishlist/<int:product_id>")
def add_to_wishlist(product_id):
    if not session.get("user"):
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("INSERT INTO wishlist (user, product_id) VALUES (?, ?)",
              (session["user"], product_id))
    conn.commit()
    conn.close()

    flash("Added to wishlist!")
    return redirect(url_for("product_detail", product_id=product_id))


# ---------------- ADD TO CART ----------------
@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    if not session.get("user"):
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("INSERT INTO cart (user, product_id) VALUES (?, ?)",
              (session["user"], product_id))
    conn.commit()
    conn.close()

    flash("Added to cart!")
    return redirect(url_for("product_detail", product_id=product_id))

# ---------------- CART PAGE ----------------
@app.route("/cart")
def cart():
    if not session.get("user"):
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row   # 🔥 IMPORTANT
    c = conn.cursor()

    c.execute("""
        SELECT products.id, products.name, products.price, products.image1
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.user = ?
    """, (session["user"],))

    items = c.fetchall()
    conn.close()

    total = sum(item["price"] for item in items)

    return render_template("cart.html", items=items, total=total)


# ---------------- SELL PRODUCT ----------------
@app.route("/sell", methods=["GET", "POST"])
def sell():
    if not session.get("user"):
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        short_desc = request.form["short_desc"]
        detailed_desc = request.form["detailed_desc"]
        category = request.form["category"]

        images = []

        for i in range(1, 6):
            file = request.files.get(f"image{i}")
            if file and file.filename:
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(filepath)
                images.append(filename)
            else:
                images.append(None)

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()

        c.execute('''
            INSERT INTO products
            (name, price, short_desc, detailed_desc, category,
             image1, image2, image3, image4, image5)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, price, short_desc, detailed_desc, category,
              images[0], images[1], images[2], images[3], images[4]))

        conn.commit()
        conn.close()

        flash("Product listed successfully!")
        return redirect(url_for("explore", category=category))

    return render_template("sell.html")


# ---------------- CHAT SELLER ----------------
@app.route("/chat_seller/<int:product_id>")
def chat_seller(product_id):
    return "Chat feature coming soon!"


# ---------------- RUN ----------------
if __name__ == "__main__":
    init_db()
    insert_sample_products()
    app.run(debug=True)
