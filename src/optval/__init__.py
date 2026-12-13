"""optval: validation of AI-generated MILP models (thesis prototype).

Layers are kept separate (AGENTS.md section 5):
- ``types``: structured records shared by all layers
- ``config``: YAML configuration
- ``families``: specifications, reference models, cost recomputation
- ``generators`` and ``pools``: seeded instance generation and pool separation
- ``mutants``: single-error mutants and negative controls
- ``interface`` and ``solver``: candidate contract, sandboxed execution, HiGHS wrapper, reference cache
- ``validators``: oracle and validators V0-V3
- ``report``: tables
"""

__version__ = "0.1.0"
