from __future__ import annotations

import math
from typing import Any

import networkx as nx

from ..database import get_conn


def build_graph(kb_id: int | None = None) -> nx.MultiDiGraph:
    with get_conn() as conn:
        if kb_id:
            entity_rows = conn.execute("SELECT * FROM entities WHERE kb_id = ? AND status = '已确认'", (kb_id,)).fetchall()
            relation_rows = conn.execute("SELECT * FROM relations WHERE kb_id = ? AND status = '已确认'", (kb_id,)).fetchall()
        else:
            entity_rows = conn.execute("SELECT * FROM entities WHERE status = '已确认'").fetchall()
            relation_rows = conn.execute("SELECT * FROM relations WHERE status = '已确认'").fetchall()
    graph = nx.MultiDiGraph()
    id_map: dict[int, int] = {}
    name_to_id: dict[str, int] = {}
    for row in entity_rows:
        raw_id = int(row["id"])
        canonical_id = raw_id
        if kb_id is None:
            canonical_id = name_to_id.setdefault(row["name"], raw_id)
        id_map[raw_id] = canonical_id
        if canonical_id not in graph:
            graph.add_node(
                canonical_id,
                name=row["name"],
                category=row["category"],
                description=row["description"],
                confidence=row["confidence"],
                kb_id=row["kb_id"],
            )
    for row in relation_rows:
        source = id_map.get(int(row["source_id"]))
        target = id_map.get(int(row["target_id"]))
        if source is not None and target is not None and source != target and source in graph and target in graph:
            key = f"{source}-{target}-{row['relation_type']}" if kb_id is None else int(row["id"])
            if graph.has_edge(source, target, key=key):
                continue
            graph.add_edge(
                source,
                target,
                key=key,
                id=int(row["id"]),
                relation_type=row["relation_type"],
                evidence=row["evidence"],
                confidence=row["confidence"],
            )
    return graph


def _community_map(graph: nx.MultiDiGraph) -> dict[int, int]:
    if graph.number_of_nodes() < 3:
        return {node: 0 for node in graph.nodes}
    undirected = nx.Graph()
    for node, data in graph.nodes(data=True):
        undirected.add_node(node, **data)
    for u, v in graph.edges():
        undirected.add_edge(u, v)
    try:
        communities = nx.community.greedy_modularity_communities(undirected)
        return {node: idx for idx, group in enumerate(communities) for node in group}
    except Exception:
        return {node: 0 for node in graph.nodes}


def graph_payload(kb_id: int | None = None, max_nodes: int | None = None) -> dict[str, Any]:
    graph = build_graph(kb_id)
    if graph.number_of_nodes() == 0:
        return {"nodes": [], "links": [], "stats": {"entities": 0, "relations": 0, "communities": 0, "density": 0}}

    degree_view = dict(graph.degree())
    selected_nodes = list(graph.nodes)
    if max_nodes and len(selected_nodes) > max_nodes:
        selected_nodes = sorted(selected_nodes, key=lambda n: degree_view.get(n, 0), reverse=True)[:max_nodes]
    sub = graph.subgraph(selected_nodes).copy()
    communities = _community_map(graph)

    if sub.number_of_nodes() == 1:
        positions = {next(iter(sub.nodes)): (0.0, 0.0)}
    else:
        k = 1.8 / math.sqrt(max(1, sub.number_of_nodes()))
        positions = nx.spring_layout(sub.to_undirected(), seed=42, k=k, iterations=90, weight=None)

    xs = [p[0] for p in positions.values()] or [0]
    ys = [p[1] for p in positions.values()] or [0]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    width, height = (1120, 690) if max_nodes else (1280, 780)

    def scale(value: float, low: float, high: float, size: float) -> float:
        return 70 + ((value - low) / (high - low or 1.0)) * (size - 140)

    nodes = []
    for node in sub.nodes:
        data = sub.nodes[node]
        x, y = positions[node]
        nodes.append(
            {
                "id": str(node),
                "name": data["name"],
                "category": data["category"],
                "description": data.get("description", ""),
                "confidence": data.get("confidence", 0.8),
                "degree": int(degree_view.get(node, 0)),
                "community": communities.get(node, 0),
                "x": round(scale(x, min_x, max_x, width), 1),
                "y": round(scale(y, min_y, max_y, height), 1),
            }
        )

    links = []
    for u, v, key, data in sub.edges(keys=True, data=True):
        links.append(
            {
                "id": str(data.get("id", f"{u}-{v}-{key}")),
                "source": str(u),
                "target": str(v),
                "type": data["relation_type"],
                "evidence": data.get("evidence", ""),
                "confidence": data.get("confidence", 0.8),
            }
        )

    actual_edges = sum(1 for _ in graph.edges())
    stats = {
        "entities": graph.number_of_nodes(),
        "relations": actual_edges,
        "communities": len(set(communities.values())) if communities else 0,
        "density": round(nx.density(graph.to_undirected()) if graph.number_of_nodes() > 1 else 0, 3),
        "top_entities": [
            {"id": str(n), "name": graph.nodes[n]["name"], "category": graph.nodes[n]["category"], "degree": int(d)}
            for n, d in sorted(degree_view.items(), key=lambda item: item[1], reverse=True)[:6]
        ],
    }
    return {"nodes": nodes, "links": links, "stats": stats}


