import uvicorn
from fastapi import FastAPI
import threading
import multiprocessing as mp
import time
import cv2, websockets
from utils.camera_manager import CameraManager
from utils.db_worker import  db_worker
from utils.task_worker import task_worker, TaskManager
from utils.utilities import load_json
from route import devices, users, plugin, log, application
from utils import helper_functions
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import websockets
import json
from typing import Protocol
import base64

lock = threading.Lock()

cammanager = None
taskmanager = None
frame_queue = asyncio.Queue()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Who can talk to this API? "*" = everyone
    allow_credentials=True,       # Allow cookies/auth headers
    allow_methods=["*"],          # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],          # Allow all request headers
)

# Flags for queued updates
pending_updates = {
    "cameras": False,
    "tasks": False
}

CONNECTED_CLIENTS = set()

def main(cameras_path, recipe_path, db_config_path):
    global cammanager, taskmanager

    db_config = load_json(db_config_path)
    db_queue = mp.Queue()
    db_process = mp.Process(target=db_worker, args=(db_queue, db_config))
    db_process.start()

    cammanager = CameraManager(cameras_path)
    cammanager.update_cameras()

    taskmanager = TaskManager(recipe_path, task_worker)
    taskmanager.update_tasks()

    try:
        while True:
            # Handle queued updates from API
            if pending_updates["cameras"]:
                with lock:
                    cammanager.update_cameras()
                pending_updates["cameras"] = False

            if pending_updates["tasks"]:
                with lock:
                    taskmanager.update_tasks()
                pending_updates["tasks"] = False

            # Send frame objects from cameras to tasks
            with lock:
                for task_id in taskmanager.recipe_task_ids:
                    task_meta = taskmanager.recipe_config[task_id]
                    cam_id = task_meta.get("camera_id")
                    if cam_id in cammanager.frame_dict and task_id in taskmanager.input_queues:
                        frame_obj = cammanager.frame_dict.get(cam_id)
                        if frame_obj is not None and not taskmanager.input_queues[task_id].full():
                            taskmanager.input_queues[task_id].put(frame_obj)
                    # elif cam_id in cammanager.frame_dict and task_id not in taskmanager.input_queues:
                    #     # print("Entered input frame queue....")
                    #     frame_obj = cammanager.frame_dict.get(cam_id)
                    #     if frame_obj is not None:
                    #         # print(frame_obj)
                    #         asyncio.run_coroutine_threadsafe(
                    #         frame_queue.put({"No_Task_ID": frame_obj}),
                    #         loop
                    #     )

            # Display task outputs
            with lock:
                output_items = list(taskmanager.output_queues.items())

            for task_id, out_q in output_items:
                while not out_q.empty():
                    t_id, result = out_q.get()
                    annotated = result.get("frame")
                    if annotated is not None:
                        _, buf = cv2.imencode('.jpg', cv2.resize(annotated, (320, 240)))
                        
                        asyncio.run_coroutine_threadsafe(
                            frame_queue.put({t_id: base64.b64encode(buf).decode('utf-8')}),
                            loop
                        )
                        cv2.namedWindow(f"Task: {t_id}",cv2.WINDOW_NORMAL)
                        cv2.imshow(f"Task: {t_id}", annotated)
                    query = result.get("query")
                    if query:
                        db_queue.put({"query": query, "params": result.get("params")})

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
            time.sleep(0.01)

    finally:
        # Cleanup
        print("Stopping process")
        for task_id, q in taskmanager.input_queues.items():
            try:
                q.put("STOP")
            except:
                pass
        for p in taskmanager.running_tasks.values():
            p.join(timeout=2)
            if p.is_alive():
                p.terminate()
                p.join()
        for t in cammanager.camera_threads.values():
            t.stop()
            t.join()
        db_queue.put("STOP")
        db_process.join()
        # db_manager.close()
        cv2.destroyAllWindows()

async def broadcaster(frame_queue: asyncio.Queue):
    while True:
        if CONNECTED_CLIENTS:
            frame_dict = await frame_queue.get()
            try:
                # Broadcast to all clients
                websockets.broadcast(CONNECTED_CLIENTS, json.dumps({"frame": frame_dict}))

            except (TypeError, ValueError) as e:
                print(f"Failed to serialize dict: {e}")
                continue
        else:
            await asyncio.sleep(0.1)

async def websocket_handler(websocket):
    path = websocket.request.path   

    if path == "/frames":
        CONNECTED_CLIENTS.add(websocket)
        try:
            async for message in websocket:
                print(f"Received from {path}: {message}")
        finally:
            CONNECTED_CLIENTS.remove(websocket)
    else:
        
        await websocket.close()
        print(f"Connection closed (invalid path: {path})")

async def serve_websocket(frame_queue: asyncio.Queue):
    async with websockets.serve(websocket_handler, "0.0.0.0" , 8000):
        print("WebSocket server started on ws://localhost:8000 (single client mode)")
        # Start broadcaster in background
        asyncio.create_task(broadcaster(frame_queue))
        await asyncio.Future()

# def main(cameras_path, recipe_path, db_config_path):
#     global cammanager, taskmanager

