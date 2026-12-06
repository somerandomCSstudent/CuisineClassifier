from __future__ import annotations
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from cuisine_assistant.reasoning.inference_report import CsvInferenceReportRepository
from cuisine_assistant.reasoning.models import (
    InferredFact,
    ReasoningResult,
    SemanticAtom,
    SemanticAtomType,
    SemanticRule,
)
from cuisine_assistant.reasoning.ports import KnowledgeGraphReasoner


class RdfLibSemanticRuleReasoner(KnowledgeGraphReasoner):
    """Evaluates general positive DL-safe class and object-property rules to a fixed point."""

    STRATEGY = "rdf_rule_based"

    def __init__(self, rules: tuple[SemanticRule, ...], report_repository=None) -> None:
        if not rules:
            raise ValueError("rules must not be empty")
        self._rules = tuple(r for r in rules if r.enabled)
        self._report = report_repository or CsvInferenceReportRepository()

    def materialize(
        self, ontology_path, inference_report_path, ontology_base_iri
    ) -> ReasoningResult:
        graph = Graph()
        graph.parse(Path(ontology_path), format="xml")
        asserted = len(graph)
        namespace = Namespace(ontology_base_iri)
        facts = []
        seen = set()
        changed = True
        while changed:
            changed = False
            for rule in self._rules:
                for binding, support in self._match_body(graph, namespace, rule.body):
                    for atom in rule.head:
                        triple = self._instantiate(namespace, atom, binding)
                        if triple in graph:
                            continue
                        graph.add(triple)
                        changed = True
                        signature = (rule.rule_id, triple)
                        if signature in seen:
                            continue
                        seen.add(signature)
                        facts.append(
                            (
                                rule.rule_id,
                                self._local(triple[0]),
                                self._local(triple[1]),
                                self._local(triple[2]),
                                support,
                            )
                        )
        ordered = []
        for index, fact in enumerate(
            sorted(facts, key=lambda x: (x[0], x[1], x[2], x[3])), 1
        ):
            ordered.append(
                InferredFact(f"I{index}", fact[0], fact[1], fact[2], fact[3], fact[4])
            )
        graph.serialize(Path(ontology_path), format="xml")
        self._report.write(inference_report_path, tuple(ordered))
        return ReasoningResult(
            self.STRATEGY, asserted, len(ordered), len(graph), tuple(ordered)
        )

    def _match_body(self, graph, ns, atoms):
        states = [({}, ())]
        for atom in atoms:
            next_states = []
            for binding, support in states:
                for triple, new_binding in self._matches(graph, ns, atom, binding):
                    text = f"{self._local(triple[0])} {self._local(triple[1])} {self._local(triple[2])}"
                    next_states.append((new_binding, support + (text,)))
            states = next_states
            if not states:
                break
        return states

    def _matches(
        self,
        graph: Graph,
        namespace: Namespace,
        atom: SemanticAtom,
        binding: dict[str, URIRef],
    ):
        """Yields graph matches that consistently extend one binding"""
        if atom.atom_type is SemanticAtomType.CLASS:
            expected_class = namespace[atom.predicate_id]
            bound_subject = self._resolved(
                namespace,
                atom.arguments[0],
                binding,
            )

            if bound_subject is not None:
                candidates = (
                    (bound_subject,)
                    if self._is_instance_of(
                        graph,
                        bound_subject,
                        expected_class,
                    )
                    else ()
                )
            else:
                candidates = self._instances_of(
                    graph,
                    expected_class,
                )

            for candidate in candidates:
                updated = self._bind(
                    atom.arguments[0],
                    candidate,
                    binding,
                )

                if updated is not None:
                    yield (
                        candidate,
                        RDF.type,
                        expected_class,
                    ), updated

            return

        subject = self._resolved(
            namespace,
            atom.arguments[0],
            binding,
        )
        obj = self._resolved(
            namespace,
            atom.arguments[1],
            binding,
        )
        predicate = namespace[atom.predicate_id]

        for matched_subject, _, matched_object in graph.triples(
            (
                subject,
                predicate,
                obj,
            )
        ):
            updated = self._bind(
                atom.arguments[0],
                matched_subject,
                binding,
            )

            if updated is not None:
                updated = self._bind(
                    atom.arguments[1],
                    matched_object,
                    updated,
                )

            if updated is not None:
                yield (
                    matched_subject,
                    predicate,
                    matched_object,
                ), updated

    @classmethod
    def _instances_of(
        cls,
        graph: Graph,
        expected_class: URIRef,
    ) -> tuple[URIRef, ...]:
        """Returns direct and inherited instances of one RDF class."""
        instances = {
            subject
            for subject, direct_type in graph.subject_objects(RDF.type)
            if (
                isinstance(subject, URIRef)
                and isinstance(direct_type, URIRef)
                and cls._is_class_or_subclass_of(
                    graph,
                    direct_type,
                    expected_class,
                )
            )
        }

        return tuple(
            sorted(
                instances,
                key=str,
            )
        )

    @classmethod
    def _is_instance_of(
        cls,
        graph: Graph,
        individual: URIRef,
        expected_class: URIRef,
    ) -> bool:
        """Checks direct and inherited RDF class membership."""
        return any(
            isinstance(direct_type, URIRef)
            and cls._is_class_or_subclass_of(
                graph,
                direct_type,
                expected_class,
            )
            for direct_type in graph.objects(
                individual,
                RDF.type,
            )
        )

    @staticmethod
    def _is_class_or_subclass_of(
        graph: Graph,
        candidate_class: URIRef,
        expected_class: URIRef,
    ) -> bool:
        """Checks the transitive rdfs:subClassOf hierarchy."""
        pending = [candidate_class]
        visited: set[URIRef] = set()

        while pending:
            current = pending.pop()

            if current == expected_class:
                return True

            if current in visited:
                continue

            visited.add(current)

            pending.extend(
                parent
                for parent in graph.objects(
                    current,
                    RDFS.subClassOf,
                )
                if (isinstance(parent, URIRef) and parent not in visited)
            )

        return False

    @staticmethod
    def _resolved(ns, arg, binding):
        return binding.get(arg) if arg.startswith("?") else ns[arg]

    @staticmethod
    def _bind(arg, value, binding):
        if not arg.startswith("?"):
            return binding
        current = binding.get(arg)
        if current is not None and current != value:
            return None
        result = dict(binding)
        result[arg] = value
        return result

    @classmethod
    def _instantiate(cls, ns, atom, binding):
        values = tuple(cls._resolved(ns, a, binding) for a in atom.arguments)
        if any(v is None for v in values):
            raise ValueError("Unbound head variable")
        return (
            (values[0], RDF.type, ns[atom.predicate_id])
            if atom.atom_type is SemanticAtomType.CLASS
            else (values[0], ns[atom.predicate_id], values[1])
        )

    @staticmethod
    def _local(value):
        text = str(value)
        return (
            text.rsplit("#", 1)[-1]
            if "#" in text
            else text.rstrip("/").rsplit("/", 1)[-1]
        )
