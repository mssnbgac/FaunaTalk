"""Canine species profile (MVP primary target).

Isolation contract: nothing in this package may be imported by other
species packages, and no other species package may be imported here.
"""

SPECIES_KEY = "canine"

# Layer-2 ethological vocabulary — canine only. See docs/taxonomy.md.
ETHOLOGICAL_STATES = [
    "playful_attention_seeking",
    "alert_territorial_vigilant",
    "anxious_fearful_phobic",
    "discomfort_acute_somatic_pain",
    "hungry_resource_seeking_restless",
    "resting_contentment",
]

MORPHOLOGY_BUCKETS = ["brachycephalic", "mesaticephalic", "dolichocephalic"]

# Audio classes for the first triage-classifier baseline.
VOCALIZATION_CLASSES = [
    "bark_alert",
    "bark_play",
    "whine",
    "howl",
    "growl",
    "silence_or_environment",
]
