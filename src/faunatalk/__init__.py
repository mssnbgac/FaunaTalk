"""FaunaTalk: multimodal agent for domestic animal behavioral interpretation.

Core guardrails enforced at the code level:
- species isolation (profiles are bound to a registered species)
- confidence transparency (ambiguous data yields uncertain output)
- clinical red-flag escalation (emergency locks the advisory)
- offline-first (all core paths run without network)
"""

__version__ = "0.1.0"
