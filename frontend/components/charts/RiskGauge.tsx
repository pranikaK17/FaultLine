"use client";

import { PolarAngleAxis, RadialBar, RadialBarChart, ResponsiveContainer } from "recharts";
import { RiskLevel } from "@/types";

const COLOR_BY_LEVEL: Record<RiskLevel, string> = {
  low: "#37c27c",
  medium: "#45a5ff",
  high: "#f5ad42",
  critical: "#ef5d5a",
};

export default function RiskGauge({ score, level }: { score: number; level: RiskLevel }) {
  const clamped = Math.max(0, Math.min(100, score));
  const data = [{ name: "risk", value: clamped, fill: COLOR_BY_LEVEL[level] }];

  return (
    <div style={{ width: 170, height: 170, position: "relative" }}>
      <ResponsiveContainer>
        <RadialBarChart
          data={data}
          innerRadius="66%"
          outerRadius="100%"
          startAngle={210}
          endAngle={-30}
          barSize={14}
        >
          <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
          <RadialBar dataKey="value" cornerRadius={8} background />
        </RadialBarChart>
      </ResponsiveContainer>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "grid",
          placeItems: "center",
          fontWeight: 700,
          fontSize: "1.3rem",
        }}
      >
        {clamped}
      </div>
    </div>
  );
}
