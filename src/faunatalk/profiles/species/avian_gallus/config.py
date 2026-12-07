"""Poultry (Gallus gallus domesticus) species profile (farm track).

Isolation contract: nothing in this package may be imported by other
species packages, and no other species package may be imported here.
"""

SPECIES_KEY = "avian_gallus"

ETHOLOGICAL_STATES = [
    "contentment_food_calling",
    "alarm_predator_response",
    "distress_fear",
    "heat_stress",
    "laying_associated",
]

VOCALIZATION_CLASSES = [
    "contentment_cluck",
    "food_call",
    "alarm_call",
    "distress_peep",
    "silence_or_environment",
]

BARN_SNR_FLOOR_DB = -5.0
