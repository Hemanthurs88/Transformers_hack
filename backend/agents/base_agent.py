"""
Base Agent Class — Abstract foundation for all crisis infrastructure agents.
Each agent represents an autonomous entity that can negotiate power allocation.
"""

import random
import time
from enum import Enum
from abc import ABC, abstractmethod
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


class AgentState(Enum):
    NORMAL = "normal"
    ALERT = "alert"
    CRITICAL = "critical"
    FAILURE = "failure"


class NegotiationStance(Enum):
    COOPERATIVE = "cooperative"   # Willing to sacrifice some demand
    COMPETITIVE = "competitive"   # Holds firm on demand
    ADAPTIVE = "adaptive"         # Changes stance based on crisis level


class BaseAgent(ABC):
    def __init__(self, agent_id, name, icon, color, base_priority,
                 max_demand, min_demand, negotiation_stance):
        self.agent_id = agent_id
        self.name = name
        self.icon = icon
        self.color = color

        # Priority (higher = more critical, gets resources first)
        self.base_priority = base_priority
        self.priority = base_priority

        # Power demand in MW — store originals so disaster effects don't compound each tick
        self.base_max_demand = max_demand     # FIXED baseline — never modified
        self.base_min_demand = min_demand     # FIXED baseline — never modified
        self.max_demand = max_demand          # Current (disaster-adjusted) want
        self.min_demand = min_demand          # Current (disaster-adjusted) minimum
        self.current_demand = max_demand      # Current ask in negotiation
        self.allocated_power = max_demand     # What we actually got
        self.previous_allocated = max_demand

        # State machine
        self.state = AgentState.NORMAL
        self.health = 100.0       # 0-100%
        self.stress_level = 0.0   # 0-100%, builds up under shortage

        # Negotiation
        self.stance = negotiation_stance
        self.concessions_made = 0
        self.rounds_in_negotiation = 0
        self.negotiation_history = []

        # Statistics
        self.total_shortage_time = 0
        self.failure_count = 0
        self.creation_time = time.time()
        
        # Behavioral AI (trust scores, memory, adaptive behavior)
        try:
            from behavioral_ai import AdaptiveBehavior
            self.behavioral_ai = AdaptiveBehavior(self)
            self.trust_score = self.behavioral_ai.trust_score.get_score()
            self.memory_log = self.behavioral_ai.memory_log
        except ImportError:
            # Behavioral AI optional if not available
            self.behavioral_ai = None
            self.trust_score = 50.0
            self.memory_log = None

    def update_state_from_allocation(self, allocated):
        """Update agent state based on power allocation received."""
        self.previous_allocated = self.allocated_power
        self.allocated_power = allocated
        ratio = allocated / self.max_demand if self.max_demand > 0 else 1.0

        # Update stress — builds slow, recovers fast when allocation is good
        if ratio < 0.4:
            self.stress_level = min(100, self.stress_level + 8)
        elif ratio < 0.7:
            self.stress_level = min(100, self.stress_level + 3)
        else:
            self.stress_level = max(0, self.stress_level - 15)

        # Update health — only decays when BELOW minimum, recovers otherwise
        if allocated < self.min_demand:
            shortfall_ratio = (self.min_demand - allocated) / self.min_demand
            decay = self._health_decay_rate() * shortfall_ratio
            self.health = max(0, self.health - decay)
            self.total_shortage_time += 1
        else:
            # Good allocation — recover health steadily
            self.health = min(100, self.health + 3)

        # State transitions — FAILURE only when health actually hits zero
        old_state = self.state
        if self.health <= 0:
            self.state = AgentState.FAILURE
            if old_state != AgentState.FAILURE:
                self.failure_count += 1
        elif ratio < 0.55 or self.stress_level > 75:
            self.state = AgentState.CRITICAL
        elif ratio < 0.80 or self.stress_level > 45:
            self.state = AgentState.ALERT
        else:
            self.state = AgentState.NORMAL

    def _health_decay_rate(self):
        """How fast health decays when under minimum power."""
        return 5.0  # Override in subclasses

    def make_proposal(self, available_power, crisis_severity):
        """Generate a power demand proposal for this round of negotiation."""
        self.rounds_in_negotiation += 1

        if self.stance == NegotiationStance.COOPERATIVE:
            # Willing to reduce demand based on crisis
            reduction = crisis_severity * 0.3
            self.current_demand = max(
                self.min_demand,
                self.max_demand * (1 - reduction)
            )
        elif self.stance == NegotiationStance.COMPETITIVE:
            # Always asks for max unless in failure risk
            if self.state == AgentState.CRITICAL:
                self.current_demand = self.max_demand
            else:
                self.current_demand = self.max_demand * 1.1  # Ask for more
        elif self.stance == NegotiationStance.ADAPTIVE:
            # Adapts based on own state
            if self.state == AgentState.FAILURE:
                self.current_demand = self.max_demand * 1.2  # Desperate
            elif self.state == AgentState.CRITICAL:
                self.current_demand = self.max_demand
            elif self.state == AgentState.ALERT:
                self.current_demand = self.max_demand * 0.9
            else:
                self.current_demand = self.max_demand * 0.8

        # Add small noise for realism
        noise = random.uniform(-0.05, 0.05)
        self.current_demand = max(self.min_demand, self.current_demand * (1 + noise))

        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "demand": round(self.current_demand, 2),
            "minimum": round(self.min_demand, 2),
            "priority": self.priority,
            "state": self.state.value,
            "health": round(self.health, 1),
            "stress": round(self.stress_level, 1),
            "rationale": self._get_rationale()
        }

    def _get_rationale(self):
        """Human-readable reason for the demand."""
        if self.state == AgentState.FAILURE:
            return f"{self.name} is FAILING — emergency power required!"
        elif self.state == AgentState.CRITICAL:
            return f"{self.name} critically low — cannot reduce further"
        elif self.state == AgentState.ALERT:
            return f"{self.name} under stress — requesting stable allocation"
        else:
            return f"{self.name} operating nominally"

    def accept_allocation(self, allocated):
        """Respond to a proposed allocation — accept or counter."""
        ratio = allocated / self.current_demand if self.current_demand > 0 else 1.0

        if ratio >= 0.95:
            response = "ACCEPT"
        elif allocated >= self.min_demand and self.stance == NegotiationStance.COOPERATIVE:
            response = "ACCEPT"  # Cooperative accepts min viable
            self.concessions_made += 1
        elif allocated >= self.min_demand * 0.9:
            response = "COUNTER"
        else:
            response = "REJECT"

        record = {
            "round": self.rounds_in_negotiation,
            "proposed": round(allocated, 2),
            "response": response,
            "demanded": round(self.current_demand, 2)
        }
        self.negotiation_history.append(record)
        return response

    def apply_disaster_effect(self, disaster_type, severity):
        """Modify agent behavior based on disaster type."""
        self._apply_specific_disaster_effect(disaster_type, severity)

    @abstractmethod
    def _apply_specific_disaster_effect(self, disaster_type, severity):
        """Override in subclasses to handle disaster-specific logic."""
        pass

    def reset_for_new_round(self):
        """Reset per-round negotiation counters."""
        self.rounds_in_negotiation = 0

    def to_dict(self):
        """Serialize agent state to dict for frontend."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "icon": self.icon,
            "color": self.color,
            "priority": round(self.priority, 1),
            "max_demand": round(self.max_demand, 2),
            "min_demand": round(self.min_demand, 2),
            "current_demand": round(self.current_demand, 2),
            "allocated_power": round(self.allocated_power, 2),
            "state": self.state.value,
            "health": round(self.health, 1),
            "stress_level": round(self.stress_level, 1),
            "concessions_made": self.concessions_made,
            "failure_count": self.failure_count,
            "stance": self.stance.value,
            "satisfaction": round(
                (self.allocated_power / self.max_demand * 100) if self.max_demand > 0 else 100, 1
            )
        }
