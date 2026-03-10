from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"

# -------------------------
# Database Connection
# -------------------------
def connect():
    return sqlite3.connect("database.db")


# -------------------------
# Create Tables
# -------------------------
def create_tables():
    db = connect()

    db.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    db.execute("""
    CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        floors INTEGER,
        rooms INTEGER,
        load REAL,
        result TEXT
    )
    """)

    db.commit()
    db.close()

create_tables()


# -------------------------
# Dummy AI Prediction
# -------------------------
def predict(load, rooms, building):

    if load < 5000:
        return "Single DB Required"

    elif load < 20000:
        return "2 Distribution Boards Required"

    else:
        return "Multiple DB Panels Required"


# -------------------------
# Login Page
# -------------------------
@app.route("/", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        db = connect()

        user = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username,password)
        ).fetchone()

        db.close()

        if user:
            session["user"] = username
            return redirect("/dashboard")

        else:
            return render_template("login.html",error="User not found. Please Sign Up.")

    return render_template("login.html")


# -------------------------
# Signup
# -------------------------
@app.route("/signup", methods=["GET","POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        db = connect()

        try:
            db.execute(
                "INSERT INTO users(username,password) VALUES(?,?)",
                (username,password)
            )
            db.commit()

        except:
            db.close()
            return render_template("signup.html",error="Username already exists!")

        db.close()
        return redirect("/")

    return render_template("signup.html")


# -------------------------
# Dashboard
# -------------------------
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    return render_template("dashboard.html",page="home")


@app.route("/about")
def about():

    if "user" not in session:
        return redirect("/")

    return render_template("dashboard.html",page="about")


@app.route("/steps")
def steps():

    if "user" not in session:
        return redirect("/")

    return render_template("dashboard.html",page="steps")


# -------------------------
# Calculate Page
# -------------------------
@app.route("/calculate")
def calculate():

    if "user" not in session:
        return redirect("/")

    return render_template("calculate.html")


# -------------------------
# Prediction
# -------------------------
@app.route("/predict", methods=["POST"])
def prediction():

    if "user" not in session:
        return redirect("/")

    floors = int(request.form['floors'])
    building = request.form['building']

    # Lists from form
    rooms_list = request.form.getlist('rooms')
    lights_list = request.form.getlist('lights')
    fans_list = request.form.getlist('fans')
    light_watt_list = request.form.getlist('light_watt')
    fan_watt_list = request.form.getlist('fan_watt')
    ac_list = request.form.getlist('ac')
    plug5_list = request.form.getlist('plug5')
    plug15_list = request.form.getlist('plug15')

    # Standard watts
    ac_watt = 1500
    plug5_watt = 100
    plug15_watt = 1000

    floor_data = []
    total_load = 0
    total_rooms = 0

    for i in range(floors):

        rooms = int(rooms_list[i])
        lights = int(lights_list[i])
        fans = int(fans_list[i])
        light_watt = int(light_watt_list[i])
        fan_watt = int(fan_watt_list[i])
        ac = int(ac_list[i])
        plug5 = int(plug5_list[i])
        plug15 = int(plug15_list[i])

        total_rooms += rooms

        light_load = lights * light_watt
        fan_load = fans * fan_watt
        ac_load = ac * ac_watt
        plug5_load = plug5 * plug5_watt
        plug15_load = plug15 * plug15_watt

        floor_total = light_load + fan_load + ac_load + plug5_load + plug15_load
        total_load += floor_total

        floor_data.append({
            "floor": i+1,
            "light_load": light_load,
            "fan_load": fan_load,
            "ac_load": ac_load,
            "plug5_load": plug5_load,
            "plug15_load": plug15_load,
            "total": floor_total
        })

    building_code = 0 if building == "Residential" else 1

    result = predict(total_load,total_rooms,building_code)

    # Save history
    db = connect()

    db.execute(
        """INSERT INTO history
        (user,floors,rooms,load,result)
        VALUES(?,?,?,?,?)""",
        (
            session['user'],
            floors,
            total_rooms,
            total_load,
            result
        )
    )

    db.commit()
    db.close()

    return render_template(
        "prediction.html",
        result=result,
        total_load=total_load,
        floors=floor_data
    )


# -------------------------
# History
# -------------------------
@app.route("/history")
def history():

    if "user" not in session:
        return redirect("/")

    db = connect()

    data = db.execute(
        "SELECT floors,rooms,load,result FROM history WHERE user=?",
        (session["user"],)
    ).fetchall()

    db.close()

    return render_template("history.html",data=data)


# -------------------------
# Logout
# -------------------------
@app.route("/logout")
def logout():

    session.clear()
    return redirect("/")


# -------------------------
# Run App
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)