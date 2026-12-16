# Mochi VTA login for local development

An administrator provisions each account. Each user needs a Development IAM account, the API permission and a matching PostgreSQL record. Login never creates records. Use test data only.

## 1. Configure the Development application

Open **Choreo Identity & Access Management → Mochi → Default Project → Applications → Mochi VTA**. The following directions use the tabs visible in the supplied console. Field names inside those tabs may vary.

1. Open **Credentials** and locate the Development OAuth client ID. Check **Overview** for the environment URLs and OpenID Connect discovery link. The application UUID in the browser address bar is not a confirmed OAuth client ID. Never put a secret in Vite.
2. Check **Access** and **Advanced** for the OAuth redirect and browser origin settings. Register exactly `http://localhost:8080` for sign-in, sign-out and the allowed origin. Use a public SPA with authorization code and PKCE S256. Leave agent sign-in off.
3. Open the application's **Flows** tab. Select hosted username and password sign-in. Disable self-registration for Mochi and remove any sign-up path from its hosted login flow. If the flow is shared, use a dedicated login-only flow. The **Allowed user types** field on **Access** describes signup eligibility. Selecting Person alone does not disable registration. Test that direct registration is unavailable too.
4. Open **Resource servers** in the sidebar. Configure a Mochi API audience and a permission restricted to approved teachers and admins. Use `https://mochi-api.example.com` as the resource server identifier and set both `VITE_IAM_AUDIENCE` and `IAM_AUDIENCE` to that exact value. React sends this identifier during authorization and code exchange. Keep `VITE_FLASK_API_URL=http://localhost:5000` for actual HTTP requests. The expected permission is `mochi:access`. Leave the project default unchanged. In **Token**, verify that Development issues RS256 JWT access tokens with the API audience, a stable user subject and the permission in the space-separated `scope` claim. Keep the API audience distinct from the React client ID. If Choreo uses a different scope name or audience, update the examples below. If it uses a different claim format, verify the tenant contract before connecting it. Keep all checks enabled.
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

In a second terminal at the repository root, run `npm ci` and `npm run dev`. Open **http://localhost:8080** and click **Sign in**. Sign out from Home or the dashboard. After expiry, sign in again. No refresh token is required.

## 4. Verify

- Open a private page in a fresh browser session. Sign in and confirm you return to that page only after the account check succeeds.
- Confirm there is no signup option. Try an IAM account without a teacher record and verify that access is denied unless the account is explicitly provisioned as an admin. Repeat login with the approved teacher and confirm the database counts do not change.
- The public `GET /api/health` should return 200. Protected endpoints require a bearer access token. A 401 indicates missing or failed token validation. A 403 indicates a missing permission or approved account. A 503 indicates unavailable keys or database access.
- Run `npm test` at the repository root and `python -m unittest test_iam` inside `backend`. These checks use synthetic credentials.


## 5. Admin access

Every protected request requires a verified access token with `mochi:access`. Flask matches its subject to the local account and checks the signed scopes against `users.role` on every request.

| Sign-in action | Required database role | Granted Mochi scopes |
| --- | --- | --- |
| Sign in | teacher with teacher row | `mochi:access` only |
| Admin sign in | admin | `mochi:access` and `mochi:admin` |

Flask returns HTTP 403 when the signed scopes disagree with the database role. Mochi also checks the role from `/api/auth/me` against the sign-in option saved for the tab. If Choreo grants only teacher access after Admin sign in, the app displays Access denied. Sign out and use the matching option. The button choice cannot grant API permissions. Keep `VITE_IAM_SCOPE` and `IAM_REQUIRED_SCOPE` at their standard values. These checks protect application requests. Direct database access and edits to classroom assignments still require separate database controls.

- **Teacher** is the default. Teachers need a linked teacher row. They can access students through classrooms assigned to their teacher ID, including related health, medication, speech and progress records. A teacher without a classroom sees an empty roster. Teachers see their own revision games.
- **Admin** can use all Mochi application routes across institutes, including unassigned students. An admin does not need a teacher row. This grants no Choreo console or database administration privileges.
- Lessons, announcements, calendars, timetables, emergency contacts and library images without a student link remain shared. Newly saved library images have no student link.

In **Resource servers → Mochi VTA Backend API**, add a permission with scope `mochi:admin`. Grant both scopes to **Admin** and only `mochi:access` to **Teacher**. Assign a separate user to Admin. Check the application's API access and deploy the changes to Development. Verify the subject. From the backend directory, provision the local account with the following command, substituting the approved user's details.

```sh
python manage_teachers.py add --role admin --subject 'IAM_SUBJECT' --email 'admin@example.org' --first-name Admin --last-name Example
```

Verify with fresh Development sessions. Teacher1 must receive only the base Mochi permission even if requesting admin access, or Choreo must reject that request. Stop rollout if Choreo grants Teacher1 the admin scope. An approved admin using **Admin sign in** should get both scopes and an admin response from `/api/auth/me`. Never share raw tokens.

Keep Teacher1 as a teacher. Remove the local admin grant when revoking admin access, even if the IAM role changes. Revoke the IAM permission as well when removing all app access.

Run `MOCHI_ROLE_TESTS=1 python -m unittest test_iam test_roles` with the local test database running. The tests use temporary PostgreSQL tables and synthetic users.

## 6. Optional read-only Neon preview

The default mode uses only the isolated local database. Set `MOCHI_NEON_PREVIEW=1` in the ignored backend environment file and restart Flask to show existing Neon data. Set it back to `0` and restart to return to local records. Keep the local PostgreSQL service running in both modes.

- `MOCHI_TEST_DATABASE_URL` remains the account directory. Only the two approved subjects configured in `PREVIEW_TEACHER_SUB` and `PREVIEW_ADMIN_SUB` may view Neon. Both still require the expected local role and signed Choreo scopes.
- `PREVIEW_TEACHER_ID` and `PREVIEW_INSTITUTE_ID` select the existing teacher in Neon. Each request checks that the teacher has no matching user and the institute agrees with all assigned classes and students. A changed link or inconsistent assignment denies access. The mapping lives in local configuration only.
- `DATABASE_URL` is used for read-only transactions. Only GET and OPTIONS are allowed. Features using POST, including AI generation, cannot be used in preview. The Admin sees all classrooms and student records available through existing views. Reminders lack classroom ownership and are restricted to Admin. Health and speech dashboard links use database-backed views.
- This does not restrict the privileges of the Neon credential outside the app. Keep it private. Before enabling any production writes, use a dedicated least-privilege role, resolve stale account references, verify active users and handle schema differences such as missing assessment IDs and required game owners.

Run `python -m unittest test_iam test_neon_preview` from the backend directory for offline checks. The preview tests simulate database connections.
