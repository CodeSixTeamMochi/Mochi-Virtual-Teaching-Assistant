# Mochi VTA login for local development

Only an administrator can add a teacher. Each teacher needs a Development IAM account, the API permission and a matching PostgreSQL record. Login never creates records. Use test data only. Existing classroom endpoints still share data among approved teachers.

## 1. Configure the Development application

Open **Choreo Identity & Access Management → Mochi → Default Project → Applications → Mochi VTA**. The following directions use the tabs visible in the supplied console. Field names inside those tabs may vary.

1. Open **Credentials** and locate the Development OAuth client ID. Check **Overview** for the environment URLs and OpenID Connect discovery link. The application UUID in the browser address bar is not a confirmed OAuth client ID. Never put a secret in Vite.
2. Check **Access** and **Advanced** for the OAuth redirect and browser origin settings. Register exactly `http://localhost:8080` for sign-in, sign-out and the allowed origin. Use a public SPA with authorization code and PKCE S256. Leave agent sign-in off.
3. Open the application's **Flows** tab. Select hosted username and password sign-in. Disable self-registration for Mochi and remove any sign-up path from its hosted login flow. If the flow is shared, use a dedicated login-only flow. The **Allowed user types** field on **Access** describes signup eligibility. Selecting Person alone does not disable registration. Test that direct registration is unavailable too.
4. Open **Resource servers** in the sidebar. Configure a Mochi API audience and a permission restricted to teachers. Use `https://mochi-api.example.com` as the resource server identifier and set both `VITE_IAM_AUDIENCE` and `IAM_AUDIENCE` to that exact value. React sends this identifier during authorization and code exchange. Keep `VITE_FLASK_API_URL=http://localhost:5000` for actual HTTP requests. The expected permission is `mochi:access`. Leave the project default unchanged. In **Token**, verify that Development issues RS256 JWT access tokens with the API audience, a stable user subject and the permission in the space-separated `scope` claim. Keep the API audience distinct from the React client ID. If Choreo uses a different scope name or audience, update the examples below. If it uses a different claim format, verify the tenant contract before connecting it. Keep all checks enabled.
5. In **Roles**, give the Teacher role the API permission. In **Users**, manually add a test Person in the appropriate organization unit and assign the role. Check **Organization Access** if that unit cannot sign in. Use the user's stable IAM subject for the database mapping. Confirm it matches the access token's `sub` using the tenant's subject mapping. Do not use the email, client ID or application UUID as a substitute.
6. Review **Deployment pipeline** before choosing **Deploy to Development**. The supplied screenshot includes 40 project changes and 9 shared changes. Coordinate with their owners before deploying a combined batch. Verify the settings and user in Development.
7. Open the Development OIDC discovery document in your browser. Copy `issuer` and `jwks_uri` exactly. Confirm it advertises authorization, token and end-session endpoints. The browser must be allowed to retrieve metadata and exchange the code from the registered origin.

## 2. Configure local files

Create `.env.local` in the project root using [.env.example](../.env.example). Set `VITE_IAM_AUTHORITY` to the exact issuer, `VITE_IAM_CLIENT_ID` to the public OAuth client ID and `VITE_IAM_METADATA_URL` to the discovery document URL. Keep `openid profile email` and the API permission in `VITE_IAM_SCOPE`. Restart Vite after edits.

Merge the IAM settings from [backend/env.example](../backend/env.example) into `backend/.env`. Set `IAM_ISSUER` to the same issuer and `IAM_JWKS_URL` to `jwks_uri`. Match `IAM_AUDIENCE` and `IAM_REQUIRED_SCOPE` to the API settings. Keep `FRONTEND_URL=http://localhost:8080`.

With PostgreSQL running locally, create an empty database, for example with `createdb mochi_iam_test`. Set `MOCHI_TEST_DATABASE_URL` to its connection string, for example `postgresql://localhost/mochi_iam_test` for a local role that can connect without a password. Use a new database per IAM issuer. Leave any shared `DATABASE_URL` unchanged. The older seed and database scripts target the legacy configuration. Do not use them for this setup.

## 3. Provision and run

From the repository root, with the Python environment activated, run the following. Run init only once per empty test database. Substitute the real Development subject and test account details before running add.

```sh
cd backend
python -m pip install -r requirements.txt
python manage_teachers.py init
python manage_teachers.py add --subject 'IAM_SUBJECT' --email 'teacher@example.org' --first-name Test --last-name Teacher
python app.py
```

The administrator command inserts the user and linked teacher in a single transaction. The existing column name `asgardeo_id` stores the IAM subject. Duplicate subjects and emails fail without overwriting existing accounts.

In a second terminal at the repository root, run `npm ci` and `npm run dev`. Open **http://localhost:8080** and click **Teacher Login**. Sign out from Home or the dashboard. After expiry, sign in again. No refresh token is required.

## 4. Verify

- Open a private page in a fresh browser session. Sign in and confirm you return to that page only after the teacher check succeeds.
- Confirm there is no signup option. Try an IAM account without a teacher record and verify that access is denied. Repeat login with the approved teacher and confirm the database counts do not change.
- The public `GET /api/health` should return 200. Protected endpoints require a bearer access token. A 401 indicates missing or failed token validation. A 403 indicates a missing permission or teacher record. A 503 indicates unavailable keys or database access.
- Run `npm test` at the repository root and `python -m unittest test_iam` inside `backend`. These checks use synthetic credentials.
