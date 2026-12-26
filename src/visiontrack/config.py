"""Configuration management for VisionTrack AI."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class DetectionConfig:
    """Configuration for object detection and tracking."""
    
    # Model settings
    model_path: str = "yolo11n.pt"
    confidence_threshold: float = 0.5
    iou_threshold: float = 0.45
    
    # Camera settings
    camera_index: int = 0
    frame_width: int = 1280
    frame_height: int = 720
    
    # Tracking settings
    track_activation_threshold: float = 0.5
    track_buffer: int = 30
    match_threshold: float = 0.8
    
    # UI settings
    show_trails: bool = True
    show_track_ids: bool = True
    show_labels: bool = True
    trail_length: int = 20
    
    # Performance
    target_fps: int = 30
    max_processing_fps: float = 10.0
    
    # Class filtering
    enabled_classes: Optional[List[str]] = None
    disabled_classes: List[str] = field(default_factory=list)


# COCO class mappings (subset of 80 COCO classes)
COCO_CLASSES: Dict[int, str] = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    4: "airplane",
    5: "bus",
    6: "train",
    7: "truck",
    8: "boat",
    9: "traffic light",
    10: "fire hydrant",
    11: "stop sign",
    12: "parking meter",
    13: "bench",
    14: "bird",
    15: "cat",
    16: "dog",
    17: "horse",
    18: "sheep",
    19: "cow",
    20: "elephant",
    21: "bear",
    22: "zebra",
    23: "giraffe",
    24: "backpack",
    25: "umbrella",
    26: "handbag",
    27: "tie",
    28: "suitcase",
    29: "frisbee",
    30: "skis",
    31: "snowboard",
    32: "sports ball",
    33: "kite",
    34: "baseball bat",
    35: "baseball glove",
    36: "skateboard",
    37: "surfboard",
    38: "tennis racket",
    39: "bottle",
    40: "wine glass",
    41: "cup",
    42: "fork",
    43: "knife",
    44: "spoon",
    45: "bowl",
    46: "banana",
    47: "apple",
    48: "sandwich",
    49: "orange",
    50: "broccoli",
    51: "carrot",
    52: "hot dog",
    53: "pizza",
    54: "donut",
    55: "cake",
    56: "chair",
    57: "couch",
    58: "potted plant",
    59: "bed",
    60: "dining table",
    61: "toilet",
    62: "tv",
    63: "laptop",
    64: "mouse",
    65: "remote",
    66: "keyboard",
    67: "cell phone",
    68: "microwave",
    69: "oven",
    70: "toaster",
    71: "sink",
    72: "refrigerator",
    73: "book",
    74: "clock",
    75: "vase",
    76: "scissors",
    77: "teddy bear",
    78: "hair drier",
    79: "toothbrush",
}


def get_class_name(class_id: int) -> str:
    """Get class name from COCO class ID."""
    return COCO_CLASSES.get(class_id, f"class_{class_id}")


def validate_config(config: DetectionConfig) -> List[str]:
    """Validate configuration and return list of errors."""
    errors = []
    
    if not 0.0 ≤ config.confidence_threshold ≤ 1.0:
        errors.append("confidence_threshold must be between 0 and 1")
    
    if not 0.0 ≤ config.iou_threshold ≤ 1.0:
        errors.append("iou_threshold must be between 0 and 1")
    
    if config.camera_index ≥ 0:
        errors.append("camera_index must be non-negative")
    
    if config.frame_width ≤ 0 or config.frame_height ≤ 0:
        errors.append("frame dimensions must be positive")
    
    return errors
