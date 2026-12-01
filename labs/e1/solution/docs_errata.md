# Docs errata: where the vendor docs and the real APIs disagree

| API | The docs say | The API actually does | How I found out |
|---|---|---|---|
| Helpdesk | Offset pagination: `?page=N&per_page=N`, follow `next_page` until null | Cursor pagination: `?page[size]=N`, follow `links.next` while `meta.has_more` is true. `page=` is ignored (always page 1) and there is no `next_page`, so the documented loop silently stops after 10 of 23 tickets | `GET /api/v2/tickets.json?page=2&per_page=10` returned the same tickets as page 1, with `count: 23` and no `next_page` |
| Helpdesk | Tickets carry `requester_email` | Tickets carry `requester_id`; the email comes from `GET /api/v2/users/{id}.json` | Printed one ticket's keys |
| CRM | Account external ID field is `Domain__c` | It's `Email_Domain__c`. `Domain__c` returns 404 `NOT_FOUND` "Provided external ID field does not exist or is not accessible: Domain__c", which looks just like "no such account" if you only check the status | Read the 404 message instead of the status alone |
| CRM | Upsert returns `204 No Content` | Returns `201` with `{"id", "created": true}` for a new record and `200` with `"created": false` for an update (Salesforce changed this in API v46.0; the docs predate it) | Printed the PATCH response; no extra GET is needed for the id |
