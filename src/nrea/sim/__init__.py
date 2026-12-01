"""Notification simulator (deliverable D10).

It replays the reconstructed rules in ``findings/sim/rules.yaml`` over a synthetic user's timeline
and returns every notification and ask that would fire, each with the confidence label and the
evidence ids of the rule behind it. A simulated event is never evidence.
"""
