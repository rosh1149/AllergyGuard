# Database & API Changes — Community Intelligence

**Migration:** `backend/migrations/versions/0005_community_intelligence.py` (`revision="0005"`, `down_revision="0004"`)

---

## 1. Database Schema Changes

### Enriched Existing Tables
- `recipe_versions`: added `preparation_notes`, `supplier_info`, `declaration_source`
- `ingredient_records`: added `quantity_label`
- `audit_records`: added `user_role`, `previous_value`, `new_value`, `reason`, `approval_status`, `related_event_id`

### New Tables (`backend/app/models/community.py`)
- `community_reports` (indexed on `(restaurant_id, status)`, `(menu_item_id, created_at)`, `submission_hash`)
- `restaurant_report_responses` (FK `community_reports.id`)
- `moderation_decisions` (FK `community_reports.id`, `recipe_versions.id`)
- `notifications` (indexed on `(user_id, is_read, created_at)`)
- `notification_preferences` (unique `user_id`)
- `user_restaurant_follows` (unique `(user_id, restaurant_id)`)
- `user_dish_follows` (unique `(user_id, menu_item_id)`)
- `domain_events` (unique `event_id`)

---

## 2. API Endpoints (`backend/app/api/routes/community.py`)

- **WebSocket:** `WS /api/ws`
- **Public / Customer:**
  - `GET /api/community/restaurants/{restaurant_id}/dishes/{menu_item_id}/insights`
  - `GET /api/community/discovery`
  - `GET /api/community/follows`, `POST/DELETE /api/community/follows/restaurants/{restaurant_id}`, `POST/DELETE /api/community/follows/dishes/{menu_item_id}`
  - `POST /api/community/reports`, `GET /api/community/reports/mine`
- **Restaurant:**
  - `GET /api/community/restaurant/reports`
  - `POST /api/community/restaurant/reports/{report_id}/respond`
  - `PUT /api/community/restaurant/menu/{menu_item_id}/declaration`
  - `GET /api/community/restaurant/menu/{menu_item_id}/history`
  - `GET /api/community/restaurant/analytics`
- **Admin:**
  - `GET /api/community/admin/reports`
  - `POST /api/community/admin/reports/{report_id}/moderate`
  - `PUT /api/community/admin/restaurants/{restaurant_id}/menu/{menu_item_id}/declaration`
  - `GET /api/community/admin/audit`
- **Notifications:**
  - `GET /api/community/notifications`, `GET /api/community/notifications/unread-count`
  - `POST /api/community/notifications/{notification_id}/read`, `POST /api/community/notifications/read-all`
  - `GET/PUT /api/community/notifications/preferences`
