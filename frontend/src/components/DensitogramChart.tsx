import Plot from "react-plotly.js";

import type { DensitogramPoint } from "../types";

type Props = {
  data: DensitogramPoint[];
};

export function DensitogramChart({ data }: Props) {
  return (
    <Plot
      data={[
        {
          x: data.map((point) => point.x),
          y: data.map((point) => point.y),
          type: "scatter",
          mode: "lines",
          line: { color: "#1D7ADA", width: 3 },
          fill: "tozeroy",
          fillcolor: "rgba(29, 122, 218, 0.12)",
        },
      ]}
      layout={{
        title: { text: "Densitograma", font: { color: "#263B68" } },
        autosize: true,
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "#F8F8FB",
        font: { color: "#4B5462" },
        margin: { t: 52, r: 20, b: 40, l: 48 },
        xaxis: { title: "Migracion relativa", gridcolor: "#DFE5F1", linecolor: "#DFE5F1" },
        yaxis: { title: "Intensidad", gridcolor: "#DFE5F1", linecolor: "#DFE5F1" },
      }}
      config={{ displayModeBar: false, responsive: true }}
      style={{ width: "100%", height: "100%" }}
      useResizeHandler
    />
  );
}
