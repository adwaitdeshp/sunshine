import { NextResponse, type NextRequest } from "next/server";

// Optional site-wide password for the hosted app.
// Set SUNSHINE_PASSWORD (and optionally SUNSHINE_USERNAME, default "sunshine")
// in the hosting dashboard to turn it on; leave it unset for an open site.
export function proxy(request: NextRequest) {
  const password = process.env.SUNSHINE_PASSWORD;
  if (!password) return NextResponse.next();
  const username = process.env.SUNSHINE_USERNAME || "sunshine";

  const header = request.headers.get("authorization") ?? "";
  if (header.startsWith("Basic ")) {
    try {
      const decoded = atob(header.slice(6));
      const i = decoded.indexOf(":");
      if (decoded.slice(0, i) === username && decoded.slice(i + 1) === password) {
        return NextResponse.next();
      }
    } catch {
      /* malformed header: fall through to the login prompt */
    }
  }
  return new NextResponse("Password required", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="Sunshine Kundli", charset="UTF-8"' },
  });
}

export const config = {
  // The health check must stay open so the host can see the app is up.
  matcher: ["/((?!api/health|_next/static|_next/image|favicon.ico).*)"],
};
