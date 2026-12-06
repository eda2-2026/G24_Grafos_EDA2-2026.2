"""Catálogo e algoritmos do grafo não direcionado do Campus Darcy Ribeiro."""

from collections import deque
from copy import deepcopy
from math import asin, cos, radians, sin, sqrt

CAMPUS_CATALOG = {
    "darcy": {
        "name": "Campus Darcy Ribeiro",
        "description": "Asa Norte, Brasília",
        "center": {"latitude": -15.763100, "longitude": -47.869400},
        "bounds": {
            "south": -15.778000,
            "west": -47.881000,
            "north": -15.750000,
            "east": -47.854000,
        },
        "nodes": {
            "icc_north": {
                "name": "ICC Norte",
                "latitude": -15.761600,
                "longitude": -47.870300,
            },
            "icc_center": {
                "name": "ICC Centro",
                "latitude": -15.763200,
                "longitude": -47.870000,
            },
            "icc_south": {
                "name": "ICC Sul",
                "latitude": -15.765022,
                "longitude": -47.867819,
            },
            "bce": {
                "name": "Biblioteca Central - BCE",
                "latitude": -15.760942,
                "longitude": -47.867779,
            },
            "rectory": {
                "name": "Reitoria",
                "latitude": -15.762795,
                "longitude": -47.867028,
            },
            "ru": {
                "name": "Restaurante Universitário - RU",
                "latitude": -15.764152,
                "longitude": -47.870444,
            },
            "ft": {
                "name": "Faculdade de Tecnologia - FT",
                "latitude": -15.763450,
                "longitude": -47.872528,
            },
            "bsan": {
                "name": "Bloco de Salas de Aula Norte - BSAN",
                "latitude": -15.757126,
                "longitude": -47.871193,
            },
            "bsas": {
                "name": "Bloco de Salas de Aula Sul - BSAS",
                "latitude": -15.766889,
                "longitude": -47.866763,
            },
            "pat_pjc": {
                "name": "Pavilhões PAT/PJC",
                "latitude": -15.758793,
                "longitude": -47.870525,
            },
            "fd": {
                "name": "Faculdade de Direito - FD",
                "latitude": -15.759546,
                "longitude": -47.872105,
            },
            "iq": {
                "name": "Instituto de Química - IQ",
                "latitude": -15.768498,
                "longitude": -47.864792,
            },
            "ib": {
                "name": "Instituto de Ciências Biológicas - IB",
                "latitude": -15.766417,
                "longitude": -47.865155,
            },
            "fs": {
                "name": "Faculdade de Saúde - FS",
                "latitude": -15.768561,
                "longitude": -47.866600,
            },
            "fef": {
                "name": "Faculdade de Educação Física - FEF",
                "latitude": -15.763202,
                "longitude": -47.860494,
            },
            "co": {
                "name": "Centro Olímpico - CO",
                "latitude": -15.763372,
                "longitude": -47.857714,
            },
            "deposito": {
                "name": "Depósito de Materiais - Depósito",
                "latitude": -15.760670,
                "longitude": -47.860516,
            },
            "beijodromo": {
                "name": "Memorial Darcy Ribeiro - Beijódromo",
                "latitude": -15.763933,
                "longitude": -47.865892,
            },
            "estacionamento_sul": {
                "name": "Estacionamento Sul - ICC Sul",
                "latitude": -15.765722,
                "longitude": -47.869334,
            },
            "estacionamento_norte": {
                "name": "Estacionamento Norte - ICC Norte",
                "latitude": -15.761085,
                "longitude": -47.872612,
            },
        },
        "edges": (
            ("bsan", "fd"),
            ("bsan", "pat_pjc"),
            ("bsas", "icc_south"),
            ("bsas", "ib"),
            ("bsas", "iq"),
            ("ft", "icc_north"),
            ("ft", "ru"),
            ("icc_north", "icc_center"),
            ("icc_north", "bce"),
            ("icc_north", "pat_pjc"),
            ("icc_center", "icc_south"),
            ("icc_center", "ru"),
            ("icc_center", "bce"),
            ("icc_center", "ft"),
            ("icc_south", "rectory"),
            ("bce", "rectory"),
            ("beijodromo", "rectory"),
            ("beijodromo", "icc_south"),
            ("icc_south", "ib"),
            ("bsas", "fs"),
            ("ib", "iq"),
            ("iq", "fs"),
            ("pat_pjc", "fd"),
            ("fd", "icc_north"),
            ("fef", "beijodromo"),
            ("deposito", "fef"),
            ("deposito", "co"),
            ("co", "fef"),
            ("estacionamento_norte", "icc_north"),
            ("estacionamento_norte", "ft"),
            ("estacionamento_norte", "fd"),
            ("estacionamento_sul", "icc_south"),
            ("estacionamento_sul", "bsas"),
            ("estacionamento_sul", "ru"),
        ),
    },
}


