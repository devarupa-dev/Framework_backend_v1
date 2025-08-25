from fastapi import HTTPException, APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Dict, Any
import json, asyncio
from utils.helper_functions import load_data, save_data#, task_json_structure
# from main import pending_updates

router = APIRouter(tags=["Tasks"])

tasks_file = "config/task.json"
# connected_clients: set[WebSocket] = set()

# # Flag that signals "tasks are ready"
# tasks_ready = asyncio.Event()

tasks = load_data(tasks_file)

# Task model
class Task(BaseModel):
    task_id: str
    device_id: str
    device_stream_url: str
    model: str
    modelConfig: Dict[str, Any]
    config: Dict[str, Any] 
    enabled: bool

# Add this GET endpoint temporarily for testing
@router.get("/tasks")
def get_tasks():
    """
    Retrieve the full list of tasks currently stored.

    Returns:
        list: A list of task entries, where each entry is a dict
              representing a task (matching the task schema).
    """
        
    return tasks

# POST - Add task
@router.post("/tasks", response_model=Task, status_code=201)
def add_task(task: Task):
    """
    Add a new task to the inventory, enforcing unique IDs.

    Checks whether a task with the given `task.id` already exists.
    If a duplicate is found, responds with HTTP 400 and an error message.
    Otherwise, the new task is appended, persisted to storage, and returned.

    Args:
        task (Task): A validated Pydantic model representing the
                         new task to add.

    Returns:
        task: The newly created task, identical to the input model.
    """
    if any(d["task_id"] == task.task_id for d in tasks):
        print("Entered Exception")
        raise HTTPException(status_code=400, detail="task with this ID already exists")
    tasks.append(task.dict())
    print(tasks)
    save_data(tasks_file, tasks)
    return task

# PUT - Replace task
@router.put("/tasks/{task_id}", response_model=Task)
def replace_task(task_id: str, task: Task):
    """
    Replace an existing task identified by ID, updating its stored data.

    Searches the current list of tasks for one matching `task_id`. If found,
    replaces the existing task entry with the incoming `task` data, persists
    the updated list, and returns the updated task. If no match is found, raises
    an HTTP 404 error.

    Args:
        task_id (str): Unique identifier of the task to replace.
        task (Task): Pydantic model containing the updated task information.

    Returns:
        task: The updated task object.
    """
    existing = next((d for d in tasks if d["task_id"] == task_id), None)
    if existing is None:
        raise HTTPException(status_code=404, detail="task not found")
    tasks[tasks.index(existing)] = task.dict()
    save_data(tasks_file, tasks)
    return task

# DELETE - Remove task
@router.delete("/tasks/{task_id}")
def delete_task(task_id: str):
    """
    Delete the task with the given ID, returning a confirmation message.

    Looks up the task in the current list of tasks using `task_id`.
    If the task is found, it is removed from the list, the data store is updated,
    and a success message is returned. If the task is not found, raises
    an HTTP 404 error indicating that the task could not be found.

    Args:
        task_id (str): Identifier of the task to be deleted.

    Returns:
        dict: A message confirming successful deletion
    """
    for idx, d in enumerate(tasks):
        if d["task_id"] == task_id:
            deleted = tasks.pop(idx)
            print(tasks)
            save_data(tasks_file, tasks)
            return {"success": True, "deleted": deleted}
    raise HTTPException(status_code=404, detail="task not found")

# PATCH - Toggle enabled
@router.patch("/tasks/{task_id}/enabled", response_model=Task)
def toggle_enabled(task_id: str):
    """
    Toggle the 'enabled' status of the task identified by `task_id`.

    Finds the task in the current list. If found, flips its `enabled` boolean
    value, persists the change, and returns the updated task. If not found,
    returns an HTTP 404 error.

    Args:
        task_id (str): The unique identifier of the task to modify.

    Returns:
        task: The task object after toggling its `enabled` status.
    """
    for task in tasks:
        if task["task_id"] == task_id:
            task["enabled"] = not task["enabled"]
            save_data(tasks_file, tasks)
            return task
    raise HTTPException(status_code=404, detail="task not found")
