"""
Crisis Scenario Definitions — Earthquake, Flood, and Grid Blackout.
Each scenario evolves over time with increasing/decreasing severity.
"""

import random
import math


class Scenario:
    def __init__(self, scenario_id, name, description, icon, max_severity, duration_steps):
        self.scenario_id = scenario_id
        self.name = name
        self.description = description
        self.icon = icon
        self.max_severity = max_severity
        self.duration_steps = duration_steps
        self.current_step = 0
        self.events = []
        self.is_active = False

    def start(self):
        self.current_step = 0
        self.is_active = True

    def get_current_state(self):
        """Returns current severity (0-1) and available power (MW)."""
        raise NotImplementedError

    def advance(self):
        """Move to next time step."""
        self.current_step += 1
        if self.current_step >= self.duration_steps:
            self.is_active = False

    def get_narrative_events(self, step):
        """Return narrative events occurring at this step."""
        return [e for e in self.events if e.get('step') == step]


class EarthquakeScenario(Scenario):
    """
    Earthquake: Rapid onset, peak damage, slow recovery.
    Power generation capacity drops sharply, then partially recovers.
    """
    def __init__(self):
        super().__init__(
            scenario_id="earthquake",
            name="Magnitude 7.2 Earthquake",
            description="A severe earthquake has struck the metropolitan area. Infrastructure is damaged and demand is surging.",
            icon="🌍",
            max_severity=0.85,
            duration_steps=60
        )
        self.magnitude = 7.2
        self.epicenter = "Downtown District"
        self.aftershock_probability = 0.15

        self.events = [
            {"step": 0, "type": "onset", "message": "🌍 EARTHQUAKE DETECTED — M7.2 at Downtown District! All systems on alert!", "severity": "fatal"},
            {"step": 3, "type": "damage", "message": "⚡ Power grid substations reporting damage — generation capacity dropping!", "severity": "error"},
            {"step": 5, "type": "surge", "message": "🏥 Hospitals reporting mass casualty event — demand surging!", "severity": "error"},
            {"step": 8, "type": "rescue", "message": "🚨 Emergency services deploying all units — power critical for dispatch!", "severity": "warning"},
            {"step": 12, "type": "water", "message": "💧 Water main breaks detected — treatment plants need extra power!", "severity": "warning"},
            {"step": 20, "type": "aftershock", "message": "🌍 AFTERSHOCK M5.1 — Additional infrastructure damage!", "severity": "error"},
            {"step": 30, "type": "recovery", "message": "🔧 Repair crews mobilized — beginning grid restoration...", "severity": "info"},
            {"step": 45, "type": "partial", "message": "✅ Partial grid restoration — some areas coming back online", "severity": "success"},
            {"step": 55, "type": "stabilize", "message": "🔋 Emergency generators deployed — situation stabilizing", "severity": "info"},
        ]

    def get_current_state(self):
        t = self.current_step
        duration = self.duration_steps

        # Severity: fast rise, slow decay
        if t < 5:
            severity = self.max_severity * (t / 5)
        elif t < 25:
            severity = self.max_severity
        else:
            # Recovery phase
            severity = self.max_severity * (1 - (t - 25) / (duration - 25)) * 0.7

        # Random aftershocks
        if t == 20:
            severity = min(1.0, severity + 0.15)

        # Available power drops with severity
        base_capacity = 250
        available_power = base_capacity * (1 - severity * 0.75)

        # Add noise
        noise = random.gauss(0, available_power * 0.03)
        available_power = max(40, available_power + noise)

        return {
            "severity": round(max(0, min(1, severity)), 3),
            "available_power": round(available_power, 1),
            "disaster_type": self.scenario_id,
            "step": self.current_step,
            "total_steps": self.duration_steps
        }


