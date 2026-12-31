"""
Per-user storage: Firestore when Firebase is configured,
otherwise the local SQLite database. Same functions either way.
"""

from dataclasses import is_dataclass
from datetime import date, datetime, timedelta

from study_buddy import local_db
from study_buddy.firebase_setup import get_firestore, is_firebase_configured


def _use_firebase() -> bool:
    return is_firebase_configured()


def _collection(uid: str, name: str):
    return get_firestore().collection("users").document(uid).collection(name)


def _server_ts():
    from firebase_admin import firestore

    return firestore.SERVER_TIMESTAMP


def _result_to_text(result) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        lines = []
        for item in result:
            if is_dataclass(item):
                data = vars(item)
                if "term" in data:
                    lines.append(f"{data.get('term', '')}: {data.get('definition', '')}")
                elif "question" in data:
                    lines.append(f"Q{data.get('number', '')}. {data.get('question', '')}")
                    for opt in data.get("options") or []:
                        lines.append(f"   {opt.label}) {opt.text}")
                    lines.append(f"   Answer: {data.get('correct_answer', '')}")
                    if data.get("explanation"):
                        lines.append(f"   {data['explanation']}")
                else:
                    lines.append(str(data))
            else:
                lines.append(str(item))
        return "\n".join(lines)
    return str(result)


# --- Profile ------------------------------------------------------------------

def save_profile(uid: str, email: str) -> None:
    if _use_firebase():
        get_firestore().collection("users").document(uid).set(
            {"email": email, "last_login": _server_ts()}, merge=True
        )
    # Local mode: the users table already holds the profile.


# --- History ------------------------------------------------------------------

def save_history(uid: str, entry_type: str, user_input: str, result) -> None:
    text = _result_to_text(result)
    if _use_firebase():
        _collection(uid, "history").add(
            {
                "type": entry_type,
                "input": user_input,
                "result": text,
                "timestamp": _server_ts(),
            }
        )
    else:
        local_db._execute(
            "INSERT INTO history (uid, type, input, result, timestamp) VALUES (?, ?, ?, ?, ?)",
            (uid, entry_type, user_input, text, local_db._now()),
        )


