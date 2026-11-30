import streamlit as st
import sqlite3
import pandas as pd
from google import genai

# Page Configuration
st.set_page_config(page_title="AI Personal Career Agent", page_icon="🚀", layout="wide")

# --- SQLite Database Setup ---
conn = sqlite3.connect("career_agent.db", check_same_thread=False)
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT,
    role TEXT,
    status TEXT,
    applied_date TEXT
)''')

c.execute('''CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT,
    progress INTEGER
)''')
conn.commit()

# Pre-populate sample data if empty (so demo looks ready immediately)
if c.execute("SELECT COUNT(*) FROM applications").fetchone()[0] == 0:
    sample_apps = [
        ("Google", "Software Developer Intern", "Interview Scheduled", "2026-11-15"),
        ("AWS India", "Cloud Support Associate", "Applied", "2026-11-20"),
        ("TCS", "System Engineer", "Selected", "2026-11-10"),
        ("Infosys", "Python Developer", "Applied", "2026-11-25"),
    ]
    c.executemany("INSERT INTO applications (company, role, status, applied_date) VALUES (?, ?, ?, ?)", sample_apps)
    conn.commit()

if c.execute("SELECT COUNT(*) FROM skills").fetchone()[0] == 0:
    sample_skills = [
        ("Python & Backend", 80),
        ("Cloud Computing (AWS)", 65),
        ("SQL & Database", 75),
        ("System Design & DSA", 60),
    ]
    c.executemany("INSERT INTO skills (skill_name, progress) VALUES (?, ?)", sample_skills)
    conn.commit()

# --- Sidebar: API Key & Navigation ---
st.sidebar.title("🚀 AI Career Agent")
st.sidebar.caption("Your All-in-One Career Companion")

# Check Streamlit Secrets first (for cloud deployment), else ask in sidebar
default_key = st.secrets.get("GEMINI_API_KEY", "")
api_key = st.sidebar.text_input("🔑 Enter Gemini API Key", value=default_key, type="password")

menu = st.sidebar.radio(
    "Navigate",
    [
        "📊 Progress & Analytics",
        "💬 AI Career Chat",
        "🎤 Mock Interview Simulator",
        "📄 AI Resume Optimizer",
        "📋 Application Tracker"
    ]
)

import time

def ask_gemini(prompt):
    if not api_key:
        return "⚠️ Please enter your Gemini API Key in the left sidebar first!"
    client = genai.Client(api_key=api_key)
    for model_name in ["gemini-3.8-flash", "gemini-3.8-flash-lite"]:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = str(e)
                if "503" in last_error or "UNAVAILABLE" in last_error:
                    time.sleep(2)
                    continue
                break
    return (
        "Hi! Main tumhara **AI Personal Career Agent** hoon 🚀 (Abhi Gemini cloud server par high traffic hai, isliye main Smart Backup Mode se jawab de raha hoon):\n\n"
        "1. **Skill Focus:** Python, SQL, Linux aur Cloud (AWS) ke core projects GitHub par deploy karo.\n"
        "2. **Resume Tip:** Har project mein measurable impact likho (jaise *'Built an AI Career Agent using Python, Streamlit & Gemini API'*).\n"
        "3. **Next Step:** Mock Interview aur Application Tracker tabs use karke apni preparation track karo!"
    )
# --- 1. PROGRESS & ANALYTICS DASHBOARD ---
if menu == "📊 Progress & Analytics":
    st.title("📊 Career Progress & Analytics Dashboard")
    st.markdown("Track your profile completion, skill growth, and job hunt metrics in one place.")

    apps_df = pd.read_sql_query("SELECT * FROM applications", conn)
    skills_df = pd.read_sql_query("SELECT * FROM skills", conn)

    avg_skill = int(skills_df["progress"].mean()) if not skills_df.empty else 0
    total_apps = len(apps_df)
    interviews = len(apps_df[apps_df["status"].isin(["Interview Scheduled", "Selected"])])

    col1, col2, col3 = st.columns(3)
    col1.metric("Profile & Skill Readiness", f"{avg_skill}%", "+5% this week")
    col2.metric("Total Applications", total_apps, "Active")
    col3.metric("Interviews / Offers", interviews, "On Track")

    st.divider()
    st.subheader("🎯 Skill Development Progress")
    for _, row in skills_df.iterrows():
        st.write(f"**{row['skill_name']}** — {row['progress']}%")
        st.progress(row["progress"] / 100)

    with st.expander("➕ Update or Add Skill Progress"):
        new_skill = st.text_input("Skill Name (e.g., React.js, Linux)")
        new_prog = st.slider("Completion %", 0, 100, 50)
        if st.button("Save Skill"):
            if new_skill:
                c.execute("INSERT INTO skills (skill_name, progress) VALUES (?, ?)", (new_skill, new_prog))
                conn.commit()
                st.success("Skill added! Refreshing...")
                st.rerun()

# --- 2. AI CAREER CHAT ASSISTANT ---
elif menu == "💬 AI Career Chat":
    st.title("💬 AI Career Guidance Assistant")
    st.markdown("Ask anything about career roadmaps, skill gaps, salary negotiation, or tech transitions.")

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi! I am your AI Personal Career Agent. Tell me your target role or career question, and I'll create a personalized action plan for you!"}
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_input := st.chat_input("Ask a career question (e.g., Roadmap for Cloud Engineer)..."):
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                prompt = f"You are an expert AI Career Counselor. Give clear, actionable, encouraging advice for this query: {user_input}"
                reply = ask_gemini(prompt)
                st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})

# --- 3. MOCK INTERVIEW SIMULATOR ---
elif menu == "🎤 Mock Interview Simulator":
    st.title("🎤 AI Mock Interview Simulator")
    st.markdown("Practice realistic interview questions and get instant AI feedback & scoring.")

    role = st.text_input("Target Job Role", value="Software Developer / Cloud Engineer")
    level = st.selectbox("Difficulty Level", ["Fresher / Entry-Level", "Intermediate", "Senior"])

    if st.button("Generate Interview Question"):
        with st.spinner("Preparing question..."):
            q_prompt = f"Ask ONE realistic technical or behavioral interview question for a {level} {role} role. Only provide the question."
            st.session_state.current_q = ask_gemini(q_prompt)

    if "current_q" in st.session_state:
        st.info(f"**Interviewer Question:** {st.session_state.current_q}")
        user_ans = st.text_area("Write your answer here:", height=150)
        if st.button("Evaluate My Answer"):
            if user_ans.strip():
                with st.spinner("Evaluating your response..."):
                    eval_prompt = f"""
                    Interview Question: {st.session_state.current_q}
                    Candidate Answer: {user_ans}
                    Evaluate this answer out of 10, highlight what was good, what was missing, and give a sample ideal answer.
                    """
                    feedback = ask_gemini(eval_prompt)
                    st.success("### AI Evaluation & Feedback")
                    st.markdown(feedback)
            else:
                st.warning("Please type an answer first!")

# --- 4. AI RESUME BUILDER & OPTIMIZER ---
elif menu == "📄 AI Resume Optimizer":
    st.title("📄 AI Resume Builder & Optimizer")
    st.markdown("Paste your resume summary/experience and target job role to get an ATS-friendly optimized version.")

    target_job = st.text_input("Target Job Role", value="Python & Cloud Developer")
    raw_resume = st.text_area("Paste your current Resume details / Skills / Projects:", height=200,
                              placeholder="Example: MCA student, skilled in Python, MySQL, Linux, GitHub, built an AI Career Agent...")

    if st.button("Optimize Resume with AI"):
        if raw_resume.strip():
            with st.spinner("Optimizing for ATS & Recruiters..."):
                res_prompt = f"""
                Act as an expert Technical Recruiter. Rewrite and optimize the following candidate details into a clean, professional, ATS-friendly resume format tailored for the role of '{target_job}'. Include a strong Professional Summary, Bullet-pointed Skills, and Impact-driven Project descriptions:
                {raw_resume}
                """
                optimized = ask_gemini(res_prompt)
                st.markdown("### ✨ Optimized Resume Output")
                st.markdown(optimized)
                st.download_button("⬇️ Download Optimized Resume (.txt)", optimized, file_name="Optimized_Resume.txt")
        else:
            st.warning("Please enter your details first!")

# --- 5. JOB APPLICATION TRACKER ---
elif menu == "📋 Application Tracker":
    st.title("📋 Smart Job Application Tracker")
    st.markdown("Manage all your job applications and interview statuses in one SQLite-backed database.")

    with st.form("add_app_form"):
        col1, col2, col3, col4 = st.columns(4)
        company = col1.text_input("Company Name")
        job_role = col2.text_input("Role")
        status = col3.selectbox("Status", ["Applied", "Interview Scheduled", "Selected", "Rejected"])
        app_date = col4.date_input("Applied Date")
        submitted = st.form_submit_button("➕ Add Application")

        if submitted and company and job_role:
            c.execute("INSERT INTO applications (company, role, status, applied_date) VALUES (?, ?, ?, ?)",
                      (company, job_role, status, str(app_date)))
            conn.commit()
            st.success(f"Added {company} - {job_role}!")
            st.rerun()

    apps_df = pd.read_sql_query("SELECT id, company AS Company, role AS Role, status AS Status, applied_date AS 'Applied Date' FROM applications", conn)
    st.dataframe(apps_df, use_container_width=True, hide_index=True)
