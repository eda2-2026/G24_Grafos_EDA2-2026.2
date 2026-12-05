import pytest

from users.campus_graph import CampusGraph, get_campus_graph


def test_graph_contains_darcy_nodes():
    graph = get_campus_graph("darcy")

    assert graph.campus_id == "darcy"
    assert graph.metadata["name"] == "Campus Darcy Ribeiro"
    assert graph.nodes["icc_center"] == {
        "name": "ICC Centro",
        "latitude": -15.763200,
        "longitude": -47.870000,
    }
    assert {"bce", "ft"} <= graph.adjacency["icc_center"]


def test_every_edge_has_bidirectional_adjacency():
    graph = get_campus_graph("darcy")

    assert graph.adjacency.keys() == graph.nodes.keys()
    for source, target in graph.edges:
        assert target in graph.adjacency[source]
        assert source in graph.adjacency[target]


def test_darcy_nodes_are_within_campus_bounds():
    graph = get_campus_graph("darcy")
    bounds = graph.metadata["bounds"]

    for node in graph.nodes.values():
        assert bounds["south"] <= node["latitude"] <= bounds["north"]
        assert bounds["west"] <= node["longitude"] <= bounds["east"]


def test_adjacency_keeps_isolated_nodes_and_deduplicates_neighbors():
    graph = CampusGraph(
        nodes={"a": {}, "b": {}, "isolated": {}},
        edges=(("a", "b"), ("b", "a")),
    )

    assert graph.adjacency == {"a": {"b"}, "b": {"a"}, "isolated": set()}


def test_edge_with_unknown_endpoint_is_rejected():
    with pytest.raises(ValueError, match="missing"):
        CampusGraph(nodes={"a": {}}, edges=(("a", "missing"),))


def test_gama_has_no_graph():
    assert get_campus_graph("gama") is None


def test_graph_changes_do_not_modify_the_catalog():
    graph = get_campus_graph("darcy")
    graph.nodes["icc_center"]["name"] = "Alterado"
    graph.adjacency["icc_center"].clear()

    fresh_graph = get_campus_graph("darcy")
    assert fresh_graph.nodes["icc_center"]["name"] == "ICC Centro"
    assert "bce" in fresh_graph.adjacency["icc_center"]
