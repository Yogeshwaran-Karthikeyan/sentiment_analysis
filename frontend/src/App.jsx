/**
 * App.jsx — Main application layout.
 * Manages state, WebSocket connection, and data fetching.
 * Supports 28 GoEmotions + sentiment categories.
 */

import React, { useState, useEffect, useCallback } from 'react';

import Header from './components/Header';
import Sidebar from './components/Sidebar';
import KPICards from './components/KPICards';
import SentimentLineChart from './components/SentimentLineChart';
import SentimentDonutChart from './components/SentimentDonutChart';
import LiveFeedTable from './components/LiveFeedTable';
import useWebSocket from './hooks/useWebSocket';
import { fetchKPIs, fetchTrend, fetchRecent, fetchEmotions } from './services/api';

export default function App() {
  // ── State ────────────────────────────────────────────
  const [kpis, setKpis] = useState({
    total_posts: 0,
    dominant_sentiment: 'NEUTRAL',
    avg_confidence: 0,
    positive_count: 0,
    negative_count: 0,
    neutral_count: 0,
  });
  const [trendData, setTrendData] = useState([]);
  const [recentRecords, setRecentRecords] = useState([]);
  const [emotionCounts, setEmotionCounts] = useState({});
  const [filters, setFilters] = useState({
    platform: 'All',
    sentiment: 'All',
    timeWindow: 5,
  });
  const [activeTab, setActiveTab] = useState('Dashboard');

  // ── WebSocket ────────────────────────────────────────
  const { data: wsData, isConnected, lastUpdated } = useWebSocket();

  // ── Initial data fetch ───────────────────────────────
  const loadData = useCallback(async () => {
    try {
      const [kpiData, trend, recent, emotions] = await Promise.all([
        fetchKPIs(filters.timeWindow),
        fetchTrend(30, '1min'),
        fetchRecent(
          20,
          filters.platform === 'All' ? 'all' : filters.platform.toLowerCase(),
          filters.sentiment === 'All' ? 'all' : filters.sentiment.toUpperCase()
        ),
        fetchEmotions(filters.timeWindow),
      ]);
      setKpis(kpiData);
      setTrendData(trend);
      setRecentRecords(recent);
      setEmotionCounts(emotions);
    } catch (err) {
      console.error('Failed to load data:', err);
    }
  }, [filters]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // ── Handle WebSocket messages ────────────────────────
  useEffect(() => {
    if (!wsData) return;

    if (wsData.type === 'initial' || wsData.type === 'batch_update') {
      const { kpis: newKpis, trend, recent, emotion_counts } = wsData.data || {};
      if (newKpis) setKpis(newKpis);
      if (trend) setTrendData(trend);
      if (recent) setRecentRecords(recent);
      if (emotion_counts) setEmotionCounts(emotion_counts);
    }
  }, [wsData]);

  // ── Filter change handler ───────────────────────────
  const handleFilterChange = (newFilters) => {
    setFilters(newFilters);
  };

  // ── CSV Export ───────────────────────────────────────
  const handleExport = async () => {
    try {
      const records = await fetchRecent(
        500,
        filters.platform === 'All' ? 'all' : filters.platform.toLowerCase(),
        filters.sentiment === 'All' ? 'all' : filters.sentiment.toUpperCase()
      );

      if (!records || records.length === 0) {
        alert('No data to export');
        return;
      }

      const headers = [
        'id', 'text', 'platform', 'emotion_label', 'sentiment_label',
        'sentiment_score', 'posted_at', 'processed_at',
      ];
      const csvRows = [
        headers.join(','),
        ...records.map((r) =>
          headers
            .map((h) => {
              const val = r[h] || '';
              return typeof val === 'string' && (val.includes(',') || val.includes('"'))
                ? `"${val.replace(/"/g, '""')}"`
                : val;
            })
            .join(',')
        ),
      ];

      const blob = new Blob([csvRows.join('\n')], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `sentiment_export_${new Date().toISOString().slice(0, 19)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export failed:', err);
    }
  };

  return (
    <div className="flex min-h-screen bg-gray-950">
      <Sidebar
        filters={filters}
        onFilterChange={handleFilterChange}
        onExport={handleExport}
        isConnected={isConnected}
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />

      <main className="flex-1 ml-64 p-6 space-y-6">
        <Header isConnected={isConnected} lastUpdated={lastUpdated} />
        
        {activeTab === 'Dashboard' && (
          <>
            <KPICards kpis={kpis} />
            <LiveFeedTable records={recentRecords} />
          </>
        )}

        {activeTab === 'Analytics' && (
          <>
            <KPICards kpis={kpis} />
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2">
                <SentimentLineChart trendData={trendData} />
              </div>
              <div>
                <SentimentDonutChart kpis={kpis} emotionCounts={emotionCounts} />
              </div>
            </div>
          </>
        )}

        {activeTab === 'Settings' && (
          <div className="p-6 bg-gray-900/50 rounded-xl border border-gray-800/50 flex items-center justify-center h-64 w-full">
            <p className="text-gray-400 font-medium">Settings coming soon.</p>
          </div>
        )}
      </main>
    </div>
  );
}
