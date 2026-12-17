import { createClient } from "npm:@supabase/supabase-js@2";
import { AwsClient } from "npm:aws4fetch@1.0.20";

const BUCKET = "lhc01";
const MAX_BACKUP = 16 * 1024 * 1024;
const MAX_NOTAS = 2 * 1024 * 1024;
const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

function resposta(status: number, body: Record<string, unknown>) {
  return Response.json(body, { status, headers: { "Cache-Control": "no-store" } });
}

async function lerLimitado(request: Request, limite: number) {
  // Limita o corpo recebido mesmo quando a extensão não vem no cabeçalho.
  const tamanho = Number(request.headers.get("Content-Length"));
  if (tamanho > limite || !request.body) return null;
  const reader = request.body.getReader();
  const blocos: Uint8Array[] = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.length;
    if (total > limite) {
      await reader.cancel();
      return null;
    }
    blocos.push(value);
  }
  const corpo = new Uint8Array(total);
  let posicao = 0;
  for (const bloco of blocos) {
    corpo.set(bloco, posicao);
    posicao += bloco.length;
  }
  return corpo;
}

function dadosDasNotas(corpo: Uint8Array) {
  let notas: unknown;
  try {
    notas = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(corpo));
  } catch {
    return null;
  }
  if (!Array.isArray(notas)) return null;
  for (const nota of notas) {
    if (!nota || typeof nota !== "object" || Object.keys(nota).length !== 3 ||
      typeof nota.chave !== "string" || !/^\d{44}$/.test(nota.chave) ||
      !(nota.fornecedor === null || (typeof nota.fornecedor === "string" && nota.fornecedor.length <= 500)) ||
      !(nota.data === null || (typeof nota.data === "string" && nota.data.length <= 30))) {
      return null;
    }
  }
  return JSON.stringify(notas.map(({ chave, fornecedor, data }) => ({ chave, fornecedor, data })));
}

Deno.serve(async (request) => {
  const method = request.method;
  if (method !== "POST" && method !== "GET") return resposta(405, { error: "method_not_allowed" });
  const authorization = request.headers.get("Authorization") ?? "";
  if (!authorization.startsWith("Bearer ")) return resposta(401, { error: "authentication_required" });
  const url = new URL(request.url);
  const modo = url.searchParams.get("tipo");
  const estabelecimento = url.searchParams.get("estabelecimento") ?? "";
  const teste = method === "GET" && modo === "verificar";
  if (!teste && (method !== "POST" || !UUID.test(estabelecimento) || (modo !== "notas" && modo !== "backup"))) {
    return resposta(400, { error: "invalid_request" });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const publicKey = Deno.env.get("SUPABASE_ANON_KEY");
  if (!supabaseUrl || !publicKey) return resposta(503, { error: "auth_not_configured" });
  const client = createClient(supabaseUrl, publicKey, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: identity, error: authError } = await client.auth.getUser();
  if (authError || !identity.user) return resposta(401, { error: "invalid_session" });
  const { data: allowed, error: permissionError } = teste
    ? await client.rpc("is_global_admin")
    : await client.rpc("is_tenant_admin", { p_tenant: estabelecimento });
  if (permissionError || allowed !== true) return resposta(403, { error: "access_denied" });

  const account = Deno.env.get("R2_ACCOUNT_ID") ?? "";
  const accessKeyId = Deno.env.get("R2_ACCESS_KEY_ID");
  const secretAccessKey = Deno.env.get("R2_SECRET_ACCESS_KEY");
  if (!/^[0-9a-f]{32}$/i.test(account) || !accessKeyId || !secretAccessKey) {
    return resposta(503, { error: "storage_not_configured" });
  }
  const r2 = new AwsClient({ accessKeyId, secretAccessKey, service: "s3", region: "auto", retries: 0 });
  const bucketUrl = `https://${account}.r2.cloudflarestorage.com/${BUCKET}`;

  try {
    if (teste) {
      const resultado = await r2.fetch(bucketUrl, { method: "HEAD" });
      return resultado.ok ? resposta(200, { bucket: BUCKET, acessivel: true })
        : resposta(502, { error: "bucket_not_accessible" });
    }

    const notas = modo === "notas";
    const corpo = await lerLimitado(request, notas ? MAX_NOTAS : MAX_BACKUP);
    if (corpo === null) return resposta(413, { error: "file_too_large_or_missing" });
    let dados: BodyInit = corpo;
    if (notas) {
      const resumo = dadosDasNotas(corpo);
      if (resumo === null) return resposta(422, { error: "invalid_invoice_summary" });
      dados = resumo;
    } else if (new TextDecoder().decode(corpo.subarray(0, 16)) !== "SQLite format 3\0") {
      return resposta(422, { error: "invalid_sqlite_backup" });
    }

    const instante = new Date().toISOString().replaceAll(":", "-");
    const chave = `${estabelecimento}/${modo}/${instante}-${crypto.randomUUID()}.${notas ? "json" : "sqlite"}`;
    const resultado = await r2.fetch(`${bucketUrl}/${chave}`, {
      method: "PUT",
      headers: { "Content-Type": notas ? "application/json; charset=utf-8" : "application/vnd.sqlite3" },
      body: dados,
    });
    return resultado.ok ? resposta(201, { bucket: BUCKET, chave })
      : resposta(502, { error: "storage_write_failed" });
  } catch {
    return resposta(502, { error: "storage_unavailable" });
  }
});
