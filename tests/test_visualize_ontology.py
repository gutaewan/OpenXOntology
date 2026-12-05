import json
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph

from tools.visualize_ontology import (
    DEFAULT_ONTOLOGY,
    extract_dataset,
    json_for_html,
    load_graph,
    render_html,
    resolve_focus,
    select_neighborhood,
    write_visualization,
)


TEST_ONTOLOGY = """
@prefix core: <http://ontology.asam.net/ontologies/Core#> .
@prefix domain: <http://ontology.asam.net/ontologies/Domain#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

core:testProperty a owl:ObjectProperty .
core:CoreConcepts a owl:Class ; rdfs:comment "Core root" .
domain:DomainConcepts a owl:Class ; rdfs:subClassOf core:CoreConcepts .
domain:Vehicle a owl:Class ; rdfs:subClassOf domain:DomainConcepts ;
    rdfs:label "Vehicle" ; rdfs:comment "A test vehicle." .
domain:Car a owl:Class ; rdfs:subClassOf domain:Vehicle .
domain:Car rdfs:subClassOf [
    a owl:Restriction ;
    owl:onProperty core:testProperty ;
    owl:someValuesFrom domain:Vehicle
] .
domain:Truck a owl:Class ; rdfs:subClassOf domain:Vehicle .
"""


class VisualizeOntologyTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph().parse(data=TEST_ONTOLOGY, format="turtle")
        self.dataset = extract_dataset(self.graph)

    def test_extract_dataset_is_deterministic_and_bidirectional(self):
        self.assertEqual(self.dataset["stats"]["classes"], 5)
        self.assertEqual(self.dataset["stats"]["subClassOf"], 4)
        self.assertEqual(self.dataset["stats"]["anonymousRestrictions"], 1)
        self.assertEqual(self.dataset["stats"]["objectProperties"], 1)
        self.assertEqual(self.dataset["stats"]["datatypeProperties"], 0)
        self.assertEqual(self.dataset["stats"]["layers"], {"Core": 1, "Domain": 4, "Other": 0})

        nodes = {node["label"]: node for node in self.dataset["nodes"]}
        self.assertEqual(nodes["Vehicle"]["comment"], "A test vehicle.")
        self.assertEqual(
            [node_id.rsplit("#", 1)[-1] for node_id in nodes["Vehicle"]["children"]],
            ["Car", "Truck"],
        )
        self.assertEqual(
            nodes["Car"]["parents"],
            ["http://ontology.asam.net/ontologies/Domain#Vehicle"],
        )

    def test_focus_resolution_and_neighborhood_limits(self):
        focus = resolve_focus(self.dataset, "vehicle")
        self.assertTrue(focus.endswith("#Vehicle"))
        depth_one = select_neighborhood(self.dataset, focus, depth=1, max_nodes=20)
        self.assertEqual(
            {value.rsplit("#", 1)[-1] for value in depth_one},
            {"Vehicle", "DomainConcepts", "Car", "Truck"},
        )
        self.assertEqual(len(select_neighborhood(self.dataset, focus, depth=3, max_nodes=2)), 2)
        with self.assertRaisesRegex(ValueError, "No ontology class"):
            resolve_focus(self.dataset, "missing")
        with self.assertRaisesRegex(ValueError, "Ambiguous focus"):
            resolve_focus(self.dataset, "Concept")

    def test_html_is_self_contained_and_writeable(self):
        focus = resolve_focus(self.dataset, "Vehicle")
        rendered = render_html(self.dataset, focus, depth=2, max_nodes=20, ontology_name="Test")
        self.assertEqual(
            rendered,
            render_html(self.dataset, focus, depth=2, max_nodes=20, ontology_name="Test"),
        )
        self.assertIn("<!doctype html>", rendered)
        self.assertIn('id="ontology-data"', rendered)
        self.assertIn('id="depth" type="number" min="0"', rendered)
        self.assertIn("A test vehicle.", rendered)
        self.assertNotIn("https://cdn", rendered)
        self.assertNotIn("</script><script>", json_for_html({"value": "</script><script>"}))
        self.assertIn("\\u003c", json_for_html({"value": "<unsafe>"}))

        unsafe_graph = Graph().parse(
            data=TEST_ONTOLOGY.replace(
                "A test vehicle.", "</script><script>alert('unsafe')</script>"
            ),
            format="turtle",
        )
        unsafe_dataset = extract_dataset(unsafe_graph)
        unsafe_html = render_html(
            unsafe_dataset,
            resolve_focus(unsafe_dataset, "Vehicle"),
            depth=2,
            max_nodes=20,
        )
        self.assertNotIn("</script><script>alert", unsafe_html)

        depth_zero_html = render_html(
            self.dataset,
            focus,
            depth=0,
            max_nodes=20,
            ontology_name="Test",
        )
        self.assertIn('"depth":0', depth_zero_html)

        marker = '<script id="ontology-data" type="application/json">'
        payload = rendered.split(marker, 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload)["stats"]["classes"], 5)

        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "nested" / "ontology.html"
            written = write_visualization(self.graph, output, "Vehicle", 2, 20)
            self.assertEqual(written["stats"]["classes"], 5)
            self.assertTrue(output.is_file())

    def test_html_includes_dynamic_pan_and_zoom_controls(self):
        focus = resolve_focus(self.dataset, "Vehicle")
        rendered = render_html(self.dataset, focus, depth=2, max_nodes=20)

        for control_id in (
            "zoom-out",
            "zoom-in",
            "fit-view",
            "focus-selected",
            "zoom-status",
        ):
            self.assertIn('id="{}"'.format(control_id), rendered)
        self.assertIn('aria-live="polite"', rendered)
        self.assertIn("const MIN_ZOOM = 0.35", rendered)
        self.assertIn("const MAX_ZOOM = 8", rendered)
        self.assertIn('graph.addEventListener("wheel"', rendered)
        self.assertIn("{passive: false}", rendered)
        for event_name in (
            "pointerdown",
            "pointermove",
            "pointerup",
            "pointercancel",
            "lostpointercapture",
        ):
            self.assertIn(
                'graph.addEventListener("{}"'.format(event_name),
                rendered,
            )
        self.assertIn("graph.setPointerCapture", rendered)
        self.assertIn("graph.getScreenCTM()?.inverse()", rendered)

    def test_current_openxontology_graph_counts(self):
        dataset = extract_dataset(load_graph(DEFAULT_ONTOLOGY))
        self.assertEqual(dataset["stats"]["classes"], 346)
        self.assertEqual(dataset["stats"]["subClassOf"], 465)
        self.assertEqual(dataset["stats"]["anonymousRestrictions"], 24)
        self.assertEqual(dataset["stats"]["objectProperties"], 96)
        self.assertEqual(dataset["stats"]["datatypeProperties"], 2)
        self.assertEqual(
            dataset["stats"]["layers"],
            {"Core": 71, "Domain": 274, "Other": 1},
        )
        nodes = {node["label"]: node for node in dataset["nodes"]}
        self.assertEqual(len(nodes["ChangeLane"]["parents"]), 4)


if __name__ == "__main__":
    unittest.main()
