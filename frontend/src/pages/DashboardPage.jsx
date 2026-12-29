import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUpRight, BarChart3, CheckCircle2, ChevronRight, Clock3, FileCheck2, FileText, Loader2, Play, Plus, ShieldCheck, Sparkles, TrendingUp, Users, Zap } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { getRecentRfps, loadDemoData } from '../api/client';

const statCards = [
    { label: 'RFPs in workspace', key: 'rfps', icon: FileText, accent: 'mint', hint: 'Across all workstreams' },
    { label: 'Vendor submissions', key: 'vendors', icon: Users, accent: 'blue', hint: 'Ready for review' },
    { label: 'Clauses extracted', key: 'clauses', icon: FileCheck2, accent: 'violet', hint: 'Requirements mapped' },
    { label: 'AI evaluations', key: 'evaluations', icon: Zap, accent: 'amber', hint: 'Decisions explained' },
];

export function DashboardPage() {
    const navigate = useNavigate();
    const [rfps, setRfps] = useState([]);
    const [loading, setLoading] = useState(true);
    const [demoLoading, setDemoLoading] = useState(false);

    useEffect(() => { getRecentRfps().then(setRfps).catch(() => setRfps([])).finally(() => setLoading(false)); }, []);

    const metrics = {
        rfps: rfps.length,
        vendors: rfps.reduce((total, rfp) => total + (rfp.vendor_count || 0), 0),
        clauses: rfps.reduce((total, rfp) => total + (rfp.clauses_count || 0), 0),
        evaluations: rfps.reduce((total, rfp) => total + (rfp.evaluation_count || 0), 0),
    };

    const handleLoadDemo = async () => {
        setDemoLoading(true);
        try {
            const result = await loadDemoData();
            localStorage.setItem('activeRfpId', result.rfp_id);
            navigate(`/rfp/${result.rfp_id}/matrix`);
        } catch (error) {
            console.error('Demo load failed:', error);
        } finally { setDemoLoading(false); }
    };

    return (
        <AppLayout title="Good morning, Jordan" subtitle="Here’s the pulse of your procurement workspace.">
            <section className="hero-panel">
                <div className="hero-content"><div className="hero-kicker"><span><Sparkles size={13} /> AI WORKSPACE</span><i>Last synced just now</i></div><h2>From bid chaos<br /><em>to clear calls.</em></h2><p>Evaluate every requirement, vendor, and risk in one transparent workspace built for confident procurement decisions.</p><div className="hero-actions"><button className="primary-action" onClick={handleLoadDemo} disabled={demoLoading}>{demoLoading ? <Loader2 size={16} className="spin" /> : <Play size={16} />}{demoLoading ? 'Loading demo...' : 'Explore the live demo'}<ArrowUpRight size={15} /></button><button className="secondary-action" onClick={() => navigate('/rfp')}><Plus size={16} /> Start with an RFP</button></div></div>
                <div className="hero-visual"><div className="radar-ring ring-a" /><div className="radar-ring ring-b" /><div className="radar-core"><ShieldCheck size={27} /><span>AI<br />ready</span></div><div className="orbit-card orbit-card-one"><CheckCircle2 size={15} /><span>10 clauses verified</span></div><div className="orbit-card orbit-card-two"><TrendingUp size={15} /><span>92% confidence</span></div><div className="hero-dot dot-a" /><div className="hero-dot dot-b" /></div>
            </section>

            <section className="metrics-grid">
                {statCards.map(({ label, key, icon: Icon, accent, hint }) => <div className="metric-card" key={key}><div className={`metric-icon ${accent}`}><Icon size={18} /></div><div className="metric-info"><span>{label}</span><strong>{loading ? '—' : metrics[key]}</strong><small>{hint}</small></div><ArrowUpRight size={15} className="metric-arrow" /></div>)}
            </section>

            <div className="dashboard-grid">
                <section className="panel activity-panel"><div className="panel-heading"><div><p className="section-kicker">WORKSPACE ACTIVITY</p><h3>Recent evaluations</h3></div><button className="text-action" onClick={() => navigate('/rfp')}>New evaluation <ChevronRight size={15} /></button></div>{loading ? <div className="empty-state"><Loader2 className="spin" size={22} /> Loading workspace...</div> : rfps.length === 0 ? <div className="empty-state"><div className="empty-icon"><FileText size={22} /></div><strong>Your workspace is ready</strong><p>Load the guided demo to see the evaluation flow in action.</p><button className="small-action" onClick={handleLoadDemo}>Load demo dataset <ArrowUpRight size={14} /></button></div> : <div className="activity-list">{rfps.slice(0, 5).map((rfp) => <button className="activity-row" key={rfp.rfp_id} onClick={() => navigate(`/rfp/${rfp.rfp_id}/clauses`)}><div className="activity-file"><FileText size={18} /></div><div className="activity-main"><strong>{rfp.name}</strong><span>{rfp.clauses_count || 0} clauses · {rfp.vendor_count || 0} vendors</span></div><div className="activity-status"><span className={`status-pill ${rfp.status === 'rfp_complete' ? 'success' : 'warning'}`}><i />{rfp.status === 'rfp_complete' ? 'Complete' : 'Processing'}</span><small>{rfp.created_at ? new Date(rfp.created_at).toLocaleDateString() : 'Today'}</small></div><ChevronRight size={16} /></button>)}</div>}</section>
                <section className="panel readiness-panel"><div className="panel-heading"><div><p className="section-kicker">REVIEW READINESS</p><h3>Decision coverage</h3></div><div className="readiness-score">92<span>%</span></div></div><div className="score-track"><span /></div><p className="readiness-copy">Your evaluation workspace is configured to surface compliance gaps, evidence, and explainable recommendations.</p><div className="readiness-items"><div><CheckCircle2 size={16} /><span>RFP requirements mapped</span><b>Ready</b></div><div><CheckCircle2 size={16} /><span>Vendor evidence pipeline</span><b>Ready</b></div><div><Clock3 size={16} /><span>Human review checkpoint</span><b className="pending">Next</b></div></div><button className="outline-action" onClick={handleLoadDemo}><Sparkles size={15} /> Open guided walkthrough</button></section>
            </div>

            <section className="workflow-strip"><div><p className="section-kicker">HOW BIDPILOT WORKS</p><h3>A defensible path from document to decision.</h3></div><div className="workflow-steps"><div><span>01</span><strong>Extract</strong><small>Turn RFPs into requirements</small></div><div className="workflow-line" /><div><span>02</span><strong>Evaluate</strong><small>Match evidence to every clause</small></div><div className="workflow-line" /><div><span>03</span><strong>Decide</strong><small>Rank vendors with confidence</small></div></div></section>
        </AppLayout>
    );
}
