"""
Flask + SocketIO Application Server
Serves the frontend and provides WebSocket API for real-time simulation.
"""

import os
import sys

from flask import Flask, send_from_directory, jsonify, request
from flask_socketio import SocketIO, emit
from flask_cors import CORS

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulation_engine import SimulationEngine

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.config['SECRET_KEY'] = 'crisis-negotiation-secret-2024'
CORS(app)

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode='threading',
    logger=False,
    engineio_logger=False
)

# Global simulation engine
simulation = SimulationEngine(socketio=socketio)


# ─── HTTP Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

@app.route('/api/scenarios')
def get_scenarios():
    return jsonify({
        "scenarios": [
            {
                "id": "earthquake",
                "name": "Magnitude 7.2 Earthquake",
                "description": "Severe seismic event causing infrastructure damage and mass casualties.",
                "icon": "🌍",
                "duration": 60,
                "difficulty": "Hard"
            },
            {
                "id": "flood",
                "name": "Category 4 Flash Flood",
                "description": "Torrential flooding threatening substations and water systems.",
                "icon": "🌊",
                "duration": 70,
                "difficulty": "Medium"
            },
            {
                "id": "blackout",
                "name": "Cascading Grid Failure",
                "description": "Catastrophic grid cascade leaving 80% of the city without power.",
                "icon": "🔌",
                "duration": 50,
                "difficulty": "Extreme"
            }
        ]
    })

@app.route('/api/status')
def get_status():
    return jsonify(simulation.get_status())


# ─── WebSocket Events ─────────────────────────────────────────────────────────

@socketio.on('connect')
def handle_connect():
    print(f"Client connected: {request.sid}")
    emit('connected', {
        "message": "Connected to Crisis Negotiation System",
        "status": simulation.get_status()
    })

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Client disconnected: {request.sid}")

@socketio.on('start_simulation')
def handle_start(data):
    scenario_id = data.get('scenario_id', 'earthquake')
    speed = data.get('speed', 1.0)
    try:
        result = simulation.start_simulation(scenario_id, tick_interval=2.5/speed)
        emit('simulation_started', result, broadcast=True)
        print(f"Started simulation: {scenario_id}")
    except Exception as e:
        emit('error', {"message": str(e)})

@socketio.on('stop_simulation')
def handle_stop(data):
    simulation.stop_simulation()
    emit('simulation_stopped', {"message": "Simulation stopped"}, broadcast=True)

@socketio.on('pause_simulation')
def handle_pause(data):
    simulation.pause_simulation()
    emit('simulation_paused', {"message": "Simulation paused"}, broadcast=True)

@socketio.on('resume_simulation')
def handle_resume(data):
    simulation.resume_simulation()
    emit('simulation_resumed', {"message": "Simulation resumed"}, broadcast=True)

@socketio.on('set_speed')
def handle_speed(data):
    speed = data.get('speed', 1.0)
    simulation.set_speed(speed)
    emit('speed_changed', {"speed": speed})


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print("  Crisis Negotiation System — Backend Server")
    print("  Open http://localhost:5000 in your browser")
    print("=" * 60)
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
