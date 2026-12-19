import React, { useEffect, useState } from "react";
import { api } from "./api.js";

const TOKEN_KEY = "rsp_token";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [meta, setMeta] = useState({ sports: [], districts: [], skill_levels: [] });
  const [tab, setTab] = useState("profile");

  useEffect(() => { api("/meta").then(setMeta); }, []);
  useEffect(() => {
    if (!token) return setUser(null);
    api("/me", { token }).then(setUser).catch(() => logout());
  }, [token]);

  function onAuth(t, u) {
    localStorage.setItem(TOKEN_KEY, t);
    setToken(t);
    setUser(u);
  }
  function logout() {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
  }

  if (!token || !user) return <AuthForm onAuth={onAuth} />;

  const tabs = [["profile", "My profile"], ["search", "Search"], ["nearby", "Nearby"], ["requests", "Requests"]];
  return (
    <div className="app">
      <header>
        <h1>Talent Scouting Platform for Rural Sports</h1>
        <div className="userbar">
          {user.name} ({user.role}) {user.verified ? "· verified" : "· pending verification"}
          <button onClick={logout}>Log out</button>
        </div>
      </header>
      <nav>
        {tabs.map(([key, label]) => (
          <button key={key} className={tab === key ? "active" : ""} onClick={() => setTab(key)}>{label}</button>
        ))}
      </nav>
      <main>
        {tab === "profile" && <ProfileForm token={token} user={user} meta={meta} onUpdate={setUser} />}
        {tab === "search" && <Search token={token} meta={meta} />}
        {tab === "nearby" && <Nearby token={token} />}
        {tab === "requests" && <Requests token={token} />}
      </main>
    </div>
  );
}

function AuthForm({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "player" });
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const path = mode === "login" ? "/auth/login" : "/auth/register";
      const body = mode === "login" ? { email: form.email, password: form.password } : form;
      const data = await api(path, { method: "POST", body });
      onAuth(data.token, data.user);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="auth">
      <h1>Talent Scouting Platform for Rural Sports</h1>
      <form onSubmit={submit} className="card">
        <h2>{mode === "login" ? "Log in" : "Create an account"}</h2>
        {mode === "register" && (
          <>
            <label>Full name<input value={form.name} onChange={set("name")} required /></label>
            <label>I am a
              <select value={form.role} onChange={set("role")}>
                <option value="player">Player</option>
                <option value="coach">Coach</option>
                <option value="scout">Scout</option>
              </select>
            </label>
          </>
        )}
        <label>Email<input type="email" value={form.email} onChange={set("email")} required /></label>
        <label>Password (min 8 characters)<input type="password" value={form.password} onChange={set("password")} required /></label>
        {error && <p className="error">{error}</p>}
        <button type="submit">{mode === "login" ? "Log in" : "Register"}</button>
        <p className="switch">
          <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
            {mode === "login" ? "New here? Register" : "Already registered? Log in"}
          </button>
        </p>
      </form>
    </div>
  );
}

