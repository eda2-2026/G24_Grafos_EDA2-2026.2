"""Catálogo e estrutura do grafo não direcionado do Campus Darcy Ribeiro."""

from copy import deepcopy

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


def get_campus_graph(campus_id):
    """Cria um grafo do catálogo ou retorna None para um campus sem grafo."""
    config = CAMPUS_CATALOG.get(campus_id)
    if config is None:
        return None

    metadata = deepcopy(config)
    nodes = metadata.pop("nodes")
    edges = metadata.pop("edges")
    return CampusGraph(nodes, edges, campus_id=campus_id, metadata=metadata)
