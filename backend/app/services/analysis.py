from dataclasses import dataclass
from datetime import UTC, datetime
import json
import re
from uuid import uuid4

import cv2
import numpy as np
from scipy.signal import savgol_filter

from app.schemas.studies import DensitogramPoint
from app.schemas.studies import FractionResult
from app.schemas.studies import FractionSegmentation
from app.schemas.studies import StudyCreateRequest
from app.schemas.studies import StudyRecord


ALGORITHM_VERSION = "0.3.3-fraction-segmentation"
PROFILE_POINT_COUNT = 256
FRACTION_LABELS = [
    ("ALB", "Albumina"),
    ("A1", "Alfa 1"),
    ("A2", "Alfa 2"),
    ("BET", "Beta"),
    ("GAM", "Gamma"),
]
VALLEY_SEARCH_WINDOWS = [
    (0.18, 0.30),
    (0.30, 0.40),
    (0.42, 0.58),
    (0.60, 0.82),
]
FALLBACK_BOUNDARIES = np.array([0.0, 0.24, 0.34, 0.48, 0.66, 1.0], dtype=float)
FLOAT_PATTERN = re.compile(r"[-+]?(?:\d+[\.,]\d+|\d+|\.\d+)(?:[eE][-+]?\d+)?")


class AnalysisInputError(ValueError):
    pass


@dataclass(slots=True)
class ExtractedSignal:
    x: np.ndarray
    y: np.ndarray
    technical_alerts: list[str]


@dataclass(slots=True)
class QuantificationResult:
    fractions: list[FractionResult]
    fraction_segments: list[FractionSegmentation]
    technical_alerts: list[str]


def build_study_record(
    payload: StudyCreateRequest,
    file_bytes: bytes,
    source_content_type: str | None,
) -> StudyRecord:
    extracted = _extract_signal(payload.input_kind, file_bytes, source_content_type)
    profile_x, profile_y, profile_alerts = _prepare_profile(extracted.x, extracted.y, payload.input_kind)
    quantification = _quantify_fractions(profile_x, profile_y, payload.total_proteins)

    technical_alerts: list[str] = [
        "Analisis cuantitativo preliminar generado desde archivo cargado; requiere validacion profesional.",
        f"Archivo recibido: {payload.source_filename} ({len(file_bytes)} bytes).",
    ]
    technical_alerts.extend(extracted.technical_alerts)
    technical_alerts.extend(profile_alerts)
    technical_alerts.extend(quantification.technical_alerts)
    if payload.total_proteins > 8.5:
        technical_alerts.append("Proteinas totales elevadas; revisar correlacion clinica.")

    densitogram = [
        DensitogramPoint(x=round(float(x_value), 4), y=round(float(y_value), 4))
        for x_value, y_value in zip(profile_x, profile_y, strict=True)
    ]

    return StudyRecord(
        id=str(uuid4()),
        patient_name=payload.patient_name,
        patient_id=payload.patient_id,
        sample_code=payload.sample_code,
        sample_collected_at=payload.sample_collected_at,
        sample_operator_name=payload.sample_operator_name,
        sample_notes=payload.sample_notes,
        total_proteins=payload.total_proteins,
        input_kind=payload.input_kind,
        source_filename=payload.source_filename,
        status="review_required",
        created_at=datetime.now(UTC),
        algorithm_version=ALGORITHM_VERSION,
        fractions=quantification.fractions,
        fraction_segments=quantification.fraction_segments,
        technical_alerts=technical_alerts,
        densitogram=densitogram,
    )


def build_fraction_segments_from_densitogram(
    densitogram: list[DensitogramPoint],
    fractions: list[FractionResult],
) -> list[FractionSegmentation]:
    if len(fractions) != len(FRACTION_LABELS):
        return []

    if len(densitogram) < 2:
        return _build_fraction_segments_with_boundaries(
            profile_x=np.linspace(0.0, 1.0, PROFILE_POINT_COUNT),
            profile_y=np.zeros(PROFILE_POINT_COUNT, dtype=float),
            fractions=fractions,
            boundaries=FALLBACK_BOUNDARIES.copy(),
        )

    profile_x = np.asarray([point.x for point in densitogram], dtype=float)
    profile_y = np.asarray([point.y for point in densitogram], dtype=float)
    valid_mask = np.isfinite(profile_x) & np.isfinite(profile_y)
    profile_x = profile_x[valid_mask]
    profile_y = profile_y[valid_mask]
    if profile_x.size < 2:
        return _build_fraction_segments_with_boundaries(
            profile_x=np.linspace(0.0, 1.0, PROFILE_POINT_COUNT),
            profile_y=np.zeros(PROFILE_POINT_COUNT, dtype=float),
            fractions=fractions,
            boundaries=FALLBACK_BOUNDARIES.copy(),
        )

    order = np.argsort(profile_x, kind="stable")
    profile_x = profile_x[order]
    profile_y = profile_y[order]
    boundaries, _ = _find_fraction_boundaries(profile_x, profile_y)
    return _build_fraction_segments_with_boundaries(profile_x, profile_y, fractions, boundaries)


