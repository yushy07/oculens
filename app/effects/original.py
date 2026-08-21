"""
Original camera passthrough effect for baseline comparison.
"""

from __future__ import annotations

from app.effects.base import BaseEffect, EffectContext, FrameResult


class OriginalEffect(BaseEffect):
    """Returns the original camera frame without modification."""

    @property
    def name(self) -> str:
        return "Original"

    @property
    def description(self) -> str:
        return "Direct live camera passthrough baseline."

    def process(self, context: EffectContext) -> FrameResult:
        # Return frame as is (or copy if necessary)
        return FrameResult(image=context.frame)
