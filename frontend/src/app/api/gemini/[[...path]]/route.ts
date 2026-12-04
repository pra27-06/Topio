import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 120;
export const preferredRegion = ["iad1"];

const GEMINI_UPSTREAM_ORIGIN = "https://generativelanguage.googleapis.com";

async function proxyGeminiRequest(
  req: NextRequest,
  context: { params: Promise<{ path?: string[] }> },
): Promise<NextResponse> {
  const { path = [] } = await context.params;
  if (!path.length || (path[0] !== "v1beta" && path[0] !== "v1")) {
    return NextResponse.json({ error: "Unsupported Gemini API path." }, { status: 400 });
  }

  const apiKey = req.headers.get("x-goog-api-key") || req.nextUrl.searchParams.get("key");
  if (!apiKey) {
    return NextResponse.json({ error: "Missing Gemini API key." }, { status: 401 });
  }

  const targetUrl = `${GEMINI_UPSTREAM_ORIGIN}/${path.join("/")}${req.nextUrl.search}`;
  const forwardHeaders = new Headers();
  const contentType = req.headers.get("content-type");
  if (contentType) {
    forwardHeaders.set("content-type", contentType);
  }
  const googKey = req.headers.get("x-goog-api-key");
  if (googKey) {
    forwardHeaders.set("x-goog-api-key", googKey);
  }
  const googClient = req.headers.get("x-goog-api-client");
  if (googClient) {
    forwardHeaders.set("x-goog-api-client", googClient);
  }

  const body =
    req.method === "GET" || req.method === "HEAD" ? undefined : await req.arrayBuffer();

  const upstream = await fetch(targetUrl, {
    method: req.method,
    headers: forwardHeaders,
    body,
    cache: "no-store",
  });

  const respHeaders = new Headers();
  const respType = upstream.headers.get("content-type");
  if (respType) {
    respHeaders.set("content-type", respType);
  }

  const respBytes = await upstream.arrayBuffer();
  return new NextResponse(respBytes, {
    status: upstream.status,
    headers: respHeaders,
  });
}

export async function GET(
  req: NextRequest,
  context: { params: Promise<{ path?: string[] }> },
): Promise<NextResponse> {
  return proxyGeminiRequest(req, context);
}

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ path?: string[] }> },
): Promise<NextResponse> {
  return proxyGeminiRequest(req, context);
}
