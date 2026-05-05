# CrisisGrid Backend - Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### 1. Verify Installation

```bash
cd crisis-negotiation
python validate_system.py
```

Expected output: **🎉 All systems operational! CrisisGrid is ready to run.**

### 2. Start the Server

```bash
cd crisis-negotiation/backend
python app.py
```

Expected: Flask server running on `http://localhost:5000`

### 3. Open the Dashboard

Navigate to: `http://localhost:5000`

---

## 📚 Key Documentation

| Document | Purpose |
|----------|---------|
| `IMPLEMENTATION_COMPLETE.md` | Complete feature list and validation |
| `CRISISGRID_INTEGRATION.md` | Architecture and integration details |
| `CRISIS_GRID.md` | Original requirements and design |

---

## 🔧 Development Guide

### Running a Simulation

```python
from backend.simulation_engine import SimulationEngine

engine = SimulationEngine(socketio=socketio)

# Start earthquake scenario
engine.start_simulation('earthquake', tick_interval=2.5)

# Control simulation
engine.pause_simulation()
engine.resume_simulation()
engine.stop_simulation()

# Adjust speed (1=normal, 2=2x faster, 0.5=half speed)
engine.set_speed(2.0)
```

### Accessing Historical Data

```python
from backend.database.db_manager import DatabaseManager

db = DatabaseManager('crisis_simulation.db')

# Get agent history
hospital_history = db.get_agent_history('hospital', limit=20)

# Get metrics over time
metrics = db.get_metrics(start_tick=0, end_tick=50)

# Get simulation summary
summary = db.get_simulation_summary()

# Get allocation at specific tick
allocations = db.get_allocation_summary(tick=42)
```

### Custom Agent Behavior

Agents are in `backend/agents/crisis_agents.py`:
- Modify `_apply_specific_disaster_effect()` for custom responses
- Adjust `base_priority`, `max_demand`, `min_demand`
- Change `negotiation_stance` (COOPERATIVE, COMPETITIVE, ADAPTIVE)

### Dependency Graph Customization

```python
from backend.dependency_graph import DependencyGraph, DependencyType

graph = DependencyGraph()

# Add custom dependency
graph.add_dependency(
    dependent_id='hospital',
    provider_id='powergrid',
    dep_type=DependencyType.CRITICAL
)
```

---

## 📊 API Output Structure

Every tick emits this structure to the frontend:

```javascript
{
  timestamp: "ISO8601",
  tick: 42,
  state: { /* system state */ },
  agents: [ /* 5 agent statuses */ ],
  allocations: [ /* resource distribution */ ],
  bids: [ /* negotiation bids */ ],
  metrics: {
    stability_score: 75.5,
    unmet_demand: 15.2,
    risk_level: 42.3,
    fairness_index: 68.9,
    system_health: 72.1,
    resource_utilization: 89.3,
    failure_risk: 28.5
  },
  cascade_risks: [ /* infrastructure risks */ ],
  explanations: [ /* human-readable analysis */ ],
  warnings: [ /* critical alerts */ ],
  events: [ /* crisis events */ ]
}
```

---

## 🔍 Debugging

### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Database

```bash
sqlite3 crisis_simulation.db
sqlite> SELECT COUNT(*) FROM agent_state_history;
sqlite> SELECT * FROM metrics LIMIT 5;
```

### Validate JSON Output

```python
from backend.api_output import APIOutputFormatter
import json

output = APIOutputFormatter.format_timestep_output(...)
json_str = json.dumps(output, indent=2)
print(json_str)
```

---

## 🎯 Common Tasks

### Add a New Metric

1. Add calculation to `backend/metrics.py`:
```python
@staticmethod
def calculate_my_metric(agents, allocations):
    return value
```

2. Add to `MetricsCalculator.calculate_all_metrics()`:
```python
metrics['my_metric'] = MetricsCalculator.calculate_my_metric(...)
```

3. Update API output in `backend/api_output.py`:
```python
'metrics': {
    ...
    'my_metric': round(metrics.get('my_metric', 0), 2),
}
```

### Modify Trust Score Evolution

Edit `backend/behavioral_ai.py`, `TrustScore.update()`:

```python
def update(self, fairness_factor, cooperation_factor, step):
    # Adjust weights here
    change = (fairness_factor * 0.3 + cooperation_factor * 0.2) * 10 - 2
    ...
```

### Add Cascade Prevention Logic

Edit `backend/dependency_graph.py`:

```python
def get_priority_adjusted_allocation(self, agents, allocations, crisis_severity):
    # Add custom reallocation logic here
    ...
```

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Imports failing | Run `validate_system.py` to check dependencies |
| Database errors | Delete `.db` files and restart |
| Agents not negotiating | Check `negotiation_stance` settings |
| Metrics all zero | Ensure agents have demands > 0 |
| WebSocket issues | Check Flask-SocketIO is installed: `pip install flask-socketio` |

---

## 📦 Required Dependencies

```bash
pip install flask flask-socketio python-socketio python-engineio flask-cors
```

---

## 🎮 Keyboard Controls (Frontend)

- **Play/Pause**: Spacebar
- **Speed Up**: +
- **Speed Down**: -
- **Stop**: ESC

---

## 📈 Performance Tips

1. **Increase tick_interval** for slower simulations:
   ```python
   engine.start_simulation('earthquake', tick_interval=5.0)
   ```

2. **Reduce database writes** by filtering events:
   Edit `simulation_engine.py` in `_tick()` method

3. **Use SQLite indexes** for faster queries:
   Database manager creates these automatically

4. **Monitor database size** during long simulations:
   ```bash
   ls -lh crisis_simulation.db
   ```

---

## 🚀 Next Steps

1. **Run validation**: `python validate_system.py`
2. **Start server**: `python backend/app.py`
3. **Open dashboard**: http://localhost:5000
4. **Choose scenario**: Select "Earthquake", "Flood", or "Blackout"
5. **Watch in real-time**: All metrics and agent states update every tick

---

## 📞 Support

- Check `CRISISGRID_INTEGRATION.md` for architecture details
- Review `validate_system.py` for working examples
- Inspect `backend/` source code comments
- Database schema in `backend/database/db_manager.py`

---

**Ready to simulate crisis negotiations!** 🎯

Launch the dashboard and watch autonomous agents negotiate resource allocation under pressure.
