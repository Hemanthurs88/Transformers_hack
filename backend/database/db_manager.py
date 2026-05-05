"""
Database Manager — SQLite persistence layer for CrisisGrid.
Stores agent data, system state, allocations, and simulation logs.
"""

import sqlite3
import json
import threading
from datetime import datetime
from pathlib import Path


class DatabaseManager:
    """Manages SQLite database for crisis simulation persistence."""
    
    def __init__(self, db_path="crisis_simulation.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_schema()
    
    def _init_schema(self):
        """Initialize database schema on first run."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Agents table — core agent profile and state
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    agent_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    icon TEXT,
                    color TEXT,
                    base_priority REAL,
                    max_demand REAL,
                    min_demand REAL,
                    negotiation_stance TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Agent state history — timestep-by-timestep
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_state_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tick INTEGER NOT NULL,
                    agent_id TEXT NOT NULL,
                    health REAL,
                    stress_level REAL,
                    state TEXT,
                    priority REAL,
                    current_demand REAL,
                    allocated_power REAL,
                    trust_score REAL,
                    memory_log TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
                )
            """)
            
            # Allocations — resource distribution per timestep
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tick INTEGER NOT NULL,
                    agent_id TEXT NOT NULL,
                    allocated_power REAL,
                    demand REAL,
                    shortage REAL,
                    satisfaction_ratio REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
                )
            """)
            
            # System state — global system metrics per timestep
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_state (
                    tick INTEGER PRIMARY KEY,
                    scenario_id TEXT,
                    disaster_type TEXT,
                    severity REAL,
                    available_power REAL,
                    total_demand REAL,
                    deficit REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Events — narrative and significant events
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tick INTEGER NOT NULL,
                    event_type TEXT,
                    agent_id TEXT,
                    message TEXT,
                    severity TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
                )
            """)
            
            # Negotiation logs — bids, responses, outcomes
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS negotiation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tick INTEGER NOT NULL,
                    round_number INTEGER,
                    agent_id TEXT NOT NULL,
                    bid REAL,
                    response TEXT,
                    rationale TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
                )
            """)
            
            # Metrics — simulation-wide metrics per timestep
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    tick INTEGER PRIMARY KEY,
                    stability_score REAL,
                    unmet_demand REAL,
                    risk_level REAL,
                    fairness_index REAL,
                    system_health REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for fast queries
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_state_tick ON agent_state_history(tick)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_state_agent ON agent_state_history(agent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_allocations_tick ON allocations(tick)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_tick ON events(tick)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_negotiations_tick ON negotiation_logs(tick)")
            
            conn.commit()
            conn.close()
    
    def store_agents(self, agents):
        """Store agent definitions (called once per simulation start)."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            for agent in agents:
                cursor.execute("""
                    INSERT OR REPLACE INTO agents 
                    (agent_id, name, icon, color, base_priority, max_demand, min_demand, negotiation_stance)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    agent.agent_id,
                    agent.name,
                    agent.icon,
                    agent.color,
                    agent.base_priority,
                    agent.max_demand,
                    agent.min_demand,
                    agent.stance.value
                ))
            
            conn.commit()
            conn.close()
    
    def store_tick(self, tick, agents, allocations, system_state, events, metrics, negotiation_data):
        """
        Atomic store of all data for one simulation tick.
        Called once per timestep.
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                # Store system state
                cursor.execute("""
                    INSERT OR REPLACE INTO system_state
                    (tick, scenario_id, disaster_type, severity, available_power, total_demand, deficit)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    tick,
                    system_state.get('scenario_id'),
                    system_state.get('disaster_type'),
                    system_state.get('severity'),
                    system_state.get('available_power'),
                    system_state.get('total_demand'),
                    system_state.get('deficit')
                ))
                
                # Store agent states
                for agent in agents:
                    memory_log = getattr(agent, 'memory_log', [])
                    cursor.execute("""
                        INSERT INTO agent_state_history
                        (tick, agent_id, health, stress_level, state, priority, current_demand,
                         allocated_power, trust_score, memory_log)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        tick,
                        agent.agent_id,
                        agent.health,
                        agent.stress_level,
                        agent.state.value,
                        agent.priority,
                        agent.current_demand,
                        agent.allocated_power,
                        getattr(agent, 'trust_score', 50.0),
                        json.dumps(memory_log.get_summary(limit=10) if hasattr(memory_log, 'get_summary') else memory_log[-10:])  # Keep last 10 entries
                    ))
                
                # Store allocations
                total_demand = 0
                for agent_id, allocated in allocations.items():
                    agent = next((a for a in agents if a.agent_id == agent_id), None)
                    if agent:
                        demand = agent.current_demand
                        shortage = max(0, demand - allocated)
                        satisfaction = allocated / demand if demand > 0 else 1.0
                        total_demand += demand
                        
                        cursor.execute("""
                            INSERT INTO allocations
                            (tick, agent_id, allocated_power, demand, shortage, satisfaction_ratio)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (tick, agent_id, allocated, demand, shortage, satisfaction))
                
                # Store events
                for event in events:
                    cursor.execute("""
                        INSERT INTO events
                        (tick, event_type, agent_id, message, severity)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        tick,
                        event.get('type'),
                        event.get('agent_id'),
                        event.get('message'),
                        event.get('severity', 'info')
                    ))
                
                # Store negotiation logs
                for neg_entry in negotiation_data:
                    cursor.execute("""
                        INSERT INTO negotiation_logs
                        (tick, round_number, agent_id, bid, response, rationale)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        tick,
                        neg_entry.get('round'),
                        neg_entry.get('agent_id'),
                        neg_entry.get('bid'),
                        neg_entry.get('response'),
                        neg_entry.get('rationale')
                    ))
                
                # Store metrics
                cursor.execute("""
                    INSERT OR REPLACE INTO metrics
                    (tick, stability_score, unmet_demand, risk_level, fairness_index, system_health)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    tick,
                    metrics.get('stability_score'),
                    metrics.get('unmet_demand'),
                    metrics.get('risk_level'),
                    metrics.get('fairness_index'),
                    metrics.get('system_health')
                ))
                
                conn.commit()
            
            except Exception as e:
                conn.rollback()
                print(f"Database error at tick {tick}: {e}")
                raise
            
            finally:
                conn.close()
    
    def get_agent_history(self, agent_id, limit=None):
        """Retrieve state history for an agent."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = """
                SELECT tick, health, stress_level, state, priority, allocated_power, trust_score
                FROM agent_state_history
                WHERE agent_id = ?
                ORDER BY tick
            """
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query, (agent_id,))
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'tick': r[0],
                    'health': r[1],
                    'stress_level': r[2],
                    'state': r[3],
                    'priority': r[4],
                    'allocated_power': r[5],
                    'trust_score': r[6]
                }
                for r in rows
            ]
    
    def get_allocation_summary(self, tick):
        """Get all allocations for a specific tick."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT agent_id, allocated_power, demand, shortage, satisfaction_ratio
                FROM allocations
                WHERE tick = ?
            """, (tick,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'agent_id': r[0],
                    'allocated': r[1],
                    'demand': r[2],
                    'shortage': r[3],
                    'satisfaction': r[4]
                }
                for r in rows
            ]
    
    def get_metrics(self, start_tick=0, end_tick=None):
        """Retrieve metrics across tick range."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = "SELECT * FROM metrics WHERE tick >= ?"
            params = [start_tick]
            
            if end_tick:
                query += " AND tick <= ?"
                params.append(end_tick)
            
            query += " ORDER BY tick"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'tick': r[0],
                    'stability_score': r[1],
                    'unmet_demand': r[2],
                    'risk_level': r[3],
                    'fairness_index': r[4],
                    'system_health': r[5]
                }
                for r in rows
            ]
    
    def get_simulation_summary(self):
        """Get overall simulation statistics."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(DISTINCT tick) FROM system_state")
            total_ticks = cursor.fetchone()[0]
            
            cursor.execute("SELECT MAX(tick) FROM system_state")
            max_tick = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT 
                    AVG(stability_score), 
                    AVG(risk_level), 
                    AVG(system_health)
                FROM metrics
            """)
            avg_stability, avg_risk, avg_health = cursor.fetchone()
            
            conn.close()
            
            return {
                'total_ticks': total_ticks or 0,
                'final_tick': max_tick or 0,
                'avg_stability': avg_stability or 0,
                'avg_risk': avg_risk or 0,
                'avg_health': avg_health or 0
            }
    
    def clear_simulation(self):
        """Clear all data for a fresh simulation."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Clear all tables except agents
            cursor.execute("DELETE FROM agent_state_history")
            cursor.execute("DELETE FROM allocations")
            cursor.execute("DELETE FROM system_state")
            cursor.execute("DELETE FROM events")
            cursor.execute("DELETE FROM negotiation_logs")
            cursor.execute("DELETE FROM metrics")
            
            conn.commit()
            conn.close()
