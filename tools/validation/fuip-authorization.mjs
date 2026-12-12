// Reference authorization decision only; not an issuer or token parser.
// Grant and membership inputs MUST come from authenticated introspection and
// authoritative resource state, never directly from a client.
const id = v => typeof v === 'string' && /^[A-Za-z0-9_-]{1,128}$/.test(v);
const strings = v => Array.isArray(v) && v.every(x => typeof x === 'string') && new Set(v).size === v.length;
const deny = reason => ({allowed:false,reason});
export function authorize(registry, grant, membership, request, now) {
  if (!registry || registry.schema !== 'aift.fuip.authorization.v1' ||
      registry.issuer_commissioned !== true || registry.status !== 'active') return deny('issuer-disabled');
  if (!grant || !membership || !request || !Number.isSafeInteger(now) || !Array.isArray(registry.applications)) return deny('invalid-input');
  const app = registry.applications.find(a => a.audience === request.audience);
  if (!app || app.enabled !== true) return deny('application-disabled');
  if (grant.active !== true || grant.issuer !== registry.issuer || grant.audience !== request.audience ||
      grant.client_id !== request.client_id || !id(grant.client_id) || !id(grant.subject) ||
      !id(grant.grant_id) || !id(grant.session_id)) return deny('invalid-grant');
  if (!Number.isSafeInteger(grant.issued_at) || !Number.isSafeInteger(grant.expires_at) ||
      grant.issued_at > now || grant.expires_at <= now ||
      grant.expires_at <= grant.issued_at || grant.expires_at - grant.issued_at > 300) return deny('invalid-time');
  if (membership.active !== true || membership.account_active !== true ||
      membership.subject !== grant.subject || membership.audience !== grant.audience ||
      membership.role !== grant.role || !id(grant.tenant) || grant.tenant !== membership.tenant ||
      grant.tenant !== request.tenant || !id(request.resource) ||
      grant.resource !== request.resource || request.resource_tenant !== grant.tenant) return deny('invalid-membership-or-resource');
  if (!Object.hasOwn(app.roles, grant.role) || !strings(grant.scopes) ||
      !strings(membership.consented_scopes) || !strings(membership.allowed_scopes)) return deny('invalid-scopes');
  if (!grant.scopes.every(s => app.roles[grant.role].includes(s) && membership.allowed_scopes.includes(s) &&
      membership.consented_scopes.includes(s)) || !grant.scopes.includes(request.scope)) return deny('scope-denied');
  return {allowed:true,subject:grant.subject,tenant:grant.tenant,resource:grant.resource};
}
