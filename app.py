from flask import Flask, render_template, request, redirect

app = Flask(__name__)

# ---------------- DATA ----------------

subjects = ["Math", "English"]
weeks = ["Week1"]

students = {}
parents = {}
teachers = {}

head_user = "head"
head_password = "admin"

# ---------------- SAFE SYNC ----------------

def sync():
    for st in students.values():
        if "marks" not in st:
            st["marks"] = {}

        for s in subjects:
            if s not in st["marks"]:
                st["marks"][s] = {}

            for w in weeks:
                if w not in st["marks"][s]:
                    st["marks"][s][w] = None

# ---------------- RANKINGS ----------------

def get_ranking():
    sync()
    avg = {}

    for sid, st in students.items():
        total = 0
        count = 0

        for s in subjects:
            for w in weeks:
                m = st["marks"][s][w]
                if isinstance(m, int):
                    total += m
                    count += 1

        avg[sid] = round(total / count, 2) if count else 0

    return sorted(avg.items(), key=lambda x: x[1], reverse=True)

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return render_template("index.html")

# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            u = request.form.get("username")
            p = request.form.get("password")

            if u == head_user and p == head_password:
                return redirect("/head")

            if u in students and students[u]["password"] == p:
                return redirect("/student/" + u)

            if u in parents and parents[u]["password"] == p:
                child = parents[u].get("child")
                if not child or child not in students:
                    return "Child not found"
                return redirect("/parent/" + child)

            if u in teachers and teachers[u]["password"] == p:
                return redirect("/teacher")

            return "Invalid Login"

        except Exception as e:
            print("LOGIN ERROR:", e)
            return "Login crashed"

    return render_template("login.html")

# SIGNUP
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            role = request.form.get("role")
            username = request.form.get("username")
            password = request.form.get("password")

            if not username or not password:
                return "Fill all fields"

            if role == "student":
                students[username] = {
                    "name": request.form.get("fullname"),
                    "password": password,
                    "marks": {}
                }

            elif role == "parent":
                child = request.form.get("child")

                if not child:
                    return "Enter child username"

                if child not in students:
                    return "Create student first"

                parents[username] = {
                    "password": password,
                    "child": child
                }

            elif role == "teacher":
                teachers[username] = {
                    "password": password,
                    "name": request.form.get("fullname"),
                    "subject": request.form.get("subject")
                }

            sync()
            return redirect("/login")

        except Exception as e:
            print("SIGNUP ERROR:", e)
            return "Signup crashed"

    return render_template("signup.html")

# ---------------- DASHBOARDS ----------------

@app.route("/teacher")
def teacher():
    return render_template("teacher.html",
                           students=students,
                           subjects=subjects,
                           weeks=weeks,
                           ranking=get_ranking())

@app.route("/head")
def head():
    return render_template("head.html", ranking=get_ranking())

@app.route("/student/<id>")
def student(id):
    if id not in students:
        return "Student not found"
    sync()
    return render_template("student.html",
                           student=students[id],
                           subjects=subjects,
                           weeks=weeks)

@app.route("/parent/<id>")
def parent(id):
    if id not in students:
        return "Student not found"
    sync()
    return render_template("parent.html",
                           student=students[id],
                           subjects=subjects,
                           weeks=weeks)

# ---------------- ACTIONS ----------------

@app.route("/add_week", methods=["POST"])
def add_week():
    w = request.form.get("week")
    if w and w not in weeks:
        weeks.append(w)
    sync()
    return redirect("/teacher")

@app.route("/upload", methods=["POST"])
def upload():
    try:
        sync()
        st = request.form.get("student")
        s = request.form.get("subject")
        w = request.form.get("week")
        m = request.form.get("mark")

        if not st or not s or not w or not m:
            return redirect("/teacher")

        try:
            mark_val = int(m)
            if not (0 <= mark_val <= 100):
                return "Mark must be between 0 and 100"
            students[st]["marks"][s][w] = mark_val
        except ValueError:
            return "Mark must be a number"

        return redirect("/teacher")

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return "Error uploading mark"

@app.route("/logout")
def logout():
    return redirect("/")

# ---------------- RUN ----------------

if __name__ == "__main__":
    sync()
    app.run(host="0.0.0.0", port=5000, debug=False)
