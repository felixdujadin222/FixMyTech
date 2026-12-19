"""Knowledge base matching engine."""

from src.knowledge_base.loader import load_knowledge_base
from src.knowledge_base.matcher import match_findings
from src.knowledge_base.models import AiFinding, FindingSeverity

__all__ = ["load_knowledge_base", "match_findings", "AiFinding", "FindingSeverity"]