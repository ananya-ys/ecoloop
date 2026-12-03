"""Download/cache the six-class TrashNet image classifier before interactive use."""

from app.services.classification import MODEL_ID, _load_model


def main() -> None:
    print(f"Loading classifier model: {MODEL_ID}")
    print("This first download may take several minutes and requires internet access.")
    _load_model()
    print("Classifier model loaded and cached successfully.")


if __name__ == "__main__":
    main()
