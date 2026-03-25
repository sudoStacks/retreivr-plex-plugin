# Retreivr Plex Plugin Setup

## Reality Check

Plex plugin support is legacy and more constrained than Jellyfin.

This repo is intended as a best-effort Retreivr integration path for Plex operators who still want:

- a simple Retreivr-backed search surface
- queue actions into Retreivr
- backend diagnostics

## Retreivr Backend

Install Retreivr first using the release starter bundle from:

- `https://github.com/sudoStacks/retreivr`

Download:

- `retreivr-docker-starter-<tag>.zip`

Then configure and start Retreivr with Docker Compose.

## Plugin Preferences

The bundle exposes preferences for:

- Resolution API Base URL
- Resolution API Key
- Retreivr Core Base URL
- Retreivr Core API Key
- Request timeout seconds

For most installations:

- `Resolution API Base URL = http://RETREIVR_HOST:8000`
- `Retreivr Core Base URL = http://RETREIVR_HOST:8000`

## Manual Install

1. Package or download `RetreivrPlex.bundle.zip`
2. Extract it so the final directory is `RetreivrPlex.bundle`
3. Copy that directory into the Plex plug-ins folder on your Plex server
4. Restart Plex

## First Test Flow

1. Open the Retreivr channel/plugin inside Plex if exposed by your server build
2. Open backend status
3. Confirm the configured Retreivr URLs are reachable
4. Search for an artist
5. Open albums
6. Open tracks or queue a full album