class FloodScenario(Scenario):
    """
    Flood: Gradual onset, sustained peak, gradual recession.
    Power availability drops steadily as substations flood.
    """
    def __init__(self):
        super().__init__(
            scenario_id="flood",
            name="Category 4 Flash Flood",
            description="Torrential rainfall has caused widespread flooding. Substations are at risk and water contamination is spreading.",
            icon="🌊",
            max_severity=0.75,
            duration_steps=70
        )
        self.water_level = 0.0  # meters above baseline
        self.events = [
            {"step": 0, "type": "warning", "message": "🌊 FLOOD WARNING ISSUED — Rivers breaching banks in 3 districts!", "severity": "warning"},
            {"step": 5, "type": "flooding", "message": "💧 Substations A and B reporting water ingress — power dropping!", "severity": "error"},
            {"step": 10, "type": "contamination", "message": "🚰 Water treatment plants contaminated — emergency purification needed!", "severity": "error"},
            {"step": 15, "type": "evacuation", "message": "🚦 Mandatory evacuation ordered — transport hub overwhelmed!", "severity": "warning"},
            {"step": 20, "type": "hospital", "message": "🏥 Hospital lower floors flooded — operations moved to upper floors", "severity": "error"},
            {"step": 35, "type": "peak", "message": "🌊 PEAK FLOOD LEVEL REACHED — Maximum infrastructure stress!", "severity": "fatal"},
            {"step": 50, "type": "recession", "message": "📉 Water levels beginning to recede — initiating recovery operations", "severity": "info"},
            {"step": 60, "type": "restore", "message": "⚡ Substation C coming back online — partial power restoration", "severity": "success"},
        ]

    def get_current_state(self):
        t = self.current_step
        duration = self.duration_steps

        # Slow rise, sustained peak, slow fall
        if t < 15:
            severity = self.max_severity * (t / 15) * 0.8
        elif t < 40:
            severity = self.max_severity * (0.8 + 0.2 * ((t - 15) / 25))
        elif t < 55:
            severity = self.max_severity  # Peak
        else:
            severity = self.max_severity * (1 - (t - 55) / (duration - 55) * 0.6)

        self.water_level = severity * 4.5  # meters

        # Power loss correlates with water level
        base_capacity = 250
        available_power = base_capacity * (1 - severity * 0.7)
        available_power = max(50, available_power + random.gauss(0, 5))

        return {
            "severity": round(max(0, min(1, severity)), 3),
            "available_power": round(available_power, 1),
            "disaster_type": self.scenario_id,
            "water_level": round(self.water_level, 2),
            "step": self.current_step,
            "total_steps": self.duration_steps
        }


class BlackoutScenario(Scenario):
    """
    Cascading Grid Failure: Starts small, cascades rapidly, very scarce power.
    Tests extreme shortage negotiation.
    """
    def __init__(self):
        super().__init__(
            scenario_id="blackout",
            name="Cascading Grid Failure",
            description="A cascading failure in the transmission network has triggered widespread blackouts. Available power is critically low.",
            icon="🔌",
            max_severity=0.95,
            duration_steps=50
        )
        self.cascade_level = 0
        self.events = [
            {"step": 0, "type": "trigger", "message": "🔌 GRID FAULT DETECTED — Substation 7 offline! Cascade risk HIGH!", "severity": "error"},
            {"step": 2, "type": "cascade", "message": "⚡ CASCADE IN PROGRESS — Substations 3, 7, 12 failed! Power dropping!", "severity": "fatal"},
            {"step": 4, "type": "emergency", "message": "🚨 EMERGENCY: 67% of city grid offline! Switching to emergency protocols!", "severity": "fatal"},
            {"step": 8, "type": "rationing", "message": "⚖️ Power rationing initiated — agents begin priority negotiation", "severity": "warning"},
            {"step": 15, "type": "backup", "message": "🔋 Emergency generators at hospitals activated — 2-hour capacity", "severity": "info"},
            {"step": 20, "type": "repair", "message": "🔧 Grid engineers working on substation restoration — ETA 45 minutes", "severity": "info"},
            {"step": 30, "type": "partial", "message": "⚡ Substation 3 partially restored — 30% additional capacity!", "severity": "success"},
            {"step": 40, "type": "restore", "message": "✅ Main grid restoration at 60% — crisis entering recovery phase", "severity": "success"},
        ]

    def get_current_state(self):
        t = self.current_step
        duration = self.duration_steps

        # Very fast onset
        if t < 4:
            severity = self.max_severity * (t / 4)
        elif t < 20:
            severity = self.max_severity * (1 - (t - 4) * 0.005)  # Slight improvement
        else:
            # Gradual restoration
            severity = self.max_severity * (1 - (t - 20) / (duration - 20) * 0.75)

        self.cascade_level = int(severity * 5)

        # Very low power during blackout
        base_capacity = 250
        available_power = base_capacity * (1 - severity * 0.85)
        available_power = max(20, available_power + random.gauss(0, 8))

        return {
            "severity": round(max(0, min(1, severity)), 3),
            "available_power": round(available_power, 1),
            "disaster_type": self.scenario_id,
            "cascade_level": self.cascade_level,
            "step": self.current_step,
            "total_steps": self.duration_steps
        }


SCENARIOS = {
    "earthquake": EarthquakeScenario,
    "flood": FloodScenario,
    "blackout": BlackoutScenario
}
