import json
import tempfile
import unittest
from pathlib import Path

from task_store import TaskStore


class TaskStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "tasks.json"
        self.store = TaskStore(self.path)

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_create_update_toggle_and_delete_persist(self) -> None:
        task = self.store.add("  Buy groceries  ")
        self.assertEqual(task.title, "Buy groceries")

        self.store.update(task.id, "Buy oat milk")
        self.store.toggle(task.id)
        reopened = TaskStore(self.path)
        self.assertEqual(reopened.tasks[0].title, "Buy oat milk")
        self.assertTrue(reopened.tasks[0].completed)

        reopened.delete(task.id)
        self.assertEqual(TaskStore(self.path).tasks, [])

    def test_rejects_empty_titles_without_changing_tasks(self) -> None:
        with self.assertRaises(ValueError):
            self.store.add("  ")
        self.assertEqual(self.store.tasks, [])

    def test_rejects_invalid_json(self) -> None:
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            TaskStore(self.path)

    def test_rejects_invalid_task_records(self) -> None:
        self.path.write_text(json.dumps([{"id": "1", "title": "", "completed": False}]))
        with self.assertRaises(ValueError):
            TaskStore(self.path)


if __name__ == "__main__":
    unittest.main()
