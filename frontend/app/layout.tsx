import './globals.css';
import Link from 'next/link';
export const metadata = { title: 'Ethiopia Job Hub | Find Jobs Across Ethiopia', description: 'Discover job opportunities across Ethiopia. Search vacancies, save jobs and connect with employers.' };
export default function RootLayout({children}:{children:React.ReactNode}) {
 return <html lang="en"><body><header className="top"><div className="wrap nav"><Link className="brand" href="/">ETHIOPIA <span>JOB HUB</span></Link><nav className="navlinks"><Link href="/jobs">Find Jobs</Link><Link className="hide" href="/dashboard">Dashboard</Link><Link href="/login">Sign in</Link><Link className="btn" href="/register">Create account</Link></nav></div></header>{children}<footer className="footer"><div className="wrap"><b>ETHIOPIA JOB HUB</b><p>Discover opportunities. Build your future.</p><small>Job information is provided by employers and identified third-party sources. Always verify vacancies with the original organization.</small></div></footer></body></html>
}