class CampusGraph:
    """Grafo não ponderado representado por conjuntos de vizinhos."""

    def __init__(self, nodes, edges, campus_id=None, metadata=None):
        self.campus_id = campus_id
        self.metadata = metadata or {}
        self.nodes = nodes
        self.edges = tuple(edges)
        self.adjacency = {node_id: set() for node_id in self.nodes}

        for source, target in self.edges:
            for node_id in (source, target):
                if node_id not in self.nodes:
                    raise ValueError(
                        f"A aresta {(source, target)!r} referencia "
                        f"o vértice inexistente {node_id!r}."
                    )
            self.adjacency[source].add(target)
            self.adjacency[target].add(source)

    def breadth_first_search(self, start, max_depth=None):
        """Retorna as distâncias em arestas e os predecessores a partir da origem."""
        if start not in self.nodes:
            raise KeyError(f"Vértice inexistente: {start}")

        distances = {start: 0}
        predecessors = {start: None}
        queue = deque([start])

        while queue:
            current = queue.popleft()
            if max_depth is not None and distances[current] >= max_depth:
                continue

            for neighbor in self.adjacency[current]:
                if neighbor not in distances:
                    distances[neighbor] = distances[current] + 1
                    predecessors[neighbor] = current
                    queue.append(neighbor)

        return distances, predecessors

    def nearby_nodes(self, start, max_depth=2):
        """Lista os vértices alcançáveis ordenados por distância em arestas."""
        distances, _ = self.breadth_first_search(start, max_depth=max_depth)
        ordered_ids = sorted(distances, key=lambda node_id: (distances[node_id], node_id))
        return [
            {"id": node_id, **self.nodes[node_id], "hops": distances[node_id]}
            for node_id in ordered_ids
        ]

    def connected_components(self):
        """Identifica os componentes usando uma BFS por componente."""
        components = []
        visited = set()
        for start in sorted(self.nodes):
            if start not in visited:
                distances, _ = self.breadth_first_search(start)
                components.append(sorted(distances))
                visited.update(distances)
        return components

    def nearest_node(self, latitude, longitude):
        """Retorna o identificador do vértice mais próximo em distância geográfica."""
        return min(
            self.nodes,
            key=lambda node_id: _haversine_distance(
                latitude,
                longitude,
                self.nodes[node_id]["latitude"],
                self.nodes[node_id]["longitude"],
            ),
        )

    def contains_coordinates(self, latitude, longitude):
        bounds = self.metadata["bounds"]
        return (
            bounds["south"] <= latitude <= bounds["north"]
            and bounds["west"] <= longitude <= bounds["east"]
        )

    def serialize(self, include_edges=False):
        return {
            "campus": {
                "id": self.campus_id,
                "name": self.metadata.get("name"),
                "description": self.metadata.get("description"),
            },
            "center": self.metadata.get("center"),
            "bounds": self.metadata.get("bounds"),
            "nodes": [
                {
                    "id": node_id,
                    **node,
                    "neighbors": sorted(self.adjacency[node_id]) if include_edges else [],
                }
                for node_id, node in self.nodes.items()
            ],
            "edges": [list(edge) for edge in self.edges] if include_edges else [],
            "edges_visible": include_edges,
            "components_count": len(self.connected_components()),
        }


def _haversine_distance(lat_a, lon_a, lat_b, lon_b):
    """Calcula a distância aproximada entre as coordenadas em metros."""
    lat_a, lon_a, lat_b, lon_b = map(radians, (lat_a, lon_a, lat_b, lon_b))
    haversine = sin((lat_b - lat_a) / 2) ** 2 + (
        cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * 6_371_000 * asin(sqrt(min(1, haversine)))


def get_campus_graph(campus_id):
    """Cria um grafo do catálogo ou retorna None para um campus sem grafo."""
    config = CAMPUS_CATALOG.get(campus_id)
    if config is None:
        return None

    metadata = deepcopy(config)
    nodes = metadata.pop("nodes")
    edges = metadata.pop("edges")
    return CampusGraph(nodes, edges, campus_id=campus_id, metadata=metadata)


def serialize_campus_options():
    return [
        {"id": campus_id, "name": config["name"], "description": config["description"]}
        for campus_id, config in CAMPUS_CATALOG.items()
    ]
