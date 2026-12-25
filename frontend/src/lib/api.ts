import axios from "axios";
export const api = axios.create({baseURL:import.meta.env.VITE_API_URL || "http://localhost:8000/api"});
// held in memory only: cleared on page refresh
export const llm={provider:"groq",key:""};
api.interceptors.request.use(c=>{if(llm.key&&c.url==="/query"){c.headers["X-LLM-Provider"]=llm.provider;c.headers["X-LLM-Key"]=llm.key;}return c;});
export async function uploadFiles(files:File[]) {
  const body=new FormData(); files.forEach(f=>body.append("files",f));
  return (await api.post("/connections/upload",body)).data;
}
export async function connectDatabase(name:string,database_url:string) {
  return (await api.post("/connections",{name,database_url})).data;
}
export async function askQuestion(payload:any) {
  return (await api.post("/query",payload)).data;
}
