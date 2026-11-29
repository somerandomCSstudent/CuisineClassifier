# Grounded RAG Demo Report — `hybrid`
- Knowledge base: **Hybrid Cuisine Knowledge Base** (`v1.0`)
- Ontology base IRI: `urn:cuisine:hybrid#`
- Counts: dishes=504, ingredients=928, cuisines=207, triples=5481

## Demo 1: Multi-relation dish + cuisine + ingredients (world_cuisines/hybrid)
**Question:** `What dish uses pork and onion?`

```text
Grounded cuisine answer:
Bánh xèo is the strongest retrieved recipe from vietnamese cuisine. The retrieved document lists onion, rice flour, turmeric powder, pork, prawns, diced green onion, mung bean, bean sprouts. [D1] The knowledge graph states that BNhXODish belongs to cuisine Vietnamese cuisine. [G1] The knowledge graph states that BNhXODish has ingredient bean sprouts. [G2] The knowledge graph states that BNhXODish has ingredient diced green onion. [G3] The knowledge graph states that BNhXODish has ingredient mung bean. [G4]

Evidence:
[D1] document: Bánh xèo
[G1] graph_fact: BNhXODish belongsToCuisine Vietnamese cuisine
[G2] graph_fact: BNhXODish hasIngredient bean sprouts
[G3] graph_fact: BNhXODish hasIngredient diced green onion
[G4] graph_fact: BNhXODish hasIngredient mung bean

Sources:
[S1] Bánh xèo | recipe_id=imported_recipe_428 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S2] Singapore hae mee | recipe_id=imported_recipe_277 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S3] Khao khluk kapi | recipe_id=imported_recipe_107 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0

Linked ingredients:
pork, onion
```

## Demo 2: Curated/hybrid dish + ingredient query
**Question:** `What Hungarian dish uses chicken and paprika?`

```text
Grounded cuisine answer:
Traditional Chicken Paprikash is the strongest retrieved recipe from hungarian cuisine. The retrieved document lists chicken, onion, paprika, sour cream. [D1] The knowledge graph states that ChickenPaprikash belongs to cuisine Hungarian cuisine. [G1] The knowledge graph states that ChickenPaprikash has ingredient chicken. [G2] The knowledge graph states that ChickenPaprikash has ingredient onion. [G3] The knowledge graph states that ChickenPaprikash has ingredient paprika. [G4]

Evidence:
[D1] document: Traditional Chicken Paprikash
[G1] graph_fact: ChickenPaprikash belongsToCuisine Hungarian cuisine
[G2] graph_fact: ChickenPaprikash hasIngredient chicken
[G3] graph_fact: ChickenPaprikash hasIngredient onion
[G4] graph_fact: ChickenPaprikash hasIngredient paprika

Sources:
[S1] Traditional Chicken Paprikash | recipe_id=r001 | manual

Linked ingredients:
chicken, paprika

Detected cuisine preference:
hungarian
```

## Demo 3: Ingredient-driven dish discovery
**Question:** `Which dish uses lime and soy sauce?`

```text
Grounded cuisine answer:
Khao Phat is the strongest retrieved recipe from thai cuisine. The retrieved document lists chicken, onions, tomatoes, meat (chicken, shrimp, crab are all common), egg, garlic, sometimes tomatoes, soy sauce, sugar, salt, possibly some chili sauce, the ubiquitous nampla (fish sauce), are stir-fried together, the other ingredients, accompaniments like cucumber slices, tomato slices, lime, sprigs of green onion, coriander, phrik nampla, chopped garlic cloves, fish sauce, lime juice. [D1] The knowledge graph states that KhaoPhatDish belongs to cuisine Thai cuisine. [G1] The knowledge graph states that KhaoPhatDish has ingredient accompaniments like cucumber slices. [G2] The knowledge graph states that KhaoPhatDish has ingredient are stir fried together. [G3] The knowledge graph states that KhaoPhatDish has ingredient chicken. [G4]

Evidence:
[D1] document: Khao Phat
[G1] graph_fact: KhaoPhatDish belongsToCuisine Thai cuisine
[G2] graph_fact: KhaoPhatDish hasIngredient accompaniments like cucumber slices
[G3] graph_fact: KhaoPhatDish hasIngredient are stir fried together
[G4] graph_fact: KhaoPhatDish hasIngredient chicken

Sources:
[S1] Khao Phat | recipe_id=imported_recipe_22 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S2] Mee goreng | recipe_id=imported_recipe_280 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S3] Lanzhou beef noodle soup | recipe_id=imported_recipe_318 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0

Linked ingredients:
lime, soy sauce
```

## Demo 4: Ungrounded / out-of-domain guard check
**Question:** `Which Martian dish uses moon dust?`

```text
Grounded cuisine answer:
Yakimochi is the strongest retrieved recipe from japanese cuisine. The retrieved document lists the ingredients described in the retrieved recipe. [D1] The knowledge graph states that YakimochiDish belongs to cuisine Japanese cuisine. [G1] The knowledge graph states that YakimochiDish has RDF type Dish. [G2] The knowledge graph states that YakimochiDish has label Yakimochi. [G3] The knowledge graph states that SongpyeonDish belongs to cuisine Korean cuisine. [G4]

Evidence:
[D1] document: Yakimochi
[G1] graph_fact: YakimochiDish belongsToCuisine Japanese cuisine
[G2] graph_fact: YakimochiDish type Dish
[G3] graph_fact: YakimochiDish label Yakimochi
[G4] graph_fact: SongpyeonDish belongsToCuisine Korean cuisine

Sources:
[S1] Yakimochi | recipe_id=imported_recipe_220 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S2] Songpyeon | recipe_id=imported_recipe_245 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
[S3] Maggi goreng | recipe_id=imported_recipe_298 | https://huggingface.co/datasets/worldcuisines/food-kb
     License: CC BY-SA 4.0
```
