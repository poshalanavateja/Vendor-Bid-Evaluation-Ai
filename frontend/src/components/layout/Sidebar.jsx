import { NavLink, useParams, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, FileText, Users, ClipboardCheck, BarChart3, Shield, Settings, LogOut, Crown } from 'lucide-react';
import { cn } from '../../lib/utils';

export function Sidebar() {
    const { rfpId } = useParams();
    const location = useLocation();
    const navigate = useNavigate();

    // Priority: URL params > path regex > localStorage (for cross-page persistence)
    const storedRfpId = localStorage.getItem('activeRfpId');
    const currentRfpId = rfpId || (location.pathname.match(/\/rfp\/([^\/]+)/)?.[1]) || storedRfpId;

    const handleSignOut = () => {
        localStorage.removeItem('activeRfpId');
        navigate('/login');
    };

    const navItems = [
        { path: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
        { path: '/rfp', icon: FileText, label: 'RFP Processing' },
        {
            path: currentRfpId ? `/rfp/${currentRfpId}/vendors` : '/vendors',
            icon: Users,
            label: 'Vendor Bids',
        },
        {
            path: currentRfpId ? `/rfp/${currentRfpId}/matrix` : '/evaluation',
            icon: ClipboardCheck,
            label: 'Evaluation Matrix',
        },
        {
            path: currentRfpId ? `/rfp/${currentRfpId}/scores` : '/scoring',
            icon: BarChart3,
            label: 'Scoring',
        },
        {
            path: currentRfpId ? `/rfp/${currentRfpId}/audit` : '/audit',
            icon: Shield,
            label: 'Audit Trail',
        },
    ];

    return (
        <aside className="fixed left-0 top-0 h-screen w-64 bg-white border-r border-slate-200 flex flex-col z-50">
            {/* Logo */}
            <div className="h-16 flex items-center px-5 border-b border-slate-200">
                <div className="flex items-center gap-3">
                    <div className="w-8 h-8 bg-emerald-500 rounded-lg flex items-center justify-center">
                        <ClipboardCheck className="w-4 h-4 text-white" />
                    </div>
                    <span className="text-lg font-bold text-slate-900">VENDOR BID</span>
                </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 py-4 px-3">
                <div className="space-y-1">
                    {navItems.map((item) => (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            className={({ isActive }) =>
                                cn(
                                    "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all",
                                    isActive
                                        ? "bg-violet-600 text-white shadow-md shadow-violet-200"
                                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                                )
                            }
                        >
                            <item.icon className="w-5 h-5" />
                            <span>{item.label}</span>
                        </NavLink>
                    ))}
                </div>
            </nav>

            {/* Upgrade Button */}
            <div className="p-3">
                <button className="w-full flex items-center gap-2 px-4 py-2.5 bg-violet-50 text-violet-600 rounded-lg text-sm font-medium hover:bg-violet-100 transition-colors">
                    <Crown className="w-4 h-4" />
                    <span>Upgrade</span>
                </button>
            </div>

            {/* Logout */}
            <div className="p-3 border-t border-slate-200">
                <button onClick={handleSignOut} className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100 transition-colors">
                    <LogOut className="w-5 h-5" />
                    <span>Sign Out</span>
                </button>
            </div>
        </aside>
    );
}
