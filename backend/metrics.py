"""
Metrics & System Health Calculation Module
Computes stability, risk, fairness, and other system-wide metrics.
"""

import math


class MetricsCalculator:
    """Calculates comprehensive system health metrics."""
    
    @staticmethod
    def calculate_all_metrics(agents, allocations, available_power, crisis_severity, cascade_risks=None):
        """
        Calculate comprehensive metrics for current system state.
        
        Returns: dict with all metrics
        """
        metrics = {
            'stability_score': MetricsCalculator.calculate_stability(agents, allocations),
            'unmet_demand': MetricsCalculator.calculate_unmet_demand(agents, allocations),
            'risk_level': MetricsCalculator.calculate_risk_level(agents, allocations, crisis_severity, cascade_risks),
            'fairness_index': MetricsCalculator.calculate_fairness(agents, allocations),
            'system_health': MetricsCalculator.calculate_system_health(agents),
            'resource_utilization': MetricsCalculator.calculate_utilization(agents, allocations, available_power),
            'agent_failure_risk': MetricsCalculator.calculate_failure_risk(agents)
        }
        
        return metrics
    
    @staticmethod
    def calculate_stability(agents, allocations):
        """
        Stability Score (0-100): How stable the system is.
        
        Based on:
        - Agent state distribution (fewer in FAILURE/CRITICAL = more stable)
        - Allocation volatility (big swings = less stable)
        - State consistency (all agents in similar state = more stable)
        """
        # Count agents by state
        state_counts = {}
        for agent in agents:
            state = agent.state.value
            state_counts[state] = state_counts.get(state, 0) + 1
        
        # Penalize based on critical states
        stability = 100.0
        stability -= state_counts.get('failure', 0) * 15
        stability -= state_counts.get('critical', 0) * 10
        stability -= state_counts.get('alert', 0) * 5
        
        # Check for high stress variance (unstable)
        if agents:
            stress_levels = [a.stress_level for a in agents]
            stress_variance = MetricsCalculator._calculate_variance(stress_levels)
            
            # High variance indicates instability
            stability -= min(30, stress_variance / 10)
        
        # Bonus for all agents in normal state
        if state_counts.get('normal', 0) == len(agents):
            stability = min(100, stability + 10)
        
        return max(0, min(100, stability))
    
    @staticmethod
    def calculate_unmet_demand(agents, allocations):
        """
        Unmet Demand (MW): Total power shortage across all agents.
        """
        total_unmet = 0
        
        for agent in agents:
            allocated = allocations.get(agent.agent_id, 0)
            demanded = agent.current_demand
            unmet = max(0, demanded - allocated)
            total_unmet += unmet
        
        return round(total_unmet, 2)
    
    @staticmethod
    def calculate_risk_level(agents, allocations, crisis_severity, cascade_risks=None):
        """
        Risk Level (0-100): Overall system risk.
        
        Combines:
        - Agent health (lower health = higher risk)
        - Failure count (more failures = higher risk)
        - Cascade risk (dependency failures)
        - Crisis severity (external crisis level)
        """
        risk = 0.0
        
        # Risk from agent states
        for agent in agents:
            if agent.state.value == 'failure':
                risk += 20
            elif agent.state.value == 'critical':
                risk += 12
            elif agent.state.value == 'alert':
                risk += 5
            
            # Risk from low health
            health = agent.health
            if health < 30:
                risk += (30 - health) / 2
            
            # Risk from repeated failures
            risk += agent.failure_count * 3
        
        # Normalize by agent count
        if agents:
            risk = risk / len(agents)
        
        # Add crisis severity
        risk += crisis_severity * 30
        
        # Add cascade risks if provided
        if cascade_risks:
            cascade_risk = sum(r['risk_level'] for r in cascade_risks) * 20
            risk += cascade_risk
        
        return round(max(0, min(100, risk)), 1)
    
    @staticmethod
    def calculate_fairness(agents, allocations):
        """
        Fairness Index (0-100): How fairly resources are distributed.
        
        Based on Gini coefficient variant:
        - 0 = extreme inequality
        - 50 = moderate inequality
        - 100 = perfect fairness
        """
        if not agents:
            return 100.0
        
        # Calculate allocation ratios (allocated / demand)
        ratios = []
        for agent in agents:
            allocated = allocations.get(agent.agent_id, 0)
            demanded = agent.current_demand
            if demanded > 0:
                ratio = min(1.0, allocated / demanded)
                ratios.append(ratio)
        
        if not ratios:
            return 100.0
        
        # Standard deviation of ratios indicates fairness
        mean_ratio = sum(ratios) / len(ratios)
        variance = sum((r - mean_ratio) ** 2 for r in ratios) / len(ratios)
        std_dev = math.sqrt(variance)
        
        # Convert std dev to fairness (lower std = higher fairness)
        fairness = 100 - (std_dev * 50)
        
        # Bonus if high-priority agents get what they need
        high_priority_satisfaction = 0
        high_priority_agents = [a for a in agents if a.priority > 75]
        if high_priority_agents:
            satisfactions = [
                min(1.0, allocations.get(a.agent_id, 0) / a.current_demand)
                for a in high_priority_agents if a.current_demand > 0
            ]
            if satisfactions:
                avg_satisfaction = sum(satisfactions) / len(satisfactions)
                if avg_satisfaction > 0.9:
                    fairness = min(100, fairness + 10)
                elif avg_satisfaction < 0.6:
                    fairness = max(0, fairness - 15)
        
        return round(max(0, min(100, fairness)), 1)
    
    @staticmethod
    def calculate_system_health(agents):
        """
        System Health (0-100): Average health across all agents.
        """
        if not agents:
            return 100.0
        
        avg_health = sum(a.health for a in agents) / len(agents)
        return round(avg_health, 1)
    
    @staticmethod
    def calculate_utilization(agents, allocations, available_power):
        """
        Resource Utilization (0-100): How much of available power is being used.
        """
        total_allocated = sum(allocations.values())
        
        if available_power <= 0:
            return 0.0
        
        utilization = (total_allocated / available_power) * 100
        return round(min(100, utilization), 1)
    
    @staticmethod
    def calculate_failure_risk(agents):
        """
        Failure Risk (0-100): Average probability of agent failure in next round.
        
        Based on current state and health.
        """
        if not agents:
            return 0.0
        
        failure_risks = []
        
        for agent in agents:
            # State-based risk
            if agent.state.value == 'failure':
                state_risk = 90.0
            elif agent.state.value == 'critical':
                state_risk = 60.0
            elif agent.state.value == 'alert':
                state_risk = 30.0
            else:
                state_risk = 5.0
            
            # Health-based risk
            health_risk = (100 - agent.health) * 0.5
            
            # Stress-based risk
            stress_risk = agent.stress_level * 0.3
            
            total_risk = (state_risk + health_risk + stress_risk) / 3
            failure_risks.append(total_risk)
        
        avg_failure_risk = sum(failure_risks) / len(failure_risks)
        return round(max(0, min(100, avg_failure_risk)), 1)
    
    @staticmethod
    def _calculate_variance(values):
        """Helper: Calculate variance of a list."""
        if not values or len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return variance
    
    @staticmethod
    def calculate_trend(metric_history, window=5):
        """
        Calculate trend in a metric over recent timesteps.
        
        Returns: 'improving', 'stable', 'declining'
        """
        if len(metric_history) < window:
            return 'stable'
        
        recent = metric_history[-window:]
        older = metric_history[-(window*2):-window]
        
        if not older:
            return 'stable'
        
        recent_avg = sum(recent) / len(recent)
        older_avg = sum(older) / len(older)
        
        change_percent = ((recent_avg - older_avg) / older_avg) if older_avg != 0 else 0
        
        if change_percent > 0.05:
            return 'improving'
        elif change_percent < -0.05:
            return 'declining'
        else:
            return 'stable'
    
    @staticmethod
    def get_health_recommendations(metrics, agents):
        """
        Generate actionable recommendations based on metrics.
        """
        recommendations = []
        
        if metrics['risk_level'] > 80:
            recommendations.append({
                'severity': 'critical',
                'message': 'System risk critically high — prioritize infrastructure stability',
                'action': 'Boost power grid allocation to prevent cascading failures'
            })
        elif metrics['risk_level'] > 60:
            recommendations.append({
                'severity': 'warning',
                'message': 'System risk elevated',
                'action': 'Monitor cascade risks and critical dependencies'
            })
        
        if metrics['unmet_demand'] > 50:
            recommendations.append({
                'severity': 'warning',
                'message': 'Significant unmet demand',
                'action': 'Consider resource reallocation from non-critical systems'
            })
        
        if metrics['fairness_index'] < 40:
            recommendations.append({
                'severity': 'info',
                'message': 'Allocation fairness degraded',
                'action': 'Balance resource distribution more equitably in next round'
            })
        
        failing_agents = [a for a in agents if a.state.value == 'failure']
        if failing_agents:
            agent_names = [a.name for a in failing_agents]
            recommendations.append({
                'severity': 'critical',
                'message': f'System failure: {", ".join(agent_names)}',
                'action': 'Emergency resource reallocation required'
            })
        
        return recommendations
