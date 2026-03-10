from flask import Flask, render_template, Response, request, jsonify
from flask_cors import CORS
import cv2
from camera_operations import CameraOperations
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
camera_ops = CameraOperations()

@app.route('/')
def index():
    return render_template('ptzconfiguration.html')

@app.route('/api/camera_operations/move', methods=['POST'])
def move_camera():
    data = request.json
    ip = data.get('ip')
    username = data.get('username')
    password = data.get('password')
    direction = data.get('direction')
    
    if not all([ip, username, password, direction]):
        return jsonify({"error": "Missing required parameters"}), 400
    
    try:
        camera_ops.move_camera(ip, username, password, direction)
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/camera_operations/stop', methods=['POST'])
def stop_camera():
    data = request.json
    ip = data.get('ip')
    username = data.get('username')
    password = data.get('password')
    
    if not all([ip, username, password]):
        return jsonify({"error": "Missing required parameters"}), 400
    
    try:
        camera_ops.stop_camera(ip, username, password)
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/camera_operations/video_feed')
def video_feed():
    ip = request.args.get('ip')
    username = request.args.get('username')
    password = request.args.get('password')
    
    if not all([ip, username, password]):
        return "Missing camera credentials", 400
    
    try:
        return Response(
            camera_ops.generate_frames(ip, username, password),
            mimetype='multipart/x-mixed-replace; boundary=frame'
        )
    except Exception as e:
        return str(e), 500

@app.route('/api/camera_operations/check_stream_status')
def check_stream_status():
    ip = request.args.get('ip')
    if not ip:
        return jsonify({"error": "Missing IP address"}), 400
    
    status = camera_ops.is_stream_active(ip)
    return jsonify({"status": "active" if status else "inactive"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True) 