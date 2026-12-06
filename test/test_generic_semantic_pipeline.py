from pathlib import Path
from rdflib import Graph,Namespace,RDF
from cuisine_assistant.reasoning.models import SemanticAtom,SemanticAtomType,SemanticRule
from cuisine_assistant.reasoning.rdflib_reasoner import RdfLibSemanticRuleReasoner
from cuisine_assistant.semantic_typing import IngredientTypingMatchMode,IngredientTypingRule,RuleBasedIngredientSemanticClassifier

def test_generic_reasoner_materializes_rule(tmp_path):
    ns=Namespace("http://example.test/#"); graph=Graph(); graph.add((ns.D1,RDF.type,ns.Dish)); graph.add((ns.D1,ns.hasIngredient,ns.I1)); graph.add((ns.I1,RDF.type,ns.Spice))
    ontology=tmp_path/"ontology.rdf"; report=tmp_path/"inferred_facts.csv"; graph.serialize(ontology,format="xml")
    rule=SemanticRule("R1","spice",(SemanticAtom(SemanticAtomType.CLASS,"Dish",("?d",)),SemanticAtom(SemanticAtomType.OBJECT_PROPERTY,"hasIngredient",("?d","?i")),SemanticAtom(SemanticAtomType.CLASS,"Spice",("?i",))),(SemanticAtom(SemanticAtomType.CLASS,"SpiceBasedDish",("?d",)),),"test")
    result=RdfLibSemanticRuleReasoner((rule,)).materialize(ontology,report,str(ns)); materialized=Graph(); materialized.parse(ontology,format="xml")
    assert result.inferred_triple_count==1
    assert (ns.D1,RDF.type,ns.SpiceBasedDish) in materialized
    assert report.is_file()

def test_typing_abstains_for_ambiguous_value():
    rules=(IngredientTypingRule("A","water",IngredientTypingMatchMode.ABSTAIN,None,1.0,100),)
    result=RuleBasedIngredientSemanticClassifier(rules).classify("I1","water")
    assert result.category_id is None
