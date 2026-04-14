/**
 * Custom WebSocket hook — auto-reconnect with retry logic.
 * Returns: { data, isConnected, lastUpdated }
 */

import { useState, useEffect, useRef, useCallback } from 'react';

const WS_URL = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`;
const MAX_RETRIES = 5;
const RETRY_DELAY = 3000; // 3 seconds

export default function useWebSocket() {
  const [data, setData] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);

  const wsRef = useRef(null);
  const retriesRef = useRef(0);
  const reconnectTimerRef = useRef(null);

  const connect = useCallback(() => {
    // Don't exceed max retries
    if (retriesRef.current >= MAX_RETRIES) {
      console.warn(`WebSocket: max retries (${MAX_RETRIES}) reached. Giving up.`);
      return;
    }

    const ws = new WebSocket(`${WS_URL}/ws/live`);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected ✓');
      setIsConnected(true);
      retriesRef.current = 0; // Reset retries on successful connect
    };

    ws.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data);
        setData(parsed);
        setLastUpdated(new Date());
      } catch (err) {
        console.error('WebSocket: failed to parse message', err);
      }
    };

    ws.onclose = (event) => {
      console.log(`WebSocket closed (code: ${event.code})`);
      setIsConnected(false);
      wsRef.current = null;

      // Auto-reconnect unless explicitly closed
      if (event.code !== 1000) {
        retriesRef.current += 1;
        console.log(
          `WebSocket: reconnecting in ${RETRY_DELAY / 1000}s ` +
          `(attempt ${retriesRef.current}/${MAX_RETRIES})...`
        );
        reconnectTimerRef.current = setTimeout(connect, RETRY_DELAY);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      ws.close();
    };
  }, []);

  useEffect(() => {
    connect();

    // Cleanup on unmount
    return () => {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close(1000, 'Component unmounted');
      }
    };
  }, [connect]);

  return { data, isConnected, lastUpdated };
}
