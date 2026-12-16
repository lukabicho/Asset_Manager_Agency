import { useRef, useState } from "react";
import type { DragEvent, FormEvent } from "react";

import { ApiError } from "../api/client";
import { ASSET_TYPES } from "../types/api";
import type { AssetType } from "../types/api";

interface UploadModalProps {
  projectName: string;
  onUpload: (assetType: AssetType, file: File) => Promise<void>;
  onClose: () => void;
}

function detectAssetType(mime: string): AssetType | null {
  if (mime.startsWith("image/")) return "image";
  if (mime.startsWith("video/")) return "video";
  if (mime.startsWith("audio/")) return "audio";
  return null;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function UploadModal({ projectName, onUpload, onClose }: UploadModalProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [assetType, setAssetType] = useState<AssetType>("image");
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function selectFile(picked: File | null) {
    setError(null);
    setFile(picked);
    if (picked) {
      const detected = detectAssetType(picked.type);
      if (detected) setAssetType(detected);
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    const dropped = event.dataTransfer.files[0] ?? null;
    selectFile(dropped);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Please select a file to upload.");
      return;
    }

    setUploading(true);
    setError(null);
    try {
      await onUpload(assetType, file);
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>Upload asset</h2>
            <p className="muted xs">Target project: {projectName}</p>
          </div>
          <button type="button" className="btn-icon" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="stack-md">
          <div className="field">
            <span>Asset type</span>
            <div className="pill-group">
              {ASSET_TYPES.map((type) => (
                <button
                  key={type}
                  type="button"
                  className={`pill ${assetType === type ? "active" : ""}`}
                  onClick={() => setAssetType(type)}
                >
                  {type}
                </button>
              ))}
            </div>
          </div>

          <div
            className={`dropzone ${dragging ? "dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              hidden
              accept={assetType === "image" ? "image/*" : assetType === "video" ? "video/*" : "audio/*"}
              onChange={(e) => selectFile(e.target.files?.[0] ?? null)}
            />
            {file ? (
              <div className="dropzone-selected">
                <strong>{file.name}</strong>
                <span className="muted xs">
                  {file.type || "unknown type"} · {formatFileSize(file.size)}
                </span>
              </div>
            ) : (
              <div className="dropzone-empty">
                <div className="dropzone-icon">↑</div>
                <div>Drop your {assetType} here, or click to browse</div>
                <span className="muted xs">
                  {assetType === "image"
                    ? "Automatically generates base, vertical, landscape, square & portrait variants"
                    : "Stored asynchronously via Celery worker"}
                </span>
              </div>
            )}
          </div>

          {error && <div className="alert-error">{error}</div>}

          <div className="modal-actions">
            <button type="button" className="btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={uploading || !file}>
              {uploading ? "Queueing..." : "Upload asset"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
