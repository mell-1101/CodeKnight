from flask import Flask,render_template,redirect,jsonify,json
from flask_sqlalchemy import SQLAlchemy
import os



app=Flask(__name__)
file=os.path.dirname(__file__)
address=os.path.join(file , "dev_db.sqlite")

app.config["SQLALCHEMY_DATABASE_URI"]= f"sqlite:///{address}"
db=SQLAlchemy(app)




class User(db.Model):
         __tablename__ = "users"
         id=db.Column(db.Integer,primary_key=True )
         username=db.Column(db.String(50) , unique=True,nullable=False)
         password=db.Column(db.String(120),nullable=False)
         email=db.Column(db.String(60),nullable=False)
         created_at=db.Column(db.DateTime,default=db.func.now())
         xp=db.Column(db.Integer)
         level=db.Column(db.Integer)
         coin=db.Column(db.Integer)
         quests = db.relationship("UserQuest", back_populates="user")


class Quest(db.Model):
      __tablename__ = "quests"
      id=db.Column(db.Integer,primary_key=True)
      title=db.Column(db.String(50),nullable=False)
      description=db.Column(db.Text)
      xp_reward=db.Column(db.Integer,default=0)
      coin_reward=db.Column(db.Integer,default=0)
      created_at=db.Column(db.DateTime,default=db.func.now())
      users = db.relationship("UserQuest", back_populates="quest")



class User_Quest(db.Model):
      __tablename__ = "user_quests"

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
      id=db.Column(db.Integer,primary_key=True)
      name = db.Column(db.String(100), nullable=False)
      description=db.Column(db.Text)
      xp_reward = db.Column(db.Integer, default=0)
      icon = db.Column(db.String(100))
      
with app.app_context():
    db.create_all()

#-----------------data base creation ----------------------------------------
      
      
      
         



@app.route("/")
def landing():
    return render_template("landing.html")
    
@app.errorhandler(404)
def error():
       return render_template("error_404.html")

@app.route("/login")
def login():
      return render_template("login.html")

@app.route("/register")
def register():
      pass






if __name__==("__main__"):
    app.run(debug=True)
