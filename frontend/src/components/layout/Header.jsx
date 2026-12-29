import { useState } from 'react';
import { ChevronDown, LogOut } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export function Header({ title, subtitle }) {
    const navigate = useNavigate();
    const [menuOpen, setMenuOpen] = useState(false);
    const handleSignOut = () => {
        localStorage.removeItem('activeRfpId');
        setMenuOpen(false);
        navigate('/rfp');
    };
    return (
        <header className="topbar">
            <div className="page-heading"><p className="eyebrow">BID REVIEW</p><h1>{title}</h1>{subtitle && <p className="page-subtitle">{subtitle}</p>}</div>
            <div className="topbar-actions">
                <div className="profile-menu">
                    <button className="profile-chip profile-toggle" onClick={() => setMenuOpen(value => !value)} aria-expanded={menuOpen}>
                        <div className="avatar">JB</div><div className="profile-text"><strong>Jordan Bellways</strong><span>Procurement lead</span></div><ChevronDown size={15} />
                    </button>
                    {menuOpen && <div className="profile-dropdown"><div className="profile-dropdown-name">Jordan Bellways<span>Procurement lead</span></div><button onClick={handleSignOut}><LogOut size={15} /> Sign out</button></div>}
                </div>
            </div>
        </header>
    );
}
