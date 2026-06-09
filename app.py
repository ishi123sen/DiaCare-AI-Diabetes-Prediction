"""
DiaCare - AI Diabetes Prediction System
Main Flask Application
"""

from flask import Flask, request, jsonify, render_template, redirect, url_for, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import pickle, numpy as np, sqlite3, os, io
from datetime import datetime
from functools import wraps
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.units import cm

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "diacare_secret_key_2026")

# ── Load ML Model & Scaler ───────────────────
model = pickle.load(open("diabetes_model.pkl", "rb"))
scaler = pickle.load(open("scaler.pkl", "rb"))

# ── Database Setup ────────────────────────────
def get_db():
    conn = sqlite3.connect("diacare.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        pregnancies REAL, glucose REAL, blood_pressure REAL, skin_thickness REAL,
        insulin REAL, bmi REAL, dpf REAL, age REAL,
        risk_percent REAL, confidence REAL, risk_category TEXT, result TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT NOT NULL, subject TEXT, message TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit(); conn.close()

init_db()

# ── Login Required Decorator ─────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

# ── Helper: Risk Calculation ─────────────────
def get_risk_details(probability):
    risk_percent = round(probability * 100, 1)
    confidence = round(max(probability, 1 - probability) * 100, 1)
    if risk_percent < 30:   category = "Low"
    elif risk_percent < 60: category = "Moderate"
    else:                   category = "High"
    return risk_percent, category, confidence

def get_recommendations(category):
    recs = {
        "Low": {
            "general": ["Maintain a healthy diet", "Exercise regularly (30 min/day)", "Drink sufficient water (8 glasses/day)", "Get annual health check-ups"],
            "foods_eat": ["Green leafy vegetables", "Whole grains (oats, brown rice)", "Fresh fruits in moderation", "Lean proteins (fish, chicken)", "Nuts and seeds"],
            "foods_avoid": ["Sugary beverages (soda, juice)", "Refined carbohydrates (white bread)", "Excess sweets and candy", "Deep fried foods", "Processed snacks"],
        },
        "Moderate": {
            "general": ["Monitor blood sugar regularly", "Reduce sugar and carb intake", "Increase physical activity", "Consult a doctor if symptoms persist", "Maintain healthy body weight"],
            "foods_eat": ["Non-starchy vegetables (broccoli, spinach)", "Whole grain cereals", "Legumes (lentils, chickpeas)", "Low-fat dairy products", "Berries and citrus fruits"],
            "foods_avoid": ["White rice and white bread", "Sugary desserts and pastries", "Fruit juices (high sugar)", "Fast food and takeaways", "Alcohol and carbonated drinks"],
        },
        "High": {
            "general": ["Immediate medical consultation recommended", "Blood sugar monitoring daily", "Follow physician guidance strictly", "Strict dietary changes needed", "Regular HbA1c testing required"],
            "foods_eat": ["Low-glycemic vegetables (cauliflower, zucchini)", "High-fiber foods (beans, lentils)", "Healthy fats (avocado, olive oil)", "Protein-rich foods (eggs, tofu)", "Bitter gourd (karela)"],
            "foods_avoid": ["All sugary foods and drinks", "White rice, bread, and pasta", "Tropical fruits (mango, banana)", "Processed and packaged foods", "Trans fats and saturated fats"],
        }
    }
    return recs.get(category, recs["Low"])

# ── Page Routes ───────────────────────────────
@app.route("/")
def home():
    user = None
    if "user_id" in session:
        conn = get_db(); user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone(); conn.close()
    return render_template("index.html", user=user)

@app.route("/predict")
@login_required
def predict_page():
    conn = get_db(); user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone(); conn.close()
    return render_template("predict.html", user=user)

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    predictions = conn.execute("SELECT * FROM predictions WHERE user_id=? ORDER BY created_at DESC LIMIT 10", (session["user_id"],)).fetchall()
    count = conn.execute("SELECT COUNT(*) as cnt FROM predictions WHERE user_id=?", (session["user_id"],)).fetchone()["cnt"]
    conn.close()
    return render_template("dashboard.html", user=user, predictions=predictions, pred_count=count)

@app.route("/about")
def about():
    user = None
    if "user_id" in session:
        conn = get_db(); user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone(); conn.close()
    return render_template("about.html", user=user)

@app.route("/contact", methods=["GET", "POST"])
def contact():
    user = None
    if "user_id" in session:
        conn = get_db(); user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone(); conn.close()
    success = False
    if request.method == "POST":
        name = request.form.get("name","").strip(); email = request.form.get("email","").strip()
        subject = request.form.get("subject","").strip(); message = request.form.get("message","").strip()
        if name and email and message:
            conn = get_db(); conn.execute("INSERT INTO messages (name,email,subject,message) VALUES (?,?,?,?)", (name,email,subject,message)); conn.commit(); conn.close(); success = True
    return render_template("contact.html", user=user, success=success)

# ── Auth Routes ───────────────────────────────
@app.route("/signup", methods=["GET","POST"])
def signup():
    if "user_id" in session: return redirect(url_for("home"))
    error = None
    if request.method == "POST":
        name = request.form.get("name","").strip(); email = request.form.get("email","").strip().lower()
        password = request.form.get("password",""); confirm = request.form.get("confirm","")
        if not name or not email or not password: error = "All fields are required."
        elif password != confirm: error = "Passwords do not match."
        elif len(password) < 6: error = "Password must be at least 6 characters."
        else:
            conn = get_db()
            if conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
                error = "Email already registered. Please login."; conn.close()
            else:
                hashed = generate_password_hash(password)
                conn.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)", (name,email,hashed)); conn.commit()
                user_id = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]; conn.close()
                session["user_id"] = user_id; session["user_name"] = name
                return redirect(url_for("home"))
    return render_template("signup.html", error=error)

