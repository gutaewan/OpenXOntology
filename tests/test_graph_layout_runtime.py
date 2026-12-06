import json
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tools" / "templates" / "openxontology_workbench.html"


def section(source: str, start: str, end: str) -> str:
    start_index = source.index(start)
    end_index = source.index(end, start_index)
    return source[start_index:end_index]


def javascript_function(source: str, name: str) -> str:
    start = source.index("    function {}(".format(name))
    opening_brace = source.index("{", start)
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    index = opening_brace
    while index < len(source):
        character = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if line_comment:
            if character in "\r\n":
                line_comment = False
        elif block_comment:
            if character == "*" and following == "/":
                block_comment = False
                index += 1
        elif quote:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quote:
                quote = None
        elif character == "/" and following == "/":
            line_comment = True
            index += 1
        elif character == "/" and following == "*":
            block_comment = True
            index += 1
        elif character in ('"', "'", "`"):
            quote = character
        elif character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
        index += 1
    raise ValueError("Unterminated JavaScript function {}".format(name))


def run_javascript(source: str) -> dict:
    executable = shutil.which("osascript")
    if not executable:
        raise unittest.SkipTest("osascript JavaScriptCore is not available")
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
        script.write(source)
        script.flush()
        completed = subprocess.run(
            [executable, "-l", "JavaScript", script.name],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    if completed.returncode:
        raise AssertionError(
            "JavaScriptCore graph-layout contract probe failed:\n{}\n{}".format(
                completed.stdout, completed.stderr
            )
        )
    return json.loads(completed.stdout)


class GraphLayoutRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TEMPLATE.read_text(encoding="utf-8")
        if "    function graphSegmentsIntersect(" not in cls.source:
            raise AssertionError("graph auto-layout helpers are required")

    def test_layered_layout_is_deterministic_non_overlapping_and_reduces_crossings(self):
        helpers = section(
            self.source,
            "    function graphSegmentsIntersect(",
            "    function createGraphCamera(",
        )
        script = textwrap.dedent(
            f"""
            {helpers}

            function assert(condition, message) {{
              if (!condition) throw new Error(message);
            }}
            function serializedPositions(layout) {{
              return JSON.stringify([...layout.positions.entries()].sort((a, b) => a[0].localeCompare(b[0])));
            }}
            function hasOverlap(layout, nodes, nodeWidth, nodeHeight) {{
              for (let left = 0; left < nodes.length; left += 1) {{
                for (let right = left + 1; right < nodes.length; right += 1) {{
                  const a = layout.positions.get(nodes[left].id);
                  const b = layout.positions.get(nodes[right].id);
                  if (!a || !b) continue;
                  if (Math.abs(a.x - b.x) < nodeWidth && Math.abs(a.y - b.y) < nodeHeight) return true;
                }}
              }}
              return false;
            }}

            const nodes = [
              {{id: "A", rank: 0, orderKey: "A"}},
              {{id: "B", rank: 0, orderKey: "B"}},
              {{id: "X", rank: 1, orderKey: "X"}},
              {{id: "Y", rank: 1, orderKey: "Y"}}
            ];
            const crossingEdges = [
              {{source: "A", target: "Y"}},
              {{source: "B", target: "X"}},
              {{source: "missing", target: "A"}}
            ];
            const initialPositions = new Map([
              ["A", {{x: 0, y: 0}}], ["B", {{x: 120, y: 0}}],
              ["X", {{x: 0, y: 100}}], ["Y", {{x: 120, y: 100}}]
            ]);
            const initialCrossings = countGraphEdgeCrossings(crossingEdges, initialPositions);
            assert(initialCrossings === 1, "fixture must begin with one crossing");

            const vertical = layeredGraphLayout(nodes, crossingEdges, {{
              orientation: "vertical", nodeWidth: 100, nodeHeight: 40,
              nodeGap: 24, layerGap: 72, margin: 30
            }});
            const repeated = layeredGraphLayout(nodes, crossingEdges, {{
              orientation: "vertical", nodeWidth: 100, nodeHeight: 40,
              nodeGap: 24, layerGap: 72, margin: 30
            }});
            assert(serializedPositions(vertical) === serializedPositions(repeated), "layout must be deterministic");
            assert(!hasOverlap(vertical, nodes, 100, 40), "vertical layout nodes must not overlap");
            assert(vertical.crossings === 0, "barycenter ordering should eliminate the fixture crossing");
            assert(vertical.width >= 100 && vertical.height >= 40, "vertical bounds must contain nodes");

            const horizontal = layeredGraphLayout(nodes, crossingEdges, {{
              orientation: "horizontal", nodeWidth: 100, nodeHeight: 40,
              nodeGap: 24, layerGap: 72, margin: 30
            }});
            assert(!hasOverlap(horizontal, nodes, 100, 40), "horizontal layout nodes must not overlap");
            assert(horizontal.positions.get("A").x < horizontal.positions.get("X").x || horizontal.positions.get("A").x < horizontal.positions.get("Y").x, "horizontal ranks must advance on x");
            assert(!horizontal.positions.has("missing"), "dangling endpoints must not create nodes");

            JSON.stringify({{
              initialCrossings,
              verticalCrossings: vertical.crossings,
              verticalWidth: vertical.width,
              verticalHeight: vertical.height,
              horizontalWidth: horizontal.width,
              horizontalHeight: horizontal.height
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["initialCrossings"], 1)
        self.assertEqual(result["verticalCrossings"], 0)
        self.assertGreater(result["verticalWidth"], 0)
        self.assertGreater(result["horizontalHeight"], 0)

    def test_related_graph_slice_keeps_only_incident_edges(self):
        helper = section(
            self.source,
            "    function relatedGraphSlice(",
            "    function graphSegmentsIntersect(",
        )
        script = textwrap.dedent(
            f"""
            {helper}

            function assert(condition, message) {{
              if (!condition) throw new Error(message);
            }}
            const nodes = ["A", "B", "C", "D"].map(id => ({{id}}));
            const edges = [
              {{source: "A", target: "B", label: "ab"}},
              {{source: "A", target: "C", label: "ac"}},
              {{source: "B", target: "C", label: "bc"}},
              {{source: "A", target: "A", label: "self"}},
              {{source: "A", target: "missing", label: "dangling"}}
            ];
            const slice = relatedGraphSlice(nodes, edges, "A");
            assert(JSON.stringify(slice.nodes.map(node => node.id).sort()) === JSON.stringify(["A", "B", "C"]), "focus and direct neighbors must remain");
            assert(JSON.stringify(slice.edges.map(edge => edge.label).sort()) === JSON.stringify(["ab", "ac", "self"]), "only focus-incident valid edges must remain");
            const isolated = relatedGraphSlice(nodes, edges, "D");
            assert(isolated.nodes.length === 1 && isolated.nodes[0].id === "D" && isolated.edges.length === 0, "isolated focus must remain visible");
            const full = relatedGraphSlice(nodes, edges, "");
            assert(full.nodes.length === nodes.length && full.edges.length === edges.length, "empty focus must preserve the full graph");
            JSON.stringify({{nodeCount: slice.nodes.length, edgeCount: slice.edges.length}});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result, {"nodeCount": 3, "edgeCount": 3})

    def test_focus_navigation_and_three_panel_contract_is_present(self):
        for token in (
            'id="class-graph-back"',
            'id="instance-graph-back"',
            'id="class-related-only"',
            'id="instance-related-only"',
            'group.addEventListener("dblclick"',
            "function enterClassGraphFocus(",
            "function leaveClassGraphFocus(",
            "function enterInstanceGraphFocus(",
            "function leaveInstanceGraphFocus(",
            ".ontology-layout .graph-section { grid-column: 2;",
            ".details { grid-column: 3;",
            "const classTreePrimaryParent = new Map()",
            "function classLinkedInstances(classIri)",
            "height: max(600px, calc(100vh - 330px));",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.source)

    def test_operational_stage_panels_match_the_tallest_panel(self):
        self.assertIn(".operational-levels {", self.source)
        operational_levels_css = section(
            self.source,
            "    .operational-levels {",
            "\n    .operational-list {",
        )
        self.assertIn("grid-auto-rows: 1fr", operational_levels_css)
        self.assertIn("align-items: stretch", operational_levels_css)
        self.assertNotIn("align-items: start", operational_levels_css)

    def test_operational_stage_scrollbars_keep_a_visible_gutter(self):
        panel_css = section(
            self.source,
            "    .operational-levels > .form-panel {",
            "\n    .operational-card {",
        )
        for token in (
            "display: flex",
            "flex-direction: column",
            "min-height: 0",
            "overflow: visible",
            "overflow-x: hidden",
            "overflow-y: auto",
            "scrollbar-gutter: stable",
            "padding: 0 8px 10px 0",
            "overscroll-behavior: contain",
        ):
            with self.subTest(token=token):
                self.assertIn(token, panel_css)

    def test_manual_node_drag_position_is_not_clamped_to_layout_bounds(self):
        helper = javascript_function(self.source, "unboundedGraphPosition")
        script = textwrap.dedent(
            f"""
            {helper}

            function assert(condition, message) {{
              if (!condition) throw new Error(message);
            }}
            const negative = unboundedGraphPosition({{x: -400, y: -250}}, 20, 10);
            const beyondLayout = unboundedGraphPosition({{x: 5000, y: 3200}}, 15, 25);
            assert(negative.x === -420 && negative.y === -260, "negative graph coordinates must remain available");
            assert(beyondLayout.x === 4985 && beyondLayout.y === 3175, "positions beyond auto-layout bounds must remain available");
            JSON.stringify({{negative, beyondLayout}});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["negative"], {"x": -420, "y": -260})
        self.assertEqual(result["beyondLayout"], {"x": 4985, "y": 3175})
        drag_helper = section(
            self.source,
            "    function attachGraphNodeDrag(",
            "\n\n    const panels = new Map(",
        )
        self.assertNotIn("clamp(", drag_helper)
        self.assertIn("unboundedGraphPosition", drag_helper)

    def test_layout_is_input_order_independent_and_handles_edge_cases(self):
        helpers = section(
            self.source,
            "    function graphSegmentsIntersect(",
            "    function createGraphCamera(",
        )
        script = textwrap.dedent(
            f"""
            {helpers}

            function assert(condition, message) {{
              if (!condition) throw new Error(message);
            }}
            function serializedPositions(layout) {{
              return JSON.stringify([...layout.positions.entries()].sort((a, b) => a[0].localeCompare(b[0])));
            }}

            const nodes = [
              {{id: "A", rank: 0, orderKey: "02-A"}},
              {{id: "B", rank: 0, orderKey: "01-B"}},
              {{id: "X", rank: 1, orderKey: "02-X"}},
              {{id: "Y", rank: 1, orderKey: "01-Y"}}
            ];
            const edges = [
              {{source: "A", target: "Y"}},
              {{source: "B", target: "X"}},
              {{source: "missing", target: "A"}}
            ];
            const options = {{orientation: "vertical", nodeWidth: 100, nodeHeight: 40, nodeGap: 24, layerGap: 72, margin: 30}};
            const forward = layeredGraphLayout(nodes, edges, options);
            const reversed = layeredGraphLayout(nodes.slice().reverse(), edges.slice().reverse(), options);
            assert(serializedPositions(forward) === serializedPositions(reversed), "input order must not affect layout");
            assert(graphLayoutSignature(nodes, edges) === graphLayoutSignature(nodes.slice().reverse(), edges.slice().reverse()), "signature must be order independent");

            const sharedPositions = new Map([
              ["A", {{x: 0, y: 0}}], ["B", {{x: 100, y: 100}}], ["C", {{x: 100, y: -100}}]
            ]);
            assert(countGraphEdgeCrossings([
              {{source: "A", target: "B"}}, {{source: "A", target: "C"}}, {{source: "missing", target: "C"}}
            ], sharedPositions) === 0, "shared and dangling endpoints must not count as crossings");

            const horizontal = clippedGraphEndpoints({{x: 0, y: 0}}, {{x: 300, y: 0}}, 90, 29);
            const vertical = clippedGraphEndpoints({{x: 0, y: 0}}, {{x: 0, y: 200}}, 90, 29);
            const coincident = clippedGraphEndpoints({{x: 12, y: 8}}, {{x: 12, y: 8}}, 90, 29);
            assert(horizontal.start.x === 90 && horizontal.end.x === 210, "horizontal clipping must meet node borders");
            assert(Math.abs(vertical.start.y - 29) < 1e-9 && Math.abs(vertical.end.y - 171) < 1e-9, "vertical clipping must meet node borders");
            assert(coincident.start.x === 12 && coincident.end.y === 8, "coincident endpoints must remain finite");

            const empty = layeredGraphLayout([], [], options);
            const single = layeredGraphLayout([{{id: "only", rank: 0, orderKey: "only"}}], [], options);
            const point = single.positions.get("only");
            assert(empty.positions.size === 0 && empty.width > 0 && empty.height > 0, "empty layout must have positive bounds");
            assert(point && point.x >= 50 && point.x <= single.width - 50, "single node must fit horizontal bounds");
            assert(point.y >= 20 && point.y <= single.height - 20, "single node must fit vertical bounds");

            const components = layeredGraphLayout([
              {{id: "A", rank: 0, orderKey: "A"}}, {{id: "X", rank: 1, orderKey: "X"}},
              {{id: "B", rank: 0, orderKey: "B"}}, {{id: "Y", rank: 1, orderKey: "Y"}}
            ], [{{source: "A", target: "X"}}, {{source: "B", target: "Y"}}], {{
              orientation: "vertical", nodeWidth: 100, nodeHeight: 40,
              nodeGap: 10, componentGap: 70, layerGap: 72, margin: 30
            }});
            const componentDistance = Math.abs(components.positions.get("A").x - components.positions.get("B").x);
            assert(componentDistance >= 170, "disconnected components must receive a separate gap");

            JSON.stringify({{
              signature: graphLayoutSignature(nodes, edges),
              emptyWidth: empty.width,
              singleWidth: single.width,
              horizontalStart: horizontal.start.x,
              componentDistance
            }});
            """
        )
        result = run_javascript(script)
        self.assertTrue(result["signature"])
        self.assertGreater(result["emptyWidth"], 0)
        self.assertGreater(result["singleWidth"], 0)
        self.assertEqual(result["horizontalStart"], 90)
        self.assertGreaterEqual(result["componentDistance"], 170)

    def test_operational_nodes_use_uml_stereotypes_and_color_only_review_status(self):
        stereotype_helper = javascript_function(
            self.source, "operationalNodeStereotype"
        )
        fill_helper = javascript_function(self.source, "instanceNodeFill")
        script = textwrap.dedent(
            f"""
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            {stereotype_helper}
            {fill_helper}

            function assert(condition, message) {{
              if (!condition) throw new Error(message);
            }}
            const levels = [
              ["InferredSituation", "«InferredOperationalSituation»"],
              ["TemporalScenario", "«TemporalScenario»"]
            ];
            levels.forEach(([operationalLevel, expected]) => {{
              const candidate = {{kind: "operational", operationalLevel, reviewStatus: "Candidate"}};
              const approved = {{...candidate, reviewStatus: "Approved"}};
              const discarded = {{...candidate, reviewStatus: "Discarded"}};
              assert(operationalNodeStereotype(candidate) === expected, operationalLevel + " uses its UML stereotype");
              assert(operationalNodeStereotype(approved) === expected && operationalNodeStereotype(discarded) === expected, "review state never leaks into the stereotype text");
              assert(instanceNodeFill(candidate) === "var(--candidate)", "Candidate is encoded by candidate color");
              assert(instanceNodeFill(approved) === "var(--approved)", "Approved is encoded by approved color");
              assert(instanceNodeFill(discarded) === "var(--discarded)", "Discarded is encoded by discarded color");
            }});
            const classReference = {{kind: "class", layer: "Domain", reviewStatus: "Candidate"}};
            assert(operationalNodeStereotype(classReference) === "«Domain»", "operational taxonomy input remains an OWL class");
            assert(instanceNodeFill(classReference) === "var(--candidate)", "class-reference review status remains color encoded");
            [["Candidate", "var(--candidate)"], ["Approved", "var(--approved)"], ["Discarded", "var(--discarded)"]].forEach(([reviewStatus, expected]) => {{
              assert(instanceNodeFill({{kind: "assessment", reviewStatus}}) === expected, "assessment review state is also encoded only by its status color");
            }});
            JSON.stringify({{
              stereotypes: levels.map(([operationalLevel]) => operationalNodeStereotype({{kind: "operational", operationalLevel, reviewStatus: "Approved"}})),
              fills: ["Candidate", "Approved", "Discarded"].map(reviewStatus => instanceNodeFill({{kind: "class", layer: "Domain", reviewStatus}}))
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(
            result["stereotypes"],
            [
                "«InferredOperationalSituation»",
                "«TemporalScenario»",
            ],
        )
        self.assertEqual(
            result["fills"],
            ["var(--candidate)", "var(--approved)", "var(--discarded)"],
        )

    def test_class_detail_property_and_instance_aggregation_executes(self):
        helpers = "\n".join(
            javascript_function(self.source, name)
            for name in (
                "classRelationClosure",
                "classRelationDistances",
                "classPropertyEntries",
                "classLinkedInstances",
            )
        )
        script = textwrap.dedent(
            f"""
            function localName(value) {{ return String(value || "").split(/[\\/#]/).pop(); }}
            function operationalReviewLabel(value) {{ return value; }}
            const parent = {{id: "Parent", label: "Parent", parents: [], children: ["Child"], properties: [{{propertyIri: "hasPart", propertyLabel: "hasPart", direction: "domain", relatedIris: ["Child"], relatedLabels: ["Child"]}}], restrictions: []}};
            const child = {{id: "Child", label: "Child", parents: ["Parent"], children: [], properties: [], restrictions: [{{propertyIri: "hasPart", propertyLabel: "hasPart", kind: "someValuesFrom", value: "Child", targetIri: "Child", targetLabel: "Child"}}]}};
            const byId = new Map([[parent.id, parent], [child.id, child]]);
            const data = {{instances: [{{id: "base-1", label: "Base child", comment: "base", types: ["Child"]}}], instanceEdges: []}};
            const operationalWorkspace = {{factors: [{{id: "factor-1", revision: "1", instanceIri: "factor-instance", label: "Factor", code: "F01", classIri: "Child", reviewStatus: "Approved", mappingStatus: "Exact"}}]}};
            const approvedMappings = [{{id: "approved-1", label: "Approved", candidateKind: "SituationCandidate", typeIri: "Parent", ontologyLevel: "O2", supportingSources: [{{}}]}}];
            const publicCandidates = [{{id: "candidate-1", label: "Candidate", candidateKind: "SituationCandidate", proposedTypeIri: "Child", ontologyLevel: "O2", supportingSources: [{{}}]}}];
            const draft = {{elements: [{{id: "element-1", name: "Model element", semanticClassIri: "Child", elementKind: "Subsystem", pLevel: "P2"}}]}};
            {helpers}
            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const propertyEntries = classPropertyEntries(child);
            assert(propertyEntries.length === 2, "child detail includes its direct restriction and inherited parent property");
            assert(propertyEntries.some(entry => entry.entryKind === "property" && entry.distance === 1), "inherited property records its ancestor distance");
            assert(propertyEntries.some(entry => entry.entryKind === "restriction" && entry.distance === 0), "direct restriction remains direct");
            const linked = classLinkedInstances("Parent");
            assert(linked.length === 5, "parent class aggregates base, classification, approved, candidate, and model links through subclass closure");
            assert(linked.some(item => item.id === "base-1" && item.relation === "rdf:type + subClassOf*"), "base child instance is inferred for the parent class");
            assert(linked.some(item => item.id === "factor-1@1" && item.relation === "classReference"), "operational catalog points directly to the OWL class without a wrapper instance");
            JSON.stringify({{propertyCount: propertyEntries.length, linkedCount: linked.length}});
            """
        )
        self.assertEqual(run_javascript(script), {"propertyCount": 2, "linkedCount": 5})

    def test_complete_template_script_has_valid_javascript_syntax(self):
        script_source = (
            self.source.rsplit("<script>", 1)[1]
            .split("</script>", 1)[0]
            .replace("@@TITLE_JSON@@", json.dumps("Test Ontology"))
        )
        probe = "new Function({}); JSON.stringify({{ok: true}});".format(
            json.dumps(script_source)
        )
        self.assertEqual(run_javascript(probe), {"ok": True})


if __name__ == "__main__":
    unittest.main()
