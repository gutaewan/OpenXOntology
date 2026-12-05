#!/usr/bin/env python3
"""Generate a self-contained browser explorer for an OWL class hierarchy."""

from __future__ import annotations

import argparse
import html
import json
from collections import deque
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, MutableMapping, Optional, Sequence

from rdflib import BNode, Graph, OWL, RDF, RDFS, URIRef


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
DEFAULT_OUTPUT = ROOT / "visualization" / "openxontology.html"

CORE_NAMESPACE = "http://ontology.asam.net/ontologies/Core#"
DOMAIN_NAMESPACE = "http://ontology.asam.net/ontologies/Domain#"


def load_graph(path: Path) -> Graph:
    """Load a Turtle ontology from *path*."""
    if not path.is_file():
        raise FileNotFoundError("Ontology file not found: {}".format(path))
    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def first_text(values: Iterable[object]) -> str:
    """Return the first value as text, preferring deterministic ordering."""
    texts = sorted(str(value) for value in values)
    return texts[0] if texts else ""


def iri_local_name(iri: str) -> str:
    """Return a readable local name for a URI string."""
    fragment = iri.rsplit("#", 1)[-1]
    return fragment.rsplit("/", 1)[-1] or iri


def ontology_layer(iri: str) -> str:
    """Classify an IRI into the OpenX Core, Domain, or Other layer."""
    if iri.startswith(CORE_NAMESPACE):
        return "Core"
    if iri.startswith(DOMAIN_NAMESPACE):
        return "Domain"
    return "Other"


def extract_dataset(graph: Graph) -> Dict[str, object]:
    """Extract deterministic class and subclass data for browser rendering."""
    class_iris = sorted(
        {
            subject
            for subject in graph.subjects(RDF.type, OWL.Class)
            if isinstance(subject, URIRef)
        },
        key=str,
    )
    known = set(class_iris)

    mutable_nodes: MutableMapping[str, Dict[str, object]] = {}
    for class_iri in class_iris:
        iri = str(class_iri)
        label = first_text(graph.objects(class_iri, RDFS.label))
        mutable_nodes[iri] = {
            "id": iri,
            "iri": iri,
            "label": label or iri_local_name(iri),
            "comment": first_text(graph.objects(class_iri, RDFS.comment)),
            "layer": ontology_layer(iri),
            "parents": [],
            "children": [],
        }

    edges: List[Dict[str, str]] = []
    anonymous_restrictions = 0
    for child in class_iris:
        anonymous_restrictions += sum(
            1
            for parent in graph.objects(child, RDFS.subClassOf)
            if isinstance(parent, BNode)
        )
        parents = sorted(
            {
                parent
                for parent in graph.objects(child, RDFS.subClassOf)
                if isinstance(parent, URIRef) and parent in known
            },
            key=str,
        )
        child_id = str(child)
        for parent in parents:
            parent_id = str(parent)
            mutable_nodes[child_id]["parents"].append(parent_id)  # type: ignore[union-attr]
            mutable_nodes[parent_id]["children"].append(child_id)  # type: ignore[union-attr]
            edges.append(
                {
                    "source": child_id,
                    "target": parent_id,
                    "type": "subClassOf",
                }
            )

    nodes = []
    for iri in sorted(mutable_nodes):
        node = mutable_nodes[iri]
        node["parents"] = sorted(node["parents"])  # type: ignore[arg-type]
        node["children"] = sorted(node["children"])  # type: ignore[arg-type]
        nodes.append(node)

    edges.sort(key=lambda edge: (edge["source"], edge["target"], edge["type"]))
    layer_counts = {
        layer: sum(1 for node in nodes if node["layer"] == layer)
        for layer in ("Core", "Domain", "Other")
    }
    object_properties = len(
        {
            subject
            for subject in graph.subjects(RDF.type, OWL.ObjectProperty)
            if isinstance(subject, URIRef)
        }
    )
    datatype_properties = len(
        {
            subject
            for subject in graph.subjects(RDF.type, OWL.DatatypeProperty)
            if isinstance(subject, URIRef)
        }
    )
    return {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "classes": len(nodes),
            "subClassOf": len(edges),
            "anonymousRestrictions": anonymous_restrictions,
            "objectProperties": object_properties,
            "datatypeProperties": datatype_properties,
            "layers": layer_counts,
        },
    }


