from flask import Flask, render_template, redirect, jsonify, json, url_for, request, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from dotenv import load_dotenv
import requests
from datetime import datetime, date, timedelta
from sqlalchemy import func
load_dotenv()

app = Flask(__name__)
file = os.path.dirname(__file__)
address = os.path.join(file, "dev9_db.sqlite")

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{address}"
db = SQLAlchemy(app)

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")

app.secret_key = "egyerigyhw9efywegwerjwegwoyhwgwr3gwe5g2y6iyhergeru"


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(60), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())
    xp = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    coin = db.Column(db.Integer, default=0)
    quests = db.relationship("User_Quest", back_populates="user")
    nickname=db.Column(db.String(50),unique=True)
    streak = db.Column(db.Integer, default=0)
    last_completed_date = db.Column(db.Date)
    github_username = db.Column(db.String(100), nullable=True)
    github_access_token = db.Column(db.String(255), nullable=True)
    github_repo = db.Column(db.String(200), nullable=True)


class GitHub_Contribution(db.Model):
    __tablename__ = "github_contributions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    commit_sha = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.now()
    )

    xp_earned = db.Column(
        db.Integer,
        default=50
    )
    commit_message = db.Column(db.String(500), nullable=True)

    commit_url = db.Column(db.String(300), nullable=True)
    commit_date = db.Column(db.Date, nullable=True)

class Quest(db.Model):
    __tablename__ = "quests"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    xp_reward = db.Column(db.Integer, default=0)
    coin_reward = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=db.func.now())
    users = db.relationship("User_Quest", back_populates="quest")
    repeatable = db.Column(db.Boolean, default=False)
    icon = db.Column(db.String(10))
    difficulty = db.Column(db.String(20))


class User_Quest(db.Model):
    __tablename__ = "User_Quests"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    quest_id = db.Column(
        db.Integer,
        db.ForeignKey("quests.id"),
        nullable=False,
    )

    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)

    user = db.relationship("User", back_populates="quests")
    quest = db.relationship("Quest", back_populates="users")


class Achievement(db.Model):
    __tablename__ = "achievements"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    xp_reward = db.Column(db.Integer, default=0)
    icon = db.Column(db.String(100))


with app.app_context():
    db.create_all()

