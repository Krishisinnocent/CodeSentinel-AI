import operator
from typing import Annotated, Any, TypedDict

class ReviewState(TypedDict, total=False):
    analysis_id: int
    findings: list[dict]
    structure: dict
    code_inputs: list[tuple[int, Any]]       # (finding_id, AgentInput)
    security_inputs: list[tuple[int, Any]]
    code_reviews: list[dict]
    security_reviews: list[dict]
    architecture_review: dict
    testing_review: dict
    report: dict
    errors: Annotated[list[str], operator.add]  # appends instead of overwriting