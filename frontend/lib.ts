export const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export type Job = {id:number;title:string;company:string;location:string;category?:string;employment_type:string;work_mode:string;experience_level?:string;education?:string;description:string;skills:string;application_url:string;source_name:string;source_url?:string;verification_status:string;published_at:string;deadline?:string};
export async function getJobs(params='') { const r=await fetch(`${API}/api/jobs${params}`,{cache:'no-store'}); if(!r.ok) throw new Error('Unable to load jobs'); return r.json() as Promise<Job[]>; }
export function token(){if(typeof window==='undefined')return '';return localStorage.getItem('ejh_token')||''}
