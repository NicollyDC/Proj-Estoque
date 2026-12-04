-- Núcleo de identidade, tenant e permissões. Aplicar primeiro em ambiente local.
create extension if not exists pgcrypto with schema extensions;

create table public.establishments (
 id uuid primary key default gen_random_uuid(),
 code text not null unique check(code in ('hotel_lorde_camburi','restaurante')),
 name text not null, created_at timestamptz not null default now()
);
insert into public.establishments(id,code,name) values
 ('9a5c4fd0-96f0-4be9-8f38-853016b23bb1','hotel_lorde_camburi','Hotel Lorde Camburi'),
 ('a1e8a9bc-b1e8-43f6-9215-981c28a845a0','restaurante','Restaurante')
on conflict(code) do update set name=excluded.name;

create table public.profiles (
 id uuid primary key references auth.users(id) on delete restrict,
 display_name text not null default '', is_global_admin boolean not null default false,
 blocked_at timestamptz, created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table public.establishment_memberships (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references public.profiles(id) on delete restrict,
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 role text not null check(role in ('establishment_admin','common_user')),
 active boolean not null default true, created_at timestamptz not null default now(),
 unique(user_id,establishment_id)
);
create table public.permission_catalog(permission_key text primary key, description text not null);
insert into public.permission_catalog values
 ('dashboard.visualizar','Visualizar o painel'),
 ('produtos.visualizar','Consultar produtos'),('produtos.criar','Cadastrar produtos'),
 ('produtos.editar','Editar produtos'),('produtos.excluir','Excluir produtos sem histórico dependente'),
 ('produtos.alterar_destinacao','Alterar destinação'),('produtos.alterar_preco_venda','Alterar preço de venda'),
 ('notas.visualizar','Consultar notas fiscais'),('notas.criar','Cadastrar ou importar notas'),
 ('notas.editar','Editar notas e vincular itens'),('notas.excluir','Excluir notas conforme regras'),
 ('saidas.visualizar','Consultar saídas'),('saidas.criar','Registrar saídas'),
 ('saidas.editar','Editar saídas conforme regras'),('saidas.excluir','Excluir saídas conforme regras'),
 ('estoque.visualizar','Consultar estoque'),('estoque.ajustar','Ajustar estoque'),
 ('relatorios.visualizar','Consultar relatórios'),('relatorios.imprimir','Imprimir relatórios'),
 ('usuarios.visualizar','Consultar usuários'),('usuarios.criar','Criar ou vincular usuários'),
 ('usuarios.ativar','Ativar usuários'),('usuarios.desativar','Desativar usuários'),
 ('usuarios.redefinir_senha','Solicitar redefinição de acesso'),
 ('permissoes.gerenciar','Gerenciar permissões do estabelecimento'),
 ('dispositivos.visualizar','Consultar dispositivos'),('dispositivos.revogar','Revogar dispositivos'),
 ('sincronizacao.visualizar','Consultar sincronização'),('conflitos.resolver','Resolver conflitos'),
 ('auditoria.visualizar','Consultar auditoria'),('configuracoes.gerenciar','Gerenciar configurações')
on conflict do nothing;
create table public.membership_permissions(
 membership_id uuid not null references public.establishment_memberships(id) on delete restrict,
 permission_key text not null references public.permission_catalog(permission_key) on delete restrict,
 granted boolean not null, granted_by uuid references public.profiles(id) on delete restrict,
 updated_at timestamptz not null default now(), primary key(membership_id,permission_key)
);
create table public.devices(
 id uuid primary key default gen_random_uuid(),
 owner_user_id uuid not null references public.profiles(id) on delete restrict,
 label text not null, created_at timestamptz not null default now(),
 last_seen_at timestamptz, revoked_at timestamptz
);
create table public.device_establishments(
 device_id uuid not null references public.devices(id) on delete restrict,
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 active boolean not null default true, primary key(device_id,establishment_id)
);
create table public.audit_logs(
 id bigint generated always as identity primary key,
 establishment_id uuid references public.establishments(id) on delete restrict,
 actor_user_id uuid references public.profiles(id) on delete restrict,
 device_id uuid references public.devices(id) on delete restrict,
 action text not null, entity_type text not null, entity_id uuid,
 details jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create index audit_logs_tenant_created_idx on public.audit_logs(establishment_id,created_at desc);

create function public.is_global_admin() returns boolean language sql stable security definer
set search_path=pg_catalog,public as $$ select exists(
 select 1 from public.profiles p where p.id=(select auth.uid()) and p.is_global_admin and p.blocked_at is null
); $$;
create function public.is_active_member(p_tenant uuid) returns boolean language sql stable security definer
set search_path=pg_catalog,public as $$ select public.is_global_admin() or exists(
 select 1 from public.profiles p join public.establishment_memberships m on m.user_id=p.id
 where p.id=(select auth.uid()) and p.blocked_at is null and m.establishment_id=p_tenant and m.active
); $$;
create function public.is_tenant_admin(p_tenant uuid) returns boolean language sql stable security definer
set search_path=pg_catalog,public as $$ select public.is_global_admin() or exists(
 select 1 from public.profiles p join public.establishment_memberships m on m.user_id=p.id
 where p.id=(select auth.uid()) and p.blocked_at is null and m.establishment_id=p_tenant
 and m.active and m.role='establishment_admin'
); $$;
create function public.has_permission(p_tenant uuid,p_key text) returns boolean language sql stable security definer
set search_path=pg_catalog,public as $$ select public.is_global_admin() or exists(
 select 1 from public.profiles p join public.establishment_memberships m on m.user_id=p.id
 join public.membership_permissions mp on mp.membership_id=m.id
 where p.id=(select auth.uid()) and p.blocked_at is null and m.establishment_id=p_tenant
 and m.active and mp.permission_key=p_key and mp.granted
); $$;
create function public.handle_new_auth_user() returns trigger language plpgsql security definer
set search_path=pg_catalog,public as $$
begin
 insert into public.profiles(id,display_name) values(new.id,coalesce(new.raw_user_meta_data->>'name',''))
 on conflict(id) do nothing;
 return new;
end; $$;
create trigger on_auth_user_created after insert on auth.users
for each row execute function public.handle_new_auth_user();
revoke all on function public.handle_new_auth_user() from public,anon,authenticated;

-- Invocação única via service_role somente em processo administrativo seguro.
create function public.provision_first_global_admin(p_user_id uuid) returns void
language plpgsql security definer set search_path=pg_catalog,public as $$
begin
 if exists(select 1 from public.profiles where is_global_admin) then
  raise exception 'O administrador global inicial já foi provisionado';
 end if;
 update public.profiles set is_global_admin=true,updated_at=now()
 where id=p_user_id and blocked_at is null;
 if not found then raise exception 'Usuário Auth válido não encontrado'; end if;
 insert into public.audit_logs(actor_user_id,action,entity_type,entity_id,details)
 values(p_user_id,'global_admin.provisioned','profile',p_user_id,
 jsonb_build_object('method','secure_service_role_provisioning'));
end; $$;

create function public.manage_membership(p_user_id uuid,p_tenant uuid,p_role text,p_active boolean)
returns uuid language plpgsql security definer set search_path=pg_catalog,public as $$
declare v_actor uuid:=auth.uid(); v_membership uuid;
begin
 if p_role not in('establishment_admin','common_user') then
  raise exception 'invalid_membership_role' using errcode='22023'; end if;
 if not public.is_tenant_admin(p_tenant) then
  raise exception 'membership_management_denied' using errcode='42501'; end if;
 if not exists(select 1 from public.profiles where id=p_user_id and blocked_at is null) then
  raise exception 'active_profile_not_found' using errcode='P0002'; end if;
 insert into public.establishment_memberships(user_id,establishment_id,role,active)
 values(p_user_id,p_tenant,p_role,p_active)
 on conflict(user_id,establishment_id) do update
 set role=excluded.role,active=excluded.active returning id into v_membership;
 insert into public.audit_logs(establishment_id,actor_user_id,action,entity_type,entity_id,details)
 values(p_tenant,v_actor,'membership.changed','membership',v_membership,
 jsonb_build_object('target_user_id',p_user_id,'role',p_role,'active',p_active));
 return v_membership;
end; $$;

create function public.block_profile(p_user_id uuid,p_blocked boolean)
returns void language plpgsql security definer set search_path=pg_catalog,public as $$
declare v_actor uuid:=auth.uid();
begin
 if not public.is_global_admin() then raise exception 'global_admin_required' using errcode='42501'; end if;
 if p_user_id=v_actor then raise exception 'cannot_block_current_global_admin' using errcode='42501'; end if;
 update public.profiles set blocked_at=case when p_blocked then now() else null end,updated_at=now()
 where id=p_user_id;
 if not found then raise exception 'profile_not_found' using errcode='P0002'; end if;
 insert into public.audit_logs(actor_user_id,action,entity_type,entity_id,details)
 values(v_actor,'profile.block_status.changed','profile',p_user_id,jsonb_build_object('blocked',p_blocked));
end; $$;

alter table public.establishments enable row level security;
alter table public.profiles enable row level security;
alter table public.establishment_memberships enable row level security;
alter table public.permission_catalog enable row level security;
alter table public.membership_permissions enable row level security;
alter table public.devices enable row level security;
alter table public.device_establishments enable row level security;
alter table public.audit_logs enable row level security;
create policy tenant_read on public.establishments for select to authenticated using(public.is_active_member(id));
create policy profile_read on public.profiles for select to authenticated using(id=(select auth.uid()) or public.is_global_admin());
create policy profile_self_update on public.profiles for update to authenticated
using(id=(select auth.uid()) and blocked_at is null and not public.is_global_admin())
with check(id=(select auth.uid()) and not is_global_admin() and blocked_at is null);
create policy membership_read on public.establishment_memberships for select to authenticated
using(user_id=(select auth.uid()) or public.is_tenant_admin(establishment_id));
create policy catalog_read on public.permission_catalog for select to authenticated using(true);
create policy permission_read on public.membership_permissions for select to authenticated
using(exists(select 1 from public.establishment_memberships m where m.id=membership_id and
(m.user_id=(select auth.uid()) or public.is_tenant_admin(m.establishment_id))));
create policy device_read on public.devices for select to authenticated
using(owner_user_id=(select auth.uid()) or exists(select 1 from public.device_establishments de
where de.device_id=id and public.is_tenant_admin(de.establishment_id)));
create policy device_tenant_read on public.device_establishments for select to authenticated
using(public.is_active_member(establishment_id) and exists(select 1 from public.devices d where d.id=device_id
and (d.owner_user_id=(select auth.uid()) or public.is_tenant_admin(establishment_id))));
create policy audit_read on public.audit_logs for select to authenticated
using(public.is_global_admin() or (establishment_id is not null and
public.has_permission(establishment_id,'auditoria.visualizar')));
revoke all on public.establishments,public.profiles,public.establishment_memberships,
public.permission_catalog,public.membership_permissions,public.devices,public.device_establishments,
public.audit_logs from anon,authenticated;
grant select on public.establishments,public.profiles,public.establishment_memberships,
public.permission_catalog,public.membership_permissions,public.devices,public.device_establishments,
public.audit_logs to authenticated;
grant update on public.profiles to authenticated;
revoke execute on function public.provision_first_global_admin(uuid) from public,anon,authenticated;
grant execute on function public.provision_first_global_admin(uuid) to service_role;
revoke execute on function public.manage_membership(uuid,uuid,text,boolean) from public,anon;
revoke execute on function public.block_profile(uuid,boolean) from public,anon;
grant execute on function public.manage_membership(uuid,uuid,text,boolean) to authenticated;
grant execute on function public.block_profile(uuid,boolean) to authenticated;
revoke all on function public.is_global_admin() from public,anon;
revoke all on function public.is_active_member(uuid) from public,anon;
revoke all on function public.is_tenant_admin(uuid) from public,anon;
revoke all on function public.has_permission(uuid,text) from public,anon;
grant execute on function public.is_global_admin() to authenticated,service_role;
grant execute on function public.is_active_member(uuid) to authenticated,service_role;
grant execute on function public.is_tenant_admin(uuid) to authenticated,service_role;
grant execute on function public.has_permission(uuid,text) to authenticated,service_role;
