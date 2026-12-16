import { useState } from "react";

import type { AssetMetadata, ImageFormat } from "../types/api";

interface AssetCardProps {
  asset: AssetMetadata;
  projectName?: string;
  onDownload: (asset: AssetMetadata, format: ImageFormat) => Promise<void>;
  onDelete: (asset: AssetMetadata) => Promise<void>;
}

const TYPE_BADGE_ICON: Record<AssetMetadata["asset_type"], string> = {
  image: "IMG",
  video: "VID",
  audio: "AUD",
};

export function AssetCard({ asset, projectName, onDownload, onDelete }: AssetCardProps) {
  const [downloadingFormat, setDownloadingFormat] = useState<ImageFormat | null>(null);
  const [deleting, setDeleting] = useState(false);

  async function handleDownload(format: ImageFormat) {
    setDownloadingFormat(format);
    try {
      await onDownload(asset, format);
    } finally {
      setDownloadingFormat(null);
    }
  }

  async function handleDelete() {
    if (!confirm(`Delete "${asset.filename}"?`)) return;
    setDeleting(true);
    try {
      await onDelete(asset);
    } finally {
      setDeleting(false);
    }
  }

  const createdLabel = new Date(asset.created_at).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  return (
    <article className="asset-card">
      <div className="asset-card-top">
        <span className={`type-badge ${asset.asset_type}`}>
          {TYPE_BADGE_ICON[asset.asset_type]}
        </span>
        <button
          type="button"
          className="btn-ghost-xs danger"
          disabled={deleting}
          onClick={() => void handleDelete()}
          title="Delete asset"
        >
          {deleting ? "..." : "🗑"}
        </button>
      </div>

      <div className="asset-card-body">
        <h3 className="truncate" title={asset.filename}>
          {asset.filename}
        </h3>
        <div className="muted xs">
          #{asset.asset_id} · {asset.content_type}
          {projectName ? ` · ${projectName}` : ""}
        </div>
        <div className="muted xs">Uploaded {createdLabel}</div>
      </div>

      <div className="asset-formats">
        <span className="xs muted">Download format:</span>
        <div className="format-chips">
          {asset.formats.map((format) => (
            <button
              key={format}
              type="button"
              className="format-chip"
              disabled={downloadingFormat !== null}
              onClick={() => void handleDownload(format)}
            >
              {downloadingFormat === format ? "..." : `↓ ${format}`}
            </button>
          ))}
        </div>
      </div>
    </article>
  );
}
