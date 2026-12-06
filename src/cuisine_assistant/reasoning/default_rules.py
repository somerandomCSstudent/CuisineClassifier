from __future__ import annotations

from cuisine_assistant.reasoning.models import SemanticRule


def default_cuisine_rules() -> tuple[SemanticRule, ...]:
    """Returns the small deterministic SWRL-style cuisine rule set."""
    return (
        SemanticRule(
            rule_id="R1",
            name="Spice-based dish",
            ingredient_type_id="Spice",
            inferred_dish_type_id="SpiceBasedDish",
            expression=(
                "Dish(?dish) ^ hasIngredient(?dish, ?ingredient) ^ "
                "Spice(?ingredient) -> SpiceBasedDish(?dish)"
            ),
            description=(
                "Infers SpiceBasedDish for dishes containing an ingredient "
                "classified as Spice."
            ),
        ),
        SemanticRule(
            rule_id="R2",
            name="Meat-containing dish",
            ingredient_type_id="Meat",
            inferred_dish_type_id="MeatContainingDish",
            expression=(
                "Dish(?dish) ^ hasIngredient(?dish, ?ingredient) ^ "
                "Meat(?ingredient) -> MeatContainingDish(?dish)"
            ),
            description=(
                "Infers MeatContainingDish for dishes containing an ingredient "
                "classified as Meat."
            ),
        ),
        SemanticRule(
            rule_id="R3",
            name="Dairy-containing dish",
            ingredient_type_id="DairyProduct",
            inferred_dish_type_id="DairyContainingDish",
            expression=(
                "Dish(?dish) ^ hasIngredient(?dish, ?ingredient) ^ "
                "DairyProduct(?ingredient) -> DairyContainingDish(?dish)"
            ),
            description=(
                "Infers DairyContainingDish for dishes containing an ingredient "
                "classified as DairyProduct."
            ),
        ),
    )
