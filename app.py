import streamlit as st
import sqlite3
from passlib.hash import pbkdf2_sha256
import pdfplumber
import google.generativeai as genai

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- SUPER COLORFUL UI ----------------
st.markdown("""
<style>

/* Animated Gradient Background */
.stApp {
    background: linear-gradient(-45deg, 
        #ff00cc, 
        #333399, 
        #00f2fe, 
        #f7971e, 
        #ff512f);
    background-size: 400% 400%;
    animation: gradientMove 18s ease infinite;
    color: white;
}

@keyframes gradientMove {
    0% {background-position: 0% 50%;}
    50% {background-position: 100% 50%;}
    100% {background-position: 0% 50%;}
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: rgba(0,0,0,0.6);
    border-right: 3px solid white;
}

/* Glass Card */
.glass-card {
    background: rgba(255,255,255,0.15);
    backdrop-filter: blur(15px);
    border-radius: 20px;
    padding: 25px;
    margin-bottom: 25px;
    border: 2px solid rgba(255,255,255,0.4);
    box-shadow: 0 10px 40px rgba(0,0,0,0.5);
}

/* Buttons */
.stButton>button {
    background: linear-gradient(45deg, #00f2fe, #4facfe);
    color: black;
    border-radius: 12px;
    padding: 0.6em 1.5em;
    font-weight: bold;
    border: none;
    transition: 0.3s;
}
.stButton>button:hover {
    transform: scale(1.07);
    box-shadow: 0 0 20px #00f2fe;
}

/* Skill Badge */
.skill-badge {
    display: inline-block;
    background: linear-gradient(45deg, #ff512f, #dd2476);
    padding: 8px 16px;
    margin: 6px;
    border-radius: 25px;
    font-size: 14px;
    color: white;
    font-weight: 600;
}

footer {visibility: hidden;}

</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            resume_text TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_name" not in st.session_state:
    st.session_state.user_name = ""
if "user_email" not in st.session_state:
    st.session_state.user_email = ""

# ---------------- AUTH FUNCTIONS ----------------
def register_user(name, email, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    hashed = pbkdf2_sha256.hash(password)
    try:
        cursor.execute(
            "INSERT INTO users (name,email,password) VALUES (?,?,?)",
            (name,email,hashed)
        )
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False

def login_user(email,password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT name,password FROM users WHERE email=?",(email,))
    user = cursor.fetchone()
    conn.close()
    if user:
        name,stored = user
        if pbkdf2_sha256.verify(password,stored):
            return name
    return None

def save_resume(email,text):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM resumes WHERE user_email=?",(email,))
    cursor.execute("INSERT INTO resumes (user_email,resume_text) VALUES (?,?)",
                   (email,text))
    conn.commit()
    conn.close()

def load_resume(email):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT resume_text FROM resumes WHERE user_email=?",(email,))
    data = cursor.fetchone()
    conn.close()
    return data[0] if data else ""

# ---------------- JOB DATABASE ----------------
def get_jobs():
    return [
        {"title":"Python Developer","company":"Tech Solutions","skills":["Python","SQL","APIs"]},
        {"title":"Data Analyst","company":"DataCorp","skills":["SQL","Data Analysis","Excel"]},
        {"title":"ML Engineer","company":"AI Labs","skills":["Python","Machine Learning","TensorFlow"]},
    ]

def match_jobs(user_skills):
    jobs = get_jobs()
    matched = []
    for job in jobs:
        count = 0
        for skill in job["skills"]:
            if skill.lower() in [s.lower() for s in user_skills]:
                count += 1
        if count > 0:
            percent = int((count/len(job["skills"]))*100)
            job["match"] = percent
            matched.append(job)
    return matched

# ---------------- HEADER ----------------
st.markdown("""
<div style='text-align:center;padding:40px'>
<h1 style='font-size:60px;'>🚀 AI Resume Analyzer</h1>
<p style='font-size:24px;'>Make Your Resume Stand Out in Seconds</p>
</div>
""",unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------
st.sidebar.title("🔮 Navigation")
choice = st.sidebar.radio(
    "Menu",
    ["Login","Register"] if not st.session_state.logged_in
    else ["Resume Analysis","Logout"]
)

# ---------------- REGISTER ----------------
if choice=="Register":
    st.markdown("<div class='glass-card'>",unsafe_allow_html=True)
    st.subheader("Create Account")
    name=st.text_input("Full Name")
    email=st.text_input("Email")
    password=st.text_input("Password",type="password")

    if st.button("Register"):
        if register_user(name,email,password):
            st.success("Account created successfully!")
        else:
            st.error("Email already exists.")
    st.markdown("</div>",unsafe_allow_html=True)

# ---------------- LOGIN ----------------
elif choice=="Login":
    st.markdown("<div class='glass-card'>",unsafe_allow_html=True)
    st.subheader("Login")
    email=st.text_input("Email")
    password=st.text_input("Password",type="password")

    if st.button("Login"):
        user=login_user(email,password)
        if user:
            st.session_state.logged_in=True
            st.session_state.user_name=user
            st.session_state.user_email=email
            st.success(f"Welcome {user} 🎉")
            st.rerun()
        else:
            st.error("Invalid credentials")
    st.markdown("</div>",unsafe_allow_html=True)

# ---------------- LOGOUT ----------------
elif choice=="Logout":
    st.session_state.logged_in=False
    st.session_state.user_name=""
    st.session_state.user_email=""
    st.success("Logged out successfully")
    st.rerun()

# ---------------- RESUME ANALYSIS ----------------
elif choice=="Resume Analysis":

    st.subheader(f"Welcome, {st.session_state.user_name} 👋")

    uploaded_file = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
    text = load_resume(st.session_state.user_email)

    if uploaded_file:
        with pdfplumber.open(uploaded_file) as pdf:
            text=""
            for page in pdf.pages:
                content=page.extract_text()
                if content:
                    text+=content
        save_resume(st.session_state.user_email,text)
        st.success("Resume uploaded and saved!")

    if text:
        st.markdown("### 📊 Resume Statistics")
        st.write("Characters:",len(text))
        st.write("Words:",len(text.split()))

        with st.expander("Resume Preview"):
            st.write(text[:2000]+"...")

        st.markdown("---")
        st.subheader("🤖 AI Skill Extraction")

        api_key = st.text_input("Enter Gemini API Key",type="password")

        if api_key:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.5-flash")

            if st.button("Analyze Resume"):

                prompt=f"""
                Extract all technical and soft skills from this resume.
                Return only comma-separated skills.

                Resume:
                {text}
                """

                response=model.generate_content(prompt)
                ai_skills=[s.strip() for s in response.text.split(",") if s.strip()]

                st.success("Skills Extracted!")

                for skill in ai_skills:
                    st.markdown(f"<span class='skill-badge'>{skill}</span>",
                                unsafe_allow_html=True)

                # ---------------- JOB MATCH ----------------
                st.markdown("---")
                st.subheader("🔔 Job Matches")
                matches=match_jobs(ai_skills)

                if matches:
                    for job in matches:
                        st.toast(f"{job['title']} Match: {job['match']}% 🎉")
                        st.success(f"""
{job['title']} at {job['company']}
Match: {job['match']}%
Required Skills: {', '.join(job['skills'])}
""")
                else:
                    st.info("No matching jobs found.")

                # ---------------- MISSING SKILLS ----------------
                job_skills=["Python","SQL","Machine Learning","Communication","Data Analysis"]

                missing=[skill for skill in job_skills
                         if skill.lower() not in [s.lower() for s in ai_skills]]

                st.markdown("---")
                st.subheader("📚 Skills to Improve")

                if missing:
                    for skill in missing:
                        link=skill.replace(" ","-")
                        st.markdown(f"- {skill} → https://roadmap.sh/{link}")
                else:
                    st.success("You already have all required skills!")

                # ---------------- AI GUIDANCE ----------------
                if missing:
                    if st.button("Get AI Career Guidance"):

                        guide_prompt=f"""
Resume:
{text}

Missing Skills:
{', '.join(missing)}

Provide:
- Resume improvements
- Learning roadmap
- Project ideas
- Career advice
"""

                        guide=model.generate_content(guide_prompt)

                        st.markdown("---")
                        st.subheader("🚀 AI Career Guidance")
                        st.write(guide.text)

st.markdown("---")
st.markdown("Developed using Streamlit + SQLite + Gemini AI")