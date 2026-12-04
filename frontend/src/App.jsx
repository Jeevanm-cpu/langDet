import { useEffect, useState } from "react";
import { Languages, LayoutDashboard, History, Cpu, Upload, Trash2, Download } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const api = async (path, opts) => {
  const r = await fetch((import.meta.env.VITE_API_URL || "") + "/api" + path, opts && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(opts) });
  const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.detail?.[0]?.msg || d.detail || "Request failed"); return d;
};
const COLORS = ["#38bdf8", "#8b5cf6", "#22d3ee", "#f472b6", "#fbbf24", "#34d399"];
const SAMPLES = { English: "The weather is lovely today, let us go for a walk.", ಕನ್ನಡ: "ಇಂದು ಹವಾಮಾನ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ.", हिन्दी: "आज मौसम बहुत अच्छा है, चलो घूमने चलते हैं।", தமிழ்: "இன்று வானிலை மிகவும் நன்றாக உள்ளது.", Français: "Il fait très beau aujourd'hui, allons nous promener.", Mixed: "I love this song. मुझे यह गाना बहुत पसंद है. Das ist schön." };
const Stat = ({ label, value }) => <div className="glass stat"><span className="muted">{label}</span><b>{value ?? "–"}</b></div>;

function Detector({ onDone }) {
  const [text, setText] = useState(""), [seg, setSeg] = useState(false), [res, setRes] = useState(null), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  const go = async () => {
    setErr(""); setRes(null);
    if (!text.trim()) return setErr("Please enter some text first.");
    setBusy(true);
    try { setRes(await api("/detect", { text, mode: seg ? "segments" : "full" })); onDone(); } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  const file = (e) => { const f = e.target.files[0]; if (f) f.text().then(setText); };
  const save = (kind) => {
    const body = kind === "json" ? JSON.stringify(res, null, 2) : `Language: ${res.predictions?.[0]?.language}\nStatus: ${res.status}\nScript: ${res.script}\nTime: ${res.time_ms} ms\n`;
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([body])); a.download = `result.${kind}`; a.click();
  };
  const top = res?.predictions?.[0];
  return <>
    <div className="glass">
      <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Type, paste or upload text…" />
      <div className="row">
        {Object.entries(SAMPLES).map(([k, v]) => <button key={k} className="btn ghost" onClick={() => setText(v)}>{k}</button>)}
      </div>
      <div className="row" style={{ marginTop: 14 }}>
        <button className="btn" onClick={go} disabled={busy}>{busy ? "Detecting…" : "Detect language"}</button>
        <label className="btn ghost"><Upload size={14} /> TXT<input type="file" accept=".txt" hidden onChange={file} /></label>
        <button className="btn ghost" onClick={() => { setText(""); setRes(null); setErr(""); }}><Trash2 size={14} /> Clear</button>
        <label className="muted"><input type="checkbox" checked={seg} onChange={(e) => setSeg(e.target.checked)} /> Mixed-language (per sentence)</label>
      </div>
      {err && <div className="warn">{err}</div>}
    </div>
    {res && <div className="glass">
      {res.status === "insufficient" ? <div className="warn">{res.message}</div> : <>
        <div className="muted">{res.status === "uncertain" ? "Best guess" : "Detected"}</div>
        <div className="big">{top.language} <span className="muted">{top.native} · {top.code} · {res.script}</span></div>
        <div className="bar"><i style={{ width: top.probability * 100 + "%" }} /></div>
        <div className="muted">{(top.probability * 100).toFixed(1)}% model score · {res.time_ms} ms · {res.model} · {res.stats.words} words, {res.stats.sentences} sentences</div>
        {res.message && <div className="warn">{res.message}</div>}
        <div style={{ height: 160, marginTop: 14 }}><ResponsiveContainer><BarChart data={res.predictions.map((p) => ({ name: p.language, score: +(p.probability * 100).toFixed(1) }))} layout="vertical">
          <XAxis type="number" domain={[0, 100]} hide /><YAxis type="category" dataKey="name" stroke="#aab0d6" width={90} /><Tooltip /><Bar dataKey="score" fill="#8b5cf6" radius={6} /></BarChart></ResponsiveContainer></div>
        {res.segments?.length > 0 && <><div className="muted" style={{ marginTop: 10 }}>Per sentence</div>{res.segments.map((s, i) => <div className="item" key={i}><span>{s.text}</span><b>{s.predictions?.[0]?.language ?? "?"}</b></div>)}</>}
        <div className="row" style={{ marginTop: 12 }}><button className="btn ghost" onClick={() => save("json")}><Download size={14} /> JSON</button><button className="btn ghost" onClick={() => save("txt")}><Download size={14} /> TXT</button></div>
      </>}
    </div>}
  </>;
}