def _extract_signal(
    input_kind: str,
    file_bytes: bytes,
    source_content_type: str | None,
) -> ExtractedSignal:
    if input_kind == "image":
        return _extract_signal_from_image(file_bytes, source_content_type)
    return _extract_signal_from_curve(file_bytes, source_content_type)


def _extract_signal_from_image(file_bytes: bytes, source_content_type: str | None) -> ExtractedSignal:
    encoded = np.frombuffer(file_bytes, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise AnalysisInputError("No se pudo decodificar la imagen cargada.")

    height, width = image.shape
    if min(height, width) < 24:
        raise AnalysisInputError("La imagen cargada es demasiado pequena para extraer un perfil util.")

    blurred = cv2.GaussianBlur(image, (5, 5), 0).astype(np.float64)
    background_level = max(float(np.quantile(blurred, 0.98)), 1.0)

    linear_signal = np.clip(background_level - blurred, 0.0, None)
    if float(linear_signal.max()) <= 0:
        raise AnalysisInputError("La imagen cargada no contiene contraste suficiente para extraer un perfil.")
    linear_signal = linear_signal / float(linear_signal.max())

    optical_signal = np.clip(np.log1p(background_level) - np.log1p(blurred), 0.0, None)
    if float(optical_signal.max()) > 0:
        optical_signal = optical_signal / float(optical_signal.max())

    signal_matrix = (linear_signal * 0.75) + (optical_signal * 0.25)
    signal_matrix = np.clip(signal_matrix - np.quantile(signal_matrix, 0.03), 0.0, None)
    if float(signal_matrix.max()) <= 0:
        raise AnalysisInputError("La imagen cargada no contiene contraste suficiente para extraer un perfil.")
    signal_matrix = signal_matrix / float(signal_matrix.max())

    activity_threshold = max(
        float(np.quantile(signal_matrix, 0.80)),
        float(signal_matrix.mean() + (signal_matrix.std() * 0.45)),
        0.015,
    )
    activity_mask = signal_matrix >= activity_threshold
    minimum_active_pixels = max(32, int(signal_matrix.size * 0.004))
    if int(activity_mask.sum()) < minimum_active_pixels:
        relaxed_threshold = max(float(np.quantile(signal_matrix, 0.68)), 0.008)
        activity_mask = signal_matrix >= relaxed_threshold

    projection_x = signal_matrix.sum(axis=0)
    projection_y = signal_matrix.sum(axis=1)
    x_score = float(np.std(projection_x) * np.sqrt(projection_x.size))
    y_score = float(np.std(projection_y) * np.sqrt(projection_y.size))
    if width >= (height * 1.1):
        use_horizontal = True
    elif height >= (width * 1.1):
        use_horizontal = False
    else:
        use_horizontal = x_score >= y_score

    orientation = "horizontal" if use_horizontal else "vertical"
    if use_horizontal:
        lane_start, lane_end, lane_trimmed = _locate_signal_window(activity_mask.sum(axis=1).astype(float))
        lane_signal = signal_matrix[lane_start:lane_end, :]
        lane_mask = activity_mask[lane_start:lane_end, :]
        raw_profile = _collapse_lane_signal(lane_signal, lane_mask, collapse_axis=0)
    else:
        lane_start, lane_end, lane_trimmed = _locate_signal_window(activity_mask.sum(axis=0).astype(float))
        lane_signal = signal_matrix[:, lane_start:lane_end]
        lane_mask = activity_mask[:, lane_start:lane_end]
        raw_profile = _collapse_lane_signal(lane_signal, lane_mask, collapse_axis=1)

    trimmed_profile, profile_trimmed = _trim_profile(raw_profile)
    technical_alerts = [
        f"Perfil derivado de imagen cargada ({source_content_type or 'content-type no informado'}).",
        f"Perfil extraido desde imagen {width}x{height} px con proyeccion {orientation}.",
        "La imagen fue convertida a una senal hibrida de intensidad invertida y densidad optica relativa.",
    ]
    if lane_trimmed:
        technical_alerts.append("Se aislo automaticamente el carril con mayor senal dentro de la imagen.")
    if profile_trimmed:
        technical_alerts.append("El perfil de imagen fue recortado automaticamente sobre la zona util del trazado.")
    if min(height, width) < 96:
        technical_alerts.append("La imagen tiene baja resolucion; verificar calidad de adquisicion.")

    x_values = np.arange(trimmed_profile.size, dtype=float)
    return ExtractedSignal(x=x_values, y=trimmed_profile, technical_alerts=technical_alerts)


def _collapse_lane_signal(
    lane_signal: np.ndarray,
    lane_mask: np.ndarray,
    collapse_axis: int,
) -> np.ndarray:
    if lane_signal.size == 0:
        raise AnalysisInputError("No se pudo aislar un carril valido dentro de la imagen cargada.")

    profile = lane_signal.mean(axis=collapse_axis)
    mask_counts = lane_mask.sum(axis=collapse_axis)
    if np.any(mask_counts > 0):
        emphasized = (lane_signal * lane_mask.astype(np.float64)).sum(axis=collapse_axis) / np.maximum(mask_counts, 1)
        profile = (profile * 0.65) + (emphasized * 0.35)

    if float(np.max(profile)) <= 0:
        raise AnalysisInputError("No se detecto senal util dentro del carril extraido.")
    return np.asarray(profile, dtype=float)


def _extract_signal_from_curve(file_bytes: bytes, source_content_type: str | None) -> ExtractedSignal:
    text = file_bytes.decode("utf-8-sig", errors="ignore").strip()
    if not text:
        raise AnalysisInputError("La curva cargada esta vacia o no contiene texto interpretable.")

    x_values: np.ndarray | None = None
    y_values: np.ndarray | None = None
    parser_label = ""

    if text[0] in "[{":
        try:
            x_values, y_values = _parse_curve_json(text)
            parser_label = "Curva interpretada como JSON."
        except (json.JSONDecodeError, AnalysisInputError):
            x_values = None
            y_values = None

    if x_values is None or y_values is None:
        x_values, y_values, parser_label = _parse_curve_text(text)

    technical_alerts = [
        f"Perfil derivado de curva cargada ({source_content_type or 'content-type no informado'}).",
        parser_label,
        f"Curva cargada con {int(y_values.size)} puntos crudos.",
    ]
    if y_values.size < 64:
        technical_alerts.append("La curva tiene pocos puntos; la cuantificacion puede requerir revision manual.")

    return ExtractedSignal(x=x_values, y=y_values, technical_alerts=technical_alerts)


def _parse_curve_json(text: str) -> tuple[np.ndarray, np.ndarray]:
    payload = json.loads(text)

    if isinstance(payload, dict):
        if isinstance(payload.get("points"), list):
            payload = payload["points"]
        elif isinstance(payload.get("x"), list) and isinstance(payload.get("y"), list):
            return np.asarray(payload["x"], dtype=float), np.asarray(payload["y"], dtype=float)

    if isinstance(payload, list) and payload:
        if all(isinstance(item, (int, float)) for item in payload):
            y_values = np.asarray(payload, dtype=float)
            return np.arange(y_values.size, dtype=float), y_values
        if all(isinstance(item, dict) for item in payload):
            x_raw: list[float] = []
            y_raw: list[float] = []
            for item in payload:
                if "y" not in item:
                    raise AnalysisInputError("Cada punto JSON debe incluir al menos el campo 'y'.")
                x_raw.append(float(item.get("x", len(x_raw))))
                y_raw.append(float(item["y"]))
            return np.asarray(x_raw, dtype=float), np.asarray(y_raw, dtype=float)

    raise AnalysisInputError("El JSON de curva no tiene un formato soportado.")


def _parse_curve_text(text: str) -> tuple[np.ndarray, np.ndarray, str]:
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise AnalysisInputError("El archivo de curva no contiene filas utiles.")

    delimiter = _detect_delimiter(lines)
    pair_rows: list[tuple[float, float]] = []
    single_values: list[float] = []

    for line in lines:
        numeric_values = _parse_numeric_line(line, delimiter)
        if len(numeric_values) >= 2:
            pair_rows.append((numeric_values[0], numeric_values[1]))
        elif len(numeric_values) == 1:
            single_values.append(numeric_values[0])

    if len(pair_rows) >= 8:
        x_values = np.asarray([item[0] for item in pair_rows], dtype=float)
        y_values = np.asarray([item[1] for item in pair_rows], dtype=float)
        return x_values, y_values, f"Curva interpretada como tabla delimitada por {delimiter}."

    if len(single_values) >= 8:
        y_values = np.asarray(single_values, dtype=float)
        return np.arange(y_values.size, dtype=float), y_values, "Curva interpretada como serie simple de intensidades."

    regex_pairs: list[tuple[float, float]] = []
    regex_singles: list[float] = []
    for line in lines:
        numeric_values = _extract_numeric_values(line)
        if len(numeric_values) >= 2:
            regex_pairs.append((numeric_values[0], numeric_values[1]))
        elif len(numeric_values) == 1:
            regex_singles.append(numeric_values[0])

    if len(regex_pairs) >= 8:
        x_values = np.asarray([item[0] for item in regex_pairs], dtype=float)
        y_values = np.asarray([item[1] for item in regex_pairs], dtype=float)
        return x_values, y_values, "Curva interpretada a partir de columnas numericas detectadas."

    if len(regex_singles) >= 8:
        y_values = np.asarray(regex_singles, dtype=float)
        return np.arange(y_values.size, dtype=float), y_values, "Curva interpretada a partir de una serie numerica detectada."

    raise AnalysisInputError("No se pudieron extraer puntos numericos validos desde la curva cargada.")


def _detect_delimiter(lines: list[str]) -> str:
    if sum(";" in line for line in lines) >= max(3, len(lines) // 3):
        return ";"
    if sum("\t" in line for line in lines) >= max(3, len(lines) // 3):
        return "tab"
    if sum("," in line for line in lines) >= max(3, len(lines) // 3):
        return ","
    return "whitespace"


def _parse_numeric_line(line: str, delimiter: str) -> list[float]:
    if delimiter == ";":
        tokens = [token.strip().replace(",", ".") for token in line.split(";")]
    elif delimiter == "tab":
        tokens = [token.strip().replace(",", ".") for token in line.split("\t")]
    elif delimiter == ",":
        tokens = [token.strip() for token in line.split(",")]
    else:
        tokens = [token.strip().replace(",", ".") for token in re.split(r"\s+", line)]

    numeric_values: list[float] = []
    for token in tokens:
        if not token:
            continue
        try:
            numeric_values.append(float(token))
        except ValueError:
            continue
    return numeric_values


def _extract_numeric_values(line: str) -> list[float]:
    normalized_line = line.replace(";", " ").replace("\t", " ")
    values: list[float] = []
    for token in FLOAT_PATTERN.findall(normalized_line):
        try:
            values.append(float(token.replace(",", ".")))
        except ValueError:
            continue
    return values


def _prepare_profile(
    x_values: np.ndarray,
    y_values: np.ndarray,
    input_kind: str,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    technical_alerts: list[str] = []

    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    valid_mask = np.isfinite(x) & np.isfinite(y)
    x = x[valid_mask]
    y = y[valid_mask]
    if x.size < 8:
        raise AnalysisInputError("No hay suficientes puntos validos para construir el densitograma.")

    order = np.argsort(x, kind="stable")
    x = x[order]
    y = y[order]

    unique_x, inverse = np.unique(x, return_inverse=True)
    if unique_x.size != x.size:
        aggregated = np.zeros(unique_x.size, dtype=float)
        counts = np.zeros(unique_x.size, dtype=float)
        np.add.at(aggregated, inverse, y)
        np.add.at(counts, inverse, 1.0)
        y = aggregated / counts
        x = unique_x
        technical_alerts.append("Se consolidaron puntos con eje X repetido antes del analisis.")

    x_span = float(x.max() - x.min())
    if x_span <= 0:
        x = np.arange(x.size, dtype=float)
        x_span = float(x.max() - x.min()) if x.size > 1 else 0.0
        technical_alerts.append("Se reconstruyo el eje X a partir del orden de la senal.")
    if x_span <= 0:
        raise AnalysisInputError("No se pudo construir un eje X util para el densitograma.")

    x = (x - x.min()) / x_span
    resampled_x = np.linspace(0.0, 1.0, PROFILE_POINT_COUNT)
    resampled_y = np.interp(resampled_x, x, y)

    if input_kind == "image":
        baseline = _estimate_image_baseline(resampled_y)
        resampled_y = np.clip(resampled_y - baseline, 0.0, None)
        technical_alerts.append("Se aplico correccion de linea de base moderada al perfil de imagen.")
    else:
        resampled_y = np.clip(resampled_y - np.percentile(resampled_y, 2), 0.0, None)
        technical_alerts.append("Se aplico correccion de linea de base al perfil de curva.")

    if resampled_y.max() <= 0:
        raise AnalysisInputError("No se detecto una amplitud util despues de corregir la linea de base.")

    window_length = min(31, PROFILE_POINT_COUNT - 1)
    if window_length % 2 == 0:
        window_length -= 1
    if window_length >= 7:
        resampled_y = savgol_filter(resampled_y, window_length=window_length, polyorder=3, mode="interp")
        technical_alerts.append("Se aplico suavizado Savitzky-Golay al perfil extraido.")

    resampled_y = np.clip(resampled_y, 0.0, None)
    if resampled_y.max() <= 0:
        raise AnalysisInputError("El suavizado elimino la senal util del perfil; revisar el archivo de entrada.")

    if _orientation_score(resampled_y[::-1]) > _orientation_score(resampled_y):
        resampled_y = resampled_y[::-1]
        technical_alerts.append("Se invirtio la orientacion del perfil para alinear la albumina al inicio del trazado.")

    resampled_y = resampled_y / resampled_y.max()
    dynamic_range = float(resampled_y.max() - resampled_y.min())
    if dynamic_range < 0.15:
        technical_alerts.append("El perfil tiene bajo contraste; puede requerir correccion manual.")

    return resampled_x, resampled_y, technical_alerts


def _estimate_image_baseline(profile: np.ndarray) -> np.ndarray:
    global_floor = float(np.quantile(profile, 0.05))
    edge_window = max(8, profile.size // 20)
    left_floor = min(float(np.quantile(profile[:edge_window], 0.10)), global_floor * 1.15)
    right_floor = min(float(np.quantile(profile[-edge_window:], 0.10)), global_floor * 1.15)
    baseline = np.linspace(left_floor, right_floor, profile.size)
    return np.clip(baseline, 0.0, global_floor * 1.2)


def _orientation_score(profile_y: np.ndarray) -> float:
    early_window = max(8, PROFILE_POINT_COUNT // 4)
    late_window = max(8, PROFILE_POINT_COUNT // 4)
    early_area = float(profile_y[:early_window].sum())
    late_area = float(profile_y[-late_window:].sum())
    early_peak = float(profile_y[: PROFILE_POINT_COUNT // 3].max())
    late_peak = float(profile_y[-(PROFILE_POINT_COUNT // 3) :].max())
    return (early_area * 0.7) + (early_peak * 0.6) - (late_area * 0.35) - (late_peak * 0.25)


def _quantify_fractions(profile_x: np.ndarray, profile_y: np.ndarray, total_proteins: float) -> QuantificationResult:
    boundaries, boundary_alerts = _find_fraction_boundaries(profile_x, profile_y)
    areas = [
        _integrate_segment(profile_x, profile_y, left, right)
        for left, right in zip(boundaries[:-1], boundaries[1:], strict=True)
    ]
    total_area = float(sum(areas))
    if total_area <= 0:
        raise AnalysisInputError("No se pudo integrar el area del densitograma.")

    raw_percentages = [(area / total_area) * 100.0 for area in areas]
    rounded_percentages = [round(value, 2) for value in raw_percentages]
    rounded_percentages[-1] = round(rounded_percentages[-1] + round(100.0 - sum(rounded_percentages), 2), 2)

    fractions: list[FractionResult] = []
    for (code, label), percentage in zip(FRACTION_LABELS, rounded_percentages, strict=True):
        fractions.append(
            FractionResult(
                code=code,
                label=label,
                percentage=percentage,
                concentration=round(total_proteins * percentage / 100.0, 2),
            )
        )

    return QuantificationResult(
        fractions=fractions,
        fraction_segments=_build_fraction_segments_with_boundaries(profile_x, profile_y, fractions, boundaries),
        technical_alerts=boundary_alerts,
    )


def _find_fraction_boundaries(profile_x: np.ndarray, profile_y: np.ndarray) -> tuple[np.ndarray, list[str]]:
    boundaries = [0.0]
    for left, right in VALLEY_SEARCH_WINDOWS:
        mask = (profile_x >= left) & (profile_x <= right)
        if mask.sum() < 3:
            return FALLBACK_BOUNDARIES.copy(), ["No se detectaron valles estables; se usaron limites fijos de fracciones."]
        local_x = profile_x[mask]
        local_y = profile_y[mask]
        boundaries.append(float(local_x[int(np.argmin(local_y))]))
    boundaries.append(1.0)

    boundary_array = np.asarray(boundaries, dtype=float)
    if np.any(np.diff(boundary_array) <= 0.02):
        return FALLBACK_BOUNDARIES.copy(), ["No se detectaron valles estables; se usaron limites fijos de fracciones."]
    return boundary_array, []


def _integrate_segment(profile_x: np.ndarray, profile_y: np.ndarray, left: float, right: float) -> float:
    if right <= left:
        return 0.0

    mask = (profile_x > left) & (profile_x < right)
    segment_x = profile_x[mask]
    segment_y = profile_y[mask]
    x_values = np.concatenate(([left], segment_x, [right]))
    y_values = np.concatenate((
        [float(np.interp(left, profile_x, profile_y))],
        segment_y,
        [float(np.interp(right, profile_x, profile_y))],
    ))
    return float(np.trapezoid(y_values, x_values))


def _build_fraction_segments_with_boundaries(
    profile_x: np.ndarray,
    profile_y: np.ndarray,
    fractions: list[FractionResult],
    boundaries: np.ndarray,
) -> list[FractionSegmentation]:
    segments: list[FractionSegmentation] = []
    for fraction, left, right in zip(fractions, boundaries[:-1], boundaries[1:], strict=True):
        peak_x, peak_y = _find_segment_peak(profile_x, profile_y, float(left), float(right))
        segments.append(
            FractionSegmentation(
                code=fraction.code,
                label=fraction.label,
                start_x=round(float(left), 4),
                end_x=round(float(right), 4),
                peak_x=round(peak_x, 4),
                peak_y=round(peak_y, 4),
                percentage=round(fraction.percentage, 2),
            )
        )
    return segments


def _find_segment_peak(
    profile_x: np.ndarray,
    profile_y: np.ndarray,
    left: float,
    right: float,
) -> tuple[float, float]:
    mask = (profile_x >= left) & (profile_x <= right)
    local_x = profile_x[mask]
    local_y = profile_y[mask]
    if local_x.size == 0:
        midpoint = (left + right) / 2.0
        return midpoint, float(np.interp(midpoint, profile_x, profile_y))

    peak_index = int(np.argmax(local_y))
    return float(local_x[peak_index]), float(local_y[peak_index])


def _locate_signal_window(axis_projection: np.ndarray) -> tuple[int, int, bool]:
    if axis_projection.size < 8 or float(axis_projection.max()) <= 0:
        raise AnalysisInputError("No se pudo localizar una region activa en la imagen cargada.")

    threshold = max(float(axis_projection.max()) * 0.25, float(axis_projection.mean()))
    active_indices = np.flatnonzero(axis_projection >= threshold)
    if active_indices.size < 4:
        return 0, axis_projection.size, False

    margin = max(1, int(axis_projection.size * 0.02))
    start = max(0, int(active_indices[0]) - margin)
    end = min(axis_projection.size, int(active_indices[-1]) + margin + 1)
    was_trimmed = start > 0 or end < axis_projection.size
    return start, end, was_trimmed


def _trim_profile(raw_profile: np.ndarray) -> tuple[np.ndarray, bool]:
    if raw_profile.size < 8 or float(raw_profile.max()) <= 0:
        raise AnalysisInputError("No se detecto senal util en la imagen cargada.")

    threshold = max(float(raw_profile.max()) * 0.08, float(raw_profile.mean()) * 0.75)
    active_indices = np.flatnonzero(raw_profile >= threshold)
    if active_indices.size < 8:
        return raw_profile.astype(float), False

    margin = max(2, int(raw_profile.size * 0.03))
    start = max(0, int(active_indices[0]) - margin)
    end = min(raw_profile.size, int(active_indices[-1]) + margin + 1)
    trimmed = raw_profile[start:end].astype(float)
    was_trimmed = start > 0 or end < raw_profile.size
    return trimmed, was_trimmed