@app.route("/login", methods=["GET","POST"])
def login():
    if "user_id" in session: return redirect(url_for("home"))
    error = None
    if request.method == "POST":
        email = request.form.get("email","").strip().lower(); password = request.form.get("password","")
        conn = get_db(); user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone(); conn.close()
        if not user or not check_password_hash(user["password"], password): error = "Invalid email or password."
        else:
            session["user_id"] = user["id"]; session["user_name"] = user["name"]
            return redirect(url_for("home"))
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

# ── Prediction API ────────────────────────────
@app.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    data = request.get_json()
    try:
        input_data = [float(data["pregnancies"]), float(data["glucose"]), float(data["bloodpressure"]),
                      float(data["skinthickness"]), float(data["insulin"]), float(data["bmi"]),
                      float(data["dpf"]), float(data["age"])]
    except (KeyError, ValueError):
        return jsonify({"error": "Invalid input data"}), 400

    scaled = scaler.transform(np.array(input_data).reshape(1, -1))
    prediction = model.predict(scaled)[0]
    try:    proba = model.predict_proba(scaled)[0][1]
    except: proba = 0.85 if prediction == 1 else 0.15

    risk_percent, category, confidence = get_risk_details(proba)
    recommendations = get_recommendations(category)
    result_label = "Diabetic" if prediction == 1 else "Not Diabetic"

    conn = get_db()
    cursor = conn.execute("""INSERT INTO predictions (user_id,pregnancies,glucose,blood_pressure,skin_thickness,
        insulin,bmi,dpf,age,risk_percent,confidence,risk_category,result) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (session["user_id"], *input_data, risk_percent, confidence, category, result_label))
    prediction_id = cursor.lastrowid; conn.commit(); conn.close()

    return jsonify({"result": result_label, "risk_percent": risk_percent, "confidence": confidence,
                    "category": category, "recommendations": recommendations, "prediction_id": prediction_id})

# ── PDF Report ────────────────────────────────
@app.route("/report/<int:pred_id>")
@login_required
def download_report(pred_id):
    conn = get_db()
    pred = conn.execute("SELECT p.*,u.name,u.email FROM predictions p JOIN users u ON p.user_id=u.id WHERE p.id=? AND p.user_id=?",
                        (pred_id, session["user_id"])).fetchone(); conn.close()
    if not pred: return "Report not found", 404

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet(); story = []

    story.append(Paragraph("DiaCare — Diabetes Risk Report",
        ParagraphStyle("t", parent=styles["Title"], fontSize=22, textColor=colors.HexColor("#003366"), spaceAfter=8)))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#00bfa6")))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y  %I:%M %p')}",
        ParagraphStyle("s", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#555555"))))
    story.append(Spacer(1, 0.6*cm))

    sec = ParagraphStyle("sec", parent=styles["Heading2"], fontSize=14, textColor=colors.HexColor("#003366"), spaceAfter=6)
    ts = TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8fdfc")),("FONTNAME",(0,0),(0,-1),"Helvetica-Bold"),
                     ("FONTSIZE",(0,0),(-1,-1),10),("ROWBACKGROUNDS",(0,0),(-1,-1),[colors.white,colors.HexColor("#f5fffe")]),
                     ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#00bfa6")),("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#ccf5f1")),
                     ("PADDING",(0,0),(-1,-1),8)])

    story.append(Paragraph("Patient Information", sec))
    t = Table([["Name",pred["name"]],["Email",pred["email"]],["Date",pred["created_at"][:10]]], colWidths=[5*cm,12*cm])
    t.setStyle(ts); story.append(t); story.append(Spacer(1, 0.6*cm))

    story.append(Paragraph("Prediction Result", sec))
    t2 = Table([["Result",pred["result"]],["Risk Percentage",f"{pred['risk_percent']}%"],
                ["Risk Category",pred["risk_category"]],["Confidence Score",f"{pred['confidence']}%"]], colWidths=[5*cm,12*cm])
    t2.setStyle(ts); story.append(t2); story.append(Spacer(1, 0.6*cm))

    story.append(Paragraph("Input Health Parameters", sec))
    params = [["Parameter","Value"],["Pregnancies",str(int(pred["pregnancies"]))],
              ["Glucose Level",f"{pred['glucose']} mg/dL"],["Blood Pressure",f"{pred['blood_pressure']} mmHg"],
              ["Skin Thickness",f"{pred['skin_thickness']} mm"],["Insulin",f"{pred['insulin']} μU/mL"],
              ["BMI",str(pred["bmi"])],["Diabetes Pedigree Function",str(pred["dpf"])],["Age",f"{int(pred['age'])} years"]]
    t3 = Table(params, colWidths=[8*cm,9*cm])
    t3.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#003366")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                             ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),10),
                             ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f5fffe")]),
                             ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#00bfa6")),("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#ccf5f1")),
                             ("PADDING",(0,0),(-1,-1),8)]))
    story.append(t3); story.append(Spacer(1, 0.6*cm))

    recs = get_recommendations(pred["risk_category"])
    story.append(Paragraph("Health Recommendations", sec))
    for tip in recs["general"]: story.append(Paragraph(f"• {tip}", styles["Normal"]))
    story.append(Spacer(1,0.3*cm))
    story.append(Paragraph("Diet: Foods to Eat", sec))
    for food in recs["foods_eat"]: story.append(Paragraph(f"✓ {food}", ParagraphStyle("g", parent=styles["Normal"], textColor=colors.HexColor("#27ae60"))))
    story.append(Spacer(1,0.3*cm))
    story.append(Paragraph("Diet: Foods to Avoid", sec))
    for food in recs["foods_avoid"]: story.append(Paragraph(f"✗ {food}", ParagraphStyle("r", parent=styles["Normal"], textColor=colors.HexColor("#e74c3c"))))

    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#00bfa6")))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph("Generated by DiaCare — AI Diabetes Prediction System | For informational purposes only. Consult a doctor.",
        ParagraphStyle("footer", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#888888"), alignment=1)))

    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f"DiaCare_Report_{pred_id}.pdf", mimetype="application/pdf")
if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
