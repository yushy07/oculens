"""
Particle System and Object Pool for Phase 9 Spatial Effects.
Provides bounded preallocated particle pools, deterministic RNG support,
emission mode controllers, velocity damping, and real-time alpha rendering.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple

import cv2
import numpy as np

from app.interaction.interaction_geometry import VirtualQuad


class ParticleEmissionMode(Enum):
    """Emission source regions on portal geometry."""
    PORTAL_BORDER = "Portal Border"
    PORTAL_CENTER = "Portal Center"
    PORTAL_SURFACE = "Portal Surface"
    DIRECTIONAL = "Directional"


@dataclass
class Particle:
    """Represents a single active or recycled particle in the pool."""
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    lifetime: float = 1.0
    age: float = 0.0
    size: float = 3.0
    opacity: float = 1.0
    color: Tuple[int, int, int] = (0, 210, 255)
    active: bool = False

    def reset(self) -> None:
        self.active = False
        self.age = 0.0
        self.opacity = 0.0


class ParticlePool:
    """
    Fixed-capacity reusable particle pool with zero per-frame heap allocations.
    """

    def __init__(self, max_particles: int = 150, seed: Optional[int] = None) -> None:
        self.max_particles = max(1, max_particles)
        self._rng = random.Random(seed)
        self._pool: List[Particle] = [Particle() for _ in range(self.max_particles)]

    @property
    def active_count(self) -> int:
        """Returns the number of currently active particles."""
        return sum(1 for p in self._pool if p.active)

    def seed(self, seed: Optional[int]) -> None:
        """Seeds internal random generator for deterministic testing."""
        self._rng.seed(seed)

    def reset(self) -> None:
        """Deactivates all particles in the pool."""
        for p in self._pool:
            p.reset()

    def set_max_particles(self, max_particles: int) -> None:
        """Adjusts particle pool capacity (e.g. for adaptive quality levels)."""
        new_max = max(1, max_particles)
        if new_max > len(self._pool):
            self._pool.extend([Particle() for _ in range(new_max - len(self._pool))])
        elif new_max < len(self._pool):
            for p in self._pool[new_max:]:
                p.reset()
            self._pool = self._pool[:new_max]
        self.max_particles = new_max

    def _acquire_particle(self) -> Optional[Particle]:
        """Finds the first inactive particle or recycles the oldest active particle."""
        for p in self._pool:
            if not p.active:
                return p
        # If pool is full, recycle the oldest particle
        oldest = max(self._pool, key=lambda p: p.age)
        oldest.reset()
        return oldest

    def emit(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        lifetime: float = 1.0,
        size: float = 3.0,
        color: Tuple[int, int, int] = (0, 210, 255),
        opacity: float = 1.0,
    ) -> Optional[Particle]:
        """Emits a single particle from specified coordinates."""
        p = self._acquire_particle()
        if p is None:
            return None
        p.x = x
        p.y = y
        p.vx = vx
        p.vy = vy
        p.lifetime = max(0.05, lifetime)
        p.age = 0.0
        p.size = max(1.0, size)
        p.color = color
        p.opacity = max(0.0, min(1.0, opacity))
        p.active = True
        return p

    def emit_from_quad(
        self,
        quad: VirtualQuad,
        mode: ParticleEmissionMode = ParticleEmissionMode.PORTAL_BORDER,
        count: int = 5,
        interaction_intensity: float = 0.5,
        base_velocity: Tuple[float, float] = (0.0, 0.0),
        color: Tuple[int, int, int] = (0, 210, 255),
    ) -> int:
        """
        Emits particles from quad geometry according to emission mode and interaction intensity.
        Returns the number of particles successfully spawned.
        """
        pts = quad.points
        if len(pts) < 4:
            return 0

        spawned = 0
        speed_scale = 0.05 + 0.15 * interaction_intensity

        for _ in range(count):
            if mode == ParticleEmissionMode.PORTAL_BORDER:
                # Pick a random edge (0->1, 1->2, 2->3, 3->0)
                edge_idx = self._rng.randint(0, 3)
                p_start = pts[edge_idx]
                p_end = pts[(edge_idx + 1) % 4]
                t = self._rng.random()
                x = p_start[0] + t * (p_end[0] - p_start[0])
                y = p_start[1] + t * (p_end[1] - p_start[1])

                # Normal outward velocity vector + base velocity
                dx = p_end[0] - p_start[0]
                dy = p_end[1] - p_start[1]
                edge_len = math.hypot(dx, dy)
                if edge_len > 1e-4:
                    nx = -dy / edge_len
                    ny = dx / edge_len
                else:
                    nx, ny = 0.0, 0.0

                rand_spread = (self._rng.random() - 0.5) * 0.04
                vx = nx * speed_scale + base_velocity[0] * 0.2 + rand_spread
                vy = ny * speed_scale + base_velocity[1] * 0.2 + rand_spread

            elif mode == ParticleEmissionMode.PORTAL_CENTER:
                cx = sum(p[0] for p in pts) * 0.25
                cy = sum(p[1] for p in pts) * 0.25
                angle = self._rng.uniform(0, 2 * math.pi)
                spd = speed_scale * self._rng.uniform(0.5, 1.2)
                vx = math.cos(angle) * spd + base_velocity[0] * 0.2
                vy = math.sin(angle) * spd + base_velocity[1] * 0.2
                x = cx + (self._rng.random() - 0.5) * 0.02
                y = cy + (self._rng.random() - 0.5) * 0.02

            elif mode == ParticleEmissionMode.PORTAL_SURFACE:
                # Random point inside quad via bilinear interpolation
                u = self._rng.random()
                v = self._rng.random()
                top_x = pts[0][0] + u * (pts[1][0] - pts[0][0])
                top_y = pts[0][1] + u * (pts[1][1] - pts[0][1])
                bot_x = pts[3][0] + u * (pts[2][0] - pts[3][0])
                bot_y = pts[3][1] + u * (pts[2][1] - pts[3][1])
                x = top_x + v * (bot_x - top_x)
                y = top_y + v * (bot_y - top_y)

                angle = self._rng.uniform(0, 2 * math.pi)
                spd = speed_scale * 0.5
                vx = math.cos(angle) * spd + base_velocity[0] * 0.1
                vy = math.sin(angle) * spd + base_velocity[1] * 0.1

            else:  # DIRECTIONAL
                cx = sum(p[0] for p in pts) * 0.25
                cy = sum(p[1] for p in pts) * 0.25
                x = cx + (self._rng.random() - 0.5) * 0.05
                y = cy + (self._rng.random() - 0.5) * 0.05
                vx = base_velocity[0] * 0.4 + (self._rng.random() - 0.5) * 0.02
                vy = base_velocity[1] * 0.4 + (self._rng.random() - 0.5) * 0.02

            lifetime = self._rng.uniform(0.6, 1.4)
            size = self._rng.uniform(2.5, 5.0) + interaction_intensity * 2.0
            p = self.emit(x, y, vx, vy, lifetime=lifetime, size=size, color=color, opacity=1.0)
            if p is not None:
                spawned += 1

        return spawned

    def update(self, dt: float = 0.016, damping: float = 0.96) -> None:
        """
        Advances particle simulation step: updates positions, ages, and opacities.
        """
        for p in self._pool:
            if not p.active:
                continue
            p.age += dt
            if p.age >= p.lifetime:
                p.reset()
                continue

            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= damping
            p.vy *= damping

            # Linear opacity fade over lifetime
            p.opacity = max(0.0, 1.0 - (p.age / p.lifetime))

    def draw(self, frame: np.ndarray, global_opacity: float = 1.0) -> np.ndarray:
        """
        Renders active particles with soft glow onto the frame.
        """
        if global_opacity <= 0.01:
            return frame

        fh, fw = frame.shape[:2]
        out = frame.copy()

        # Render pass
        for p in self._pool:
            if not p.active or p.opacity <= 0.01:
                continue

            px = int(round(p.x * fw))
            py = int(round(p.y * fh))

            if px < -20 or px >= fw + 20 or py < -20 or py >= fh + 20:
                continue

            alpha = min(1.0, p.opacity * global_opacity)
            rad = int(round(p.size))

            if alpha >= 0.9:
                cv2.circle(out, (px, py), rad, p.color, -1, cv2.LINE_AA)
            else:
                # Soft alpha circle
                overlay = out.copy()
                cv2.circle(overlay, (px, py), rad, p.color, -1, cv2.LINE_AA)
                out = cv2.addWeighted(overlay, alpha, out, 1.0 - alpha, 0)

        return out
