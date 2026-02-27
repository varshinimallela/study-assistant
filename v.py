from flask import Flask, request, jsonify, render_template_string
import datetime
import sqlite3

# Optional AI
try:
    import openai
    openai.api_key = "YOUR_OPENAI_KEY"
except:
    openai = None

app = Flask(__name__)

# ---------------- DATABASE ----------------
conn = sqlite3.connect("study.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS sessions(
id INTEGER PRIMARY KEY AUTOINCREMENT,
subject TEXT,
minutes INTEGER,
date TEXT
)
""")

conn.commit()

# ---------------- AI FUNCTIONS ----------------
def ask_ai(prompt):

    if openai:
        try:
            res = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role":"user","content":prompt}]
            )
            return res.choices[0].message.content
        except:
            pass

    return "AI response unavailable. But keep studying, you're doing great!"

def summarize_notes(text):
    prompt = f"Summarize these notes for studying:\n{text}"
    return ask_ai(prompt)

def generate_quiz(topic):
    prompt = f"Create 5 short quiz questions about {topic}."
    return ask_ai(prompt)

# ---------------- HTML UI ----------------
HTML = """
<!DOCTYPE html>
<html>
<head>
<title>AI Study Assistant</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>

body{
font-family:Arial;
background:#f3f6ff;
display:flex;
flex-direction:column;
align-items:center;
}

h1{
margin-top:20px;
}

.container{
width:380px;
background:white;
padding:20px;
border-radius:10px;
box-shadow:0 10px 25px rgba(0,0,0,0.1);
margin-top:15px;
}

textarea,input{
width:100%;
padding:10px;
margin-top:8px;
border:1px solid #ddd;
border-radius:5px;
}

button{
margin-top:10px;
padding:10px;
border:none;
background:#4a6cff;
color:white;
border-radius:5px;
cursor:pointer;
}

.chat{
height:200px;
overflow:auto;
background:#fafafa;
padding:10px;
border-radius:5px;
}

.msg{
margin:6px 0;
}

.user{
color:#4a6cff;
}

.bot{
color:#222;
}

</style>
</head>

<body>

<h1>📚 AI Study Assistant</h1>

<div class="container">

<h3>Ask Study Doubt</h3>

<div class="chat" id="chat"></div>

<input id="question" placeholder="Ask anything...">
<button onclick="ask()">Ask AI</button>

</div>

<div class="container">

<h3>Notes Summarizer</h3>

<textarea id="notes" rows="4"></textarea>
<button onclick="summarize()">Summarize</button>

<div id="summary"></div>

</div>

<div class="container">

<h3>Quiz Generator</h3>

<input id="topic" placeholder="Topic name">
<button onclick="quiz()">Generate Quiz</button>

<div id="quiz"></div>

</div>

<div class="container">

<h3>Pomodoro Timer</h3>

<div id="timer">25:00</div>

<button onclick="start()">Start</button>

</div>

<div class="container">

<h3>Log Study Session</h3>

<input id="subject" placeholder="Subject">
<input id="minutes" placeholder="Minutes">
<button onclick="log()">Save</button>

</div>

<div class="container">

<h3>Study Analytics</h3>

<canvas id="chart"></canvas>

<button onclick="loadChart()">Load Chart</button>

</div>

<script>

function add(text,cls){

let div=document.createElement("div")
div.className="msg "+cls
div.innerText=text
document.getElementById("chat").appendChild(div)

}

function ask(){

let q=document.getElementById("question").value

add(q,"user")

fetch("/ask",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({q:q})
})
.then(r=>r.json())
.then(d=>{
add(d.reply,"bot")
})

}

function summarize(){

fetch("/summarize",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({text:notes.value})
})
.then(r=>r.json())
.then(d=>{
summary.innerText=d.reply
})

}

function quiz(){

fetch("/quiz",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({topic:topic.value})
})
.then(r=>r.json())
.then(d=>{
quiz.innerText=d.reply
})

}

let time=1500
let interval

function start(){

interval=setInterval(()=>{

time--

let m=Math.floor(time/60)
let s=time%60

timer.innerText=m+":"+(s<10?"0"+s:s)

if(time<=0) clearInterval(interval)

},1000)

}

function log(){

fetch("/log",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({
subject:subject.value,
minutes:minutes.value
})
})

alert("Saved")

}

function loadChart(){

fetch("/data")
.then(r=>r.json())
.then(d=>{

new Chart(document.getElementById("chart"),{
type:"bar",
data:{
labels:d.labels,
datasets:[{label:"Minutes Studied",data:d.values}]
}
})

})

}

</script>

</body>
</html>
"""

# ---------------- ROUTES ----------------
@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/ask", methods=["POST"])
def ask():
    q = request.json["q"]
    return jsonify({"reply": ask_ai(q)})

@app.route("/summarize", methods=["POST"])
def summarize():
    text = request.json["text"]
    return jsonify({"reply": summarize_notes(text)})

@app.route("/quiz", methods=["POST"])
def quiz():
    topic = request.json["topic"]
    return jsonify({"reply": generate_quiz(topic)})

@app.route("/log", methods=["POST"])
def log():
    subject = request.json["subject"]
    minutes = request.json["minutes"]

    cur.execute(
        "INSERT INTO sessions(subject,minutes,date) VALUES(?,?,?)",
        (subject, minutes, str(datetime.date.today()))
    )
    conn.commit()

    return jsonify({"status":"ok"})

@app.route("/data")
def data():

    cur.execute("SELECT subject,SUM(minutes) FROM sessions GROUP BY subject")
    rows = cur.fetchall()

    labels=[r[0] for r in rows]
    values=[r[1] for r in rows]

    return jsonify({"labels":labels,"values":values})

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
