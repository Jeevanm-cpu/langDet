import {PieChart, Pie, Cell, BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend} from 'recharts'
const C = ['#38bdf8', '#8b5cf6', '#22d3ee', '#6366f1', '#f472b6', '#34d399', '#fbbf24', '#fb7185']
const tip = {contentStyle: {background: '#12163a', border: '1px solid #3b3f8f', borderRadius: 10, color: '#fff'}}
const toArr = o => Object.entries(o || {}).map(([name, value]) => ({name, value}))
const Box = ({title, children, empty}) => (
  <div className="glass p-4"><h3 className="text-sm font-semibold text-indigo-200 mb-2">{title}</h3>
    <div className="h-56">{empty ? <p className="text-sm text-slate-400 pt-16 text-center">No data yet – run some detections.</p> : <ResponsiveContainer>{children}</ResponsiveContainer>}</div></div>)
const Pie_ = ({data}) => <PieChart><Pie data={data} dataKey="value" nameKey="name" innerRadius={40} outerRadius={80} isAnimationActive={false}>{data.map((_, i) => <Cell key={i} fill={C[i % C.length]}/>)}</Pie><Tooltip {...tip}/><Legend/></PieChart>

export default function Charts({stats, model}) {
  const lang = toArr(stats.language_counts), scr = toArr(stats.script_counts)
  const mm = Object.entries(model?.metrics || {}).map(([n, m]) => ({name: n.split(' ').slice(0, 2).join(' '), Accuracy: +(m.accuracy * 100).toFixed(2), F1: +(m.f1 * 100).toFixed(2), Precision: +(m.precision * 100).toFixed(2), Recall: +(m.recall * 100).toFixed(2)}))
  return (
    <div className="grid md:grid-cols-2 gap-4">
      <Box title="Language distribution" empty={!lang.length}><Pie_ data={lang}/></Box>
      <Box title="Script distribution" empty={!scr.length}><Pie_ data={scr}/></Box>
      <Box title="Detection activity (per day)" empty={!stats.activity.length}><BarChart data={stats.activity}><CartesianGrid stroke="#2a2f6b" strokeDasharray="3 3"/><XAxis dataKey="date" stroke="#94a3b8" fontSize={11}/><YAxis stroke="#94a3b8" allowDecimals={false}/><Tooltip {...tip}/><Bar dataKey="count" fill="#8b5cf6" radius={[6, 6, 0, 0]} isAnimationActive={false}/></BarChart></Box>
      <Box title="Language frequency" empty={!lang.length}><BarChart data={lang}><XAxis dataKey="name" stroke="#94a3b8" fontSize={11}/><YAxis stroke="#94a3b8" allowDecimals={false}/><Tooltip {...tip}/><Bar dataKey="value" fill="#38bdf8" radius={[6, 6, 0, 0]} isAnimationActive={false}/></BarChart></Box>
      <Box title="Confidence over recent detections" empty={!stats.timeline.length}><LineChart data={stats.timeline}><CartesianGrid stroke="#2a2f6b" strokeDasharray="3 3"/><XAxis dataKey="i" stroke="#94a3b8"/><YAxis domain={[0, 1]} stroke="#94a3b8"/><Tooltip {...tip}/><Line dataKey="confidence" stroke="#22d3ee" strokeWidth={2} dot={false} isAnimationActive={false}/></LineChart></Box>
      <Box title="Model comparison (test set, %)" empty={!mm.length}><BarChart data={mm}><CartesianGrid stroke="#2a2f6b" strokeDasharray="3 3"/><XAxis dataKey="name" stroke="#94a3b8" fontSize={11}/><YAxis domain={[0, 100]} stroke="#94a3b8"/><Tooltip {...tip}/><Legend/><Bar dataKey="Accuracy" fill="#38bdf8" isAnimationActive={false}/><Bar dataKey="Precision" fill="#8b5cf6" isAnimationActive={false}/><Bar dataKey="Recall" fill="#22d3ee" isAnimationActive={false}/><Bar dataKey="F1" fill="#f472b6" isAnimationActive={false}/></BarChart></Box>
    </div>)
}
