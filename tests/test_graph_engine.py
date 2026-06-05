from graph_engine import GraphEngine


def test_graph_has_deterministic_risk_and_paths() -> None:
    engine = GraphEngine()
    graph = engine.serialize()
    paths = engine.paths()

    assert any(edge["from"] == "studentbox" and edge["to"] == "web01" for edge in graph["edges"])
    assert paths == engine.paths()
    assert any(path["nodes"][-1] == "dc01" for path in paths)


def test_control_simulation_removes_paths_and_is_deterministic() -> None:
    engine = GraphEngine()
    control_ids = [
        control["id"]
        for control in engine.controls
        if control["type"] == "removes_path" and control.get("removes_edges")
    ][:2]
    first = engine.simulate_controls(control_ids)
    second = engine.simulate_controls(control_ids)

    assert first == second
    assert first["paths_after"] < first["paths_before"]
    assert first["risk_after"] < first["risk_before"]
    assert first["removed_edges"]


def test_budget_optimizer_is_deterministic() -> None:
    engine = GraphEngine()
    assert engine.optimize(9000) == engine.optimize(9000)
