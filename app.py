from flask import Flask, render_template, session, request, redirect
import sqlite3

app = Flask(__name__)
app.secret_key = "SECRET_KEY"
DB_FILE = "gibjohn_tutoring.db"


def get_db():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()


    c.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL,
        password TEXT NOT NULL,
        level INTEGER DEFAULT 1,
        xp INTEGER DEFAULT 0
    )
    """)


    c.execute("""
    CREATE TABLE IF NOT EXISTS quizzes(
        quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_topic TEXT UNIQUE NOT NULL
    )
    """)


    c.execute("""
    CREATE TABLE IF NOT EXISTS questions(
        question_id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        correct_answer TEXT NOT NULL,
        FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id)
    )
    """)


    c.execute("""
    CREATE TABLE IF NOT EXISTS user_scores(
        score_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        quiz_id INTEGER,
        score INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id)
    )
    """)


    c.execute("""
    CREATE TABLE IF NOT EXISTS subjects(
        subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_name TEXT UNIQUE NOT NULL
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS user_subjects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject_id INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
    )
    """)

    c.execute("""
    INSERT OR IGNORE INTO quizzes (quiz_topic) VALUES (?)
    """, ("Python Basics",))

    c.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?)", ("Maths",))
    c.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?)", ("Physics",))
    c.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?)", ("Computer Science",))
    c.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?)", ("Biology",))
    c.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?)", ("Chemistry",))

    conn.commit()
    conn.close()

init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/home")
def home():
    if "user_id" not in session:
        return redirect("/login")

    search_query = request.args.get("q", "")
    conn = get_db()

    if search_query:
        quizzes = conn.execute(
            "SELECT * FROM quizzes WHERE quiz_topic LIKE ?",
            ('%' + search_query + '%',)
        ).fetchall()
    else:
        quizzes = conn.execute("SELECT * FROM quizzes").fetchall()

    user = conn.execute(
        "SELECT role FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()

    role = user["role"]

    conn.close()

    return render_template(
        "home.html", quizzes=quizzes, search_query=search_query, role=role)

@app.route("/store")
def store():
    return render_template("store.html")

@app.route("/info")
def info():
    return render_template("information.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    db = get_db()
    c = db.cursor()

    if request.method == "POST":
        step = request.form.get("step")

        if step == "1":
            name = request.form.get("name")
            password = request.form.get("password")
            role = request.form.get("role")

            session["temp_name"] = name
            session["temp_password"] = password
            session["temp_role"] = role

            if role == "student":
                subjects = c.execute("SELECT * FROM subjects").fetchall()
                db.close()
                return render_template("register.html", step="2", subjects=subjects)
            else:
                db.close()
                return render_template("register.html", step="3")

        if step == "2":
            name = session.get("temp_name")
            password = session.get("temp_password")
            selected = request.form.getlist("subjects")

            c.execute("INSERT INTO users (name, password, role) VALUES (?, ?, ?)", (name, password, "student"))
            user_id = c.lastrowid

            for s in selected:
                c.execute(
                    "INSERT INTO user_subjects (user_id, subject_id) VALUES (?, ?)",
                    (user_id, s)
                )

            db.commit()
            db.close()
            return redirect("/login")
        if step == "3":
            name = session.get("temp_name")
            password = session.get("temp_password")

            c.execute("INSERT INTO users (name, password, role) VALUES (?, ?, ?)", (name, password, "teacher"))

            db.commit()
            db.close()
            return redirect("/login")

    db.close()
    return render_template("register.html", step="1")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name")
        password = request.form.get("password")

        if not name or not password:
            return "Missing login data"

        db = get_db()
        c = db.cursor()
        c.execute("SELECT id FROM users WHERE name=? AND password=?", (name, password))
        user = c.fetchone()
        db.close()

        if user:
            session["user_id"] = user[0]
            session["name"] = name
            return redirect("/home")
        else:
            return render_template("login.html", message="Invalid login")

    return render_template("login.html")

@app.route("/create_quiz", methods=["GET", "POST"])
def create_quiz():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    c = db.cursor()

    if request.method == "POST":
        topic = request.form.get("topic")

        c.execute(
            "INSERT INTO quizzes (quiz_topic) VALUES (?)",
            (topic,)
        )

        db.commit()
        db.close()
        return redirect("/home")

    db.close()
    return render_template("create_quiz.html")

    

if __name__ == "__main__":
    get_db()
    init_db()
    app.run(debug=True)