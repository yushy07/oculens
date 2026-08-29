"""Fast, camera-friendly filters used by the gesture-first showcase."""

from __future__ import annotations

from typing import List

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.effects.portal_effects import PortalAdapterEffect


SHOWCASE_EFFECT_NAMES = [
    "Portal Original",
    "Portal Beauty Glow",
    "Portal Golden Hour",
    "Portal Rose Blush",
    "Portal Dream Bloom",
    "Portal Cyber Glasses",
    "Portal Sparkle",
    "Portal Invert",
    "Portal Sketch",
    "Portal Soft Blur",
    "Portal Thermal",
    "Portal Pixelate",
    "Portal Posterize",
    "Portal High Contrast Mono",
    "Portal Film Grain",
    "Portal Cinematic",
]


class ShowcaseFilter(BaseEffect):
    """Small stateless image filter designed for real-time portal rendering."""

    def __init__(self, name: str, mode: str) -> None:
        self._name = name
        self.mode = mode
        self._vignette_cache: dict[tuple[int, int], np.ndarray] = {}

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return f"Real-time {self.mode.replace('_', ' ')} showcase filter."

    def process(self, context: EffectContext) -> FrameResult:
        frame = context.frame
        mode = self.mode

        def half_res_working(source: np.ndarray) -> tuple[np.ndarray, bool]:
            height, width = source.shape[:2]
            use_half = width * height > 120_000
            if not use_half:
                return source, False
            return cv2.resize(
                source,
                (max(1, width // 2), max(1, height // 2)),
                interpolation=cv2.INTER_AREA,
            ), True

        def restore_size(source: np.ndarray, was_halved: bool) -> np.ndarray:
            if not was_halved:
                return source
            return cv2.resize(source, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)

        def face_landmarks() -> tuple[tuple[int, int], ...]:
            target = context.target
            return tuple(target.face_landmarks) if target is not None else ()

        if mode == "original":
            out = frame.copy()
        elif mode == "beauty_glow":
            working, halved = half_res_working(frame)
            smooth = cv2.GaussianBlur(working, (0, 0), 2.4)
            polished = cv2.addWeighted(working, 0.46, smooth, 0.54, 7)
            out = restore_size(polished, halved)
        elif mode == "golden_hour":
            working, halved = half_res_working(frame)
            graded = working.astype(np.float32)
            graded[:, :, 0] *= 0.88
            graded[:, :, 1] *= 1.03
            graded[:, :, 2] *= 1.14
            warm = np.clip(graded + 5.0, 0, 255).astype(np.uint8)
            glow = cv2.GaussianBlur(warm, (0, 0), 5.0)
            out = restore_size(cv2.addWeighted(warm, 0.88, glow, 0.16, 0), halved)
        elif mode == "rose_blush":
            working, halved = half_res_working(frame)
            smooth = cv2.bilateralFilter(working, 5, 30, 30)
            out = restore_size(cv2.addWeighted(working, 0.48, smooth, 0.52, 5), halved)
            landmarks = face_landmarks()
            if len(landmarks) >= 5:
                eye_a, eye_b, _, mouth_a, mouth_b = landmarks[:5]
                left_eye, right_eye = sorted((eye_a, eye_b), key=lambda point: point[0])
                left_mouth, right_mouth = sorted((mouth_a, mouth_b), key=lambda point: point[0])
                eye_distance = max(12.0, float(np.hypot(right_eye[0] - left_eye[0], right_eye[1] - left_eye[1])))
                cheeks = (
                    (int(left_eye[0] * 0.42 + left_mouth[0] * 0.58), int(left_eye[1] * 0.40 + left_mouth[1] * 0.60)),
                    (int(right_eye[0] * 0.42 + right_mouth[0] * 0.58), int(right_eye[1] * 0.40 + right_mouth[1] * 0.60)),
                )
                blush = np.zeros_like(out)
                radius = max(5, int(eye_distance * 0.15))
                for center in cheeks:
                    cv2.ellipse(blush, center, (radius, max(3, radius // 2)), 0, 0, 360, (105, 105, 255), -1, cv2.LINE_AA)
                blush = cv2.GaussianBlur(blush, (0, 0), max(3.0, radius * 0.55))
                out = cv2.addWeighted(out, 1.0, blush, 0.42, 0)
        elif mode == "dream_bloom":
            working, halved = half_res_working(frame)
            bloom = cv2.GaussianBlur(working, (0, 0), 5.5)
            dreamy = cv2.addWeighted(working, 0.80, bloom, 0.28, 8)
            hsv = cv2.cvtColor(dreamy, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(np.float32) * 0.88, 0, 255).astype(np.uint8)
            out = restore_size(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), halved)
        elif mode == "cyber_glasses":
            out = cv2.convertScaleAbs(frame, alpha=1.03, beta=-3)
            landmarks = face_landmarks()
            if len(landmarks) >= 2:
                eye_a, eye_b = landmarks[:2]
                left_eye, right_eye = sorted((eye_a, eye_b), key=lambda point: point[0])
                distance = max(16.0, float(np.hypot(right_eye[0] - left_eye[0], right_eye[1] - left_eye[1])))
                radius_x = max(8, int(distance * 0.24))
                radius_y = max(5, int(radius_x * 0.56))
                overlay = out.copy()
                for center, color in ((left_eye, (255, 220, 40)), (right_eye, (210, 70, 255))):
                    center_px = (int(center[0]), int(center[1]))
                    cv2.ellipse(overlay, center_px, (radius_x, radius_y), 0, 0, 360, color, 3, cv2.LINE_AA)
                cv2.line(overlay, (int(left_eye[0] + radius_x), int(left_eye[1])), (int(right_eye[0] - radius_x), int(right_eye[1])), (245, 245, 245), 2, cv2.LINE_AA)
                out = cv2.addWeighted(out, 0.78, overlay, 0.22, 0)
        elif mode == "sparkle":
            out = cv2.convertScaleAbs(frame, alpha=1.04, beta=5)
            target = context.target
            if target is not None:
                x, y, width, height = target.bounds
                seed = int(context.timestamp * 8.0) + target.id * 97
            else:
                height, width = frame.shape[:2]
                x, y = width // 4, height // 5
                width, height = width // 2, height * 3 // 5
                seed = int(context.timestamp * 8.0)
            rng = np.random.default_rng(seed & 0xFFFFFFFF)
            overlay = out.copy()
            low_x = max(0, min(out.shape[1] - 1, x))
            high_x = max(low_x + 1, min(out.shape[1], x + max(2, width)))
            low_y = max(0, min(out.shape[0] - 1, y))
            high_y = max(low_y + 1, min(out.shape[0], y + max(2, height)))
            for _ in range(12):
                px = int(rng.integers(low_x, high_x))
                py = int(rng.integers(low_y, high_y))
                arm = int(rng.integers(3, 8))
                color = (255, 245, 220)
                cv2.line(overlay, (px - arm, py), (px + arm, py), color, 1, cv2.LINE_AA)
                cv2.line(overlay, (px, py - arm), (px, py + arm), color, 1, cv2.LINE_AA)
                cv2.circle(overlay, (px, py), 1, (255, 255, 255), -1, cv2.LINE_AA)
            out = cv2.addWeighted(out, 0.72, overlay, 0.28, 0)
        elif mode == "invert":
            out = cv2.bitwise_not(frame)
        elif mode == "sketch":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            inverted = cv2.bitwise_not(gray)
            blurred = cv2.GaussianBlur(inverted, (0, 0), 7.0)
            pencil = cv2.divide(gray, cv2.bitwise_not(blurred), scale=245.0)
            pencil = cv2.convertScaleAbs(pencil, alpha=1.08, beta=-5)
            out = cv2.cvtColor(pencil, cv2.COLOR_GRAY2BGR)
        elif mode == "soft_blur":
            softened = cv2.GaussianBlur(frame, (0, 0), 5.0)
            out = cv2.addWeighted(frame, 0.42, softened, 0.58, 4)
        elif mode == "thermal":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            contrast = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8)).apply(gray)
            out = cv2.applyColorMap(contrast, cv2.COLORMAP_TURBO)
        elif mode == "pixelate":
            height, width = frame.shape[:2]
            small = cv2.resize(frame, (max(12, width // 18), max(8, height // 18)), interpolation=cv2.INTER_LINEAR)
            out = cv2.resize(small, (width, height), interpolation=cv2.INTER_NEAREST)
        elif mode == "posterize":
            poster = frame & np.uint8(0xE0)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.convertScaleAbs(cv2.Laplacian(gray, cv2.CV_16S, ksize=3))
            poster[edges > 72] = (25, 25, 25)
            out = poster
        elif mode == "high_contrast_mono":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
            mono = cv2.convertScaleAbs(clahe.apply(gray), alpha=1.12, beta=-10)
            out = cv2.cvtColor(mono, cv2.COLOR_GRAY2BGR)
        elif mode == "film_grain":
            height, width = frame.shape[:2]
            use_half_resolution = width * height > 120_000
            working = (
                cv2.resize(frame, (max(1, width // 2), max(1, height // 2)), interpolation=cv2.INTER_AREA)
                if use_half_resolution
                else frame
            )
            base = working.astype(np.int16)
            seed = int(context.timestamp * 1000.0) & 0xFFFFFFFF
            noise = np.random.default_rng(seed).integers(-12, 13, working.shape[:2], dtype=np.int16)
            grain = noise[:, :, None]
            grain_frame = np.clip(base + grain, 0, 255).astype(np.uint8)
            grain_frame[:, :, 2] = np.clip(grain_frame[:, :, 2].astype(np.int16) + 4, 0, 255).astype(np.uint8)
            out = (
                cv2.resize(grain_frame, (width, height), interpolation=cv2.INTER_LINEAR)
                if use_half_resolution
                else grain_frame
            )
        elif mode == "cinematic":
            height, width = frame.shape[:2]
            use_half_resolution = width * height > 120_000
            working = (
                cv2.resize(frame, (max(1, width // 2), max(1, height // 2)), interpolation=cv2.INTER_AREA)
                if use_half_resolution
                else frame
            )
            graded = working.astype(np.float32)
            graded[:, :, 0] *= 1.10
            graded[:, :, 1] *= 0.98
            graded[:, :, 2] *= 1.04
            luminance = cv2.cvtColor(working, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
            graded[:, :, 2] += np.clip((luminance - 0.50) * 16.0, -8.0, 8.0)
            work_height, work_width = working.shape[:2]
            cache_key = (work_width, work_height)
            vignette = self._vignette_cache.get(cache_key)
            if vignette is None:
                x_kernel = cv2.getGaussianKernel(work_width, max(1.0, work_width * 0.42))
                y_kernel = cv2.getGaussianKernel(work_height, max(1.0, work_height * 0.42))
                vignette = y_kernel @ x_kernel.T
                vignette /= max(float(vignette.max()), 1e-6)
                vignette = (0.55 + 0.45 * vignette).astype(np.float32)
                self._vignette_cache[cache_key] = vignette
            cinematic = np.clip(graded * vignette[:, :, None], 0, 255).astype(np.uint8)
            out = (
                cv2.resize(cinematic, (width, height), interpolation=cv2.INTER_LINEAR)
                if use_half_resolution
                else cinematic
            )
        else:
            out = frame.copy()

        return FrameResult(image=out, metadata={"showcase_filter": mode})


class ShowcasePortalEffect(PortalAdapterEffect):
    """Maps one curated showcase filter into the tracked hand portal."""

    def __init__(self, name: str, mode: str) -> None:
        super().__init__(
            name=name,
            description=f"{name.removeprefix('Portal ')} inside the hand-controlled portal.",
            delegate=ShowcaseFilter(name=f"{name} Source", mode=mode),
        )
        self.show_corner_indicators = False
        self.process_source_crop = True

    def get_parameters(self) -> List[EffectParameter]:
        params = super().get_parameters()
        for param in params:
            if param.name == "border_style":
                param.default = "Neutral"
                param.current_value = "Neutral"
                if param.options is not None and "Neutral" not in param.options:
                    param.options = ["Neutral", *param.options]
            elif param.name == "glow_intensity":
                param.default = 0.28
                param.current_value = 0.28
            elif param.name == "feather_radius":
                param.default = 2
                param.current_value = 2
        return params


def build_showcase_effects() -> List[ShowcasePortalEffect]:
    modes = [
        "original", "beauty_glow", "golden_hour", "rose_blush", "dream_bloom",
        "cyber_glasses", "sparkle", "invert", "sketch", "soft_blur", "thermal",
        "pixelate", "posterize", "high_contrast_mono", "film_grain", "cinematic",
    ]
    return [ShowcasePortalEffect(name, mode) for name, mode in zip(SHOWCASE_EFFECT_NAMES, modes)]
