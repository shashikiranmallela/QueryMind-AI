import {useState} from "react";
import {Database,FileUp,X} from "lucide-react";
import {connectDatabase,uploadFiles} from "../lib/api";
export default function ConnectModal({onClose,onConnected}:{onClose:()=>void;onConnected:(v:any)=>void}) {
 const [mode,setMode]=useState<"files"|"db">("files"),[files,setFiles]=useState<File[]>([]),[name,setName]=useState("Analytics database"),[url,setUrl]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
 async function submit(){setBusy(true);setError("");try{const result=mode==="files"?await uploadFiles(files):await connectDatabase(name,url);onConnected(result);onClose();}catch(e:any){setError(e?.response?.data?.detail||e.message||"Connection failed");}finally{setBusy(false);}}
 return <div className="overlay"><div className="modal"><div className="modal-head"><div><small>DATA SOURCE</small><h2>Connect your data</h2></div><button className="icon" onClick={onClose}><X/></button></div>
 <div className="tabs"><button className={mode==="files"?"active":""} onClick={()=>setMode("files")}><FileUp size={15}/> Upload files</button><button className={mode==="db"?"active":""} onClick={()=>setMode("db")}><Database size={15}/> Database URL</button></div>
 {mode==="files"?<label className="drop"><FileUp size={28}/><b>CSV, Excel, JSON or Parquet</b><span>Choose one or more files</span><input type="file" multiple accept=".csv,.xlsx,.xls,.json,.parquet" onChange={e=>setFiles(Array.from(e.target.files||[]))}/>{files.length>0&&<small>{files.map(f=>f.name).join(", ")}</small>}</label>:<div className="fields"><label>Name<input value={name} onChange={e=>setName(e.target.value)}/></label><label>SQLAlchemy URL<input type="password" placeholder="postgresql+psycopg://readonly:***@host/db" value={url} onChange={e=>setUrl(e.target.value)}/></label><p>Use a dedicated read-only database account. Do not use administrator credentials.</p></div>}
 {error&&<div className="error">{error}</div>}<div className="actions"><button className="secondary" onClick={onClose}>Cancel</button><button className="primary" disabled={busy||(mode==="files"&&!files.length)||(mode==="db"&&!url)} onClick={submit}>{busy?"Connecting...":"Connect"}</button></div>
 </div></div>;
}
