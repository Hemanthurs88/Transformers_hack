"""
CRISISGRID BACKEND ENGINE - COMPLETE INTEGRATION GUIDE
=====================================================

This document describes the complete CrisisGrid Backend Engine with all 
advanced features for managing autonomous multi-agent crisis response systems.

## SYSTEM ARCHITECTURE

### Core Components

1. **Simulation Engine** (simulation_engine.py)
   - Orchestrates agents, scenarios, and negotiation rounds
   - Manages tick-by-tick crisis simulation
   - Integrates all advanced modules
   
2. **Database Manager** (database/db_manager.py)
   - SQLite persistence for simulation data
   - Stores agent state history, allocations, metrics
   - Thread-safe atomic updates per timestep
   - Collections: agents, agent_state_history, allocations, system_state, 
     events, negotiation_logs, metrics

3. **Behavioral AI** (behavioral_ai.py)
   - Trust score calculation and evolution
   - Agent memory logs with pattern recognition
   - Adaptive behavior profiles
   - Behavioral modification of demands based on trust and cooperation

4. **Dependency Graph** (dependency_graph.py)
   - Models infrastructure dependencies (power→water→hospital)
   - Detects cascading failure risks
   - Adjusts priorities to prevent cascade failures
   - Provides priority boosts for critical infrastructure

5. **Metrics Calculator** (metrics.py)
   - Calculates system-wide health metrics:
     * stability_score (0-100): System stability
     * unmet_demand: Total resource shortage
     * risk_level (0-100): Overall system risk
     * fairness_index (0-100): Resource distribution fairness
     * system_health (0-100): Average agent health
     * resource_utilization (0-100): Power usage efficiency
     * failure_risk (0-100): Probability of next failure

6. **API Output Formatter** (api_output.py)
   - Unified JSON output format per timestep
   - Includes state, agents, allocations, bids, metrics, explanations
   - Generates human-readable explanations and recommendations
   - Outputs warnings and cascade risk alerts

### Agent Classes

Each agent extends BaseAgent and includes:

- **State Machine**: NORMAL → ALERT → CRITICAL → FAILURE
- **Trust Score**: 0-100, evolves based on fairness
- **Memory Log**: Tracks significant events and patterns
- **Behavioral Profile**: risk_tolerance, cooperation_level, urgency_bias
- **Demand Management**: Dynamic based on crisis severity and trust

**5 Agent Types:**
1. **HospitalAgent** - Highest priority, adaptive negotiator
2. **EmergencyServicesAgent** - High priority, competitive negotiator
3. **WaterSystemAgent** - Medium priority, cooperative negotiator
4. **PowerGridAgent** - Critical infrastructure, adaptive negotiator
5. **TransportHubAgent** - Lowest priority, cooperative negotiator

## BEHAVIORAL AI SYSTEM

### Trust Score Evolution

- Initial: 50.0 (neutral)
- Updates based on:
  * Fairness of allocation (30% weight)
  * Agent cooperation level (20% weight)
- Range: 0-100 (higher = more trusted)
- Reputation tiers:
  * 0-20: untrustworthy
  * 20-40: unreliable
  * 40-60: neutral
  * 60-80: reliable
  * 80-100: highly_trusted

### Memory System

Agents maintain memory of:
- Allocation events (fair/unfair)
- Failure events
- Cooperation patterns
- Negotiation history
- System behavior patterns

Memory enables:
- Pattern recognition
- Adaptive demand adjustment
- Behavioral modification over time
- Learning from past negotiations

### Adaptive Behavior

Demand modification based on:
- Trust score (more trusted → willing to accept less)
- Memory patterns (repeated failures → demand more)
- Crisis severity (higher severity → request more)
- Available power (shortage detected → reduce demands)
- Cooperation level (more cooperative → accept less)

## DEPENDENCY MANAGEMENT

### Dependency Graph Structure

```
PowerGrid (foundation)
  ├── Hospital (critical)
  ├── Emergency (critical)
  ├── Water (critical)
  ├── Transport (major)

Water (critical to hospital)
  └── Hospital (major)

Transport (supports emergency)
  └── Emergency (minor)
```

### Cascade Risk Detection

Monitors:
1. Provider health and power allocation
2. Dependent system stress levels
3. Risk propagation through dependency chain
4. Cascading failure probability

### Cascade Prevention

Automatically:
1. Boosts priority for critical infrastructure providers
2. Reduces non-critical allocations if shortage detected
3. Ensures critical providers get minimum viable power
4. Calculates mitigation actions for high-risk scenarios

## METRICS CALCULATION

### Stability Score
- Penalizes agent states (FAILURE: -15, CRITICAL: -10, ALERT: -5)
- Reduces by stress variance
- Bonus for all agents in NORMAL state
- Range: 0-100 (higher = more stable)

### Unmet Demand
- Total shortage across all agents (MW)
- sum(max(0, demanded - allocated) for all agents)
- Indicates resource deficit severity

### Risk Level
- Combines multiple risk factors:
  * Agent states (failures more risky)
  * Agent health (low health = higher risk)
  * Failure history (repeated failures = higher risk)
  * Crisis severity (external threats)
  * Cascade risks (dependency failures)
- Range: 0-100 (higher = more risky)

### Fairness Index
- Based on allocation ratio variance
- High priority agent satisfaction bonus
- Low fairness if critical agents under-served
- Range: 0-100 (higher = more fair)

### System Health
- Average health of all agents
- Range: 0-100 (higher = healthier)

## DATABASE SCHEMA

### agents
- agent_id (TEXT PRIMARY KEY)
- name, icon, color
- base_priority, max_demand, min_demand
- negotiation_stance

### agent_state_history
- tick, agent_id
- health, stress_level, state
- priority, current_demand, allocated_power
- trust_score, memory_log

### allocations
- tick, agent_id
- allocated_power, demand, shortage, satisfaction_ratio

### system_state
- tick (PRIMARY KEY)
- scenario_id, disaster_type, severity
- available_power, total_demand, deficit

### events
- tick, event_type, agent_id
- message, severity

### negotiation_logs
- tick, round_number, agent_id
- bid, response, rationale

### metrics
- tick (PRIMARY KEY)
- stability_score, unmet_demand, risk_level
- fairness_index, system_health

## API OUTPUT FORMAT

Each timestep emits:

```json
{
  "timestamp": "ISO8601",
  "tick": 42,
  "state": {
    "timestamp": "ISO8601",
    "scenario_id": "earthquake",
    "disaster_type": "earthquake",
    "severity": 0.75,
    "available_power": 180.5,
    "total_demand": 315.0,
    "total_allocated": 287.3,
    "deficit": 27.7,
    "agents_by_state": {
      "normal": 2,
      "alert": 1,
      "critical": 1,
      "failure": 1
    }
  },
  "agents": [
    {
      "agent_id": "hospital",
      "name": "City Hospital Network",
      "icon": "🏥",
      "color": "#ef4444",
      "state": "critical",
      "health": 35.2,
      "stress_level": 72.1,
      "priority": 98.5,
      "max_demand": 85.0,
      "min_demand": 45.0,
      "current_demand": 78.5,
      "allocated_power": 42.0,
      "satisfaction_ratio": 0.535,
      "negotiation_stance": "adaptive",
      "concessions_made": 3,
      "failure_count": 1,
      "behavior": {
        "trust_score": 42.5,
        "trust_reputation": "unreliable",
        "behavior_profile": {
          "risk_tolerance": 0.5,
          "cooperation_level": 0.6,
          "urgency_bias": 0.5
        },
        "recent_events": [...],
        "adaptation_count": 5
      }
    }
  ],
  "allocations": [
    {
      "agent_id": "hospital",
      "agent_name": "City Hospital Network",
      "allocated_mw": 42.0,
      "demanded_mw": 78.5,
      "minimum_required_mw": 45.0,
      "maximum_desired_mw": 85.0,
      "shortage_mw": 36.5,
      "satisfaction_ratio": 0.535,
      "priority_score": 98.5,
      "decision": "CRITICAL_SHORTAGE"
    }
  ],
  "bids": [
    {
      "agent_id": "hospital",
      "agent_name": "City Hospital Network",
      "current_bid_mw": 78.5,
      "last_response": "COUNTER",
      "negotiation_rounds": 2,
      "concessions_made": 3,
      "negotiation_history": [...]
    }
  ],
  "metrics": {
    "stability_score": 42.5,
    "unmet_demand": 27.7,
    "risk_level": 68.2,
    "fairness_index": 35.8,
    "system_health": 63.4,
    "resource_utilization": 95.3,
    "failure_risk": 52.1
  },
  "cascade_risks": [
    {
      "agent_id": "hospital",
      "risk_level": 0.45,
      "failing_dependencies": [
        {
          "provider": "powergrid",
          "type": "critical",
          "allocated": 25.0,
          "needed": 40.0
        }
      ],
      "action": "PRIORITY: hospital at risk — boost provider powergrid"
    }
  ],
  "explanations": [
    {
      "type": "system_status",
      "priority": "high",
      "explanation": "System is ALERT — some stress but manageable",
      "supporting_metrics": {
        "stability": 42.5,
        "risk_level": 68.2,
        "unmet_demand_mw": 27.7
      }
    },
    {
      "type": "agent_failure_warning",
      "priority": "critical",
      "agent_id": "hospital",
      "explanation": "🚨 City Hospital Network is in FAILURE state — immediate intervention required!",
      "recommendation": "Allocate emergency resources to restore functionality"
    }
  ],
  "warnings": [
    {
      "level": "critical",
      "type": "agent_failure",
      "agent_id": "hospital",
      "message": "City Hospital Network has failed"
    },
    {
      "level": "critical",
      "type": "cascade_risk",
      "agent_id": "hospital",
      "message": "High cascade risk for hospital"
    }
  ],
  "events": [
    {
      "type": "narrative",
      "message": "⚡ Power grid substations reporting damage...",
      "severity": "error"
    }
  ]
}
```

## SIMULATION EXECUTION FLOW

1. **start_simulation(scenario_id)**
   - Initialize fresh agents
   - Clear database
   - Store agent definitions
   - Start scenario
   - Launch simulation thread

2. **_tick() - repeats until scenario complete**
   - Get scenario state (severity, available power)
   - Apply disaster effects to agents
   - Run negotiation protocol
   - Apply cascading failure prevention
   - Calculate metrics
   - Update behavioral AI (trust, memory)
   - Store everything in database
   - Emit API output to frontend
   - Advance scenario

3. **Simulation end**
   - Generate summary using database
   - Emit simulation_ended event
   - Database persists complete history

## INTEGRATION CHECKLIST

✅ Database persistence (SQLite)
✅ Behavioral AI with trust scores and memory
✅ Dependency graph with cascade prevention
✅ Comprehensive metrics calculation
✅ Unified API output formatting
✅ Human-readable explanations
✅ Warning system
✅ Recommendation engine
✅ Agent state history tracking
✅ Negotiation logging
✅ Backward compatibility with legacy format

## USAGE EXAMPLE

```python
from simulation_engine import SimulationEngine

# Initialize
engine = SimulationEngine(socketio=socketio)

# Start simulation
result = engine.start_simulation('earthquake', tick_interval=2.5)

# Engine automatically:
# - Manages agents with behavioral AI
# - Calculates metrics every tick
# - Detects cascade risks
# - Persists data to database
# - Emits rich API output to frontend

# Query historical data
history = engine.db_manager.get_agent_history('hospital', limit=20)
metrics = engine.db_manager.get_metrics(start_tick=0, end_tick=50)
summary = engine.db_manager.get_simulation_summary()
```

## PERFORMANCE NOTES

- Database writes: ~10ms per tick (threaded)
- Metrics calculation: ~2ms per tick
- Cascade risk detection: ~1ms per tick
- Total overhead: ~13ms per tick for all advanced features
- Simulation still runs in background thread, non-blocking

## FUTURE ENHANCEMENTS

1. Machine learning for demand prediction
2. Multi-round coalition formation
3. Temporal trust score decay
4. Agent learning/adaptation across simulations
5. Real-time dashboard filtering
6. Export to CSV/JSON reports
7. Scenario replay and analysis tools
"""
