import importlib
import multiprocessing as mp
import traceback

def db_worker(db_queue: mp.Queue, db_config: dict):
    try:
        db_module_name = db_config.get("db_module", "plugins.db.db_postgres")
        db_class_name = db_config.get("db_class", "PostgresDatabase")

        module = importlib.import_module(db_module_name)
        db_class = getattr(module, db_class_name)
        from plugins.db.db_base import Database
        if not issubclass(db_class, Database):
            raise TypeError(f"{db_class_name} does not inherit from Database")

        db = db_class(db_config)

    except Exception as e:
        print(f"Error initializing DB: {e}")
        return

    try:
        while True:
            task = db_queue.get()
            if task == "STOP":
                break
            try:
                if isinstance(task, dict) and "query" in task:
                    query = task["query"]
                    params = task.get("params", None)
                    db.execute(query, params)
            except Exception as e:
                print(f"DB worker error: {e}")
                traceback.print_exc()
    finally:
        db.close()
























# import importlib
# import multiprocessing as mp
# import traceback
# import time
# from typing import Dict, Any


# def load_db_class(module_path: str, class_name: str):
#     try:
#         module = importlib.import_module(module_path)
#         cls = getattr(module, class_name)
#         from plugins.db.db_base import Database
#         if not issubclass(cls, Database):
#             raise TypeError(f"{class_name} does not subclass Database")
#         return cls
#     except Exception as e:
#         print(f"DB Plugin load error: {module_path}.{class_name} - {e}")
#         raise


# class DBWorkerBase:
#     def __init__(self, module_path: str, class_name: str, config: dict):
#         DBClass = load_db_class(module_path, class_name)
#         self.db = DBClass(config)

#     def close(self):
#         self.db.close()


# def insert_worker(insert_queue: mp.Queue, module_path: str, class_name: str, config: dict):
#     dbw = DBWorkerBase(module_path, class_name, config)
#     while True:
#         try:
#             task = insert_queue.get(timeout=5)
#         except Exception:
#             continue

#         if task == "STOP":
#             dbw.close()
#             break

#         try:
#             print("taskkkk",task["query"]["query"])
#             print("params",task["params"])#["params"])
#             dbw.db.execute(task["query"], task.get("params",None))
#         except Exception as e:
#             print("Insert worker error:", e)
#             traceback.print_exc()
#     dbw.close()


# def query_worker(query_queue: mp.Queue, result_queue: mp.Queue, module_path: str, class_name: str, config: dict):
#     dbw = DBWorkerBase(module_path, class_name, config)
#     while True:
#         try:
#             task = query_queue.get(timeout=5)
#         except Exception:
#             continue

#         if task == "STOP":
#             dbw.close()
#             break

#         try:
#             q = task["query"]
#             params = task.get("params")
#             mode = task.get("mode", "all")

#             if mode == "one":
#                 result = dbw.db.query_all(q, params)
#             else:
#                 result = dbw.db.query_all(q, params)

#             result_queue.put({"id": task.get("id"), "result": result})

#         except Exception as e:
#             print("Query worker error:", e)
#             traceback.print_exc()
#     dbw.close()


# class DBManager:
#     def __init__(self, config: Dict[str, Any]):
#         self.insert_queue = mp.Queue()
#         self.query_queue = mp.Queue()
#         self.result_queue = mp.Queue()

#         module_path = config["module"]
#         class_name = config["class"]
#         db_config = config["config"]

#         self.insert_proc = mp.Process(
#             target=insert_worker,
#             args=(self.insert_queue, module_path, class_name, db_config),
#         )
#         self.query_proc = mp.Process(
#             target=query_worker,
#             args=(self.query_queue, self.result_queue, module_path, class_name, db_config),
#         )

#         self.insert_proc.start()
#         self.query_proc.start()

#     def insert(self, query: str, params: tuple = None):
#         self.insert_queue.put({"query": query, "params": params})

#     def query(self, query: str, params: tuple = None, mode: str = "all", qid: str = None):
#         self.query_queue.put({"query": query, "params": params, "mode": mode, "id": qid})

#     def get_result(self):
#         try:
#             return self.result_queue.get_nowait()
#         except Exception:
#             return None

#     def close(self):
#         self.insert_queue.put("STOP")
#         self.query_queue.put("STOP")
#         self.insert_proc.join()
#         self.query_proc.join()
