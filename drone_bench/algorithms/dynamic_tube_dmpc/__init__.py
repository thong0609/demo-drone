"""2D adaptation of Dai, Liao, Chen (Drones 2026, 10(3), 177): dynamic tube DMPC.

Self-implemented from the paper text; parameters the paper does not publish are
explicit configuration choices. See docs/experiments/dynamic_tube_dmpc/IMPLEMENTATION.md.
Unlike the rest of drone_bench, this module uses numpy (QP assembly and solver).
"""
