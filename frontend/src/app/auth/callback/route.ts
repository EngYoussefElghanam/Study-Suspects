import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { NextResponse } from "next/server";

// OAuth codes are single-use. Never cache this route or its session cookies.
export const dynamic = "force-dynamic";

function redirectTo(path: "/" | "/login?auth_error=cancelled" | "/login?auth_error=callback") {
  // Only fixed, same-origin destinations are allowed. Relative Location also
  // works behind a reverse proxy without trusting forwarded host headers.
  return new NextResponse(null, {
    status: 303,
    headers: { Location: path, "Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer" },
  });
}

export async function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const code = params.get("code");
  if (params.has("error") || params.has("error_code") || params.has("error_description")) {
    return redirectTo(params.get("error") === "access_denied"
      ? "/login?auth_error=cancelled" : "/login?auth_error=callback");
  }
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!code || !url || !key) return redirectTo("/login?auth_error=callback");

  try {
    const cookieStore = await cookies();
    const supabase = createServerClient(url, key, {
      cookies: {
        getAll: () => cookieStore.getAll(),
        setAll: (cookiesToSet) => {
          for (const { name, value, options } of cookiesToSet) {
            cookieStore.set(name, value, options);
          }
        },
      },
    });
    // Reads the PKCE verifier created by the existing browser Supabase client.
    // Next.js applies cookieStore mutations to the returned route response.
    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error && data.session) return redirectTo("/");
  } catch {
    // Don't expose OAuth codes, token contents, or provider error descriptions.
  }
  return redirectTo("/login?auth_error=callback");
}
