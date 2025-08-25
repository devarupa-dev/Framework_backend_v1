from fastapi import HTTPException, APIRouter
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from utils.helper_functions import load_data, save_data

router = APIRouter(prefix="/users", tags=["Users"])

users_file = "config/users.json"
users = load_data(users_file)

# User model
class User(BaseModel):
    id: str
    userId: str
    name: str
    age: int
    active: bool
    gender: str
    companyId: str
    email: str
    address: str
    role: str
    username: str
    password: str
    createdAt: Optional[str] = None
    modifiedAt: Optional[str] = None
    modifiedBy: Optional[str] = None

# GET all users
@router.get("")
def get_users():
    """
    Retrieve the full list of users currently stored.

    Returns:
        list: A list of user entries, where each entry is a dict
              representing a user (matching the users schema).
    """
    return users

# ADD user
@router.post("", response_model=User)
def add_user(user: User):
    """
    Add a new user to the inventory, enforcing unique IDs.

    Checks whether a user with the given `user.id` already exists.
    If a duplicate is found, responds with HTTP 400 and an error message.
    Otherwise, the new user is appended, persisted to storage, and returned.

    Args:
        user (User) : A validated Pydantic model representing the
                         new user to add.

    Returns:
        User: The newly created user, identical to the input model.
    """
    if any(u["id"] == user.id for u in users):
        raise HTTPException(status_code=400, detail="User ID already exists")
    user.createdAt = datetime.now(timezone.utc).isoformat()
    users.append(user.dict())
    save_data(users_file, users)
    return user

# EDIT user
@router.put("/{user_id}", response_model=User)
def edit_user(user_id: str, updated_user: User):
    """
    Replace an existing user identified by ID, updating its stored data.

    Searches the current list of users for one matching `user_id`. If found,
    replaces the existing user entry with the incoming `user` data, persists
    the updated list, and returns the updated user. If no match is found, raises
    an HTTP 404 error.

    Args:
        user_id (str): Unique identifier of the user to replace.
        user (User): Pydantic model containing the updated user information.

    Returns:
        Device: The updated user object.
    """
    for idx, u in enumerate(users):
        if u["id"] == user_id:
            updated_user.modifiedAt = datetime.now(timezone.utc).isoformat()
            users[idx] = updated_user.dict()
            save_data(users_file, users)
            return updated_user
    raise HTTPException(status_code=404, detail="User not found")

# SOFT DELETE user
@router.delete("/{user_id}")
def delete_user(user_id: str):
    """
    Delete the user with the given ID, returning a confirmation message.

    Looks up the user in the current list of users using `user_id`.
    If the user is found, it is removed from the list, the data store is updated,
    and a success message is returned. If the user is not found, raises
    an HTTP 404 error indicating that the user could not be found.

    Args:
        user_id (str): Identifier of the user to be deleted.

    Returns:
        dict: A message confirming successful deletion
    """
    for idx, u in enumerate(users):
        if u["id"] == user_id:
            users[idx]["active"] = False
            users[idx]["modifiedAt"] = datetime.now(timezone.utc).isoformat()
            save_data(users_file, users)
            return {"success": True, "user": users[idx]}
    raise HTTPException(status_code=404, detail="User not found")
