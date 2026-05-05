"""
All 5 Autonomous Crisis Agents — each with unique behavior, priority, and disaster responses.

BUG FIX: All disaster effects now compute from self.base_max_demand / self.base_min_demand
(the original constructor values) instead of self.max_demand / self.min_demand.
This prevents demands from compounding multiplicatively on every tick.
"""

from .base_agent import BaseAgent, AgentState, NegotiationStance


class HospitalAgent(BaseAgent):
    """
    Hospitals: Highest priority. Life-critical systems.
    Cannot go below minimum demand without patient fatalities.
    Adaptive stance — will escalate aggressively when critical.
    """
    def __init__(self):
        super().__init__(
            agent_id="hospital",
            name="City Hospital Network",
            icon="🏥",
            color="#ef4444",
            base_priority=95,
            max_demand=85.0,   # MW
            min_demand=45.0,   # MW — ICU, life support, operating rooms
            negotiation_stance=NegotiationStance.ADAPTIVE
        )
        self.num_patients = 1200
        self.icu_beds_at_risk = 0

    def _health_decay_rate(self):
        return 8.0  # Reduced from 12 — hospitals have backup generators

    def _apply_specific_disaster_effect(self, disaster_type, severity):
        # Always compute FROM base values — never from already-modified values
        if disaster_type == "earthquake":
            self.max_demand = min(110, self.base_max_demand * (1 + severity * 0.25))
            self.min_demand = min(self.max_demand * 0.65, self.base_min_demand * (1 + severity * 0.15))
            self.priority = min(100, self.base_priority + severity * 5)
        elif disaster_type == "flood":
            self.max_demand = min(105, self.base_max_demand * (1 + severity * 0.15))
            self.min_demand = min(self.max_demand * 0.65, self.base_min_demand * (1 + severity * 0.10))
            self.priority = min(100, self.base_priority + severity * 3)
        elif disaster_type == "blackout":
            self.max_demand = self.base_max_demand
            self.min_demand = min(self.max_demand * 0.65, self.base_min_demand * 1.05)
            self.priority = 100
        else:
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand

        self.icu_beds_at_risk = max(0, int(50 * (1 - self.allocated_power / self.max_demand)))

    def _get_rationale(self):
        if self.state == AgentState.FAILURE:
            return f"🚨 CRITICAL: {self.icu_beds_at_risk} ICU patients at risk! IMMEDIATE power required!"
        elif self.state == AgentState.CRITICAL:
            return f"⚠️ Hospital on backup generators — {self.num_patients} patients, {self.icu_beds_at_risk} ICU at risk"
        elif self.state == AgentState.ALERT:
            return f"Hospital on reduced capacity — {self.num_patients} patients being served"
        else:
            return f"Hospital operating normally — serving {self.num_patients} patients"


class EmergencyServicesAgent(BaseAgent):
    """
    Emergency Services: Police, Fire, Rescue.
    Competitive negotiator — must maintain operational capacity.
    """
    def __init__(self):
        super().__init__(
            agent_id="emergency",
            name="Emergency Services Hub",
            icon="🚨",
            color="#f97316",
            base_priority=88,
            max_demand=60.0,
            min_demand=30.0,
            negotiation_stance=NegotiationStance.COMPETITIVE
        )
        self.base_active_units = 45
        self.active_units = 45
        self.dispatch_capacity = 100.0  # %

    def _health_decay_rate(self):
        return 6.0

    def _apply_specific_disaster_effect(self, disaster_type, severity):
        # Always compute FROM base values
        if disaster_type == "earthquake":
            self.max_demand = min(80, self.base_max_demand * (1 + severity * 0.30))
            self.min_demand = min(self.max_demand * 0.65, self.base_min_demand * (1 + severity * 0.20))
            self.active_units = int(self.base_active_units * (1 + severity * 0.5))
            self.priority = min(100, self.base_priority + severity * 8)
        elif disaster_type == "flood":
            self.max_demand = min(75, self.base_max_demand * (1 + severity * 0.20))
            self.min_demand = min(self.max_demand * 0.65, self.base_min_demand * (1 + severity * 0.15))
            self.active_units = int(self.base_active_units * (1 + severity * 0.35))
            self.priority = min(100, self.base_priority + severity * 6)
        elif disaster_type == "blackout":
            self.max_demand = min(70, self.base_max_demand * (1 + severity * 0.15))
            self.min_demand = self.base_min_demand
            self.active_units = self.base_active_units
            self.priority = min(100, self.base_priority + severity * 4)
        else:
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
            self.active_units = self.base_active_units

        ratio = self.allocated_power / self.max_demand if self.max_demand > 0 else 1.0
        self.dispatch_capacity = max(0, ratio * 100)

    def _get_rationale(self):
        if self.state == AgentState.FAILURE:
            return f"🚨 Emergency dispatch OFFLINE — {self.active_units} units stranded!"
        elif self.state == AgentState.CRITICAL:
            return f"Emergency capacity at {self.dispatch_capacity:.0f}% — {self.active_units} units active"
        else:
            return f"Emergency services nominal — {self.active_units} units at {self.dispatch_capacity:.0f}% capacity"


