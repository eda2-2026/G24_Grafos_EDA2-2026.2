import pytest
from django.test import override_settings
from rest_framework.test import APIClient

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


def test_bfs_returns_shortest_hops_and_predecessors():
    graph = CampusGraph(
        nodes={"a": {}, "b": {}, "c": {}, "d": {}, "isolated": {}},
        edges=[("a", "b"), ("a", "c"), ("b", "c"), ("c", "d")],
    )

    distances, predecessors = graph.breadth_first_search("a")
    assert distances == {"a": 0, "b": 1, "c": 1, "d": 2}
    assert predecessors == {"a": None, "b": "a", "c": "a", "d": "c"}
    assert graph.breadth_first_search("a", max_depth=0) == ({"a": 0}, {"a": None})
    assert graph.connected_components() == [["a", "b", "c", "d"], ["isolated"]]


def test_bfs_rejects_an_unknown_start_node():
    with pytest.raises(KeyError, match="missing"):
        get_campus_graph("darcy").breadth_first_search("missing")


def test_nearest_node_prefers_the_closest_coordinates():
    assert get_campus_graph("darcy").nearest_node(-15.763201, -47.870001) == "icc_center"


@pytest.mark.parametrize("include_edges", [False, True])
def test_campus_graph_api_respects_edge_visibility(include_edges):
    with override_settings(CAMPUS_GRAPH_SHOW_EDGES=include_edges):
        response = APIClient().get("/api/campus-graph/")

    assert response.status_code == 200
    data = response.json()
    assert data["campus"]["id"] == "darcy"
    assert data["components_count"] == 1
    assert data["edges_visible"] is include_edges
    assert bool(data["edges"]) is include_edges
    assert any(node["neighbors"] for node in data["nodes"]) is include_edges


def test_campus_graph_api_returns_bfs_neighbors_for_the_nearest_node():
    response = APIClient().get(
        "/api/campus-graph/", {"latitude": -15.7632, "longitude": -47.87, "max_depth": 1}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["nearest_node"] == "icc_center"
    assert data["max_depth"] == 1
    hops_by_node = {node["id"]: node["hops"] for node in data["nearby_nodes"]}
    assert hops_by_node == {
        "icc_center": 0,
        **{node_id: 1 for node_id in get_campus_graph("darcy").adjacency["icc_center"]},
    }


@pytest.mark.parametrize(
    "params",
    [
        {"campus": "gama"},
        {"campus": "unknown"},
        {"latitude": -15.76},
        {"latitude": "invalid", "longitude": -47.87},
        {"latitude": "nan", "longitude": -47.87},
        {"latitude": -15.98, "longitude": -48.04},
        {"latitude": -15.7632, "longitude": -47.87, "max_depth": 5},
    ],
)
def test_campus_graph_api_rejects_invalid_queries(params):
    assert APIClient().get("/api/campus-graph/", params).status_code == 400
