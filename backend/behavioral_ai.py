"""
Behavioral AI Module — Trust scores, memory logs, and adaptive decision-making.
Modifies agent behavior based on past interactions and system fairness.
"""

from enum import Enum
from datetime import datetime
from collections import deque


class BehaviorProfile:
    """Encapsulates behavioral traits for an agent."""
    
    def __init__(self, risk_tolerance=0.5, cooperation_level=0.5, urgency_bias=0.5):
        """
        risk_tolerance: 0.0 (risk-averse) to 1.0 (risk-seeking)
        cooperation_level: 0.0 (selfish) to 1.0 (altruistic)
        urgency_bias: 0.0 (patient) to 1.0 (impatient)
        """
        self.risk_tolerance = max(0, min(1, risk_tolerance))
        self.cooperation_level = max(0, min(1, cooperation_level))
        self.urgency_bias = max(0, min(1, urgency_bias))
    
    def to_dict(self):
        return {
            'risk_tolerance': round(self.risk_tolerance, 3),
            'cooperation_level': round(self.cooperation_level, 3),
            'urgency_bias': round(self.urgency_bias, 3)
        }


class TrustScore:
    """Manages agent trust evolution."""
    
    def __init__(self, initial_score=50.0):
        """Trust score: 0-100, 50 is neutral."""
        self.score = max(0, min(100, initial_score))
        self.history = deque(maxlen=30)  # Keep last 30 updates
        self.history.append({'step': 0, 'score': self.score, 'reason': 'initialization'})
    
    def update(self, fairness_factor, cooperation_factor, step):
        """
        Update trust based on interaction outcomes.
        
        fairness_factor: 0-1, how fairly agent was treated (allocation vs need)
        cooperation_factor: 0-1, how cooperatively agent behaved
        step: current simulation step
        """
        # Trust increases with fairness and cooperation
        change = (fairness_factor * 0.3 + cooperation_factor * 0.2) * 10 - 2
        
        self.score = max(0, min(100, self.score + change))
        self.history.append({
            'step': step,
            'score': self.score,
            'fairness': fairness_factor,
            'cooperation': cooperation_factor
        })
    
    def get_score(self):
        """Get current trust score (0-100)."""
        return self.score
    
    def get_trust_factor(self):
        """Convert to 0-2 multiplier for negotiation (1.0 is neutral)."""
        return 0.8 + (self.score / 100.0) * 0.4
    
    def get_reputation(self):
        """Qualitative trust assessment."""
        if self.score < 20:
            return "untrustworthy"
        elif self.score < 40:
            return "unreliable"
        elif self.score < 60:
            return "neutral"
        elif self.score < 80:
            return "reliable"
        else:
            return "highly_trusted"


class MemoryLog:
    """Agent memory for adaptive decision-making."""
    
    def __init__(self, max_entries=50):
        self.entries = deque(maxlen=max_entries)
        self.patterns = {}  # learned behavioral patterns
    
    def record_event(self, event_type, details):
        """
        Record a significant event in memory.
        
        event_type: 'allocation', 'failure', 'cooperation', 'negotiation', 'betrayal'
        details: dict with event specifics
        """
        entry = {
            'type': event_type,
            'timestamp': datetime.now().isoformat(),
            'details': details
        }
        self.entries.append(entry)
        self._update_patterns(event_type)
    
    def _update_patterns(self, event_type):
        """Learn patterns from events."""
        self.patterns[event_type] = self.patterns.get(event_type, 0) + 1
    
    def get_most_recent_events(self, event_type=None, limit=5):
        """Retrieve recent events, optionally filtered by type."""
        events = list(self.entries)
        if event_type:
            events = [e for e in events if e['type'] == event_type]
        return events[-limit:]
    
    def has_pattern(self, event_type, min_occurrences=3):
        """Check if agent has experienced a pattern."""
        return self.patterns.get(event_type, 0) >= min_occurrences
    
    def get_summary(self, limit=10):
        """Summarize recent memory for analysis."""
        recent = list(self.entries)[-limit:]
        return [
            {
                'type': e['type'],
                'details': e['details']
            }
            for e in recent
        ]


