"""
Unified API Output Layer
Formats all simulation data into consistent JSON responses per timestep.
"""

from datetime import datetime


class APIOutputFormatter:
    """Formats simulation data into standardized JSON API responses."""
    
    @staticmethod
    def format_timestep_output(tick, agents, allocations, system_state, events,
                               metrics, cascade_risks, negotiation_data, recommendations):
        """
        Format complete timestep output per specification.
        
        Returns: dict with state, agents, allocations, bids, metrics, explanations
        """
        return {
            'timestamp': datetime.now().isoformat(),
            'tick': tick,
            
            'state': APIOutputFormatter._format_state(system_state, agents, allocations),
            
            'agents': [
                APIOutputFormatter._format_agent(agent, allocations)
                for agent in agents
            ],
            
            'allocations': [
                APIOutputFormatter._format_allocation(agent, allocations)
                for agent in agents
            ],
            
            'bids': [
                APIOutputFormatter._format_bid(agent, negotiation_data)
                for agent in agents
            ],
            
            'metrics': {
                'stability_score': round(metrics.get('stability_score', 0), 2),
                'unmet_demand': round(metrics.get('unmet_demand', 0), 2),
                'risk_level': round(metrics.get('risk_level', 0), 2),
                'fairness_index': round(metrics.get('fairness_index', 0), 2),
                'system_health': round(metrics.get('system_health', 0), 2),
                'resource_utilization': round(metrics.get('resource_utilization', 0), 2),
                'failure_risk': round(metrics.get('agent_failure_risk', 0), 2)
            },
            
            'cascade_risks': cascade_risks or [],
            
            'explanations': APIOutputFormatter._format_explanations(
                agents, allocations, metrics, cascade_risks, recommendations, events
            ),
            
            'warnings': APIOutputFormatter._format_warnings(agents, metrics, cascade_risks),
            
            'events': events[-15:] if events else []  # Last 15 events
        }
    
    @staticmethod
    def _format_state(system_state, agents, allocations):
        """Format system state snapshot."""
        total_demand = sum(a.current_demand for a in agents)
        total_allocated = sum(allocations.values())
        
        return {
            'timestamp': system_state.get('timestamp', datetime.now().isoformat()),
            'scenario_id': system_state.get('scenario_id'),
            'disaster_type': system_state.get('disaster_type'),
            'severity': round(system_state.get('severity', 0), 3),
            'available_power': round(system_state.get('available_power', 0), 1),
            'total_demand': round(total_demand, 1),
            'total_allocated': round(total_allocated, 1),
            'deficit': round(max(0, total_demand - total_allocated), 1),
            'agent_count': len(agents),
            'agents_by_state': APIOutputFormatter._count_agents_by_state(agents)
        }
    
    @staticmethod
    def _format_agent(agent, allocations):
        """Format individual agent status."""
        allocated = allocations.get(agent.agent_id, 0)
        
        # Get behavioral AI info if available
        behavior_info = {}
        if hasattr(agent, 'behavioral_ai'):
            behavior_info = agent.behavioral_ai.to_dict()
        
        return {
            'agent_id': agent.agent_id,
            'name': agent.name,
            'icon': agent.icon,
            'color': agent.color,
            'state': agent.state.value,
            'health': round(agent.health, 1),
            'stress_level': round(agent.stress_level, 1),
            'priority': round(agent.priority, 1),
            'max_demand': round(agent.max_demand, 2),
            'min_demand': round(agent.min_demand, 2),
            'current_demand': round(agent.current_demand, 2),
            'allocated_power': round(allocated, 2),
            'satisfaction_ratio': round(allocated / agent.current_demand if agent.current_demand > 0 else 1.0, 3),
            'negotiation_stance': agent.stance.value,
            'concessions_made': agent.concessions_made,
            'failure_count': agent.failure_count,
            'behavior': behavior_info
        }
    
    @staticmethod
    def _format_allocation(agent, allocations):
        """Format resource allocation details."""
        allocated = allocations.get(agent.agent_id, 0)
        demanded = agent.current_demand
        
        return {
            'agent_id': agent.agent_id,
            'agent_name': agent.name,
            'allocated_mw': round(allocated, 2),
            'demanded_mw': round(demanded, 2),
            'minimum_required_mw': round(agent.min_demand, 2),
            'maximum_desired_mw': round(agent.max_demand, 2),
            'shortage_mw': round(max(0, demanded - allocated), 2),
            'satisfaction_ratio': round(allocated / demanded if demanded > 0 else 1.0, 3),
            'priority_score': round(agent.priority, 1),
            'decision': 'SATISFIED' if allocated >= demanded * 0.95 else (
                'PARTIALLY_MET' if allocated >= agent.min_demand else 'CRITICAL_SHORTAGE'
            )
        }
    
    @staticmethod
    def _format_bid(agent, negotiation_data):
        """Format agent negotiation bid information."""
        agent_bids = [b for b in negotiation_data if b.get('agent_id') == agent.agent_id]
        recent_bid = agent_bids[-1] if agent_bids else None
        
        return {
            'agent_id': agent.agent_id,
            'agent_name': agent.name,
            'current_bid_mw': round(agent.current_demand, 2),
            'last_response': recent_bid.get('response') if recent_bid else 'INITIAL',
            'negotiation_rounds': agent.rounds_in_negotiation,
            'concessions_made': agent.concessions_made,
            'negotiation_history': [
                {
                    'round': h['round'],
                    'proposed': round(h['proposed'], 2),
                    'response': h['response'],
                    'demanded': round(h['demanded'], 2)
                }
                for h in agent.negotiation_history[-5:]  # Last 5 rounds
            ]
        }
    
    @staticmethod
    def _format_explanations(agents, allocations, metrics, cascade_risks, recommendations, events):
        """Format human-readable explanations of decisions and system state."""
        explanations = []
        
        # System status explanation
        stability = metrics.get('stability_score', 0)
        if stability > 80:
            status = "System is STABLE and operating normally"
        elif stability > 60:
            status = "System is ALERT — some stress but manageable"
        elif stability > 40:
            status = "System is CRITICAL — multiple failures occurring"
        else:
            status = "System is in CASCADING FAILURE — emergency intervention required"
        
        explanations.append({
            'type': 'system_status',
            'priority': 'critical' if stability < 40 else ('high' if stability < 60 else 'normal'),
            'explanation': status,
            'supporting_metrics': {
                'stability': round(stability, 1),
                'risk_level': round(metrics.get('risk_level', 0), 1),
                'unmet_demand_mw': round(metrics.get('unmet_demand', 0), 2)
            }
        })
        
        # Allocation fairness explanation
        fairness = metrics.get('fairness_index', 0)
        explanation_text = f"Resource allocation fairness is at {fairness:.0f}%. "
        
        high_priority_agents = [a for a in agents if a.priority > 80]
        if high_priority_agents:
            avg_satisfaction = sum(
                allocations.get(a.agent_id, 0) / a.current_demand 
                for a in high_priority_agents if a.current_demand > 0
            ) / len(high_priority_agents)
            
            if avg_satisfaction > 0.9:
                explanation_text += "Critical infrastructure is well-served."
            else:
                explanation_text += f"⚠️ Critical infrastructure satisfaction is only {avg_satisfaction*100:.0f}%!"
        
        explanations.append({
            'type': 'fairness_analysis',
            'priority': 'high' if fairness < 50 else 'normal',
            'explanation': explanation_text,
            'fairness_score': round(fairness, 1)
        })
        
        # Agent failure risks
        failing_agents = [a for a in agents if a.state.value == 'failure']
        if failing_agents:
            for agent in failing_agents:
                explanations.append({
                    'type': 'agent_failure_warning',
                    'priority': 'critical',
                    'agent_id': agent.agent_id,
                    'explanation': f"🚨 {agent.name} is in FAILURE state — immediate intervention required!",
                    'recommendation': 'Allocate emergency resources to restore functionality'
                })
        
        # Cascade risk explanations
        if cascade_risks:
            for risk in cascade_risks:
                if risk['risk_level'] > 0.6:
                    deps = ', '.join([d['provider'] for d in risk['failing_dependencies']])
                    explanations.append({
                        'type': 'cascade_risk',
                        'priority': 'high',
                        'agent_id': risk['agent_id'],
                        'explanation': f"{risk['agent_id']} faces cascade risk from: {deps}",
                        'action': risk['action']
                    })
        
        # Recommendations
        for rec in recommendations:
            explanations.append({
                'type': 'recommendation',
                'priority': rec['severity'],
                'explanation': rec['message'],
                'action': rec['action']
            })
        
        return explanations
    
    @staticmethod
    def _format_warnings(agents, metrics, cascade_risks):
        """Format critical warnings for immediate attention."""
        warnings = []
        
        # Systemic failures
        for agent in agents:
            if agent.state.value == 'failure':
                warnings.append({
                    'level': 'critical',
                    'type': 'agent_failure',
                    'agent_id': agent.agent_id,
                    'message': f"{agent.name} has failed"
                })
            elif agent.state.value == 'critical':
                warnings.append({
                    'level': 'warning',
                    'type': 'agent_critical',
                    'agent_id': agent.agent_id,
                    'message': f"{agent.name} is critically low on resources"
                })
        
        # Cascade risks
        if cascade_risks:
            for risk in cascade_risks:
                if risk['risk_level'] > 0.7:
                    warnings.append({
                        'level': 'critical',
                        'type': 'cascade_risk',
                        'agent_id': risk['agent_id'],
                        'message': f"High cascade risk for {risk['agent_id']}"
                    })
        
        # High unmet demand
        unmet = metrics.get('unmet_demand', 0)
        if unmet > 100:
            warnings.append({
                'level': 'critical',
                'type': 'shortage',
                'message': f"Extreme shortage: {unmet:.1f} MW unmet demand"
            })
        
        return warnings
    
    @staticmethod
    def _count_agents_by_state(agents):
        """Count agents in each state."""
        counts = {
            'normal': 0,
            'alert': 0,
            'critical': 0,
            'failure': 0
        }
        
        for agent in agents:
            state = agent.state.value
            if state in counts:
                counts[state] += 1
        
        return counts
    
    @staticmethod
    def format_simulation_summary(agents, db_manager):
        """Format final simulation summary after completion."""
        summary = db_manager.get_simulation_summary()
        
        agent_outcomes = []
        for agent in agents:
            agent_outcomes.append({
                'agent_id': agent.agent_id,
                'name': agent.name,
                'final_health': round(agent.health, 1),
                'final_state': agent.state.value,
                'total_failures': agent.failure_count,
                'total_shortage_time': agent.total_shortage_time,
                'concessions_made': agent.concessions_made,
                'negotiation_rounds': agent.rounds_in_negotiation
            })
        
        return {
            'simulation_complete': True,
            'total_ticks': summary['total_ticks'],
            'final_tick': summary['final_tick'],
            'final_metrics': {
                'avg_stability': round(summary['avg_stability'], 1),
                'avg_risk': round(summary['avg_risk'], 1),
                'avg_health': round(summary['avg_health'], 1)
            },
            'agent_outcomes': agent_outcomes,
            'timestamp': datetime.now().isoformat()
        }
