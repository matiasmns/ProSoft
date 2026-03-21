import { useEffect, useState } from "react";

import { DensitogramChart } from "./DensitogramChart";
import type { DensitogramPoint, FractionResult, FractionSegment, StudyRecord } from "../types";

type Props = {
  study: StudyRecord;
};

export function StudyCard({ study }: Props) {
  const initialBoundaries = getEditableBoundaries(study.fraction_segments);
  const [editableBoundaries, setEditableBoundaries] = useState<number[]>(() => initialBoundaries);

  useEffect(() => {
    setEditableBoundaries(getEditableBoundaries(study.fraction_segments));
  }, [study]);

  const editableQuantification = buildEditableQuantification(study, editableBoundaries);
  const segmentationChanged = editableBoundaries.some(
    (boundary, index) => Math.abs(boundary - initialBoundaries[index]) > 0.0005,
  );

  return (
    <article className="overflow-hidden rounded-[28px] bg-card shadow-glow">
      <div className="grid gap-8 p-6 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-full border border-title-h1/30 bg-title-h1/10 px-3 py-1 text-xs uppercase tracking-[0.24em] text-title-h1">
              {study.status.replace("_", " ")}
            </span>
            <span className="text-sm text-input-text">{study.created_at}</span>
            <span className="rounded-full border border-input-border bg-input-bg px-3 py-1 text-xs uppercase tracking-[0.22em] text-input-text">
              {study.algorithm_version}
            </span>
          </div>
          <div>
            <h3 className="text-2xl font-semibold text-title-h2">{study.patient_name}</h3>
            <p className="mt-2 text-sm text-input-text">
              Paciente {study.patient_id} | Muestra {study.sample_code} | Proteinas totales {study.total_proteins} g/dL
            </p>
            <p className="mt-2 text-sm text-input-text">
              Archivo {study.source_filename} | Operador {study.sample_operator_name ?? "n/d"} | Toma {study.sample_collected_at ?? "n/d"}
            </p>
            {study.sample_notes ? <p className="mt-2 text-sm text-input-text">Notas: {study.sample_notes}</p> : null}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-input-border bg-input-bg px-4 py-3">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.22em] text-title-h1">Segmentacion editable</p>
              <p className="mt-1 text-sm text-input-text">
                Arrastra los divisores del densitograma para recalcular pico, porcentaje y concentracion.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setEditableBoundaries(initialBoundaries)}
              disabled={!segmentationChanged}
              className="inline-flex items-center justify-center rounded-full border border-input-border bg-white px-4 py-2 text-sm font-medium text-title-h2 transition hover:border-title-h1 hover:text-title-h1 disabled:cursor-not-allowed disabled:opacity-45"
            >
              Restaurar cortes
            </button>
          </div>
          <div className="h-[320px] rounded-[24px] border border-input-border bg-input-bg p-3">
            <DensitogramChart
              data={study.densitogram}
              segments={editableQuantification.segments}
              onBoundariesChange={(nextBoundaries) =>
                setEditableBoundaries(normalizeEditableBoundaries(nextBoundaries))
              }
            />
          </div>
        </div>

        <div className="space-y-6">
          <div>
            <h4 className="text-sm font-semibold uppercase tracking-[0.24em] text-title-h1">Fracciones</h4>
            <div className="mt-4 grid gap-3">
              {editableQuantification.fractions.map((fraction, index) => {
                const segment = editableQuantification.segments[index];
                return (
                  <div key={fraction.code} className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
                    <div>
                      <p className="font-medium text-title-h2">{fraction.label}</p>
                      <p className="text-sm text-input-text">{fraction.code}</p>
                      <p className="mt-1 text-xs text-input-text">
                        {segment.start_x.toFixed(3)} - {segment.end_x.toFixed(3)} | Pico {segment.peak_x.toFixed(3)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-title-h2">{fraction.percentage}%</p>
                      <p className="text-sm text-input-text">{fraction.concentration} g/dL</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
          <div>
            <h4 className="text-sm font-semibold uppercase tracking-[0.24em] text-title-h1">Alertas tecnicas</h4>
            <div className="mt-4 max-h-48 overflow-y-auto grid gap-3 pr-1">
              {study.technical_alerts.length === 0 ? (
                <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">Sin alertas tecnicas.</div>
              ) : (
                study.technical_alerts.map((alert) => (
                  <div key={alert} className="rounded-2xl border border-yellow-300 bg-yellow-50 px-4 py-3 text-sm text-title-h2">{alert}</div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}

const SEGMENT_MIN_WIDTH = 0.02;

function getEditableBoundaries(segments: FractionSegment[]) {
  return segments.slice(0, -1).map((segment) => segment.end_x);
}

function normalizeEditableBoundaries(boundaries: number[]) {
  const nextBoundaries = [...boundaries];
  if (nextBoundaries.length === 0) {
    return nextBoundaries;
  }

  nextBoundaries.forEach((boundary, index) => {
    const min = SEGMENT_MIN_WIDTH * (index + 1);
    const max = 1 - (SEGMENT_MIN_WIDTH * (nextBoundaries.length - index));
    nextBoundaries[index] = clamp(boundary, min, max);
  });

  for (let index = 1; index < nextBoundaries.length; index += 1) {
    nextBoundaries[index] = Math.max(nextBoundaries[index], nextBoundaries[index - 1] + SEGMENT_MIN_WIDTH);
  }

  for (let index = nextBoundaries.length - 2; index >= 0; index -= 1) {
    nextBoundaries[index] = Math.min(nextBoundaries[index], nextBoundaries[index + 1] - SEGMENT_MIN_WIDTH);
  }

  return nextBoundaries.map((boundary) => roundValue(boundary, 4));
}

function buildEditableQuantification(
  study: StudyRecord,
  boundaries: number[],
): { fractions: FractionResult[]; segments: FractionSegment[] } {
  const normalizedBoundaries = normalizeEditableBoundaries(boundaries);
  const segmentBoundaries = [0, ...normalizedBoundaries, 1];
  const areas = segmentBoundaries
    .slice(0, -1)
    .map((left, index) => integrateSegment(study.densitogram, left, segmentBoundaries[index + 1]));
  const totalArea = areas.reduce((sum, area) => sum + area, 0);
  const percentages =
    totalArea > 0
      ? buildRoundedPercentages(areas.map((area) => (area / totalArea) * 100))
      : study.fractions.map((fraction) => fraction.percentage);

  const segments = study.fraction_segments.map((segment, index) => {
    const startX = segmentBoundaries[index];
    const endX = segmentBoundaries[index + 1];
    const peak = findSegmentPeak(study.densitogram, startX, endX);
    return {
      ...segment,
      start_x: roundValue(startX, 4),
      end_x: roundValue(endX, 4),
      peak_x: roundValue(peak.x, 4),
      peak_y: roundValue(peak.y, 4),
      percentage: percentages[index],
    };
  });

  const fractions = study.fractions.map((fraction, index) => ({
    ...fraction,
    percentage: percentages[index],
    concentration: roundValue((study.total_proteins * percentages[index]) / 100, 2),
  }));

  return { fractions, segments };
}

function buildRoundedPercentages(percentages: number[]) {
  if (percentages.length === 0) {
    return percentages;
  }

  const roundedPercentages = percentages.map((percentage) => roundValue(percentage, 2));
  const diff = roundValue(100 - roundedPercentages.reduce((sum, percentage) => sum + percentage, 0), 2);
  roundedPercentages[roundedPercentages.length - 1] = roundValue(
    roundedPercentages[roundedPercentages.length - 1] + diff,
    2,
  );
  return roundedPercentages;
}

function integrateSegment(data: DensitogramPoint[], startX: number, endX: number) {
  const segmentPoints = buildSegmentSeries(data, startX, endX);
  if (segmentPoints.length < 2) {
    return 0;
  }

  let area = 0;
  for (let index = 1; index < segmentPoints.length; index += 1) {
    const previous = segmentPoints[index - 1];
    const current = segmentPoints[index];
    area += ((previous.y + current.y) / 2) * (current.x - previous.x);
  }
  return area;
}

function buildSegmentSeries(
  data: DensitogramPoint[],
  startX: number,
  endX: number,
): DensitogramPoint[] {
  const middlePoints = data.filter((point) => point.x > startX && point.x < endX);
  return [
    { x: startX, y: interpolateY(data, startX) },
    ...middlePoints,
    { x: endX, y: interpolateY(data, endX) },
  ];
}

function findSegmentPeak(data: DensitogramPoint[], startX: number, endX: number) {
  const segmentPoints = buildSegmentSeries(data, startX, endX);
  if (segmentPoints.length === 0) {
    return { x: startX, y: 0 };
  }

  return segmentPoints.reduce(
    (peak, point) => (point.y > peak.y ? point : peak),
    segmentPoints[0],
  );
}

function interpolateY(data: DensitogramPoint[], targetX: number): number {
  if (data.length === 0) {
    return 0;
  }

  const firstPoint = data[0];
  const lastPoint = data[data.length - 1];
  if (targetX <= firstPoint.x) {
    return firstPoint.y;
  }
  if (targetX >= lastPoint.x) {
    return lastPoint.y;
  }

  for (let index = 1; index < data.length; index += 1) {
    const previousPoint = data[index - 1];
    const currentPoint = data[index];
    if (targetX > currentPoint.x) {
      continue;
    }

    const span = currentPoint.x - previousPoint.x;
    if (span === 0) {
      return currentPoint.y;
    }

    const ratio = (targetX - previousPoint.x) / span;
    return previousPoint.y + ((currentPoint.y - previousPoint.y) * ratio);
  }

  return lastPoint.y;
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}

function roundValue(value: number, decimals: number) {
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}
