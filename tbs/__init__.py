"""Think Before Speak: communicate concepts, not just words."""

from .concept import Concept, Relation, slugify
from .elicitation import elicit, ElicitationResult, Ambiguity
from .workspace import Workspace
from .composer import Composer, ConceptPacket, compose_from_text

__version__ = "0.2.0rc1"
__all__ = ["Concept", "Relation", "slugify", "elicit", "ElicitationResult", "Ambiguity",
           "Workspace", "Composer", "ConceptPacket", "compose_from_text"]
