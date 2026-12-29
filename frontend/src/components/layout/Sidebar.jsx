import { NavLink, useParams, useLocation } from 'react-router-dom';
import { FileText, BarChart3, ChevronRight, FolderKanban, FileCheck2 } from 'lucide-react';
import { cn } from '../../lib/utils';

export function Sidebar() {
    const { rfpId } = useParams();
    const location = useLocation();

    // Priority: URL params > path regex > localStorage (for cross-page persistence)
    const storedRfpId = localStorage.getItem('activeRfpId');
    const currentRfpId = rfpId || (location.pathname.match(/\/rfp\/([^\/]+)/)?.[1]) || storedRfpId;

    const navItems = [
        { path: '/rfp', icon: FileText, label: 'Upload documents', caption: 'Start here' },
        {
            path: currentRfpId ? `/rfp/${currentRfpId}/scores` : '/scoring',
            icon: BarChart3,
            label: 'Results', caption: 'Compare & decide',
        },
    ];

    return (
        <aside className="sidebar">
            <div className="brand-lockup">
                <div className="brand-mark"><FolderKanban size={17} /></div>
                <div><div className="brand-name">BidPilot<span>AI</span></div><div className="brand-subtitle">Procurement intelligence</div></div>
            </div>
            <div className="workspace-pill"><span className="status-dot" /> Live workspace <ChevronRight size={14} /></div>
            <nav className="sidebar-nav">
                <p className="nav-section-label">Your workflow</p>
                <div className="space-y-1">
                    {navItems.map((item) => (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            className={({ isActive }) =>
                                cn(
                                    "nav-item",
                                    isActive
                                        ? "active"
                                        : ""
                                )
                            }
                        >
                            <span className="nav-icon"><item.icon size={18} /></span>
                            <span className="nav-copy"><strong>{item.label}</strong><small>{item.caption}</small></span>
                        </NavLink>
                    ))}
                </div>
            </nav>
            <div className="sidebar-bottom">
                <div className="sidebar-tip"><div className="tip-icon"><FileCheck2 size={15} /></div><div><strong>Review workspace</strong><p>Upload documents to begin</p></div></div>
            </div>
        </aside>
    );
}
