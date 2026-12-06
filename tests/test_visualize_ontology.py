import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph

from tools.visualize_ontology import (
    DEFAULT_ONTOLOGY,
    DEFAULT_OPERATIONAL_SEED,
    extract_dataset,
    json_for_html,
    load_graph,
    load_operational_seed,
    render_html,
    resolve_focus,
    select_neighborhood,
    write_visualization,
)


TEST_ONTOLOGY = """
@prefix core: <http://ontology.asam.net/ontologies/Core#> .
@prefix domain: <http://ontology.asam.net/ontologies/Domain#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

core:testProperty a owl:ObjectProperty ;
    rdfs:domain domain:Vehicle ; rdfs:range domain:Vehicle .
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
# A schema resource typed as a known class is not an ABox instance in this extractor.
domain:Car rdf:type domain:Vehicle .
domain:car01 a owl:NamedIndividual, domain:Car ; rdfs:label "Ego car" ;
    core:testProperty domain:truck01 .
domain:truck01 a domain:Truck ; rdfs:label "Lead truck" .
"""

CLASSIFICATION_BUNDLE_EXAMPLE = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "operational_classification_bundle.example.json"
)
CLASSIFICATION_BUNDLE_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "operational-classification-bundle.schema.json"
)
YOUTUBE_DISCOVERY_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "youtube-video-discovery-batch.schema.json"
)
YOUTUBE_JOB_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "youtube-video-extraction-job-request.schema.json"
)
AUTHORIZED_VIDEO_SOURCE_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "authorized-video-source.schema.json"
)
VIDEO_MODEL_REGISTRY_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "video-model-registry.schema.json"
)
VIDEO_ANALYSIS_RESULT_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "video-analysis-result.schema.json"
)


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
        self.assertEqual(self.dataset["stats"]["namedInstances"], 2)
        self.assertEqual(self.dataset["stats"]["instanceRelations"], 1)
        self.assertEqual(self.dataset["stats"]["layers"], {"Core": 1, "Domain": 4, "Application": 0, "Other": 0})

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
        self.assertEqual(
            {property_relation["direction"] for property_relation in nodes["Vehicle"]["properties"]},
            {"domain", "range"},
        )
        self.assertEqual(len(nodes["Car"]["restrictions"]), 1)
        self.assertEqual(nodes["Car"]["restrictions"][0]["propertyLabel"], "testProperty")
        self.assertEqual(nodes["Car"]["restrictions"][0]["kind"], "someValuesFrom")
        self.assertEqual(nodes["Car"]["restrictions"][0]["targetLabel"], "Vehicle")

        instances = {instance["label"]: instance for instance in self.dataset["instances"]}
        self.assertEqual(set(instances), {"Ego car", "Lead truck"})
        self.assertEqual(
            instances["Ego car"]["types"],
            ["http://ontology.asam.net/ontologies/Domain#Car"],
        )
        self.assertEqual(
            self.dataset["instanceEdges"],
            [
                {
                    "source": "http://ontology.asam.net/ontologies/Domain#car01",
                    "target": "http://ontology.asam.net/ontologies/Domain#truck01",
                    "property": "http://ontology.asam.net/ontologies/Core#testProperty",
                    "propertyLabel": "testProperty",
                    "sourceKind": "base",
                }
            ],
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

    def test_curated_operational_seed_is_versioned_and_deduplicated(self):
        seed = load_operational_seed(DEFAULT_OPERATIONAL_SEED)

        self.assertEqual(seed["kind"], "operational-instance-workspace")
        self.assertEqual(seed["schemaVersion"], "3.0.0")
        self.assertEqual(seed["operationalCandidateTransfers"], [])
        self.assertEqual(seed["designSource"]["path"], "OPERATIONAL.md")
        self.assertEqual(seed["designSource"]["kind"], "CatalogDesignSource")
        self.assertTrue(seed["designSource"]["revision"])
        self.assertEqual(
            seed["designSource"]["sha256"],
            hashlib.sha256(
                (DEFAULT_OPERATIONAL_SEED.parents[1] / "OPERATIONAL.md").read_bytes()
            ).hexdigest(),
        )
        self.assertEqual(len(seed["catalogSources"]), 1)
        baseline_source = seed["catalogSources"][0]
        self.assertEqual(
            (baseline_source["id"], baseline_source["revision"], baseline_source["sha256"]),
            (
                seed["designSource"]["id"],
                seed["designSource"]["revision"],
                seed["designSource"]["sha256"],
            ),
        )
        self.assertEqual(baseline_source["locator"], seed["designSource"]["path"])

        factors = seed["factors"]
        situations = seed["situationPatterns"]
        assertions = seed["relationAssertions"]
        role_schemas = seed["relationRoleSchemas"]
        constraints = seed["compatibilityConstraints"]
        rules = seed["relationInferenceRules"]
        scenarios = seed["scenarioPatterns"]
        assessments = seed["assessments"]
        self.assertGreaterEqual(len(factors), 20)
        self.assertEqual(situations, [])
        self.assertGreaterEqual(len(assertions), 20)
        self.assertGreaterEqual(len(role_schemas), 10)
        self.assertEqual(len(constraints), 5)
        self.assertEqual(len(rules), 1)
        self.assertEqual(len(scenarios), 3)
        self.assertGreaterEqual(len(assessments), 2)
        self.assertEqual(seed["inferenceProfile"]["applicationOntologyVersion"], "0.3.0")
        self.assertEqual(seed["classReferenceModel"]["kind"], "DirectOntologyClassReference")
        self.assertTrue(all(factor["classIri"] for factor in factors))

        for items in (factors, assertions, role_schemas, constraints, rules, scenarios, assessments):
            ids = [item["id"] for item in items]
            self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(factor["sourceRef"].startswith("OPERATIONAL.md:") for factor in factors))
        self.assertTrue(all(factor["revision"] == "1" for factor in factors))
        self.assertTrue(
            all(
                factor.get("catalogSourceId") == baseline_source["id"]
                and factor.get("catalogSourceRevision") == baseline_source["revision"]
                for factor in factors
            )
        )
        self.assertTrue(
            all(
                assertion.get("catalogSourceId") == baseline_source["id"]
                and assertion.get("catalogSourceRevision") == baseline_source["revision"]
                for assertion in assertions
            )
        )
        self.assertTrue(
            all(
                factor["details"]["profile"] == "OperationalConceptDetail-v1"
                and factor["details"]["conceptKind"]
                and factor["details"]["temporalNature"]
                and factor["details"]["parameterSlots"]
                for factor in factors
            )
        )
        self.assertTrue(
            {"V04", "V05", "R01", "R02", "R06", "E04", "T01", "X01", "I01", "I02", "I08"}
            <= {factor["code"] for factor in factors}
        )

        factor_revisions = {(factor["id"], factor["revision"]) for factor in factors}
        self.assertTrue(
            all(
                (assertion["subjectFactorId"], assertion["subjectFactorRevision"])
                in factor_revisions
                and (assertion["objectFactorId"], assertion["objectFactorRevision"])
                in factor_revisions
                for assertion in assertions
            )
        )
        inferred_ids = {
            "RIS-V04-CONSTANT-SPEED",
            "RIS-V05-BRAKE-DEMAND",
            "RIS-V03-START",
            "RIS-V04-ACCELERATE",
            "RIS-T11-STOP-AND-GO",
        }
        self.assertTrue(
            all(
                scenario["initialSituationId"] in inferred_ids
                and scenario["initialSituationRevision"] == "1"
                for scenario in scenarios
            )
        )
        self.assertTrue(
            all(
                (factor_ref["factorId"], factor_ref["factorRevision"])
                in factor_revisions
                for scenario in scenarios
                for step in scenario["steps"]
                for factor_ref in step["factorRefs"]
            )
        )
        self.assertNotIn("extensionCases", seed)
        self.assertEqual(seed["retiredArtifacts"]["plantModelExtensionCases"], [])
        self.assertEqual(seed["retiredArtifacts"]["reviewDecisions"], [])

    def test_operational_seed_loader_rejects_wrong_source_and_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            invalid = Path(temp_dir) / "invalid.json"
            invalid.write_text(
                json.dumps(
                    {
                        "kind": "operational-instance-workspace",
                        "schemaVersion": "3.0.0",
                        "designSource": {"path": "news.json"},
                        "factors": [],
                        "situationPatterns": [],
                        "scenarioPatterns": [],
                        "assessments": [],
                        "operationalCandidateTransfers": [],
                        "reviewDecisions": [],
                        "catalogSources": [],
                        "retiredArtifacts": {
                            "plantModelExtensionCases": [],
                            "reviewDecisions": [],
                        },
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "OPERATIONAL.md"):
                load_operational_seed(invalid)

    def test_classification_bundle_example_and_schema_publish_the_import_contract(self):
        bundle = json.loads(CLASSIFICATION_BUNDLE_EXAMPLE.read_text(encoding="utf-8"))
        schema = json.loads(CLASSIFICATION_BUNDLE_SCHEMA.read_text(encoding="utf-8"))

        self.assertEqual(bundle["kind"], "operational-classification-bundle")
        self.assertEqual(bundle["schemaVersion"], "1.0.0")
        self.assertEqual(bundle["catalogSource"]["kind"], "CatalogDesignSource")
        self.assertRegex(bundle["catalogSource"]["sha256"], r"^[a-f0-9]{64}$")
        self.assertGreaterEqual(len(bundle["factors"]), 1)
        self.assertTrue(
            all(
                factor["reviewStatus"] == "Candidate"
                and factor["sourceRef"]
                and factor["details"]["profile"] == "OperationalConceptDetail-v1"
                and factor["details"]["parameterSlots"]
                for factor in bundle["factors"]
            )
        )
        self.assertEqual(bundle.get("relationAssertions", []), [])
        self.assertEqual(
            schema["properties"]["kind"]["const"],
            "operational-classification-bundle",
        )
        self.assertEqual(schema["properties"]["schemaVersion"]["const"], "1.0.0")
        self.assertNotIn("relationAssertions", schema["required"])
        self.assertEqual(schema["properties"]["relationAssertions"]["default"], [])
        self.assertNotIn("reviewStatus", schema["$defs"]["factor"]["required"])
        self.assertIn(
            "Candidate",
            schema["$defs"]["factor"]["properties"]["reviewStatus"]["description"],
        )

    def test_youtube_direct_search_response_schema_publishes_safe_control_contract(self):
        schema = json.loads(YOUTUBE_DISCOVERY_SCHEMA.read_text(encoding="utf-8"))
        job_schema = json.loads(YOUTUBE_JOB_SCHEMA.read_text(encoding="utf-8"))

        self.assertEqual(schema["properties"]["kind"]["const"], "youtube-video-discovery-batch")
        self.assertEqual(schema["properties"]["schemaVersion"]["const"], "1.0.0")
        self.assertEqual(
            set(schema["$defs"]["video"]["properties"]["rightsStatus"]["enum"]),
            {"AuthorizedForAnalysis", "MetadataOnly", "Rejected"},
        )
        required_media = schema["$defs"]["video"]["allOf"][0]["then"]["required"]
        self.assertIn("mediaSha256", required_media)
        self.assertIn("mediaLocator", required_media)
        self.assertEqual(
            job_schema["properties"]["kind"]["const"],
            "youtube-video-extraction-job-request",
        )
        job_video = job_schema["properties"]["videos"]["items"]["properties"]
        self.assertEqual(job_video["rightsStatus"]["const"], "AuthorizedForAnalysis")
        self.assertEqual(job_video["duplicateStatus"]["const"], "Unique")
        self.assertEqual(
            job_schema["properties"]["job"]["properties"]["executionMode"]["const"],
            "DirectSearchControlPlane",
        )

    def test_authorized_media_model_and_analysis_contracts_preserve_video_governance(self):
        source_schema = json.loads(AUTHORIZED_VIDEO_SOURCE_SCHEMA.read_text(encoding="utf-8"))
        model_schema = json.loads(VIDEO_MODEL_REGISTRY_SCHEMA.read_text(encoding="utf-8"))
        result_schema = json.loads(VIDEO_ANALYSIS_RESULT_SCHEMA.read_text(encoding="utf-8"))

        self.assertEqual(source_schema["properties"]["kind"]["const"], "authorized-video-source")
        local_rule = source_schema["properties"]["media"]["allOf"][0]
        self.assertIn("sha256", local_rule["then"]["required"])
        model = model_schema["$defs"]["model"]
        self.assertTrue(model["properties"]["commercialUseAllowed"]["const"])
        self.assertEqual(model["properties"]["licensePolicyStatus"]["const"], "Allowed")
        self.assertIn("weightLicense", model["required"])
        instance = result_schema["$defs"]["instance"]
        self.assertEqual(
            set(instance["properties"]["classSource"]["enum"]),
            {"OpenXOntology", "ApplicationOntology"},
        )
        self.assertIn(
            "NeedsApplicationClassExtension",
            instance["properties"]["mappingStatus"]["enum"],
        )
        dedup = result_schema["$defs"]["deduplication"]
        self.assertIn("DuplicateSuppressed", dedup["properties"]["disposition"]["enum"])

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
        self.assertIn("Test 기반 플랜트 모델 워크벤치", rendered)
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

        unsafe_title_html = render_html(
            self.dataset,
            focus,
            depth=2,
            max_nodes=20,
            ontology_name='</title><script>alert("title")</script>',
        )
        self.assertNotIn('</title><script>alert("title")</script>', unsafe_title_html)

        marker_graph = Graph().parse(
            data=TEST_ONTOLOGY.replace("A test vehicle.", "@@CONFIG@@"),
            format="turtle",
        )
        marker_dataset = extract_dataset(marker_graph)
        marker_html = render_html(
            marker_dataset,
            resolve_focus(marker_dataset, "Vehicle"),
            depth=2,
            max_nodes=20,
        )
        marker_payload = marker_html.split(
            '<script id="ontology-data" type="application/json">', 1
        )[1].split("</script>", 1)[0]
        self.assertEqual(
            next(
                node["comment"]
                for node in json.loads(marker_payload)["nodes"]
                if node["label"] == "Vehicle"
            ),
            "@@CONFIG@@",
        )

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
        embedded = json.loads(payload)
        self.assertEqual(embedded["stats"]["classes"], 5)
        self.assertEqual(embedded["stats"]["namedInstances"], 2)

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
            "auto-layout",
            "fit-view",
            "focus-selected",
            "zoom-status",
            "class-graph-back",
            "class-related-only",
        ):
            self.assertIn('id="{}"'.format(control_id), rendered)
        self.assertIn('aria-live="polite"', rendered)
        self.assertIn("const MIN_ZOOM = 0.35", rendered)
        self.assertIn("const MAX_ZOOM = 8", rendered)
        self.assertIn('svg.addEventListener("wheel"', rendered)
        self.assertIn("{passive: false}", rendered)
        for event_name in (
            "pointerdown",
            "pointermove",
            "pointerup",
            "pointercancel",
            "lostpointercapture",
        ):
            self.assertIn(
                'svg.addEventListener("{}"'.format(event_name),
                rendered,
            )
        self.assertIn("svg.setPointerCapture", rendered)
        self.assertIn("svg.getScreenCTM()?.inverse()", rendered)
        self.assertIn('id="auto-layout" type="button" aria-label="클래스 그래프 자동 배치">Auto Layout</button>', rendered)
        self.assertIn("노드 드래그: 개별 위치 조정", rendered)
        self.assertIn("Auto Layout: 겹침·간선 교차 최소화", rendered)
        self.assertIn("function graphSegmentsIntersect(", rendered)
        self.assertIn("function layeredGraphLayout(", rendered)
        self.assertIn("function attachGraphNodeDrag(", rendered)
        self.assertIn('group.setPointerCapture(event.pointerId)', rendered)
        self.assertIn('group.releasePointerCapture(event.pointerId)', rendered)
        self.assertIn('.graph-node.is-dragging, .instance-node.is-dragging', rendered)
        self.assertIn("svg: graph, group, nodeId: id", rendered)
        self.assertIn("updateGeometry: updateClassGeometry", rendered)
        self.assertIn("clippedGraphEndpoints(source, target, 78, 26)", rendered)
        self.assertIn('layerText.textContent = `«${node.layer}»`', rendered)
        self.assertIn('class: "stereotype", x: "78"', rendered)
        self.assertIn("마우스로 드래그해 이동할 수 있으며", rendered)

    def test_html_includes_three_panel_class_hierarchy_and_details(self):
        focus = resolve_focus(self.dataset, "Vehicle")
        rendered = render_html(self.dataset, focus, depth=2, max_nodes=20)

        for control_id in (
            "class-tree-expand-all",
            "class-tree-collapse-all",
            "result-list",
            "detail-stereotype",
            "class-detail-summary",
            "class-property-list",
            "class-property-count",
            "class-instance-list",
            "class-instance-count",
        ):
            self.assertIn('id="{}"'.format(control_id), rendered)
        self.assertIn("grid-template-columns: minmax(240px, 300px) minmax(0, 1fr) minmax(300px, 380px)", rendered)
        self.assertIn(".ontology-layout .graph-section { grid-column: 2;", rendered)
        self.assertIn(".details { grid-column: 3;", rendered)
        self.assertIn('role="tree" aria-label="OpenXOntology 클래스 계층"', rendered)
        self.assertIn("const classTreePrimaryParent = new Map()", rendered)
        self.assertIn("function classLinkedInstances(classIri)", rendered)
        self.assertIn('"rdf:type + subClassOf*"', rendered)
        self.assertIn('relation: "classReference"', rendered)
        self.assertIn('relation: "approvedAs"', rendered)
        self.assertIn('relation: "proposedType"', rendered)
        self.assertIn("function classPropertyEntries(node)", rendered)
        self.assertIn("source.properties.forEach(property =>", rendered)
        self.assertIn("source.restrictions.forEach(restriction =>", rendered)

    def test_html_includes_instance_and_plant_model_workbench(self):
        focus = resolve_focus(self.dataset, "Vehicle")
        rendered = render_html(self.dataset, focus, depth=2, max_nodes=20)

        for control_id in (
            "tab-ontology",
            "tab-instances",
            "tab-operational",
            "tab-recommendations",
            "tab-youtube",
            "tab-composer",
            "operational-workspace-panel",
            "operational-level-filter",
            "operational-source-summary",
            "operational-factor-list",
            "situation-pattern-list",
            "scenario-pattern-list",
            "combination-assessment-list",
            "operational-export",
            "operational-import",
            "classification-bundle-import",
            "classification-bundle-template",
            "operational-workspace-status",
            "operational-review-filter",
            "operational-workflow-steps",
            "operational-review-feedback",
            "operational-next-action",
            "scenario-pattern-form",
            "combination-assessment-form",
            "instance-graph",
            "instance-property-panel",
            "instance-zoom-out",
            "instance-zoom-in",
            "instance-auto-layout",
            "instance-graph-back",
            "instance-related-only",
            "operational-detail-dialog",
            "operational-detail-close",
            "asset-id",
            "evidence-jurisdiction",
            "evidence-language",
            "evidence-lookback-days",
            "plant-target-year",
            "plant-target-make",
            "plant-target-model",
            "element-id",
            "element-semantic-class",
            "element-p-level",
            "relation-source",
            "relation-target",
            "export-draft",
            "import-file",
            "agent-discovery-panel",
            "agent-discovery-start",
            "agent-discovery-configure",
            "agent-discovery-status",
            "agent-discovery-scope",
            "agent-discovery-plan",
            "recommendation-list",
            "approved-mapping-body",
            "review-decision-count",
            "approved-import-file",
            "approved-export",
            "youtube-panel",
            "youtube-discovery-search",
            "youtube-extraction-start",
            "youtube-extraction-stop",
            "youtube-job-export",
            "youtube-ready-count",
            "youtube-job-state",
            "youtube-video-list",
        ):
            self.assertIn('id="{}"'.format(control_id), rendered)
        self.assertIn('id="instance-auto-layout" type="button" aria-label="인스턴스 그래프 자동 배치">Auto Layout</button>', rendered)
        self.assertIn("svg: instanceGraph, group, nodeId: node.id", rendered)
        self.assertIn("updateGeometry: updateInstanceGeometry", rendered)
        self.assertIn('label.setAttribute("x"', rendered)
        self.assertIn('label.setAttribute("y"', rendered)
        self.assertIn("function youtubeDiscoveryBatchErrors(raw)", rendered)
        self.assertIn("function youtubeVideoReady(video)", rendered)
        self.assertIn("function youtubeVideoDisplayState(video)", rendered)
        self.assertIn('return "AutoAnalysisEligible"', rendered)
        self.assertIn('return "MetadataOnly"', rendered)
        self.assertIn("허가 영상 등록", rendered)
        self.assertIn("OpenXOntology class 우선", rendered)
        self.assertIn("setupYoutubeWorkspace();", rendered)
        self.assertIn("renderYoutubeWorkspace();", rendered)
        self.assertIn('const YOUTUBE_EXECUTION_MODE = "DirectSearchControlPlane"', rendered)
        self.assertIn('fetch("/api/youtube/search"', rendered)
        self.assertNotIn('id="youtube-discovery-import"', rendered)
        self.assertIn('role="tablist"', rendered)
        self.assertIn('role="tabpanel"', rendered)
        self.assertIn(
            'id="operational-workspace-panel" class="tab-panel" role="tabpanel" aria-labelledby="tab-operational"',
            rendered,
        )
        self.assertIn('id="operational-workspace-status" class="muted" aria-live="polite"', rendered)
        self.assertIn(
            'document.getElementById("classification-bundle-import").addEventListener("change"',
            rendered,
        )
        self.assertIn(
            'document.getElementById("classification-bundle-template").addEventListener("click"',
            rendered,
        )
        for alert_id in (
            "scenario-pattern-error",
            "combination-assessment-error",
        ):
            self.assertIn('id="{}" class="error-text" role="alert"'.format(alert_id), rendered)
        self.assertIn('id="instance-graph" role="group"', rendered)
        for removed_control_id in (
            "evidence-vehicle-year",
            "evidence-vehicle-make",
            "evidence-vehicle-model",
            "plant-extension-case-title",
            "plant-extension-case-list",
            "extension-case-form",
            "extension-assessment",
            "extension-target-asset",
            "extension-target-revision",
            "extension-target-profile-ref",
            "extension-target-profile-summary",
            "extension-coverage",
            "extension-review-status",
            "extension-current-p-level",
            "extension-target-p-level",
            "extension-model-elements",
            "extension-phenomena",
            "extension-requirement",
            "extension-inputs",
            "extension-outputs",
            "extension-states",
            "extension-parameters",
            "extension-transitions",
            "extension-gap",
            "extension-change-request",
            "extension-acceptance",
            "extension-validation",
            "extension-case-error",
        ):
            self.assertNotIn('id="{}"'.format(removed_control_id), rendered)
        self.assertNotIn(
            'document.getElementById("extension-case-form")', rendered
        )
        self.assertNotIn("function renderPlantExtensionCases(", rendered)
        self.assertNotIn("operationalWorkspace.extensionCases", rendered)
        self.assertIn(
            ".instance-layout { display: grid; grid-template-columns: minmax(0, 1fr);",
            rendered,
        )
        self.assertIn(
            ".instance-layout.property-open { grid-template-columns: minmax(0, 1fr) minmax(300px, 360px);",
            rendered,
        )
        self.assertIn('instanceLayout.classList.add("property-open")', rendered)
        self.assertIn('instanceLayout.classList.remove("property-open")', rendered)
        self.assertIn(".instance-details { grid-column: 2;", rendered)
        self.assertIn(
            ".instance-layout .graph-section, .instance-details { grid-column: 1;",
            rendered,
        )
        self.assertIn("원본 TTL, 실제 모델 파일, 파라미터 및 release는 자동 변경하지 않습니다.", rendered)
        self.assertIn("원본 온톨로지에는 명명된 인스턴스가 없습니다", rendered)
        self.assertIn("localStorage.setItem", rendered)
        self.assertIn("JSON.stringify(payload, null, 2)", rendered)
        self.assertIn("function validateDraft(candidateDraft = draft)", rendered)
        plant_import_start = rendered.index(
            'document.getElementById("import-file").addEventListener("change"'
        )
        plant_import_end = rendered.index(
            "function compactPublicText", plant_import_start
        )
        plant_import = rendered[plant_import_start:plant_import_end]
        self.assertLess(
            plant_import.index("const candidateDraft"),
            plant_import.index("validateDraft(candidateDraft)"),
        )
        self.assertLess(
            plant_import.index("validateDraft(candidateDraft)"),
            plant_import.index("draft = candidateDraft"),
        )
        operational_import_start = rendered.index(
            'document.getElementById("operational-import").addEventListener("change"'
        )
        operational_import_end = rendered.index(
            'document.getElementById("operational-reset")', operational_import_start
        )
        operational_import = rendered[
            operational_import_start:operational_import_end
        ]
        self.assertLess(
            operational_import.index("operationalImportEnvelopeErrors(raw)"),
            operational_import.index("normalizeOperationalWorkspace(raw)"),
        )
        self.assertLess(
            operational_import.index("validateOperationalWorkspace(imported, draft, byId)"),
            operational_import.index("commitOperationalWorkspace(imported, draft, byId)"),
        )
        self.assertIn(r"if (/\s/.test(element.id))", rendered)
        self.assertIn("function clippedGraphEndpoints(source, target, halfWidth, halfHeight)", rendered)
        self.assertIn("function relatedGraphSlice(nodes, edges, focusId)", rendered)
        self.assertIn('group.addEventListener("dblclick"', rendered)
        self.assertIn("function inferredSituationNaturalLanguage(pattern)", rendered)
        self.assertIn('detailButton.textContent = "자세히 보기"', rendered)
        self.assertIn('reviewDecisionButton(item, targetKind, "Discarded")', rendered)
        operational_card = rendered[
            rendered.index("    function operationalCard(") : rendered.index(
                "    function koreanList(", rendered.index("    function operationalCard(")
            )
        ]
        self.assertIn("operationalReviewLabel(status)", operational_card)
        self.assertIn("operational-review-badge", operational_card)
        self.assertIn("function operationalWorkflowSummary(", rendered)
        self.assertIn("function operationalNextWorkflowAction(", rendered)
        self.assertIn("function operationalApprovalBlockReason(", rendered)
        self.assertIn("function announceOperationalReviewDecision(", rendered)
        self.assertIn("function resetOperationalReviewFeedback(", rendered)
        self.assertIn('button.disabled = true', rendered)
        self.assertIn("입력 승인 ${readiness.approvedDependencies}/${readiness.totalDependencies}", rendered)
        self.assertIn('if (reviewStatus === "Approved") announceOperationalReviewDecision("Assessment", assessment, "Approved", committed.workspace);', rendered)

        instance_graph_builder = rendered[
            rendered.index("    function buildInstanceGraph(") : rendered.index(
                "    function updateInstanceDetails(",
                rendered.index("    function buildInstanceGraph("),
            )
        ]
        self.assertNotIn("분류 개념 · ${factor.reviewStatus}", instance_graph_builder)
        self.assertNotIn("관계 추론 상황 · ${pattern.reviewStatus}", instance_graph_builder)
        self.assertNotIn("시간 시나리오 · ${scenario.reviewStatus}", instance_graph_builder)
        self.assertNotIn("CombinationAssessment · ${assessment.reviewStatus}", instance_graph_builder)
        self.assertNotIn("PlantModelExtensionCase", instance_graph_builder)
        instance_graph_renderer = rendered[
            rendered.index("    function drawInstanceGraph(") : rendered.index(
                "    function enterInstanceGraphFocus(",
                rendered.index("    function drawInstanceGraph("),
            )
        ]
        self.assertIn("operationalNodeStereotype(node)", instance_graph_renderer)
        self.assertIn("const fill = instanceNodeFill(node);", instance_graph_renderer)
        self.assertIn("function discardPublicCandidate(candidateSnapshot)", rendered)
        self.assertIn('discard.textContent = "후보 폐기"', rendered)
        self.assertIn('value="approved">사람 승인 인스턴스', rendered)
        self.assertIn("https://api.gdeltproject.org/api/v2/doc/doc", rendered)
        self.assertIn('id: "gdelt-doc-news"', rendered)
        self.assertIn('adapterStatus: "Planned"', rendered)
        self.assertIn("https://api.nhtsa.gov/complaints/complaintsByVehicle", rendered)
        self.assertIn("https://api.nhtsa.gov/recalls/recallsByVehicle", rendered)
        self.assertIn("new AbortController()", rendered)
        self.assertIn('schemaVersion: "0.5.0"', rendered)
        self.assertIn("const PUBLIC_SOURCE_REGISTRY", rendered)
        self.assertIn("const ALLOWED_USAGE_RIGHTS", rendered)
        self.assertIn("function sourceRightsGatePassed", rendered)
        self.assertIn("const INSTANCE_LIBRARY_STORAGE_KEY", rendered)
        self.assertIn("function blankEvidenceDiscoveryScope", rendered)
        self.assertIn("function normalizeEvidenceDiscoveryScope", rendered)
        self.assertIn("function evidenceScopeSignature", rendered)
        self.assertIn("function eligibleDiscoveryAdapters", rendered)
        self.assertIn("function buildAutonomousDiscoveryPlan", rendered)
        self.assertIn("function dedupeDiscoveryRecords", rendered)
        self.assertIn("function inferCandidateFrame", rendered)
        self.assertIn("function semanticFingerprint", rendered)
        self.assertIn("function stableFingerprintToken", rendered)
        self.assertIn("function mergeDiscoveredInstances", rendered)
        self.assertIn("tasksByRegistryId.get(record.registrySourceId)", rendered)
        self.assertIn("function isValidDiscoveryRun", rendered)
        self.assertIn("discoveryRuns: instanceLibrary.discoveryRuns", rendered)
        self.assertIn("incomingRuns.some(run => !isValidDiscoveryRun(run))", rendered)
        self.assertIn("function refreshPendingCandidates", rendered)
        self.assertIn("function invalidateAutonomousDiscovery", rendered)
        self.assertIn("function startAutonomousDiscovery", rendered)
        self.assertIn("maybeStartAutonomousDiscovery();", rendered)
        self.assertIn('const DISCOVERY_MODE = "ExternalDailyAgent";', rendered)
        self.assertIn('id="agent-proposal-import"', rendered)
        self.assertIn("function normalizeDiscoveryProposalBatch", rendered)
        self.assertIn("function mergeDiscoveryProposalBatch", rendered)
        self.assertIn('const DAILY_AGENT_POLICY = Object.freeze({', rendered)
        self.assertIn('version: "OntologyInstanceDiscovery-v4"', rendered)
        self.assertIn('label: "evidenceForSituation"', rendered)
        self.assertIn("function normalizeOperationalWorkspace", rendered)
        self.assertIn("function migrateOperationalWorkspaceV2", rendered)
        self.assertIn("function validateOperationalWorkspace", rendered)
        self.assertIn("function normalizeClassificationBundle", rendered)
        self.assertIn("function classificationBundleErrors", rendered)
        self.assertIn("function mergeClassificationBundle", rendered)
        self.assertIn("function operationalNodeStereotype", rendered)
        self.assertIn("function instanceNodeFill", rendered)
        self.assertIn("function instanceNodeClassSummary", rendered)
        self.assertIn("function operationalFactorFingerprint", rendered)
        self.assertIn("function situationPatternFingerprint", rendered)
        self.assertIn("function scenarioPatternFingerprint", rendered)
        self.assertIn("function assessOperationalCombination", rendered)
        self.assertIn("openxontology-operational-workspace-v1", rendered)
        self.assertIn('const OPERATIONAL_SCHEMA_VERSION = "3.0.0";', rendered)
        self.assertIn("function migrateOperationalWorkspaceV21", rendered)
        self.assertIn("function migrateOperationalWorkspaceV22", rendered)
        self.assertIn("operationalCandidateTransfers", rendered)
        self.assertIn('const CLASSIFICATION_BUNDLE_SCHEMA_VERSION = "1.0.0";', rendered)
        self.assertIn('"kind":"operational-classification-bundle"', rendered)
        self.assertIn("catalogSources", rendered)
        self.assertIn("retiredArtifacts", rendered)
        self.assertGreaterEqual(
            rendered.count("if (requestSequence !== discoverySequence) return false;"),
            2,
        )
        self.assertIn('kind: "DeterministicOntologyAwarePlanner"', rendered)
        self.assertIn("discoveryRunId", rendered)
        self.assertIn("이 브라우저는 네트워크를 조회하지 않고", rendered)
        self.assertIn("외부 worker가 생성한 온톨로지 정합성 검토 완료 batch", rendered)
        self.assertIn('`gdelt:article:${sourceId}`', rendered)
        self.assertIn("sourceKeys.has(source.sourceKey) || sourceUris.has(canonicalUri)", rendered)
        self.assertIn("instance.id === candidateSnapshot.id && instance.semanticFingerprint === candidateSnapshot.semanticFingerprint", rendered)
        self.assertIn("publicCandidates = [];", rendered)
        self.assertIn("if (!response.ok)", rendered)
        self.assertIn("제어 요구와 관찰 반응의 불일치", rendered)
        self.assertIn("rdf:type과 결정 이력을 그래프에 추가했습니다", rendered)
        self.assertIn("mappingReason: suggestion.reason", rendered)
        self.assertIn("function redactPublicExcerpt(value)", rendered)
        self.assertIn("isValidApprovedMapping(mapping)", rendered)
        self.assertIn("function normalizeReviewDecision(raw)", rendered)
        self.assertIn("function validateDecisionChain(decisions, mappings)", rendered)
        self.assertIn("approvalDecisionId", rendered)
        self.assertIn("decisions: reviewDecisions", rendered)
        self.assertIn('label: "supportsCandidate"', rendered)
        self.assertIn('label: "supportsApproved"', rendered)
        self.assertIn('label: "proposedType"', rendered)
        self.assertIn('label: "rdf:type"', rendered)
        self.assertIn('label: "selectsClass"', rendered)
        self.assertIn('label: `usesClass:${role.role}`', rendered)
        self.assertIn('label: "semanticClass"', rendered)
        self.assertIn('kind: "OperationalClassReference"', rendered)
        self.assertNotIn('rdfTypeIris: ["urn:openxontology:application#OperationalClassificationConcept"]', rendered)
        self.assertIn('rdfTypeIris: ["urn:openxontology:application#InferredOperationalSituation"]', rendered)
        self.assertIn('rdfTypeIris: ["urn:openxontology:application#TemporalScenario"]', rendered)
        self.assertIn("SituationCandidate", rendered)
        self.assertIn("DefectMechanismCandidate", rendered)
        self.assertIn("plantTargetProfile", rendered)
        self.assertIn("situationBindings", rendered)
        self.assertIn("draft.situationBindings.forEach", rendered)
        self.assertIn("label: binding.relationType", rendered)
        self.assertIn("Number.isFinite(Date.parse(mapping.retrievedAt))", rendered)
        self.assertNotIn("raw?.vin", rendered)
        self.assertNotIn("discoveryProfile:", rendered)
        self.assertNotIn("slice(0, maxCandidates)", rendered)
        self.assertNotIn('id="asset-vehicle-year"', rendered)
        self.assertNotIn('id="asset-vehicle-make"', rendered)
        self.assertNotIn('id="asset-vehicle-model"', rendered)
        self.assertNotIn("공개 자료 추천에서 검색하고 승인하세요", rendered)
        for removed_id in (
            "public-search-form",
            "public-source",
            "public-year",
            "public-make",
            "public-model",
            "public-keywords",
            "public-limit",
            "public-search-submit",
        ):
            self.assertNotIn('id="{}"'.format(removed_id), rendered)

        plant_target_handlers = rendered[
            rendered.index("const plantTargetFields =") : rendered.index(
                "const evidenceScopeFields ="
            )
        ]
        evidence_scope_handlers = rendered[
            rendered.index("const evidenceScopeFields =") : rendered.index(
                'document.getElementById("asset-form")'
            )
        ]
        self.assertNotIn("invalidateAutonomousDiscovery", plant_target_handlers)
        self.assertNotIn("maybeStartAutonomousDiscovery", plant_target_handlers)
        self.assertIn("invalidateAutonomousDiscovery", evidence_scope_handlers)

    def test_current_openxontology_graph_counts(self):
        dataset = extract_dataset(load_graph(DEFAULT_ONTOLOGY))
        self.assertEqual(dataset["stats"]["classes"], 346)
        self.assertEqual(dataset["stats"]["subClassOf"], 465)
        self.assertEqual(dataset["stats"]["anonymousRestrictions"], 24)
        self.assertEqual(dataset["stats"]["objectProperties"], 96)
        self.assertEqual(dataset["stats"]["datatypeProperties"], 2)
        self.assertEqual(dataset["stats"]["namedInstances"], 0)
        self.assertEqual(dataset["stats"]["instanceRelations"], 0)
        self.assertEqual(
            dataset["stats"]["layers"],
            {"Core": 71, "Domain": 274, "Application": 0, "Other": 1},
        )
        nodes = {node["label"]: node for node in dataset["nodes"]}
        self.assertEqual(len(nodes["ChangeLane"]["parents"]), 4)


if __name__ == "__main__":
    unittest.main()
