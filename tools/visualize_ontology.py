#!/usr/bin/env python3
"""Generate a self-contained OpenXOntology plant-model workbench."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from collections import deque
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, MutableMapping, Optional, Sequence

from rdflib import BNode, Graph, OWL, RDF, RDFS, URIRef


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
DEFAULT_APPLICATION_ONTOLOGY = ROOT / "ontology" / "OpenXApplicationOntology.ttl"
DEFAULT_OUTPUT = ROOT / "visualization" / "openxontology.html"
WORKBENCH_TEMPLATE = ROOT / "tools" / "templates" / "openxontology_workbench.html"
DEFAULT_OPERATIONAL_SEED = ROOT / "data" / "operational_instance_seed.json"
DEFAULT_CLASSIFICATION_BUNDLE_EXAMPLE = ROOT / "data" / "operational_classification_bundle.example.json"

CORE_NAMESPACE = "http://ontology.asam.net/ontologies/Core#"
DOMAIN_NAMESPACE = "http://ontology.asam.net/ontologies/Domain#"
APPLICATION_NAMESPACE = "urn:openxontology:application#"


def load_graph(path: Path) -> Graph:
    """Load a Turtle ontology from *path*."""
    if not path.is_file():
        raise FileNotFoundError("Ontology file not found: {}".format(path))
    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def load_operational_seed(path: Path) -> Dict[str, object]:
    """Load and minimally validate the curated OPERATIONAL.md seed workspace."""
    if not path.is_file():
        raise FileNotFoundError("Operational seed file not found: {}".format(path))
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("Invalid operational seed JSON: {}".format(error)) from error
    if (
        not isinstance(value, dict)
        or value.get("kind") != "operational-instance-workspace"
        or value.get("schemaVersion") != "3.0.0"
    ):
        raise ValueError(
            "Operational seed must be an operational-instance-workspace schema 3.0.0"
        )
    source = value.get("designSource")
    if not isinstance(source, dict) or source.get("path") != "OPERATIONAL.md":
        raise ValueError("Operational seed must identify OPERATIONAL.md as designSource")
    if source.get("revision") != "operational-md-v1" or source.get("status") != "Baseline":
        raise ValueError(
            "Operational seed designSource must use operational-md-v1 Baseline"
        )
    source_sha256 = source.get("sha256")
    if not isinstance(source_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", source_sha256):
        raise ValueError("Operational seed designSource.sha256 must be a lowercase SHA-256")
    source_path = ROOT / "OPERATIONAL.md"
    if not source_path.is_file():
        raise FileNotFoundError("Operational design source not found: {}".format(source_path))
    actual_sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if source_sha256 != actual_sha256:
        raise ValueError(
            "Operational seed designSource.sha256 does not match OPERATIONAL.md"
        )
    for key in (
        "factors",
        "relationAssertions",
        "relationRoleSchemas",
        "compatibilityConstraints",
        "relationInferenceRules",
        "situationPatterns",
        "scenarioPatterns",
        "assessments",
        "operationalCandidateTransfers",
        "reviewDecisions",
    ):
        if not isinstance(value.get(key), list):
            raise ValueError("Operational seed {} must be an array".format(key))
    catalog_sources = value.get("catalogSources")
    if not isinstance(catalog_sources, list) or len(catalog_sources) != 1:
        raise ValueError("Operational seed must contain one baseline catalog source")
    catalog_source = catalog_sources[0]
    if (
        not isinstance(catalog_source, dict)
        or catalog_source.get("id") != source.get("id")
        or catalog_source.get("revision") != source.get("revision")
        or catalog_source.get("sha256") != source.get("sha256")
        or catalog_source.get("locator") != source.get("path")
    ):
        raise ValueError("Operational seed catalog source must match designSource")
    for index, factor in enumerate(value.get("factors", []), start=1):
        if (
            not isinstance(factor, dict)
            or factor.get("catalogSourceId") != catalog_source.get("id")
            or factor.get("catalogSourceRevision") != catalog_source.get("revision")
        ):
            raise ValueError(
                "Operational seed factor {} must reference the baseline catalog source".format(
                    index
                )
            )
    for index, assertion in enumerate(value.get("relationAssertions", []), start=1):
        if (
            not isinstance(assertion, dict)
            or assertion.get("catalogSourceId") != catalog_source.get("id")
            or assertion.get("catalogSourceRevision") != catalog_source.get("revision")
        ):
            raise ValueError(
                "Operational seed relation assertion {} must reference the baseline catalog source".format(
                    index
                )
            )
    retired_artifacts = value.get("retiredArtifacts")
    if not isinstance(retired_artifacts, dict):
        raise ValueError("Operational seed retiredArtifacts must be an object")
    for key in ("plantModelExtensionCases", "reviewDecisions"):
        if not isinstance(retired_artifacts.get(key), list):
            raise ValueError("Operational seed retiredArtifacts.{} must be an array".format(key))
    if value.get("situationPatterns"):
        raise ValueError("Operational seed situationPatterns must be empty; situations are inferred from relations")
    profile = value.get("inferenceProfile")
    if not isinstance(profile, dict):
        raise ValueError("Operational seed inferenceProfile must be an object")
    base_sha256 = profile.get("baseOntologySha256")
    if profile.get("baseOntologyVersion") != "1.0.0":
        raise ValueError("Operational seed base ontology version must be 1.0.0")
    if not isinstance(base_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", base_sha256):
        raise ValueError("Operational seed inferenceProfile.baseOntologySha256 must be a lowercase SHA-256")
    actual_base_sha256 = hashlib.sha256(DEFAULT_ONTOLOGY.read_bytes()).hexdigest()
    if base_sha256 != actual_base_sha256:
        raise ValueError("Operational seed base ontology SHA-256 does not match OpenXOntology.ttl")
    if profile.get("applicationOntologyPath") != "ontology/OpenXApplicationOntology.ttl":
        raise ValueError("Operational seed must identify OpenXApplicationOntology.ttl")
    application_sha256 = profile.get("applicationOntologySha256")
    if not isinstance(application_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", application_sha256):
        raise ValueError("Operational seed applicationOntologySha256 must be a lowercase SHA-256")
    actual_application_sha256 = hashlib.sha256(DEFAULT_APPLICATION_ONTOLOGY.read_bytes()).hexdigest()
    if application_sha256 != actual_application_sha256:
        raise ValueError("Operational seed application ontology SHA-256 does not match OpenXApplicationOntology.ttl")
    if profile.get("applicationOntologyVersion") != "0.3.0":
        raise ValueError("Operational seed application ontology version must be 0.3.0")
    return value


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
    if iri.startswith(APPLICATION_NAMESPACE):
        return "Application"
    return "Other"


def extract_dataset(graph: Graph) -> Dict[str, object]:
    """Extract deterministic schema and named-instance data for browser rendering."""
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
            "properties": [],
            "restrictions": [],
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
                {"source": child_id, "target": parent_id, "type": "subClassOf"}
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
        for layer in ("Core", "Domain", "Application", "Other")
    }
    object_property_iris = {
        subject
        for subject in graph.subjects(RDF.type, OWL.ObjectProperty)
        if isinstance(subject, URIRef)
    }
    datatype_property_iris = {
        subject
        for subject in graph.subjects(RDF.type, OWL.DatatypeProperty)
        if isinstance(subject, URIRef)
    }
    property_kinds = [
        (property_iri, "ObjectProperty")
        for property_iri in object_property_iris
    ] + [
        (property_iri, "DatatypeProperty")
        for property_iri in datatype_property_iris
    ]
    for property_iri, property_kind in sorted(property_kinds, key=lambda item: str(item[0])):
        property_id = str(property_iri)
        property_label = first_text(graph.objects(property_iri, RDFS.label)) or iri_local_name(property_id)
        property_comment = first_text(graph.objects(property_iri, RDFS.comment))
        domains = sorted(
            str(value)
            for value in graph.objects(property_iri, RDFS.domain)
            if isinstance(value, URIRef)
        )
        ranges = sorted(
            str(value)
            for value in graph.objects(property_iri, RDFS.range)
            if isinstance(value, URIRef)
        )
        for domain_id in domains:
            if domain_id not in mutable_nodes:
                continue
            mutable_nodes[domain_id]["properties"].append(  # type: ignore[union-attr]
                {
                    "propertyIri": property_id,
                    "propertyLabel": property_label,
                    "propertyKind": property_kind,
                    "direction": "domain",
                    "relatedIris": ranges,
                    "relatedLabels": [
                        str(mutable_nodes[value]["label"])
                        if value in mutable_nodes
                        else iri_local_name(value)
                        for value in ranges
                    ],
                    "comment": property_comment,
                }
            )
        for range_id in ranges:
            if range_id not in mutable_nodes:
                continue
            mutable_nodes[range_id]["properties"].append(  # type: ignore[union-attr]
                {
                    "propertyIri": property_id,
                    "propertyLabel": property_label,
                    "propertyKind": property_kind,
                    "direction": "range",
                    "relatedIris": domains,
                    "relatedLabels": [
                        str(mutable_nodes[value]["label"])
                        if value in mutable_nodes
                        else iri_local_name(value)
                        for value in domains
                    ],
                    "comment": property_comment,
                }
            )

    restriction_predicates = (
        OWL.someValuesFrom,
        OWL.allValuesFrom,
        OWL.hasValue,
        OWL.cardinality,
        OWL.minCardinality,
        OWL.maxCardinality,
        OWL.qualifiedCardinality,
        OWL.minQualifiedCardinality,
        OWL.maxQualifiedCardinality,
    )
    for class_iri in class_iris:
        class_id = str(class_iri)
        restrictions: List[Dict[str, object]] = []
        for restriction in graph.objects(class_iri, RDFS.subClassOf):
            if not isinstance(restriction, BNode):
                continue
            property_iri = graph.value(restriction, OWL.onProperty)
            if not isinstance(property_iri, URIRef):
                continue
            property_id = str(property_iri)
            property_label = first_text(graph.objects(property_iri, RDFS.label)) or iri_local_name(property_id)
            qualified_target = graph.value(restriction, OWL.onClass) or graph.value(restriction, OWL.onDataRange)
            for predicate in restriction_predicates:
                value = graph.value(restriction, predicate)
                if value is None:
                    continue
                target = qualified_target if qualified_target is not None else value
                target_id = str(target)
                target_label = (
                    first_text(graph.objects(target, RDFS.label)) or iri_local_name(target_id)
                    if isinstance(target, URIRef)
                    else target_id
                )
                restrictions.append(
                    {
                        "propertyIri": property_id,
                        "propertyLabel": property_label,
                        "kind": iri_local_name(str(predicate)),
                        "value": str(value),
                        "targetIri": target_id if isinstance(target, URIRef) else "",
                        "targetLabel": target_label,
                    }
                )
        mutable_nodes[class_id]["restrictions"] = sorted(  # type: ignore[index]
            restrictions,
            key=lambda item: (
                str(item["propertyLabel"]),
                str(item["kind"]),
                str(item["targetLabel"]),
            ),
        )

    for node in mutable_nodes.values():
        node["properties"] = sorted(  # type: ignore[index]
            node["properties"],  # type: ignore[arg-type]
            key=lambda item: (
                str(item["propertyLabel"]),
                str(item["direction"]),
                str(item["propertyIri"]),
            ),
        )
    schema_resources = {
        subject
        for schema_type in (
            OWL.Class,
            OWL.ObjectProperty,
            OWL.DatatypeProperty,
            OWL.AnnotationProperty,
            OWL.Ontology,
            RDF.Property,
        )
        for subject in graph.subjects(RDF.type, schema_type)
        if isinstance(subject, URIRef)
    }

    explicit_individuals = {
        subject
        for subject in graph.subjects(RDF.type, OWL.NamedIndividual)
        if isinstance(subject, URIRef)
    }
    typed_individuals = {
        subject
        for subject, object_type in graph.subject_objects(RDF.type)
        if isinstance(subject, URIRef) and object_type in known
    }
    individual_iris = sorted(
        (explicit_individuals | typed_individuals) - schema_resources,
        key=str,
    )
    individual_set = set(individual_iris)
    instances: List[Dict[str, object]] = []
    for individual in individual_iris:
        iri = str(individual)
        types = sorted(
            str(object_type)
            for object_type in graph.objects(individual, RDF.type)
            if isinstance(object_type, URIRef) and object_type in known
        )
        type_layers = [ontology_layer(type_iri) for type_iri in types]
        instances.append(
            {
                "id": iri,
                "iri": iri,
                "label": first_text(graph.objects(individual, RDFS.label))
                or iri_local_name(iri),
                "comment": first_text(graph.objects(individual, RDFS.comment)),
                "types": types,
                "layer": type_layers[0] if type_layers else ontology_layer(iri),
                "source": "base",
            }
        )

    instance_edges: List[Dict[str, str]] = []
    for source, predicate, target in graph:
        if (
            source in individual_set
            and target in individual_set
            and predicate in object_property_iris
        ):
            predicate_iri = str(predicate)
            instance_edges.append(
                {
                    "source": str(source),
                    "target": str(target),
                    "property": predicate_iri,
                    "propertyLabel": first_text(graph.objects(predicate, RDFS.label))
                    or iri_local_name(predicate_iri),
                    "sourceKind": "base",
                }
            )
    instance_edges.sort(
        key=lambda edge: (edge["source"], edge["property"], edge["target"])
    )

    return {
        "nodes": nodes,
        "edges": edges,
        "instances": instances,
        "instanceEdges": instance_edges,
        "stats": {
            "classes": len(nodes),
            "subClassOf": len(edges),
            "anonymousRestrictions": anonymous_restrictions,
            "objectProperties": len(object_property_iris),
            "datatypeProperties": len(datatype_property_iris),
            "namedInstances": len(instances),
            "instanceRelations": len(instance_edges),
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

    ordered = sorted(
        nodes, key=lambda node: (str(node["label"]).casefold(), str(node["id"]))
    )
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
            key=lambda iri: (str(index[str(iri)]["label"]).casefold(), str(iri)),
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
    operational_seed: Optional[Mapping[str, object]] = None,
) -> str:
    """Render a self-contained ontology and plant-model workbench."""
    select_neighborhood(dataset, focus_id, depth=depth, max_nodes=max_nodes)
    if not WORKBENCH_TEMPLATE.is_file():
        raise FileNotFoundError("Workbench template not found: {}".format(WORKBENCH_TEMPLATE))
    template = WORKBENCH_TEMPLATE.read_text(encoding="utf-8")
    seed = operational_seed or load_operational_seed(DEFAULT_OPERATIONAL_SEED)
    if not DEFAULT_CLASSIFICATION_BUNDLE_EXAMPLE.is_file():
        raise FileNotFoundError(
            "Classification bundle example not found: {}".format(
                DEFAULT_CLASSIFICATION_BUNDLE_EXAMPLE
            )
        )
    classification_bundle_example = json.loads(
        DEFAULT_CLASSIFICATION_BUNDLE_EXAMPLE.read_text(encoding="utf-8")
    )
    replacements = {
        "@@TITLE@@": html.escape(ontology_name),
        "@@TITLE_JSON@@": json_for_html(ontology_name),
        "@@DATASET@@": json_for_html(dataset),
        "@@OPERATIONAL_SEED@@": json_for_html(seed),
        "@@CLASSIFICATION_BUNDLE_EXAMPLE@@": json_for_html(classification_bundle_example),
        "@@CONFIG@@": json_for_html(
            {"focus": focus_id, "depth": depth, "maxNodes": max_nodes}
        ),
    }
    marker_pattern = re.compile("|".join(re.escape(marker) for marker in replacements))
    return marker_pattern.sub(lambda match: replacements[match.group(0)], template)


def write_visualization(
    graph: Graph,
    output_path: Path,
    focus: Optional[str],
    depth: int,
    max_nodes: int,
    operational_seed_path: Path = DEFAULT_OPERATIONAL_SEED,
) -> Dict[str, object]:
    """Extract, render, and write an ontology workbench."""
    dataset = extract_dataset(graph)
    focus_id = resolve_focus(dataset, focus)
    rendered = render_html(
        dataset,
        focus_id,
        depth,
        max_nodes,
        operational_seed=load_operational_seed(operational_seed_path),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    return dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a self-contained OpenXOntology plant-model workbench."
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
        "--operational-seed",
        type=Path,
        default=DEFAULT_OPERATIONAL_SEED,
        help="curated OPERATIONAL.md seed JSON (default: %(default)s)",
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
    operational_seed_path = args.operational_seed.expanduser().resolve()
    try:
        graph = load_graph(input_path)
        if input_path == DEFAULT_ONTOLOGY.resolve():
            graph.parse(DEFAULT_APPLICATION_ONTOLOGY, format="turtle")
        dataset = write_visualization(
            graph,
            output_path,
            focus=args.focus,
            depth=args.depth,
            max_nodes=args.max_nodes,
            operational_seed_path=operational_seed_path,
        )
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
    print(
        "Wrote {:,} classes, {:,} subclass relationships, and {:,} named instances to {}".format(
            dataset["stats"]["classes"],  # type: ignore[index]
            dataset["stats"]["subClassOf"],  # type: ignore[index]
            dataset["stats"]["namedInstances"],  # type: ignore[index]
            output_path,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
