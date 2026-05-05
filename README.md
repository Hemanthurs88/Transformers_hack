# 🚨 CrisisGrid — Multi-Agent Crisis Response System

CrisisGrid simulates how critical infrastructure systems (hospital, power, water, etc.) **negotiate resources in real-time during disasters** using autonomous agents.

---

## 🧠 Problem

During disasters, systems operate independently → causing:

* inefficient resource usage
* delayed response
* cascading failures

CrisisGrid introduces **AI-driven coordination** between systems.

---

## ⚙️ Key Features

* 🤖 **Autonomous Agents**
  5 agents with priorities, states, and negotiation strategies

* 🧠 **Behavioral AI**
  Trust scores + memory → adaptive decisions

* 🔗 **Dependency Graph**
  Models real-world dependencies (power → water → hospital)
  Prevents cascading failures

* 📊 **Real-Time Metrics**
  Stability, risk, fairness, system health

* 💾 **Database (SQLite)**
  Stores full simulation history

* 📡 **Live API Output**
  JSON per timestep (state, agents, metrics, alerts)
  → defined in 

---

## 🏗️ Architecture

```id="y7cv9s"
Simulation Engine
   ↓
Agents + Negotiation
   ↓
Behavioral AI + Dependency Graph
   ↓
Metrics + Database
   ↓
API → Frontend
```

---

## 🚀 Quick Start

```bash id="p6o1o6"
git clone <repo-url>
cd crisis-negotiation
pip install -r requirements.txt
python validate_system.py
```

Expected: ✅ System operational (see )

Run server:

```bash id="tk6b9c"
cd backend
python app.py
```

Open: http://localhost:5000

---

## 🎮 Run Simulation

```python id="9y3y0k"
from backend.simulation_engine import SimulationEngine

engine = SimulationEngine(socketio=socketio)
engine.start_simulation('earthquake', tick_interval=2.5)
```

---

## 📁 Structure

```id="4jrg3d"
backend/
├── simulation_engine.py
├── behavioral_ai.py
├── dependency_graph.py
├── metrics.py
├── api_output.py
├── database/
├── agents/
└── negotiation/

validate_system.py
requirements.txt
```

---

## 📈 Performance

* ~13ms per tick overhead
* Handles 1000+ ticks efficiently

---

## ⚠️ Limitations

* SQLite (not scalable)
* No ML-based prediction yet
* No distributed agents

---

## 🚀 Future Work

* ML demand prediction
* Distributed architecture
* Scenario replay system

---

## 👨‍💻 Author

Hemanth Raje Urs HK

---
## 📷 Images
<p></p>

<img width="1912" height="993" alt="Screenshot 2026-05-05 135211" src="https://github.com/user-attachments/assets/1f934dfb-e61b-4997-b6ee-5e21bfde4388" />
<p></p>
<p></p>
<img width="1912" height="1072" alt="image" src="https://github.com/user-attachments/assets/75007735-83ad-465a-8383-4dc48efc109f" />



