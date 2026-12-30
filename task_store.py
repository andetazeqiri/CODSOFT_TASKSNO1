"""Persistent task model for the to-do list application."""

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    completed: bool = False


class TaskStore:
    """Load and persist tasks as JSON."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._tasks = self._load()

    def _load(self) -> list[Task]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except json.JSONDecodeError as error:
            raise ValueError(f"Could not read tasks from {self.path}: invalid JSON.") from error

        if not isinstance(data, list):
            raise ValueError(f"Could not read tasks from {self.path}: expected a JSON list.")

        tasks: list[Task] = []
        for item in data:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str)
                or not item["id"]
                or not isinstance(item.get("title"), str)
                or not item["title"].strip()
                or not isinstance(item.get("completed"), bool)
            ):
                raise ValueError(f"Could not read tasks from {self.path}: invalid task record.")
            tasks.append(Task(item["id"], item["title"], item["completed"]))
        return tasks

    @property
    def tasks(self) -> list[Task]:
        return list(self._tasks)

    def _commit(self, tasks: list[Task]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                delete=False,
            ) as file:
                temporary_path = file.name
                json.dump([asdict(task) for task in tasks], file, indent=2)
                file.write("\n")
            os.replace(temporary_path, self.path)
        finally:
            if temporary_path and os.path.exists(temporary_path):
                os.unlink(temporary_path)
        self._tasks = tasks

    def add(self, title: str) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("A task title cannot be empty.")
        task = Task(str(uuid4()), title)
        self._commit([*self._tasks, task])
        return task

    def update(self, task_id: str, title: str) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("A task title cannot be empty.")
        updated: list[Task] = []
        result: Task | None = None
        for task in self._tasks:
            if task.id == task_id:
                result = Task(task.id, title, task.completed)
                updated.append(result)
            else:
                updated.append(task)
        if result is None:
            raise KeyError(f"Task not found: {task_id}")
        self._commit(updated)
        return result

    def toggle(self, task_id: str) -> Task:
        updated: list[Task] = []
        result: Task | None = None
        for task in self._tasks:
            if task.id == task_id:
                result = Task(task.id, task.title, not task.completed)
                updated.append(result)
            else:
                updated.append(task)
        if result is None:
            raise KeyError(f"Task not found: {task_id}")
        self._commit(updated)
        return result

    def delete(self, task_id: str) -> None:
        updated = [task for task in self._tasks if task.id != task_id]
        if len(updated) == len(self._tasks):
            raise KeyError(f"Task not found: {task_id}")
        self._commit(updated)