def node_index(dataset: Mapping[str, object]) -> Dict[str, Mapping[str, object]]:
    """Create a class IRI to node lookup for an extracted dataset."""
    return {
        str(node["id"]): node
        for node in dataset.get("nodes", [])  # type: ignore[union-attr]
    }


def resolve_focus(dataset: Mapping[str, object], focus: Optional[str]) -> str:
    """Resolve an IRI, exact label, or unique substring to a class IRI."""
    nodes = list(dataset.get("nodes", []))  # type: ignore[arg-type]
    if not nodes:
        raise ValueError("The ontology does not contain any named OWL classes")

    ordered = sorted(nodes, key=lambda node: (str(node["label"]).casefold(), str(node["id"])))
    if not focus:
        for preferred in ("DomainConcepts", "CoreConcepts"):
            for node in ordered:
                if str(node["label"]) == preferred:
                    return str(node["id"])
        return str(ordered[0]["id"])

    needle = focus.casefold()
    exact = [
        node
        for node in ordered
        if needle in {str(node["id"]).casefold(), str(node["label"]).casefold()}
    ]
    if exact:
        return str(exact[0]["id"])

    contains = [
        node
        for node in ordered
        if needle in str(node["label"]).casefold()
        or needle in str(node["id"]).casefold()
    ]
    if not contains:
        raise ValueError("No ontology class matches focus {!r}".format(focus))
    if len(contains) > 1:
        labels = ", ".join(str(node["label"]) for node in contains[:5])
        suffix = " ..." if len(contains) > 5 else ""
        raise ValueError(
            "Ambiguous focus {!r}; use an exact class name or IRI (matches: {}{})".format(
                focus, labels, suffix
            )
        )
    return str(contains[0]["id"])


def select_neighborhood(
    dataset: Mapping[str, object],
    focus_id: str,
    depth: int = 2,
    max_nodes: int = 80,
) -> List[str]:
    """Return a deterministic breadth-first parent/child neighborhood."""
    if depth < 0:
        raise ValueError("depth must be zero or greater")
    if max_nodes < 1:
        raise ValueError("max_nodes must be at least one")

    index = node_index(dataset)
    if focus_id not in index:
        raise ValueError("Unknown focus class: {}".format(focus_id))

    selected: List[str] = []
    seen = {focus_id}
    queue = deque([(focus_id, 0)])
    while queue and len(selected) < max_nodes:
        current, distance = queue.popleft()
        selected.append(current)
        if distance >= depth:
            continue
        node = index[current]
        neighbours = sorted(
            set(node.get("parents", [])) | set(node.get("children", [])),
            key=lambda iri: (
                str(index[str(iri)]["label"]).casefold(),
                str(iri),
            ),
        )
        for neighbour in neighbours:
            neighbour_id = str(neighbour)
            if neighbour_id not in seen:
                seen.add(neighbour_id)
                queue.append((neighbour_id, distance + 1))
    return selected


