#!/usr/bin/env python3
"""Inspect and query the ASAM OpenXOntology Turtle distribution."""

import argparse
import csv
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

from rdflib import Graph, OWL, RDF, RDFS, URIRef
from rdflib.query import Result


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
EXPECTED_ONTOLOGY_IRI = URIRef(
    "http://ontology.asam.net/ontologies/OpenXOntology.owl"
)

RESOURCE_KINDS: Sequence[Tuple[URIRef, str]] = (
    (OWL.Ontology, "ontology"),
    (OWL.Class, "class"),
    (OWL.ObjectProperty, "object-property"),
    (OWL.DatatypeProperty, "datatype-property"),
    (OWL.AnnotationProperty, "annotation-property"),
    (OWL.NamedIndividual, "individual"),
)


def load_graph(path: Path) -> Graph:
    if not path.is_file():
        raise FileNotFoundError("Ontology file not found: {}".format(path))

    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def one_text(values: Iterable[object]) -> str:
    for value in values:
        return str(value)
    return "-"


def count_typed(graph: Graph, rdf_type: URIRef) -> int:
    return len(set(graph.subjects(RDF.type, rdf_type)))


def command_info(graph: Graph, ontology_path: Path) -> int:
    ontology_iris = sorted(
        set(graph.subjects(RDF.type, OWL.Ontology)), key=lambda item: str(item)
    )
    ontology_iri = ontology_iris[0] if ontology_iris else None

    print("ASAM OpenXOntology")
    print("  file: {}".format(ontology_path))
    print("  ontology IRI: {}".format(ontology_iri or "-"))
    if ontology_iri is not None:
        print(
            "  version IRI: {}".format(
                one_text(graph.objects(ontology_iri, OWL.versionIRI))
            )
        )
        version_info = [
            str(value) for value in graph.objects(ontology_iri, OWL.versionInfo)
        ]
        version = next(
            (
                value
                for value in version_info
                if value.casefold().startswith("version ")
            ),
            version_info[0] if version_info else "-",
        )
        print(
            "  version: {}".format(version)
        )
    print("  triples: {:,}".format(len(graph)))
    print("  classes: {:,}".format(count_typed(graph, OWL.Class)))
    print(
        "  object properties: {:,}".format(
            count_typed(graph, OWL.ObjectProperty)
        )
    )
    print(
        "  datatype properties: {:,}".format(
            count_typed(graph, OWL.DatatypeProperty)
        )
    )
    print(
        "  annotation properties: {:,}".format(
            count_typed(graph, OWL.AnnotationProperty)
        )
    )
    print(
        "  named individuals: {:,}".format(
            count_typed(graph, OWL.NamedIndividual)
        )
    )
    return 0


def command_verify(graph: Graph, ontology_path: Path) -> int:
    problems: List[str] = []

    if (EXPECTED_ONTOLOGY_IRI, RDF.type, OWL.Ontology) not in graph:
        problems.append(
            "expected ontology declaration is missing: {}".format(
                EXPECTED_ONTOLOGY_IRI
            )
        )
    if not any(graph.objects(EXPECTED_ONTOLOGY_IRI, OWL.versionIRI)):
        problems.append("owl:versionIRI is missing")
    if not any(graph.objects(EXPECTED_ONTOLOGY_IRI, OWL.versionInfo)):
        problems.append("owl:versionInfo is missing")
    if not any(graph.subjects(RDF.type, OWL.Class)):
        problems.append("no owl:Class declarations were found")

    if problems:
        print("Verification failed for {}:".format(ontology_path), file=sys.stderr)
        for problem in problems:
            print("  - {}".format(problem), file=sys.stderr)
        return 1

    print(
        "OK: parsed {:,} triples and found {:,} OWL classes in {}".format(
            len(graph), count_typed(graph, OWL.Class), ontology_path
        )
    )
    return 0


def resource_kind(graph: Graph, resource: URIRef) -> str:
    types = set(graph.objects(resource, RDF.type))
    for rdf_type, kind in RESOURCE_KINDS:
        if rdf_type in types:
            return kind
    return "resource"


def resource_name(graph: Graph, resource: URIRef) -> str:
    try:
        return graph.namespace_manager.normalizeUri(resource)
    except (KeyError, ValueError):
        return str(resource)


