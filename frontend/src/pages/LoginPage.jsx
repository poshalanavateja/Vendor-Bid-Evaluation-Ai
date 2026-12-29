import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, ArrowRight, ShieldCheck, BrainCircuit, FileSearch, Eye, EyeOff, Loader2 } from 'lucide-react';

export function LoginPage() {
    const navigate = useNavigate();
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false);
    const [formData, setFormData] = useState({ email: '', password: '' });

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        await new Promise(r => setTimeout(r, 800));
        setLoading(false);
        navigate('/dashboard');
    };

    return (
        <div className="login-page">
            <div className="login-visual"><div className="login-grid" /><div className="login-brand"><div className="brand-mark"><Sparkles size={17} /></div><div className="brand-name">BidPilot<span>AI</span></div></div><div className="login-visual-copy"><p className="eyebrow light">AI-POWERED PROCUREMENT</p><h1>Make every bid<br /><em>decision defensible.</em></h1><p>Turn complex RFPs and vendor submissions into clear, explainable recommendations your team can trust.</p></div><div className="login-proof"><div className="proof-avatars"><span>TC</span><span>GS</span><span>IT</span><span>+</span></div><div><strong>Built for better decisions</strong><p>Trusted evaluation workspace for modern procurement teams</p></div></div><div className="login-orbit orbit-one" /><div className="login-orbit orbit-two" /></div>
            <div className="login-panel"><div className="login-panel-inner"><div className="mobile-login-brand"><div className="brand-mark"><Sparkles size={17} /></div><div className="brand-name">BidPilot<span>AI</span></div></div><div className="login-intro"><p className="eyebrow">WELCOME BACK</p><h2>Sign in to your workspace</h2><p>Continue your procurement review where you left off.</p></div><form onSubmit={handleSubmit} className="login-form"><label>Email address<input type="email" placeholder="you@company.com" value={formData.email} onChange={event => setFormData({ ...formData, email: event.target.value })} required /></label><label><span className="label-row">Password <a href="#">Forgot password?</a></span><div className="password-field"><input type={showPassword ? 'text' : 'password'} placeholder="Enter your password" value={formData.password} onChange={event => setFormData({ ...formData, password: event.target.value })} required /><button type="button" onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label><button className="login-submit" type="submit" disabled={loading}>{loading ? <><Loader2 size={17} className="spin" /> Opening workspace...</> : <>Open workspace <ArrowRight size={17} /></>}</button></form><div className="secure-note"><ShieldCheck size={16} /> Your workspace is protected with enterprise-grade access controls.</div><div className="login-divider"><span>What you can do inside</span></div><div className="feature-row"><span><FileSearch size={15} /> Extract clauses</span><span><BrainCircuit size={15} /> Explain scores</span></div><p className="login-footer">© 2025 BidPilot AI · Decision support for procurement teams</p></div></div>
        </div>
    );
}
