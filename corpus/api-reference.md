# Lumina Analytics API Reference

The Lumina HTTP API lets you send events, query metrics, and manage dashboards
programmatically. All endpoints are served over HTTPS and return JSON.

## Authentication

Every request must include an API key in the `Authorization` header using the
bearer scheme:

    Authorization: Bearer <your-api-key>

Requests without a valid key receive a `401 Unauthorized` response. The key's
scope determines which endpoints are available; an ingest-scoped key cannot call
the management endpoints.

## Rate limits

Each API key is subject to a rate limit of 600 requests per minute. When you
exceed the limit the API returns a `429 Too Many Requests` response along with a
`Retry-After` header telling you how many seconds to wait. Clients should back
off and retry rather than hammering the endpoint.

## Ingesting events

Send events to the ingestion endpoint with a JSON body containing an `event`
name, a `user_id`, and an optional `properties` object. Batches of up to 100
events are accepted in a single call, which is the recommended way to reduce
request overhead for high-volume instrumentation.

## Pagination

List endpoints return at most 100 items per page. Responses include a `next`
cursor when more results are available; pass it as the `cursor` query parameter
to fetch the following page. When `next` is null you have reached the end of the
collection.

## Webhooks

You can register a webhook URL to receive notifications when a funnel or alert
fires. Lumina signs each webhook payload with an HMAC signature in the
`X-Lumina-Signature` header so you can verify that the request genuinely came
from Lumina before acting on it.
