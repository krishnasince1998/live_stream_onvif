import cv2
from onvif import ONVIFCamera
import os
import logging

logger = logging.getLogger(__name__)

class CameraOperations:
    def __init__(self):
        self.active_streams = {}
        self.camera_instances = {}
        self.wsdl_path = os.path.join(os.path.dirname(__file__), 'wsdl')
        logger.info(f"WSDL path: {self.wsdl_path}")

    def _get_camera_instance(self, ip, username, password):
        try:
            key = f"{ip}_{username}_{password}"
            if key not in self.camera_instances:
                logger.debug(f"Creating new camera instance for {ip}")
                camera = ONVIFCamera(ip, 80, username, password, self.wsdl_path)
                media = camera.create_media_service()
                ptz = camera.create_ptz_service()
                profile = media.GetProfiles()[0]
                self.camera_instances[key] = {
                    'camera': camera,
                    'media': media,
                    'ptz': ptz,
                    'profile': profile,
                    'token': profile.token
                }
                logger.debug(f"Camera instance created successfully for {ip}")
            return self.camera_instances[key]
        except Exception as e:
            logger.error(f"Error creating camera instance: {str(e)}")
            raise

    def move_camera(self, ip, username, password, direction, speed=0.5):
        try:
            logger.debug(f"Moving camera {direction} with speed {speed}")
            camera_data = self._get_camera_instance(ip, username, password)
            ptz = camera_data['ptz']
            token = camera_data['token']

            request = ptz.create_type("ContinuousMove")
            request.ProfileToken = token
            request.Velocity = ptz.GetStatus({"ProfileToken": token}).Position

            # Reset movement values
            request.Velocity.PanTilt.x = 0
            request.Velocity.PanTilt.y = 0
            request.Velocity.Zoom = None

            if direction in ["left", "right", "up", "down"]:
                request.Velocity.Zoom = None
                if direction == "left":
                    request.Velocity.PanTilt.x = -speed
                elif direction == "right":
                    request.Velocity.PanTilt.x = speed
                elif direction == "up":
                    request.Velocity.PanTilt.y = speed
                elif direction == "down":
                    request.Velocity.PanTilt.y = -speed
            elif direction in ["zoom_in", "zoom_out"]:
                request.Velocity.Zoom = ptz.GetStatus({"ProfileToken": token}).Position.Zoom
                if direction == "zoom_in":
                    request.Velocity.Zoom.x = speed
                elif direction == "zoom_out":
                    request.Velocity.Zoom.x = -speed

            logger.debug(f"Executing PTZ move command: {direction}")
            ptz.ContinuousMove(request)
            logger.debug("PTZ move command executed successfully")
        except Exception as e:
            logger.error(f"Error moving camera: {str(e)}")
            raise

    def stop_camera(self, ip, username, password):
        try:
            logger.debug("Stopping camera movement")
            camera_data = self._get_camera_instance(ip, username, password)
            ptz = camera_data['ptz']
            token = camera_data['token']

            request = ptz.create_type("Stop")
            request.ProfileToken = token
            request.PanTilt = True
            request.Zoom = True
            ptz.Stop(request)
            logger.debug("Camera stopped successfully")
        except Exception as e:
            logger.error(f"Error stopping camera: {str(e)}")
            raise

    def generate_frames(self, ip, username, password):
        try:
            encoded_password = password.replace("@", "%40")
            rtsp_url = f"rtsp://{username}:{encoded_password}@{ip}:554"
            logger.debug(f"Starting video stream for {ip}")
            
            if ip in self.active_streams:
                raise Exception("Stream already active")

            self.active_streams[ip] = True
            cap = cv2.VideoCapture(rtsp_url)
            
            if not cap.isOpened():
                del self.active_streams[ip]
                raise Exception("Could not open video stream")

            try:
                frame_skip = 2
                frame_count = 0

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        logger.error("Failed to read frame")
                        break

                    frame_count += 1
                    if frame_count % frame_skip != 0:
                        continue

                    frame = cv2.resize(frame, (800, 600))
                    _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
                    frame_bytes = buffer.tobytes()

                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            finally:
                cap.release()
                if ip in self.active_streams:
                    del self.active_streams[ip]
                logger.debug(f"Video stream stopped for {ip}")
        except Exception as e:
            logger.error(f"Error in generate_frames: {str(e)}")
            raise

    def is_stream_active(self, ip):
        return ip in self.active_streams 