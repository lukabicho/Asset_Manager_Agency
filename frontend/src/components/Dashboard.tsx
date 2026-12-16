import { useCallback, useEffect, useMemo, useState } from "react";

import { ApiError, agencyApi, assetApi, projectApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ASSET_TYPES } from "../types/api";
import type { Agency, AssetMetadata, AssetType, ImageFormat, Project } from "../types/api";
import { AssetCard } from "./AssetCard";
import { Sidebar } from "./Sidebar";
import { UploadModal } from "./UploadModal";

interface ToastMessage {
  kind: "info" | "error";
  text: string;
}

export function Dashboard() {
  const { user, logout } = useAuth();
  const [agencies, setAgencies] = useState<Agency[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [assets, setAssets] = useState<AssetMetadata[]>([]);

  const [selectedAgencyId, setSelectedAgencyId] = useState<number | null>(null);
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null);
  const [filterType, setFilterType] = useState<AssetType | "all">("all");
  const [searchQuery, setSearchQuery] = useState("");

  const [loadingAssets, setLoadingAssets] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  const notify = useCallback((kind: ToastMessage["kind"], text: string) => {
    setToast({ kind, text });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 3800);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const loadAgencies = useCallback(async () => {
    try {
      const list = await agencyApi.list();
      setAgencies(list);
      setSelectedAgencyId((prev) => {
        if (prev !== null && list.some((a) => a.id === prev)) return prev;
        return list[0]?.id ?? null;
      });
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Failed to load agencies.");
    }
  }, [notify]);

  const loadProjects = useCallback(
    async (agencyId: number) => {
      try {
        const list = await projectApi.list(agencyId);
        setProjects(list);
        setSelectedProjectId((prev) =>
          prev !== null && list.some((p) => p.id === prev) ? prev : null,
        );
      } catch (err) {
        notify("error", err instanceof ApiError ? err.message : "Failed to load projects.");
      }
    },
    [notify],
  );

  const loadAssets = useCallback(
    async (agencyId: number, projectId: number | null, typeFilter: AssetType | "all") => {
      setLoadingAssets(true);
      try {
        const queryType = typeFilter === "all" ? undefined : typeFilter;
        const list =
          projectId !== null
            ? await assetApi.listByProject(agencyId, projectId, queryType)
            : await assetApi.listByAgency(agencyId, queryType);
        setAssets(list);
      } catch (err) {
        notify("error", err instanceof ApiError ? err.message : "Failed to load assets.");
      } finally {
        setLoadingAssets(false);
      }
    },
    [notify],
  );

  useEffect(() => {
    void loadAgencies();
  }, [loadAgencies]);

  useEffect(() => {
    if (selectedAgencyId === null) {
      setProjects([]);
      setSelectedProjectId(null);
      setAssets([]);
      return;
    }
    void loadProjects(selectedAgencyId);
  }, [selectedAgencyId, loadProjects]);

  useEffect(() => {
    if (selectedAgencyId === null) return;
    void loadAssets(selectedAgencyId, selectedProjectId, filterType);
  }, [selectedAgencyId, selectedProjectId, filterType, loadAssets]);

  const selectedAgency = useMemo(
    () => agencies.find((a) => a.id === selectedAgencyId) ?? null,
    [agencies, selectedAgencyId],
  );

  const selectedProject = useMemo(
    () => projects.find((p) => p.id === selectedProjectId) ?? null,
    [projects, selectedProjectId],
  );

  const projectNameById = useMemo(
    () => new Map(projects.map((p) => [p.id, p.name])),
    [projects],
  );

  const visibleAssets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return assets;
    return assets.filter(
      (a) =>
        a.filename.toLowerCase().includes(q) ||
        a.content_type.toLowerCase().includes(q) ||
        String(a.asset_id).includes(q),
    );
  }, [assets, searchQuery]);

  async function handleCreateAgency(name: string) {
    try {
      const created = await agencyApi.create(name);
      setAgencies((prev) => [created, ...prev]);
      setSelectedAgencyId(created.id);
      setSelectedProjectId(null);
      notify("info", `Agency "${created.name}" created.`);
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not create agency.");
    }
  }

  async function handleRenameAgency(agencyId: number, name: string) {
    try {
      const updated = await agencyApi.rename(agencyId, name);
      setAgencies((prev) => prev.map((a) => (a.id === agencyId ? updated : a)));
      notify("info", `Renamed agency to "${updated.name}".`);
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not rename agency.");
    }
  }

  async function handleDeleteAgency(agencyId: number) {
    try {
      await agencyApi.remove(agencyId);
      setAgencies((prev) => {
        const next = prev.filter((a) => a.id !== agencyId);
        if (selectedAgencyId === agencyId) {
          setSelectedAgencyId(next[0]?.id ?? null);
          setSelectedProjectId(null);
        }
        return next;
      });
      notify("info", "Agency deleted (assets cleaning up in background).");
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not delete agency.");
    }
  }

  async function handleCreateProject(agencyId: number, name: string) {
    try {
      const created = await projectApi.create(agencyId, name);
      setProjects((prev) => [created, ...prev]);
      setSelectedProjectId(created.id);
      notify("info", `Project "${created.name}" created.`);
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not create project.");
    }
  }

  async function handleDeleteProject(agencyId: number, projectId: number) {
    try {
      await projectApi.remove(agencyId, projectId);
      setProjects((prev) => prev.filter((p) => p.id !== projectId));
      if (selectedProjectId === projectId) {
        setSelectedProjectId(null);
      }
      notify("info", "Project deleted (assets cleaning up in background).");
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not delete project.");
    }
  }

  async function handleUpload(assetType: AssetType, file: File) {
    if (selectedAgencyId === null || selectedProjectId === null) return;
    const queued = await assetApi.upload(selectedAgencyId, selectedProjectId, assetType, file);
    notify("info", `Queued "${queued.filename}" (#${queued.asset_id}) for background processing.`);

    // Re-fetch shortly after Celery finishes writing to MinIO + MongoDB
    window.setTimeout(() => {
      void loadAssets(selectedAgencyId, selectedProjectId, filterType);
    }, 1500);
  }

  async function handleDownload(asset: AssetMetadata, format: ImageFormat) {
    try {
      const res = await assetApi.getDownloadUrl(
        asset.agency_id,
        asset.project_id,
        asset.asset_id,
        asset.asset_type,
        format,
      );
      window.open(res.download_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not fetch download URL.");
    }
  }

  async function handleDeleteAsset(asset: AssetMetadata) {
    try {
      await assetApi.remove(asset.agency_id, asset.project_id, asset.asset_id, asset.asset_type);
      setAssets((prev) => prev.filter((item) => item.asset_id !== asset.asset_id));
      notify("info", `Deleted "${asset.filename}".`);
    } catch (err) {
      notify("error", err instanceof ApiError ? err.message : "Could not delete asset.");
    }
  }

  if (!user) return null;

  return (
    <div className="app-shell">
      <Sidebar
        user={user}
        agencies={agencies}
        projects={projects}
        selectedAgencyId={selectedAgencyId}
        selectedProjectId={selectedProjectId}
        onSelectAgency={(id) => {
          setSelectedAgencyId(id);
          setSelectedProjectId(null);
        }}
        onSelectProject={setSelectedProjectId}
        onCreateAgency={handleCreateAgency}
        onRenameAgency={handleRenameAgency}
        onDeleteAgency={handleDeleteAgency}
        onCreateProject={handleCreateProject}
        onDeleteProject={handleDeleteProject}
        onLogout={logout}
      />

      <main className="main-content">
        <header className="topbar">
          <div>
            <h1>
              {selectedAgency
                ? selectedProject
                  ? `${selectedAgency.name} / ${selectedProject.name}`
                  : `${selectedAgency.name} · All Assets`
                : "Welcome to Asset Manager"}
            </h1>
            <p className="muted xs">
              {selectedAgency
                ? `${visibleAssets.length} asset${visibleAssets.length === 1 ? "" : "s"} shown`
                : "Create an agency on the left to start organizing projects and media."}
            </p>
          </div>

          <div className="topbar-actions">
            {selectedAgencyId !== null && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => void loadAssets(selectedAgencyId, selectedProjectId, filterType)}
              >
                ↻ Refresh
              </button>
            )}
            <button
              type="button"
              className="btn-primary"
              disabled={selectedProject === null}
              title={
                selectedProject === null
                  ? "Select a project in the sidebar to upload assets"
                  : "Upload a new asset"
              }
              onClick={() => setShowUpload(true)}
            >
              + Upload asset
            </button>
          </div>
        </header>

        {selectedAgency && (
          <div className="toolbar">
            <div className="pill-group">
              <button
                type="button"
                className={`pill ${filterType === "all" ? "active" : ""}`}
                onClick={() => setFilterType("all")}
              >
                All
              </button>
              {ASSET_TYPES.map((type) => (
                <button
                  key={type}
                  type="button"
                  className={`pill ${filterType === type ? "active" : ""}`}
                  onClick={() => setFilterType(type)}
                >
                  {type}
                </button>
              ))}
            </div>

            <input
              type="search"
              className="search-input"
              placeholder="Search filename or #id..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        )}

        {!selectedAgency ? (
          <div className="empty-state">
            <h2>No agency selected</h2>
            <p className="muted">
              Add an agency in the sidebar, create a project under it, and upload images, video, or
              audio.
            </p>
          </div>
        ) : loadingAssets ? (
          <div className="empty-state">
            <p className="muted">Loading assets...</p>
          </div>
        ) : visibleAssets.length === 0 ? (
          <div className="empty-state">
            <h2>No assets yet</h2>
            <p className="muted">
              {selectedProject
                ? `Click "+ Upload asset" to upload your first file to ${selectedProject.name}.`
                : "Select or create a project in the sidebar to upload assets."}
            </p>
          </div>
        ) : (
          <section className="asset-grid">
            {visibleAssets.map((asset) => (
              <AssetCard
                key={`${asset.asset_type}-${asset.asset_id}`}
                asset={asset}
                projectName={
                  selectedProjectId === null ? projectNameById.get(asset.project_id) : undefined
                }
                onDownload={handleDownload}
                onDelete={handleDeleteAsset}
              />
            ))}
          </section>
        )}
      </main>

      {showUpload && selectedProject && (
        <UploadModal
          projectName={selectedProject.name}
          onUpload={handleUpload}
          onClose={() => setShowUpload(false)}
        />
      )}

      {toast && <div className={`toast ${toast.kind}`}>{toast.text}</div>}
    </div>
  );
}
