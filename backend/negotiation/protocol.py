"""
Negotiation Protocol Engine
Implements multi-round priority-weighted auction with fairness constraints.
"""

import math
import random


class NegotiationProtocol:
    """
    Core negotiation engine that coordinates between agents.
    Uses a priority-weighted fair allocation algorithm with multi-round bargaining.
    """

    def __init__(self):
        self.round_number = 0
        self.negotiation_log = []
        self.allocation_history = []

    def run_negotiation_round(self, agents, total_available_power, crisis_severity, disaster_type):
        """
        Execute one full negotiation round.
        Returns: allocations dict and negotiation events list
        """
        self.round_number += 1
        events = []

        # Phase 1: Collect proposals from all agents
        events.append({
            "type": "phase",
            "message": f"📡 Round {self.round_number} — Agents broadcasting demands...",
            "severity": "info"
        })

        proposals = []
        for agent in agents:
            if agent.state.value != "failure" or True:  # Even failing agents negotiate
                proposal = agent.make_proposal(total_available_power, crisis_severity)
                proposals.append(proposal)
                events.append({
                    "type": "proposal",
                    "agent": agent.name,
                    "agent_id": agent.agent_id,
                    "icon": agent.icon,
                    "color": agent.color,
                    "message": f"{agent.icon} {agent.name}: Requesting {proposal['demand']:.1f} MW (min: {proposal['minimum']:.1f} MW) — {proposal['rationale']}",
                    "severity": self._state_to_severity(proposal['state'])
                })

        total_demand = sum(p['demand'] for p in proposals)
        events.append({
            "type": "analysis",
            "message": f"📊 Total demand: {total_demand:.1f} MW | Available: {total_available_power:.1f} MW | Deficit: {max(0, total_demand - total_available_power):.1f} MW",
            "severity": "warning" if total_demand > total_available_power else "success"
        })

        # Phase 2: Compute allocation
        if total_demand <= total_available_power:
            # Surplus — everyone gets what they want
            allocations = {p['agent_id']: p['demand'] for p in proposals}
            events.append({
                "type": "allocation",
                "message": f"✅ Surplus detected — all demands satisfied!",
                "severity": "success"
            })
        else:
            # Shortage — priority-weighted allocation with minimum guarantees
            allocations = self._priority_weighted_allocation(
                proposals, total_available_power, events
            )

        # Phase 3: Acceptance round
        all_accepted = True
        for agent in agents:
            allocated = allocations.get(agent.agent_id, 0)
            response = agent.accept_allocation(allocated)

            if response == "ACCEPT":
                events.append({
                    "type": "accept",
                    "agent": agent.name,
                    "agent_id": agent.agent_id,
                    "icon": agent.icon,
                    "color": agent.color,
                    "message": f"{agent.icon} {agent.name}: ✅ ACCEPTS {allocated:.1f} MW allocation",
                    "severity": "success"
                })
            elif response == "COUNTER":
                # Counter — minor adjustment upward
                adjusted = min(agent.current_demand, allocated * 1.1)
                if adjusted <= total_available_power * 0.01:
                    adjusted = allocated  # Keep original if tiny
                events.append({
                    "type": "counter",
                    "agent": agent.name,
                    "agent_id": agent.agent_id,
                    "icon": agent.icon,
                    "color": agent.color,
                    "message": f"{agent.icon} {agent.name}: ↕️ COUNTER-PROPOSES {adjusted:.1f} MW (received {allocated:.1f} MW)",
                    "severity": "warning"
                })
                all_accepted = False
            else:  # REJECT
                events.append({
                    "type": "reject",
                    "agent": agent.name,
                    "agent_id": agent.agent_id,
                    "icon": agent.icon,
                    "color": agent.color,
                    "message": f"{agent.icon} {agent.name}: ❌ REJECTS {allocated:.1f} MW — minimum is {agent.min_demand:.1f} MW",
                    "severity": "error"
                })
                all_accepted = False

        # Phase 4: Apply allocations
        for agent in agents:
            allocated = allocations.get(agent.agent_id, 0)
            agent.update_state_from_allocation(allocated)

        # Final summary
        if all_accepted:
            events.append({
                "type": "consensus",
                "message": f"🤝 CONSENSUS REACHED — All agents accepted Round {self.round_number} allocation",
                "severity": "success"
            })
        else:
            events.append({
                "type": "partial",
                "message": f"⚖️ Partial agreement — continuing negotiation in next round",
                "severity": "warning"
            })

        self.negotiation_log.extend(events)
        self.allocation_history.append(allocations.copy())

        return allocations, events

    def _priority_weighted_allocation(self, proposals, total_available, events):
        """
        Priority-weighted allocation algorithm:
        1. Guarantee minimum power to all agents (if possible)
        2. Distribute remaining power proportional to weighted priority
        """
        allocations = {}
        sorted_proposals = sorted(proposals, key=lambda x: x['priority'], reverse=True)

        # Step 1: Guarantee minimums
        total_minimum = sum(p['minimum'] for p in proposals)
        remaining_power = total_available

        if total_minimum > total_available:
            # Even minimums can't be met — proportional reduction
            events.append({
                "type": "crisis",
                "message": f"🆘 EXTREME SHORTAGE: Cannot meet minimum demands! Proportional reduction applied.",
                "severity": "error"
            })
            scale = total_available / total_minimum
            for p in sorted_proposals:
                allocations[p['agent_id']] = p['minimum'] * scale
            return allocations

        # All minimums guaranteed
        for p in proposals:
            allocations[p['agent_id']] = p['minimum']
        remaining_power -= total_minimum

        events.append({
            "type": "guarantee",
            "message": f"🔒 Minimum power guaranteed for all agents. Distributing remaining {remaining_power:.1f} MW...",
            "severity": "info"
        })

        # Step 2: Priority-weighted surplus distribution
        total_additional_demand = sum(
            max(0, p['demand'] - p['minimum']) for p in proposals
        )

        if total_additional_demand > 0 and remaining_power > 0:
            # Priority scores weighted by additional demand needed
            weighted_scores = []
            for p in sorted_proposals:
                additional_need = max(0, p['demand'] - p['minimum'])
                if additional_need > 0:
                    weight = p['priority'] * math.log1p(additional_need)
                    weighted_scores.append((p['agent_id'], additional_need, weight))

            total_weight = sum(w[2] for w in weighted_scores)
            if total_weight > 0:
                for agent_id, additional_need, weight in weighted_scores:
                    share = (weight / total_weight) * remaining_power
                    additional_allocated = min(additional_need, share)
                    allocations[agent_id] = allocations.get(agent_id, 0) + additional_allocated
                    events.append({
                        "type": "distribution",
                        "message": f"  ↳ Priority allocation: +{additional_allocated:.1f} MW additional power",
                        "severity": "info",
                        "agent_id": agent_id
                    })

        return allocations

    def _state_to_severity(self, state):
        return {
            "normal": "success",
            "alert": "warning",
            "critical": "error",
            "failure": "fatal"
        }.get(state, "info")

    def get_summary_stats(self, agents, allocations):
        """Generate summary statistics for this negotiation round."""
        total_allocated = sum(allocations.values())
        total_demanded = sum(a.current_demand for a in agents)
        satisfaction_scores = [
            (a.allocated_power / a.max_demand * 100) for a in agents if a.max_demand > 0
        ]
        agents_in_failure = sum(1 for a in agents if a.state.value == "failure")
        agents_critical = sum(1 for a in agents if a.state.value == "critical")

        return {
            "round": self.round_number,
            "total_allocated": round(total_allocated, 2),
            "total_demanded": round(total_demanded, 2),
            "efficiency": round((total_allocated / total_demanded * 100) if total_demanded > 0 else 100, 1),
            "avg_satisfaction": round(sum(satisfaction_scores) / len(satisfaction_scores) if satisfaction_scores else 0, 1),
            "agents_in_failure": agents_in_failure,
            "agents_critical": agents_critical,
            "system_health": round(sum(a.health for a in agents) / len(agents), 1) if agents else 100
        }
