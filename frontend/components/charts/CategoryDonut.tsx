"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

const palette = ["#ef5d5a", "#f5ad42", "#45a5ff", "#5ed3a1", "#7f8cff"];

export default function CategoryDonut({
  data,
}: {
  data: Array<{ name: string; value: number }>;
}) {
  return (
    <div style={{ width: "100%", height: 220 }}>
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={52} outerRadius={82} paddingAngle={2}>
            {data.map((slice, idx) => (
              <Cell key={`${slice.name}-${idx}`} fill={palette[idx % palette.length]} />
            ))}
          </Pie>
          <Tooltip />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
