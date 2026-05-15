from flask import Flask, render_template, request, redirect, session, flash, jsonify
from datetime import datetime
from model import db, User, Task, Review
from sqlalchemy import func

app = Flask(__name__)
app.secret_key = "your-secret-key-here"

# إعداد قاعدة البيانات
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(BASE_DIR, 'database.db')

print("📁 Database path:", db_path)  # 👈 هذا السطر مهم

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# ================== الصفحة الرئيسية ==================




from sqlalchemy import and_, func

@app.route("/")
def main():
    total_users = User.query.count()
    total_tasks = Task.query.count()
    completed_tasks = Task.query.filter_by(complete=True).count()

    avg_rating = db.session.query(func.avg(Review.rating)).scalar()

    # ✅ الاستعلام الصحيح
    reviews = Review.query.filter(
        and_(
            Review.comment.isnot(None),
            func.trim(Review.comment) != "",
            Review.rating.isnot(None),
            Review.rating > 0
        )
    ).order_by(Review.date.desc()).limit(12).all()

    return render_template("main .html",
        total_users=total_users,
        total_tasks=completed_tasks,
        avg_rating=round(avg_rating, 1) if avg_rating else 0,
        reviews=reviews
    )

    
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        language = request.form.get("language")
        

        # ✅ تحقق من الحقول الفارغة
        if not username or not password:
            flash("الرجاء تعبئة كل الحقول")
            return redirect("/register")

        # ✅ تحقق من طول الباسورد
        if len(password) < 8:
            flash("كلمة المرور لازم تكون 8 أحرف على الأقل")
            return redirect("/register")

        # ✅ تحقق من username (يكون unique)
        existing_user = User.query.filter_by(username=username).first()

        if existing_user:
            flash("اسم المستخدم مستخدم من قبل")
            return redirect("/register")

        # ✅ إنشاء المستخدم
        user = User(
            username=username,
            password=password,
            language=language
        )

        db.session.add(user)
        db.session.commit()

        flash("تم إنشاء الحساب بنجاح")
        return redirect("/login")

    return render_template("register.html")

# ================== تسجيل الدخول ==================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]


        # ✅ تحقق من طول الباسورد
        if len(password) < 8:
            flash("كلمة المرور لازم تكون 8 أحرف على الأقل")
            return redirect("/login")

        # ✅ تحقق من وجود المستخدم
        user = User.query.filter_by(username=username).first()

        if not user:
            flash("اسم المستخدم غير موجود")
            return redirect("/login")

        # ✅ تحقق من الباسورد
        if user.password != password:
            flash("كلمة المرور غلط")
            return redirect("/login")

        # ✅ تسجيل الدخول
        session["user_id"] = user.id
        session["username"] = user.username
        session["language"] = user.language

        if user.username == "admin":
            return redirect("/dashboard")

        return redirect("/tasks")

    return render_template("login.html")

# ================== المهام ==================
@app.route("/tasks", methods=["GET", "POST"])
def index():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        task_id = request.form.get("task_id")
        action = request.form.get("action")

        if task_id and action:
            task = Task.query.get(task_id)

            if task:
                if action == "done":
                    task.complete = not task.complete
                elif action == "delete":
                    db.session.delete(task)
                elif action == "edit":
                    return redirect(f"/edit/{task_id}")

                db.session.commit()
            return redirect("/tasks")

        task_name = request.form.get("task")
        deadline = request.form.get("deadline")

        if task_name:
            new_task = Task(
                title=task_name,
                deadline=deadline,
                user_id=session["user_id"],
                status="pending"
            )
            db.session.add(new_task)
            db.session.commit()

        return redirect("/tasks")

    tasks = Task.query.filter_by(user_id=session["user_id"]).all()
    today = datetime.today().date()

    for task in tasks:
        task.deadline_status = "none"
        if task.complete:
            continue
        if task.deadline:
            task_date = datetime.strptime(task.deadline, "%Y-%m-%d").date()
            days_left = (task_date - today).days
            if days_left <= 1:
                task.deadline_status = "red"
            elif days_left <= 3:
                task.deadline_status = "yellow"
            else:
                task.deadline_status = "green"

    user = User.query.get(session["user_id"])

    return render_template("index.html", tasks=tasks, today=today, user=user)

# ================== عمليات المهام ==================
@app.route("/done/<int:id>")
def done(id):
    task = Task.query.get(id)
    task.complete = True
    db.session.commit()
    return redirect("/tasks")

@app.route("/delete/<int:id>")
def delete(id):
    task = Task.query.get(id)
    db.session.delete(task)
    db.session.commit()
    return redirect("/tasks")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    task = Task.query.get(id)
    if request.method == "POST":
        title = request.form.get("task")
        deadline = request.form.get("deadline")

        if not title or not deadline:
            flash("لا تتركي الحقول فارغة")
            return redirect(f"/edit/{id}")

        task.title = title
        task.deadline = deadline
        db.session.commit()
        return redirect("/tasks")

    return render_template("edit.html", task=task)

@app.route("/toggle_status/<int:id>")
def toggle_status(id):
    task = Task.query.get(id)
    task.status = "pending" if task.status == "working" else "working"
    db.session.commit()
    return redirect("/tasks")

# ================== تسجيل خروج ==================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ================== لوحة التحكم ==================
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])
    if not user or user.username != "admin":
        flash("غير مصرح لك بالدخول")
        return redirect("/tasks")

    tasks = Task.query.all()

    total_tasks = len(tasks)
    done_tasks = len([t for t in tasks if t.complete])
    not_done_tasks = len([t for t in tasks if not t.complete])
    late_tasks = len([t for t in tasks if not t.complete and t.deadline])

    completion_rate = int((done_tasks / total_tasks) * 100) if total_tasks else 0

    return render_template("dashboard.html",
        total_tasks=total_tasks,
        done_tasks=done_tasks,
        not_done_tasks=not_done_tasks,
        late_tasks=late_tasks,
        completion_rate=completion_rate
    )
# ================== الآراء ==================
@app.route('/reviews')
def reviews():
    user = User.query.get(session.get("user_id"))
    all_reviews = Review.query.order_by(Review.rating.desc(), Review.date.desc()).all()
    avg = db.session.query(func.avg(Review.rating)).scalar()

    return render_template('reviews.html',
        username=user.username if user else "Guest",
        user=user,
        reviews=all_reviews,
        avg_rating=round(avg, 1) if avg else 0)

# ================== إضافة رأي ==================
@app.route('/add_review', methods=['POST'])
def add_review():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "يجب تسجيل الدخول أولاً"}), 401

    data = request.get_json()
    rating = data.get('rating')
    comment = data.get('comment')

    if not rating or rating < 1 or rating > 5:
        return jsonify({"error": "التقييم من 1 إلى 5"}), 400

    if not comment:
        return jsonify({"error": "اكتب تعليق"}), 400

    new_review = Review(
        user_id=user_id,
        rating=rating,
        comment=comment.strip()
    )

    db.session.add(new_review)
    db.session.commit()

    return jsonify({"success": True})

# ================== تشغيل ==================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)