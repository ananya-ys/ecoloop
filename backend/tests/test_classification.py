from io import BytesIO
from PIL import Image


def test_classification_rejects_non_image(client, auth_headers):
    r = client.post(
        "/api/v1/classification",
        headers=auth_headers,
        files={"file": ("not-image.jpg", b"not an image", "image/jpeg")},
    )
    assert r.status_code == 422, r.text


def test_classification_endpoint_saves_record_and_returns_expected_fields(
    client, auth_headers, monkeypatch
):
    # Endpoint contract test: avoid a remote model download during automated tests.
    from app.api import routes

    def fake_classify_image(_data):
        return {
            "category": "cardboard",
            "confidence": 0.71,
            "model_version": "test-model-v1",
            "quality_note": "Test prediction; not a real model result.",
            "segregation_type": "Dry recyclable",
            "segregation_instructions": "Flatten and keep dry.",
            "category_scores": {"cardboard": 0.71},
        }

    monkeypatch.setattr(routes, "classify_image", fake_classify_image)
    image = Image.new("RGB", (16, 16), (150, 105, 70))
    buf = BytesIO()
    image.save(buf, format="PNG")
    response = client.post(
        "/api/v1/classification?scope=test&quantity_kg=2",
        headers=auth_headers,
        files={"file": ("cardboard.png", buf.getvalue(), "image/png")},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["category"] == "cardboard"
    assert data["model_version"] == "test-model-v1"
    assert data["segregation_instructions"] == "Flatten and keep dry."
    assert data["waste_record_id"] > 0


def test_model_unavailable_returns_service_error_without_crashing_api(client, auth_headers, monkeypatch):
    from app.api import routes
    image = Image.new('RGB', (8, 8), (140, 90, 60))
    buffer = BytesIO()
    image.save(buffer, format='PNG')

    def unavailable(_data):
        raise RuntimeError('Model unavailable in test')

    monkeypatch.setattr(routes, 'classify_image', unavailable)
    response = client.post(
        '/api/v1/classification?scope=test&quantity_kg=1',
        headers=auth_headers,
        files={'file': ('test.png', buffer.getvalue(), 'image/png')},
    )
    assert response.status_code == 503
    assert 'Model unavailable in test' in response.text
    # A classifier problem must not terminate the whole API process.
    assert client.get('/health').status_code == 200


def test_classifier_maps_supervised_model_labels_to_ecoloop_category(monkeypatch):
    """Exercise classifier post-processing without fetching remote model weights."""
    import math
    from types import SimpleNamespace
    from app.services import classification

    class FakeTensor:
        def __init__(self, values):
            self.values = values

        def __getitem__(self, index):
            return FakeTensor(self.values[index])

        def detach(self):
            return self

        def cpu(self):
            return self

        def tolist(self):
            return self.values

    class FakeTorch:
        @staticmethod
        def inference_mode():
            from contextlib import nullcontext
            return nullcontext()

        @staticmethod
        def softmax(tensor, dim=-1):
            values = tensor.values[0]
            exps = [math.exp(value - max(values)) for value in values]
            total = sum(exps)
            return FakeTensor([[value / total for value in exps]])

    labels = {
        0: "cardboard", 1: "glass", 2: "metal",
        3: "paper", 4: "plastic", 5: "trash",
    }
    # Special methods are resolved on the class, so use a small callable test double.
    class Model:
        config = SimpleNamespace(id2label=labels)

        def __call__(self, **kwargs):
            return SimpleNamespace(logits=FakeTensor([[9, 1, 0, 0, 0, 0]]))

    class Processor:
        def __call__(self, **kwargs):
            return {}

    monkeypatch.setattr(classification, "_load_model", lambda: (FakeTorch, Processor(), Model()))
    image = Image.new("RGB", (8, 8), (150, 105, 70))
    buffer = BytesIO()
    image.save(buffer, format="PNG")

    result = classification.classify_image(buffer.getvalue())
    assert result["category"] == "cardboard"
    assert result["segregation_type"] == "Dry recyclable"
    assert result["prediction_status"] == "review_recommended"
    assert set(result["category_scores"]) == set(classification.CATEGORIES)
    assert abs(sum(result["category_scores"].values()) - 1.0) < 0.002


def test_classifier_rejects_invalid_image_bytes_directly():
    from app.services.classification import ClassificationError, _decode_image
    import pytest

    with pytest.raises(ClassificationError):
        _decode_image(b"not-an-image")
