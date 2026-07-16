# Lumina Analytics Setup Guide

Lumina Analytics is a self-serve product analytics platform. This guide walks
you through installing the command-line client, creating your first workspace,
and connecting a data source so events start flowing.

## Installing the CLI

The Lumina CLI is distributed as a single binary. Download it from the releases
page and place it on your `PATH`, then confirm the installation:

    lumina --version

The CLI targets Python 3.11 and newer. If you manage tools with pipx you can
also run `pipx install lumina-cli` to keep it isolated from your system Python.

## Creating a workspace

Every account starts with one workspace. A workspace is the top-level container
for dashboards, saved segments, and API keys. Run the onboarding command and
follow the prompts to name your workspace and choose a data region:

    lumina workspace create --name "Acme Web"

Workspace names are unique within an account. You can rename a workspace later,
but the workspace slug used in URLs is fixed once created.

## Generating an API key

Instrumentation and the ingestion API both authenticate with a workspace API
key. Generate one from the CLI and store it somewhere safe, because the secret
is shown only once:

    lumina keys create --scope ingest

Keys are scoped. An `ingest` key can only write events, while an `admin` key can
read and manage dashboards. Rotate keys on a regular schedule and revoke any key
that may have leaked.

## Sending your first event

With a key in hand, send a test event to confirm the pipeline is wired up. The
ingestion endpoint accepts a small JSON payload describing the event name and
the user it belongs to. A successful call returns a `202 Accepted` response and
the event appears in the live view within a few seconds.