#     db_config = load_json(db_config_path)
#     db_queue = mp.Queue()
#     db_process = mp.Process(target=db_worker, args=(db_queue, db_config))
#     db_process.start()

#     cammanager = CameraManager(cameras_path)
#     cammanager.update_cameras()

#     taskmanager = TaskManager(recipe_path, task_worker)
#     taskmanager.update_tasks()

#     try:
#         while True:
#             # Handle queued updates from API
#             if pending_updates["cameras"]:
#                 with lock:
#                     cammanager.update_cameras()
#                 pending_updates["cameras"] = False

#             if pending_updates["tasks"]:
#                 with lock:
#                     taskmanager.update_tasks()
#                 pending_updates["tasks"] = False

#             with lock:
#                 app_camera_dict = {}

#                 # collect camera data grouped by application (using module as app name)
#                 for task_id in taskmanager.recipe_task_ids:
#                     task_meta = taskmanager.recipe_config[task_id]
#                     app_name = task_id   # use module as application identifier
#                     cameraids = task_meta.get("camera_id")

#                     for cam_id in cameraids:
#                         if cam_id in cammanager.frame_dict:
#                             frame_obj = cammanager.frame_dict.get(cam_id)
#                             print(frame_obj)
#                             if frame_obj is not None:
#                                 if app_name not in app_camera_dict:
#                                     app_camera_dict[app_name] = {}
#                                 app_camera_dict[app_name][cam_id] = frame_obj

#                 # push into task queues
#                 for task_id in taskmanager.recipe_task_ids:
#                     task_meta = taskmanager.recipe_config[task_id]
#                     app_name = task_id

#                     if task_id in taskmanager.input_queues and not taskmanager.input_queues[task_id].full():
#                         if app_name in app_camera_dict:
#                             print(app_camera_dict[app_name])
#                             time.sleep(10)
#                         # if app_name in app_camera_dict:
#                         #     taskmanager.input_queues[task_id].put((app_camera_dict[app_name]))
#                         #     print(app_camera_dict[app_name])
#                         #     import sys
#                         #     sys.exit()

#             # Display task outputs
#             with lock:
#                 output_items = list(taskmanager.output_queues.items())

#             for task_id, out_q in output_items:
#                 while not out_q.empty():
#                     t_id, result = out_q.get()
#                     annotated = result.get("frame")
#                     if annotated is not None:
#                         cv2.namedWindow(f"Task: {t_id}", cv2.WINDOW_NORMAL)
#                         cv2.imshow(f"Task: {t_id}", annotated)
#                     query = result.get("query")
#                     if query:
#                         db_queue.put({"query": query, "params": result.get("params")})

#             if cv2.waitKey(1) & 0xFF == ord("q"):
#                 break
#             time.sleep(0.01)

#     finally:
#         # Cleanup
#         print("Stopping process")
#         for task_id, q in taskmanager.input_queues.items():
#             try:
#                 q.put("STOP")
#             except:
#                 pass
#         for p in taskmanager.running_tasks.values():
#             p.join(timeout=2)
#             if p.is_alive():
#                 p.terminate()
#                 p.join()
#         for t in cammanager.camera_threads.values():
#             t.stop()
#             t.join()
#         db_queue.put("STOP")
#         db_process.join()
#         # db_manager.close()
#         cv2.destroyAllWindows()

def start_server():
    uvicorn.run(app, host="0.0.0.0", port=8080)

# # API endpoints now just set flags
# @app.post("/update_cameras")
# def update_cameras_api():
#     pending_updates["cameras"] = True
#     return {"status": "queued"}

# @app.post("/update_tasks")
# def update_tasks_api():
#     pending_updates["tasks"] = True
#     return {"status": "queued"}

app.include_router(devices.router)
app.include_router(users.router)
app.include_router(plugin.router)
app.include_router(log.router)
app.include_router(application.router)
app.include_router(helper_functions.router)

@app.get("/")
def home():
    print("All API's are running")

if __name__ == "__main__":
    print("Started")
    cameras_path = "config/cameras.json"
    recipe_path = "config/recipe_final.json"
    db_config_path = "config/db_settings.json"

    frame_queue = asyncio.Queue()

    if hasattr(frame_queue, '_queue'):
        frame_queue._queue.clear()
    print(f"Frame queue cleared (size: {frame_queue.qsize()})")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Start async event loop in background thread
    threading.Thread(
        target=lambda: (asyncio.set_event_loop(loop), loop.run_forever()),
        daemon=True
    ).start()
    print("LOOP event set")
    # Schedule frame_execution task
    asyncio.run_coroutine_threadsafe(serve_websocket(frame_queue), loop)
    print("ASYNC thread safe")
    main_thread = threading.Thread(
        target=main, 
        args=(cameras_path, recipe_path, db_config_path),
        daemon=True
    )
    server_thread = threading.Thread(
        target=start_server,
        daemon=True
    )
    
    main_thread.start()
    print("main thread started")
    server_thread.start()

    print("Server thread started")

    main_thread.join()
    server_thread.join()
