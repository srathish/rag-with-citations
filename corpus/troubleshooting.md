# Lumina Analytics Troubleshooting

This guide covers the most common problems people hit when instrumenting Lumina
Analytics and how to diagnose them.

## Events are not appearing

If events do not show up in the live view, first confirm the ingestion call is
returning `202 Accepted`. A `401` response means the API key is missing or
invalid, and a `403` means the key lacks the ingest scope. Check that you are
sending the key in the `Authorization` header exactly as issued.

## Connection timeouts

A timeout usually points to a network problem between your service and the
ingestion endpoint. Retry the request with exponential backoff, and verify that
outbound HTTPS traffic to the Lumina domain is not blocked by a firewall or
proxy. Persistent timeouts from a single region may indicate a routing issue
worth reporting to support.

## Duplicate events

Duplicates are almost always caused by client-side retries that succeed on the
server but fail to return a response. Attach a unique `idempotency_key` to each
event so the server can drop repeats. Events sharing an idempotency key within a
24-hour window are counted only once.

## Reading the debug logs

Run the CLI with the `--verbose` flag to print the full request and response for
every call, including status codes and timing. The logs redact the API key but
show enough detail to see whether a request was rejected before or after it
reached the ingestion service.

## Getting help

If a problem persists after these checks, gather the request ID from the failing
response and open a support ticket. The request ID lets the support team trace a
single call through the pipeline instead of searching blindly through logs.
