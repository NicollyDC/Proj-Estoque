-- Entidades centrais. Quantidades e valores são NUMERIC(20,6): nenhuma
-- redução de precisão é feita no banco; valores devem ser quantizados no cliente.
-- Timestamps são timestamptz (instantes absolutos, serializados em UTC no protocolo).

create table public.products (
 id uuid primary key, establishment_id uuid not null references public.establishments(id) on delete restrict,
 legacy_source_id text, legacy_local_id bigint, code text not null, name text not null, unit text,
 minimum_quantity numeric(20,6) not null default 0 check(minimum_quantity>=0),
 destination text not null check(destination in ('Revenda','Uso e Consumo')),
 sale_price numeric(20,6) check(sale_price is null or sale_price>0), active boolean not null default true,
 version bigint not null default 1 check(version>0), created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(), unique(establishment_id,id), unique(establishment_id,code),
 unique(establishment_id,legacy_source_id,legacy_local_id),
 check(destination='Revenda' or sale_price is null)
);
create table public.product_destination_history (
 id uuid primary key default gen_random_uuid(), establishment_id uuid not null, product_id uuid not null,
 old_destination text, new_destination text not null, justification text not null,
 actor_user_id uuid not null references public.profiles(id) on delete restrict,
 created_at timestamptz not null default now(),
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.product_sale_price_history (
 id uuid primary key default gen_random_uuid(), establishment_id uuid not null, product_id uuid not null,
 old_price numeric(20,6), new_price numeric(20,6), justification text not null,
 actor_user_id uuid not null references public.profiles(id) on delete restrict,
 created_at timestamptz not null default now(),
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.invoices (
 id uuid primary key, establishment_id uuid not null references public.establishments(id) on delete restrict,
 legacy_source_id text, legacy_local_id bigint, number text not null, supplier text,
 issued_at timestamptz, invoice_key text, billed boolean not null default false, billed_at timestamptz,
 version bigint not null default 1 check(version>0), created_at timestamptz not null default now(),
 unique(establishment_id,id), unique(establishment_id,legacy_source_id,legacy_local_id)
);
create unique index invoices_key_unique_per_tenant on public.invoices(establishment_id,invoice_key)
where invoice_key is not null and invoice_key<>'';
create table public.invoice_items (
 id uuid primary key, establishment_id uuid not null, invoice_id uuid not null, product_id uuid,
 supplier_code text, description text, quantity numeric(20,6), unit text,
 stock_factor numeric(20,6) not null default 1, stock_quantity numeric(20,6),
 line_total numeric(20,6), unit_value numeric(20,6),
 foreign key(establishment_id,invoice_id) references public.invoices(establishment_id,id) on delete restrict,
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.supplier_product_links (
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 supplier text not null, supplier_code text not null, product_id uuid not null,
 factor numeric(20,6) not null default 1, primary key(establishment_id,supplier,supplier_code),
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.stock_exits (
 id uuid primary key, establishment_id uuid not null references public.establishments(id) on delete restrict,
 legacy_source_id text, legacy_local_id bigint, responsible text not null, exit_type text,
 occurred_at timestamptz not null, source_operation_id uuid not null unique,
 created_by uuid not null references public.profiles(id) on delete restrict,
 created_at timestamptz not null default now(), unique(establishment_id,id),
 unique(establishment_id,legacy_source_id,legacy_local_id)
);
create table public.stock_exit_items (
 id uuid primary key default gen_random_uuid(), establishment_id uuid not null, exit_id uuid not null,
 product_id uuid not null, quantity numeric(20,6) not null check(quantity>0),
 unit_value numeric(20,6), subtotal numeric(20,6),
 foreign key(establishment_id,exit_id) references public.stock_exits(establishment_id,id) on delete restrict,
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.stock_balances (
 establishment_id uuid not null, product_id uuid not null, quantity numeric(20,6) not null default 0,
 version bigint not null default 1 check(version>0), updated_at timestamptz not null default now(),
 primary key(establishment_id,product_id),
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.stock_movements (
 id uuid primary key default gen_random_uuid(), establishment_id uuid not null, product_id uuid not null,
 source_operation_id uuid not null, movement_type text not null check(movement_type in ('entry','exit','adjustment','reversal')),
 quantity_delta numeric(20,6) not null check(quantity_delta<>0), unit_value numeric(20,6),
 occurred_at timestamptz not null, created_at timestamptz not null default now(),
 unique(source_operation_id,product_id),
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.stock_adjustments (
 id uuid primary key, establishment_id uuid not null, product_id uuid not null,
 source_operation_id uuid not null unique, previous_quantity numeric(20,6) not null,
 new_quantity numeric(20,6) not null, quantity_delta numeric(20,6) not null,
 unit_value numeric(20,6) not null default 0, reason text not null,
 actor_user_id uuid not null references public.profiles(id) on delete restrict,
 occurred_at timestamptz not null,
 foreign key(establishment_id,product_id) references public.products(establishment_id,id) on delete restrict
);
create table public.sync_operations (
 operation_id uuid primary key, establishment_id uuid not null references public.establishments(id) on delete restrict,
 device_id uuid not null references public.devices(id) on delete restrict,
 actor_user_id uuid not null references public.profiles(id) on delete restrict,
 operation_type text not null, entity_id uuid not null, payload jsonb not null,
 canonical_payload text not null, payload_sha256 text not null check(payload_sha256 ~ '^[0-9a-f]{64}$'),
 dependencies uuid[] not null default '{}',
 state text not null check(state in ('applied','conflict','pending_dependency','rejected')),
 result jsonb not null, client_created_at timestamptz not null,
 received_at timestamptz not null default now(), processed_at timestamptz,
 unique(establishment_id,operation_id)
);
create index sync_operations_status_idx on public.sync_operations(establishment_id,state,received_at);
create table public.sync_operation_dependencies (
 operation_id uuid not null references public.sync_operations(operation_id) on delete restrict,
 dependency_operation_id uuid not null references public.sync_operations(operation_id) on delete restrict,
 primary key(operation_id,dependency_operation_id), check(operation_id<>dependency_operation_id)
);
create table public.sync_conflicts (
 id uuid primary key default gen_random_uuid(), operation_id uuid not null unique
 references public.sync_operations(operation_id) on delete restrict,
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 conflict_type text not null, details jsonb not null,
 resolution_operation_id uuid references public.sync_operations(operation_id) on delete restrict,
 resolved_at timestamptz, created_at timestamptz not null default now()
);
create table public.legacy_id_map (
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 source_id text not null, table_name text not null, local_id bigint not null,
 global_id uuid not null, created_at timestamptz not null default now(),
 primary key(establishment_id,source_id,table_name,local_id), unique(establishment_id,global_id)
);
create table public.sync_cursors (
 establishment_id uuid not null references public.establishments(id) on delete restrict,
 device_id uuid not null references public.devices(id) on delete restrict,
 cursor_value bigint not null default 0 check(cursor_value>=0), updated_at timestamptz not null default now(),
 primary key(establishment_id,device_id)
);

create function public.apply_sync_operation(
 p_operation_id uuid,p_establishment_id uuid,p_device_id uuid,p_operation_type text,
 p_entity_id uuid,p_payload jsonb,p_canonical_payload text,p_payload_sha256 text,
 p_dependencies uuid[] default '{}',p_client_created_at timestamptz default now()
) returns jsonb language plpgsql security definer
set search_path=pg_catalog,public,extensions as $$
declare
 v_actor uuid:=auth.uid(); v_existing public.sync_operations%rowtype;
 v_device_ok boolean; v_conflict jsonb; v_item jsonb; v_product uuid;
 v_qty numeric(20,6); v_balance numeric(20,6); v_expected_version bigint;
 v_new_quantity numeric(20,6); v_reason text; v_occurred timestamptz;
 v_exit_type text; v_responsible text; v_exit_id uuid;
begin
 if v_actor is null then raise exception 'authentication_required' using errcode='28000'; end if;
 if not public.is_active_member(p_establishment_id) then
  raise exception 'establishment_access_denied' using errcode='42501'; end if;
 if p_operation_type not in ('stock.exit.create','stock.adjustment.set') then
  raise exception 'operation_type_unsupported' using errcode='0A000'; end if;
 if (p_operation_type='stock.exit.create' and not public.has_permission(p_establishment_id,'saidas.criar'))
  or (p_operation_type='stock.adjustment.set' and not public.has_permission(p_establishment_id,'estoque.ajustar')) then
  raise exception 'operation_type_or_permission_unsupported' using errcode='42501'; end if;
 select exists(select 1 from public.devices d join public.device_establishments de on de.device_id=d.id
 where d.id=p_device_id and d.owner_user_id=v_actor and d.revoked_at is null
 and de.establishment_id=p_establishment_id and de.active) into v_device_ok;
 if not v_device_ok then raise exception 'device_not_authorized' using errcode='42501'; end if;
 if p_canonical_payload::jsonb is distinct from p_payload then
  raise exception 'canonical_payload_mismatch' using errcode='22023'; end if;
 if encode(extensions.digest(convert_to(p_canonical_payload,'UTF8'),'sha256'),'hex')<>lower(p_payload_sha256) then
  raise exception 'payload_hash_mismatch' using errcode='22023'; end if;
 if p_operation_type='stock.adjustment.set' and
  (scale((p_payload->>'quantity')::numeric)>6 or scale(coalesce((p_payload->>'unit_value')::numeric,0))>6) then
  raise exception 'numeric_scale_exceeds_six_places' using errcode='22003'; end if;
 if p_operation_type='stock.exit.create' and exists(
  select 1 from jsonb_array_elements(p_payload->'items') e
  where scale((e.value->>'quantity')::numeric)>6
   or scale(coalesce((e.value->>'unit_value')::numeric,0))>6
   or scale(coalesce((e.value->>'subtotal')::numeric,0))>6
 ) then raise exception 'numeric_scale_exceeds_six_places' using errcode='22003'; end if;
 perform pg_advisory_xact_lock(hashtextextended(p_operation_id::text,0));
 select * into v_existing from public.sync_operations where operation_id=p_operation_id;
 if found then
  if v_existing.establishment_id<>p_establishment_id or v_existing.payload_sha256<>lower(p_payload_sha256)
   or v_existing.operation_type<>p_operation_type or v_existing.entity_id<>p_entity_id
   or v_existing.device_id<>p_device_id or v_existing.actor_user_id<>v_actor
   or v_existing.dependencies<>coalesce(p_dependencies,'{}') then
   raise exception 'operation_id_payload_mismatch' using errcode='22023'; end if;
  if v_existing.state<>'pending_dependency' then
   return v_existing.result || jsonb_build_object('operation_id',p_operation_id);
  end if;
  if exists(select 1 from unnest(v_existing.dependencies) dep left join public.sync_operations applied
   on applied.operation_id=dep and applied.establishment_id=p_establishment_id
   where applied.operation_id is null or applied.state<>'applied') then
   return v_existing.result || jsonb_build_object('operation_id',p_operation_id);
  end if;
  delete from public.sync_operations where operation_id=p_operation_id;
 end if;
 if exists(select 1 from unnest(coalesce(p_dependencies,'{}'::uuid[])) dep
 left join public.sync_operations applied on applied.operation_id=dep
 and applied.establishment_id=p_establishment_id where applied.operation_id is null or applied.state<>'applied') then
  insert into public.sync_operations(operation_id,establishment_id,device_id,actor_user_id,operation_type,
   entity_id,payload,canonical_payload,payload_sha256,dependencies,state,result,client_created_at,processed_at)
  values(p_operation_id,p_establishment_id,p_device_id,v_actor,p_operation_type,p_entity_id,p_payload,
   p_canonical_payload,lower(p_payload_sha256),coalesce(p_dependencies,'{}'),'pending_dependency',
   jsonb_build_object('state','pending_dependency'),p_client_created_at,now());
  return jsonb_build_object('state','pending_dependency','operation_id',p_operation_id);
 end if;
 v_occurred:=coalesce((p_payload->>'occurred_at')::timestamptz,p_client_created_at);
 if p_operation_type='stock.adjustment.set' then
  v_product:=(p_payload->>'product_id')::uuid;
  v_new_quantity:=(p_payload->>'quantity')::numeric;
  v_expected_version:=(p_payload->>'expected_version')::bigint;
  v_reason:=nullif(btrim(p_payload->>'reason'),'');
  if v_new_quantity is null or v_expected_version is null or v_expected_version<1
   or v_new_quantity<0 or v_reason is null then
   raise exception 'invalid_stock_adjustment_payload' using errcode='22023'; end if;
  perform 1 from public.products p where p.id=v_product and p.establishment_id=p_establishment_id and p.active for share;
  if not found then raise exception 'product_not_found' using errcode='23503'; end if;
  insert into public.stock_balances(establishment_id,product_id,quantity) values(p_establishment_id,v_product,0)
   on conflict do nothing;
  select quantity into v_balance from public.stock_balances
   where establishment_id=p_establishment_id and product_id=v_product for update;
  select version into v_expected_version from public.stock_balances
   where establishment_id=p_establishment_id and product_id=v_product for update;
  if v_expected_version<>(p_payload->>'expected_version')::bigint then
   v_conflict:=jsonb_build_object('kind','stale_stock_adjustment','product_id',v_product,
    'current_quantity',v_balance,'requested_quantity',v_new_quantity,'current_version',v_expected_version);
   insert into public.sync_operations(operation_id,establishment_id,device_id,actor_user_id,operation_type,
    entity_id,payload,canonical_payload,payload_sha256,dependencies,state,result,client_created_at,processed_at)
   values(p_operation_id,p_establishment_id,p_device_id,v_actor,p_operation_type,p_entity_id,p_payload,
    p_canonical_payload,lower(p_payload_sha256),coalesce(p_dependencies,'{}'),'conflict',
    jsonb_build_object('state','conflict','details',v_conflict),p_client_created_at,now());
   insert into public.sync_conflicts(operation_id,establishment_id,conflict_type,details)
    values(p_operation_id,p_establishment_id,'stale_stock_adjustment',v_conflict);
   insert into public.audit_logs(establishment_id,actor_user_id,device_id,action,entity_type,entity_id,details)
    values(p_establishment_id,v_actor,p_device_id,'sync.conflict.created','stock_adjustment',p_entity_id,v_conflict);
   return jsonb_build_object('state','conflict','operation_id',p_operation_id,'details',v_conflict);
  end if;
  insert into public.stock_adjustments(id,establishment_id,product_id,source_operation_id,
   previous_quantity,new_quantity,quantity_delta,unit_value,reason,actor_user_id,occurred_at)
  values(p_entity_id,p_establishment_id,v_product,p_operation_id,v_balance,v_new_quantity,
   v_new_quantity-v_balance,coalesce((p_payload->>'unit_value')::numeric,0),v_reason,v_actor,v_occurred);
  if v_new_quantity<>v_balance then
   update public.stock_balances set quantity=v_new_quantity,version=version+1,updated_at=now()
    where establishment_id=p_establishment_id and product_id=v_product;
   insert into public.stock_movements(establishment_id,product_id,source_operation_id,movement_type,
    quantity_delta,unit_value,occurred_at)
   values(p_establishment_id,v_product,p_operation_id,'adjustment',v_new_quantity-v_balance,
    coalesce((p_payload->>'unit_value')::numeric,0),v_occurred);
  end if;
 else
  v_responsible:=nullif(btrim(p_payload->>'responsible'),'');
  if v_responsible is null or jsonb_typeof(p_payload->'items')<>'array'
    or jsonb_array_length(p_payload->'items')=0 then
   raise exception 'invalid_stock_exit_payload' using errcode='22023'; end if;
  v_exit_type:=p_payload->>'exit_type';
  -- Quantidades repetidas do mesmo produto são agregadas antes da checagem de saldo.
  for v_product,v_qty in select (e.value->>'product_id')::uuid,sum((e.value->>'quantity')::numeric)
   from jsonb_array_elements(p_payload->'items') e group by (e.value->>'product_id')::uuid order by 1
  loop
   if v_qty<=0 then raise exception 'invalid_stock_quantity' using errcode='22023'; end if;
   perform 1 from public.products p where p.id=v_product and p.establishment_id=p_establishment_id and p.active for share;
   if not found then raise exception 'product_not_found' using errcode='23503'; end if;
   insert into public.stock_balances(establishment_id,product_id,quantity) values(p_establishment_id,v_product,0)
    on conflict do nothing;
   select quantity into v_balance from public.stock_balances
    where establishment_id=p_establishment_id and product_id=v_product for update;
   if v_balance<v_qty then
    v_conflict:=jsonb_build_object('kind','insufficient_stock','product_id',v_product,
     'available',v_balance,'requested',v_qty);
   insert into public.sync_operations(operation_id,establishment_id,device_id,actor_user_id,operation_type,
    entity_id,payload,canonical_payload,payload_sha256,dependencies,state,result,client_created_at,processed_at)
   values(p_operation_id,p_establishment_id,p_device_id,v_actor,p_operation_type,p_entity_id,p_payload,
    p_canonical_payload,lower(p_payload_sha256),coalesce(p_dependencies,'{}'),'conflict',
    jsonb_build_object('state','conflict','details',v_conflict),p_client_created_at,now());
   insert into public.sync_conflicts(operation_id,establishment_id,conflict_type,details)
    values(p_operation_id,p_establishment_id,'insufficient_stock',v_conflict);
   insert into public.audit_logs(establishment_id,actor_user_id,device_id,action,entity_type,entity_id,details)
    values(p_establishment_id,v_actor,p_device_id,'sync.conflict.created','stock_exit',p_entity_id,v_conflict);
    return jsonb_build_object('state','conflict','operation_id',p_operation_id,'details',v_conflict);
   end if;
  end loop;
  v_exit_id:=p_entity_id;
  insert into public.stock_exits(id,establishment_id,responsible,exit_type,occurred_at,source_operation_id,created_by)
  values(v_exit_id,p_establishment_id,v_responsible,v_exit_type,v_occurred,p_operation_id,v_actor);
  for v_item in select value from jsonb_array_elements(p_payload->'items') loop
   v_product:=(v_item->>'product_id')::uuid; v_qty:=(v_item->>'quantity')::numeric;
   insert into public.stock_exit_items(establishment_id,exit_id,product_id,quantity,unit_value,subtotal)
   values(p_establishment_id,v_exit_id,v_product,v_qty,nullif(v_item->>'unit_value','')::numeric,
    nullif(v_item->>'subtotal','')::numeric);
  end loop;
  for v_product,v_qty in select (e.value->>'product_id')::uuid,sum((e.value->>'quantity')::numeric)
   from jsonb_array_elements(p_payload->'items') e group by (e.value->>'product_id')::uuid order by 1
  loop
   update public.stock_balances set quantity=quantity-v_qty,version=version+1,updated_at=now()
    where establishment_id=p_establishment_id and product_id=v_product;
   insert into public.stock_movements(establishment_id,product_id,source_operation_id,movement_type,
    quantity_delta,occurred_at)
   values(p_establishment_id,v_product,p_operation_id,'exit',-v_qty,v_occurred);
  end loop;
 end if;
 insert into public.sync_operations(operation_id,establishment_id,device_id,actor_user_id,operation_type,
  entity_id,payload,canonical_payload,payload_sha256,dependencies,state,result,client_created_at,processed_at)
 values(p_operation_id,p_establishment_id,p_device_id,v_actor,p_operation_type,p_entity_id,p_payload,
  p_canonical_payload,lower(p_payload_sha256),coalesce(p_dependencies,'{}'),'applied',
  jsonb_build_object('state','applied','entity_id',p_entity_id),p_client_created_at,now());
 insert into public.sync_operation_dependencies(operation_id,dependency_operation_id)
  select p_operation_id,dep from unnest(coalesce(p_dependencies,'{}')) dep;
 insert into public.audit_logs(establishment_id,actor_user_id,device_id,action,entity_type,entity_id,details)
 values(p_establishment_id,v_actor,p_device_id,
  case when p_operation_type='stock.exit.create' then 'stock.exit.created' else 'stock.adjustment.created' end,
  case when p_operation_type='stock.exit.create' then 'stock_exit' else 'stock_adjustment' end,
  p_entity_id,jsonb_build_object('operation_id',p_operation_id));
 return jsonb_build_object('state','applied','operation_id',p_operation_id,'entity_id',p_entity_id);
end; $$;

create function public.register_device(p_device_id uuid,p_label text,p_establishment_id uuid)
returns uuid language plpgsql security definer set search_path=pg_catalog,public as $$
declare v_actor uuid:=auth.uid();
begin
 if v_actor is null then raise exception 'authentication_required' using errcode='28000'; end if;
 if not public.is_active_member(p_establishment_id) then raise exception 'establishment_access_denied' using errcode='42501'; end if;
 insert into public.devices(id,owner_user_id,label) values(p_device_id,v_actor,left(btrim(p_label),120))
 on conflict(id) do update set label=excluded.label
 where devices.owner_user_id=v_actor and devices.revoked_at is null;
 if not found then raise exception 'device_not_owned_or_revoked' using errcode='42501'; end if;
 insert into public.device_establishments(device_id,establishment_id) values(p_device_id,p_establishment_id,true)
 on conflict(device_id,establishment_id) do update set active=true;
 insert into public.audit_logs(establishment_id,actor_user_id,device_id,action,entity_type,entity_id)
 values(p_establishment_id,v_actor,p_device_id,'device.registered','device',p_device_id);
 return p_device_id;
end; $$;

create function public.revoke_device(p_device_id uuid,p_establishment_id uuid)
returns void language plpgsql security definer set search_path=pg_catalog,public as $$
declare v_actor uuid:=auth.uid();
begin
 if v_actor is null then raise exception 'authentication_required' using errcode='28000'; end if;
 if not public.has_permission(p_establishment_id,'dispositivos.revogar') then
  raise exception 'device_revocation_denied' using errcode='42501'; end if;
 update public.device_establishments set active=false
 where device_id=p_device_id and establishment_id=p_establishment_id and active;
 if not found then raise exception 'active_device_membership_not_found' using errcode='P0002'; end if;
 insert into public.audit_logs(establishment_id,actor_user_id,device_id,action,entity_type,entity_id)
 values(p_establishment_id,v_actor,p_device_id,'device.revoked','device',p_device_id);
end; $$;

create function public.set_membership_permission(p_membership_id uuid,p_permission_key text,p_granted boolean)
returns void language plpgsql security definer set search_path=pg_catalog,public as $$
declare v_tenant uuid; v_target uuid; v_actor uuid:=auth.uid();
begin
 select establishment_id,user_id into v_tenant,v_target from public.establishment_memberships
 where id=p_membership_id and active;
 if not found then raise exception 'membership_not_found' using errcode='P0002'; end if;
 if not public.is_tenant_admin(v_tenant) then raise exception 'permission_management_denied' using errcode='42501'; end if;
 if v_target=v_actor and p_granted and not public.is_global_admin() then
  raise exception 'cannot_grant_permission_to_self' using errcode='42501'; end if;
 if not exists(select 1 from public.permission_catalog where permission_key=p_permission_key) then
  raise exception 'unknown_permission' using errcode='22023'; end if;
 insert into public.membership_permissions(membership_id,permission_key,granted,granted_by)
 values(p_membership_id,p_permission_key,p_granted,v_actor)
 on conflict(membership_id,permission_key) do update
 set granted=excluded.granted,granted_by=excluded.granted_by,updated_at=now();
 insert into public.audit_logs(establishment_id,actor_user_id,action,entity_type,entity_id,details)
 values(v_tenant,v_actor,'membership.permission.changed','membership',p_membership_id,
 jsonb_build_object('permission',p_permission_key,'granted',p_granted));
end; $$;

alter table public.products enable row level security;
alter table public.product_destination_history enable row level security;
alter table public.product_sale_price_history enable row level security;
alter table public.invoices enable row level security;
alter table public.invoice_items enable row level security;
alter table public.supplier_product_links enable row level security;
alter table public.stock_exits enable row level security;
alter table public.stock_exit_items enable row level security;
alter table public.stock_balances enable row level security;
alter table public.stock_movements enable row level security;
alter table public.stock_adjustments enable row level security;
alter table public.sync_operations enable row level security;
alter table public.sync_operation_dependencies enable row level security;
alter table public.sync_conflicts enable row level security;
alter table public.legacy_id_map enable row level security;
alter table public.sync_cursors enable row level security;
create policy products_read on public.products for select to authenticated using(
 public.has_permission(establishment_id,'produtos.visualizar') or public.has_permission(establishment_id,'estoque.visualizar'));
create policy product_destination_history_read on public.product_destination_history for select to authenticated using(
 public.has_permission(establishment_id,'auditoria.visualizar'));
create policy product_price_history_read on public.product_sale_price_history for select to authenticated using(
 public.has_permission(establishment_id,'auditoria.visualizar'));
create policy invoices_read on public.invoices for select to authenticated using(public.has_permission(establishment_id,'notas.visualizar'));
create policy invoice_items_read on public.invoice_items for select to authenticated using(public.has_permission(establishment_id,'notas.visualizar'));
create policy supplier_links_read on public.supplier_product_links for select to authenticated using(public.has_permission(establishment_id,'notas.visualizar'));
create policy stock_exits_read on public.stock_exits for select to authenticated using(public.has_permission(establishment_id,'saidas.visualizar'));
create policy stock_exit_items_read on public.stock_exit_items for select to authenticated using(public.has_permission(establishment_id,'saidas.visualizar'));
create policy stock_balances_read on public.stock_balances for select to authenticated using(public.has_permission(establishment_id,'estoque.visualizar'));
create policy stock_movements_read on public.stock_movements for select to authenticated using(public.has_permission(establishment_id,'estoque.visualizar'));
create policy stock_adjustments_read on public.stock_adjustments for select to authenticated using(public.has_permission(establishment_id,'estoque.visualizar'));
create policy sync_operations_read on public.sync_operations for select to authenticated using(public.has_permission(establishment_id,'sincronizacao.visualizar'));
create policy sync_conflicts_read on public.sync_conflicts for select to authenticated using(
 public.has_permission(establishment_id,'sincronizacao.visualizar') or public.has_permission(establishment_id,'conflitos.resolver'));
create policy legacy_map_read on public.legacy_id_map for select to authenticated using(public.is_tenant_admin(establishment_id));
create policy cursors_read on public.sync_cursors for select to authenticated using(public.is_active_member(establishment_id)
 and exists(select 1 from public.devices d where d.id=device_id and d.owner_user_id=(select auth.uid())));
revoke all on public.products,public.product_destination_history,public.product_sale_price_history,
public.invoices,public.invoice_items,public.supplier_product_links,public.stock_exits,public.stock_exit_items,
public.stock_balances,public.stock_movements,public.stock_adjustments,public.sync_operations,
public.sync_operation_dependencies,public.sync_conflicts,public.legacy_id_map,public.sync_cursors from anon,authenticated;
grant select on public.products,public.product_destination_history,public.product_sale_price_history,
public.invoices,public.invoice_items,public.supplier_product_links,public.stock_exits,public.stock_exit_items,
public.stock_balances,public.stock_movements,public.stock_adjustments,public.sync_operations,
public.sync_operation_dependencies,public.sync_conflicts,public.legacy_id_map,public.sync_cursors to authenticated;
revoke execute on function public.apply_sync_operation(uuid,uuid,uuid,text,uuid,jsonb,text,text,uuid[],timestamptz) from public,anon;
revoke execute on function public.register_device(uuid,text,uuid) from public,anon;
revoke execute on function public.revoke_device(uuid,uuid) from public,anon;
revoke execute on function public.set_membership_permission(uuid,text,boolean) from public,anon;
grant execute on function public.apply_sync_operation(uuid,uuid,uuid,text,uuid,jsonb,text,text,uuid[],timestamptz) to authenticated;
grant execute on function public.register_device(uuid,text,uuid) to authenticated;
grant execute on function public.revoke_device(uuid,uuid) to authenticated;
grant execute on function public.set_membership_permission(uuid,text,boolean) to authenticated;
