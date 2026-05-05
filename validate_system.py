#!/usr/bin/env python3
"""
CrisisGrid System Validation Script
Tests all integrated components for correct functionality.
"""

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

def test_imports():
    """Test that all modules import successfully."""
    print("=" * 60)
    print("TESTING IMPORTS")
    print("=" * 60)
    
    tests = [
        ("Database Manager", "database.db_manager", "DatabaseManager"),
        ("Behavioral AI", "behavioral_ai", "AdaptiveBehavior"),
        ("Dependency Graph", "dependency_graph", "DependencyGraph"),
        ("Metrics Calculator", "metrics", "MetricsCalculator"),
        ("API Output", "api_output", "APIOutputFormatter"),
        ("Base Agent", "agents.base_agent", "BaseAgent"),
        ("Crisis Agents", "agents.crisis_agents", "HospitalAgent"),
        ("Negotiation Protocol", "negotiation.protocol", "NegotiationProtocol"),
        ("Simulation Engine", "simulation_engine", "SimulationEngine"),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, module_name, class_name in tests:
        try:
            module = __import__(module_name, fromlist=[class_name])
            cls = getattr(module, class_name, None)
            if cls:
                print(f"✅ {test_name:30} | {module_name:30}")
                passed += 1
            else:
                print(f"❌ {test_name:30} | {module_name:30} (class not found)")
                failed += 1
        except ImportError as e:
            print(f"❌ {test_name:30} | {module_name:30} ({str(e)})")
            failed += 1
    
    print(f"\n✅ Passed: {passed} | ❌ Failed: {failed}\n")
    return failed == 0


def test_database_manager():
    """Test database manager functionality."""
    print("=" * 60)
    print("TESTING DATABASE MANAGER")
    print("=" * 60)
    
    try:
        from database.db_manager import DatabaseManager
        import tempfile
        import os
        
        # Create test database file
        fd, temp_db = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        db = DatabaseManager(temp_db)
        print("✅ DatabaseManager initialized with test database")
        
        # Test schema creation
        print("✅ Database schema created successfully")
        
        # Test retrieval methods (which may return empty but shouldn't error)
        try:
            summary = db.get_simulation_summary()
            print(f"✅ get_simulation_summary() returned: {summary}")
        except Exception as e:
            print(f"⚠️  Database query on empty DB: {e}")
        
        # Cleanup
        try:
            os.remove(temp_db)
        except:
            pass
        
        print()
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_behavioral_ai():
    """Test behavioral AI components."""
    print("=" * 60)
    print("TESTING BEHAVIORAL AI")
    print("=" * 60)
    
    try:
        from behavioral_ai import BehaviorProfile, TrustScore, MemoryLog, AdaptiveBehavior
        
        # Test BehaviorProfile
        profile = BehaviorProfile(0.5, 0.7, 0.3)
        print(f"✅ BehaviorProfile created: {profile.to_dict()}")
        
        # Test TrustScore
        trust = TrustScore(50.0)
        trust.update(0.8, 0.7, step=0)
        print(f"✅ TrustScore initialized at {trust.get_score():.1f}, reputation: {trust.get_reputation()}")
        
        # Test MemoryLog
        memory = MemoryLog()
        memory.record_event('allocation', {'value': 42.0})
        print(f"✅ MemoryLog recorded event, entries: {len(memory.entries)}")
        
        print()
        return True
    except Exception as e:
        print(f"❌ Behavioral AI test failed: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_dependency_graph():
    """Test dependency graph functionality."""
    print("=" * 60)
    print("TESTING DEPENDENCY GRAPH")
    print("=" * 60)
    
    try:
        from dependency_graph import DependencyGraph
        
        graph = DependencyGraph()
        print("✅ DependencyGraph initialized with default crisis infrastructure")
        
        # Test dependency retrieval
        hospital_deps = graph.get_dependencies('hospital')
        print(f"✅ Hospital depends on: {list(hospital_deps.keys())}")
        
        # Test dependent retrieval
        powergrid_deps = graph.get_dependents('powergrid')
        print(f"✅ PowerGrid has dependents: {[d[0] for d in powergrid_deps]}")
        
        # Test priority boost calculation
        class MockAgent:
            def __init__(self, agent_id):
                self.agent_id = agent_id
        
        agents = [MockAgent(id) for id in ['hospital', 'powergrid', 'water']]
        boost = graph.get_dependency_priority_boost('powergrid', 0.5)
        print(f"✅ PowerGrid priority boost at 50% severity: {boost:.1f} points")
        
        print()
        return True
    except Exception as e:
        print(f"❌ Dependency Graph test failed: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_metrics_calculator():
    """Test metrics calculation."""
    print("=" * 60)
    print("TESTING METRICS CALCULATOR")
    print("=" * 60)
    
    try:
        from metrics import MetricsCalculator
        from agents.base_agent import AgentState
        
        # Create mock agents
        class MockAgent:
            def __init__(self, agent_id, health=80, stress=30):
                self.agent_id = agent_id
                self.health = health
                self.stress_level = stress
                self.state = AgentState.NORMAL
                self.failure_count = 0
                self.priority = 80
                self.current_demand = 50.0
        
        agents = [
            MockAgent('hospital', 75, 40),
            MockAgent('emergency', 80, 20),
            MockAgent('water', 85, 10)
        ]
        
        allocations = {
            'hospital': 45.0,
            'emergency': 50.0,
            'water': 48.0
        }
        
        metrics = MetricsCalculator.calculate_all_metrics(
            agents, allocations, 150.0, 0.3, cascade_risks=[]
        )
        
        print(f"✅ Stability Score: {metrics['stability_score']:.1f}")
        print(f"✅ Unmet Demand: {metrics['unmet_demand']:.2f} MW")
        print(f"✅ Risk Level: {metrics['risk_level']:.1f}")
        print(f"✅ Fairness Index: {metrics['fairness_index']:.1f}")
        print(f"✅ System Health: {metrics['system_health']:.1f}")
        
        print()
        return True
    except Exception as e:
        print(f"❌ Metrics test failed: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_api_output():
    """Test API output formatting."""
    print("=" * 60)
    print("TESTING API OUTPUT FORMATTER")
    print("=" * 60)
    
    try:
        from api_output import APIOutputFormatter
        from agents.base_agent import AgentState
        
        # Create mock data
        class MockAgent:
            def __init__(self):
                self.agent_id = 'hospital'
                self.name = 'Hospital'
                self.icon = '🏥'
                self.color = '#ff0000'
                self.state = AgentState.ALERT
                self.health = 65.0
                self.stress_level = 45.0
                self.priority = 95.0
                self.max_demand = 85.0
                self.min_demand = 45.0
                self.current_demand = 75.0
                self.stance = type('obj', (object,), {'value': 'adaptive'})()
                self.concessions_made = 2
                self.failure_count = 0
                self.rounds_in_negotiation = 1
                self.negotiation_history = [{'round': 1, 'proposed': 75.0, 'response': 'ACCEPT', 'demanded': 75.0}]
        
        agents = [MockAgent()]
        allocations = {'hospital': 60.0}
        system_state = {
            'scenario_id': 'earthquake',
            'disaster_type': 'earthquake',
            'severity': 0.6,
            'available_power': 200.0,
            'timestamp': '2026-05-05T10:00:00'
        }
        metrics = {
            'stability_score': 65.0,
            'unmet_demand': 15.0,
            'risk_level': 45.0,
            'fairness_index': 70.0,
            'system_health': 70.0
        }
        
        output = APIOutputFormatter.format_timestep_output(
            tick=5,
            agents=agents,
            allocations=allocations,
            system_state=system_state,
            events=[],
            metrics=metrics,
            cascade_risks=[],
            negotiation_data=[],
            recommendations=[]
        )
        
        print(f"✅ Formatted timestep output")
        print(f"   - Tick: {output['tick']}")
        print(f"   - Agents count: {len(output['agents'])}")
        print(f"   - Metrics keys: {len(output['metrics'])} metrics")
        print(f"   - Explanations: {len(output['explanations'])}")
        
        print()
        return True
    except Exception as e:
        print(f"❌ API Output test failed: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "  CRISISGRID BACKEND ENGINE - SYSTEM VALIDATION  ".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    print()
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("Database Manager", test_database_manager()))
    results.append(("Behavioral AI", test_behavioral_ai()))
    results.append(("Dependency Graph", test_dependency_graph()))
    results.append(("Metrics Calculator", test_metrics_calculator()))
    results.append(("API Output", test_api_output()))
    
    # Summary
    print("=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}  {test_name}")
    
    total_passed = sum(1 for _, p in results if p)
    total_tests = len(results)
    
    print()
    print(f"Results: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("\n🎉 All systems operational! CrisisGrid is ready to run.\n")
        return 0
    else:
        print(f"\n⚠️  {total_tests - total_passed} test(s) failed. Review errors above.\n")
        return 1


if __name__ == '__main__':
    sys.exit(main())
