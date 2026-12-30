# Changelog

All notable changes to this project will be documented here.

---

## [Unreleased]

### Added

- Read-only Kubernetes service account and role, with a test that keeps them equal to the backend's calls
- Kustomize deployment into a dedicated `platformpilot` namespace
- Frontend component tests and a dependency audit in CI

### Changed

- Deployment details now use `/deployments/{namespace}/{name}` in the API and the frontend
- Global search results open the selected resource instead of its list page

### Removed

- The namespace secret count, because permission to list secrets also exposes their contents

### Fixed

- Deployments outside `default` open correctly, including those that share a name
- The Command Palette opens again with Ctrl+K / ⌘K
- Kubernetes failures return a clear 404 or 502 instead of a generic 500
- The API container receives its access tokens, and local `.env` files stay out of the image
- Completed jobs no longer lower the health score or raise incidents
- Risks, analysis and dashboard data now cover every namespace
- Pods restarting after a memory kill are reported as OOMKilled
- Failures in init containers and sidecars are detected
- Unrecognised pod failures are no longer reported as "No issues detected"
- Memory kills, errors and evictions now show a red status badge
- Namespace health now counts crash-looping pods as unhealthy

---

## [2.0.0] - 2026

### Added

- Global Search
- Command Palette (Ctrl+K / ⌘K)
- Performance Analytics
- AI Operations Summary
- Incident Center
- PDF Export
- Skeleton Loading
- Auto Refresh Controls
- Prometheus Integration

### Improved

- Enterprise UI
- Dashboard Layout
- Navigation
- README
- Component Structure

---

## [1.0.0]

Initial public release.

### Features

- Dashboard
- Pod Monitoring
- Deployment Monitoring
- Namespace Monitoring
- Node Monitoring
- AI Recommendations