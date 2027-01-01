import csv
import io
from urllib.parse import urlencode, urlparse
import streamlit as st

st.set_page_config(page_title="Job Application Assistant", page_icon="💼", layout="wide")
st.title("💼 Job Application Assistant")
st.caption("Find jobs on Indeed and keep track of your applications.")
st.warning("Your list stays only in this browser session. Download the CSV before closing or refreshing the page. Applications are submitted manually on Indeed.")
if "jobs" not in st.session_state:
    st.session_state.jobs = []

search, tracker, profile, backup = st.tabs(["🔎 Search jobs", "📋 Application tracker", "👤 Profile", "💾 Backup"])
with search:
    keywords = st.text_input("Job title or keywords", "Python Backend Developer")
    location = st.text_input("Location", "Mumbai, Maharashtra")
    params = urlencode({"q": keywords, "l": location})
    st.link_button("Search on Indeed", "https://in.indeed.com/jobs?" + params, type="primary")
    st.info("Open the search, review a job, then add it to your tracker. Salary and experience must be checked in each listing.")
    st.write("Suggested searches: Python Developer, Backend Developer, Full Stack Developer, AI Engineer")

with tracker:
    with st.expander("➕ Add a job", expanded=not st.session_state.jobs):
        with st.form("add_job", clear_on_submit=True):
            title = st.text_input("Job title *")
            company = st.text_input("Company")
            url = st.text_input("Job link *")
            status = st.selectbox("Status", ["To review", "Applied", "Skipped"])
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Add to tracker")
        if submitted:
            parsed = urlparse(url.strip())
            if not title.strip() or parsed.scheme not in ("http", "https") or not parsed.netloc:
                st.error("Enter a job title and a valid http(s) link.")
            elif any(j["URL"] == url.strip() for j in st.session_state.jobs):
                st.error("This job is already in your list.")
            else:
                st.session_state.jobs.append({"Title": title.strip(), "Company": company.strip(), "URL": url.strip(), "Status": status, "Notes": notes})
                st.rerun()
    jobs = st.session_state.jobs
    cols = st.columns(4)
    cols[0].metric("Total", len(jobs))
    for col, s in zip(cols[1:], ["To review", "Applied", "Skipped"]):
        col.metric(s, sum(j["Status"] == s for j in jobs))
    for i, job in enumerate(jobs):
        with st.expander(f'{job["Title"]} — {job["Company"] or "Company not specified"} | {job["Status"]}'):
            st.link_button("Open job", job["URL"])
            with st.form(f"edit-{i}"):
                status = st.selectbox("Status", ["To review", "Applied", "Skipped"], index=["To review", "Applied", "Skipped"].index(job["Status"]))
                notes = st.text_area("Notes", job["Notes"])
                if st.form_submit_button("Save changes"):
                    job.update({"Status": status, "Notes": notes})
                    st.rerun()
with profile:
    st.subheader("Application profile")
    st.info("Profile entries are stored only in this browser session and are not used to submit applications by this version.")
    st.warning("This app is publicly accessible. Do not share passwords, OTPs, or sensitive documents.")
    with st.form("profile_form"):
        experience = st.number_input("Total experience (years)", min_value=0.0, max_value=60.0, step=0.5)
        notice = st.number_input("Notice period (days)", min_value=0, max_value=365, step=1)
        current = st.number_input("Current CTC (INR per year)", min_value=0, step=1000)
        expected = st.number_input("Expected CTC (INR per year)", min_value=0, step=1000)
        if st.form_submit_button("Save for this session"):
            st.session_state.profile = {"experience": experience, "notice": notice, "current": current, "expected": expected}
            st.success("Saved for this session only.")
    if "profile" in st.session_state:
        p = st.session_state.profile
        st.write(f'Total experience: {p["experience"]} years · Notice: {p["notice"]} days')
        st.write(f'Current CTC: ₹{p["current"]:,} / year · Expected CTC: ₹{p["expected"]:,} / year')
        st.caption("Skill-specific experience is separate from total experience and requires verification.")

with backup:
    st.write("Download your list as CSV before leaving. Import it next time to restore your tracker.")
    if st.session_state.jobs:
        buf = io.StringIO()
        fields = ["Title", "Company", "URL", "Status", "Notes"]
        writer = csv.DictWriter(buf, fieldnames=fields, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for job in st.session_state.jobs:
            writer.writerow({k: ("'" + v if isinstance(v,str) and v.lstrip().startswith(("=", "+", "-", "@")) else v) for k,v in job.items()})
        st.download_button("Download CSV", buf.getvalue(), "job_applications.csv", "text/csv")
    uploaded = st.file_uploader("Restore a CSV previously downloaded from this app", type="csv")
    if uploaded and st.button("Restore list"):
        try:
            data = uploaded.getvalue().decode("utf-8-sig")
            rows = list(csv.DictReader(io.StringIO(data)))
            fields = ["Title", "Company", "URL", "Status", "Notes"]
            if len(rows) > 1000 or any(not all(k in r for k in fields) or r["Status"] not in ["To review", "Applied", "Skipped"] or urlparse(r["URL"]).scheme not in ("http", "https") or not urlparse(r["URL"]).netloc for r in rows):
                raise ValueError("Invalid CSV")
            st.session_state.jobs = [{k:r[k] for k in fields} for r in rows]
            st.success("List restored.")
        except (ValueError, UnicodeDecodeError, csv.Error):
            st.error("Unable to restore this file. Use a CSV exported by this app.")
st.divider()
st.caption("This version does not automatically apply, fill forms, or import Indeed results. Never enter passwords or OTPs here.")
