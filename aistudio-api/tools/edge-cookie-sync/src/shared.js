export const DEFAULT_SETTINGS = {
  serverUrl: "http://127.0.0.1:8080",
  adminToken: "",
  namePrefix: "",
  importMode: "probe", // "probe" | "single"
  singleAuthUser: "0",
  autoSyncEnabled: true,
  autoRefreshSession: true,
  autoWakeTab: true,
  proactiveRefreshMinutes: 90,
};

export const DEFAULT_SYNC_STATE = {
  lastSyncAt: 0,
  lastSyncOk: null,
  lastSyncTrigger: "",
  lastSyncMessage: "",
  lastImportedCount: 0,
  lastImportedAccounts: [],
  lastSyncedCoreFingerprint: "",
  lastSyncedFullFingerprint: "",
  pendingCookieSyncAt: 0,
  pendingCookieForce: false,
  lastTabWakeAt: 0,
  needsManualLogin: false,
};

export const DISCARDABLE_COOKIE_NAMES = new Set([
  "_ga",
  "_gid",
  "_gat",
  "_gcl_au",
  "1P_JAR",
  "DV",
  "AEC",
  "NID",
  "OSID",
  "__Secure-OSID",
  "__Host-GAPS",
  "ACCOUNT_CHOOSER",
]);

export const ALLOWED_HOST_COOKIES = new Set([
  "__Host-1PLSID",
  "__Host-3PLSID",
]);

export const CORE_SESSION_COOKIES = [
  "SID",
  "HSID",
  "SSID",
  "APISID",
  "SAPISID",
  "__Secure-1PSID",
  "__Secure-3PSID",
  "__Secure-1PAPISID",
  "__Secure-3PAPISID",
  "LSID",
  "__Host-1PLSID",
  "__Host-3PLSID",
];

export const ROTATING_COOKIE_NAMES = [
  "__Secure-1PSIDTS",
  "__Secure-3PSIDTS",
  "SIDCC",
  "__Secure-1PSIDCC",
  "__Secure-3PSIDCC",
];

function stripHostBrackets(hostname) {
  let host = String(hostname || "").trim().toLowerCase();
  if (host.startsWith("[") && host.endsWith("]")) {
    host = host.slice(1, -1);
  }
  return host.replace(/\.$/, "");
}

export function isLocalOrPrivateHost(hostname) {
  const host = stripHostBrackets(hostname);
  if (!host) return false;
  if (host === "localhost" || host === "::1" || host === "0:0:0:0:0:0:0:1") {
    return true;
  }
  if (
    host.endsWith(".localhost") ||
    host.endsWith(".local") ||
    host.endsWith(".ts.net")
  ) {
    return true;
  }
  const parts = host.split(".");
  if (
    parts.length === 4 &&
    parts.every((p) => /^\d{1,3}$/.test(p) && Number(p) <= 255)
  ) {
    const [a, b] = parts.map(Number);
    if (a === 10) return true;
    if (a === 127) return true;
    if (a === 192 && b === 168) return true;
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 100 && b >= 64 && b <= 127) return true;
    return false;
  }
  // IPv6 链路本地/唯一本地地址（fe80::/10, fc00::/7）
  if (/^f[cd][0-9a-f]{2}:/i.test(host) || /^fe[89ab][0-9a-f]:/i.test(host)) {
    return true;
  }
  return false;
}

