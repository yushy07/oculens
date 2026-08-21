"""
Effect Engine and concrete visual transformations for Oculens.
"""

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.effects.color_map import ColorMapEffect
from app.effects.edges import EdgeEffect
from app.effects.engine import EffectEngine
from app.effects.grayscale import GrayscaleEffect
from app.effects.hand_portal import HandPortalEffect
from app.effects.original import OriginalEffect
from app.effects.portal_effects import (
    ColorMapPortalEffect,
    EdgePortalEffect,
    GrayscalePortalEffect,
    OriginalPortalEffect,
    PortalAdapterEffect,
    SignaturePortalEffect,
)
from app.effects.region_effect import RegionEffect
from app.effects.signature_effect import SignatureEffect

__all__ = [
    "BaseEffect",
    "EffectContext",
    "EffectParameter",
    "FrameResult",
    "ColorMapEffect",
    "EdgeEffect",
    "EffectEngine",
    "GrayscaleEffect",
    "HandPortalEffect",
    "OriginalEffect",
    "RegionEffect",
    "SignatureEffect",
    "PortalAdapterEffect",
    "OriginalPortalEffect",
    "GrayscalePortalEffect",
    "ColorMapPortalEffect",
    "EdgePortalEffect",
    "SignaturePortalEffect",
]
