"""
Dependency Graph & Cascading Failure Management
Maintains dependency relationships and prevents cascading failures in crisis systems.
"""

from enum import Enum
from collections import defaultdict, deque


class DependencyType(Enum):
    """Types of dependencies between systems."""
    CRITICAL = "critical"      # System fails if dependency fails
    MAJOR = "major"            # System degraded if dependency fails
    MINOR = "minor"            # System slightly affected


class DependencyGraph:
    """
    Models dependencies between crisis systems.
    Structure: power → water → hospital, emergency → transport
    """
    
    def __init__(self):
        self.dependencies = defaultdict(dict)  # agent_id -> {dependent_id: DependencyType}
        self.dependents = defaultdict(list)    # agent_id -> [agents that depend on it]
        self.failure_cascade_depth = 3         # How many levels to check for cascades
        self._init_default_graph()
    
    def _init_default_graph(self):
        """Initialize crisis infrastructure dependency graph."""
        # Power grid is foundational — everyone depends on it
        self.add_dependency('hospital', 'powergrid', DependencyType.CRITICAL)
        self.add_dependency('emergency', 'powergrid', DependencyType.CRITICAL)
        self.add_dependency('water', 'powergrid', DependencyType.CRITICAL)
        self.add_dependency('transport', 'powergrid', DependencyType.MAJOR)
        
        # Water depends on power for pumping
        self.add_dependency('water', 'powergrid', DependencyType.CRITICAL)
        
        # Hospital depends on water
        self.add_dependency('hospital', 'water', DependencyType.MAJOR)
        
        # Emergency services depend on transport
        self.add_dependency('emergency', 'transport', DependencyType.MINOR)
        
        # Transport communications depend on power
        self.add_dependency('transport', 'powergrid', DependencyType.MAJOR)
    
    def add_dependency(self, dependent_id, provider_id, dep_type):
        """
        Register that dependent_id needs provider_id to function.
        dependent_id fails if provider_id fails.
        """
        self.dependencies[dependent_id][provider_id] = dep_type
        self.dependents[provider_id].append((dependent_id, dep_type))
    
    def get_dependencies(self, agent_id):
        """Get all agents that this agent depends on."""
        return self.dependencies.get(agent_id, {})
    
    def get_dependents(self, agent_id):
        """Get all agents that depend on this agent."""
        return self.dependents.get(agent_id, [])
    
    def get_dependency_priority_boost(self, agent_id, crisis_severity):
        """
        Calculate priority boost based on how many agents depend on this agent.
        Critical infrastructure gets boosted priority.
        """
        dependents = self.get_dependents(agent_id)
        if not dependents:
            return 0  # No boost if no dependents
        
        critical_count = sum(1 for _, dep_type in dependents 
                            if dep_type == DependencyType.CRITICAL)
        major_count = sum(1 for _, dep_type in dependents 
                         if dep_type == DependencyType.MAJOR)
        
        # Boost = number of critical dependents * 10 + major dependents * 5
        # Scaled by crisis severity to emphasize infrastructure during crises
        boost = (critical_count * 10 + major_count * 5) * (1 + crisis_severity * 0.5)
        
        return min(boost, 30)  # Cap at 30 priority points
    
    def detect_cascading_failures(self, agents, allocations):
        """
        Detect risk of cascading failures.
        Returns: list of {agent_id, risk_level, failing_dependencies}
        """
        cascade_risks = []
        
        for agent in agents:
            dependencies = self.get_dependencies(agent.agent_id)
            failing_deps = []
            
            for provider_id, dep_type in dependencies.items():
                provider = next((a for a in agents if a.agent_id == provider_id), None)
                if not provider:
                    continue
                
                provider_allocated = allocations.get(provider_id, 0)
                provider_needs = provider.min_demand
                
                # Check if dependency is in danger of failing
                if provider_allocated < provider_needs * 0.6:
                    failing_deps.append({
                        'provider': provider_id,
                        'type': dep_type.value,
                        'allocated': provider_allocated,
                        'needed': provider_needs
                    })
            
            if failing_deps:
                risk_level = sum(
                    {'critical': 0.5, 'major': 0.3, 'minor': 0.1}[d['type']]
                    for d in failing_deps
                )
                
                cascade_risks.append({
                    'agent_id': agent.agent_id,
                    'risk_level': min(risk_level, 1.0),
                    'failing_dependencies': failing_deps,
                    'action': self._get_mitigation_action(agent.agent_id, failing_deps)
                })
        
        return cascade_risks
    
    def _get_mitigation_action(self, agent_id, failing_deps):
        """Determine appropriate mitigation for cascade risk."""
        critical_failures = [d for d in failing_deps if d['type'] == 'critical']
        
        if critical_failures:
            return f"PRIORITY: {agent_id} at risk — boost provider {critical_failures[0]['provider']}"
        else:
            return f"MONITOR: {agent_id} may degrade if dependencies worsen"
    
    def get_priority_adjusted_allocation(self, agents, allocations, crisis_severity):
        """
        Adjust allocations to prevent cascading failures.
        Returns modified allocations with priority boosting for critical infrastructure.
        """
        adjusted = allocations.copy()
        
        # Identify critical infrastructure providers
        critical_infrastructure = ['powergrid', 'water']
        total_available = sum(allocations.values())
        total_demand = sum(a.max_demand for a in agents)
        shortage_ratio = max(0, (total_demand - total_available) / total_demand) if total_demand > 0 else 0
        
        # Only adjust if significant shortage
        if shortage_ratio < 0.1:
            return adjusted
        
        # Reduce demand for non-critical systems to ensure critical infrastructure survives
        reallocation = 0
        
        for agent in agents:
            if agent.agent_id not in critical_infrastructure:
                current = adjusted.get(agent.agent_id, 0)
                # Reduce non-critical by 10-20% proportional to shortage
                reduction = current * shortage_ratio * 0.5
                adjusted[agent.agent_id] = max(agent.min_demand, current - reduction)
                reallocation += reduction
        
        # Distribute reallocated power to critical infrastructure
        for critical_id in critical_infrastructure:
            agent = next((a for a in agents if a.agent_id == critical_id), None)
            if agent:
                current = adjusted.get(critical_id, 0)
                # Increase critical allocations (but not beyond max)
                increase = min(reallocation / len(critical_infrastructure), 
                              agent.max_demand - current)
                adjusted[critical_id] = min(agent.max_demand, current + increase)
        
        return adjusted
    
    def get_cascade_report(self, agents, allocations):
        """Generate comprehensive cascade risk report."""
        risks = self.detect_cascading_failures(agents, allocations)
        
        report = {
            'total_risks': len(risks),
            'critical_risks': sum(1 for r in risks if r['risk_level'] > 0.7),
            'risks': risks,
            'graph_summary': {
                'total_agents': len(agents),
                'dependencies': sum(
                    len(self.get_dependencies(a.agent_id)) 
                    for a in agents
                )
            }
        }
        
        return report
    
    def to_dict(self):
        """Serialize graph for visualization."""
        nodes = []
        edges = []
        
        for agent_id, deps in self.dependencies.items():
            nodes.append({'id': agent_id, 'type': 'dependent'})
            for provider_id, dep_type in deps.items():
                edges.append({
                    'source': provider_id,
                    'target': agent_id,
                    'type': dep_type.value
                })
        
        # Add provider-only nodes
        providers = set()
        for deps in self.dependencies.values():
            providers.update(deps.keys())
        for provider_id in providers:
            if not any(n['id'] == provider_id for n in nodes):
                nodes.append({'id': provider_id, 'type': 'provider'})
        
        return {'nodes': nodes, 'edges': edges}
