# CRM REST API (vendor docs, as given to you by the customer)

> Out of date in places, like many real API docs. When the API and the docs disagree, the API wins.
> Write down every difference you find in `starter/docs_errata.md`.

Base URL: `$E1_CRM_URL`. All record endpoints live under `/services/data/v62.0`.

## Authentication: OAuth 2.0 client credentials

`POST /services/oauth2/token` with a form body (`application/x-www-form-urlencoded`):
`grant_type=client_credentials&client_id=$E1_CRM_CLIENT_ID&client_secret=$E1_CRM_CLIENT_SECRET`.

Returns `{"access_token": "...", "instance_url": "...", "token_type": "Bearer"}`. Send
`Authorization: Bearer <access_token>`. There is no refresh token: when a call returns
`401` with `errorCode` `INVALID_SESSION_ID`, request a new token.

## Accounts

Each Account stores the customer's email domain in the external ID field `Domain__c`.

`GET /services/data/v62.0/sobjects/Account/Domain__c/{domain}` returns the Account
(`Id`, `Name`, ...) or `404` with `errorCode` `NOT_FOUND`.

## Upsert by external ID (Contacts and Cases)

`PATCH /services/data/v62.0/sobjects/{Object}/{ExternalIdField}/{value}` with a JSON body of fields
(not including the external ID field itself). Creates the record if no record has that value,
otherwise updates it. Returns `204 No Content`.

| Object | External ID field | Fields you'll set |
|---|---|---|
| Contact | `Email__c` | `FirstName`, `LastName`, `AccountId` |
| Case | `Helpdesk_Ticket_Id__c` | `Subject`, `Priority` (`High`, `Medium`, `Low`), `Status` (`New`), `Origin` (`Helpdesk`), `AccountId`, `ContactId` |

Priority mapping from the helpdesk: `urgent` and `high` → `High`, `normal` → `Medium`, `low` → `Low`.

You can also create a record with `POST /services/data/v62.0/sobjects/{Object}` and a JSON body.
It returns `201` with `{"id": "...", "success": true}`.

## Errors and limits

Errors are a JSON list: `[{"errorCode": "...", "message": "..."}]`.

- `401 INVALID_SESSION_ID`: the token expired. Get a new one.
- `403 REQUEST_LIMIT_EXCEEDED`: the org's daily API limit is used up. Retrying won't help until it resets.
- `503 SERVER_UNAVAILABLE`: temporary. Retry later.
- `300`: more than one record has that external ID value. The body lists their URLs.

Every response carries `Sforce-Limit-Info: api-usage=<used>/<limit>`.
