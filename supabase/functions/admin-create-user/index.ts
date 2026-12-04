import { createClient } from "npm:@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function json(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

Deno.serve(async (request: Request) => {
  if (request.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }
  if (request.method !== "POST") return json(405, { error: "method_not_allowed" });

  const url = Deno.env.get("SUPABASE_URL");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const authorization = request.headers.get("Authorization") ?? "";
  if (!url || !anonKey || !serviceRoleKey || !authorization.startsWith("Bearer ")) {
    return json(401, { error: "authentication_required" });
  }

  let input: { email?: string; name?: string; establishment_id?: string; role?: string };
  try {
    input = await request.json();
  } catch {
    return json(400, { error: "invalid_request" });
  }
  const email = input.email?.trim().toLowerCase();
  const name = input.name?.trim();
  const tenantId = input.establishment_id;
  const role = input.role;
  if (!email || email.length > 254 || !email.includes("@") || !name || name.length > 160 ||
      !tenantId || !["establishment_admin", "common_user"].includes(role ?? "")) {
    return json(400, { error: "invalid_user_or_membership" });
  }

  const callerClient = createClient(url, anonKey, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const adminClient = createClient(url, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });

  const { data: authResult, error: authError } = await callerClient.auth.getUser();
  if (authError || !authResult.user) return json(401, { error: "invalid_session" });
  const actorId = authResult.user.id;

  const { data: actor, error: actorError } = await adminClient
    .from("profiles")
    .select("is_global_admin,blocked_at")
    .eq("id", actorId)
    .maybeSingle();
  if (actorError || !actor || actor.blocked_at) return json(403, { error: "access_denied" });

  let authorized = actor.is_global_admin === true;
  if (!authorized) {
    const { data: membership, error: membershipError } = await adminClient
      .from("establishment_memberships")
      .select("id,role")
      .eq("user_id", actorId)
      .eq("establishment_id", tenantId)
      .eq("active", true)
      .maybeSingle();
    if (membershipError || !membership || membership.role !== "establishment_admin") {
      return json(403, { error: "access_denied" });
    }
    const { data: grant, error: grantError } = await adminClient
      .from("membership_permissions")
      .select("granted")
      .eq("membership_id", membership.id)
      .eq("permission_key", "usuarios.criar")
      .maybeSingle();
    authorized = !grantError && grant?.granted === true;
  }
  if (!authorized) return json(403, { error: "access_denied" });

  const { data: invite, error: inviteError } = await adminClient.auth.admin.inviteUserByEmail(email, {
    data: { name },
  });
  if (inviteError || !invite.user) return json(409, { error: "invite_not_created" });

  const { data: membership, error: createMembershipError } = await adminClient
    .from("establishment_memberships")
    .insert({ user_id: invite.user.id, establishment_id: tenantId, role, active: true })
    .select("id")
    .single();
  if (createMembershipError || !membership) {
    // Conta sem membership permanece sem acesso a dados; não apagar conta Auth aqui.
    return json(500, { error: "invite_created_membership_pending_admin_repair" });
  }

  const { error: auditError } = await adminClient.from("audit_logs").insert({
    establishment_id: tenantId,
    actor_user_id: actorId,
    action: "user.invited",
    entity_type: "profile",
    entity_id: invite.user.id,
    details: { membership_id: membership.id, role },
  });
  if (auditError) return json(500, { error: "user_created_audit_pending_admin_repair" });

  return json(201, { user_id: invite.user.id, membership_id: membership.id, status: "invited" });
});
