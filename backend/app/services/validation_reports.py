import csv
from io import BytesIO, StringIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.studies import StudyRecord
from app.schemas.studies import ValidationSummaryRecord


def build_validation_summary_csv(summary: ValidationSummaryRecord) -> bytes:
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)

    writer.writerow(["ProSoft", "Validation Summary"])
    writer.writerow(["Total studies", summary.total_studies])
    writer.writerow(["Calibrated studies", summary.calibrated_studies])
    writer.writerow(["Mean absolute percentage error", summary.mean_absolute_percentage_error])
    writer.writerow(["Max absolute percentage error", summary.max_absolute_percentage_error])
    writer.writerow(["Mean absolute concentration error", summary.mean_absolute_concentration_error])
    writer.writerow(["Fully within +/-2 pts", summary.fully_within_two_percentage_points])
    writer.writerow(["Fully within +/-5 pts", summary.fully_within_five_percentage_points])
    writer.writerow([])

    writer.writerow(["By input kind"])
    writer.writerow(["input_kind", "calibrated_studies", "mean_absolute_percentage_error", "max_absolute_percentage_error", "mean_absolute_concentration_error"])
    for item in summary.by_input_kind:
        writer.writerow([
            item.input_kind,
            item.calibrated_studies,
            item.mean_absolute_percentage_error,
            item.max_absolute_percentage_error,
            item.mean_absolute_concentration_error,
        ])
    writer.writerow([])

    writer.writerow(["By profile category"])
    writer.writerow(["profile_category", "calibrated_studies", "mean_absolute_percentage_error", "max_absolute_percentage_error", "mean_absolute_concentration_error"])
    for item in summary.by_profile_category:
        writer.writerow([
            item.profile_category,
            item.calibrated_studies,
            item.mean_absolute_percentage_error,
            item.max_absolute_percentage_error,
            item.mean_absolute_concentration_error,
        ])
    writer.writerow([])

    writer.writerow(["By fraction"])
    writer.writerow([
        "code",
        "label",
        "calibrated_studies",
        "mean_absolute_percentage_error",
        "max_absolute_percentage_error",
        "mean_absolute_concentration_error",
        "within_two_percentage_points",
        "within_five_percentage_points",
    ])
    for item in summary.by_fraction:
        writer.writerow([
            item.code,
            item.label,
            item.calibrated_studies,
            item.mean_absolute_percentage_error,
            item.max_absolute_percentage_error,
            item.mean_absolute_concentration_error,
            item.within_two_percentage_points,
            item.within_five_percentage_points,
        ])
    writer.writerow([])

    writer.writerow(["Recent calibrations"])
    writer.writerow([
        "study_id",
        "patient_name",
        "patient_id",
        "sample_code",
        "input_kind",
        "algorithm_version",
        "calibrated_at",
        "calibrated_by",
        "case_label",
        "reference_method",
        "profile_category",
        "mean_absolute_percentage_error",
        "max_absolute_percentage_error",
    ])
    for item in summary.recent_calibrations:
        writer.writerow([
            item.study_id,
            item.patient_name,
            item.patient_id,
            item.sample_code,
            item.input_kind,
            item.algorithm_version,
            item.calibrated_at.isoformat(),
            item.calibrated_by,
            item.case_label or "",
            item.reference_method or "",
            item.profile_category or "",
            item.mean_absolute_percentage_error,
            item.max_absolute_percentage_error,
        ])

    return buffer.getvalue().encode("utf-8")


def build_validation_summary_pdf(summary: ValidationSummaryRecord) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("ProSoft - Validation Summary", styles["Title"]),
        Spacer(1, 8),
        Paragraph(
            (
                f"Total studies: {summary.total_studies} | Calibrated: {summary.calibrated_studies} | "
                f"MAPE: {summary.mean_absolute_percentage_error}% | Max: {summary.max_absolute_percentage_error}%"
            ),
            styles["BodyText"],
        ),
        Spacer(1, 10),
        Paragraph("Overview", styles["Heading2"]),
        _build_table(
            [
                ["Metric", "Value"],
                ["Total studies", str(summary.total_studies)],
                ["Calibrated studies", str(summary.calibrated_studies)],
                ["Mean absolute percentage error", f"{summary.mean_absolute_percentage_error}%"],
                ["Max absolute percentage error", f"{summary.max_absolute_percentage_error}%"],
                ["Mean absolute concentration error", f"{summary.mean_absolute_concentration_error} g/dL"],
                ["Fully within +/-2 pts", str(summary.fully_within_two_percentage_points)],
                ["Fully within +/-5 pts", str(summary.fully_within_five_percentage_points)],
            ],
            [90 * mm, 70 * mm],
        ),
        Spacer(1, 10),
        Paragraph("By Input Kind", styles["Heading2"]),
        _build_table(
            [["Input", "Calibrated", "MAPE", "Max", "MAE conc"]]
            + [
                [
                    item.input_kind,
                    str(item.calibrated_studies),
                    f"{item.mean_absolute_percentage_error}%",
                    f"{item.max_absolute_percentage_error}%",
                    f"{item.mean_absolute_concentration_error} g/dL",
                ]
                for item in summary.by_input_kind
            ],
            [30 * mm, 24 * mm, 28 * mm, 28 * mm, 45 * mm],
        ),
        Spacer(1, 10),
        Paragraph("By Profile Category", styles["Heading2"]),
        _build_table(
            [["Category", "Calibrated", "MAPE", "Max", "MAE conc"]]
            + [
                [
                    item.profile_category,
                    str(item.calibrated_studies),
                    f"{item.mean_absolute_percentage_error}%",
                    f"{item.max_absolute_percentage_error}%",
                    f"{item.mean_absolute_concentration_error} g/dL",
                ]
                for item in summary.by_profile_category
            ],
            [42 * mm, 22 * mm, 24 * mm, 24 * mm, 42 * mm],
        ),
        Spacer(1, 10),
        Paragraph("By Fraction", styles["Heading2"]),
        _build_table(
            [["Fraction", "MAPE", "Max", "+/-2", "+/-5"]]
            + [
                [
                    item.label,
                    f"{item.mean_absolute_percentage_error}%",
                    f"{item.max_absolute_percentage_error}%",
                    f"{item.within_two_percentage_points}/{item.calibrated_studies}",
                    f"{item.within_five_percentage_points}/{item.calibrated_studies}",
                ]
                for item in summary.by_fraction
            ],
            [44 * mm, 28 * mm, 28 * mm, 26 * mm, 26 * mm],
        ),
        Spacer(1, 10),
        Paragraph("Recent Calibrations", styles["Heading2"]),
        _build_table(
            [["Case", "Patient", "Profile", "MAPE", "Date"]]
            + [
                [
                    item.case_label or item.sample_code,
                    item.patient_name,
                    item.profile_category or "unspecified",
                    f"{item.mean_absolute_percentage_error}%",
                    item.calibrated_at.strftime("%Y-%m-%d %H:%M"),
                ]
                for item in summary.recent_calibrations[:10]
            ],
            [34 * mm, 58 * mm, 34 * mm, 20 * mm, 34 * mm],
        ),
    ]
    document.build(elements)
    return buffer.getvalue()


