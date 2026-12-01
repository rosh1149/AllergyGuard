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
  const urls = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files]);
  useEffect(() => () => urls.forEach((u) => URL.revokeObjectURL(u)), [urls]);

  const addFiles = (incoming: File[]) => {
    const valid = incoming.filter((f) => f.type.startsWith("image/"));
    if (valid.length) {
      onChange([...files, ...valid].slice(0, max));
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
              {files.length}/{max} · JPG, PNG, WebP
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
      {hint && <small className="field-hint">{hint}</small>}
    </div>
  );
}