# -----------------data base creation ----------------------------------------
def update_level(user):

    user.level = (user.xp // 100) + 1


@app.route("/")
def landing():
    username=session.get("username")
    return render_template("landing.html",username=username)



@app.errorhandler(404)
def error(e):
    return render_template("error_404.html"), 404


@app.route("/login", methods=["POST", "GET"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        if user is None or not check_password_hash(user.password, password):
            return render_template("login.html", error="Invalid username or password.")
        session["user_id"] = user.id
        session["username"] = user.username

        
        return redirect("user_dashboard")

    return render_template("login.html")


@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "POST":
        try:
            username = request.form["username"].strip().lower()
            password = request.form["password"].strip()
            email = request.form["email"].strip()
            nickname=request.form["nickname"].strip()
            hashpass = generate_password_hash(password)
            user = User(username=username,
                        password=hashpass,
                        email=email,
                        nickname=nickname)
            existing_user=User.query.filter_by(username=username).first()
            if existing_user:
                return render_template("sign_in.html",error="username is already taken or the email is already used")
            db.session.add(user)
            db.session.commit()
            return render_template("success.html")
        except IntegrityError as e:
            db.session.rollback()
            print(e)
            return str(e)
    return render_template("sign_in.html")


@app.route("/logout")
def log_out():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/user_dashboard")
def user_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    
    github_contributions = GitHub_Contribution.query.filter_by(
        user_id=user.id
    ).order_by(
        GitHub_Contribution.created_at.desc()
    ).limit(5).all()

    
    completed_count = User_Quest.query.filter_by(
        user_id=user.id,
        completed=True
    ).count()

    
    recent_quests = Quest.query.order_by(
        Quest.created_at.desc()
    ).limit(3).all()

    
    daily_commits = db.session.query(
        GitHub_Contribution.commit_date,
        func.count(GitHub_Contribution.id)
    ).filter(
        GitHub_Contribution.user_id == user.id
    ).group_by(
        GitHub_Contribution.commit_date
    ).all()
    today = date.today()


    start_of_week = today - timedelta(days=today.weekday())


    end_of_week = start_of_week + timedelta(days=6)

    weekly_commits = GitHub_Contribution.query.filter(
        GitHub_Contribution.user_id == user.id,
        GitHub_Contribution.commit_date >= start_of_week,
        GitHub_Contribution.commit_date <= end_of_week
    ).count()

    
    contribution_counts = {}

    for commit_date, count in daily_commits:
        contribution_counts[commit_date] = count

   
    today = date.today()
    start_date = today - timedelta(days=364)

    contribution_grid = []

    for i in range(365):

        current_date = start_date + timedelta(days=i)

        count = contribution_counts.get(current_date, 0)

        contribution_grid.append({
            "date": current_date,
            "count": count
        })

    return render_template(
        "user_dashboard.html",
        user=user,
        completed_count=completed_count,
        recent_quests=recent_quests,
        github_contributions=github_contributions,
        daily_commits=daily_commits,
        contribution_grid=contribution_grid,
        weekly_commits=weekly_commits
    )




@app.route("/add_quest",methods=["POST","GET"])
def add_quest():
    user = User.query.get(session["user_id"])
    
    if request.method=="POST":
        difficulty = request.form["difficulty"]
        repeatable = request.form.get("repeatable") == "1"
        title=request.form["title"]
        xp=int(request.form["xp"])
        coin=int(request.form["coin"])
        description=request.form["description"]
        icon = request.form["icon"]
        quest = Quest(
            title=title,
            description=description,
            xp_reward=xp,
            coin_reward=coin,
            icon=icon,
            difficulty=difficulty,
            repeatable=repeatable
        )
        
        
        

        db.session.add(quest)
        db.session.commit()
        return redirect(url_for("add_quest"))
    last_quest = Quest.query.order_by(Quest.created_at.desc()).first()
    return render_template("add_quest.html",user=user, last_quest=last_quest)
    
@app.route("/contact_us")
def contact_us():
    username=session.get("username")
    return render_template("contact_us.html",username=username)
@app.route("/quests", methods=["POST", "GET"])
def quests():
    
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        username = request.form["username"].strip().lower()
        password = request.form["password"].strip()
        email = request.form["email"].strip()
        nickname = request.form["nickname"].strip()

        hashpass = generate_password_hash(password)

        user = User(
            username=username,
            password=hashpass,
            email=email,
            nickname=nickname
        )

        quests = Quest.query.all()

        completed_ids = {
            uq.quest_id
            for uq in User_Quest.query.filter_by(
                user_id=user.id,
                completed=True
            ).all()
        }

        return render_template(
            "quests.html",
            quests=quests,
            user=user,
            completed_ids=completed_ids
        )

    quests = Quest.query.all()
    user = User.query.get(session["user_id"])

    completed_ids = {
        uq.quest_id
        for uq in User_Quest.query.filter_by(
            user_id=user.id,
            completed=True
        ).all()
    }

    return render_template(
        "quests.html",
        quests=quests,
        user=user,
        completed_ids=completed_ids,
        completed_quests=completed_quests
    )

@app.route("/completed")
def completed():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    completed_quests = User_Quest.query.filter_by(
        user_id=user.id,
        completed=True
    ).all()

    return render_template(
        "completed.html",
        user=user,
        completed_quests=completed_quests
    )

@app.route("/completed_quests/<int:quest_id>")
def completed_quests(quest_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    quest = Quest.query.get_or_404(quest_id)
    user_quest = User_Quest.query.filter_by(
    user_id=user.id,
    quest_id=quest.id
    ).first()

    if user_quest and user_quest.completed:
        return redirect(url_for("quests"))
    
    if not user_quest:
        user_quest = User_Quest(
            user_id=user.id,
            quest_id=quest.id
        )
        db.session.add(user_quest)
        

    user_quest.completed = True
    user_quest.completed_at = datetime.utcnow()
    user.xp += quest.xp_reward
    user.coin += quest.coin_reward
    db.session.commit()
    from datetime import date, timedelta

    today = date.today()

    if user.last_completed_date is None:
        user.streak = 1

    elif user.last_completed_date == today:
        
        pass

    elif user.last_completed_date == today - timedelta(days=1):
        
        user.streak += 1

    else:
        
        user.streak = 1

    user.last_completed_date = today
    db.session.commit()

    return redirect(url_for("quests"))





@app.route("/quest/edit/<int:quest_id>", methods=["GET", "POST"])
def edit(quest_id):

    quest = Quest.query.get_or_404(quest_id)

    if request.method == "POST":

        quest.title = request.form["title"]
        quest.description = request.form["description"]
        quest.xp_reward = request.form["xp_reward"]
        quest.coin_reward = request.form["coin_reward"]

        db.session.commit()

        return redirect(url_for("quests"))

    return render_template(
        "edit.html",
        quest=quest
    )
@app.route("/quest/delete/<int:quest_id>",methods=["GET","POST"])
def delete(quest_id):
    quest=Quest.query.get_or_404(quest_id)
    db.session.delete(quest)
    db.session.commit()
    return redirect(url_for("quests"))

@app.route("/About_us")
def about_us():
     username=session.get("username")
     return render_template("about_us.html",username=username)


@app.route("/github/login")
def github_login():

    github_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        "&scope=repo"
    )

    return redirect(github_url)

@app.route("/github/callback")
def github_callback():

    code = request.args.get("code")

    
    response = requests.post(
        "https://github.com/login/oauth/access_token",
        data={
            "client_id": GITHUB_CLIENT_ID,
            "client_secret": GITHUB_CLIENT_SECRET,
            "code": code
        },
        headers={
            "Accept": "application/json"
        }
    )

    data = response.json()

    access_token = data["access_token"]

    
    github_response = requests.get(
        "https://api.github.com/user",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json"
        }
    )

    github_user = github_response.json()

    github_username = github_user["login"]

   
    user = User.query.get(session["user_id"])

  
    user.github_username = github_username
    user.github_access_token = access_token

    db.session.commit()

    return render_template("github_Acted.html",github_username=github_username)


@app.route("/quest/<int:quest_id>")
def quest_details(quest_id):

    quest = Quest.query.get_or_404(quest_id)

    return render_template(
        "details.html",
        quest=quest
    )

@app.route("/github/repos")
def github_repos():

    user = User.query.get(session["user_id"])

    response = requests.get(
        "https://api.github.com/user/repos",
        headers={
            "Authorization": f"Bearer {user.github_access_token}",
            "Accept": "application/vnd.github+json"
        }
    )

    repos = response.json()

    return render_template("github_repos.html", repos=repos)

@app.route("/github/select/<repo_name>")
def select_repo(repo_name):

    user = User.query.get(session["user_id"])

    user.github_repo = repo_name

    db.session.commit()

    return render_template(
        "repo_selected.html",
        repo_name=repo_name
    )

@app.route("/github/commits")
def github_commits():

    user = User.query.get(session["user_id"])

    response = requests.get(
        f"https://api.github.com/repos/{user.github_username}/{user.github_repo}/commits",
        headers={
            "Authorization": f"Bearer {user.github_access_token}",
            "Accept": "application/vnd.github+json"
        }
    )

    commits = response.json()

    my_commits = []

    for commit in commits:

        author = commit.get("author")

        if author and author.get("login") == user.github_username:

            my_commits.append(commit)

            sha = commit["sha"]

            existing_commit = GitHub_Contribution.query.filter_by(
                commit_sha=sha
            ).first()

            if existing_commit:
                continue

            commit_date = datetime.fromisoformat(
                commit["commit"]["author"]["date"].replace("Z", "+00:00")
            ).date()

            contribution = GitHub_Contribution(
                user_id=user.id,
                commit_sha=sha,
                commit_message=commit["commit"]["message"],
                commit_url=commit["html_url"],
                commit_date=commit_date,
                xp_earned=50
            )

            db.session.add(contribution)

            user.xp += 50
            update_level(user)

    db.session.commit()

    return render_template(
        "github_commits.html",
        commits=my_commits
    )
@app.route("/github/sync")
def github_sync():

    page = 1
    all_commits = []

    user = User.query.get(session["user_id"])

    while True:

        response = requests.get(
            f"https://api.github.com/repos/{user.github_username}/{user.github_repo}/commits",
            headers={
                "Authorization": f"Bearer {user.github_access_token}",
                "Accept": "application/vnd.github+json"
            },
            params={
                "per_page": 100,
                "page": page
            }
        )

        print("PAGE:", page)
        print("STATUS:", response.status_code)

        if response.status_code != 200:
            print("GITHUB ERROR:", response.json())
            break

        commits = response.json()

        if not isinstance(commits, list):
            print("Unexpected GitHub response:", commits)
            break

        if not commits:
            break

        all_commits.extend(commits)

        if len(commits) < 100:
            break

        page += 1

    # Process commits AFTER downloading all pages

    for commit in all_commits:

        author = commit.get("author")

        if not author:
            continue

        if author.get("login") != user.github_username:
            continue

        sha = commit["sha"]

        existing_commit = GitHub_Contribution.query.filter_by(
            commit_sha=sha
        ).first()

        if existing_commit:
            continue

        commit_date = datetime.fromisoformat(
            commit["commit"]["author"]["date"].replace("Z", "+00:00")
        ).date()

        contribution = GitHub_Contribution(
            user_id=user.id,
            commit_sha=sha,
            xp_earned=50,
            commit_message=commit["commit"]["message"],
            commit_url=commit["html_url"],
            commit_date=commit_date
        )

        db.session.add(contribution)

        user.xp += 50

    update_level(user)

    db.session.commit()

    return redirect(url_for("user_dashboard"))

if __name__ == ("__main__"):
    app.run(debug=True)
