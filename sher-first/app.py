"""Streamlit frontend for the Student FastAPI backend (main.py)."""
import math
import re
from html import escape
from urllib.parse import quote

import requests
import streamlit as st

st.set_page_config(page_title="Student Register", layout="wide")

CSS = """
<style>
.stApp, header[data-testid="stHeader"] {background:#fff; color:#000}
[data-testid="stDecoration"] {display:none}
h1, h2, h3, .serif {font-family:Georgia, 'Times New Roman', serif; color:#000}
section[data-testid="stSidebar"] {background:#000}
section[data-testid="stSidebar"] :is(h1,h2,h3,p,label,span) {color:#fff}
section[data-testid="stSidebar"] :is(input, [data-baseweb="input"], [data-baseweb="base-input"])
  {background:#000 !important; color:#fff !important; border-color:#fff !important}
button[data-testid^="stBaseButton-secondary"] {background:#fff; border:2px solid #000; border-radius:0}
button[data-testid^="stBaseButton-secondary"] * {color:#000 !important}
button[data-testid^="stBaseButton-primary"] {background:#000; border:2px solid #000; border-radius:0}
button[data-testid^="stBaseButton-primary"] * {color:#fff !important}
button[data-testid^="stBaseButton"]:hover:enabled {outline:2px solid #000; outline-offset:2px}
button:disabled {border-style:dashed !important; background:#fff !important}
button:disabled * {color:#000 !important}
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] {background:#000; border-color:#000}
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] * {color:#fff !important}
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] {background:#fff; border-color:#fff}
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] * {color:#000 !important}
.mast {background:#000; padding:28px 32px; margin-bottom:12px}
.mast div {color:#fff; font:700 2.4rem Georgia, serif}
.mast p {color:#fff; margin:6px 0 0}
.grid {display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:18px; padding:4px 8px 8px 0}
.card {border:2px solid #000; box-shadow:6px 6px 0 #000; padding:16px; background:#fff; color:#000; overflow-wrap:anywhere}
.top {display:flex; justify-content:space-between; gap:10px}
.grade {background:#000; color:#fff; font:700 1.5rem Georgia, serif; min-width:52px; height:52px; display:grid; place-items:center}
.big {font:700 2.2rem Georgia, serif}
.scroll {overflow-x:auto}
table.reg {width:100%; border-collapse:collapse; color:#000}
.reg th {background:#000; color:#fff; text-align:left}
.reg th, .reg td {border:1px solid #000; padding:8px 12px}
.bar {display:grid; grid-template-columns:40px 1fr 40px; gap:10px; align-items:center; margin:6px 0; color:#000}
.track {border:2px solid #000; height:20px}
.fill {background:#000; height:100%}
.note {border:2px solid #000; padding:12px 16px; margin:8px 0; background:#000; color:#fff}
.note.err {background:#fff; color:#000; border:5px double #000}
</style>
"""
st.html(CSS)

PAGES = ["Dashboard", "All Students", "Find by ID", "Sort", "Filter", "Paginate",
         "Add Student", "Update Student", "Delete Student"]
EMAIL_RE = r"[^@\s]+@[^@\s]+\.[^@\s]+"
state = st.session_state
state.setdefault("nav", "Dashboard")
state.setdefault("ver", 0)      # bumping this resets the edit widgets
state.setdefault("page", 1)


# ---------- helpers ----------
def notice(message, error=False):
    label = "Error: " if error else ""
    st.html(f'<div class="note {"err" if error else ""}">{label}{escape(str(message))}</div>')


def api(method, path, **kwargs):
    """Call the backend. Returns (ok, data_or_error_message)."""
    try:
        r = requests.request(method, state.api_url.rstrip("/") + path, timeout=10, **kwargs)
    except requests.RequestException:
        return False, f"Cannot reach the API at {state.api_url}. Is the FastAPI server running?"
    try:
        data = r.json()
    except ValueError:
        return False, f"The server returned status {r.status_code}. Check the FastAPI terminal."
    if r.ok:
        return True, data
    detail = data.get("detail", data) if isinstance(data, dict) else data
    if isinstance(detail, list):   # FastAPI validation errors (422)
        detail = "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in detail)
    return False, detail


def fetch(path, **kwargs):
    """GET that shows the error and stops the page if it fails."""
    ok, data = api("GET", path, **kwargs)
    if not ok:
        notice(data, error=True)
        st.stop()
    return data


def as_list(data):
    return [{**info, "id": sid} for sid, info in data.items()]


