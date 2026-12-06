import json
import unittest
from pathlib import Path

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD


ROOT = Path(__file__).resolve().parents[1]
APPLICATION_ONTOLOGY = ROOT / "ontology" / "OpenXApplicationOntology.ttl"
OPERATIONAL_SEED = ROOT / "data" / "operational_instance_seed.json"

APP = Namespace("urn:openxontology:application#")
ONTOLOGY_IRI = URIRef("urn:openxontology:application")
VERSION_IRI = URIRef("urn:openxontology:application:0.2.0")
BASE_ONTOLOGY_IRI = URIRef(
    "http://ontology.asam.net/ontologies/OpenXOntology.owl"
)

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


class ApplicationOntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(APPLICATION_ONTOLOGY, format="turtle")
        cls.seed = json.loads(OPERATIONAL_SEED.read_text(encoding="utf-8"))

    def test_ontology_identity_version_and_base_import(self):
        self.assertIn((ONTOLOGY_IRI, RDF.type, OWL.Ontology), self.graph)
        self.assertIn((ONTOLOGY_IRI, OWL.versionIRI, VERSION_IRI), self.graph)
        self.assertIn((ONTOLOGY_IRI, OWL.imports, BASE_ONTOLOGY_IRI), self.graph)
        self.assertIn(
            Literal("Version 0.2.0"),
            set(self.graph.objects(ONTOLOGY_IRI, OWL.versionInfo)),
        )

    def test_minimum_operational_classes_and_reified_vocabulary_exist(self):
        classes = {
            APP.DomainOccurrence,
            APP.OperationalClassificationConcept,
            APP.ConceptDetailProfile,
            APP.ConceptParameterSlot,
            APP.OntologyRelationAssertion,
            APP.RelationInferenceRule,
            APP.OutgoingRelationProfile,
            APP.PredicateProfile,
            APP.InferredOperationalSituation,
            APP.TemporalScenario,
            APP.InferenceProvenance,
        }
        for class_iri in classes:
            with self.subTest(class_iri=class_iri):
                self.assertIn((class_iri, RDF.type, OWL.Class), self.graph)

        object_properties = {
            APP.denotesClass,
            APP.hasDetailProfile,
            APP.hasParameterSlot,
            APP.subjectPrototype,
            APP.objectPrototype,
            APP.hasPredicateProfile,
            APP.inferredFromPrototype,
            APP.usesAssertion,
            APP.matchedRule,
            APP.matchedConstraint,
            APP.hasInferenceProvenance,
            APP.initialSituation,
            APP.relatesDomainOccurrence,
        } | INTENDED_RELATION_PROPERTIES
        for property_iri in object_properties:
            with self.subTest(property_iri=property_iri):
                self.assertIn((property_iri, RDF.type, OWL.ObjectProperty), self.graph)

        datatype_properties = {
            APP.predicateIri,
            APP.subjectRole,
            APP.objectRole,
            APP.rootDimension,
            APP.rootSemanticRole,
            APP.objectDimension,
            APP.allowedSubjectRole,
            APP.allowedObjectRole,
            APP.minCount,
            APP.maxCount,
            APP.closedWorld,
            APP.revision,
            APP.sourceRef,
            APP.sourceRevision,
            APP.fingerprint,
            APP.inferenceEngineVersion,
            APP.inferenceProfileVersion,
            APP.ontologyChecksum,
            APP.detailProfileVersion,
            APP.conceptKind,
            APP.categoryLabel,
            APP.scopeNote,
            APP.temporalNature,
            APP.appliesTo,
            APP.observableProperty,
            APP.inclusionCriterion,
            APP.exclusionCriterion,
            APP.parameterName,
            APP.quantityKind,
            APP.unitSymbol,
            APP.valueStatus,
            APP.parameterDescription,
        }
        for property_iri in datatype_properties:
            with self.subTest(property_iri=property_iri):
                self.assertIn((property_iri, RDF.type, OWL.DatatypeProperty), self.graph)

    def test_seed_referenced_application_iris_are_declared(self):
        classification = self.seed["classificationOntology"]
        self.assertIn(
            (URIRef(classification["classIri"]), RDF.type, OWL.Class),
            self.graph,
        )
        self.assertIn(
            (
                URIRef(classification["denotesClassPropertyIri"]),
                RDF.type,
                OWL.ObjectProperty,
            ),
            self.graph,
        )

        referenced_predicates = {
            URIRef(assertion["predicateIri"])
            for assertion in self.seed["relationAssertions"]
        }
        self.assertEqual(referenced_predicates, INTENDED_RELATION_PROPERTIES)
        for predicate_iri in referenced_predicates:
            with self.subTest(predicate_iri=predicate_iri):
                self.assertIn(
                    (predicate_iri, RDF.type, OWL.ObjectProperty), self.graph
                )

    def test_prototypes_and_occurrences_have_a_hard_modeling_boundary(self):
        self.assertIn(
            (
                APP.OperationalClassificationConcept,
                OWL.disjointWith,
                APP.DomainOccurrence,
            ),
            self.graph,
        )
        self.assertIn(
            (APP.denotesClass, RDFS.domain, APP.OperationalClassificationConcept),
            self.graph,
        )
        self.assertIn((APP.denotesClass, RDFS.range, OWL.Class), self.graph)

        denotes_restrictions = [
            restriction
            for restriction in self.graph.objects(
                APP.OperationalClassificationConcept, RDFS.subClassOf
            )
            if self.graph.value(restriction, OWL.onProperty) == APP.denotesClass
        ]
        self.assertEqual(len(denotes_restrictions), 1)
        self.assertEqual(
            self.graph.value(
                denotes_restrictions[0], OWL.maxQualifiedCardinality
            ),
            Literal(1, datatype=XSD.nonNegativeInteger),
        )
        self.assertIsNone(
            self.graph.value(
                denotes_restrictions[0], OWL.qualifiedCardinality
            )
        )

        self.assertIn(
            (APP.subjectPrototype, RDFS.domain, APP.OntologyRelationAssertion),
            self.graph,
        )
        self.assertIn(
            (
                APP.subjectPrototype,
                RDFS.range,
                APP.OperationalClassificationConcept,
            ),
            self.graph,
        )
        self.assertIn(
            (APP.objectPrototype, RDFS.domain, APP.OntologyRelationAssertion),
            self.graph,
        )
        self.assertIn(
            (
                APP.objectPrototype,
                RDFS.range,
                APP.OperationalClassificationConcept,
            ),
            self.graph,
        )
        self.assertIn((APP.predicateIri, RDFS.range, XSD.anyURI), self.graph)

        self.assertIn(
            (APP.relatesDomainOccurrence, RDFS.domain, APP.DomainOccurrence),
            self.graph,
        )
        self.assertIn(
            (APP.relatesDomainOccurrence, RDFS.range, APP.DomainOccurrence),
            self.graph,
        )
        for predicate_iri in INTENDED_RELATION_PROPERTIES:
            with self.subTest(predicate_iri=predicate_iri):
                self.assertIn(
                    (
                        predicate_iri,
                        RDFS.subPropertyOf,
                        APP.relatesDomainOccurrence,
                    ),
                    self.graph,
                )
                self.assertNotIn(
                    (
                        predicate_iri,
                        RDFS.domain,
                        APP.OperationalClassificationConcept,
                    ),
                    self.graph,
                )
                self.assertNotIn(
                    (
                        predicate_iri,
                        RDFS.range,
                        APP.OperationalClassificationConcept,
                    ),
                    self.graph,
                )

    def test_relation_assertion_has_exactly_one_reified_endpoint_and_role(self):
        restrictions = {}
        for restriction in self.graph.objects(
            APP.OntologyRelationAssertion, RDFS.subClassOf
        ):
            if (restriction, RDF.type, OWL.Restriction) not in self.graph:
                continue
            property_iri = self.graph.value(restriction, OWL.onProperty)
            cardinality = self.graph.value(restriction, OWL.qualifiedCardinality)
            restrictions[property_iri] = int(cardinality) if cardinality else None

        self.assertEqual(
            restrictions,
            {
                APP.subjectPrototype: 1,
                APP.objectPrototype: 1,
                APP.predicateIri: 1,
                APP.subjectRole: 1,
                APP.objectRole: 1,
            },
        )

    def test_concept_detail_profile_and_parameter_slot_contract(self):
        self.assertIn(
            (APP.hasDetailProfile, RDFS.domain, APP.OperationalClassificationConcept),
            self.graph,
        )
        self.assertIn(
            (APP.hasDetailProfile, RDFS.range, APP.ConceptDetailProfile),
            self.graph,
        )
        self.assertIn(
            (APP.hasParameterSlot, RDFS.domain, APP.ConceptDetailProfile),
            self.graph,
        )
        self.assertIn(
            (APP.hasParameterSlot, RDFS.range, APP.ConceptParameterSlot),
            self.graph,
        )
        detail_restrictions = [
            restriction
            for restriction in self.graph.objects(
                APP.OperationalClassificationConcept, RDFS.subClassOf
            )
            if self.graph.value(restriction, OWL.onProperty) == APP.hasDetailProfile
        ]
        self.assertEqual(len(detail_restrictions), 1)
        self.assertEqual(
            self.graph.value(detail_restrictions[0], OWL.qualifiedCardinality),
            Literal(1, datatype=XSD.nonNegativeInteger),
        )
        self.assertTrue(self.seed["factors"])
        for factor in self.seed["factors"]:
            with self.subTest(factor=factor["id"]):
                details = factor["details"]
                self.assertEqual(details["profile"], "OperationalConceptDetail-v1")
                self.assertTrue(details["conceptKind"])
                self.assertTrue(details["category"])
                self.assertTrue(details["temporalNature"])
                self.assertTrue(details["appliesTo"])
                self.assertTrue(details["observables"])
                self.assertTrue(details["inclusionCriteria"])
                self.assertTrue(details["exclusionCriteria"])
                self.assertTrue(details["parameterSlots"])

    def test_seed_relations_are_reified_records_not_direct_property_maps(self):
        factor_keys = {
            (factor["id"], factor["revision"]) for factor in self.seed["factors"]
        }
        ids = set()
        relation_local_names = {
            str(predicate).rsplit("#", 1)[-1]
            for predicate in INTENDED_RELATION_PROPERTIES
        }
        for assertion in self.seed["relationAssertions"]:
            with self.subTest(assertion=assertion["id"]):
                self.assertNotIn(assertion["id"], ids)
                ids.add(assertion["id"])
                self.assertIn(
                    (
                        assertion["subjectFactorId"],
                        assertion["subjectFactorRevision"],
                    ),
                    factor_keys,
                )
                self.assertIn(
                    (
                        assertion["objectFactorId"],
                        assertion["objectFactorRevision"],
                    ),
                    factor_keys,
                )
                self.assertTrue(assertion["subjectRole"])
                self.assertTrue(assertion["objectRole"])
                self.assertTrue(URIRef(assertion["predicateIri"]))
                self.assertTrue(relation_local_names.isdisjoint(assertion.keys()))


if __name__ == "__main__":
    unittest.main()
