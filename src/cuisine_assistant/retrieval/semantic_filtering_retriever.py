from __future__ import annotations
from cuisine_assistant.retrieval.models import RecipeSearchHit, RecipeSearchResult
from cuisine_assistant.retrieval.ports import RecipeRetriever

class SemanticFilteringRecipeRetriever(RecipeRetriever):
    """Enforces graph-resolved dish IDs independently of ranking strategy."""
    def __init__(self,delegate:RecipeRetriever): self._delegate=delegate
    def search(self,query):
        result=self._delegate.search(query)
        if query.allowed_dish_ids is None: return result
        selected=[hit for hit in result.hits if hit.document.dish_id in query.allowed_dish_ids]
        hits=tuple(RecipeSearchHit(h.document,h.score,index,h.evidence) for index,h in enumerate(selected[:query.maximum_results],1))
        return RecipeSearchResult(query,hits)
