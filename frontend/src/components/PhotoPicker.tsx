import { useEffect, useMemo, useState, type DragEvent } from "react";
import { useI18n } from "../i18n/I18nContext";
import { CameraIcon } from "./Icons";

export function PhotoPicker({
  files,
  onChange,
  max = 3,
  hint,
}: {
  files: File[];
  onChange: (files: File[]) => void;
  max?: number;
  hint?: string;
}) {
  const { t } = useI18n();
  const [dragging, setDragging] = useState(false);
  const [dupNotice, setDupNotice] = useState("");
  const urls = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files]);
  useEffect(() => () => urls.forEach((u) => URL.revokeObjectURL(u)), [urls]);

  const addFiles = (incoming: File[]) => {
    const valid = incoming.filter((f) => f.type.startsWith("image/"));
    if (!valid.length) return;
    const seen = new Set(files.map((f) => `${f.name}:${f.size}:${f.lastModified}`));
    const fresh: File[] = [];
    let skippedDup = false;
    for (const f of valid) {
      const key = `${f.name}:${f.size}:${f.lastModified}`;
      if (seen.has(key)) {
        skippedDup = true;
        continue;
      }
      seen.add(key);
      fresh.push(f);
    }
    setDupNotice(skippedDup ? "Skipped duplicate photo selection." : "");
    if (fresh.length) {
      onChange([...files, ...fresh].slice(0, max));
    }
  };

  const onDrop = (e: DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setDragging(false);
    addFiles(Array.from(e.dataTransfer.files ?? []));
  };

  return (
    <div>
      <div className="photos">
        {files.map((f, i) => (
          <div className="photo" key={`${f.name}-${i}`}>
            <img src={urls[i]} alt={`Selected food photo ${i + 1}: ${f.name}`} />
            <button
              type="button"
              aria-label={`Remove photo ${i + 1}`}
              onClick={() => onChange(files.filter((_, j) => j !== i))}
            >
              ×
            </button>
          </div>
        ))}
        {files.length < max && (
          <label
            className={`photo-add${dragging ? " dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <CameraIcon size={24} />
            <span>{t("addOrDropPhoto")}</span>
            <small className="muted" style={{ fontWeight: 400, fontSize: "0.78rem" }}>
              {files.length}/{max} · JPG, PNG, WebP (max 10 MB)
            </small>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              multiple
              onChange={(e) => {
                addFiles(Array.from(e.target.files ?? []));
                e.target.value = "";
              }}
            />
          </label>
        )}
      </div>
      {dupNotice && <small className="muted" style={{ display: "block", marginTop: "0.3rem" }}>{dupNotice}</small>}
      {hint && <small className="field-hint">{hint}</small>}
    </div>
  );
}
