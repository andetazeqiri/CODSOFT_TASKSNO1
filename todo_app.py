"""A small, persistent desktop to-do list built with Tkinter."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from task_store import TaskStore


class TodoApp:
    def __init__(self, root: tk.Tk, store: TaskStore) -> None:
        self.root = root
        self.store = store
        self.filter_value = tk.StringVar(value="All")

        root.title("To-Do List")
        root.geometry("620x480")
        root.minsize(460, 360)

        container = ttk.Frame(root, padding=20)
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        ttk.Label(container, text="My To-Do List", font=("TkDefaultFont", 20, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 14)
        )

        add_row = ttk.Frame(container)
        add_row.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        add_row.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(add_row)
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", lambda _event: self.add_task())
        ttk.Button(add_row, text="Add task", command=self.add_task).grid(row=0, column=1)

        list_frame = ttk.Frame(container)
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(
            list_frame,
            columns=("status", "task"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("status", text="Status")
        self.tree.heading("task", text="Task")
        self.tree.column("status", width=105, stretch=False, anchor="center")
        self.tree.column("task", width=400, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<Double-1>", lambda _event: self.toggle_task())

        controls = ttk.Frame(container)
        controls.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(controls, text="Show:").pack(side=tk.LEFT, padx=(0, 6))
        filter_box = ttk.Combobox(
            controls,
            textvariable=self.filter_value,
            values=("All", "Active", "Completed"),
            state="readonly",
            width=11,
        )
        filter_box.pack(side=tk.LEFT)
        filter_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        self.count_label = ttk.Label(controls)
        self.count_label.pack(side=tk.LEFT, padx=12)
        ttk.Button(controls, text="Edit", command=self.edit_task).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(controls, text="Delete", command=self.delete_task).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(controls, text="Toggle status", command=self.toggle_task).pack(side=tk.RIGHT)

        self.refresh()
        self.entry.focus_set()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        tasks = self.store.tasks
        visible = [
            task for task in tasks
            if self.filter_value.get() == "All"
            or (self.filter_value.get() == "Active" and not task.completed)
            or (self.filter_value.get() == "Completed" and task.completed)
        ]
        for task in visible:
            self.tree.insert(
                "",
                tk.END,
                iid=task.id,
                values=("Done" if task.completed else "Active", task.title),
            )
        remaining = sum(not task.completed for task in tasks)
        self.count_label.configure(text=f"{remaining} active · {len(tasks)} total")

    def _selected_id(self) -> str | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a task", "Choose a task first.", parent=self.root)
            return None
        return selection[0]

    def add_task(self) -> None:
        title = self.entry.get().strip()
        if not title:
            self.entry.focus_set()
            return
        try:
            task = self.store.add(title)
        except OSError as error:
            messagebox.showerror("Could not save task", str(error), parent=self.root)
            return
        self.entry.delete(0, tk.END)
        self.refresh()
        self.tree.selection_set(task.id)

    def edit_task(self) -> None:
        task_id = self._selected_id()
        if task_id is None:
            return
        task = next(item for item in self.store.tasks if item.id == task_id)
        title = simpledialog.askstring(
            "Edit task", "Task name:", initialvalue=task.title, parent=self.root
        )
        if title is None:
            return
        if not title.strip():
            messagebox.showwarning("Invalid task", "A task title cannot be empty.", parent=self.root)
            return
        try:
            self.store.update(task_id, title)
        except OSError as error:
            messagebox.showerror("Could not save task", str(error), parent=self.root)
            return
        self.refresh()

    def toggle_task(self) -> None:
        task_id = self._selected_id()
        if task_id is None:
            return
        try:
            self.store.toggle(task_id)
        except OSError as error:
            messagebox.showerror("Could not save task", str(error), parent=self.root)
            return
        self.refresh()

    def delete_task(self) -> None:
        task_id = self._selected_id()
        if task_id is None:
            return
        if not messagebox.askyesno("Delete task", "Delete the selected task?", parent=self.root):
            return
        try:
            self.store.delete(task_id)
        except OSError as error:
            messagebox.showerror("Could not save task", str(error), parent=self.root)
            return
        self.refresh()


def main() -> None:
    root = tk.Tk()
    try:
        store = TaskStore(Path.home() / ".todo_list" / "tasks.json")
    except (OSError, ValueError) as error:
        messagebox.showerror("Could not load tasks", str(error), parent=root)
        root.destroy()
        return
    TodoApp(root, store)
    root.mainloop()


if __name__ == "__main__":
    main()
