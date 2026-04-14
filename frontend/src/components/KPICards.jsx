/**
 * KPICards Component — 3 animated metric cards with sentiment glow.
 */

import React from 'react';
import { TrendingUp, TrendingDown, Hash, Target, BarChart3 } from 'lucide-react';

// Circular progress ring SVG for confidence score
function ConfidenceRing({ value }) {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (value / 100) * circumference;
  const percentage = Math.round(value * 100);

  // Color based on confidence level
  const getColor = () => {
    if (value >= 0.8) return '#22c55e';
    if (value >= 0.6) return '#eab308';
    return '#ef4444';
  };

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg className="progress-ring w-24 h-24" viewBox="0 0 80 80">
        {/* Background circle */}
        <circle
          cx="40" cy="40" r={radius}
          fill="none"
          stroke="#1f2937"
          strokeWidth="6"
        />
        {/* Progress circle */}
        <circle
          className="progress-ring__circle"
          cx="40" cy="40" r={radius}
          fill="none"
          stroke={getColor()}
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      {/* Center percentage */}
      <span className="absolute text-lg font-bold text-gray-100">
        {percentage}%
      </span>
    </div>
  );
}

// Emoji for dominant sentiment
const sentimentEmoji = {
  POSITIVE: '😊',
  NEGATIVE: '😠',
  NEUTRAL: '😐',
};

// Glow animation class for sentiment
const glowClass = {
  POSITIVE: 'animate-glow-green',
  NEGATIVE: 'animate-glow-red',
  NEUTRAL: 'animate-glow-gray',
};

// Badge color for sentiment
const badgeClass = {
  POSITIVE: 'bg-green-500/20 text-green-400 border-green-500/30',
  NEGATIVE: 'bg-red-500/20 text-red-400 border-red-500/30',
  NEUTRAL: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
};

export default function KPICards({ kpis }) {
  const {
    total_posts = 0,
    dominant_sentiment = 'NEUTRAL',
    avg_confidence = 0,
    positive_count = 0,
    negative_count = 0,
    neutral_count = 0,
  } = kpis || {};

  const dominantKey = dominant_sentiment || 'NEUTRAL';

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {/* Card 1 — Total Posts Analyzed */}
      <div className={`glass-card-hover p-6 ${glowClass[dominantKey]}`}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-lg bg-brand-500/20">
              <Hash className="w-5 h-5 text-brand-400" />
            </div>
            <span className="text-sm font-medium text-gray-400">Total Posts Analyzed</span>
          </div>
          <TrendingUp className="w-4 h-4 text-green-400" />
        </div>
        <div className="flex items-end gap-2">
          <span className="text-4xl font-bold text-gray-100">
            {total_posts.toLocaleString()}
          </span>
        </div>
        <div className="mt-3 flex gap-3 text-xs text-gray-500">
          <span className="text-green-400">+{positive_count} pos</span>
          <span className="text-red-400">+{negative_count} neg</span>
          <span className="text-gray-400">+{neutral_count} neu</span>
        </div>
      </div>

      {/* Card 2 — Dominant Sentiment */}
      <div className={`glass-card-hover p-6 ${glowClass[dominantKey]}`}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-lg bg-purple-500/20">
              <Target className="w-5 h-5 text-purple-400" />
            </div>
            <span className="text-sm font-medium text-gray-400">Dominant Sentiment</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-5xl">{sentimentEmoji[dominantKey] || '😐'}</span>
          <div>
            <span
              className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-bold border ${badgeClass[dominantKey]}`}
            >
              {dominantKey}
            </span>
            <p className="text-xs text-gray-500 mt-1">Based on last 5 minutes</p>
          </div>
        </div>
      </div>

      {/* Card 3 — Avg Confidence Score */}
      <div className={`glass-card-hover p-6 ${glowClass[dominantKey]}`}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-lg bg-cyan-500/20">
              <BarChart3 className="w-5 h-5 text-cyan-400" />
            </div>
            <span className="text-sm font-medium text-gray-400">Avg Confidence</span>
          </div>
        </div>
        <div className="flex items-center justify-between">
          <div>
            <span className="text-3xl font-bold text-gray-100">
              {(avg_confidence * 100).toFixed(1)}%
            </span>
            <p className="text-xs text-gray-500 mt-1">Model certainty</p>
          </div>
          <ConfidenceRing value={avg_confidence} />
        </div>
      </div>
    </div>
  );
}
