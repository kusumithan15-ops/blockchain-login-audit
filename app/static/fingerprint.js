(function () {
  const b64uToBuf = s => {
    s = s.replace(/-/g, "+").replace(/_/g, "/");
    const bin = atob(s + "=".repeat((4 - (s.length % 4)) % 4));
    return Uint8Array.from(bin, c => c.charCodeAt(0)).buffer;
  };
  const bufToB64u = b =>
    btoa(String.fromCharCode(...new Uint8Array(b)))
      .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

  const msg = t => { const m = document.getElementById("fp-msg"); if (m) m.textContent = t; };

  async function post(url, data) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data || {}),
    });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "Request failed");
    return j;
  }

  async function enroll() {
    try {
      msg("Touch your fingerprint sensor...");
      const o = await post("/passkey/register/options");
      o.challenge = b64uToBuf(o.challenge);
      o.user.id = b64uToBuf(o.user.id);
      (o.excludeCredentials || []).forEach(c => (c.id = b64uToBuf(c.id)));
      const c = await navigator.credentials.create({ publicKey: o });
      await post("/passkey/register/verify", {
        id: c.id, rawId: bufToB64u(c.rawId), type: c.type,
        response: {
          clientDataJSON: bufToB64u(c.response.clientDataJSON),
          attestationObject: bufToB64u(c.response.attestationObject),
          transports: c.response.getTransports ? c.response.getTransports() : [],
        },
        clientExtensionResults: {},
      });
      msg("Fingerprint enrolled. You can now log in with it.");
    } catch (e) { msg(e.message); }
  }

  async function login() {
    try {
      const u = document.querySelector("input[name=username]").value.trim();
      if (!u) return msg("Enter your user ID first.");
      msg("Touch your fingerprint sensor...");
      const o = await post("/passkey/login/options", { username: u });
      o.challenge = b64uToBuf(o.challenge);
      (o.allowCredentials || []).forEach(c => (c.id = b64uToBuf(c.id)));
      const c = await navigator.credentials.get({ publicKey: o });
      await post("/passkey/login/verify", {
        id: c.id, rawId: bufToB64u(c.rawId), type: c.type,
        response: {
          clientDataJSON: bufToB64u(c.response.clientDataJSON),
          authenticatorData: bufToB64u(c.response.authenticatorData),
          signature: bufToB64u(c.response.signature),
          userHandle: c.response.userHandle ? bufToB64u(c.response.userHandle) : null,
        },
        clientExtensionResults: {},
      });
      window.location = "/";
    } catch (e) { msg(e.message); }
  }

  const a = document.getElementById("fp-login");
  const b = document.getElementById("fp-enroll");
  if (a) a.addEventListener("click", login);
  if (b) b.addEventListener("click", enroll);
})();
