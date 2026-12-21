# Auth Attack Testing Results

- **Password storage**: `users` table stores only `password_hash` (Werkzeug `scrypt:` hash); no plaintext `password` column exists.
- **Successful login (`POST /auth/login`)**: `200 OK`, returns signed HS256 `access_token`.
- **Wrong password attack**: `401 UNAUTHORIZED`, `{"code":"UNAUTHORIZED","message":"Invalid credentials"}`.
- **Missing password attack**: `401 UNAUTHORIZED`, `{"code":"UNAUTHORIZED","message":"Invalid credentials"}`.
- **Nonexistent user attack**: `401 UNAUTHORIZED`, `{"code":"UNAUTHORIZED","message":"Invalid credentials"}`.
