# Full CRUD Walkthrough Results

Tested against a copy of `instance/dev.db` on `http://127.0.0.1:5057` (User A = `id: 3`, User B = `id: 4`, Admin user promoted to `role='admin'`). User A had 4 seeded playlists plus 1 newly created (`id: 9`); User B had 1 seeded playlist (`id: 4`). Tokens redacted.

- **CREATE** `POST /playlists` (User A): `201 CREATED`
  `{"created_at":"2026-12-30T15:33:49","description":"Public domain noir","id":9,"is_public":true,"name":"Noir Classics","user_id":3}`
- **READ list page 1** `GET /playlists?page=1&per_page=2` (User A): `200 OK`
  `{"items":[{"created_at":"2026-12-30T15:33:49","description":null,"id":5,"is_public":false,"name":"Seed 1","user_id":3},{"created_at":"2026-12-30T15:33:49","description":null,"id":6,"is_public":false,"name":"Seed 2","user_id":3}],"page":1,"pages":3,"per_page":2,"total":5}`
- **READ list page 2** `GET /playlists?page=2&per_page=2` (User A): `200 OK`
  `{"items":[{"created_at":"2026-12-30T15:33:49","description":null,"id":7,"is_public":false,"name":"Seed 3","user_id":3},{"created_at":"2026-12-30T15:33:49","description":null,"id":8,"is_public":false,"name":"Seed 4","user_id":3}],"page":2,"pages":3,"per_page":2,"total":5}`
- **READ by ID** `GET /playlists/9` (User A): `200 OK`
  `{"created_at":"2026-12-30T15:33:49","description":"Public domain noir","id":9,"is_public":true,"name":"Noir Classics","user_id":3}`
- **UPDATE** `PATCH /playlists/9` (User A): `200 OK`
  `{"created_at":"2026-12-30T15:33:49","description":"Updated list","id":9,"is_public":true,"name":"Noir Picks","user_id":3}`
- **404 nonexistent** `GET` / `PATCH` / `DELETE /playlists/999999` (User A): `404 NOT FOUND`
  `{"code":"NOT_FOUND","message":"Playlist not found"}`
- **401 unauthenticated** `GET /playlists` (no header): `401 UNAUTHORIZED`
  `{"code":"UNAUTHORIZED","message":"Missing or invalid Authorization header"}`
- **403 cross-user** `GET` / `PATCH` / `DELETE /playlists/9` (User B): `403 FORBIDDEN`
  `{"code":"FORBIDDEN","message":"You do not have permission to access this playlist"}`
- **400 validation** `POST /playlists` `{"name":"","is_public":"yes"}`: `400 BAD REQUEST`
  `{"code":"BAD_REQUEST","errors":{"is_public":["is_public must be a boolean"],"name":["name must be between 1 and 120 characters"]},"message":"Invalid playlist data"}`
- **Admin route as regular user** `GET /auth/admin-test` (User A): `403 FORBIDDEN`
  `{"code":"FORBIDDEN","message":"Admin access required"}`
- **Admin route as admin** `GET /auth/admin-test` (Admin): `200 OK`
  `{"ok":true}`
- **DELETE owned** `DELETE /playlists/9` (User A): `204 NO CONTENT`
- **GET after delete** `GET /playlists/9` (User A): `404 NOT FOUND`
  `{"code":"NOT_FOUND","message":"Playlist not found"}`
