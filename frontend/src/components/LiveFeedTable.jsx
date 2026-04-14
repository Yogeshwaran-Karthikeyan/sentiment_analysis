/**
 * LiveFeedTable.jsx — Scrollable table with emotion-aware badges.
 * Shows recent posts with color-coded emotion labels.
 */

import React from 'react';
import { MessageSquare } from 'lucide-react';
import { format } from 'date-fns';

// Emotion to color mapping (grouped by sentiment)
const EMOTION_COLORS = {
  // Positive (greens & warm tones)
  admiration: { bg: 'bg-emerald-500/20', text: 'text-emerald-400', emoji: '🤩' },
  amusement: { bg: 'bg-green-500/20', text: 'text-green-400', emoji: '😄' },
  approval: { bg: 'bg-teal-500/20', text: 'text-teal-400', emoji: '👍' },
  caring: { bg: 'bg-pink-500/20', text: 'text-pink-400', emoji: '🤗' },
  curiosity: { bg: 'bg-cyan-500/20', text: 'text-cyan-400', emoji: '🤔' },
  desire: { bg: 'bg-rose-500/20', text: 'text-rose-400', emoji: '😍' },
  excitement: { bg: 'bg-amber-500/20', text: 'text-amber-400', emoji: '🎉' },
  gratitude: { bg: 'bg-lime-500/20', text: 'text-lime-400', emoji: '🙏' },
  joy: { bg: 'bg-yellow-500/20', text: 'text-yellow-400', emoji: '😊' },
  love: { bg: 'bg-red-400/20', text: 'text-red-400', emoji: '❤️' },
  optimism: { bg: 'bg-sky-500/20', text: 'text-sky-400', emoji: '🌟' },
  pride: { bg: 'bg-violet-500/20', text: 'text-violet-400', emoji: '🦁' },
  relief: { bg: 'bg-emerald-400/20', text: 'text-emerald-300', emoji: '😌' },
  surprise: { bg: 'bg-fuchsia-500/20', text: 'text-fuchsia-400', emoji: '😲' },
  // Negative (reds & dark tones)
  anger: { bg: 'bg-red-600/20', text: 'text-red-500', emoji: '😡' },
  annoyance: { bg: 'bg-orange-600/20', text: 'text-orange-400', emoji: '😒' },
  disappointment: { bg: 'bg-stone-500/20', text: 'text-stone-400', emoji: '😞' },
  disapproval: { bg: 'bg-red-500/20', text: 'text-red-400', emoji: '👎' },
  disgust: { bg: 'bg-lime-600/20', text: 'text-lime-500', emoji: '🤢' },
  embarrassment: { bg: 'bg-pink-600/20', text: 'text-pink-400', emoji: '😳' },
  fear: { bg: 'bg-purple-600/20', text: 'text-purple-400', emoji: '😨' },
  grief: { bg: 'bg-slate-600/20', text: 'text-slate-400', emoji: '😢' },
  nervousness: { bg: 'bg-amber-600/20', text: 'text-amber-400', emoji: '😰' },
  remorse: { bg: 'bg-indigo-600/20', text: 'text-indigo-400', emoji: '😔' },
  sadness: { bg: 'bg-blue-600/20', text: 'text-blue-400', emoji: '😢' },
  // Neutral
  confusion: { bg: 'bg-gray-500/20', text: 'text-gray-400', emoji: '😕' },
  realization: { bg: 'bg-indigo-500/20', text: 'text-indigo-400', emoji: '💡' },
  neutral: { bg: 'bg-gray-500/20', text: 'text-gray-400', emoji: '😐' },
};

const SENTIMENT_ROW_COLORS = {
  POSITIVE: 'border-l-emerald-500/40',
  NEGATIVE: 'border-l-red-500/40',
  NEUTRAL: 'border-l-gray-500/40',
};

function EmotionBadge({ emotion }) {
  const style = EMOTION_COLORS[emotion] || EMOTION_COLORS.neutral;
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium ${style.bg} ${style.text}`}>
      <span>{style.emoji}</span>
      {emotion}
    </span>
  );
}

function SentimentPill({ sentiment }) {
  const colors = {
    POSITIVE: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    NEGATIVE: 'bg-red-500/15 text-red-400 border-red-500/30',
    NEUTRAL: 'bg-gray-500/15 text-gray-400 border-gray-500/30',
  };
  return (
    <span className={`text-[10px] px-1.5 py-0.5 rounded border ${colors[sentiment] || colors.NEUTRAL}`}>
      {sentiment}
    </span>
  );
}

export default function LiveFeedTable({ records }) {
  return (
    <div className="glass-card p-5 rounded-2xl">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-5 h-5 text-brand-400" />
          <h2 className="text-lg font-semibold text-white">Live Feed</h2>
        </div>
        <span className="text-xs text-gray-500">
          Showing last {records.length} posts
        </span>
      </div>

      {/* Table */}
      <div className="overflow-y-auto max-h-[400px] custom-scrollbar">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-gray-900/95 backdrop-blur">
            <tr className="text-gray-400 text-xs uppercase tracking-wider">
              <th className="text-left py-3 px-3 w-24">Time</th>
              <th className="text-left py-3 px-2 w-20">Platform</th>
              <th className="text-left py-3 px-2">Text</th>
              <th className="text-center py-3 px-2 w-36">Emotion</th>
              <th className="text-center py-3 px-2 w-20">Sentiment</th>
              <th className="text-right py-3 px-3 w-16">Score</th>
            </tr>
          </thead>
          <tbody>
            {records.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-12 text-gray-500">
                  <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-30" />
                  <p>Waiting for data...</p>
                  <p className="text-xs mt-1">Start the producer to see live results</p>
                </td>
              </tr>
            ) : (
              records.map((record, idx) => {
                const emotion = record.emotion_label || 'neutral';
                const sentiment = record.sentiment_label || 'NEUTRAL';
                const borderColor = SENTIMENT_ROW_COLORS[sentiment] || SENTIMENT_ROW_COLORS.NEUTRAL;

                return (
                  <tr
                    key={record.id || idx}
                    className={`border-l-2 ${borderColor} border-b border-gray-800/50 hover:bg-gray-800/30 transition-all duration-200 animate-slide-in`}
                    style={{ animationDelay: `${idx * 30}ms` }}
                  >
                    <td className="py-2.5 px-3 text-gray-400 text-xs whitespace-nowrap">
                      {record.processed_at
                        ? format(new Date(record.processed_at), 'HH:mm:ss')
                        : '--:--'}
                    </td>
                    <td className="py-2.5 px-2">
                      <span className="text-xs text-gray-300 capitalize">
                        {record.platform}
                      </span>
                    </td>
                    <td className="py-2.5 px-2 text-gray-300 truncate max-w-[300px]">
                      {record.text}
                    </td>
                    <td className="py-2.5 px-2 text-center">
                      <EmotionBadge emotion={emotion} />
                    </td>
                    <td className="py-2.5 px-2 text-center">
                      <SentimentPill sentiment={sentiment} />
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono text-xs text-gray-400">
                      {(record.sentiment_score || 0).toFixed(2)}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
