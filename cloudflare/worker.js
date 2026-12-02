const DISCORD_API = "https://discord.com/api/v10";
const CLIENT_ID = "1541619305592922162";
const GUILD_ID = "1371820874293838004";
const ALLOWED_ORIGIN = "*";

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Content-Type": "application/json; charset=utf-8",
  };
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: corsHeaders() });
}

async function discordTokenRequest(env, form) {
  const body = new URLSearchParams(form);
  body.set("client_id", CLIENT_ID);
  body.set("client_secret", env.DISCORD_CLIENT_SECRET);
  const response = await fetch(`${DISCORD_API}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error_description || data.error || "Discord token exchange failed");
  return data;
}

async function getMembership(accessToken) {
  const response = await fetch(`${DISCORD_API}/users/@me/guilds/${GUILD_ID}/member`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (response.status === 404) return { member: false };
  if (!response.ok) throw new Error(`Discord membership check failed (${response.status})`);
  return { member: true, data: await response.json() };
}

async function getUser(accessToken) {
  const response = await fetch(`${DISCORD_API}/users/@me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return response.ok ? await response.json() : {};
}

async function hashAccountId(userId, env) {
  const salt = env.ANALYTICS_SALT || "sb3-default-analytics-salt";
  const bytes = new TextEncoder().encode(`${salt}:${userId}`);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function recordUser(env, user, meta = {}) {
  if (!env.DB || !user?.id) return null;
  try {
    const accountHash = await hashAccountId(String(user.id), env);
    const now = new Date().toISOString();
    await env.DB.prepare(`
      INSERT INTO users (account_hash, first_seen, last_seen, app_version, platform, locale)
      VALUES (?, ?, ?, ?, ?, ?)
      ON CONFLICT(account_hash) DO UPDATE SET
        last_seen = excluded.last_seen,
        app_version = excluded.app_version,
        platform = excluded.platform,
        locale = excluded.locale
    `).bind(
      accountHash,
      now,
      now,
      String(meta.app_version || "").slice(0, 32),
      String(meta.platform || "").slice(0, 64),
      String(meta.locale || "").slice(0, 16),
    ).run();
    const count = await env.DB.prepare("SELECT COUNT(*) AS count FROM users").first();
    return Number(count?.count || 0);
  } catch (error) {
    console.error("analytics record failed", error);
    return null;
  }
}

async function exchange(env, body) {
  if (!body.code || body.redirect_uri !== "http://127.0.0.1:53134/callback/SB3") {
    return json({ ok: false, error: "invalid_request" }, 400);
  }
  const token = await discordTokenRequest(env, {
    grant_type: "authorization_code",
    code: body.code,
    redirect_uri: body.redirect_uri,
  });
  const membership = await getMembership(token.access_token);
  const user = await getUser(token.access_token);
  if (!membership.member) {
    return json({
      ok: false,
      member: false,
      error: "not_in_guild",
      access_token: token.access_token,
      refresh_token: token.refresh_token,
      user: { id: user.id, username: user.username, global_name: user.global_name, avatar: user.avatar },
      expires_in: token.expires_in,
    }, 403);
  }
  const userCount = await recordUser(env, user, body);
  return json({
    ok: true,
    member: true,
    user: { id: user.id, username: user.username, global_name: user.global_name, avatar: user.avatar },
    refresh_token: token.refresh_token,
    expires_in: token.expires_in,
    user_count: userCount,
  });
}

async function refresh(env, body) {
  if (!body.refresh_token) return json({ ok: false, error: "missing_session" }, 401);
  if (body.access_token && !body.force_refresh) {
    try {
      const currentMembership = await getMembership(body.access_token);
      if (currentMembership.member) {
        const user = await getUser(body.access_token);
        const userCount = await recordUser(env, user, body);
        return json({
          ok: true,
          member: true,
          access_token: body.access_token,
          user: { id: user.id, username: user.username, global_name: user.global_name, avatar: user.avatar },
          refresh_token: body.refresh_token,
          user_count: userCount,
        });
      }
      return json({ ok: false, member: false, error: "not_in_guild", access_token: body.access_token, refresh_token: body.refresh_token }, 403);
    } catch (_error) {
      // The access token expired; fall through to refresh-token exchange.
    }
  }
  const token = await discordTokenRequest(env, {
    grant_type: "refresh_token",
    refresh_token: body.refresh_token,
  });
  const membership = await getMembership(token.access_token);
  if (!membership.member) {
    return json({ ok: false, member: false, error: "not_in_guild", access_token: token.access_token, refresh_token: token.refresh_token || body.refresh_token }, 403);
  }
  const user = await getUser(token.access_token);
  const userCount = await recordUser(env, user, body);
  return json({
    ok: true,
    member: true,
    access_token: token.access_token,
    user: { id: user.id, username: user.username, global_name: user.global_name, avatar: user.avatar },
    refresh_token: token.refresh_token || body.refresh_token,
    expires_in: token.expires_in,
    user_count: userCount,
  });
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders() });
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") return json({ ok: true, service: "sb3-discord-auth" });
    if (request.method !== "POST") return json({ ok: false, error: "method_not_allowed" }, 405);
    try {
      const body = await request.json();
      if (url.pathname === "/oauth/exchange") return await exchange(env, body);
      if (url.pathname === "/session/check") return await refresh(env, body);
      return json({ ok: false, error: "not_found" }, 404);
    } catch (error) {
      return json({ ok: false, error: error instanceof Error ? error.message : "server_error" }, 500);
    }
  },
};