def grade(marks):
    if not isinstance(marks, (int, float)):
        return "-"
    return next((g for limit, g in ((90, "A+"), (80, "A"), (70, "B"), (60, "C")) if marks >= limit), "F")


def text(s, key):
    return escape(str(s.get(key, "-")))


def cards(students):
    st.html('<div class="grid">' + "".join(
        f'<div class="card"><div class="top"><div><h3 style="margin:0">{text(s, "name")}</h3>'
        f'{text(s, "id")}</div><div class="grade">{grade(s.get("marks"))}</div></div>'
        f'<p>{text(s, "course")}<br>Age {text(s, "age")}<br>Marks {text(s, "marks")} / 100<br>'
        f'{text(s, "email")}</p></div>' for s in students) + "</div>")


def show(students):
    if not students:
        notice("No students to show. Add one or change your selection.")
        return
    view = st.radio("View as", ["Cards", "Table"], horizontal=True, key="view")
    if view == "Cards":
        cards(students)
        return
    cols = ["id", "name", "age", "course", "marks", "email"]
    head = "".join(f"<th>{c.upper() if c == 'id' else c.title()}</th>" for c in cols) + "<th>Grade</th>"
    rows = "".join(
        "<tr>" + "".join(f"<td>{text(s, c)}</td>" for c in cols) + f"<td>{grade(s.get('marks'))}</td></tr>"
        for s in students)
    st.html(f'<div class="scroll"><table class="reg"><tr>{head}</tr>{rows}</table></div>')


def student_fields(current, prefix):
    """Inputs shared by the add and update forms."""
    def number(label, key, low, high, default):
        value = current.get(key, default)
        value = int(value) if isinstance(value, (int, float)) else default
        return st.number_input(label, low, high, min(max(value, low), high),
                               step=1, key=f"{prefix}_{key}")

    def line(label, key, limit=None):
        return st.text_input(label, str(current.get(key, ""))[:limit], max_chars=limit,
                             key=f"{prefix}_{key}").strip()

    left, right = st.columns(2)
    with left:
        name = line("Name", "name", 50)
        # The backend's update model rejects a new age of 100 (lt=100).
        age = number("Age", "age", 1, 99 if current and current.get("age") != 100 else 100, 18)
        email = line("Email", "email")
    with right:
        course = line("Course", "course", 50)
        marks = number("Marks", "marks", 0, 100, 0)
    return {"name": name, "age": age, "course": course, "marks": marks, "email": email}


def problems(s):
    found = []
    if len(s["name"]) < 2 or not s["name"].replace(" ", "").isalpha():
        found.append("Name needs at least 2 characters, using only letters and spaces.")
    if not s["course"]:
        found.append("Enter a course.")
    if not re.fullmatch(EMAIL_RE, s["email"]):
        found.append("Enter a valid email address.")
    return found


def done(message):
    state.flash = message
    state.ver += 1
    st.rerun()


def pick_student():
    data = fetch("/students")
    if not data:
        notice("There are no students yet. Add one first.")
        st.stop()
    sid = st.selectbox("Choose a student", list(data),
                       format_func=lambda i: f"{i}: {data[i].get('name', '')}")
    return sid, data[sid]


def go(page_name):
    state.nav = page_name


def turn(step):
    state.page += step


# ---------- sidebar ----------
with st.sidebar:
    st.header("Student Register")
    for p in PAGES:
        st.button(p, key=f"nav_{p}", on_click=go, args=(p,), width="stretch",
                  type="primary" if state.nav == p else "secondary")
    st.text_input("API address", "http://127.0.0.1:8000", key="api_url")

page = state.nav
st.html(f'<div class="mast"><div>{page}</div><p>Student records, served by your FastAPI backend</p></div>')
if "flash" in state:
    notice(state.pop("flash"))

# ---------- pages ----------
if page == "Dashboard":
    home, greet = fetch("/"), fetch("/greet")            # GET /  and  GET /greet
    notice(f"{home}. {greet}")
    students = as_list(fetch("/students"))
    marks = [s["marks"] for s in students if isinstance(s.get("marks"), (int, float))]
    stats = [("Students", len(students)),
             ("Average marks", f"{sum(marks) / len(marks):.1f}" if marks else "-"),
             ("Highest marks", max(marks, default="-")),
             ("Courses", len({str(s.get("course", "")).lower() for s in students}))]
    st.html('<div class="grid">' + "".join(
        f'<div class="card"><div class="big">{v}</div>{k}</div>' for k, v in stats) + "</div>")
    st.subheader("Grade distribution")
    grades = [grade(s.get("marks")) for s in students]
    st.html("".join(
        f'<div class="bar"><b>{g}</b><div class="track"><div class="fill" '
        f'style="width:{100 * grades.count(g) / max(len(grades), 1)}%"></div></div>{grades.count(g)}</div>'
        for g in ("A+", "A", "B", "C", "F")))

