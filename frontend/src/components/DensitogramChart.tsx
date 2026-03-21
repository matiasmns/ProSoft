import Plot from "react-plotly.js";

import type { DensitogramPoint, FractionCode, FractionSegment } from "../types";

type Props = {
  data: DensitogramPoint[];
  segments: FractionSegment[];
};

const SEGMENT_COLORS: Record<FractionCode, { fill: string; stroke: string }> = {
  ALB: { fill: "rgba(11, 110, 201, 0.18)", stroke: "#0B6EC9" },
  A1: { fill: "rgba(56, 161, 105, 0.18)", stroke: "#2F855A" },
  A2: { fill: "rgba(221, 107, 32, 0.18)", stroke: "#C05621" },
  BET: { fill: "rgba(213, 63, 140, 0.18)", stroke: "#B83280" },
  GAM: { fill: "rgba(128, 90, 213, 0.18)", stroke: "#6B46C1" },
};

export function DensitogramChart({ data, segments }: Props) {
  const yMax = data.reduce((maxValue, point) => Math.max(maxValue, point.y), 0);
  const chartMaxY = yMax > 0 ? yMax * 1.18 : 1;
  const segmentTraces = segments.map((segment) => {
    const segmentPoints = buildSegmentSeries(data, segment.start_x, segment.end_x);
    return {
      x: segmentPoints.map((point) => point.x),
      y: segmentPoints.map((point) => point.y),
      type: "scatter",
      mode: "lines",
      line: { color: SEGMENT_COLORS[segment.code].stroke, width: 1.4 },
      fill: "tozeroy",
      fillcolor: SEGMENT_COLORS[segment.code].fill,
      hovertemplate:
        `<b>${segment.label}</b><br>` +
        `Fraccion ${segment.percentage.toFixed(2)}%<br>` +
        `Migracion %{x:.3f}<br>` +
        `Intensidad %{y:.3f}<extra>${segment.code}</extra>`,
      showlegend: false,
    };
  });
  const curveTrace = {
    x: data.map((point) => point.x),
    y: data.map((point) => point.y),
    type: "scatter",
    mode: "lines",
    line: { color: "#1D3557", width: 3 },
    hovertemplate: "<b>Densitograma</b><br>Migracion %{x:.3f}<br>Intensidad %{y:.3f}<extra></extra>",
    showlegend: false,
  };
  const boundaryShapes = segments.slice(0, -1).map((segment) => ({
    type: "line",
    x0: segment.end_x,
    x1: segment.end_x,
    y0: 0,
    y1: chartMaxY,
    line: {
      color: "rgba(75, 84, 98, 0.35)",
      width: 1,
      dash: "dot",
    },
  }));
  const annotations = segments.map((segment) => ({
    x: segment.peak_x,
    y: Math.min(chartMaxY * 0.95, segment.peak_y + (chartMaxY * 0.06)),
    text: `${segment.code}<br>${segment.percentage.toFixed(1)}%`,
    showarrow: false,
    font: {
      size: 11,
      color: SEGMENT_COLORS[segment.code].stroke,
    },
    bgcolor: "rgba(255,255,255,0.82)",
    bordercolor: SEGMENT_COLORS[segment.code].stroke,
    borderwidth: 1,
    borderpad: 3,
  }));

  return (
    <Plot
      data={[...segmentTraces, curveTrace]}
      layout={{
        title: { text: "Densitograma segmentado", font: { color: "#263B68" } },
        autosize: true,
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "#F8F8FB",
        font: { color: "#4B5462" },
        margin: { t: 52, r: 20, b: 40, l: 48 },
        xaxis: {
          title: "Migracion relativa",
          gridcolor: "#DFE5F1",
          linecolor: "#DFE5F1",
          tickformat: ".0%",
          range: [0, 1],
        },
        yaxis: {
          title: "Intensidad",
          gridcolor: "#DFE5F1",
          linecolor: "#DFE5F1",
          range: [0, chartMaxY],
        },
        shapes: boundaryShapes,
        annotations,
      }}
      config={{ displayModeBar: false, responsive: true }}
      style={{ width: "100%", height: "100%" }}
      useResizeHandler
    />
  );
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
    const currentPoint = data[index];
    const previousPoint = data[index - 1];
    if (targetX > currentPoint.x) {
      continue;
    }

    const xSpan = currentPoint.x - previousPoint.x;
    if (xSpan === 0) {
      return currentPoint.y;
    }

    const ratio = (targetX - previousPoint.x) / xSpan;
    return previousPoint.y + ((currentPoint.y - previousPoint.y) * ratio);
  }

  return lastPoint.y;
}