function Dashboard({ tick }) {
  const [s, setS] = useState(null), [l, setL] = useState([]);
  useEffect(() => { api("/statistics").then(setS).catch(() => {}); api("/languages").then(setL).catch(() => {}); }, [tick]);
  if (!s) return <div className="glass muted">Loading… (is the backend running?)</div>;
  return <>
    <div className="stats"><Stat label="Languages" value={s.supported_languages} /><Stat label="Detections" value={s.total_detections} /><Stat label="Most detected" value={s.most_detected} />
      <Stat label="Avg time" value={s.avg_time_ms && s.avg_time_ms + " ms"} /><Stat label="Test accuracy" value={s.accuracy && (s.accuracy * 100).toFixed(1) + "%"} /></div>
    <div className="glass" style={{ height: 260 }}><div className="muted">Detections by language</div>
      {s.by_language.length ? <ResponsiveContainer><PieChart><Pie data={s.by_language} dataKey="value" nameKey="name" outerRadius={80} label>{s.by_language.map((_, i) => <Cell key={i} fill={COLORS[i % 6]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer> : <p className="muted">No detections yet.</p>}</div>
    <div className="glass"><div className="muted">Supported languages ({l.length})</div><div className="row" style={{ marginTop: 8 }}>{l.map((x) => <span key={x.language} className="btn ghost">{x.native} · {x.code}</span>)}</div></div>
  </>;
}

function HistoryPage({ tick }) {
  const [h, setH] = useState([]); useEffect(() => { api("/history").then(setH).catch(() => {}); }, [tick]);
  return <div className="glass">{h.length ? h.map((x, i) => <div className="item" key={i}><span>{x.preview}<div className="muted">{x.time} · {x.time_ms} ms</div></span><b>{x.language ?? x.status}</b></div>) : <p className="muted">No history yet.</p>}</div>;
}

function Model() {
  const [m, setM] = useState(null); useEffect(() => { api("/model-info").then(setM).catch(() => setM(false)); }, []);
  if (m === false) return <div className="glass warn">Model not available. Train it first (see README).</div>;
  if (!m) return <div className="glass muted">Loading…</div>;
  const data = Object.entries(m.report).map(([k, v]) => ({ name: k.split(" ")[0] + (k.includes("SVM") ? " SVM" : " NB"), Accuracy: +(v.accuracy * 100).toFixed(1), F1: +(v.f1 * 100).toFixed(1) }));
  return <div className="glass"><div className="muted">Selected: {m.selected} · train {m.train_size} / test {m.test_size}</div>
    <div style={{ height: 220 }}><ResponsiveContainer><BarChart data={data}><XAxis dataKey="name" stroke="#aab0d6" /><YAxis domain={[0, 100]} stroke="#aab0d6" /><Tooltip /><Bar dataKey="Accuracy" fill="#38bdf8" /><Bar dataKey="F1" fill="#8b5cf6" /></BarChart></ResponsiveContainer></div>
    <p className="muted">{m.note}</p></div>;
}

const PAGES = [["detect", "Detector", Languages], ["dash", "Dashboard", LayoutDashboard], ["hist", "History", History], ["model", "Model", Cpu]];
export default function App() {
  const [p, setP] = useState("detect"), [tick, setTick] = useState(0);
  return <div className="app"><aside className="side"><div className="logo">LinguaSense AI</div>
    {PAGES.map(([k, n, I]) => <button key={k} className={"nav" + (p === k ? " on" : "")} onClick={() => setP(k)}><I size={16} />{n}</button>)}</aside>
    <main className="main">{p === "detect" && <Detector onDone={() => setTick((t) => t + 1)} />}{p === "dash" && <Dashboard tick={tick} />}{p === "hist" && <HistoryPage tick={tick} />}{p === "model" && <Model />}</main></div>;
}
