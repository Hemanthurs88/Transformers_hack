from simulation_engine import SimulationEngine

engine = SimulationEngine()
engine.start_simulation('earthquake', 2.5)

for i in range(10):
    engine._tick()
    print(f"--- TICK {i} ---")
    for a in engine.agents:
        print(f"{a.agent_id}: health={a.health}, allocated={engine.protocol.allocation_history[-1].get(a.agent_id, 0)}, min={a.min_demand}")
