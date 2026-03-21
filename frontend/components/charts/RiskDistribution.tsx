"use client";

import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const colors = ["#37c27c", "#45a5ff", "#f5ad42", "#ef5d5a"];

export default function RiskDistribution({
  data,
}: {
  data: Array<{ bucket: string; count: number }>;
}) {
  return (
    <div style={{ width: "100%", height: 220 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <XAxis dataKey="bucket" stroke="#88a4cc" />
          <YAxis stroke="#88a4cc" />
          <Tooltip />
          <Bar dataKey="count" radius={[6, 6, 0, 0]}>
            {data.map((item, index) => (
              <Cell key={`${item.bucket}-${index}`} fill={colors[index % colors.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