def json_for_html(value: object) -> str:
    """Serialize JSON safely for embedding inside an HTML script element."""
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def render_html(
    dataset: Mapping[str, object],
    focus_id: str,
    depth: int,
    max_nodes: int,
    ontology_name: str = "ASAM OpenXOntology",
) -> str:
    """Render a self-contained interactive HTML class explorer."""
    # Validate initial settings before writing an artifact.
    select_neighborhood(dataset, focus_id, depth=depth, max_nodes=max_nodes)
    title = html.escape(ontology_name)
    embedded_dataset = json_for_html(dataset)
    embedded_config = json_for_html(
        {"focus": focus_id, "depth": depth, "maxNodes": max_nodes}
    )
    return """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} 클래스 탐색기</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #f7f8fa;
      --panel: #ffffff;
      --text: #1d2433;
      --muted: #5f697a;
      --border: #d8dde6;
      --focus: #1f5fbf;
      --core: #d9e7ff;
      --domain: #dff2e5;
      --other: #eee6fa;
      --selected: #fff0bd;
      --edge: #8290a3;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #11151c;
        --panel: #1a202b;
        --text: #edf1f7;
        --muted: #aeb8c8;
        --border: #3a4454;
        --focus: #80adff;
        --core: #243b63;
        --domain: #214b38;
        --other: #45335c;
        --selected: #654f16;
        --edge: #8491a4;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--bg); color: var(--text); font: 14px/1.45 system-ui, sans-serif; }}
    header {{ padding: 18px 22px 12px; border-bottom: 1px solid var(--border); background: var(--panel); }}
    h1 {{ margin: 0 0 4px; font-size: 21px; font-weight: 650; }}
    h2 {{ margin: 0 0 10px; font-size: 15px; }}
    p {{ margin: 0; }}
    .muted {{ color: var(--muted); }}
    .controls {{ display: grid; grid-template-columns: minmax(220px, 2fr) minmax(130px, 1fr) 90px 110px; gap: 10px; margin-top: 14px; }}
    label {{ display: grid; gap: 4px; color: var(--muted); font-size: 12px; }}
    input, select {{ width: 100%; min-height: 36px; padding: 7px 9px; color: var(--text); background: var(--panel); border: 1px solid var(--border); border-radius: 6px; font: inherit; }}
    input:focus, select:focus, button:focus {{ outline: 3px solid color-mix(in srgb, var(--focus) 35%, transparent); outline-offset: 1px; }}
    main {{ display: grid; grid-template-columns: 260px minmax(420px, 1fr) 330px; min-height: calc(100vh - 132px); }}
    aside, section {{ min-width: 0; padding: 16px; }}
    .results {{ border-right: 1px solid var(--border); background: var(--panel); }}
    .details {{ border-left: 1px solid var(--border); background: var(--panel); overflow-wrap: anywhere; }}
    #result-list, #relation-list {{ display: grid; gap: 5px; max-height: calc(100vh - 230px); overflow: auto; }}
    button.node-link {{ width: 100%; padding: 7px 9px; text-align: left; color: var(--text); background: transparent; border: 1px solid transparent; border-radius: 5px; font: inherit; cursor: pointer; }}
    button.node-link:hover {{ border-color: var(--border); background: var(--bg); }}
    button.node-link[aria-current="true"] {{ border-color: var(--focus); background: var(--selected); }}
    .badge {{ display: inline-block; margin-right: 5px; padding: 1px 5px; border-radius: 4px; color: var(--text); font-size: 11px; }}
    .Core {{ background: var(--core); }}
    .Domain {{ background: var(--domain); }}
    .Other {{ background: var(--other); }}
    .canvas-wrap {{ position: relative; overflow: hidden; }}
    .graph-toolbar {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }}
    .graph-actions {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
    .graph-toolbar button {{ min-height: 34px; padding: 6px 10px; color: var(--text); background: var(--panel); border: 1px solid var(--border); border-radius: 6px; font: inherit; cursor: pointer; }}
    .graph-toolbar button:hover {{ background: var(--bg); }}
    .graph-toolbar output {{ min-width: 52px; color: var(--muted); text-align: right; font-variant-numeric: tabular-nums; }}
    .interaction-hint {{ color: var(--muted); font-size: 12px; }}
    #graph {{ width: 100%; min-height: 620px; display: block; touch-action: none; user-select: none; cursor: grab; }}
    #graph.is-panning {{ cursor: grabbing; }}
    .edge {{ stroke: var(--edge); stroke-width: 1.4; marker-end: url(#arrow); }}
    .graph-node {{ cursor: pointer; }}
    .graph-node rect {{ stroke: var(--border); stroke-width: 1.2; rx: 7; }}
    .graph-node.selected rect {{ stroke: var(--focus); stroke-width: 3; fill: var(--selected); }}
    .graph-node text {{ fill: var(--text); font-size: 12px; pointer-events: none; }}
    .empty {{ padding: 12px; color: var(--muted); }}
    dl {{ display: grid; grid-template-columns: 82px 1fr; gap: 8px; margin: 14px 0; }}
    dt {{ color: var(--muted); }} dd {{ margin: 0; }}
    code {{ color: var(--text); font-family: ui-monospace, monospace; font-size: 12px; }}
    .legend {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 0 0 8px; color: var(--muted); font-size: 12px; }}
    @media (max-width: 920px) {{
      .controls {{ grid-template-columns: 1fr 1fr; }}
      main {{ grid-template-columns: 220px 1fr; }}
      .details {{ grid-column: 1 / -1; border-left: 0; border-top: 1px solid var(--border); }}
    }}
    @media (max-width: 620px) {{
      .controls, main {{ grid-template-columns: 1fr; }}
      .results {{ border-right: 0; border-bottom: 1px solid var(--border); }}
      #result-list {{ max-height: 220px; }}
      #graph {{ min-height: 500px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>{title} 클래스 탐색기</h1>
    <p id="summary" class="muted"></p>
    <div class="controls" role="search">
      <label>클래스 검색<input id="search" type="search" placeholder="예: Vehicle, Decelerate"></label>
      <label>검색 결과 계층<select id="layer"><option value="All">전체</option><option>Core</option><option>Domain</option><option>Other</option></select></label>
      <label>깊이<input id="depth" type="number" min="0" step="1"></label>
      <label>최대 노드<input id="max-nodes" type="number" min="1" max="250" step="1"></label>
    </div>
  </header>
  <main>
    <aside class="results" aria-label="검색 결과">
      <h2>클래스 <span id="result-status" class="muted"></span></h2>
      <div id="result-list"></div>
    </aside>
    <section class="canvas-wrap" aria-label="클래스 관계 그래프">
      <div class="graph-toolbar">
        <span class="interaction-hint">휠: 확대/축소 · 빈 공간 드래그: 이동</span>
        <div class="graph-actions" aria-label="그래프 보기 조작">
          <button id="zoom-out" type="button" aria-label="그래프 축소">− 축소</button>
          <button id="zoom-in" type="button" aria-label="그래프 확대">+ 확대</button>
          <button id="fit-view" type="button">전체 보기</button>
          <button id="focus-selected" type="button">선택 중심</button>
          <output id="zoom-status" aria-live="polite" aria-label="현재 확대 배율">100%</output>
        </div>
      </div>
      <div class="legend"><span><span class="badge Core">Core</span></span><span><span class="badge Domain">Domain</span></span><span><span class="badge Other">Other</span></span><span>화살표: 하위 → 상위</span><span id="graph-status"></span></div>
      <svg id="graph" role="img" aria-label="선택 클래스의 상위 및 하위 클래스 관계. 마우스 휠로 확대 또는 축소하고 빈 공간을 드래그하여 이동할 수 있습니다."></svg>
    </section>
    <aside class="details" aria-live="polite">
      <h2 id="detail-title">선택 클래스</h2>
      <p id="detail-comment" class="muted"></p>
      <dl id="detail-fields"></dl>
      <h2>직접 관계</h2>
      <div id="relation-list"></div>
    </aside>
  </main>
  <script id="ontology-data" type="application/json">{dataset}</script>
  <script id="ontology-config" type="application/json">{config}</script>
  <script>
  (() => {{
    "use strict";
    const data = JSON.parse(document.getElementById("ontology-data").textContent);
    const config = JSON.parse(document.getElementById("ontology-config").textContent);
    const byId = new Map(data.nodes.map(node => [node.id, node]));
    const search = document.getElementById("search");
    const layer = document.getElementById("layer");
    const depthInput = document.getElementById("depth");
    const maxNodesInput = document.getElementById("max-nodes");
    const results = document.getElementById("result-list");
    const graph = document.getElementById("graph");
    const zoomOutButton = document.getElementById("zoom-out");
    const zoomInButton = document.getElementById("zoom-in");
    const fitViewButton = document.getElementById("fit-view");
    const focusSelectedButton = document.getElementById("focus-selected");
    const zoomStatus = document.getElementById("zoom-status");
    const MIN_ZOOM = 0.35;
    const MAX_ZOOM = 8;
    let selected = config.focus;
    let baseView = {{x: 0, y: 0, width: 680, height: 460}};
    let view = {{...baseView}};
    let currentPositions = new Map();
    let panState = null;
    depthInput.value = String(config.depth);
    maxNodesInput.value = String(config.maxNodes);

    const ordered = [...data.nodes].sort((a, b) => a.label.localeCompare(b.label) || a.id.localeCompare(b.id));
    document.getElementById("summary").textContent = `${{data.stats.classes.toLocaleString()}}개 클래스 · ${{data.stats.objectProperties.toLocaleString()}}개 객체 속성 · ${{data.stats.datatypeProperties.toLocaleString()}}개 데이터 속성 · ${{data.stats.subClassOf.toLocaleString()}}개 직접 상속 관계 · ${{data.stats.anonymousRestrictions.toLocaleString()}}개 익명 제약은 그래프에서 생략`;

    function buttonFor(node, relation) {{
      const button = document.createElement("button");
      button.type = "button";
      button.className = "node-link";
      button.dataset.id = node.id;
      if (node.id === selected) button.setAttribute("aria-current", "true");
      const badge = document.createElement("span");
      badge.className = `badge ${{node.layer}}`;
      badge.textContent = relation || node.layer;
      button.append(badge, document.createTextNode(node.label));
      button.addEventListener("click", () => selectNode(node.id));
      return button;
    }}

    function updateResults() {{
      const needle = search.value.trim().toLocaleLowerCase();
      const layerName = layer.value;
      const allMatches = ordered.filter(node =>
        (layerName === "All" || node.layer === layerName) &&
        (!needle || node.label.toLocaleLowerCase().includes(needle) ||
          node.iri.toLocaleLowerCase().includes(needle) ||
          node.comment.toLocaleLowerCase().includes(needle))
      );
      const matches = allMatches.slice(0, 100);
      document.getElementById("result-status").textContent = `(${{matches.length}}/${{allMatches.length}})`;
      results.replaceChildren();
      if (!matches.length) {{
        const empty = document.createElement("p"); empty.className = "empty"; empty.textContent = "검색 결과가 없습니다."; results.append(empty); return;
      }}
      matches.forEach(node => results.append(buttonFor(node)));
    }}

    function collectNeighborhood() {{
      const maxDepth = Math.max(0, Number(depthInput.value) || 0);
      const maxNodes = Math.max(1, Math.min(250, Number(maxNodesInput.value) || config.maxNodes));
      const levels = new Map([[selected, 0]]);
      const queue = [[selected, 0]];
      let truncated = false;
      while (queue.length) {{
        const [id, distance] = queue.shift();
        if (Math.abs(distance) >= maxDepth) continue;
        const node = byId.get(id);
        const next = [
          ...node.parents.map(value => [value, distance - 1]),
          ...node.children.map(value => [value, distance + 1])
        ].sort((a, b) => byId.get(a[0]).label.localeCompare(byId.get(b[0]).label));
        for (const [nextId, nextLevel] of next) {{
          if (levels.has(nextId)) continue;
          if (levels.size >= maxNodes) {{ truncated = true; continue; }}
          levels.set(nextId, nextLevel); queue.push([nextId, nextLevel]);
        }}
      }}
      return {{levels, truncated, maxNodes}};
    }}

    function svgElement(name, attrs = {{}}) {{
      const element = document.createElementNS("http://www.w3.org/2000/svg", name);
      Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
      return element;
    }}

    function clamp(value, minimum, maximum) {{
      return Math.max(minimum, Math.min(maximum, value));
    }}

    function currentZoom() {{
      return baseView.width / view.width;
    }}

    function applyView() {{
      graph.setAttribute("viewBox", `${{view.x}} ${{view.y}} ${{view.width}} ${{view.height}}`);
      zoomStatus.value = `${{Math.round(currentZoom() * 100)}}%`;
    }}

    function fitView() {{
      view = {{...baseView}};
      applyView();
    }}

    function zoomAt(nextZoom, anchorX, anchorY) {{
      const boundedZoom = clamp(nextZoom, MIN_ZOOM, MAX_ZOOM);
      const relativeX = (anchorX - view.x) / view.width;
      const relativeY = (anchorY - view.y) / view.height;
      const nextWidth = baseView.width / boundedZoom;
      const nextHeight = baseView.height / boundedZoom;
      view = {{
        x: anchorX - relativeX * nextWidth,
        y: anchorY - relativeY * nextHeight,
        width: nextWidth,
        height: nextHeight
      }};
      applyView();
    }}

    function zoomBy(factor, anchor = null) {{
      const point = anchor || {{
        x: view.x + view.width / 2,
        y: view.y + view.height / 2
      }};
      zoomAt(currentZoom() * factor, point.x, point.y);
    }}

    function clientToSvg(clientX, clientY, inverseMatrix = null) {{
      const matrix = inverseMatrix || graph.getScreenCTM()?.inverse();
      if (!matrix) return null;
      const point = graph.createSVGPoint();
      point.x = clientX;
      point.y = clientY;
      return point.matrixTransform(matrix);
    }}

    function focusSelected() {{
      const position = currentPositions.get(selected);
      if (!position) return;
      const nextZoom = clamp(Math.max(currentZoom(), 2), MIN_ZOOM, MAX_ZOOM);
      const nextWidth = baseView.width / nextZoom;
      const nextHeight = baseView.height / nextZoom;
      view = {{
        x: position.x - nextWidth / 2,
        y: position.y - nextHeight / 2,
        width: nextWidth,
        height: nextHeight
      }};
      applyView();
    }}

    function drawGraph() {{
      const neighborhood = collectNeighborhood();
      const levels = neighborhood.levels;
      document.getElementById("graph-status").textContent = neighborhood.truncated ? `· ${{neighborhood.maxNodes}}개 제한으로 일부 노드 생략` : "";
      const groups = new Map();
      levels.forEach((levelValue, id) => {{ if (!groups.has(levelValue)) groups.set(levelValue, []); groups.get(levelValue).push(id); }});
      groups.forEach(ids => ids.sort((a, b) => byId.get(a).label.localeCompare(byId.get(b).label)));
      const orderedLevels = [...groups.keys()].sort((a, b) => a - b);
      const maxPerLevel = Math.max(...[...groups.values()].map(ids => ids.length), 1);
      const width = Math.max(680, maxPerLevel * 190 + 40);
      const height = Math.max(460, orderedLevels.length * 150 + 60);
      graph.replaceChildren();
      const defs = svgElement("defs");
      const marker = svgElement("marker", {{id: "arrow", viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse"}});
      marker.append(svgElement("path", {{d: "M 0 0 L 10 5 L 0 10 z", fill: "var(--edge)"}})); defs.append(marker); graph.append(defs);
      const positions = new Map();
      orderedLevels.forEach((levelValue, row) => {{
        const ids = groups.get(levelValue); const gap = width / (ids.length + 1);
        ids.forEach((id, col) => positions.set(id, {{x: gap * (col + 1), y: 65 + row * 150}}));
      }});
      data.edges.forEach(edge => {{
        if (!positions.has(edge.source) || !positions.has(edge.target)) return;
        const source = positions.get(edge.source), target = positions.get(edge.target);
        graph.append(svgElement("line", {{x1: source.x, y1: source.y - 26, x2: target.x, y2: target.y + 26, class: "edge"}}));
      }});
      positions.forEach((position, id) => {{
        const node = byId.get(id); const group = svgElement("g", {{class: `graph-node${{id === selected ? " selected" : ""}}`, transform: `translate(${{position.x - 78}} ${{position.y - 26}})`, role: "button", tabindex: "0", "aria-label": node.label}});
        const fill = node.layer === "Core" ? "var(--core)" : node.layer === "Domain" ? "var(--domain)" : "var(--other)";
        group.append(svgElement("rect", {{width: "156", height: "52", fill}}));
        const layerText = svgElement("text", {{x: "78", y: "16", "text-anchor": "middle"}}); layerText.textContent = node.layer;
        const labelText = svgElement("text", {{x: "78", y: "36", "text-anchor": "middle"}}); labelText.textContent = node.label.length > 23 ? `${{node.label.slice(0, 21)}}…` : node.label;
        group.append(layerText, labelText);
        group.addEventListener("click", () => selectNode(id));
        group.addEventListener("keydown", event => {{ if (event.key === "Enter" || event.key === " ") {{ event.preventDefault(); selectNode(id); }} }});
        graph.append(group);
      }});
      currentPositions = positions;
      baseView = {{x: 0, y: 0, width, height}};
      fitView();
    }}

    function updateDetails() {{
      const node = byId.get(selected);
      document.getElementById("detail-title").textContent = node.label;
      document.getElementById("detail-comment").textContent = node.comment || "설명이 없습니다.";
      const fields = document.getElementById("detail-fields"); fields.replaceChildren();
      [["계층", node.layer], ["IRI", node.iri], ["상위", String(node.parents.length)], ["하위", String(node.children.length)]].forEach(([term, value]) => {{
        const dt = document.createElement("dt"); dt.textContent = term; const dd = document.createElement("dd");
        if (term === "IRI") {{ const code = document.createElement("code"); code.textContent = value; dd.append(code); }} else dd.textContent = value;
        fields.append(dt, dd);
      }});
      const relations = document.getElementById("relation-list"); relations.replaceChildren();
      node.parents.forEach(id => relations.append(buttonFor(byId.get(id), "상위")));
      node.children.forEach(id => relations.append(buttonFor(byId.get(id), "하위")));
      if (!node.parents.length && !node.children.length) {{ const empty = document.createElement("p"); empty.className = "empty"; empty.textContent = "직접 상속 관계가 없습니다."; relations.append(empty); }}
    }}

    function selectNode(id) {{
      if (!byId.has(id)) return;
      selected = id; updateResults(); updateDetails(); drawGraph();
    }}

    search.addEventListener("input", updateResults);
    layer.addEventListener("change", updateResults);
    depthInput.addEventListener("change", drawGraph);
    maxNodesInput.addEventListener("change", drawGraph);
    zoomOutButton.addEventListener("click", () => zoomBy(1 / 1.25));
    zoomInButton.addEventListener("click", () => zoomBy(1.25));
    fitViewButton.addEventListener("click", fitView);
    focusSelectedButton.addEventListener("click", focusSelected);
    graph.addEventListener("wheel", event => {{
      if (!event.deltaY) return;
      event.preventDefault();
      const point = clientToSvg(event.clientX, event.clientY);
      if (!point) return;
      const exponent = clamp(-event.deltaY * 0.002, -0.5, 0.5);
      zoomBy(Math.exp(exponent), point);
    }}, {{passive: false}});
    graph.addEventListener("pointerdown", event => {{
      const nodeTarget = event.target.closest?.(".graph-node");
      if (event.button !== 0 || nodeTarget) return;
      const screenMatrix = graph.getScreenCTM();
      if (!screenMatrix) return;
      const inverseMatrix = screenMatrix.inverse();
      const point = clientToSvg(event.clientX, event.clientY, inverseMatrix);
      if (!point) return;
      panState = {{
        pointerId: event.pointerId,
        startPoint: point,
        startView: {{...view}},
        inverseMatrix
      }};
      graph.setPointerCapture(event.pointerId);
      graph.classList.add("is-panning");
      event.preventDefault();
    }});
    graph.addEventListener("pointermove", event => {{
      if (!panState || event.pointerId !== panState.pointerId) return;
      const point = clientToSvg(event.clientX, event.clientY, panState.inverseMatrix);
      if (!point) return;
      view = {{
        ...panState.startView,
        x: panState.startView.x - (point.x - panState.startPoint.x),
        y: panState.startView.y - (point.y - panState.startPoint.y)
      }};
      applyView();
    }});
    function endPan(event) {{
      if (!panState || event.pointerId !== panState.pointerId) return;
      if (graph.hasPointerCapture(event.pointerId)) graph.releasePointerCapture(event.pointerId);
      panState = null;
      graph.classList.remove("is-panning");
    }}
    graph.addEventListener("pointerup", endPan);
    graph.addEventListener("pointercancel", endPan);
    graph.addEventListener("lostpointercapture", event => {{
      if (panState && event.pointerId === panState.pointerId) {{
        panState = null;
        graph.classList.remove("is-panning");
      }}
    }});
    updateResults(); updateDetails(); drawGraph();
  }})();
  </script>
</body>
</html>
""".format(
        title=title,
        dataset=embedded_dataset,
        config=embedded_config,
    )


