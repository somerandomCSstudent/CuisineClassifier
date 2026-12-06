from __future__ import annotations

from cuisine_assistant.reasoning.models import (
    SemanticAtom,
    SemanticAtomType,
    SemanticRule,
)


def default_cuisine_rules() -> tuple[SemanticRule, ...]:
    """Returns built-in fallback rules for legacy bundle builders."""
    return (
        _ingredient_category_rule(
            rule_id="R1",
            name="Spice-based dish",
            ingredient_type_id="Spice",
            inferred_dish_type_id="SpiceBasedDish",
            description=(
                "Infers SpiceBasedDish for dishes "
                "containing a spice ingredient."
            ),
        ),
        _ingredient_category_rule(
            rule_id="R2",
            name="Meat-containing dish",
            ingredient_type_id="Meat",
            inferred_dish_type_id="MeatContainingDish",
            description=(
                "Infers MeatContainingDish for dishes "
                "containing a meat ingredient."
            ),
        ),
        _ingredient_category_rule(
            rule_id="R3",
            name="Dairy-containing dish",
            ingredient_type_id="DairyProduct",
            inferred_dish_type_id="DairyContainingDish",
            description=(
                "Infers DairyContainingDish for dishes "
                "containing a dairy product."
            ),
        ),
    )


def _ingredient_category_rule(
    rule_id: str,
    name: str,
    ingredient_type_id: str,
    inferred_dish_type_id: str,
    description: str,
) -> SemanticRule:
    """Creates one dish-category rule using generic semantic atoms."""
    return SemanticRule(
        rule_id=rule_id,
        name=name,
        body=(
            SemanticAtom(
                atom_type=SemanticAtomType.CLASS,
                predicate_id="Dish",
                arguments=("?dish",),
            ),
            SemanticAtom(
                atom_type=SemanticAtomType.OBJECT_PROPERTY,
                predicate_id="hasIngredient",
                arguments=(
                    "?dish",
                    "?ingredient",
                ),
            ),
            SemanticAtom(
                atom_type=SemanticAtomType.CLASS,
                predicate_id=ingredient_type_id,
                arguments=("?ingredient",),
            ),
        ),
        head=(
            SemanticAtom(
                atom_type=SemanticAtomType.CLASS,
                predicate_id=inferred_dish_type_id,
                arguments=("?dish",),
            ),
        ),
        description=description,
    )