def command_search(graph: Graph, term: str, limit: int) -> int:
    needle = term.casefold()
    matches: Set[URIRef] = set()

    for subject in set(graph.subjects()):
        if not isinstance(subject, URIRef):
            continue

        searchable = [str(subject)]
        searchable.extend(str(value) for value in graph.objects(subject, RDFS.label))
        searchable.extend(str(value) for value in graph.objects(subject, RDFS.comment))
        if any(needle in value.casefold() for value in searchable):
            matches.add(subject)

    ordered = sorted(
        matches,
        key=lambda resource: (
            resource_kind(graph, resource),
            resource_name(graph, resource).casefold(),
        ),
    )

    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("type", "identifier", "label"))
    for resource in ordered[:limit]:
        writer.writerow(
            (
                resource_kind(graph, resource),
                resource_name(graph, resource),
                one_text(graph.objects(resource, RDFS.label)),
            )
        )

    if not ordered:
        print("No matches for {!r}.".format(term), file=sys.stderr)
        return 1

    if len(ordered) > limit:
        print(
            "Showing {} of {} matches. Increase --limit to see more.".format(
                limit, len(ordered)
            ),
            file=sys.stderr,
        )
    return 0


def term_to_text(graph: Graph, value: Optional[object]) -> str:
    if value is None:
        return ""
    if hasattr(value, "n3"):
        return value.n3(namespace_manager=graph.namespace_manager)
    return str(value)


def print_query_result(graph: Graph, result: Result, output_format: str) -> None:
    if result.type == "ASK":
        print(str(bool(result.askAnswer)).lower())
        return

    if result.type == "SELECT":
        writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
        variables = list(result.vars or [])
        writer.writerow(str(variable) for variable in variables)
        for row in result:
            writer.writerow(term_to_text(graph, row.get(variable)) for variable in variables)
        return

    result_graph = result.graph
    if result_graph is None:
        raise RuntimeError("The SPARQL query did not return a printable result")
    serialized = result_graph.serialize(format=output_format)
    if isinstance(serialized, bytes):
        sys.stdout.buffer.write(serialized)
    else:
        sys.stdout.write(serialized)
        if serialized and not serialized.endswith("\n"):
            sys.stdout.write("\n")


def command_query(graph: Graph, query_path: Path, output_format: str) -> int:
    if not query_path.is_file():
        print("Query file not found: {}".format(query_path), file=sys.stderr)
        return 2

    query_text = query_path.read_text(encoding="utf-8")
    result = graph.query(query_text)
    print_query_result(graph, result, output_format)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect and query the ASAM OpenXOntology distribution."
    )
    parser.add_argument(
        "--ontology",
        type=Path,
        default=DEFAULT_ONTOLOGY,
        help="path to a Turtle ontology file (default: %(default)s)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("info", help="show ontology metadata and resource counts")
    subparsers.add_parser("verify", help="parse the ontology and verify its metadata")

    search_parser = subparsers.add_parser(
        "search", help="search resource IRIs, labels, and comments"
    )
    search_parser.add_argument("term", help="case-insensitive search term")
    search_parser.add_argument(
        "--limit", type=int, default=25, help="maximum rows to print (default: 25)"
    )

    query_parser = subparsers.add_parser("query", help="execute a SPARQL query file")
    query_parser.add_argument("query_file", type=Path, help="path to a .rq file")
    query_parser.add_argument(
        "--format",
        default="turtle",
        help="serialization for CONSTRUCT/DESCRIBE results (default: turtle)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    ontology_path = args.ontology.expanduser().resolve()
    try:
        graph = load_graph(ontology_path)
        if args.command == "info":
            return command_info(graph, ontology_path)
        if args.command == "verify":
            return command_verify(graph, ontology_path)
        if args.command == "search":
            if args.limit < 1:
                parser.error("--limit must be at least 1")
            return command_search(graph, args.term, args.limit)
        if args.command == "query":
            return command_query(graph, args.query_file, args.format)
    except Exception as exc:  # Keep command-line failures compact and actionable.
        print("error: {}".format(exc), file=sys.stderr)
        return 1

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
