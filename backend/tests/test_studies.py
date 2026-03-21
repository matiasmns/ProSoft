import cv2
from fastapi.testclient import TestClient
import numpy as np


ALGORITHM_VERSION = "0.3.3-fraction-segmentation"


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
    assert payload["algorithm_version"] == ALGORITHM_VERSION
    assert len(payload["densitogram"]) == 256
    assert round(sum(fraction["percentage"] for fraction in payload["fractions"]), 2) == 100.0
    assert payload["fractions"][0]["percentage"] > payload["fractions"][1]["percentage"]
    _assert_valid_fraction_segments(payload)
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
    assert payload["algorithm_version"] == ALGORITHM_VERSION
    assert len(payload["densitogram"]) == 256
    assert round(sum(fraction["percentage"] for fraction in payload["fractions"]), 2) == 100.0
    assert payload["fractions"][0]["percentage"] > payload["fractions"][1]["percentage"]
    _assert_valid_fraction_segments(payload)
    assert any("imagen" in alert.lower() for alert in payload["technical_alerts"])


def test_save_and_get_study_calibration(client: TestClient) -> None:
    create_response = _create_curve_study(
        client,
        patient_name="Paciente Calibracion",
        patient_id="CAL-001",
        sample_code="CAL-M-001",
    )
    study = create_response.json()

    calibration_response = client.post(
        f"/api/v1/studies/{study['id']}/calibration",
        json={
            "actor": "test-suite",
            "notes": "Referencia inicial del operador.",
            "case_label": "VAL-CAL-001",
            "reference_method": "manual_expert",
            "profile_category": "normal",
            "fractions": [
                {
                    "code": fraction["code"],
                    "percentage": fraction["percentage"],
                    "concentration": fraction["concentration"],
                }
                for fraction in study["fractions"]
            ],
        },
    )

    assert calibration_response.status_code == 200
    calibration = calibration_response.json()
    assert calibration["calibrated_by"] == "test-suite"
    assert calibration["summary"]["mean_absolute_percentage_error"] == 0.0
    assert calibration["summary"]["max_absolute_percentage_error"] == 0.0
    assert calibration["summary"]["within_two_percentage_points"] == 5
    assert calibration["case_label"] == "VAL-CAL-001"
    assert calibration["reference_method"] == "manual_expert"
    assert calibration["profile_category"] == "normal"

    get_calibration_response = client.get(f"/api/v1/studies/{study['id']}/calibration")
    assert get_calibration_response.status_code == 200
    assert get_calibration_response.json()["summary"]["reference_total_percentage"] == 100.0

    get_study_response = client.get(f"/api/v1/studies/{study['id']}")
    assert get_study_response.status_code == 200
    assert get_study_response.json()["calibration"] is not None

    audit_response = client.get(f"/api/v1/studies/{study['id']}/audit")
    assert audit_response.status_code == 200
    audit_actions = [event["action"] for event in audit_response.json()]
    assert "study.calibration_created" in audit_actions