class AdaptiveBehavior:
    """Orchestrates behavioral adaptation for an agent."""
    
    def __init__(self, agent):
        self.agent = agent
        self.behavior_profile = self._init_behavior_profile()
        self.trust_score = TrustScore()
        self.memory_log = MemoryLog()
        self.adaptation_history = []
    
    def _init_behavior_profile(self):
        """Initialize behavior profile based on agent stance."""
        from agents.base_agent import NegotiationStance
        
        if self.agent.stance == NegotiationStance.COOPERATIVE:
            return BehaviorProfile(
                risk_tolerance=0.3,
                cooperation_level=0.9,
                urgency_bias=0.3
            )
        elif self.agent.stance == NegotiationStance.COMPETITIVE:
            return BehaviorProfile(
                risk_tolerance=0.8,
                cooperation_level=0.2,
                urgency_bias=0.7
            )
        else:  # ADAPTIVE
            return BehaviorProfile(
                risk_tolerance=0.5,
                cooperation_level=0.6,
                urgency_bias=0.5
            )
    
    def update_trust(self, fairness_factor, cooperation_factor, step):
        """Update trust based on allocation outcome."""
        self.trust_score.update(fairness_factor, cooperation_factor, step)
    
    def record_memory(self, event_type, details):
        """Record significant event in agent memory."""
        self.memory_log.record_event(event_type, details)
    
    def adapt_demand(self, base_demand, crisis_severity, available_power):
        """
        Adapt demand based on learned patterns and current conditions.
        Returns modified demand incorporating behavioral factors.
        """
        modified_demand = base_demand
        trust_factor = self.trust_score.get_trust_factor()
        cooperation = self.behavior_profile.cooperation_level
        urgency = self.behavior_profile.urgency_bias
        
        # If agent has pattern of fair treatment, willing to cooperate more
        if self.memory_log.has_pattern('allocation', min_occurrences=3):
            cooperation *= 1.2
        
        # If agent has pattern of being shortchanged, become more competitive
        if self.memory_log.has_pattern('failure', min_occurrences=2):
            cooperation *= 0.7
            modified_demand *= 1.1
        
        # Apply urgency bias (impatient agents ask for more in crisis)
        if crisis_severity > 0.7:
            modified_demand *= (1 + urgency * 0.15)
        
        # Apply cooperation (cooperative agents reduce demand)
        if available_power < base_demand * 2:  # Shortage detected
            modified_demand *= (1 - cooperation * 0.2)
        
        # Apply trust factor (more trusted = more willing to accept less)
        modified_demand *= (1 - (trust_factor - 1.0) * 0.1)
        
        adaptation = {
            'tick': self.agent.rounds_in_negotiation,
            'base_demand': base_demand,
            'modified_demand': modified_demand,
            'trust_factor': trust_factor,
            'cooperation_boost': cooperation,
            'urgency_boost': urgency
        }
        self.adaptation_history.append(adaptation)
        
        return modified_demand
    
    def evaluate_fairness(self, allocated, demanded, max_demand):
        """
        Evaluate fairness of allocation outcome.
        Returns: fairness_factor (0-1)
        """
        if demanded <= 0:
            return 1.0
        
        ratio = allocated / demanded
        
        # Agent considers allocation fair if:
        # - Gets what it asks for (ratio >= 0.95), OR
        # - Gets minimum threshold (ratio >= 0.7) AND others are also constrained
        
        if ratio >= 0.95:
            fairness = 1.0
        elif ratio >= 0.7:
            fairness = 0.8
        elif ratio >= 0.5:
            fairness = 0.4
        else:
            fairness = 0.0
        
        return fairness
    
    def evaluate_cooperation(self, agent_response, expected_response):
        """
        Evaluate how cooperatively the agent behaved.
        Returns: cooperation_factor (0-1)
        """
        if agent_response == "ACCEPT":
            return 0.9
        elif agent_response == "COUNTER":
            return 0.6
        else:  # REJECT
            return 0.1
    
    def apply_behavioral_modification(self, base_demand, crisis_severity, available_power):
        """
        Complete behavioral modification pipeline.
        Called in agent's make_proposal to apply all behavioral factors.
        """
        # Get adaptive demand based on memory and trust
        adaptive_demand = self.adapt_demand(base_demand, crisis_severity, available_power)
        
        # Clamp to reasonable bounds
        clamped_demand = max(
            self.agent.min_demand * 0.9,
            min(self.agent.max_demand * 1.2, adaptive_demand)
        )
        
        return clamped_demand
    
    def to_dict(self):
        """Serialize behavioral state for frontend/logging."""
        return {
            'trust_score': round(self.trust_score.get_score(), 1),
            'trust_reputation': self.trust_score.get_reputation(),
            'behavior_profile': self.behavior_profile.to_dict(),
            'recent_events': self.memory_log.get_summary(limit=5),
            'adaptation_count': len(self.adaptation_history)
        }
