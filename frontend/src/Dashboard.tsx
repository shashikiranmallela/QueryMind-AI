import {useEffect,useState} from "react";
import {Bar,BarChart,CartesianGrid,Line,LineChart,ResponsiveContainer,Tooltip,XAxis,YAxis} from "recharts";
import {api} from "./lib/api";

export default function Dashboard({conn}:{conn:any}){
 const [f,setF]=useState({table:"",category:"",start:"",end:""}),[d,setD]=useState<any>(null),[err,setErr]=useState("");
 useEffect(()=>{let live=true;setErr("");if(conn)api.get(`/connections/${conn.connection_id}/dashboard`,{params:f}).then(r=>live&&setD(r.data)).catch(e=>live&&setErr(e.response?.data?.detail||e.message));return()=>{live=false}},[conn,f]);
 if(!conn)return <p>Connect a file to see its dashboard.</p>;
 if(err)return <div className="error">{err}</div>;
 if(!d)return <p>Building dashboard…</p>;
 const set=(k:string,v:string)=>setF({...f,[k]:v});
 return <div className="dash">
  <div className="filters">
   <label>Table<select value={d.table} onChange={e=>setF({table:e.target.value,category:"",start:"",end:""})}>{conn.tables.map((t:string)=><option key={t}>{t}</option>)}</select></label>
   {d.category&&<label>{d.category}<select value={f.category} onChange={e=>set("category",e.target.value)}><option value="">All</option>{d.options.map((o:string)=><option key={o}>{o}</option>)}</select></label>}
   {d.date&&<><label>From<input type="date" value={f.start} onChange={e=>set("start",e.target.value)}/></label><label>To<input type="date" value={f.end} onChange={e=>set("end",e.target.value)}/></label></>}
  </div>
  <p className="note">Only the filters above are applied. No status or other rows are excluded.</p>
  <div className="kpis">{d.kpis.map((k:any)=><div className="card" key={k.label}><small>{k.label}</small><strong>{k.value==null?"No data":Number(k.value).toLocaleString(undefined,{maximumFractionDigits:2})}</strong><details><summary>SQL</summary><code>{k.sql}</code></details></div>)}</div>
  <div className="charts">{d.charts.map((c:any)=>{const C:any=c.type==="line"?LineChart:BarChart;return <div className="card" key={c.title}><b>{c.title}</b>{c.data.length?<ResponsiveContainer width="100%" height={240}><C data={c.data}><CartesianGrid vertical={false} stroke="#28344b"/><XAxis dataKey="x" stroke="#8391aa"/><YAxis stroke="#8391aa"/><Tooltip contentStyle={{background:"#131c30",border:0}}/>{c.type==="line"?<Line dataKey="y" stroke="#c78bfa" strokeWidth={2}/>:<Bar dataKey="y" fill="#c78bfa" radius={[4,4,0,0]}/>}</C></ResponsiveContainer>:<p>No rows match these filters, or the dates are not in a readable format.</p>}<details><summary>SQL</summary><code>{c.sql}</code></details></div>})}</div>
 </div>;
}
