/**
 * Header Component — app title, pulse indicator, live clock, WS status.
 */

import React, { useState, useEffect } from 'react';
import { Activity, Wifi, WifiOff, Clock } from 'lucide-react';
import { format } from 'date-fns';

export default function Header({ isConnected, lastUpdated }) {
  const [currentTime, setCurrentTime] = useState(new Date());

  // Update clock every second
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  // Calculate "last updated X seconds ago"
  const getTimeSinceUpdate = () => {
    if (!lastUpdated) return 'Waiting for data...';
    const seconds = Math.floor((currentTime - lastUpdated) / 1000);
    if (seconds < 5) return 'Just now';
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    return `${minutes}m ago`;
  };

  return (
    <header className="glass-card px-6 py-4 flex items-center justify-between">
      {/* Left — Title & Pulse */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <Activity className="w-7 h-7 text-brand-400" />
          <h1 className="text-2xl font-bold bg-gradient-to-r from-brand-400 to-purple-400 bg-clip-text text-transparent">
            SentimentStream
          </h1>
        </div>
        {/* Pulse dot indicator */}
        <div
          className={`pulse-dot ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}
          title={isConnected ? 'Connected' : 'Disconnected'}
        />
      </div>

      {/* Center — Live Clock */}
      <div className="hidden md:flex items-center gap-2 text-gray-400">
        <Clock className="w-4 h-4" />
        <span className="text-sm font-mono">
          {format(currentTime, 'MMM dd, yyyy HH:mm:ss')}
        </span>
      </div>

      {/* Right — Last Updated & Connection Status */}
      <div className="flex items-center gap-4">
        <span className="text-xs text-gray-500">
          Last updated: {getTimeSinceUpdate()}
        </span>

        {/* WebSocket status badge */}
        <div
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-300 ${
            isConnected
              ? 'bg-green-500/10 text-green-400 border border-green-500/30'
              : 'bg-red-500/10 text-red-400 border border-red-500/30'
          }`}
        >
          {isConnected ? (
            <Wifi className="w-3.5 h-3.5" />
          ) : (
            <WifiOff className="w-3.5 h-3.5" />
          )}
          {isConnected ? 'Live' : 'Offline'}
        </div>
      </div>
    </header>
  );
}
