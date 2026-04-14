/**
 * SentimentDonutChart.jsx — Emotion distribution donut chart.
 * Now shows top emotions instead of just positive/negative/neutral.
 */

import React, { useMemo } from 'react';
import Chart from 'react-apexcharts';

// Top emotion colors
const EMOTION_PALETTE = [
  '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4',
  '#ec4899', '#84cc16', '#f97316', '#6366f1', '#14b8a6',
  '#e11d48', '#a855f7', '#0ea5e9', '#eab308', '#64748b',
];

export default function SentimentDonutChart({ kpis, emotionCounts = {} }) {
  const { labels, series, colors } = useMemo(() => {
    const entries = Object.entries(emotionCounts || {});

    if (entries.length === 0) {
      // Fallback to sentiment if no emotion data
      return {
        labels: ['Positive', 'Negative', 'Neutral'],
        series: [
          kpis?.positive_count || 0,
          kpis?.negative_count || 0,
          kpis?.neutral_count || 0,
        ],
        colors: ['#10b981', '#ef4444', '#64748b'],
      };
    }

    // Sort by count descending, take top 10
    const sorted = entries.sort((a, b) => b[1] - a[1]).slice(0, 10);
    return {
      labels: sorted.map(([label]) => label.charAt(0).toUpperCase() + label.slice(1)),
      series: sorted.map(([, count]) => count),
      colors: EMOTION_PALETTE.slice(0, sorted.length),
    };
  }, [kpis, emotionCounts]);

  const chartOptions = {
    chart: {
      type: 'donut',
      background: 'transparent',
      animations: {
        enabled: true,
        easing: 'easeinout',
        speed: 600,
        dynamicAnimation: { speed: 350 },
      },
    },
    labels,
    colors,
    stroke: { show: false },
    dataLabels: {
      enabled: false,
    },
    plotOptions: {
      pie: {
        donut: {
          size: '60%',
          labels: {
            show: true,
            name: {
              show: true,
              color: '#94a3b8',
              fontSize: '13px',
            },
            value: {
              show: true,
              color: '#e2e8f0',
              fontSize: '20px',
              fontWeight: 700,
            },
            total: {
              show: true,
              label: 'Total',
              color: '#94a3b8',
              fontSize: '12px',
              formatter: (w) => {
                return w.globals.seriesTotals.reduce((a, b) => a + b, 0);
              },
            },
          },
        },
      },
    },
    legend: {
      position: 'bottom',
      fontSize: '11px',
      labels: { colors: '#94a3b8' },
      markers: { width: 8, height: 8, radius: 2 },
      itemMargin: { horizontal: 6, vertical: 3 },
    },
    theme: { mode: 'dark' },
    tooltip: {
      theme: 'dark',
      y: { formatter: (val) => `${val} posts` },
    },
  };

  return (
    <div className="glass-card p-5 rounded-2xl h-full">
      <h3 className="text-sm font-semibold text-gray-300 mb-3">
        Emotion Distribution
      </h3>
      <Chart
        options={chartOptions}
        series={series}
        type="donut"
        height={310}
      />
    </div>
  );
}
