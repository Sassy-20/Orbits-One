from datetime import datetime
from difflib import SequenceMatcher
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task

IST = ZoneInfo("Asia/Kolkata")


def task_to_dict(t: Task) -> dict:
    """Database wale Task ko AI ke liye saaf dictionary mein badalta hai."""
    return {
        "id": t.id,
        "title": t.title,
        "deadline": t.deadline.astimezone(IST).strftime("%Y-%m-%d %H:%M")
        if t.deadline
        else None,
        "status": t.status,
    }


def is_similar(a: str, b: str) -> bool:
    """Do titles milte-julte hain ya nahi. 'Report bhejna' aur 'Report bhej dena' similar maane jayenge."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio() >= 0.75


def make_tools(db: Session, user_phone: str):
    """Is user ke liye tools banata hai. Phone number AI nahi chunta, hum fix kar dete hain."""

    def add_task(title: str, deadline: Optional[str] = None) -> dict:
        """Naya task save karta hai.
        title: task kya hai, chhota aur saaf (jaise "Report bhejna").
        deadline: format YYYY-MM-DD HH:MM. Agar user ne time nahi bataya to None.
        """
        parsed = None
        if deadline:
            try:
                parsed = datetime.strptime(deadline, "%Y-%m-%d %H:%M").replace(
                    tzinfo=IST
                )
            except ValueError:
                return {"error": "deadline ka format YYYY-MM-DD HH:MM hona chahiye"}

        # Is user ke saare pending tasks mein dekho ki milta-julta task pehle se hai ya nahi
        pending = db.scalars(
            select(Task).where(
                Task.user_phone == user_phone,
                Task.status == "pending",
            )
        )
        for old in pending:
            if old.deadline == parsed and is_similar(old.title, title):
                # Duplicate hai, naya mat banao, purana hi wapas do
                return task_to_dict(old)

        task = Task(user_phone=user_phone, title=title, deadline=parsed)
        db.add(task)
        db.commit()
        db.refresh(task)
        return task_to_dict(task)

    def list_tasks(status: str = "pending") -> list:
        """User ke tasks dikhata hai.
        status: "pending" (baaki), "completed" (ho chuke) ya "all" (sab).
        """
        stmt = (
            select(Task)
            .where(Task.user_phone == user_phone)
            .order_by(Task.deadline.asc().nulls_last())
        )
        if status != "all":
            stmt = stmt.where(Task.status == status)
        return [task_to_dict(t) for t in db.scalars(stmt)]

    def complete_task(task_id: int) -> dict:
        """Task ko completed mark karta hai. task_id list_tasks se milta hai."""
        task = db.scalar(
            select(Task).where(Task.id == task_id, Task.user_phone == user_phone)
        )
        if task is None:
            return {"error": "Is id ka task nahi mila"}
        task.status = "completed"
        db.commit()
        return task_to_dict(task)

    return [add_task, list_tasks, complete_task]