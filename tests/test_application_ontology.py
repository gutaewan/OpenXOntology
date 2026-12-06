import json
import unittest
from pathlib import Path

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef


ROOT = Path(__file__).resolve().parents[1]
APPLICATION_ONTOLOGY = ROOT / "ontology" / "OpenXApplicationOntology.ttl"
BASE_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
OPERATIONAL_SEED = ROOT / "data" / "operational_instance_seed.json"

APP = Namespace("urn:openxontology:application#")
ONTOLOGY_IRI = URIRef("urn:openxontology:application")
VERSION_IRI = URIRef("urn:openxontology:application:0.3.0")
BASE_ONTOLOGY_IRI = URIRef("http://ontology.asam.net/ontologies/OpenXOntology.owl")

INTENDED_RELATION_PROPERTIES = {
    APP.constrainedByVehicleCondition,
    APP.hasConcurrentActivity,
    APP.hasEnvironmentCondition,
    APP.hasExpectedResponse,
    APP.hasFunctionState,
    APP.hasParticipantRole,
    APP.hasRoadFacility,
    APP.hasRoadGeometry,
    APP.hasRoadSurface,
    APP.hasTemporalActivityMember,
    APP.hasVehicleCondition,
}

EXTENSION_PARENTS = {
    APP.BrakeDemand: URIRef("http://ontology.asam.net/ontologies/Domain#TrafficActivity"),
    APP.StopAndGoTrafficFlow: URIRef("http://ontology.asam.net/ontologies/Domain#TrafficActivity"),
    APP.VehicleLoadCondition: URIRef("http://ontology.asam.net/ontologies/Domain#trafficParticipantsAndBehavioursProperty"),
    APP.TireCondition: URIRef("http://ontology.asam.net/ontologies/Core#OrdinaryFunctionalObjectState"),
    APP.PowerLimitCondition: URIRef("http://ontology.asam.net/ontologies/Core#FunctionalSystemState"),
    APP.AdaptiveCruiseControlActiveState: URIRef("http://ontology.asam.net/ontologies/Core#FunctionalSystemState"),
}


class ApplicationOntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(APPLICATION_ONTOLOGY, format="turtle")
        cls.base_graph = Graph().parse(BASE_ONTOLOGY, format="turtle")
        cls.seed = json.loads(OPERATIONAL_SEED.read_text(encoding="utf-8"))

    def test_ontology_identity_version_and_base_import(self):
        self.assertIn((ONTOLOGY_IRI, RDF.type, OWL.Ontology), self.graph)
        self.assertIn((ONTOLOGY_IRI, OWL.versionIRI, VERSION_IRI), self.graph)
        self.assertIn((ONTOLOGY_IRI, OWL.imports, BASE_ONTOLOGY_IRI), self.graph)
        self.assertIn(Literal("Version 0.3.0"), set(self.graph.objects(ONTOLOGY_IRI, OWL.versionInfo)))

    def test_minimal_application_vocabulary_exists(self):
        classes = {
            APP.OntologyRelationAssertion,
            APP.RelationInferenceRule,
            APP.OutgoingRelationProfile,
            APP.PredicateProfile,
            APP.InferredOperationalSituation,
            APP.TemporalScenario,
            APP.InferenceProvenance,
            APP.SourceRecord,
            APP.ReviewDecision,
            APP.RevisionRecord,
        } | set(EXTENSION_PARENTS)
        for class_iri in classes:
            with self.subTest(class_iri=class_iri):
                self.assertIn((class_iri, RDF.type, OWL.Class), self.graph)

        for removed in (
            APP.OperationalClassificationConcept,
            APP.ConceptDetailProfile,
            APP.ConceptParameterSlot,
            APP.DomainOccurrence,
        ):
            self.assertNotIn((removed, RDF.type, OWL.Class), self.graph)

    def test_application_extensions_are_real_subclasses_of_base_classes(self):
        for extension, parent in EXTENSION_PARENTS.items():
            with self.subTest(extension=extension):
                self.assertIn((extension, RDFS.subClassOf, parent), self.graph)
                self.assertIn((parent, RDF.type, OWL.Class), self.base_graph)

    def test_relation_assertion_uses_class_endpoints(self):
        expected = {
            APP.subjectClass: 1,
            APP.objectClass: 1,
            APP.predicateIri: 1,
            APP.subjectRole: 1,
            APP.objectRole: 1,
        }
        actual = {}
        for restriction in self.graph.objects(APP.OntologyRelationAssertion, RDFS.subClassOf):
            if (restriction, RDF.type, OWL.Restriction) not in self.graph:
                continue
            property_iri = self.graph.value(restriction, OWL.onProperty)
            cardinality = self.graph.value(restriction, OWL.qualifiedCardinality)
            actual[property_iri] = int(cardinality) if cardinality else None
        self.assertEqual(actual, expected)
        self.assertIn((APP.subjectClass, RDFS.range, OWL.Class), self.graph)
        self.assertIn((APP.objectClass, RDFS.range, OWL.Class), self.graph)
        self.assertNotIn((APP.denotesClass, RDF.type, OWL.ObjectProperty), self.graph)

    def test_review_source_revision_and_inference_vocabulary_exist(self):
        for property_iri in (
            APP.hasSourceRecord,
            APP.hasRevisionRecord,
            APP.reviewsTarget,
            APP.inferredFromClass,
            APP.usesAssertion,
            APP.matchedRule,
            APP.matchedConstraint,
            APP.hasInferenceProvenance,
            APP.initialSituation,
        ):
            self.assertIn((property_iri, RDF.type, OWL.ObjectProperty), self.graph)
        for property_iri in (
            APP.revision,
            APP.sourceRef,
            APP.sourceRevision,
            APP.decisionStatus,
            APP.fingerprint,
            APP.inferenceEngineVersion,
            APP.inferenceProfileVersion,
            APP.ontologyChecksum,
        ):
            self.assertIn((property_iri, RDF.type, OWL.DatatypeProperty), self.graph)

    def test_seed_references_classes_directly(self):
        model = self.seed["classReferenceModel"]
        self.assertEqual(model["kind"], "DirectOntologyClassReference")
        self.assertEqual(model["baseOntologyIri"], str(BASE_ONTOLOGY_IRI))
        self.assertNotIn("classificationOntology", self.seed)
        all_classes = set(self.base_graph.subjects(RDF.type, OWL.Class)) | set(self.graph.subjects(RDF.type, OWL.Class))
        self.assertTrue(self.seed["factors"])
        for factor in self.seed["factors"]:
            with self.subTest(factor=factor["id"]):
                class_iri = URIRef(factor["classIri"])
                self.assertIn(class_iri, all_classes)
                self.assertNotIn("instanceIri", factor)
                self.assertNotIn("rdfTypeIri", factor)
                self.assertNotIn("denotesClassIri", factor)
                if factor["mappingStatus"] == "ApplicationSubclass":
                    self.assertTrue(str(class_iri).startswith(str(APP)))

    def test_seed_relation_predicates_are_declared(self):
        referenced = {URIRef(item["predicateIri"]) for item in self.seed["relationAssertions"]}
        self.assertEqual(referenced, INTENDED_RELATION_PROPERTIES)
        for predicate in referenced:
            self.assertIn((predicate, RDF.type, OWL.ObjectProperty), self.graph)
            self.assertIn((predicate, RDFS.subPropertyOf, APP.relatesDomainOccurrence), self.graph)


if __name__ == "__main__":
    unittest.main()