function ProfileForm({ token, user, meta, onUpdate }) {
  const p = user.profile || {};
  const [form, setForm] = useState({
    sport: p.sport || "", position: p.position || "", age: p.age || "", district: p.district || "",
    skill_level: p.skill_level || "", achievements: p.achievements || "",
    organisation: p.organisation || "", video_url: p.video_url || "",
  });
  const [msg, setMsg] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function save(e) {
    e.preventDefault();
    setMsg("");
    try {
      const updated = await api("/profile", { method: "PUT", token, body: form });
      onUpdate(updated);
      setMsg("Saved. Your profile will appear in search after an admin verifies it.");
    } catch (err) {
      setMsg(err.message);
    }
  }

  return (
    <form className="card" onSubmit={save}>
      <h2>My profile</h2>
      <label>Sport
        <select value={form.sport} onChange={set("sport")}>
          <option value="">Select a sport</option>
          {meta.sports.map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      <label>District
        <select value={form.district} onChange={set("district")}>
          <option value="">Select a district</option>
          {meta.districts.map((d) => <option key={d}>{d}</option>)}
        </select>
      </label>
      <label>Age<input type="number" min="5" max="90" value={form.age} onChange={set("age")} /></label>
      <label>Position<input value={form.position} onChange={set("position")} /></label>
      <label>Skill level
        <select value={form.skill_level} onChange={set("skill_level")}>
          <option value="">Select a level</option>
          {meta.skill_levels.map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      <label>Achievements<textarea value={form.achievements} onChange={set("achievements")} /></label>
      <label>Video link<input type="url" value={form.video_url} onChange={set("video_url")} /></label>
      <button type="submit">Save profile</button>
      {msg && <p className="notice">{msg}</p>}
    </form>
  );
}

function ResultList({ items, onContact }) {
  if (!items.length) return <p>No results yet.</p>;
  return (
    <ul className="results">
      {items.map((r) => (
        <li key={r.user.id} className="card">
          <strong>{r.user.name}</strong> <span className="muted">({r.user.role})</span>
          {r.distance_km !== undefined && <span> · {r.distance_km} km away</span>}
          {r.score !== undefined && <span> · match {Math.round(r.score * 100)}%</span>}
          {r.user.profile && (
            <p>
              {r.user.profile.sport} · {r.user.profile.district}
              {r.user.profile.position ? ` · ${r.user.profile.position}` : ""}
              {r.user.profile.skill_level ? ` · ${r.user.profile.skill_level}` : ""}
              {r.user.profile.age ? ` · age ${r.user.profile.age}` : ""}
            </p>
          )}
          {onContact && <button onClick={() => onContact(r.user.id)}>Send contact request</button>}
        </li>
      ))}
    </ul>
  );
}

function Search({ token, meta }) {
  const [f, setF] = useState({ sport: "", district: "", position: "", skill_level: "", age_min: "", age_max: "" });
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function run(e) {
    e?.preventDefault();
    const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== ""));
    try { setData(await api(`/search?${qs}`, { token })); setMsg(""); }
    catch (err) { setMsg(err.message); }
  }
  async function contact(id) {
    try { await api("/requests", { method: "POST", token, body: { to_user_id: id } }); setMsg("Request sent."); }
    catch (err) { setMsg(err.message); }
  }
  useEffect(() => { run(); }, []);

  return (
    <div>
      <form className="filters" onSubmit={run}>
        <select value={f.sport} onChange={set("sport")}><option value="">Any sport</option>{meta.sports.map((s) => <option key={s}>{s}</option>)}</select>
        <select value={f.district} onChange={set("district")}><option value="">Any district</option>{meta.districts.map((d) => <option key={d}>{d}</option>)}</select>
        <input placeholder="Position" value={f.position} onChange={set("position")} />
        <select value={f.skill_level} onChange={set("skill_level")}><option value="">Any level</option>{meta.skill_levels.map((s) => <option key={s}>{s}</option>)}</select>
        <input type="number" placeholder="Min age" value={f.age_min} onChange={set("age_min")} />
        <input type="number" placeholder="Max age" value={f.age_max} onChange={set("age_max")} />
        <button type="submit">Search</button>
      </form>
      {msg && <p className="notice">{msg}</p>}
      {data && <p className="muted">{data.total} verified profiles, ranked by match.</p>}
      {data && <ResultList items={data.results} onContact={contact} />}
    </div>
  );
}

function Nearby({ token }) {
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");
  const [radius, setRadius] = useState(50);

  async function load() {
    try { setData(await api(`/nearby?radius=${radius}&k=10`, { token })); setMsg(""); }
    catch (err) { setMsg(err.message); setData(null); }
  }
  async function contact(id) {
    try { await api("/requests", { method: "POST", token, body: { to_user_id: id } }); setMsg("Request sent."); }
    catch (err) { setMsg(err.message); }
  }
  useEffect(() => { load(); }, []);

  return (
    <div>
      <p className="muted">Closest verified matches in your sport. This is separate from regular search, so you can still contact anyone.</p>
      <label>Radius (km)
        <input type="number" min="1" max="500" value={radius} onChange={(e) => setRadius(e.target.value)} />
      </label>
      <button onClick={load}>Find nearby</button>
      {msg && <p className="notice">{msg}</p>}
      {data && <ResultList items={data.results} onContact={contact} />}
    </div>
  );
}

function Requests({ token }) {
  const [items, setItems] = useState([]);
  const [msg, setMsg] = useState("");

  async function load() {
    try { setItems((await api("/requests", { token })).results); }
    catch (err) { setMsg(err.message); }
  }
  async function respond(id, action) {
    try { await api(`/requests/${id}/respond`, { method: "POST", token, body: { action } }); load(); }
    catch (err) { setMsg(err.message); }
  }
  useEffect(() => { load(); }, []);

  return (
    <div>
      {msg && <p className="notice">{msg}</p>}
      {!items.length && <p>No requests yet.</p>}
      <ul className="results">
        {items.map((r) => (
          <li key={r.id} className="card">
            <strong>{r.other.name}</strong> <span className="muted">({r.other.role})</span> · {r.direction} · <em>{r.status}</em>
            {r.status === "accepted" && <p>Contact: {r.other.email}</p>}
            {r.status === "pending" && r.direction === "received" && (
              <p>
                <button onClick={() => respond(r.id, "accept")}>Accept</button>{" "}
                <button onClick={() => respond(r.id, "decline")}>Decline</button>
              </p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
