import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { authorize } from '../tools/validation/fuip-authorization.mjs';
const registry=JSON.parse(readFileSync(new URL('../manifests/fuip-authorization.v1.json',import.meta.url),'utf8'));
const active=JSON.parse(JSON.stringify(registry));
active.status='active'; active.issuer_commissioned=true;
active.applications.find(a=>a.id==='cloud').enabled=true;
const grant={active:true,issuer:registry.issuer,audience:'aift-cloud',client_id:'cloud-web',subject:'account-1',grant_id:'grant-1',session_id:'session-1',issued_at:100,expires_at:400,tenant:'tenant-1',resource:'workspace-1',role:'member',scopes:['cloud:workspace:read']};
const member={active:true,account_active:true,subject:'account-1',audience:'aift-cloud',tenant:'tenant-1',role:'member',allowed_scopes:['cloud:workspace:read'],consented_scopes:['cloud:workspace:read']};
const request={audience:'aift-cloud',client_id:'cloud-web',tenant:'tenant-1',resource:'workspace-1',resource_tenant:'tenant-1',scope:'cloud:workspace:read'};
const grantChanges=[{active:false},{issuer:'https://wrong.invalid'},{audience:'aift-mcp'},{audience:'aift-booksmith'},{client_id:'other'},{subject:'other'},{tenant:'other'},{resource:'other'},{role:'administrator'},{role:'__proto__'},{scopes:['cloud:*']},{scopes:['cloud:compute:execute']},{scopes:['booksmith:read']},{scopes:['cloud:workspace:read','cloud:workspace:read']},{expires_at:101},{expires_at:401},{issued_at:102},{grant_id:''},{session_id:''}];
const memberChanges=[{active:false},{account_active:false},{subject:'other'},{tenant:'other'},{role:'operator'},{allowed_scopes:[]},{consented_scopes:[]}];
const requestChanges=[{audience:'aift-booksmith'},{client_id:'other'},{tenant:'other'},{resource:'other'},{resource_tenant:'other'},{scope:'cloud:compute:execute'},{scope:'cloud:storage:write'}];
function matrix(){
 return [authorize(active,grant,member,request,101).allowed,!authorize(registry,grant,member,request,101).allowed,
 ...grantChanges.map(x=>!authorize(active,{...grant,...x},member,request,101).allowed),
 ...memberChanges.map(x=>!authorize(active,grant,{...member,...x},request,101).allowed),
 ...requestChanges.map(x=>!authorize(active,grant,member,{...request,...x},101).allowed)];
}

test('ten disabled audiences, unique exact permissions, legacy separation',()=>{
 assert.equal(registry.applications.length,10);
 assert.equal(new Set(registry.applications.map(a=>a.audience)).size,10);
 assert.ok(registry.applications.every(a=>!a.enabled));
 for(const app of registry.applications) for(const scopes of Object.values(app.roles)){
  assert.ok(scopes.every(s=>s.startsWith(app.id+':')&&!s.includes('*')));
  assert.equal(new Set(scopes).size,scopes.length);
 }
 assert.equal(registry.legacy.audience,'aift-mcp');
 assert.equal(registry.issuer_commissioned,false);
 assert.equal(registry.constraints.workload_execution,false);
 assert.equal(registry.constraints.monetary_execution,false);
});
test('synthetic positive and negative authorization matrix',()=>{
 for(const [i,ok] of matrix().entries()) assert.equal(ok,true,'case '+i);
});
