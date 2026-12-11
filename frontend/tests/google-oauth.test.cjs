// Test the actual callback handler with mocked Next.js cookies and Supabase.
// No external credentials, network requests, or frontend server are needed.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, '../src/app/auth/callback/route.ts'), 'utf8');
const compiled = ts.transpileModule(source, {compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020}, reportDiagnostics: true});
assert.deepEqual(compiled.diagnostics, []);

function setup({ fail = false, throwError = false, missingConfig = false, noSession = false, legacyKey = false } = {}) {
  const calls = [];
  const writes = [];
  const modules = {
    'next/headers': { cookies: async () => ({getAll: () => [{name:'pkce-verifier',value:'verifier'}], set: (...args) => writes.push(args)}) },
    'next/server': { NextResponse: Response },
    '@supabase/ssr': { createServerClient: (url, key, config) => {
      calls.push({ url, key, cookies: config.cookies.getAll() });
      return { auth: { exchangeCodeForSession: async code => {
        calls.push(code);
        if (throwError) throw new Error('private provider details');
        if (fail) return { data: { session: null }, error: new Error('private provider details') };
        if (noSession) return { data: { session: null }, error: null };
        config.cookies.setAll([{ name:'session', value:'test-session', options:{path:'/',sameSite:'lax'} }]);
        return { data:{session:{access_token:'test'}}, error:null };
      } } };
    } }
  };
  const env = missingConfig ? {} : {NEXT_PUBLIC_SUPABASE_URL:'https://example.supabase.co', [legacyKey?'NEXT_PUBLIC_SUPABASE_ANON_KEY':'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY']:'public-test-key'};
  const exports = {};
  new Function('require', 'exports', 'process', compiled.outputText)(name => { assert.ok(modules[name], name); return modules[name]; }, exports, {env});
  return { run: suffix => exports.GET(new Request('http://localhost:3000/auth/callback' + suffix)), calls, writes };
}

test('valid code exchanges using PKCE cookie, writes session and redirects to workspace', async () => {
  const s = setup();
  const r = await s.run('?code=one-time-code&next=https://evil.example');
  assert.equal(r.status, 303);
  assert.equal(r.headers.get('location'), '/');
  assert.equal(r.headers.get('cache-control'), 'private, no-store');
  assert.equal(r.headers.get('referrer-policy'), 'no-referrer');
  assert.deepEqual(s.calls, [{url:'https://example.supabase.co',key:'public-test-key',cookies:[{name:'pkce-verifier',value:'verifier'}]}, 'one-time-code']);
  assert.deepEqual(s.writes, [['session','test-session',{path:'/',sameSite:'lax'}]]);
});
test('cancelled consent returns to login without exchange or raw details', async () => {
  const s = setup(); const r = await s.run('?error=access_denied&error_description=private&code=unused');
  assert.equal(r.headers.get('location'), '/login?auth_error=cancelled'); assert.deepEqual(s.calls, []);
});
test('provider error is sanitized and no exchange occurs', async () => {
  const s = setup(); const r = await s.run('?error_code=provider_error&error_description=private');
  assert.equal(r.headers.get('location'), '/login?auth_error=callback'); assert.deepEqual(s.calls, []);
});
test('missing code returns to login without exchange', async () => {
  const s = setup(); const r = await s.run('?next=https://evil.example');
  assert.equal(r.headers.get('location'), '/login?auth_error=callback'); assert.deepEqual(s.calls, []);
});
test('expired or invalid code does not create a session', async () => {
  const s = setup({fail:true}); const r = await s.run('?code=expired');
  assert.equal(r.headers.get('location'), '/login?auth_error=callback'); assert.deepEqual(s.writes, []);
});
test('network exception and missing session are recoverable', async () => {
  for (const options of [{throwError:true},{noSession:true}]) {
    const s = setup(options); const r = await s.run('?code=code');
    assert.equal(r.headers.get('location'), '/login?auth_error=callback'); assert.deepEqual(s.writes, []);
  }
});
test('missing configuration returns safely and legacy anon key remains supported', async () => {
  const s = setup({missingConfig:true}); const r = await s.run('?code=code');
  assert.equal(r.headers.get('location'), '/login?auth_error=callback'); assert.deepEqual(s.calls, []);
  const legacy = setup({legacyKey:true}); assert.equal((await legacy.run('?code=code')).headers.get('location'), '/');
});
