# Enable Google sign-in (Supabase + Next.js)

Email/password sign-in is unchanged. Google is an additional sign-in method using the same Supabase user sessions and backend authorization. No Google secrets belong in the repository or the browser environment. The callback route exchanges the one-time OAuth code using the browser's PKCE verifier cookie, then redirects to the workspace.

## Google Cloud setup (once per OAuth application)

1. Open <https://console.cloud.google.com/auth/overview> and select or create a project. Configure Branding (app name: Study Suspects, support email and developer contact email). Choose External under Audience if students use personal Google accounts. While in Testing, add your account and teammates as test users.
2. Under Data Access, use only the basic OpenID/email/profile scopes; no Gmail or Drive scopes are needed.
3. Under Clients, create an OAuth client of type **Web application**. Add `http://localhost:3000` as an authorized JavaScript origin. Add your actual deployed frontend origin when deploying.
4. In Supabase Dashboard → Authentication → Sign In / Providers → Google, copy the **Callback URL**. Put that exact URL in Google's **Authorized redirect URIs**. It normally looks like `https://YOUR-PROJECT.supabase.co/auth/v1/callback`. This is NOT the Next.js callback URL.
5. Copy the Google Client ID and Client Secret into the Google provider settings in Supabase, enable the provider and save. Do not disable nonce checks for this browser flow.

## Supabase URL configuration

Open Authentication → URL Configuration. During local development set Site URL to `http://localhost:3000` (if already deployed, keep the actual deployed site as Site URL). Add `http://localhost:3000/auth/callback` to **Redirect URLs**. For deployment add the exact HTTPS frontend URL ending in `/auth/callback`, plus the deployed frontend origin in Google Cloud. Avoid broad wildcards. Start and finish the sign-in flow on the same hostname and port so the PKCE cookie is available. Use localhost, not 127.0.0.1, unless separately configuring that origin and callback.

Keep the existing frontend `.env.local` values: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (or the existing legacy anon key), `NEXT_PUBLIC_DATA_MODE=live`, and `NEXT_PUBLIC_API_BASE_URL`. Keep your backend pointed at the same Supabase project. No new environment variables, database migrations or npm dependencies are required for Google sign-in. Do not put the Google client secret in any `NEXT_PUBLIC_*` setting.

## Run and test

Run the backend and frontend as usual. Open `http://localhost:3000/login` and click Continue with Google. After choosing an account and granting consent, the app should return you to the workspace. Try a refresh, sign out, and sign in again. Verify a second user's workspace is isolated; confirm email/password login still works. Verified same-email identities may be automatically linked by Supabase; don't assume different email addresses share a workspace. Test cancellation and an expired/missing callback code; the login page should offer a friendly retry message.

Automated callback tests: from `frontend`, run `node --test tests/google-oauth.test.cjs` (uses the existing TypeScript dev dependency). Run `npm run typecheck` and `npm run build` as well. The callback tests mock Supabase; a real Google consent flow must be checked with your configured project.

## Troubleshooting

- `redirect_uri_mismatch`: Google Cloud must allow the Supabase provider callback exactly, including scheme and path.
- `access_denied` / app in testing: add the selected Google account as a test user in Google Auth Platform; check consent screen configuration.
- Returned to the wrong page: verify the Supabase redirect allowlist includes `/auth/callback` on the exact frontend origin.
- Callback could not complete: start sign-in again in the same browser; don't reuse an old callback URL or switch hostnames. Check that cookies are allowed.
- Signed in but workspace API says unauthorized: verify frontend and backend use the same Supabase project, the backend is running, and its allowed frontend origin is correct.

Official reference: <https://supabase.com/docs/guides/auth/social-sign-in/auth-google> and <https://supabase.com/docs/guides/auth/redirect-urls>.
