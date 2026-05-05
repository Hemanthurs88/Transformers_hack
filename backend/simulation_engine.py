"""
Simulation Engine — Orchestrates agents, scenarios, and negotiation rounds.
"""

import time
import threading
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from agents.crisis_agents import (
    HospitalAgent, EmergencyServicesAgent, WaterSystemAgent,
    PowerGridAgent, TransportHubAgent
)
from negotiation.protocol import NegotiationProtocol
from scenarios.scenarios import SCENARIOS

# Import new modules
try:
    from database.db_manager import DatabaseManager
    from metrics import MetricsCalculator
    from api_output import APIOutputFormatter
    from dependency_graph import DependencyGraph
    HAS_ADVANCED_FEATURES = True
except ImportError as e:
    print(f"Warning: Advanced features not available: {e}")
    HAS_ADVANCED_FEATURES = False


class SimulationEngine:
    def __init__(self, socketio=None):
        self.socketio = socketio
        self.agents = []
        self.protocol = NegotiationProtocol()
        self.scenario = None
        self.is_running = False
        self.is_paused = False
        self.tick_interval = 2.5   # seconds between simulation ticks
        self.current_tick = 0
        self.simulation_thread = None
        self.total_events_emitted = 0

        # Time-series data for charting
        self.power_history = {
            "labels": [],
            "available": [],
            "hospital": [],
            "emergency": [],
            "water": [],
            "powergrid": [],
            "transport": []
        }
        self.health_history = {
            "labels": [],
            "hospital": [],
            "emergency": [],
            "water": [],
            "powergrid": [],
            "transport": []
        }
        
        # Advanced features (database, metrics, dependency graph)
        if HAS_ADVANCED_FEATURES:
            self.db_manager = DatabaseManager()
            self.dependency_graph = DependencyGraph()
            self.metrics_history = {
                'stability': [],
                'risk': [],
                'unmet_demand': [],
                'fairness': [],
                'health': []
            }
            self.cascade_risks = []
            self.recommendations = []
        else:
            self.db_manager = None
            self.dependency_graph = None
            self.metrics_history = None

    def _reset_agents(self):
        """Create fresh agent instances."""
        self.agents = [
            HospitalAgent(),
            EmergencyServicesAgent(),
            WaterSystemAgent(),
            PowerGridAgent(),
            TransportHubAgent()
        ]

    def _reset_history(self):
        self.power_history = {"labels": [], "available": [], "hospital": [],
                              "emergency": [], "water": [], "powergrid": [], "transport": []}
        self.health_history = {"labels": [], "hospital": [], "emergency": [],
                               "water": [], "powergrid": [], "transport": []}
        self.protocol = NegotiationProtocol()
        self.current_tick = 0
        self.total_events_emitted = 0
        
        # Reset advanced features
        if HAS_ADVANCED_FEATURES and self.db_manager:
            self.db_manager.clear_simulation()
            self.db_manager.store_agents(self.agents)
            self.metrics_history = {
                'stability': [],
                'risk': [],
                'unmet_demand': [],
                'fairness': [],
                'health': []
            }
            self.cascade_risks = []
            self.recommendations = []

    def start_simulation(self, scenario_id, tick_interval=2.5):
        """Start a new simulation with the given scenario."""
        if self.is_running:
            self.stop_simulation()
            time.sleep(0.5)

        self.tick_interval = tick_interval
        self._reset_agents()
        self._reset_history()

        # Create scenario
        scenario_class = SCENARIOS.get(scenario_id)
        if not scenario_class:
            raise ValueError(f"Unknown scenario: {scenario_id}")

        self.scenario = scenario_class()
        self.scenario.start()
        self.is_running = True
        self.is_paused = False

        # Start simulation loop in background thread
        self.simulation_thread = threading.Thread(
            target=self._simulation_loop, daemon=True
        )
        self.simulation_thread.start()

        return {
            "status": "started",
            "scenario": scenario_id,
            "scenario_name": self.scenario.name,
            "agents": [a.to_dict() for a in self.agents]
        }

    def stop_simulation(self):
        self.is_running = False
        self.is_paused = False

    def pause_simulation(self):
        self.is_paused = True

    def resume_simulation(self):
        self.is_paused = False

    def set_speed(self, speed):
        """Speed: 0.5=slow, 1=normal, 2=fast, 4=very fast."""
        self.tick_interval = max(0.5, 2.5 / speed)

    def _simulation_loop(self):
        """Main simulation loop running in background thread."""
        while self.is_running and self.scenario.is_active:
            if self.is_paused:
                time.sleep(0.2)
                continue

            try:
                self._tick()
            except Exception as e:
                print(f"Simulation error at tick {self.current_tick}: {e}")
                import traceback
                traceback.print_exc()

            time.sleep(self.tick_interval)

        # Simulation ended
        if self.socketio:
            if HAS_ADVANCED_FEATURES and APIOutputFormatter and self.db_manager:
                summary = APIOutputFormatter.format_simulation_summary(self.agents, self.db_manager)
            else:
                summary = {
                    "total_ticks": self.current_tick,
                    "final_health": {a.agent_id: round(a.health, 1) for a in self.agents},
                    "failure_counts": {a.agent_id: a.failure_count for a in self.agents},
                    "message": "Simulation complete. Crisis resolved."
                }
            
            self.socketio.emit('simulation_ended', summary)
        
        self.is_running = False

    def _tick(self):
        """Execute one simulation tick."""
        self.current_tick += 1
        label = f"T{self.current_tick}"

        # Get scenario state
        scenario_state = self.scenario.get_current_state()
        severity = scenario_state['severity']
        available_power = scenario_state['available_power']
        disaster_type = scenario_state['disaster_type']

        # Apply disaster effects to all agents
        for agent in self.agents:
            agent.apply_disaster_effect(disaster_type, severity)
            agent.reset_for_new_round()

        # Run negotiation round
        allocations, events = self.protocol.run_negotiation_round(
            self.agents, available_power, severity, disaster_type
        )
        
        # Apply cascading failure prevention if available
        if HAS_ADVANCED_FEATURES and self.dependency_graph:
            allocations = self.dependency_graph.get_priority_adjusted_allocation(
                self.agents, allocations, severity
            )
            # Detect cascade risks
            self.cascade_risks = self.dependency_graph.detect_cascading_failures(
                self.agents, allocations
            )
            # Rerun cascade report
            cascade_report = self.dependency_graph.get_cascade_report(self.agents, allocations)

        # Get stats
        stats = self.protocol.get_summary_stats(self.agents, allocations)
        
        # Calculate metrics if available
        if HAS_ADVANCED_FEATURES and MetricsCalculator:
            system_state_data = {
                'scenario_id': scenario_state.get('scenario_id'),
                'disaster_type': disaster_type,
                'severity': severity,
                'available_power': available_power,
                'total_demand': sum(a.current_demand for a in self.agents),
                'deficit': max(0, sum(a.current_demand for a in self.agents) - available_power),
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            metrics = MetricsCalculator.calculate_all_metrics(
                self.agents, allocations, available_power, severity, self.cascade_risks
            )
            
            # Record metrics history
            for metric_name in self.metrics_history:
                metric_key = metric_name.replace('_', '') if metric_name != 'unmet_demand' else 'unmet_demand'
                if metric_key == 'stability':
                    self.metrics_history[metric_name].append(metrics.get('stability_score', 0))
                elif metric_key == 'risk':
                    self.metrics_history[metric_name].append(metrics.get('risk_level', 0))
                elif metric_key == 'unmet_demand':
                    self.metrics_history[metric_name].append(metrics.get('unmet_demand', 0))
                elif metric_key == 'fairness':
                    self.metrics_history[metric_name].append(metrics.get('fairness_index', 0))
                elif metric_key == 'health':
                    self.metrics_history[metric_name].append(metrics.get('system_health', 0))
            
            # Get recommendations
            self.recommendations = MetricsCalculator.get_health_recommendations(metrics, self.agents)
            
            # Store negotiation data for database
            negotiation_data = []
            for agent in self.agents:
                negotiation_data.append({
                    'agent_id': agent.agent_id,
                    'bid': agent.current_demand,
                    'round': agent.rounds_in_negotiation,
                    'response': agent.negotiation_history[-1]['response'] if agent.negotiation_history else 'INITIAL',
                    'rationale': agent._get_rationale()
                })
            
            # Store in database
            if self.db_manager:
                try:
                    self.db_manager.store_tick(
                        self.current_tick,
                        self.agents,
                        allocations,
                        system_state_data,
                        events,
                        metrics,
                        negotiation_data
                    )
                except Exception as e:
                    print(f"Database error: {e}")
        else:
            metrics = {}
            negotiation_data = []
            system_state_data = scenario_state

        # Get narrative events for this step
        narrative = self.scenario.get_narrative_events(self.scenario.current_step)
        for n in narrative:
            events.insert(0, {
                "type": "narrative",
                "message": n['message'],
                "severity": n.get('severity', 'info')
            })

        # Record history for charts
        self._record_history(label, available_power, allocations)

        # Emit to frontend
        if self.socketio:
            # Try advanced format first, fall back to simple format on any error
            payload = None
            if HAS_ADVANCED_FEATURES and APIOutputFormatter:
                try:
                    payload = APIOutputFormatter.format_timestep_output(
                        self.current_tick,
                        self.agents,
                        allocations,
                        system_state_data,
                        events,
                        metrics,
                        self.cascade_risks,
                        negotiation_data,
                        self.recommendations
                    )
                    payload['power_history'] = self.power_history
                    payload['health_history'] = self.health_history
                    payload['progress'] = round(
                        self.scenario.current_step / self.scenario.duration_steps * 100, 1
                    )
                except Exception as e:
                    print(f"APIOutputFormatter error (using fallback): {e}")
                    payload = None

            if payload is None:
                # Simple reliable fallback payload
                payload = {
                    "tick": self.current_tick,
                    "scenario_state": scenario_state,
                    "agents": [a.to_dict() for a in self.agents],
                    "allocations": {k: round(v, 2) for k, v in allocations.items()},
                    "negotiation_events": events[-20:],
                    "stats": stats,
                    "power_history": self.power_history,
                    "health_history": self.health_history,
                    "progress": round(
                        self.scenario.current_step / self.scenario.duration_steps * 100, 1
                    )
                }

            self.socketio.emit('tick_update', payload)

        # Advance scenario
        self.scenario.advance()

    def _record_history(self, label, available_power, allocations):
        """Record time-series data for charts."""
        # Keep last 40 data points
        max_points = 40

        def append_trim(lst, val):
            lst.append(val)
            if len(lst) > max_points:
                lst.pop(0)

        append_trim(self.power_history['labels'], label)
        append_trim(self.power_history['available'], round(available_power, 1))

        for agent_id in ['hospital', 'emergency', 'water', 'powergrid', 'transport']:
            append_trim(self.power_history[agent_id], round(allocations.get(agent_id, 0), 1))

        append_trim(self.health_history['labels'], label)
        for agent in self.agents:
            append_trim(self.health_history[agent.agent_id], round(agent.health, 1))

    def get_status(self):
        """Get current simulation status."""
        return {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "current_tick": self.current_tick,
            "scenario_name": self.scenario.name if self.scenario else None,
            "agents": [a.to_dict() for a in self.agents],
            "power_history": self.power_history,
            "health_history": self.health_history
        }
