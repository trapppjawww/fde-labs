# Helpdesk API (vendor docs, as given to you by the customer)

> These are the docs the customer's helpdesk vendor publishes. Like many real API docs, they are
> out of date in places. When the API and the docs disagree, the API wins. Write down every
> difference you find in `starter/docs_errata.md`.

Base URL: `$E1_HELPDESK_URL`. Authentication: `Authorization: Bearer $E1_HELPDESK_TOKEN` on every request.

## List tickets

`GET /api/v2/tickets.json?page=1&per_page=10`

Returns up to `per_page` tickets (max 100). Increase `page` to get the next page, until `next_page` is null.

```json
{
  "tickets": [
    {"id": 101, "subject": "Password reset loop", "requester_email": "dana.lee@initech.example",
     "priority": "normal", "status": "open", "tags": ["upload"], "external_id": null}
  ],
  "next_page": "https://helpdesk.example/api/v2/tickets.json?page=2&per_page=10",
  "count": 23
}
```

Fields: `priority` is one of `low`, `normal`, `high`, `urgent`. `status` is one of `new`, `open`,
`pending`, `solved`, `closed`. `tags` is a list of strings.

## Show a user

`GET /api/v2/users/{id}.json` returns `{"user": {"id": ..., "name": ..., "email": ...}}`.

## Update a ticket

`PUT /api/v2/tickets/{id}.json` with `{"ticket": {"external_id": "..."}}`. Sets the listed fields and
returns the ticket. Use `external_id` to store the ID of the linked record in another system.

## Rate limits

700 requests per minute. When you exceed it, the API returns `429 Too Many Requests` with a
`Retry-After` header: the number of seconds to wait before retrying.