def load_history(uid: str, limit: int = 30) -> list:
    if _use_firebase():
        from firebase_admin import firestore

        docs = (
            _collection(uid, "history")
            .order_by("timestamp", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [{"id": d.id, **(d.to_dict() or {})} for d in docs]
    rows = local_db._rows(
        "SELECT * FROM history WHERE uid = ? ORDER BY id DESC LIMIT ?", (uid, limit)
    )
    for row in rows:
        row["timestamp"] = local_db._parse_dt(row["timestamp"])
    return rows


# --- Tasks --------------------------------------------------------------------

def add_task(uid: str, title: str, priority: str = "Medium", due_date: str = "") -> None:
    if _use_firebase():
        _collection(uid, "tasks").add(
            {
                "title": title,
                "priority": priority,
                "due_date": due_date,
                "completed": False,
                "created_at": _server_ts(),
            }
        )
    else:
        local_db._execute(
            "INSERT INTO tasks (uid, title, priority, due_date, completed, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (uid, title, priority, due_date, local_db._now()),
        )


def get_tasks(uid: str) -> list:
    if _use_firebase():
        docs = _collection(uid, "tasks").stream()
        tasks = [{"id": d.id, **(d.to_dict() or {})} for d in docs]
        return sorted(tasks, key=lambda t: str(t.get("created_at", "")), reverse=True)
    rows = local_db._rows(
        "SELECT * FROM tasks WHERE uid = ? ORDER BY id DESC", (uid,)
    )
    for row in rows:
        row["completed"] = bool(row["completed"])
    return rows


def update_task(uid: str, task_id, **fields) -> None:
    if _use_firebase():
        _collection(uid, "tasks").document(str(task_id)).update(fields)
    else:
        for key, value in fields.items():
            if key in ("title", "priority", "due_date", "completed"):
                local_db._execute(
                    f"UPDATE tasks SET {key} = ? WHERE id = ? AND uid = ?",
                    (int(value) if key == "completed" else value, task_id, uid),
                )


def delete_task(uid: str, task_id) -> None:
    if _use_firebase():
        _collection(uid, "tasks").document(str(task_id)).delete()
    else:
        local_db._execute("DELETE FROM tasks WHERE id = ? AND uid = ?", (task_id, uid))


# --- Notes --------------------------------------------------------------------

def add_note(uid: str, title: str, content: str) -> None:
    if _use_firebase():
        _collection(uid, "notes").add(
            {
                "title": title,
                "content": content,
                "created_at": _server_ts(),
                "updated_at": _server_ts(),
            }
        )
    else:
        now = local_db._now()
        local_db._execute(
            "INSERT INTO notes (uid, title, content, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (uid, title, content, now, now),
        )


def get_notes(uid: str) -> list:
    if _use_firebase():
        docs = _collection(uid, "notes").stream()
        notes = [{"id": d.id, **(d.to_dict() or {})} for d in docs]
        return sorted(notes, key=lambda n: str(n.get("updated_at", "")), reverse=True)
    rows = local_db._rows(
        "SELECT * FROM notes WHERE uid = ? ORDER BY updated_at DESC, id DESC", (uid,)
    )
    for row in rows:
        row["updated_at"] = local_db._parse_dt(row["updated_at"])
        row["created_at"] = local_db._parse_dt(row["created_at"])
    return rows


def update_note(uid: str, note_id, title: str, content: str) -> None:
    if _use_firebase():
        _collection(uid, "notes").document(str(note_id)).update(
            {"title": title, "content": content, "updated_at": _server_ts()}
        )
    else:
        local_db._execute(
            "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ? AND uid = ?",
            (title, content, local_db._now(), note_id, uid),
        )


def delete_note(uid: str, note_id) -> None:
    if _use_firebase():
        _collection(uid, "notes").document(str(note_id)).delete()
    else:
        local_db._execute("DELETE FROM notes WHERE id = ? AND uid = ?", (note_id, uid))


# --- Study plan ---------------------------------------------------------------

def add_study_session(uid: str, subject: str, task: str, duration_min: int, date_str: str) -> None:
    if _use_firebase():
        _collection(uid, "study_sessions").add(
            {
                "subject": subject,
                "task": task,
                "duration_min": int(duration_min),
                "date": date_str,
                "completed": False,
                "created_at": _server_ts(),
            }
        )
    else:
        local_db._execute(
            "INSERT INTO study_sessions (uid, subject, task, duration_min, date, completed, created_at) "
            "VALUES (?, ?, ?, ?, ?, 0, ?)",
            (uid, subject, task, int(duration_min), date_str, local_db._now()),
        )


def get_study_plan(uid: str) -> list:
    if _use_firebase():
        docs = _collection(uid, "study_sessions").stream()
        sessions = [{"id": d.id, **(d.to_dict() or {})} for d in docs]
        return sorted(sessions, key=lambda s: s.get("date", ""))
    rows = local_db._rows(
        "SELECT * FROM study_sessions WHERE uid = ? ORDER BY date, id", (uid,)
    )
    for row in rows:
        row["completed"] = bool(row["completed"])
    return rows


def update_study_session(uid: str, session_id, **fields) -> None:
    if _use_firebase():
        _collection(uid, "study_sessions").document(str(session_id)).update(fields)
    else:
        for key, value in fields.items():
            if key in ("subject", "task", "duration_min", "date", "completed"):
                local_db._execute(
                    f"UPDATE study_sessions SET {key} = ? WHERE id = ? AND uid = ?",
                    (int(value) if key == "completed" else value, session_id, uid),
                )


def delete_study_session(uid: str, session_id) -> None:
    if _use_firebase():
        _collection(uid, "study_sessions").document(str(session_id)).delete()
    else:
        local_db._execute(
            "DELETE FROM study_sessions WHERE id = ? AND uid = ?", (session_id, uid)
        )


# --- Quiz scores and analytics --------------------------------------------------

def save_quiz_score(uid: str, topic: str, score: int, total: int, q_type: str = "mcq") -> None:
    pct = round(score / total * 100) if total else 0
    if _use_firebase():
        _collection(uid, "quiz_scores").add(
            {
                "topic": topic,
                "score": score,
                "total": total,
                "pct": pct,
                "q_type": q_type,
                "timestamp": _server_ts(),
            }
        )
    else:
        local_db._execute(
            "INSERT INTO quiz_scores (uid, topic, score, total, pct, q_type, timestamp) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (uid, topic, score, total, pct, q_type, local_db._now()),
        )


def get_quiz_scores(uid: str, limit: int = 20) -> list:
    if _use_firebase():
        from firebase_admin import firestore

        docs = (
            _collection(uid, "quiz_scores")
            .order_by("timestamp", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [{"id": d.id, **(d.to_dict() or {})} for d in docs]
    rows = local_db._rows(
        "SELECT * FROM quiz_scores WHERE uid = ? ORDER BY id DESC LIMIT ?", (uid, limit)
    )
    for row in rows:
        row["timestamp"] = local_db._parse_dt(row["timestamp"])
    return rows


def _streak_days(entries: list) -> int:
    days = set()
    for entry in entries:
        ts = entry.get("timestamp")
        if isinstance(ts, datetime):
            days.add(ts.date())
        elif isinstance(ts, date):
            days.add(ts)
    streak = 0
    cursor = date.today()
    if cursor not in days:
        cursor -= timedelta(days=1)
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_analytics(uid: str) -> dict:
    tasks = get_tasks(uid)
    sessions = get_study_plan(uid)
    scores = get_quiz_scores(uid)
    history = load_history(uid, limit=100)
    completed = [t for t in tasks if t.get("completed")]
    return {
        "total_tasks": len(tasks),
        "completed_tasks": len(completed),
        "pending_tasks": len(tasks) - len(completed),
        "total_study_min": sum(
            s.get("duration_min", 0) for s in sessions if s.get("completed")
        ),
        "avg_quiz_pct": round(sum(s.get("pct", 0) for s in scores) / len(scores))
        if scores
        else 0,
        "recent_scores": scores,
        "streak_days": _streak_days(history),
    }