def overview_graph(limit: int = 20) -> dict[str, Any]:
    return graph_payload(max_nodes=limit)


def search_graph(question: str, limit: int = 24) -> dict[str, Any]:
    graph = build_graph()
    terms = [part for part in question.strip().split() if part]
    matched: list[int] = []
    for node, data in graph.nodes(data=True):
        name = data["name"]
        if question in name or name in question or any(term in name for term in terms):
            matched.append(node)
    if not matched:
        q_tokens = {question[i : i + 2] for i in range(max(0, len(question) - 1))}
        scored = []
        for node, data in graph.nodes(data=True):
            name_tokens = {data["name"][i : i + 2] for i in range(max(0, len(data["name"]) - 1))}
            scored.append((len(q_tokens & name_tokens), node))
        matched = [node for score, node in sorted(scored, reverse=True) if score > 0][:4]
    selected: set[int] = set(matched[:6])
    for node in list(selected):
        for nbr in graph.neighbors(node):
            selected.add(nbr)
        for nbr in graph.predecessors(node) if graph.is_directed() else []:
            selected.add(nbr)
    selected = set(sorted(selected, key=lambda n: graph.degree(n), reverse=True)[:limit])
    payload = graph_payload()
    names = {str(n): graph.nodes[n]["name"] for n in selected}
    entity_rows = []
    for node in selected:
        data = graph.nodes[node]
        entity_rows.append(
            {
                "id": str(node),
                "name": data["name"],
                "category": data["category"],
                "description": data.get("description", ""),
                "degree": int(graph.degree(node)),
                "confidence": data.get("confidence", 0.8),
            }
        )
    related_links = [link for link in payload["links"] if link["source"] in names and link["target"] in names]
    return {
        "matched": [names.get(str(n), "") for n in matched[:6]],
        "entities": sorted(entity_rows, key=lambda x: -x["degree"]),
        "relations": related_links,
    }


def shortest_path(source_id: int, target_id: int) -> dict[str, Any]:
    graph = build_graph()
    if source_id not in graph or target_id not in graph:
        return {"exists": False, "path": [], "links": []}
    try:
        nodes = nx.shortest_path(graph.to_undirected(), source=source_id, target=target_id)
    except nx.NetworkXNoPath:
        return {"exists": False, "path": [], "links": []}
    payload_nodes = []
    payload_links = []
    for node in nodes:
        data = graph.nodes[node]
        payload_nodes.append({"id": str(node), "name": data["name"], "category": data["category"]})
    for u, v in zip(nodes, nodes[1:]):
        edge = None
        if graph.has_edge(u, v):
            edge = next(iter(graph.get_edge_data(u, v).values()))
        elif graph.has_edge(v, u):
            edge = next(iter(graph.get_edge_data(v, u).values()))
        if edge:
            payload_links.append({"source": str(u), "target": str(v), "type": edge["relation_type"], "evidence": edge["evidence"]})
    return {"exists": True, "path": payload_nodes, "links": payload_links}


def graph_summary_for_ai(kb_id: int | None = None) -> str:
    payload = graph_payload(kb_id=kb_id)
    stats = payload["stats"]
    top = "、".join(f"{item['name']}({item['degree']})" for item in stats.get("top_entities", []))
    return f"当前图谱包含 {stats['entities']} 个实体、{stats['relations']} 条关系、{stats['communities']} 个知识主题。核心实体：{top}。"