class WaterSystemAgent(BaseAgent):
    """
    Water Treatment & Distribution: Essential for hygiene and fire suppression.
    Cooperative negotiator — willing to reduce non-essential pumping.
    """
    def __init__(self):
        super().__init__(
            agent_id="water",
            name="Water Treatment System",
            icon="💧",
            color="#3b82f6",
            base_priority=75,
            max_demand=55.0,
            min_demand=20.0,
            negotiation_stance=NegotiationStance.COOPERATIVE
        )
        self.pump_stations_online = 8
        self.water_pressure = 100.0  # %
        self.contamination_risk = 0.0  # %

    def _health_decay_rate(self):
        return 3.0  # Water has buffer tanks

    def _apply_specific_disaster_effect(self, disaster_type, severity):
        # Always compute FROM base values
        if disaster_type == "earthquake":
            self.max_demand = min(70, self.base_max_demand * (1 + severity * 0.20))
            self.min_demand = self.base_min_demand  # Minimum stays fixed
            self.contamination_risk = severity * 30
            self.pump_stations_online = max(1, int(8 * (1 - severity * 0.4)))
        elif disaster_type == "flood":
            self.max_demand = min(75, self.base_max_demand * (1 + severity * 0.30))
            self.min_demand = min(self.max_demand * 0.5, self.base_min_demand * (1 + severity * 0.10))
            self.contamination_risk = severity * 60
            self.priority = min(100, self.base_priority + severity * 8)
        elif disaster_type == "blackout":
            self.max_demand = self.base_max_demand * (1 + severity * 0.08)
            self.min_demand = self.base_min_demand
        else:
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand

        ratio = self.allocated_power / self.max_demand if self.max_demand > 0 else 1.0
        self.water_pressure = max(0, ratio * 100)
        self.contamination_risk = max(0, min(100, self.contamination_risk + (1 - ratio) * 15))

    def _get_rationale(self):
        if self.contamination_risk > 50:
            return f"💧 Contamination risk {self.contamination_risk:.0f}%! Pumps needed for treatment"
        elif self.state == AgentState.CRITICAL:
            return f"Water pressure at {self.water_pressure:.0f}% — {self.pump_stations_online} pump stations online"
        else:
            return f"Water system stable — {self.pump_stations_online} stations, pressure {self.water_pressure:.0f}%"


class PowerGridAgent(BaseAgent):
    """
    Power Grid Control: Manages generation & distribution.
    Adaptive — balances between generating and consuming.
    """
    def __init__(self):
        super().__init__(
            agent_id="powergrid",
            name="Power Grid Control",
            icon="⚡",
            color="#eab308",
            base_priority=70,
            max_demand=70.0,
            min_demand=25.0,
            negotiation_stance=NegotiationStance.ADAPTIVE
        )
        self.generation_capacity = 300.0
        self.online_generators = 5
        self.grid_stability = 100.0
        self.renewable_fraction = 0.35

    def _health_decay_rate(self):
        return 5.0

    def _apply_specific_disaster_effect(self, disaster_type, severity):
        # Always compute FROM base values
        if disaster_type == "earthquake":
            self.online_generators = max(2, int(5 * (1 - severity * 0.4)))
            self.generation_capacity = self.online_generators * 60
            self.grid_stability = max(25, 100 - severity * 45)
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        elif disaster_type == "flood":
            self.generation_capacity = max(80, 300 * (1 - severity * 0.25))
            self.grid_stability = max(35, 100 - severity * 35)
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        elif disaster_type == "blackout":
            self.online_generators = max(2, int(5 * (1 - severity * 0.5)))
            self.generation_capacity = max(60, self.online_generators * 60)
            self.grid_stability = max(15, 100 - severity * 65)
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        else:
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand

    def _get_rationale(self):
        if self.state == AgentState.FAILURE:
            return f"⚡ Grid COLLAPSE — only {self.online_generators} generators online!"
        elif self.grid_stability < 50:
            return f"Grid unstable ({self.grid_stability:.0f}%) — {self.generation_capacity:.0f}MW available"
        else:
            return f"Grid managing {self.generation_capacity:.0f}MW across {self.online_generators} generators"


class TransportHubAgent(BaseAgent):
    """
    Transport & Communications Hub: Lowest priority but needed for evacuation.
    Cooperative — first to offer concessions to higher-priority agents.
    """
    def __init__(self):
        super().__init__(
            agent_id="transport",
            name="Transport & Comms Hub",
            icon="🚦",
            color="#8b5cf6",
            base_priority=55,
            max_demand=45.0,
            min_demand=12.0,
            negotiation_stance=NegotiationStance.COOPERATIVE
        )
        self.traffic_lights_online = 150
        self.evacuation_routes_open = 8
        self.comms_towers_active = 12

    def _health_decay_rate(self):
        return 2.5  # Most resilient — lowest priority

    def _apply_specific_disaster_effect(self, disaster_type, severity):
        # Always compute FROM base values
        if disaster_type == "earthquake":
            self.evacuation_routes_open = max(1, int(8 * (1 - severity * 0.5)))
            self.priority = min(80, self.base_priority + severity * 12)
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        elif disaster_type == "flood":
            self.evacuation_routes_open = max(1, int(8 * (1 - severity * 0.6)))
            self.priority = min(75, self.base_priority + severity * 8)
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        elif disaster_type == "blackout":
            self.comms_towers_active = max(2, int(12 * (1 - severity * 0.3)))
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand
        else:
            self.max_demand = self.base_max_demand
            self.min_demand = self.base_min_demand

        ratio = self.allocated_power / self.max_demand if self.max_demand > 0 else 1.0
        self.traffic_lights_online = max(0, int(150 * ratio * 0.9))

    def _get_rationale(self):
        if self.evacuation_routes_open < 3:
            return f"🚦 Only {self.evacuation_routes_open} evacuation routes! Comms towers: {self.comms_towers_active}"
        elif self.state == AgentState.CRITICAL:
            return f"Transport degraded — {self.traffic_lights_online} signals, {self.evacuation_routes_open} evac routes"
        else:
            return f"Transport normal — {self.traffic_lights_online} signals, {self.comms_towers_active} comms towers"