elif page == "All Students":
    show(as_list(fetch("/students")))

elif page == "Find by ID":
    with st.form("find"):
        sid = st.text_input("Student ID", placeholder="S001").strip()
        searched = st.form_submit_button("Find student", type="primary")
    if searched:
        if not sid or any(c in sid for c in "/\\") or sid in (".", ".."):
            notice("Enter a student ID such as S001.", error=True)
        else:
            cards([{**fetch(f"/students/{quote(sid, safe='')}"), "id": sid}])

elif page == "Sort":
    a, b = st.columns(2)
    field = a.selectbox("Sort by", ["name", "age", "marks"], format_func=str.title)
    order = b.radio("Order", ["asc", "desc"], horizontal=True,
                    format_func={"asc": "Ascending", "desc": "Descending"}.get)
    show(fetch("/sort", params={"sort_by": field, "order_by": order}))

elif page == "Filter":
    courses = {}
    for info in fetch("/students").values():
        courses.setdefault(str(info.get("course", "")).lower(), info.get("course", ""))
    choice = st.selectbox("Course", [None] + sorted(courses.values()),
                          format_func=lambda c: "All courses" if c is None else c)
    show(as_list(fetch("/filter", params={} if choice is None else {"course": choice})))

elif page == "Paginate":
    limit = st.slider("Students per page", 1, 20, 2)
    result = fetch("/paginate", params={"page": state.page, "limit": limit})
    total_pages = max(1, math.ceil(result["total_students"] / limit))
    if state.page > total_pages:
        state.page = total_pages
        st.rerun()
    show(result["students"])
    a, b, c = st.columns([1, 2, 1])
    a.button("Previous page", on_click=turn, args=(-1,), disabled=state.page <= 1, width="stretch")
    b.html(f'<p style="text-align:center">Page {state.page} of {total_pages} '
           f'({result["total_students"]} students)</p>')
    c.button("Next page", on_click=turn, args=(1,), disabled=state.page >= total_pages, width="stretch")

elif page == "Add Student":
    with st.form(f"add_{state.ver}"):
        sid = st.text_input("Student ID", placeholder="S001", key=f"add_{state.ver}_id").strip()
        new = student_fields({}, f"add_{state.ver}")
        submitted = st.form_submit_button("Add student", type="primary")
    if submitted:
        errors = problems(new)
        if not re.fullmatch(r"[A-Za-z0-9_-]+", sid):
            errors.insert(0, "ID may use only letters, numbers, - and _.")
        # The backend would silently overwrite an existing ID, so check first.
        if not errors and sid in fetch("/students"):
            errors.append(f"ID '{sid}' already exists. Use Update Student to change it.")
        if errors:
            notice(" ".join(errors), error=True)
        else:
            ok, res = api("POST", "/create", json={"id": sid, **new})
            if ok:
                done(f"Student '{sid}' added.")
            notice(res, error=True)

elif page == "Update Student":
    sid, current = pick_student()
    prefix = f"upd_{state.ver}_{sid}"
    with st.form(prefix):
        edited = student_fields(current, prefix)
        submitted = st.form_submit_button("Save changes", type="primary")
    if submitted:
        changes = {k: v for k, v in edited.items() if v != current.get(k)}
        errors = problems(edited)
        if errors:
            notice(" ".join(errors), error=True)
        elif not changes:
            notice("Nothing changed. Edit a field, then save.")
        else:
            ok, res = api("PUT", f"/update/{quote(sid, safe='')}", json=changes)
            if ok:
                done(f"Student '{sid}' updated.")
            notice(res, error=True)

elif page == "Delete Student":
    sid, current = pick_student()
    cards([{**current, "id": sid}])
    sure = st.checkbox(f"Yes, permanently delete {sid}", key=f"del_{state.ver}_{sid}")
    if st.button("Delete student", type="primary", disabled=not sure):
        ok, res = api("DELETE", f"/delete/{quote(sid, safe='')}")
        if ok:
            done(res["message"])
        notice(res, error=True)
