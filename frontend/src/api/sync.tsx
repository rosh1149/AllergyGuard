import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, getToken } from "./client";
import { useAuth } from "../auth/AuthContext";

export interface DomainEventMsg {
  event_id: string;
  event_type: string;
  restaurant_id?: number | null;
  menu_item_id?: number | null;
  report_id?: number | null;
  payload?: Record<string, unknown>;
  created_at?: string | null;
}

export interface NotificationItem {
  id: number;
  event_type: string;
  title: string;
  message: string;
  link_url: string;
  entity_type: string;
  entity_id?: number | null;
  is_read: boolean;
  created_at?: string | null;
}

export type WsStatus = "connected" | "reconnecting" | "disconnected";

interface SyncContextValue {
  wsStatus: WsStatus;
  unreadCount: number;
  notifications: NotificationItem[];
  lastEvent: DomainEventMsg | null;
  refreshNotifications: () => Promise<void>;
  markRead: (id: number) => Promise<void>;
  markAllRead: () => Promise<void>;
  subscribeRoom: (room: string) => void;
  unsubscribeRoom: (room: string) => void;
  onEvent: (listener: (ev: DomainEventMsg) => void) => () => void;
}

const SyncContext = createContext<SyncContextValue | null>(null);

function wsUrlForToken(token: string): string {
  const apiBase = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");
  if (apiBase.startsWith("http")) {
    return `${apiBase.replace(/^http/, "ws")}/api/ws?token=${encodeURIComponent(token)}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/api/ws?token=${encodeURIComponent(token)}`;
}

export function SyncProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const [wsStatus, setWsStatus] = useState<WsStatus>("disconnected");
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [lastEvent, setLastEvent] = useState<DomainEventMsg | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const roomsRef = useRef<Set<string>>(new Set());
  const seenEventsRef = useRef<Set<string>>(new Set());
  const listenersRef = useRef<Set<(ev: DomainEventMsg) => void>>(new Set());
  const reconnectTimerRef = useRef<number | null>(null);
  const backoffRef = useRef(1000);

  const refreshNotifications = useCallback(async () => {
    if (!user) return;
    try {
      const data = await api<{ items: NotificationItem[]; unread_count: number }>(
        "/community/notifications?page_size=20"
      );
      setNotifications(data.items);
      setUnreadCount(data.unread_count);
    } catch {
      // Ignore transient network errors
    }
  }, [user]);

  const markRead = useCallback(async (id: number) => {
    await api(`/community/notifications/${id}/read`, { method: "POST" });
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    setUnreadCount((c) => Math.max(0, c - 1));
  }, []);

  const markAllRead = useCallback(async () => {
    await api("/community/notifications/read-all", { method: "POST" });
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    setUnreadCount(0);
  }, []);

  const subscribeRoom = useCallback((room: string) => {
    roomsRef.current.add(room);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: "subscribe", room }));
    }
  }, []);

  const unsubscribeRoom = useCallback((room: string) => {
    roomsRef.current.delete(room);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: "unsubscribe", room }));
    }
  }, []);

  const onEvent = useCallback((listener: (ev: DomainEventMsg) => void) => {
    listenersRef.current.add(listener);
    return () => {
      listenersRef.current.delete(listener);
    };
  }, []);

  useEffect(() => {
    if (!user) {
      setWsStatus("disconnected");
      setNotifications([]);
      setUnreadCount(0);
      return;
    }
    refreshNotifications();

    let cancelled = false;

    const connect = () => {
      if (cancelled) return;
      const token = getToken();
      if (!token) return;
      try {
        const ws = new WebSocket(wsUrlForToken(token));
        wsRef.current = ws;

        ws.onopen = () => {
          if (cancelled) {
            ws.close();
            return;
          }
          setWsStatus("connected");
          backoffRef.current = 1000;
          for (const room of roomsRef.current) {
            ws.send(JSON.stringify({ action: "subscribe", room }));
          }
        };

        ws.onmessage = (evt) => {
          try {
            const msg = JSON.parse(evt.data) as DomainEventMsg & { type?: string };
            if (!msg.event_id || !msg.event_type) return;
            if (seenEventsRef.current.has(msg.event_id)) return;
            seenEventsRef.current.add(msg.event_id);
            if (seenEventsRef.current.size > 500) {
              const first = seenEventsRef.current.values().next().value;
              if (first) seenEventsRef.current.delete(first);
            }
            setLastEvent(msg);
            refreshNotifications();
            for (const fn of listenersRef.current) {
              fn(msg);
            }
          } catch {
            // Ignore malformed frames
          }
        };

        ws.onclose = () => {
          if (cancelled) return;
          setWsStatus("reconnecting");
          const wait = backoffRef.current;
          backoffRef.current = Math.min(backoffRef.current * 2, 30000);
          reconnectTimerRef.current = window.setTimeout(connect, wait);
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch {
        setWsStatus("disconnected");
      }
    };

    connect();
    // Fallback polling when WebSocket is disconnected
    const poll = window.setInterval(() => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        refreshNotifications();
      }
    }, 30000);

    return () => {
      cancelled = true;
      window.clearInterval(poll);
      if (reconnectTimerRef.current) window.clearTimeout(reconnectTimerRef.current);
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [user, refreshNotifications]);

  return (
    <SyncContext.Provider
      value={{
        wsStatus,
        unreadCount,
        notifications,
        lastEvent,
        refreshNotifications,
        markRead,
        markAllRead,
        subscribeRoom,
        unsubscribeRoom,
        onEvent,
      }}
    >
      {children}
    </SyncContext.Provider>
  );
}

export function useSync(): SyncContextValue {
  const ctx = useContext(SyncContext);
  if (!ctx) {
    return {
      wsStatus: "disconnected",
      unreadCount: 0,
      notifications: [],
      lastEvent: null,
      refreshNotifications: async () => {},
      markRead: async () => {},
      markAllRead: async () => {},
      subscribeRoom: () => {},
      unsubscribeRoom: () => {},
      onEvent: () => () => {},
    };
  }
  return ctx;
}
