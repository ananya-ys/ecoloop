"""Six-class, model-backed waste image classification for ECO-LOOP.

The default model is a community-published classifier fine-tuned on TrashNet.
Its published benchmark is not an ECO-LOOP evaluation and softmax scores are not
calibrated probabilities. Review predictions before using them operationally.
The model and dependencies load lazily so other API features can start without
network access to the model hub.
"""

from __future__ import annotations

from functools import lru_cache
from io import BytesIO
import os
from typing import Any

from PIL import Image, UnidentifiedImageError

from app.core.config import settings

CATEGORIES = ("paper", "cardboard", "plastic", "glass", "metal", "trash")
MODEL_LABELS = {"cardboard", "glass", "metal", "paper", "plastic", "trash"}
MAX_IMAGE_PIXELS = 25_000_000
MODEL_ID = os.getenv("WASTE_CLASSIFIER_MODEL", settings.waste_classifier_model)

SEGREGATION = {
    "paper": (
        "Dry recyclable",
        "Keep clean and dry; place in the paper recycling stream.",
    ),
    "cardboard": (
        "Dry recyclable",
        "Flatten, keep dry, and remove food contamination.",
    ),
    "plastic": (
        "Potentially recyclable",
        "Empty and rinse; confirm resin type and local facility acceptance.",
    ),
    "glass": (
        "Potentially recyclable",
        "Keep separate and handle carefully; confirm local facility acceptance.",
    ),
    "metal": (
        "Recyclable where accepted",
        "Empty and rinse; safely contain sharp edges.",
    ),
    "trash": (
        "Residual waste",
        "Keep separate from recyclables; check local disposal guidance.",
    ),
}


class ClassificationError(ValueError):
    """The uploaded file cannot safely be decoded as an image."""


@lru_cache(maxsize=1)
def _load_model() -> tuple[Any, Any, Any]:
    """Load the Hugging Face image processor and supervised classifier once."""
    try:
        import torch
        from transformers import AutoImageProcessor, AutoModelForImageClassification
    except ImportError as exc:
        raise RuntimeError(
            "Image-classification packages are unavailable. Rebuild the API using "
            "backend/requirements-ml.txt (the supplied Docker setup does this automatically)."
        ) from exc

    try:
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        processor = AutoImageProcessor.from_pretrained(MODEL_ID)
        model = AutoModelForImageClassification.from_pretrained(
            MODEL_ID,
            use_safetensors=True,
        )
        model.eval()
        labels = {
            int(index): str(label).strip().lower()
            for index, label in model.config.id2label.items()
        }
        if set(labels.values()) != MODEL_LABELS or len(labels) != 6:
            raise RuntimeError(
                f"Model '{MODEL_ID}' must expose exactly the six TrashNet labels: "
                f"{', '.join(sorted(MODEL_LABELS))}. Found: {sorted(labels.values())}."
            )
        return torch, processor, model
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(
            f"Could not load waste-classification model '{MODEL_ID}'. The first use "
            "requires internet access to download its files and sufficient RAM/disk. "
            "Retry after checking connectivity. Other ECO-LOOP features remain available."
        ) from exc


def _decode_image(data: bytes) -> Image.Image:
    if not data:
        raise ClassificationError("The uploaded image is empty.")

    try:
        with Image.open(BytesIO(data)) as probe:
            if probe.format not in {"JPEG", "PNG", "WEBP"}:
                raise ClassificationError("Use a valid JPEG, PNG, or WebP image.")
            width, height = probe.size
            if width <= 0 or height <= 0:
                raise ClassificationError("The uploaded image has invalid dimensions.")
            if width * height > MAX_IMAGE_PIXELS:
                raise ClassificationError(
                    "Image is too large to process safely (over 25 megapixels)."
                )
            probe.verify()

        with Image.open(BytesIO(data)) as image:
            image = image.convert("RGB")
            image.thumbnail((1200, 1200))
            return image.copy()
    except ClassificationError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ) as exc:
        raise ClassificationError(
            "The uploaded file is not a valid readable image. Use a JPEG, PNG, or WebP file."
        ) from exc


def classify_image(data: bytes) -> dict[str, Any]:
    """Predict a TrashNet class, then attach ECO-LOOP segregation guidance."""
    image = _decode_image(data)
    torch, processor, model = _load_model()
    labels = {
        int(index): str(label).strip().lower()
        for index, label in model.config.id2label.items()
    }

    inputs = processor(images=image, return_tensors="pt")
    with torch.inference_mode():
        outputs = model(**inputs)
        probabilities = torch.softmax(outputs.logits, dim=-1)[0].detach().cpu().tolist()

    scores = {labels[index]: float(probability) for index, probability in enumerate(probabilities)}
    if set(scores) != MODEL_LABELS or not all(
        0.0 <= score <= 1.0 for score in scores.values()
    ):
        raise RuntimeError("The image model returned unexpected classes or scores.")

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    category, score = ranked[0]
    margin = score - ranked[1][1]
    if score < 0.45 or margin < 0.10:
        quality_note = (
            "The model score or separation from the next category is low. Manually "
            "verify the material before acting. Scores are softmax outputs, not calibrated probabilities."
        )
    else:
        quality_note = (
            "Prediction from a six-class model fine-tuned on TrashNet. Its published benchmark "
            "has not been independently reproduced by ECO-LOOP, and softmax scores are not "
            "calibrated probabilities. Verify before operational use."
        )

    segregation_type, instructions = SEGREGATION[category]
    return {
        "category": category,
        "confidence": round(score, 4),
        "model_version": f"trashnet-classifier:{MODEL_ID}",
        "quality_note": quality_note,
        "segregation_type": segregation_type,
        "segregation_instructions": instructions,
        "category_scores": {key: round(scores[key], 4) for key in CATEGORIES},
        "prediction_status": "review_recommended",
    }