function extractHostnameFromServerInput(text) {
  const authority = String(text || "").split(/[/?#]/, 1)[0];
  try {
    return new URL(`http://${authority}`).hostname;
  } catch {
    return authority.replace(/^[^@]*@/, "").replace(/:\d+$/, "");
  }
}

export function normalizeServerUrl(raw) {
  let text = String(raw || "").trim();
  if (!text) return DEFAULT_SETTINGS.serverUrl;
  if (!/^https?:\/\//i.test(text)) {
    const hostname = extractHostnameFromServerInput(text);
    const scheme = isLocalOrPrivateHost(hostname) ? "http" : "https";
    text = `${scheme}://${text}`;
  }
  return text.replace(/\/+$/, "");
}

export function isInsecureRemoteHttpUrl(url) {
  const text = String(url || "").trim();
  if (!text) return false;
  const normalized = normalizeServerUrl(text);
  if (!/^http:\/\//i.test(normalized)) return false;
  try {
    const parsed = new URL(normalized);
    return !isLocalOrPrivateHost(parsed.hostname);
  } catch {
    return false;
  }
}

export function getOriginPattern(serverUrl) {
  const url = new URL(normalizeServerUrl(serverUrl));
  return `${url.protocol}//${url.hostname}/*`;
}

export async function loadSettings() {
  const res = await chrome.storage.local.get("settings");
  return { ...DEFAULT_SETTINGS, ...(res.settings || {}) };
}

export async function saveSettings(partial) {
  const current = await loadSettings();
  const next = {
    ...current,
    ...partial,
    serverUrl: normalizeServerUrl(partial.serverUrl ?? current.serverUrl),
  };
  await chrome.storage.local.set({ settings: next });
  return next;
}

export async function loadSyncState() {
  const res = await chrome.storage.local.get("syncState");
  return { ...DEFAULT_SYNC_STATE, ...(res.syncState || {}) };
}

export async function saveSyncState(partial) {
  const current = await loadSyncState();
  const next = { ...current, ...partial };
  await chrome.storage.local.set({ syncState: next });
  return next;
}

async function sha256Hex(text) {
  const bytes = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function shouldKeepCookie(cookie, fromAccountsHost) {
  const name = String(cookie?.name || "").trim();
  const value = String(cookie?.value || "").trim();
  if (!name || !value) return false;
  if (DISCARDABLE_COOKIE_NAMES.has(name)) return false;
  if (name.startsWith("_ga_") || name.startsWith("_gcl_")) return false;
  if (name.startsWith("__Host-") && !ALLOWED_HOST_COOKIES.has(name)) {
    return false;
  }
  if (fromAccountsHost) {
    return (
      name === "LSID" ||
      ALLOWED_HOST_COOKIES.has(name) ||
      CORE_SESSION_COOKIES.includes(name)
    );
  }
  return true;
}

function formatCookie(c) {
  return {
    domain: c.domain,
    expirationDate: c.expirationDate ?? null,
    hostOnly: Boolean(c.hostOnly),
    httpOnly: Boolean(c.httpOnly),
    name: c.name,
    path: c.path || "/",
    sameSite: c.sameSite || "unspecified",
    secure: Boolean(c.secure),
    session: Boolean(c.session),
    value: c.value,
  };
}

export async function collectGoogleCookies() {
  const [aistudioList, makersuiteList, accountsList] = await Promise.all([
    chrome.cookies.getAll({ url: "https://aistudio.google.com/" }),
    chrome.cookies.getAll({
      url: "https://alkalimakersuite-pa.clients6.google.com/",
    }),
    chrome.cookies.getAll({ url: "https://accounts.google.com/" }),
  ]);

  const seenNames = new Set();
  const collected = [];

  const buckets = [
    { list: aistudioList, fromAccounts: false },
    { list: makersuiteList, fromAccounts: false },
    { list: accountsList, fromAccounts: true },
  ];

  for (const bucket of buckets) {
    for (const rawCookie of bucket.list || []) {
      if (!shouldKeepCookie(rawCookie, bucket.fromAccounts)) continue;
      if (seenNames.has(rawCookie.name)) continue;
      seenNames.add(rawCookie.name);
      collected.push(formatCookie(rawCookie));
    }
  }

  const hasSessionId =
    seenNames.has("__Secure-1PSID") ||
    seenNames.has("SID") ||
    seenNames.has("__Secure-3PSID");
  const hasApiSid =
    seenNames.has("SAPISID") ||
    seenNames.has("__Secure-3PAPISID") ||
    seenNames.has("__Secure-1PAPISID") ||
    seenNames.has("APISID");
  const hasLoginCreds = Boolean(hasSessionId && hasApiSid);

  const hasRotationSeed = Boolean(
    seenNames.has("LSID") ||
      seenNames.has("__Host-1PLSID") ||
      seenNames.has("__Host-3PLSID") ||
      seenNames.has("__Secure-1PSIDTS") ||
      seenNames.has("__Secure-3PSIDTS")
  );

  const byName = new Map(collected.map((c) => [c.name, c.value]));
  const corePairs = CORE_SESSION_COOKIES.filter((n) => byName.has(n)).map(
    (n) => `${n}=${byName.get(n)}`
  );
  const allPairs = [...byName.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([k, v]) => `${k}=${v}`);

  const [coreFingerprint, fullFingerprint] = await Promise.all([
    sha256Hex(corePairs.join(";")),
    sha256Hex(allPairs.join(";")),
  ]);

  return {
    cookies: collected,
    names: Array.from(seenNames),
    count: collected.length,
    hasLoginCreds,
    hasRotationSeed,
    coreFingerprint,
    fullFingerprint,
  };
}

export async function refreshGoogleViaFetch() {
  const results = await Promise.allSettled([
    fetch("https://accounts.google.com/RotateCookies", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: '[null,"-1234567890",0]',
    }),
    fetch(
      "https://accounts.google.com/RotateCookiesPage?origin=https://aistudio.google.com&yt_pid=1",
      { method: "GET", credentials: "include" }
    ),
    fetch("https://ogs.google.com/u/0/widget/account", {
      method: "GET",
      credentials: "include",
    }),
    fetch("https://aistudio.google.com/", {
      method: "GET",
      credentials: "include",
      redirect: "manual",
    }),
  ]);

  await sleep(450);

  const aistudioRes = results[3];
  const aistudioStatus =
    aistudioRes.status === "fulfilled" ? aistudioRes.value.status : 0;
  return { aistudioStatus };
}

function isLoginRedirectUrl(rawUrl) {
  const url = String(rawUrl || "");
  if (!url) return false;
  return /accounts\.google\.com\/.*(ServiceLogin|signin|AccountChooser|InteractiveLogin)/i.test(
    url
  ) || /aistudio\.google\.com\/welcome\b/i.test(url);
}

export async function refreshGoogleViaBackgroundTab() {
  try {
    if (typeof chrome.windows?.getAll === "function") {
      const wins = await chrome.windows.getAll({ windowTypes: ["normal"] });
      if (!wins || wins.length === 0) {
        return { attempted: false, loggedOut: false, reason: "no_window" };
      }
    }
  } catch {
    // Continue if windows API unavailable
  }

  let tab = null;
  try {
    tab = await chrome.tabs.create({
      url: "https://aistudio.google.com/",
      active: false,
    });
    if (!tab?.id) {
      return { attempted: false, loggedOut: false, reason: "create_failed" };
    }
    const tabId = tab.id;

    await new Promise((resolve) => {
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        chrome.tabs.onUpdated.removeListener(onUpdated);
        clearTimeout(timeoutId);
        resolve();
      };
      const onUpdated = (updatedId, changeInfo) => {
        if (updatedId === tabId && changeInfo.status === "complete") {
          done();
        }
      };
      chrome.tabs.onUpdated.addListener(onUpdated);
      const timeoutId = setTimeout(done, 15000);
    });

    // Wait briefly for RotateCookiesPage iframe & OGS scripts to update Edge cookies
    await sleep(2500);

    let finalUrl = "";
    try {
      const latest = await chrome.tabs.get(tabId);
      finalUrl = latest?.url || "";
    } catch {
      finalUrl = "";
    }

    return {
      attempted: true,
      loggedOut: isLoginRedirectUrl(finalUrl),
      finalUrl,
    };
  } catch (err) {
    return {
      attempted: false,
      loggedOut: false,
      reason: err?.message || "tab_wake_error",
    };
  } finally {
    if (tab?.id) {
      await chrome.tabs.remove(tab.id).catch(() => {});
    }
  }
}

export async function tryReadConsoleTokenFromTabs(serverUrl) {
  try {
    const parsed = new URL(normalizeServerUrl(serverUrl));
    const patterns = [`${parsed.protocol}//${parsed.hostname}/*`];
    if (parsed.hostname === "127.0.0.1") {
      patterns.push(`${parsed.protocol}//localhost/*`);
    } else if (parsed.hostname === "localhost") {
      patterns.push(`${parsed.protocol}//127.0.0.1/*`);
    }

    const tabs = await chrome.tabs.query({ url: patterns });
    for (const tab of tabs) {
      if (!tab.id || !tab.url) continue;
      let tabPort = "";
      try {
        const tu = new URL(tab.url);
        tabPort = tu.port || (tu.protocol === "https:" ? "443" : "80");
      } catch {
        continue;
      }
      const targetPort =
        parsed.port || (parsed.protocol === "https:" ? "443" : "80");
      if (tabPort !== targetPort) continue;

      try {
        const results = await chrome.scripting.executeScript({
          target: { tabId: tab.id },
          func: () => {
            try {
              return window.localStorage.getItem("asp_api_token") || "";
            } catch {
              return "";
            }
          },
        });
        const found = String(results?.[0]?.result || "").trim();
        if (found) return found;
      } catch {
        // Ignore inaccessible tabs
      }
    }
  } catch {
    // Ignore permission or query errors
  }
  return "";
}

export async function apiRequest(
  serverUrl,
  path,
  { method = "GET", token = "", body = null, timeoutMs = 12000 } = {}
) {
  const base = normalizeServerUrl(serverUrl);
  const url = `${base}${path}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const headers = {
    Accept: "application/json",
  };
  if (token && String(token).trim()) {
    headers.Authorization = `Bearer ${String(token).trim()}`;
  }
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const res = await fetch(url, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });

    const text = await res.text();
    let json = null;
    if (text) {
      try {
        json = JSON.parse(text);
      } catch {
        json = null;
      }
    }

    if (!res.ok) {
      const msg =
        json?.error?.message ||
        json?.detail?.message ||
        (typeof json?.detail === "string" ? json.detail : "") ||
        `HTTP ${res.status}`;
      const err = new Error(msg);
      err.status = res.status;
      err.payload = json;
      throw err;
    }

    return json;
  } catch (err) {
    if (err.name === "AbortError") {
      const timeoutErr = new Error("请求超时，请检查网关是否响应缓慢或代理连接");
      timeoutErr.status = 0;
      throw timeoutErr;
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function resolveEffectiveToken(settings) {
  let token = String(settings.adminToken || "").trim();
  let recovered = false;
  if (!token) {
    const tabToken = await tryReadConsoleTokenFromTabs(settings.serverUrl);
    if (tabToken) {
      token = tabToken;
      recovered = true;
      await saveSettings({ adminToken: token });
    }
  }
  return { token, recovered };
}

export async function checkServerStatus(customSettings = null) {
  const settings = customSettings || (await loadSettings());
  const serverUrl = normalizeServerUrl(settings.serverUrl);

  try {
    await apiRequest(serverUrl, "/health", { timeoutMs: 3000 });
  } catch (err) {
    return {
      online: false,
      authEnabled: false,
      authOk: false,
      tokenRecovered: false,
      accounts: [],
      rotationAccounts: {},
      error: err.message || "无法连接到本地网关",
    };
  }

  let authEnabled = false;
  try {
    const authRes = await apiRequest(serverUrl, "/auth/check", {
      timeoutMs: 3000,
    });
    authEnabled = Boolean(authRes?.auth_enabled);
  } catch {
    authEnabled = false;
  }

  let { token, recovered } = await resolveEffectiveToken(settings);

  try {
    const [accounts, rotation] = await Promise.all([
      apiRequest(serverUrl, "/api/accounts", { token, timeoutMs: 5000 }),
      apiRequest(serverUrl, "/rotation", { token, timeoutMs: 5000 }).catch(
        () => ({ accounts: {} })
      ),
    ]);
    return {
      online: true,
      authEnabled,
      authOk: true,
      tokenRecovered: recovered,
      accounts: Array.isArray(accounts) ? accounts : [],
      rotationAccounts: rotation?.accounts || {},
      error: "",
    };
  } catch (err) {
    if (err.status === 401 && !recovered) {
      const tabToken = await tryReadConsoleTokenFromTabs(serverUrl);
      if (tabToken && tabToken !== token) {
        await saveSettings({ adminToken: tabToken });
        try {
          const [accounts, rotation] = await Promise.all([
            apiRequest(serverUrl, "/api/accounts", {
              token: tabToken,
              timeoutMs: 5000,
            }),
            apiRequest(serverUrl, "/rotation", {
              token: tabToken,
              timeoutMs: 5000,
            }).catch(() => ({ accounts: {} })),
          ]);
          return {
            online: true,
            authEnabled,
            authOk: true,
            tokenRecovered: true,
            accounts: Array.isArray(accounts) ? accounts : [],
            rotationAccounts: rotation?.accounts || {},
            error: "",
          };
        } catch {
          // Fall through to 401
        }
      }
    }

    return {
      online: true,
      authEnabled,
      authOk: err.status !== 401,
      tokenRecovered: false,
      accounts: [],
      rotationAccounts: {},
      error:
        err.status === 401
          ? "需要管理密码（与登录网页控制台的密码一致）"
          : err.message || "查询账号失败",
    };
  }
}

function isStaleProbeError(err) {
  return (
    err?.status === 400 &&
    /未探测到有效已登录|cookie/i.test(String(err?.message || ""))
  );
}

export async function syncCookiesToProxy({
  trigger = "manual",
  overrideSettings = null,
  allowWakeTab = true,
  preRefreshFetch = false,
} = {}) {
  const settings = overrideSettings || (await loadSettings());
  const syncStateBefore = await loadSyncState();
  const serverUrl = normalizeServerUrl(settings.serverUrl);

  if (preRefreshFetch && settings.autoRefreshSession) {
    await refreshGoogleViaFetch().catch(() => {});
  }

  let cookieSnapshot = await collectGoogleCookies();
  if (!cookieSnapshot.hasLoginCreds) {
    if (settings.autoRefreshSession) {
      await refreshGoogleViaFetch().catch(() => {});
      cookieSnapshot = await collectGoogleCookies();
    }
    if (!cookieSnapshot.hasLoginCreds) {
      const msg =
        "未检测到有效的 Google 登录凭据，请先在 Edge 中登录 aistudio.google.com";
      await saveSyncState({
        lastSyncAt: Date.now(),
        lastSyncOk: false,
        lastSyncTrigger: trigger,
        lastSyncMessage: msg,
        needsManualLogin: true,
      });
      throw new Error(msg);
    }
  }

  let { token } = await resolveEffectiveToken(settings);
  const mode = settings.importMode === "single" ? "single" : "probe";
  const prefix = String(settings.namePrefix || "").trim();

  const postSnapshot = async (authToken, snap) => {
    const serializedCookies = JSON.stringify(snap.cookies);
    if (mode === "single") {
      return apiRequest(serverUrl, "/api/accounts/import-cookies", {
        method: "POST",
        token: authToken,
        timeoutMs: 30000,
        body: {
          cookies: serializedCookies,
          name: prefix || undefined,
          auth_user: String(settings.singleAuthUser || "0").trim() || "0",
        },
      });
    }
    return apiRequest(serverUrl, "/api/accounts/probe-import", {
      method: "POST",
      token: authToken,
      timeoutMs: 45000,
      body: {
        cookies: serializedCookies,
        name_prefix: prefix || undefined,
      },
    });
  };

  let response;
  try {
    response = await postSnapshot(token, cookieSnapshot);
  } catch (err) {
    if (err.status === 401) {
      const tabToken = await tryReadConsoleTokenFromTabs(serverUrl);
      if (tabToken && tabToken !== token) {
        token = tabToken;
        await saveSettings({ adminToken: token });
        response = await postSnapshot(token, cookieSnapshot);
      } else {
        const msg = "管理密码无效或未填写，请在下方设置中填写管理密码";
        await saveSyncState({
          lastSyncAt: Date.now(),
          lastSyncOk: false,
          lastSyncTrigger: trigger,
          lastSyncMessage: msg,
        });
        const authErr = new Error(msg);
        authErr.status = 401;
        throw authErr;
      }
    } else if (isStaleProbeError(err) && settings.autoRefreshSession) {
      let recovered = false;
      let loggedOut = false;

      // Step 1: Silent fetch refresh inside Edge
      const prevFull = cookieSnapshot.fullFingerprint;
      await refreshGoogleViaFetch().catch(() => ({ aistudioStatus: 0 }));
      cookieSnapshot = await collectGoogleCookies();
      if (cookieSnapshot.fullFingerprint !== prevFull) {
        try {
          response = await postSnapshot(token, cookieSnapshot);
          recovered = true;
        } catch (retryErr) {
          if (!isStaleProbeError(retryErr)) {
            await saveSyncState({
              lastSyncAt: Date.now(),
              lastSyncOk: false,
              lastSyncTrigger: trigger,
              lastSyncMessage: retryErr.message || "导入失败",
            });
            throw retryErr;
          }
        }
      }

      // Step 2: Silent background tab wake if fetch refresh didn't mint fresh __Secure-1PSIDTS
      const canTabWake =
        allowWakeTab &&
        settings.autoWakeTab &&
        (trigger === "manual" ||
          Date.now() - (syncStateBefore.lastTabWakeAt || 0) >= 20 * 60 * 1000);

      if (!recovered && canTabWake) {
        await saveSyncState({ lastTabWakeAt: Date.now() });
        const wake = await refreshGoogleViaBackgroundTab();
        if (wake.loggedOut) {
          loggedOut = true;
        } else if (wake.attempted) {
          cookieSnapshot = await collectGoogleCookies();
          try {
            response = await postSnapshot(token, cookieSnapshot);
            recovered = true;
          } catch (wakeErr) {
            err = wakeErr;
          }
        }
      }

      if (!recovered) {
        const msg = loggedOut
          ? "Edge 中的 Google 登录态已退出，请先重新登录一次 aistudio.google.com（登录后将自动同步）"
          : err.message || "未探测到有效已登录 Google 账号";
        await saveSyncState({
          lastSyncAt: Date.now(),
          lastSyncOk: false,
          lastSyncTrigger: trigger,
          lastSyncMessage: msg,
          needsManualLogin: loggedOut,
        });
        const finalErr = new Error(msg);
        finalErr.loggedOut = loggedOut;
        throw finalErr;
      }
    } else {
      await saveSyncState({
        lastSyncAt: Date.now(),
        lastSyncOk: false,
        lastSyncTrigger: trigger,
        lastSyncMessage: err.message || "导入失败",
      });
      throw err;
    }
  }

  const importedAccounts =
    mode === "single"
      ? [
          {
            id: response.account_id,
            name: response.name,
            email: null,
            auth_user: response.auth_user || "0",
            tier: response.tier || "Free",
          },
        ]
      : Array.isArray(response.accounts)
      ? response.accounts
      : [];

  const importedCount =
    mode === "single"
      ? 1
      : Number(response.imported_count ?? importedAccounts.length);

  const summaryMsg =
    mode === "single"
      ? `已导入账号 ${response.name} (${response.cookie_count} 个 Cookie)`
      : `成功探测并导入 ${importedCount} 个账号`;

  const syncState = await saveSyncState({
    lastSyncAt: Date.now(),
    lastSyncOk: true,
    lastSyncTrigger: trigger,
    lastSyncMessage: summaryMsg,
    lastImportedCount: importedCount,
    lastImportedAccounts: importedAccounts.map((a) => ({
      id: a.id,
      name: a.name,
      email: a.email || "",
      auth_user: a.auth_user || "0",
      tier: a.tier || "Free",
    })),
    lastSyncedCoreFingerprint: cookieSnapshot.coreFingerprint,
    lastSyncedFullFingerprint: cookieSnapshot.fullFingerprint,
    needsManualLogin: false,
  });

  return {
    ok: true,
    importedCount,
    accounts: importedAccounts,
    cookieCount: cookieSnapshot.count,
    message: summaryMsg,
    syncState,
  };
}
