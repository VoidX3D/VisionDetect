"""CLI entry point for VisionTrack AI."""

import sys
import argparse
from pathlib import Path


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(
        description="VisionTrack AI - Local real-time object detection and tracking"
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera index (default: 0)"
    )
    parser.add_argument(
        "--video",
        type=str,
        help="Path to video file (alternative to camera)"
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.5,
        help="Detection confidence threshold (0-1, default: 0.5)"
    )
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file"
    )
    
    args = parser.parse_args()
    
    try:
        from PySide6.QtWidgets import QApplication
        from .ui.main_window import MainWindow
        from .config import DetectionConfig
        
        # Create configuration
        config = DetectionConfig(
            camera_index=args.camera,
            confidence_threshold=args.confidence
        )
        
        if args.video:
            # Video file mode
            config.video_path = args.video
        
        # Create Qt application
        app = QApplication(sys.argv)
        app.setApplicationName("VisionTrack AI")
        
        # Create and show main window
        window = MainWindow(config)
        window.show()
        
        # Run application
        sys.exit(app.exec())
        
    except ImportError as e:
        print(f"Error: Missing dependency - {e}")
        print("Install dependencies with: pip install -e .")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
