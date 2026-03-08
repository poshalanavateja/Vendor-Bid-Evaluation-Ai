import { Sidebar } from './Sidebar';
import { Header } from './Header';

export function AppLayout({ children, title = 'Dashboard', subtitle }) {
    return (
        <div className="min-h-screen bg-slate-50">
            <Sidebar />
            <div className="ml-64 transition-all duration-300">
                <Header title={title} subtitle={subtitle} />
                <main className="p-6">
                    <div className="max-w-7xl mx-auto">{children}</div>
                </main>
            </div>
        </div>
    );
}
