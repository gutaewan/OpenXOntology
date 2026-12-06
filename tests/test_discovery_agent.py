import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from unittest import mock

from rdflib import BNode, Graph, Namespace
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS

from tools import discovery_agent


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "discovery-agent.json"
FIXTURE = ROOT / "tests" / "fixtures" / "gdelt_discovery_sample.json"
SCHEMA = ROOT / "schemas" / "discovery-proposal-batch.schema.json"


class DiscoveryAgentTests(unittest.TestCase):
    def run_fixture(self, temporary: Path, when: datetime, force: bool = False, fixture: Path = FIXTURE, known_library: Optional[Path] = None):
        with mock.patch.object(discovery_agent, "fetch_json", side_effect=AssertionError("offline test attempted network access")):
            return discovery_agent.run_agent(
                config_path=CONFIG,
                state_path=temporary / "state.json",
                output_dir=temporary / "inbox",
                input_json_path=fixture,
                known_library_path=known_library,
                now=when,
                force=force,
            )

    def test_config_is_daily_seoul_and_only_gdelt_is_live(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        discovery_agent.validate_config(config)
        self.assertEqual(config["schedule"]["timezone"], "Asia/Seoul")
        self.assertEqual(config["schedule"]["localTime"], "08:00")
        live = [source for source in config["sources"] if source["enabled"]]
        self.assertEqual([source["id"] for source in live], ["gdelt-doc-news"])
        self.assertEqual(live[0]["adapterStatus"], "Live")
        self.assertEqual(live[0]["contentMode"], "MetadataOnly")
        planned = {source["id"]: source for source in config["sources"] if not source["enabled"]}
        self.assertEqual(set(planned), {"nhtsa-open-data", "eu-safety-gate", "taas", "eu-care"})
        self.assertTrue(all(source["adapterStatus"] == "Planned" for source in planned.values()))
        self.assertTrue(all(not any(source["usageRights"].values()) for source in planned.values()))

        unsafe = json.loads(json.dumps(config))
        unsafe["sources"][0]["endpoint"] = "https://example.com/api"
        with self.assertRaises(discovery_agent.DiscoveryAgentError):
            discovery_agent.validate_config(unsafe)

    def test_stable_fingerprint_matches_workbench_utf16_contract(self):
        self.assertEqual(discovery_agent.stable_fingerprint_token("abc"), "1a47e90b89e6a893a996d197e28b083f")
        self.assertEqual(discovery_agent.stable_fingerprint_token("A😀한"), "d29bdc5f428f225f7b0cc9ff5885a223")

    def test_disjoint_inherited_class_is_inconsistent(self):
        namespace = Namespace("urn:test:")
        graph = Graph()
        graph.add((namespace.Candidate, RDF.type, OWL.Class))
        graph.add((namespace.Parent, RDF.type, OWL.Class))
        graph.add((namespace.Candidate, RDFS.subClassOf, namespace.Parent))
        graph.add((namespace.Candidate, OWL.disjointWith, namespace.Parent))
        frame = {
            "proposedTypeIri": str(namespace.Candidate),
            "lexicalConfidence": "ExplicitActivity",
        }
        assessment = discovery_agent.ontology_assessment(
            graph,
            Graph(),
            frame,
            "2026-12-05T23:00:00Z",
            "a" * 64,
            "b" * 64,
        )
        self.assertEqual(assessment["decision"], "Inconsistent")
        self.assertTrue(any(item["status"] == "Fail" for item in assessment["disjointnessChecks"]))

    def test_all_disjoint_group_only_fails_for_two_members_in_the_class_closure(self):
        namespace = Namespace("urn:test:")
        graph = Graph()
        for class_ref in (namespace.Candidate, namespace.ParentA, namespace.ParentB):
            graph.add((class_ref, RDF.type, OWL.Class))
        graph.add((namespace.Candidate, RDFS.subClassOf, namespace.ParentA))
        group = BNode()
        members = BNode()
        graph.add((group, RDF.type, OWL.AllDisjointClasses))
        graph.add((group, OWL.members, members))
        Collection(graph, members, [namespace.ParentA, namespace.ParentB])
        frame = {"proposedTypeIri": str(namespace.Candidate), "lexicalConfidence": "ExplicitActivity"}

        valid = discovery_agent.ontology_assessment(graph, Graph(), frame, "2026-12-05T23:00:00Z", "a" * 64, "b" * 64)
        self.assertEqual(valid["decision"], "Eligible")
        self.assertFalse(any(item["status"] == "Fail" for item in valid["disjointnessChecks"]))

        graph.add((namespace.Candidate, RDFS.subClassOf, namespace.ParentB))
        invalid = discovery_agent.ontology_assessment(graph, Graph(), frame, "2026-12-05T23:00:00Z", "a" * 64, "b" * 64)
        self.assertEqual(invalid["decision"], "Inconsistent")
        self.assertTrue(any(item["status"] == "Fail" for item in invalid["disjointnessChecks"]))

    def test_fixture_emits_review_batch_and_never_invents_relations(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            output_path, batch = self.run_fixture(
                temporary,
                datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc),
            )

            self.assertTrue(output_path.is_file())
            self.assertEqual(batch["kind"], "ontology-discovery-proposal-batch")
            self.assertEqual(batch["schemaVersion"], "1.0.0")
            self.assertEqual(batch["plannerKind"], "IndependentDailyDiscoveryAgent")
            self.assertEqual(batch["generationPolicy"], "OntologyInstanceDiscovery-v4")
            self.assertEqual(batch["discoveryRun"]["localDate"], "2026-12-06")
            self.assertEqual(batch["discoveryRun"]["scheduledLocalTime"], "08:00")
            self.assertEqual(batch["discoveryRun"]["timezone"], "Asia/Seoul")
            self.assertEqual(batch["discoveryRun"]["status"], "Complete")

            counts = batch["discoveryRun"]["counts"]
            self.assertEqual(counts["rawRecords"], 6)
            self.assertEqual(counts["duplicateSources"], 1)
            self.assertEqual(counts["normalizationExcludedRecords"], 1)
            self.assertEqual(counts["policyExcludedRecords"], 1)
            self.assertEqual(counts["duplicateInstances"], 1)
            self.assertEqual(counts["newSources"], 3)
            self.assertEqual(len(batch["sourceRecords"]), 3)
            self.assertEqual(len(batch["proposals"]), 2)

            by_situation = {item["candidate"]["situationKind"]: item for item in batch["proposals"]}
            acceleration = by_situation["UnintendedAcceleration"]
            braking = by_situation["BrakeAppliedWithoutExpectedDeceleration"]
            self.assertEqual(acceleration["novelty"], "Similar")
            self.assertEqual(acceleration["ontologyAssessment"]["decision"], "Eligible")
            self.assertEqual(len(acceleration["candidate"]["supportingSources"]), 2)
            self.assertEqual(braking["novelty"], "New")
            self.assertEqual(braking["ontologyAssessment"]["decision"], "NeedsMapping")

            for proposal in batch["proposals"]:
                assessment = proposal["ontologyAssessment"]
                self.assertTrue(assessment["classExists"])
                self.assertTrue(assessment["classHierarchy"])
                self.assertTrue(all(isinstance(item["distance"], int) for item in assessment["classHierarchy"]))
                self.assertTrue(assessment["restrictionChecks"])
                self.assertTrue(all(item["status"] == "Unknown" for item in assessment["restrictionChecks"]))
                self.assertEqual(assessment["relationChecks"][0]["status"], "Unknown")
                self.assertEqual(proposal["operationalTransfer"]["proposedRelationAssertions"], [])
                self.assertEqual(proposal["operationalTransfer"]["status"], "NeedsRelationCompletion")
                candidate = proposal["candidate"]
                token = discovery_agent.stable_fingerprint_token(candidate["semanticFingerprint"])
                self.assertEqual(candidate["id"], "urn:openxontology:situation-candidate:" + token)
                self.assertEqual(candidate["instanceKey"], "openxontology:situation:" + token)

            for source in batch["sourceRecords"]:
                self.assertEqual(source["sourceLabel"], source["excerpt"])
                self.assertTrue(source["sourceUri"].startswith("https://"))
                self.assertNotIn("utm_", source["sourceUri"])
                self.assertNotIn("socialimage", source)
                self.assertNotIn("url_mobile", source)
                self.assertEqual(source["registrySourceId"], "gdelt-doc-news")
                self.assertEqual(source["discoveryPlannerKind"], "IndependentDailyDiscoveryAgent")
                self.assertEqual(source["discoveryPolicy"], "OntologyInstanceDiscovery-v4")

            snapshot = batch["ontologySnapshot"]
            self.assertEqual(snapshot["baseOntologySha256"], discovery_agent.sha256_file(ROOT / "ontology" / "OpenXOntology.ttl"))
            self.assertEqual(snapshot["applicationOntologySha256"], discovery_agent.sha256_file(ROOT / "ontology" / "OpenXApplicationOntology.ttl"))
            schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
            self.assertEqual(schema["properties"]["kind"]["const"], batch["kind"])
            self.assertEqual(schema["properties"]["schemaVersion"]["const"], batch["schemaVersion"])
            self.assertIn("ontologyAssessment", schema["$defs"])
            self.assertIn("operationalTransfer", schema["$defs"])

            state = json.loads((temporary / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["lastCompletedLocalDate"], "2026-12-06")
            self.assertEqual(state["schemaVersion"], "1.1.0")
            self.assertTrue(state["lastAttemptKey"])
            self.assertEqual(state["lastAttemptKey"], state["lastCompletedKey"])
            self.assertEqual(len(state["sourceUris"]), 4)
            self.assertEqual(len(state["sourceFingerprints"]), 4)
            self.assertEqual(state["knownSemanticFingerprints"], [])
            self.assertFalse(list(temporary.glob(".state.json-*.tmp")))

    def test_daily_guard_and_exact_existing_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            now = datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc)
            self.run_fixture(temporary, now)
            _, guarded = self.run_fixture(temporary, datetime(2026, 12, 6, 1, 0, tzinfo=timezone.utc))
            self.assertEqual(guarded["discoveryRun"]["status"], "NoChange")
            self.assertEqual(guarded["discoveryRun"]["dailyGuard"], "SkippedAlreadyAttempted")
            self.assertEqual(guarded["discoveryRun"]["counts"]["rawRecords"], 0)
            self.assertEqual(guarded["proposals"], [])

            extra_fixture = temporary / "next-day.json"
            extra_fixture.write_text(json.dumps({
                "articles": [{
                    "url": "https://fresh.example.org/story/600",
                    "title": "Sedan unintended acceleration during a road test",
                    "seendate": "20261206T230000Z",
                    "domain": "fresh.example.org",
                    "language": "English",
                    "sourcecountry": "United States",
                }]
            }), encoding="utf-8")
            _, repeated_batch = self.run_fixture(
                temporary,
                datetime(2026, 12, 6, 23, 0, tzinfo=timezone.utc),
                fixture=extra_fixture,
            )
            self.assertEqual(len(repeated_batch["proposals"]), 1)
            repeated = repeated_batch["proposals"][0]
            self.assertNotEqual(repeated["novelty"], "ExactExistingEvidence")
            self.assertTrue(repeated["reviewable"])

            known_library = temporary / "known-library.json"
            known_library.write_text(json.dumps({
                "sourceRecords": [],
                "instances": [{
                    "id": repeated["candidate"]["id"],
                    "semanticFingerprint": repeated["candidate"]["semanticFingerprint"],
                    "proposedTypeIri": repeated["candidate"]["proposedTypeIri"],
                    "situationKind": repeated["candidate"]["situationKind"],
                    "componentFamily": repeated["candidate"]["componentFamily"],
                }],
            }), encoding="utf-8")
            exact_directory = temporary / "known"
            exact_directory.mkdir()
            _, exact_batch = self.run_fixture(
                exact_directory,
                datetime(2026, 12, 6, 23, 0, tzinfo=timezone.utc),
                fixture=extra_fixture,
                known_library=known_library,
            )
            self.assertEqual(len(exact_batch["proposals"]), 1)
            exact = exact_batch["proposals"][0]
            self.assertEqual(exact["novelty"], "ExactExistingEvidence")
            self.assertEqual(exact["proposalStatus"], "SuppressedExactExisting")
            self.assertFalse(exact["reviewable"])

    def test_live_collection_failure_writes_failed_manifest_and_attempt_state(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            with mock.patch.object(discovery_agent, "fetch_json", side_effect=discovery_agent.DiscoveryAgentError("GDELT request failed: HTTP 429 Too Many Requests")):
                output_path, batch = discovery_agent.run_agent(
                    config_path=CONFIG,
                    state_path=temporary / "state.json",
                    output_dir=temporary / "inbox",
                    now=datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc),
                )
            self.assertTrue(output_path.is_file())
            self.assertEqual(batch["discoveryRun"]["status"], "Failed")
            self.assertEqual(batch["proposals"], [])
            self.assertEqual(batch["sourceRecords"], [])
            self.assertEqual(batch["discoveryRun"]["successfulSourceIds"], [])
            self.assertEqual(batch["discoveryRun"]["failedSources"][0]["registrySourceId"], "gdelt-doc-news")
            self.assertIn("HTTP 429", batch["discoveryRun"]["failedSources"][0]["reason"])
            state = json.loads((temporary / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["lastAttemptLocalDate"], "2026-12-06")
            self.assertEqual(state["lastCompletedLocalDate"], "")
            self.assertTrue(state["lastAttemptKey"])
            self.assertEqual(state["lastCompletedKey"], "")


if __name__ == "__main__":
    unittest.main()
