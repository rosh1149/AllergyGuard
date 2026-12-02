import { useEffect, useId, useState, type ReactNode } from "react";
import type { Outcome } from "../api/types";
import { useI18n } from "../i18n/I18nContext";
import { CheckCircleIcon, ChevronDownIcon, OutcomeIcon } from "./Icons";

export const OUTCOME_LABELS: Record<Outcome, string> = {
  PRESENT: "Present",
  POSSIBLE_CROSS_CONTACT: "Possible cross-contact",
  UNKNOWN: "Unknown",
  NOT_LISTED_IN_VERIFIED_RECORDS: "Not listed in verified records",
};

export function OutcomeBadge({ outcome }: { outcome: Outcome }) {
  const { t } = useI18n();
  return (
    <span className={`badge o-${outcome}`}>
      <OutcomeIcon outcome={outcome} size={14} />
      <span>{t(`outcome_${outcome}`)}</span>
    </span>
  );
}

export function Spinner({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <div className="loading" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span>{label ?? t("loading")}</span>
    </div>
  );
}

export function Alert({
  kind = "info",
  title,
  children,
}: {
  kind?: "info" | "success" | "warn" | "error";
  title?: string;
  children: ReactNode;
}) {
  const role = kind === "error" ? "alert" : "status";
  return (
    <div className={`alert ${kind}`} role={role}>
      <span aria-hidden="true" style={{ marginTop: 2, flexShrink: 0 }}>
        {kind === "success" ? (
          <CheckCircleIcon size={18} />
        ) : kind === "error" ? (
          <OutcomeIcon outcome="PRESENT" size={18} />
        ) : kind === "warn" ? (
          <OutcomeIcon outcome="POSSIBLE_CROSS_CONTACT" size={18} />
        ) : (
          <OutcomeIcon outcome="NOT_LISTED_IN_VERIFIED_RECORDS" size={18} />
        )}
      </span>
      <div className="alert-body">
        {title && <strong style={{ display: "block", marginBottom: "0.2rem" }}>{title}</strong>}
        {children}
      </div>
    </div>
  );
}

export function ErrorAlert({ error }: { error: unknown }) {
  const { t } = useI18n();
  if (!error) return null;
  const raw = error instanceof Error ? error.message : String(error);
  const msg = /500|internal server error/i.test(raw) ? t("serverUnavailableError") : raw;
  return (
    <Alert kind="error">
      {msg}
    </Alert>
  );
}

export function Field({
  label,
  hint,
  required,
  children,
}: {
  label: string;
  hint?: ReactNode;
  required?: boolean;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span className="field-label">
        <span>
          {label}
          {required && <span className="req-mark" aria-hidden="true">*</span>}
        </span>
      </span>
      {children}
      {hint && <small className="field-hint">{hint}</small>}
    </label>
  );
}

export function PasswordInput({
  value,
  onChange,
  required,
  minLength,
  autoComplete,
  placeholder,
}: {
  value: string;
  onChange: (val: string) => void;
  required?: boolean;
  minLength?: number;
  autoComplete?: string;
  placeholder?: string;
}) {
  const [show, setShow] = useState(false);
  const { t } = useI18n();
  return (
    <div className="input-wrap">
      <input
        type={show ? "text" : "password"}
        required={required}
        minLength={minLength}
        autoComplete={autoComplete}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <button
        type="button"
        className="input-toggle"
        onClick={() => setShow((s) => !s)}
        aria-label={show ? t("hide") : t("show")}
      >
        {show ? t("hide") : t("show")}
      </button>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      {icon && <div className="empty-state-icon">{icon}</div>}
      <h2 style={{ fontSize: "1.15rem", marginBottom: "0.35rem" }}>{title}</h2>
      <p className="muted" style={{ maxWidth: 440, margin: "0 auto 1rem" }}>
        {description}
      </p>
      {action}
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel,
  danger = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const { t } = useI18n();
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  if (!open) return null;
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="ag-confirm-title">
      <div className="modal-panel">
        <h2 id="ag-confirm-title" style={{ marginBottom: "0.5rem" }}>{title}</h2>
        <p className="muted" style={{ marginBottom: "1.25rem" }}>{message}</p>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button type="button" onClick={onCancel}>{t("cancel")}</button>
          <button type="button" className={danger ? "danger" : "primary"} onClick={onConfirm}>
            {confirmLabel ?? t("confirm")}
          </button>
        </div>
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="spread" style={{ marginBottom: "1.25rem", alignItems: "flex-start" }}>
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted" style={{ margin: 0 }}>{subtitle}</p>}
      </div>
      {action && <div style={{ maxWidth: "100%" }}>{action}</div>}
    </div>
  );
}

export function Disclosure({
  title,
  subtitle,
  meta,
  defaultOpen = false,
  children,
}: {
  title: string;
  subtitle?: string;
  meta?: string;
  defaultOpen?: boolean;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const panelId = useId();
  return (
    <section className={`disclosure${open ? " open" : ""}`}>
      <button
        type="button"
        className="disclosure-trigger"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((o) => !o)}
      >
        <div className="disclosure-text">
          <div className="disclosure-title-row">
            <span className="disclosure-title">{title}</span>
            {meta && <span className="disclosure-meta">{meta}</span>}
          </div>
          {subtitle && <span className="disclosure-subtitle">{subtitle}</span>}
        </div>
        <span className="disclosure-chevron" aria-hidden="true">
          <ChevronDownIcon size={18} />
        </span>
      </button>
      {open && (
        <div id={panelId} className="disclosure-panel">
          {children}
        </div>
      )}
    </section>
  );
}

export function formatDate(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
