"""
Tests for interaction state, hand presence, gesture state enums, and interaction context.
"""

from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.interaction_state import (
    GestureState,
    HandPresence,
    InteractionContext,
    InteractionState,
)
from app.interaction.interaction_geometry import VirtualQuad


def test_interaction_state_no_hands():
    state = InteractionState()
    assert state.hand_presence == HandPresence.NO_HAND
    assert state.gesture == GestureState.NONE
    assert len(state.hands) == 0
    assert state.active_hand_id is None
    assert state.confidence == 0.0


def test_interaction_state_from_observations_single_hand():
    lm = HandLandmarks(points=[Landmark(x=0.5, y=0.5)])
    obs = HandObservation(id=1, handedness="Right", confidence=0.85, landmarks=lm, timestamp=10.0)
    state = InteractionState.from_observations(hands=[obs], timestamp=10.0)

    assert state.hand_presence == HandPresence.ONE_HAND
    assert len(state.hands) == 1
    assert state.confidence == 0.85
    assert state.timestamp == 10.0


def test_interaction_state_from_observations_two_hands():
    obs1 = HandObservation(id=1, handedness="Left", confidence=0.9, timestamp=12.0)
    obs2 = HandObservation(id=2, handedness="Right", confidence=0.7, timestamp=12.0)
    state = InteractionState.from_observations(
        hands=[obs1, obs2],
        gesture=GestureState.TWO_HAND_INTERACTION,
        timestamp=12.0,
    )

    assert state.hand_presence == HandPresence.TWO_HANDS
    assert state.gesture == GestureState.TWO_HAND_INTERACTION
    assert len(state.hands) == 2
    assert state.confidence == 0.8  # Average of 0.9 and 0.7
    assert state.timestamp == 12.0


def test_interaction_context():
    state = InteractionState(hand_presence=HandPresence.ONE_HAND, confidence=0.95, timestamp=1.5)
    quad = VirtualQuad(p0=(0.1, 0.1), p1=(0.5, 0.1), p2=(0.5, 0.5), p3=(0.1, 0.5))
    ctx = InteractionContext(state=state, geometry=quad, timestamp=1.5)

    assert ctx.state.confidence == 0.95
    assert ctx.geometry is not None
    assert ctx.geometry.p0 == (0.1, 0.1)
    assert ctx.timestamp == 1.5