def test_validation_summary_aggregates_calibrated_studies(client: TestClient) -> None:
    calibrated_response = _create_curve_study(
        client,
        patient_name="Paciente Resumen",
        patient_id="SUM-001",
        sample_code="SUM-M-001",
    )
    calibrated_study = calibrated_response.json()

    calibration_response = client.post(
        f"/api/v1/studies/{calibrated_study['id']}/calibration",
        json={
            "actor": "test-suite",
            "notes": "Validacion para resumen.",
            "case_label": "VAL-SUM-001",
            "reference_method": "manual_expert",
            "profile_category": "monoclonal",
            "fractions": [
                {
                    "code": fraction["code"],
                    "percentage": fraction["percentage"],
                    "concentration": fraction["concentration"],
                }
                for fraction in calibrated_study["fractions"]
            ],
        },
    )
    assert calibration_response.status_code == 200

    uncalibrated_response = client.post(
        "/api/v1/studies/analyze",
        data={
            "patient_name": "Paciente Sin Calibrar",
            "patient_id": "SUM-IMG-001",
            "sample_code": "SUM-IMG-001",
            "total_proteins": "7.6",
            "input_kind": "image",
            "audit_actor": "test-suite",
        },
        files={
            "source_file": ("electroforesis.png", _build_image_payload(), "image/png"),
        },
    )
    assert uncalibrated_response.status_code == 201

    summary_response = client.get("/api/v1/studies/validation/summary")
    assert summary_response.status_code == 200
    summary = summary_response.json()
    assert summary["total_studies"] == 2
    assert summary["calibrated_studies"] == 1
    assert summary["mean_absolute_percentage_error"] == 0.0
    assert summary["fully_within_two_percentage_points"] == 1
    assert len(summary["by_fraction"]) == 5
    assert any(item["input_kind"] == "curve" and item["calibrated_studies"] == 1 for item in summary["by_input_kind"])
    assert any(item["input_kind"] == "image" and item["calibrated_studies"] == 0 for item in summary["by_input_kind"])
    assert any(item["profile_category"] == "monoclonal" and item["calibrated_studies"] == 1 for item in summary["by_profile_category"])
    assert summary["recent_calibrations"][0]["study_id"] == calibrated_study["id"]
    assert summary["recent_calibrations"][0]["profile_category"] == "monoclonal"


def test_validation_summary_exports_csv_and_pdf(client: TestClient) -> None:
    calibrated_response = _create_curve_study(
        client,
        patient_name="Paciente Export",
        patient_id="EXP-001",
        sample_code="EXP-M-001",
    )
    calibrated_study = calibrated_response.json()

    calibration_response = client.post(
        f"/api/v1/studies/{calibrated_study['id']}/calibration",
        json={
            "actor": "test-suite",
            "notes": "Caso de exportacion.",
            "case_label": "LAB-EXP-001",
            "reference_method": "manual_expert",
            "profile_category": "normal",
            "fractions": [
                {
                    "code": fraction["code"],
                    "percentage": fraction["percentage"],
                    "concentration": fraction["concentration"],
                }
                for fraction in calibrated_study["fractions"]
            ],
        },
    )
    assert calibration_response.status_code == 200

    csv_response = client.get("/api/v1/studies/validation/summary/export.csv")
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=\"prosoft-validation-summary-" in csv_response.headers["content-disposition"]
    csv_body = csv_response.content.decode("utf-8")
    assert "Validation Summary" in csv_body
    assert "By profile category" in csv_body
    assert "LAB-EXP-001" in csv_body

    pdf_response = client.get("/api/v1/studies/validation/summary/export.pdf")
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"] == "application/pdf"
    assert "attachment; filename=\"prosoft-validation-summary-" in pdf_response.headers["content-disposition"]
    assert pdf_response.content.startswith(b"%PDF")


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


def _create_curve_study(client: TestClient, *, patient_name: str, patient_id: str, sample_code: str):
    response = client.post(
        "/api/v1/studies/analyze",
        data={
            "patient_name": patient_name,
            "patient_id": patient_id,
            "sample_code": sample_code,
            "total_proteins": "7.4",
            "input_kind": "curve",
            "audit_actor": "test-suite",
        },
        files={
            "source_file": ("curva.csv", _build_curve_payload(), "text/csv"),
        },
    )
    assert response.status_code == 201
    return response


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


def _assert_valid_fraction_segments(payload: dict[str, object]) -> None:
    fraction_segments = payload["fraction_segments"]
    assert isinstance(fraction_segments, list)
    assert len(fraction_segments) == 5

    expected_codes = ["ALB", "A1", "A2", "BET", "GAM"]
    assert [segment["code"] for segment in fraction_segments] == expected_codes

    for index, segment in enumerate(fraction_segments):
        assert segment["start_x"] < segment["end_x"]
        assert segment["start_x"] <= segment["peak_x"] <= segment["end_x"]
        assert segment["peak_y"] >= 0
        assert segment["percentage"] >= 0
        if index > 0:
            previous = fraction_segments[index - 1]
            assert abs(segment["start_x"] - previous["end_x"]) <= 0.02
