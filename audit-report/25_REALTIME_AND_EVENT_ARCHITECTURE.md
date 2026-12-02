# Real-Time & Event Architecture

```
API Mutation (Admin / Restaurant / Customer)
   │
   ├─► 1. Validate RBAC, state transition, optimistic version
   ├─► 2. Write DB changes + AuditRecord + Notification + DomainEvent
   ├─► 3. db.commit()   <── Transaction commits BEFORE broadcast
   │
   ▼
ws_manager.broadcast_event(event, target_rooms, target_user_ids)
   ├─► user:<id>               (targeted personal notifications)
   ├─► role:admin              (moderation & dispute events)
   ├─► restaurant:<id>         (restaurant staff reports/updates)
   └─► public:dish:<id> / public:restaurant:<id> (non-private published updates)
   │
   ▼
Frontend SyncProvider (frontend/src/api/sync.tsx)
   ├─► Deduplicates by event_id
   ├─► Refreshes NotificationBell unread count
   ├─► Invokes page listeners -> re-fetches active queries
   └─► Disconnected? Exponential backoff reconnect + 30s polling fallback
```

### Single-Instance Limitation
`ConnectionManager` (`backend/app/realtime/manager.py`) stores active WebSocket connections in-memory per FastAPI worker process. Multi-worker deployments should back `broadcast_event` with PostgreSQL `LISTEN/NOTIFY` or Redis Pub/Sub.
