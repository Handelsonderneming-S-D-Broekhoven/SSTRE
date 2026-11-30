# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""REG2: shared layer of the SSTRE regression and performance validation (M1, owner directive #58).

Extends the REG suite and the POC-33 harness v2 instead of replacing them: a common run-result schema with
provenance, a versioned reference manifest, evidence-based thresholds (ADR-0010), staged check planning,
local image/temporal comparison, deterministic sequences and a local worker contract. Standard library only,
except reg2.imgcmp (numpy + Pillow, optional). Nothing here launches the game or touches the GPU.
"""
SCHEMA_VERSION = 1
__version__ = "0.1.0"
