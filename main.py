"""
Oculens — Local-First Real-Time Computer-Vision Desktop Application & Visual Laboratory.
Entry point.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.core.application import ApplicationController
from app.ui.main_window import MainWindow


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Oculens — Real-Time Computer Vision Desktop Laboratory"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default_config.json",
        help="Path to configuration JSON file (default: config/default_config.json)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable technical debug overlay HUD on startup",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose debug logging to console",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    setup_logging(args.verbose)

    # Initialize PySide6 Desktop Application
    app = QApplication(sys.argv)
    app.setApplicationName("Oculens")
    app.setOrganizationName("Oculens Lab")

    # Initialize Controller and Window
    config_path = Path(args.config)
    controller = ApplicationController(config_path=config_path)

    if args.debug:
        controller.set_debug_enabled(True)

    window = MainWindow(controller=controller)
    window.show()

    # Start camera pipeline
    window.start_pipeline()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
