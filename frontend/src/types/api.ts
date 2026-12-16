export type AssetType = "image" | "video" | "audio";

export type ImageFormat =
  | "base"
  | "vertical"
  | "landscape"
  | "square"
  | "portrait";

export const ASSET_TYPES: readonly AssetType[] = ["image", "video", "audio"] as const;

export const IMAGE_FORMATS: readonly ImageFormat[] = [
  "base",
  "vertical",
  "landscape",
  "square",
  "portrait",
] as const;

export interface User {
  id: string;
  email: string;
  username: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface RegisterPayload {
  email: string;
  username: string;
  password: string;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface Agency {
  id: number;
  name: string;
  owner_id: string;
  created_at: string;
}

export interface Project {
  id: number;
  name: string;
  agency_id: number;
}

export interface AssetMetadata {
  asset_id: number;
  agency_id: number;
  project_id: number;
  asset_type: AssetType;
  filename: string;
  content_type: string;
  formats: ImageFormat[];
  created_at: string;
}

export interface AssetQueuedResponse {
  asset_id: number;
  agency_id: number;
  project_id: number;
  asset_type: AssetType;
  filename: string;
  status: string;
}

export interface AssetDownloadResponse {
  asset_id: number;
  format: ImageFormat;
  download_url: string;
}
