from fastapi import HTTPException, APIRouter
from pydantic import BaseModel
from typing import Dict, Any
from utils.helper_functions import load_data, save_data, change_json_struct

router = APIRouter(prefix="/devices", tags=["Devices"])


devices_file = "data/devices.json"
devices = load_data(devices_file)

# Device model
class Device(BaseModel):
    id: str
    alias: str
    device_type: str
    type: str
    model: str
    stream_url: str
    createdAt: str
    connected: bool
    enabled: bool
    config: Dict[str, Any]  # can hold any key-value pairs

#Get - To Return All Registered devices
@router.get("")
def get_devices():
    """
    Retrieve the full list of devices currently stored.

    Returns:
        list: A list of device entries, where each entry is a dict
              representing a device (matching the Device schema).
    """
    return devices

# POST - Add device
@router.post("", response_model=Device, status_code=201)
def add_device(device: Device):
    """
    Add a new device to the inventory, enforcing unique IDs.

    Checks whether a device with the given `device.id` already exists.
    If a duplicate is found, responds with HTTP 400 and an error message.
    Otherwise, the new device is appended, persisted to storage, and returned.

    Args:
        device (Device): A validated Pydantic model representing the
                         new device to add.

    Returns:
        Device: The newly created device, identical to the input model.
    """
    if any(d["id"] == device.id for d in devices):
        raise HTTPException(status_code=400, detail="Device with this ID already exists")
    devices.append(device.dict())
    save_data(devices_file, devices)
    change_json_struct(devices_file)
    return device

# PUT - Replace device
@router.put("/{device_id}", response_model=Device)
def replace_device(device_id: str, device: Device):
    """
    Replace an existing device identified by ID, updating its stored data.

    Searches the current list of devices for one matching `device_id`. If found,
    replaces the existing device entry with the incoming `device` data, persists
    the updated list, and returns the updated device. If no match is found, raises
    an HTTP 404 error.

    Args:
        device_id (str): Unique identifier of the device to replace.
        device (Device): Pydantic model containing the updated device information.

    Returns:
        Device: The updated device object.
    """
    existing = next((d for d in devices if d["id"] == device_id), None)
    if existing is None:
        raise HTTPException(status_code=404, detail="Device not found")
    devices[devices.index(existing)] = device.dict()
    save_data(devices_file, devices)
    return device

# DELETE - Remove device
@router.delete("/{device_id}")
def delete_device(device_id: str):
    """
    Delete the device with the given ID, returning a confirmation message.

    Looks up the device in the current list of devices using `device_id`.
    If the device is found, it is removed from the list, the data store is updated,
    and a success message is returned. If the device is not found, raises
    an HTTP 404 error indicating that the device could not be found.

    Args:
        device_id (str): Identifier of the device to be deleted.

    Returns:
        dict: A message confirming successful deletion
    """
    for idx, d in enumerate(devices):
        if d["id"] == device_id:
            deleted = devices.pop(idx)
            save_data(devices_file, devices)
            change_json_struct(devices_file)
            return {"success": True, "deleted": deleted}
    raise HTTPException(status_code=404, detail="Device not found")

# PATCH - Toggle enabled
@router.patch("/{device_id}/enabled", response_model=Device)
def toggle_enabled(device_id: str):
    """
    Toggle the 'enabled' status of the device identified by `device_id`.

    Finds the device in the current list. If found, flips its `enabled` boolean
    value, persists the change, and returns the updated device. If not found,
    returns an HTTP 404 error.

    Args:
        device_id (str): The unique identifier of the device to modify.

    Returns:
        Device: The device object after toggling its `enabled` status.
    """
    for device in devices:
        if device["id"] == device_id:
            device["enabled"] = not device["enabled"]
            save_data(devices_file, devices)
            return device
    raise HTTPException(status_code=404, detail="Device not found")

# PATCH- Toggle connected
@router.patch("/{device_id}/connected", response_model=Device)
def toggle_connected(device_id: str):
    """
    Toggle the 'connected' status of the device identified by `device_id`.

    Finds the device in the current list. If found, flips its `connected` boolean
    value, persists the change, and returns the updated device. If not found,
    returns an HTTP 404 error.

    Args:
        device_id (str): The unique identifier of the device to modify.

    Returns:
        Device: The device object after toggling its `connected` status.
    """
    for device in devices:
        if device["id"] == device_id:
            device["connected"] = not device["connected"]
            if not device["connected"]:
                device["enabled"] = False
            save_data(devices_file, devices)
            return device
    raise HTTPException(status_code=404, detail="Device not found")
