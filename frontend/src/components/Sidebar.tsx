import { useState } from "react";
import type { FormEvent } from "react";

import type { Agency, Project, User } from "../types/api";

interface SidebarProps {
  user: User;
  agencies: Agency[];
  projects: Project[];
  selectedAgencyId: number | null;
  selectedProjectId: number | null;
  onSelectAgency: (agencyId: number) => void;
  onSelectProject: (projectId: number | null) => void;
  onCreateAgency: (name: string) => Promise<void>;
  onRenameAgency: (agencyId: number, name: string) => Promise<void>;
  onDeleteAgency: (agencyId: number) => Promise<void>;
  onCreateProject: (agencyId: number, name: string) => Promise<void>;
  onDeleteProject: (agencyId: number, projectId: number) => Promise<void>;
  onLogout: () => Promise<void>;
}

export function Sidebar({
  user,
  agencies,
  projects,
  selectedAgencyId,
  selectedProjectId,
  onSelectAgency,
  onSelectProject,
  onCreateAgency,
  onRenameAgency,
  onDeleteAgency,
  onCreateProject,
  onDeleteProject,
  onLogout,
}: SidebarProps) {
  const [newAgencyName, setNewAgencyName] = useState("");
  const [newProjectName, setNewProjectName] = useState("");
  const [renamingAgencyId, setRenamingAgencyId] = useState<number | null>(null);
  const [renameDraft, setRenameDraft] = useState("");

  async function handleAddAgency(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = newAgencyName.trim();
    if (!trimmed) return;
    await onCreateAgency(trimmed);
    setNewAgencyName("");
  }

  async function handleAddProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (selectedAgencyId === null) return;
    const trimmed = newProjectName.trim();
    if (!trimmed) return;
    await onCreateProject(selectedAgencyId, trimmed);
    setNewProjectName("");
  }

  async function handleSaveRename(event: FormEvent<HTMLFormElement>, agencyId: number) {
    event.preventDefault();
    const trimmed = renameDraft.trim();
    if (!trimmed) return;
    await onRenameAgency(agencyId, trimmed);
    setRenamingAgencyId(null);
    setRenameDraft("");
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark sm">AM</div>
        <div>
          <div className="brand-title">Asset Manager</div>
          <div className="brand-sub">Media Studio</div>
        </div>
      </div>

      <div className="sidebar-section">
        <div className="section-label">Agencies</div>
        <form onSubmit={handleAddAgency} className="inline-form">
          <input
            type="text"
            placeholder="New agency..."
            maxLength={100}
            value={newAgencyName}
            onChange={(e) => setNewAgencyName(e.target.value)}
          />
          <button type="submit" className="btn-icon" title="Create agency">
            +
          </button>
        </form>

        <ul className="nav-list">
          {agencies.length === 0 && <li className="empty-hint">Create your first agency</li>}
          {agencies.map((agency) => {
            const isSelected = agency.id === selectedAgencyId;
            const isRenaming = agency.id === renamingAgencyId;

            return (
              <li key={agency.id} className={`nav-item ${isSelected ? "active" : ""}`}>
                {isRenaming ? (
                  <form
                    onSubmit={(e) => handleSaveRename(e, agency.id)}
                    className="inline-form compact"
                  >
                    <input
                      type="text"
                      autoFocus
                      value={renameDraft}
                      onChange={(e) => setRenameDraft(e.target.value)}
                    />
                    <button type="submit" className="btn-icon" title="Save">
                      ✓
                    </button>
                    <button
                      type="button"
                      className="btn-icon"
                      title="Cancel"
                      onClick={() => setRenamingAgencyId(null)}
                    >
                      ✕
                    </button>
                  </form>
                ) : (
                  <>
                    <button
                      type="button"
                      className="nav-label"
                      onClick={() => onSelectAgency(agency.id)}
                    >
                      <span className="dot" />
                      <span className="truncate">{agency.name}</span>
                    </button>
                    <div className="nav-actions">
                      <button
                        type="button"
                        className="btn-ghost-xs"
                        title="Rename agency"
                        onClick={() => {
                          setRenamingAgencyId(agency.id);
                          setRenameDraft(agency.name);
                        }}
                      >
                        ✎
                      </button>
                      <button
                        type="button"
                        className="btn-ghost-xs danger"
                        title="Delete agency"
                        onClick={() => {
                          if (confirm(`Delete agency "${agency.name}" and all its projects/assets?`)) {
                            void onDeleteAgency(agency.id);
                          }
                        }}
                      >
                        🗑
                      </button>
                    </div>
                  </>
                )}
              </li>
            );
          })}
        </ul>
      </div>

      {selectedAgencyId !== null && (
        <div className="sidebar-section grow">
          <div className="section-label">Projects</div>
          <form onSubmit={handleAddProject} className="inline-form">
            <input
              type="text"
              placeholder="New project..."
              maxLength={100}
              value={newProjectName}
              onChange={(e) => setNewProjectName(e.target.value)}
            />
            <button type="submit" className="btn-icon" title="Create project">
              +
            </button>
          </form>

          <ul className="nav-list">
            <li className={`nav-item ${selectedProjectId === null ? "active" : ""}`}>
              <button
                type="button"
                className="nav-label"
                onClick={() => onSelectProject(null)}
              >
                <span className="truncate">All agency assets</span>
              </button>
            </li>
            {projects.map((project) => (
              <li
                key={project.id}
                className={`nav-item ${project.id === selectedProjectId ? "active" : ""}`}
              >
                <button
                  type="button"
                  className="nav-label"
                  onClick={() => onSelectProject(project.id)}
                >
                  <span className="truncate">{project.name}</span>
                </button>
                <div className="nav-actions">
                  <button
                    type="button"
                    className="btn-ghost-xs danger"
                    title="Delete project"
                    onClick={() => {
                      if (confirm(`Delete project "${project.name}" and all its assets?`)) {
                        void onDeleteProject(selectedAgencyId, project.id);
                      }
                    }}
                  >
                    🗑
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="sidebar-footer">
        <div className="user-pill">
          <div className="avatar">{user.username.slice(0, 2).toUpperCase()}</div>
          <div className="user-meta">
            <div className="truncate">{user.username}</div>
            <div className="muted truncate xs">{user.email}</div>
          </div>
        </div>
        <button type="button" className="btn-secondary xs" onClick={() => void onLogout()}>
          Sign out
        </button>
      </div>
    </aside>
  );
}
