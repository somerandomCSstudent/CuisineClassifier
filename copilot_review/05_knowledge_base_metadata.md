
---

## File: `knowledge_bases\curated\knowledge_base.json`

``json
{
  "knowledge_base_id": "curated",
  "name": "Curated Demo Knowledge Base",
  "version": "1.0",
  "source": "manual",
  "language": "en",
  "ontology_base_iri": "http://www.semanticweb.org/peter/ontologies/2026/10/untitled-ontology-25#",
  "counts": {
    "dish_count": 4,
    "ingredient_count": 13,
    "cuisine_count": 5,
    "triple_count": 216
  },
  "files": {
    "ontology": "cuisine.rdf",
    "ingredients": "ingredients.csv",
    "ingredient_aliases": "ingredient_aliases.csv",
    "cuisines": "cuisines.csv",
    "cuisine_aliases": "cuisine_aliases.csv",
    "cuisine_ingredients": "cuisine_ingredients.csv",
    "dishes": "dishes.csv",
    "dish_ingredients": "dish_ingredients.csv",
    "recipes": "recipes.csv",
    "search_index": "search_index.csv",
    "manifest": "knowledge_base.json"
  }
}
``

---

## File: `knowledge_bases\hybrid\knowledge_base.json`

``json
{
  "knowledge_base_id": "hybrid",
  "name": "Hybrid Cuisine Knowledge Base",
  "version": "1.0",
  "source": "curated+world_cuisines",
  "language": "en",
  "ontology_base_iri": "urn:cuisine:hybrid#",
  "created_at": "2026-11-25T15:19:45.385793+00:00",
  "merge": {
    "curated_bundle": "curated",
    "imported_bundle": "world_cuisines",
    "conflict_policy": "curated_wins",
    "images_included": false
  },
  "counts": {
    "dish_count": 504,
    "ingredient_count": 13,
    "cuisine_count": 207,
    "triple_count": 2140
  },
  "files": {
    "ontology": "cuisine.rdf",
    "ingredients": "ingredients.csv",
    "ingredient_aliases": "ingredient_aliases.csv",
    "cuisines": "cuisines.csv",
    "cuisine_aliases": "cuisine_aliases.csv",
    "cuisine_ingredients": "cuisine_ingredients.csv",
    "dishes": "dishes.csv",
    "dish_ingredients": "dish_ingredients.csv",
    "recipes": "recipes.csv",
    "search_index": "search_index.csv",
    "manifest": "knowledge_base.json"
  }
}
``

---

## File: `knowledge_bases\world_cuisines\knowledge_base.json`

``json
{
  "knowledge_base_id": "world_cuisines",
  "name": "World Cuisines Knowledge Base",
  "version": "1.0",
  "source": "worldcuisines/food-kb",
  "language": "en",
  "ontology_base_iri": "http://example.org/world-cuisines#",
  "created_at": "2026-11-25T14:39:53.533829+00:00",
  "import": {
    "source_id": "worldcuisines/food-kb",
    "dataset_name": "default",
    "split": "main",
    "revision": null,
    "maximum_records": 500,
    "imported_records": 500,
    "skipped_records": 0,
    "duplicate_records": 0,
    "images_included": false
  },
  "counts": {
    "dish_count": 500,
    "ingredient_count": 8,
    "cuisine_count": 207,
    "triple_count": 2821
  },
  "files": {
    "ontology": "cuisine.rdf",
    "ingredients": "ingredients.csv",
    "ingredient_aliases": "ingredient_aliases.csv",
    "cuisines": "cuisines.csv",
    "cuisine_aliases": "cuisine_aliases.csv",
    "cuisine_ingredients": "cuisine_ingredients.csv",
    "dishes": "dishes.csv",
    "dish_ingredients": "dish_ingredients.csv",
    "recipes": "recipes.csv",
    "search_index": "search_index.csv",
    "manifest": "knowledge_base.json"
  }
}
``
