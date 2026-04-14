/**
 * Sidebar — navigation, filters, export, and status indicators.
 */

import React from 'react';
import {
  LayoutDashboard, BarChart2, Settings,
  Download, Radio, Zap, Filter
} from 'lucide-react';

const NAV_ITEMS = [
  { icon: LayoutDashboard, label: 'Dashboard' },
  { icon: BarChart2, label: 'Analytics' },
  { icon: Settings, label: 'Settings' },
];

// Platform filter options
const PLATFORMS = ['All', 'Twitter', 'Reddit'];

// Sentiment filter options
const SENTIMENTS = ['All', 'Positive', 'Negative', 'Neutral'];

// Time window options (minutes)
const TIME_WINDOWS = [5, 15, 30, 60];

export default function Sidebar({
  filters,
  onFilterChange,
  onExport,
  isConnected,
  activeTab = 'Dashboard',
  onTabChange,
}) {
  const {
    platform = 'All',
    sentiment = 'All',
    timeWindow = 5,
  } = filters || {};

  return (
    <aside className="w-64 h-screen bg-gray-900/80 backdrop-blur-xl border-r border-gray-800/50 flex flex-col fixed left-0 top-0 z-20">
      {/* Logo / Brand */}
      <div className="px-5 py-6 border-b border-gray-800/50">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center">
            <Zap className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-100">SentimentStream</h2>
            <p className="text-[10px] text-gray-500 uppercase tracking-widest">
              Real-Time Analytics
            </p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="px-3 py-4 border-b border-gray-800/50">
        {NAV_ITEMS.map(({ icon: Icon, label }) => {
          const active = activeTab === label;
          return (
            <button
              key={label}
              onClick={() => onTabChange?.(label)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 mb-1 ${
                active
                  ? 'bg-brand-500/15 text-brand-400 border border-brand-500/20'
                  : 'text-gray-500 hover:text-gray-300 hover:bg-gray-800/50'
              }`}
            >
              <Icon className="w-4.5 h-4.5" />
              {label}
            </button>
          );
        })}
      </nav>

      {/* Filters */}
      <div className="px-4 py-4 flex-1 overflow-y-auto">
        <div className="flex items-center gap-2 mb-4">
          <Filter className="w-4 h-4 text-gray-500" />
          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
            Filters
          </span>
        </div>

        {/* Platform filter */}
        <div className="mb-5">
          <label className="block text-xs text-gray-500 mb-2">Platform</label>
          <div className="flex gap-1">
            {PLATFORMS.map((p) => (
              <button
                key={p}
                onClick={() => onFilterChange?.({ ...filters, platform: p })}
                className={`flex-1 px-2 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 ${
                  platform === p
                    ? 'bg-brand-500/20 text-brand-400 border border-brand-500/30'
                    : 'bg-gray-800/50 text-gray-500 hover:text-gray-300 border border-transparent'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {/* Sentiment filter */}
        <div className="mb-5">
          <label className="block text-xs text-gray-500 mb-2">Sentiment</label>
          <div className="grid grid-cols-2 gap-1">
            {SENTIMENTS.map((s) => {
              const colorMap = {
                All: 'brand',
                Positive: 'green',
                Negative: 'red',
                Neutral: 'gray',
              };
              const color = colorMap[s];
              const isActive = sentiment === s;

              return (
                <button
                  key={s}
                  onClick={() => onFilterChange?.({ ...filters, sentiment: s })}
                  className={`px-2 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 ${
                    isActive
                      ? `bg-${color}-500/20 text-${color}-400 border border-${color}-500/30`
                      : 'bg-gray-800/50 text-gray-500 hover:text-gray-300 border border-transparent'
                  }`}
                  style={
                    isActive
                      ? {
                          backgroundColor: `var(--tw-${color}-500-20, rgba(99,102,241,0.2))`,
                        }
                      : undefined
                  }
                >
                  {s}
                </button>
              );
            })}
          </div>
        </div>

        {/* Time window */}
        <div className="mb-5">
          <label className="block text-xs text-gray-500 mb-2">Time Window</label>
          <div className="flex gap-1">
            {TIME_WINDOWS.map((t) => (
              <button
                key={t}
                onClick={() => onFilterChange?.({ ...filters, timeWindow: t })}
                className={`flex-1 px-2 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 ${
                  timeWindow === t
                    ? 'bg-brand-500/20 text-brand-400 border border-brand-500/30'
                    : 'bg-gray-800/50 text-gray-500 hover:text-gray-300 border border-transparent'
                }`}
              >
                {t}m
              </button>
            ))}
          </div>
        </div>

        {/* Export button */}
        <button
          onClick={onExport}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gray-800/80 hover:bg-gray-700/80 text-gray-300 text-sm font-medium transition-all duration-200 border border-gray-700/50 hover:border-gray-600/50"
        >
          <Download className="w-4 h-4" />
          Export CSV
        </button>
      </div>

      {/* Status indicators */}
      <div className="px-4 py-4 border-t border-gray-800/50 space-y-2.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Radio className="w-3.5 h-3.5 text-gray-500" />
            <span className="text-xs text-gray-500">Kafka</span>
          </div>
          <span
            className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium ${
              isConnected
                ? 'bg-green-500/20 text-green-400'
                : 'bg-red-500/20 text-red-400'
            }`}
          >
            {isConnected ? 'Connected' : 'Offline'}
          </span>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Zap className="w-3.5 h-3.5 text-gray-500" />
            <span className="text-xs text-gray-500">Spark</span>
          </div>
          <span
            className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium ${
              isConnected
                ? 'bg-green-500/20 text-green-400'
                : 'bg-yellow-500/20 text-yellow-400'
            }`}
          >
            {isConnected ? 'Streaming' : 'Idle'}
          </span>
        </div>
      </div>
    </aside>
  );
}