def write_visualization(
    graph: Graph,
    output_path: Path,
    focus: Optional[str],
    depth: int,
    max_nodes: int,
) -> Dict[str, object]:
    """Extract, render, and write an ontology visualization."""
    dataset = extract_dataset(graph)
    focus_id = resolve_focus(dataset, focus)
    rendered = render_html(dataset, focus_id, depth, max_nodes)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    return dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a self-contained OpenXOntology class explorer."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_ONTOLOGY,
        help="input Turtle ontology (default: %(default)s)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="output HTML path (default: %(default)s)",
    )
    parser.add_argument(
        "--focus",
        default="DomainConcepts",
        help="initial class IRI, exact label, or label fragment",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=2,
        help="initial parent/child traversal depth (default: 2)",
    )
    parser.add_argument(
        "--max-nodes",
        type=int,
        default=80,
        help="maximum nodes in the initial neighborhood (default: 80)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.depth < 0:
        parser.error("--depth must be zero or greater")
    if args.max_nodes < 1:
        parser.error("--max-nodes must be at least one")
    if args.max_nodes > 250:
        parser.error("--max-nodes must be 250 or less")

    input_path = args.input.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    try:
        graph = load_graph(input_path)
        dataset = write_visualization(
            graph,
            output_path,
            focus=args.focus,
            depth=args.depth,
            max_nodes=args.max_nodes,
        )
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
    print(
        "Wrote {:,} classes and {:,} subclass relationships to {}".format(
            dataset["stats"]["classes"],  # type: ignore[index]
            dataset["stats"]["subClassOf"],  # type: ignore[index]
            output_path,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
