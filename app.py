from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
import pandas as pd
import os
import webbrowser

app = Flask(__name__)
app.secret_key = "super_secret_key"
CORS(app)

FILE = "feedback.csv"
USERS_FILE = "users.csv"

# ---------------- PAGES ----------------
@app.route('/')
def home():
    return render_template("login.html")

@app.route('/admin')
def admin():
    if 'username' not in session:
        return redirect(url_for('home'))
    return render_template("admin.html")

@app.route('/index')
def index():
    if 'username' not in session:
        return redirect(url_for('home'))
    return render_template("index.html")

@app.route('/signup')
def signup_page():
    return render_template("signup.html")

@app.route('/login')
def login_page():
    return render_template("login.html")


# ---------------- SIGNUP ----------------
@app.route('/signup', methods=['POST'])
def signup():
    data = request.json

    user = {
        "Username": data['username'],
        "Password": data['password'],
        "Role": data['role']
    }

    df = pd.DataFrame([user])

    if os.path.exists(USERS_FILE):
        df.to_csv(USERS_FILE, mode='a', header=False, index=False)
    else:
        df.to_csv(USERS_FILE, index=False)

    return jsonify({"message": "Signup successful"})


# ---------------- LOGIN ----------------
@app.route('/login', methods=['POST'])
def login():
    data = request.json

    username = data['username'].strip()
    password = data['password'].strip()

    if not os.path.exists(USERS_FILE):
        return jsonify({"error": "No users found"})

    df = pd.read_csv(USERS_FILE, header=None)
    df.columns = ["Username", "Password", "Role"]

    df['Username'] = df['Username'].astype(str).str.strip()
    df['Password'] = df['Password'].astype(str).str.strip()

    user = df[
        (df['Username'] == username) &
        (df['Password'] == password)
    ]

    if not user.empty:
        role = user.iloc[0]['Role']

        # ✅ STORE SESSION (VERY IMPORTANT)
        session['username'] = username
        session['role'] = role

        return jsonify({"role": role})
    else:
        return jsonify({"error": "Invalid credentials"})


# ---------------- SUBMIT FEEDBACK ----------------
@app.route('/submit', methods=['POST'])
def submit():
    try:
        data = request.json
        print("📥 DATA RECEIVED:", data)

        if not data:
            return jsonify({"error": "No data received"})

        # Create file if not exists
        if not os.path.exists(FILE):
            df_init = pd.DataFrame(columns=["UserID","Day","Meal","Dish","Rating","Comment"])
            df_init.to_csv(FILE, index=False)

        # Read safely
        df_old = pd.read_csv(FILE, on_bad_lines='skip')
        df_old.columns = df_old.columns.str.strip()

        # Generate UserID
        if len(df_old) > 0:
            last_id = str(df_old.iloc[-1]['UserID'])
            try:
                number = int(last_id.replace("S", "")) + 1
            except:
                number = len(df_old) + 1
        else:
            number = 1

        new_id = "S" + str(number)

        new_data = {
            "UserID": new_id,
            "Day": data.get('day', ''),
            "Meal": data.get('meal', ''),
            "Dish": data.get('dish', ''),
            "Rating": data.get('rating', ''),
            "Comment": data.get('comment', '')
        }

        print("📦 SAVING:", new_data)

        df_new = pd.DataFrame([new_data])

        # ✅ FIX: no line merging
        with open(FILE, 'a', newline='') as f:
            df_new.to_csv(f, header=False, index=False)

        return jsonify({"message": "Saved successfully"})

    except Exception as e:
        print("❌ ERROR:", e)
        return jsonify({"error": str(e)})


# ---------------- GET FEEDBACK ----------------
@app.route('/get_feedback', methods=['GET'])
def get_feedback():
    try:
        if not os.path.exists(FILE):
            return jsonify([])

        # ✅ FIX: avoid crash from bad rows
        df = pd.read_csv(FILE, on_bad_lines='skip', encoding='utf-8')

        df.columns = df.columns.str.strip()

        df['UserID'] = df['UserID'].astype(str).str.strip()
        df['Day'] = df['Day'].astype(str).str.strip()
        df['Meal'] = df['Meal'].astype(str).str.strip()
        df['Dish'] = df['Dish'].astype(str).str.strip()
        df['Comment'] = df['Comment'].astype(str).str.strip()

        df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')

        df = df.dropna(subset=['Rating'])

        print("✅ CLEAN DATA:\n", df.head())

        return jsonify(df.to_dict(orient="records"))

    except Exception as e:
        print("❌ ERROR:", e)
        return jsonify([])


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    print("🚪 LOGOUT HIT")  # debug
    session.clear()
    return redirect(url_for('home'))


# ---------------- RUN ----------------
if __name__ == '__main__':
    webbrowser.open("http://127.0.0.1:5000")
    app.run(debug=True, use_reloader=False)