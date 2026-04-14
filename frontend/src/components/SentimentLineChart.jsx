/**
 * SentimentLineChart — Recharts line chart showing sentiment trends over time.
 */

import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend
} from 'recharts';

// Safe time formatter — handles edge cases without crashing
function formatTime(value) {
  if (!value) return '';
  try {
    const d = new Date(value);
    if (isNaN(d.getTime())) return String(value);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return String(value);
  }
}

// Custom tooltip component with safe null handling
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;

  return (
    <div className="bg-gray-900/95 backdrop-blur-sm border border-gray-700 rounded-xl p-3 shadow-xl">
      <p className="text-xs text-gray-400 mb-2 font-mono">
        {formatTime(label)}
      </p>
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-sm">
          <div
            className="w-2.5 h-2.5 rounded-full"
            style={{ backgroundColor: entry.color }}
          />
          <span className="text-gray-300">{entry.name}:</span>
          <span className="font-bold text-gray-100">{entry.value ?? 0}</span>
        </div>
      ))}
    </div>
  );
}

export default function SentimentLineChart({ trendData }) {
  const data = (trendData || []).map((point) => ({
    ...point,
    displayTime: formatTime(point.time_bucket),
  }));

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-200">
          Sentiment Trend
        </h2>
        <span className="text-xs text-gray-500">Last 30 minutes</span>
      </div>

      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
          <XAxis
            dataKey="displayTime"
            stroke="#4b5563"
            tick={{ fill: '#6b7280', fontSize: 11 }}
            axisLine={{ stroke: '#374151' }}
          />
          <YAxis
            stroke="#4b5563"
            tick={{ fill: '#6b7280', fontSize: 11 }}
            axisLine={{ stroke: '#374151' }}
            allowDecimals={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            wrapperStyle={{ paddingTop: '12px' }}
            formatter={(value) => (
              <span className="text-xs text-gray-400">{value}</span>
            )}
          />
          <Line
            type="monotone"
            dataKey="positive"
            name="Positive"
            stroke="#22c55e"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 5, fill: '#22c55e', stroke: '#030712', strokeWidth: 2 }}
            animationDuration={500}
          />
          <Line
            type="monotone"
            dataKey="negative"
            name="Negative"
            stroke="#ef4444"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 5, fill: '#ef4444', stroke: '#030712', strokeWidth: 2 }}
            animationDuration={500}
          />
          <Line
            type="monotone"
            dataKey="neutral"
            name="Neutral"
            stroke="#6b7280"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 5, fill: '#6b7280', stroke: '#030712', strokeWidth: 2 }}
            animationDuration={500}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
