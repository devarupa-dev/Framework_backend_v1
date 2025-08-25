from fastapi import WebSocket, APIRouter, WebSocketDisconnect
from utils.helper_functions import filter_log_by_flags

router = APIRouter(tags=["Logs"])

logs_file = r"route\logs.txt"

@router.websocket("/logs/ws/show_logs")
async def websocket_logs(websocket: WebSocket):
    """
    WebSocket endpoint that streams application logs to a connected client,
    supporting client-side filtering based on log attributes.

    The client is expected to send a JSON payload upon connection, containing
    boolean flags for filtering the logs, e.g.:

        {
            "system_logs": true,
            "processed_logs": false,
            "error_logs": false
        }

    After receiving this filter configuration, the server should:
      1. Accept the WebSocket connection.
      2. Listen for the initial JSON filter message from the client.
      3. Validate the presence and types of the expected boolean flags.
      4. Stream log entries filtered according to these flags.
      5. Handle clients disconnecting by catching WebSocketDisconnect exceptions,
         ensuring the connection is closed gracefully.
    """

    await websocket.accept()
    try:
        while True:
        # In case you want to listen for updates to flags via the client:
            flags = await websocket.receive_json()

            log_data = filter_log_by_flags(flags, logs_file)
            await websocket.send_json({"logs": log_data})

    except WebSocketDisconnect:
        print("Client disconnected")





