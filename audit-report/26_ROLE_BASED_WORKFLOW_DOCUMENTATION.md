# Role-Based Workflow Documentation

## 1. Approval State Transitions (`VALID_REPORT_TRANSITIONS`)
- `SUBMITTED` → `UNDER_REVIEW`, `RESTAURANT_RESPONDED`, `CORRECTION_PROPOSED`, `ADMIN_REVIEW_REQUIRED`, `DISPUTED`, `REJECTED`
- `UNDER_REVIEW` → `RESTAURANT_RESPONDED`, `CORRECTION_PROPOSED`, `ADMIN_REVIEW_REQUIRED`, `DISPUTED`, `APPROVED`, `REJECTED`, `RESOLVED`
- `RESTAURANT_RESPONDED` → `CORRECTION_PROPOSED`, `ADMIN_REVIEW_REQUIRED`, `DISPUTED`, `APPROVED`, `REJECTED`, `RESOLVED`
- `CORRECTION_PROPOSED` → `ADMIN_REVIEW_REQUIRED`, `APPROVED`, `REJECTED`, `DISPUTED`
- `ADMIN_REVIEW_REQUIRED` → `APPROVED`, `REJECTED`, `DISPUTED`, `UNDER_REVIEW`, `RESOLVED`
- `DISPUTED` → `ADMIN_REVIEW_REQUIRED`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `RESOLVED`
- `APPROVED` → `RESOLVED`
- `REJECTED` → `ADMIN_REVIEW_REQUIRED`, `RESOLVED`
- `RESOLVED` → terminal

## 2. Role Permissions
- **Admin (`UserRole.admin`)**: Full moderation (`approve`, `reject`, `request_info`, `escalate_dispute`, `flag`, `resolve`), direct shared declaration updates, full audit log access.
- **Restaurant (`UserRole.restaurant` + `RestaurantMembership`)**: Scoped strictly to their `restaurant_id`; `staff` can view reports/analytics/history; `manager`/`owner` can respond, propose corrections, and update declarations.
- **Customer (`UserRole.customer`)**: Search & conservative discovery, follow/favorite restaurants & dishes, submit experience reports, view public insights & own reports, manage notification preferences.
