import cv2
from fastapi.testclient import TestClient
import numpy as np


def test_create_study_from_curve_extracts_real_profile(client: TestClient) -> None:
    response = client.post(
        "/api/v1/studies/analyze",
        data={
            "patient_name": "Paciente Curva",
            "patient_id": "CUR-001",
            "sample_code": "CUR-M-001",
            "total_proteins": "7.2",
            "input_kind": "curve",
            "audit_actor": "test-suite",
        },
        files={
            "source_file": ("curva.csv", _build_curve_payload(), "text/csv"),
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["patient_name"] == "Paciente Curva"
    assert payload["source_filename"] == "curva.csv"
    assert payload["algorithm_version"] == "0.3.0-signal-extraction"
    assert len(payload["densitogram"]) == 256
    assert round(sum(fraction["percentage"] for fraction in payload["fractions"]), 2) == 100.0
    assert payload["fractions"][0]["percentage"] > payload["fractions"][1]["percentage"]
    assert any("Curva interpretada" in alert for alert in payload["technical_alerts"])


def test_create_study_from_image_extracts_real_profile(client: TestClient) -> None:
    response = client.post(
        "/api/v1/studies/analyze",
        data={
            "patient_name": "Paciente Imagen",
            "patient_id": "IMG-001",
            "sample_code": "IMG-M-001",
            "total_proteins": "7.6",
            "input_kind": "image",
            "audit_actor": "test-suite",
        },
        files={
            "source_file": ("electroforesis.png", _build_image_payload(), "image/png"),
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["patient_name"] == "Paciente Imagen"
    assert payload["source_filename"] == "electroforesis.png"
    assert payload["algorithm_version"] == "0.3.0-signal-extraction"
    assert len(payload["densitogram"]) == 256
    assert round(sum(fraction["percentage"] for fraction in payload["fractions"]), 2) == 100.0
    assert payload["fractions"][0]["percentage"] > payload["fractions"][1]["percentage"]
    assert any("imagen" in alert.lower() for alert in payload["technical_alerts"])


def test_invalid_curve_returns_validation_error(client: TestClient) -> None:
    response = client.post(
        "/api/v1/studies/analyze",
        data={
            "patient_name": "Paciente Invalido",
            "patient_id": "INV-001",
            "sample_code": "INV-M-001",
            "total_proteins": "7.0",
            "input_kind": "curve",
            "audit_actor": "test-suite",
        },
        files={
            "source_file": ("invalido.txt", b"sin valores utiles", "text/plain"),
        },
    )

    assert response.status_code == 422
    assert "No se pudieron extraer puntos numericos validos" in response.json()["detail"]


def _build_curve_payload() -> bytes:
    x_values = np.linspace(0.0, 1.0, 180)
    y_values = _protein_like_profile(x_values)
    lines = [f"{x_value:.6f},{y_value:.6f}" for x_value, y_value in zip(x_values, y_values, strict=True)]
    return "\n".join(lines).encode("utf-8")


def _build_image_payload() -> bytes:
    width = 480
    height = 140
    strip_top = 42
    strip_bottom = 98
    x_values = np.linspace(0.0, 1.0, width)
    profile = _protein_like_profile(x_values)
    canvas = np.full((height, width), 245, dtype=np.uint8)

    for index, amplitude in enumerate(profile):
        darkness = int(max(20, 240 - (amplitude * 36)))
        canvas[strip_top:strip_bottom, index] = darkness

    blurred = cv2.GaussianBlur(canvas, (7, 7), 0)
    success, buffer = cv2.imencode(".png", blurred)
    assert success
    return buffer.tobytes()


def _protein_like_profile(x_values: np.ndarray) -> np.ndarray:
    components = (
        (5.4, 0.12, 0.06),
        (0.8, 0.28, 0.03),
        (1.2, 0.40, 0.04),
        (1.0, 0.58, 0.05),
        (1.8, 0.79, 0.08),
    )
    y_values = np.zeros_like(x_values)
    for amplitude, center, width in components:
        y_values += amplitude * np.exp(-((x_values - center) ** 2) / (2 * width**2))
    return y_values