import sqlite3
from flask import Flask, render_template, request, redirect, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
import os
import smtplib
import shutil
from email.mime.text import MIMEText

# Set template and static folders relative to the api/ directory for serverless environments
app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.secret_key = 'secret123'

# Vercel serverless environment check
IS_VERCEL = 'VERCEL' in os.environ

if IS_VERCEL:
    DB_NAME = "/tmp/database.db"
    # Copy the template database.db if it exists in the workspace
    if not os.path.exists(DB_NAME):
        local_db = os.path.join(os.path.dirname(__file__), "../database.db")
        if os.path.exists(local_db):
            try:
                shutil.copy(local_db, DB_NAME)
            except Exception as e:
                print("Error copying database to /tmp:", e)
else:
    DB_NAME = "database.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT,
        password TEXT,
        role TEXT DEFAULT 'user'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        description TEXT,
        location TEXT,
        image TEXT,
        status TEXT DEFAULT 'Pending'
    )
    """)

    conn.commit()
    conn.close()

# Initialize DB on start
init_db()


def send_email(to_email, subject, message):
    sender_email = "adminwm989@gmail.com"
    sender_password = "tsrb itha sgfn cnig"

    msg = MIMEText(message)
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = to_email

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        print("Email sent successfully")
    except Exception as e:
        print("Email error:", e)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['role'] = user['role']

            if user['role'].strip().lower() == 'admin':
                return redirect('/admin')

            return redirect('/dashboard')

        return "Invalid credentials ❌"

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users(username,email,password) VALUES(?,?,?)",
            (username, email, password)
        )
        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
        
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM complaints WHERE user_id=?", (session['user_id'],))
    data = cur.fetchall()

    return render_template('dashboard.html', complaints=data)


@app.route('/report', methods=['GET', 'POST'])
def report():
    if 'user_id' not in session:
        return redirect('/login')
        
    if request.method == 'POST':
        description = request.form['description']
        location = request.form['location']
        file = request.files['image']

        filename = file.filename
        
        # Save uploads to /tmp if running on Vercel, else inside static folder
        if IS_VERCEL:
            upload_dir = "/tmp/uploads"
        else:
            upload_dir = os.path.join(os.path.dirname(__file__), "../static/uploads")
            
        os.makedirs(upload_dir, exist_ok=True)
        file.save(os.path.join(upload_dir, filename))

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO complaints(user_id,description,location,image) VALUES(?,?,?,?)",
            (session['user_id'], description, location, filename)
        )
        conn.commit()
        conn.close()

        return redirect('/dashboard')

    return render_template('report_issue.html')

@app.route('/admin')
def admin():
    if 'user_id' not in session or session.get('role', '').strip().lower() != 'admin':
        return redirect('/login')
        
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT complaints.*, users.email 
        FROM complaints 
        JOIN users ON complaints.user_id = users.id
    """)
    data = cur.fetchall()

    return render_template('admin.html', complaints=data)

@app.route('/update_status/<int:id>/<status>')
def update_status(id, status):
    if 'user_id' not in session or session.get('role', '').strip().lower() != 'admin':
        return redirect('/login')
        
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT complaints.*, users.email 
        FROM complaints 
        JOIN users ON complaints.user_id = users.id 
        WHERE complaints.id=?
    """, (id,))
    
    data = cur.fetchone()

    cur.execute("UPDATE complaints SET status=? WHERE id=?", (status, id))
    conn.commit()

    user_email = data['email']
    subject = "Complaint Status Update"

    if status == "Resolved":
        message = "Your complaint has been successfully resolved ✅"
    else:
        message = "Your complaint has been rejected ❌"

    send_email(user_email, subject, message)

    conn.close()
    return redirect('/admin')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# Explicitly serve static uploads route to bridge Vercel /tmp directory and static client queries
@app.route('/static/uploads/<filename>')
def serve_upload(filename):
    if IS_VERCEL:
        return send_from_directory('/tmp/uploads', filename)
    else:
        static_uploads = os.path.join(os.path.dirname(__file__), '../static/uploads')
        return send_from_directory(static_uploads, filename)

if __name__ == "__main__":
    app.run()
