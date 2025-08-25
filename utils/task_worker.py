import importlib
import traceback
import multiprocessing as mp
from typing import Dict,Any
# import cv2
import os
import json

def task_worker(task_id: str, module_path: str, class_name: str, config: dict,
                input_queue: mp.Queue, output_queue: mp.Queue):
    try:
        module = importlib.import_module(module_path)
        task_class = getattr(module, class_name)
        task_instance = task_class(config)
    except Exception as e:
        print(f"Error initializing task {task_id}: {e}")
        traceback.print_exc()
        return

    while True:
        item = input_queue.get()
        if isinstance(item, str) and item== "STOP":
            break
        frame_obj = item
        try:
            result = task_instance.run(frame_obj)
            output_queue.put((task_id, result))
        except Exception as e:
            print(f"Error in task {task_id}: {e}")
            traceback.print_exc()

class TaskManager:
    def __init__(self, recipe_path: str, task_worker):
        self.recipe_path = recipe_path
        self.task_worker = task_worker
        self.running_tasks: Dict[str, mp.Process] = {}
        self.input_queues: Dict[str, mp.Queue] = {}
        self.output_queues: Dict[str, mp.Queue] = {}

    def load_json(self, path: str):
        if not os.path.exists(path):
            print(f"Config file not found: {path}")
            return []
        with open(path, "r") as f:
            return json.load(f)

    def update_tasks(self):
        recipe_list = self.load_json(self.recipe_path)
        self.recipe_config = {
            entry["task_id"]: {
                "camera_id": entry["camera_id"],
                "module": entry["application"]["module"],
                "type": entry["application"]["type"],
                "config": entry["application"]["config"]
            }
            for entry in recipe_list
        }

        self.recipe_task_ids = set(self.recipe_config.keys())
        self.current_task_ids = set(self.running_tasks.keys())

        # Start new or updated tasks
        for task_id in self.recipe_task_ids:
            task_meta = self.recipe_config[task_id]
            module_path = task_meta.get("module")
            class_name = task_meta.get("type")
            config = task_meta.get("config", {})

            if task_id not in self.running_tasks:
                print(f"Starting task: {task_id}")
                in_q = mp.Queue(maxsize=1)
                out_q = mp.Queue(maxsize=1)
                p = mp.Process(target=self.task_worker, args=(task_id, module_path, class_name, config, in_q, out_q))
                p.start()

                self.running_tasks[task_id] = p
                self.input_queues[task_id] = in_q
                self.output_queues[task_id] = out_q
            else:
                # Optional: restart logic if config changed
                pass

        # Stop removed tasks
        removed_tasks = self.current_task_ids - self.recipe_task_ids
        for task_id in removed_tasks:
            print(f"Stopping removed task: {task_id}")
            try:
                self.input_queues[task_id].put("STOP")
            except:
                pass

            self.running_tasks[task_id].join(timeout=2)
            if self.running_tasks[task_id].is_alive():
                self.running_tasks[task_id].terminate()
                self.running_tasks[task_id].join()

            del self.running_tasks[task_id]
            del self.input_queues[task_id]
            del self.output_queues[task_id]

            # try:
            #     cv2.destroyWindow(f"Task: {task_id}")
            # except cv2.error:
            #     pass