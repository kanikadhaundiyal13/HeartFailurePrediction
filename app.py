from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import MySQLdb.cursors
from datetime import datetime

app = Flask(__name__, template_folder='my_html_pages')
app.secret_key = "your_secret_key"

# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'mysql'
app.config['MYSQL_DB'] = 'heart_db'

mysql = MySQL(app)

# ---------------- ROUTES ---------------- #

@app.route('/')
def home():
    return redirect(url_for('login'))

# ---------------- LOGIN ---------------- #
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['email'] = user['email']
            flash("Login successful!", "success")
            return redirect(url_for('index'))
        else:
            flash("Invalid email or password", "danger")
    return render_template('login.html')

# ---------------- SIGNUP ---------------- #
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    questions = [
        "What is your pet’s name?",
        "What city were you born in?",
        "Who was your favorite teacher?"
    ]

    if request.method == 'POST':
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        security_question = request.form['security_question']
        security_answer = request.form['security_answer']

        if password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for('signup'))

        hashed_password = generate_password_hash(password)

        cursor = mysql.connection.cursor()
        cursor.execute("""
            INSERT INTO users (email, phone, password_hash, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s)
        """, (email, phone, hashed_password, security_question, security_answer))
        mysql.connection.commit()
        cursor.close()

        flash("Account created successfully! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html', questions=questions)

# ---------------- LOGOUT ---------------- #
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

# ---------------- PROFILE ---------------- #
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT * FROM users WHERE id=%s", (session['user_id'],))
    user = cursor.fetchone()
    return render_template('profile.html', user=user)

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("""
        SELECT * FROM predictions WHERE user_id=%s ORDER BY date DESC
    """, (session['user_id'],))
    history_data = cursor.fetchall()
    return render_template('history.html', history=history_data)


# ---------------- PREDICTION PAGE ---------------- #
@app.route('/index', methods=['GET', 'POST'])
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    latest_prediction = None

    if request.method == 'POST':
        # Collect input
        age = float(request.form['age'])
        anaemia = int(request.form['anaemia'])
        cpk = float(request.form['cpk'])
        diabetes = int(request.form['diabetes'])
        ejection_fraction = float(request.form['ejection_fraction'])
        highbp = int(request.form['highbp'])
        platelets = float(request.form['platelets'])
        serum_creatinine = float(request.form['serum_creatinine'])
        serum_sodium = float(request.form['serum_sodium'])
        sex = int(request.form['sex'])
        smoking = int(request.form['smoking'])
        time = int(request.form['time'])

        # Simple risk logic (replace with ML prediction later)
        prediction_result = "High Risk" if ejection_fraction < 30 or serum_creatinine > 1.5 else "Low Risk"

        # Save to DB
        cursor.execute("""
            INSERT INTO predictions
            (user_id, date, age, anaemia, cpk, diabetes, ejection_fraction, highbp, platelets,
             serum_creatinine, serum_sodium, sex, smoking, time, prediction_result)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (session['user_id'], datetime.now(), age, anaemia, cpk, diabetes, ejection_fraction,
              highbp, platelets, serum_creatinine, serum_sodium, sex, smoking, time, prediction_result))
        mysql.connection.commit()

        latest_prediction = prediction_result

    cursor.execute("""
        SELECT * FROM predictions WHERE user_id=%s ORDER BY date DESC
    """, (session['user_id'],))
    history = cursor.fetchall()

    return render_template('index.html', latest_prediction=latest_prediction, history=history)

# ---------------- FORGOT PASSWORD ---------------- #
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    questions = [
        "What is your pet’s name?",
        "What city were you born in?",
        "Who was your favorite teacher?"
    ]

    if request.method == 'POST':
        email = request.form['email']
        security_question = request.form['security_question']
        security_answer = request.form['security_answer']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        if new_password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for('forgot_password'))

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("""
            SELECT * FROM users WHERE email=%s AND security_question=%s AND security_answer=%s
        """, (email, security_question, security_answer))
        user = cursor.fetchone()

        if user:
            hashed_password = generate_password_hash(new_password)
            cursor.execute("UPDATE users SET password_hash=%s WHERE email=%s", (hashed_password, email))
            mysql.connection.commit()
            flash("Password reset successful! Please login with your new password.", "success")
            return redirect(url_for('login'))
        else:
            flash("Incorrect email or security answer.", "danger")

    return render_template('forgot_password.html', questions=questions)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("""
        SELECT age, ejection_fraction, serum_creatinine, prediction_result, date
        FROM predictions
        WHERE user_id = %s
        ORDER BY date ASC
    """, (session['user_id'],))
    records = cursor.fetchall()

    # Prepare data for charts
    ages = [r['age'] for r in records]
    risks = [r['prediction_result'] for r in records]
    creatinine = [r['serum_creatinine'] for r in records]
    dates = [r['date'].strftime('%Y-%m-%d') for r in records]

    return render_template(
        'dashboard.html',
        ages=ages,
        risks=risks,
        creatinine=creatinine,
        dates=dates
    )

# ---------------- RUN APP ---------------- #
if __name__ == "__main__":
    app.run(debug=True)