def build_study_report_pdf(study: StudyRecord) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("ProSoft - Study Report", styles["Title"]),
        Spacer(1, 8),
        Paragraph(
            (
                f"Patient: {study.patient_name} ({study.patient_id}) | "
                f"Sample: {study.sample_code} | Input: {study.input_kind} | "
                f"Total proteins: {study.total_proteins} g/dL"
            ),
            styles["BodyText"],
        ),
        Spacer(1, 10),
        Paragraph("Study Overview", styles["Heading2"]),
        _build_table(
            [
                ["Metric", "Value"],
                ["Patient", study.patient_name],
                ["Patient ID", study.patient_id],
                ["Sample code", study.sample_code],
                ["Collected at", study.sample_collected_at.isoformat() if study.sample_collected_at else "n/d"],
                ["Operator", study.sample_operator_name or "n/d"],
                ["Input kind", study.input_kind],
                ["Source file", study.source_filename],
                ["Status", study.status],
                ["Algorithm version", study.algorithm_version],
                ["Created at", study.created_at.isoformat()],
            ],
            [60 * mm, 100 * mm],
        ),
        Spacer(1, 10),
        Paragraph("Fractions", styles["Heading2"]),
        _build_table(
            [["Code", "Label", "Percentage", "Concentration"]]
            + [
                [
                    fraction.code,
                    fraction.label,
                    f"{fraction.percentage}%",
                    f"{fraction.concentration} g/dL",
                ]
                for fraction in study.fractions
            ],
            [24 * mm, 58 * mm, 40 * mm, 46 * mm],
        ),
        Spacer(1, 10),
    ]

    if study.calibration is None:
        elements.extend(
            [
                Paragraph("Calibration", styles["Heading2"]),
                Paragraph("This study does not have a saved expert calibration yet.", styles["BodyText"]),
            ]
        )
    else:
        calibration = study.calibration
        elements.extend(
            [
                Paragraph("Calibration Summary", styles["Heading2"]),
                _build_table(
                    [
                        ["Metric", "Value"],
                        ["Calibrated by", calibration.calibrated_by],
                        ["Calibrated at", calibration.calibrated_at.isoformat()],
                        ["Case", calibration.case_label or "n/d"],
                        ["Method", calibration.reference_method or "n/d"],
                        ["Profile", calibration.profile_category or "n/d"],
                        ["MAPE", f"{calibration.summary.mean_absolute_percentage_error}%"],
                        ["Max error", f"{calibration.summary.max_absolute_percentage_error}%"],
                        ["Mean concentration error", f"{calibration.summary.mean_absolute_concentration_error} g/dL"],
                        ["Within +/-2 pts", str(calibration.summary.within_two_percentage_points)],
                        ["Within +/-5 pts", str(calibration.summary.within_five_percentage_points)],
                    ],
                    [60 * mm, 100 * mm],
                ),
                Spacer(1, 10),
                Paragraph("Fraction Comparison", styles["Heading2"]),
                _build_table(
                    [["Fraction", "Alg %", "Ref %", "Delta", "Alg g/dL", "Ref g/dL", "Delta g/dL"]]
                    + [
                        [
                            comparison.label,
                            f"{comparison.algorithm_percentage}%",
                            f"{comparison.reference_percentage}%",
                            f"{comparison.delta_percentage}",
                            f"{comparison.algorithm_concentration}",
                            f"{comparison.reference_concentration}",
                            f"{comparison.delta_concentration}",
                        ]
                        for comparison in calibration.comparisons
                    ],
                    [30 * mm, 20 * mm, 20 * mm, 20 * mm, 24 * mm, 24 * mm, 26 * mm],
                ),
            ]
        )

    if study.technical_alerts:
        elements.extend(
            [
                Spacer(1, 10),
                Paragraph("Technical Alerts", styles["Heading2"]),
                _build_table(
                    [["Alert"]] + [[alert] for alert in study.technical_alerts],
                    [160 * mm],
                ),
            ]
        )

    document.build(elements)
    return buffer.getvalue()


def _build_table(rows: list[list[str]], column_widths: list[float]) -> Table:
    table = Table(rows, colWidths=column_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEBFA")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#113B64")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8CEE2")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table
