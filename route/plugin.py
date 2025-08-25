from fastapi import HTTPException, APIRouter
from pydantic import BaseModel
from typing import Dict, Any, List
from utils.helper_functions import load_data, save_data, map_json_struct

router = APIRouter(prefix="/plugins", tags=["Plugins"])

plugins_file = "data/map.json"
plugins = load_data(plugins_file)

class Camera(BaseModel):
    camera: str
    model: str
    modelConfig: Dict[str,Any]

# Plugin model
class Plugin(BaseModel):
    id: str
    name: str
    department: str
    alias: str
    version: str
    camera: List[Camera]
    createdAt: str
    config: Dict[str, Any]  # can hold any key-value pairs
    enabled: bool

# Add this GET endpoint temporarily for testing
@router.get("")
def get_plugins():
    """
    Retrieve the full list of plugins currently stored.

    Returns:
        list: A list of plugin entries, where each entry is a dict
              representing a plugin (matching the plugin schema).
    """
    return plugins

# POST - Add plugin
@router.post("", response_model=Plugin, status_code=201)
def add_plugin(plugin: Plugin):
    """
    Add a new plugin to the inventory, enforcing unique IDs.

    Checks whether a plugin with the given `plugin.id` already exists.
    If a duplicate is found, responds with HTTP 400 and an error message.
    Otherwise, the new plugin is appended, persisted to storage, and returned.

    Args:
        plugin (Plugin): A validated Pydantic model representing the
                         new plugin to add.

    Returns:
        plugin: The newly created plugin, identical to the input model.
    """
    if any(d["id"] == plugin.id for d in plugins):
        raise HTTPException(status_code=400, detail="plugin with this ID already exists")
    plugins.append(plugin.dict())
    save_data(plugins_file, plugins)
    map_json_struct(plugins_file)
    return plugin

# PUT - Replace plugin
@router.put("/{plugin_id}", response_model=Plugin)
def replace_plugin(plugin_id: str, plugin: Plugin):
    """
    Replace an existing plugin identified by ID, updating its stored data.

    Searches the current list of plugins for one matching `plugin_id`. If found,
    replaces the existing plugin entry with the incoming `plugin` data, persists
    the updated list, and returns the updated plugin. If no match is found, raises
    an HTTP 404 error.

    Args:
        plugin_id (str): Unique identifier of the plugin to replace.
        plugin (Plugin): Pydantic model containing the updated plugin information.

    Returns:
        plugin: The updated plugin object.
    """
    existing = next((d for d in plugins if d["id"] == plugin_id), None)
    if existing is None:
        raise HTTPException(status_code=404, detail="plugin not found")
    plugins[plugins.index(existing)] = plugin.dict()
    save_data(plugins_file, plugins)
    map_json_struct(plugins_file)
    return plugin

# DELETE - Remove plugin
@router.delete("/{plugin_id}")
def delete_plugin(plugin_id: str):
    """
    Delete the plugin with the given ID, returning a confirmation message.

    Looks up the plugin in the current list of plugins using `plugin_id`.
    If the plugin is found, it is removed from the list, the data store is updated,
    and a success message is returned. If the plugin is not found, raises
    an HTTP 404 error indicating that the plugin could not be found.

    Args:
        plugin_id (str): Identifier of the plugin to be deleted.

    Returns:
        dict: A message confirming successful deletion
    """
    for idx, d in enumerate(plugins):
        if d["id"] == plugin_id:
            deleted = plugins.pop(idx)
            print(plugins)
            save_data(plugins_file, plugins)
            map_json_struct(plugins_file)
            return {"success": True, "deleted": deleted}
    raise HTTPException(status_code=404, detail="plugin not found")

# PATCH - Toggle enabled
@router.patch("/{plugin_id}/enabled", response_model=Plugin)
def toggle_enabled(plugin_id: str):
    """
    Toggle the 'enabled' status of the plugin identified by `plugin_id`.

    Finds the plugin in the current list. If found, flips its `enabled` boolean
    value, persists the change, and returns the updated plugin. If not found,
    returns an HTTP 404 error.

    Args:
        plugin_id (str): The unique identifier of the plugin to modify.

    Returns:
        plugin: The plugin object after toggling its `enabled` status.
    """
    for plugin in plugins:
        if plugin["id"] == plugin_id:
            plugin["enabled"] = not plugin["enabled"]
            save_data(plugins_file, plugins)
            return plugin
    raise HTTPException(status_code=404, detail="plugin not found")
