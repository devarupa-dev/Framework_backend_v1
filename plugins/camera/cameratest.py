# test_camera_manager.py
import cv2
import time
from utils.camera_manager import CameraManager  # your file with CameraManager class

CAM_CONFIG_PATH = "config\camera.json"  # path to your JSON config

manager = CameraManager(CAM_CONFIG_PATH)

try:
    while True:
        manager.update_cameras()  # hot add/remove/update

        # Show frames for all active cameras
        for cam_id, frame_data in manager.frame_dict.items():
            if frame_data and frame_data.frame is not None:
                cv2.imshow(f"Device {cam_id} Feed", frame_data.frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        time.sleep(0.01)
except KeyboardInterrupt:
    pass
finally:
    # Stop all cameras cleanly
    for thread in list(manager.camera_threads.values()):
        thread.stop()
        thread.join()
    cv2.destroyAllWindows()
