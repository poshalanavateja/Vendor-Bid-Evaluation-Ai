import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Shield, AlertTriangle, XCircle, ChevronDown, ChevronRight } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { Card, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { getSessionResults } from '../api/client';
import { cn } from '../lib/utils';

export function AuditPage() {
    const { rfpId } = useParams();
    const [loading, setLoading] = useState(true);
    const [vendors, setVendors] = useState([]);
    const [evaluations, setEvaluations] = useState({});
    const [clauses, setClauses] = useState([]);
    const [expanded, setExpanded] = useState(null);

    useEffect(() => { if (rfpId) loadResults(); }, [rfpId]);

    const loadResults = async () => {
        try {
            const r = await getSessionResults(rfpId);
            setClauses(r.clauses || []);

            // Group evaluations by vendor_id (backend returns flat array)
            const evalsArray = r.evaluations || [];
            const groupedEvals = {};
            evalsArray.forEach(ev => {
                if (!groupedEvals[ev.vendor_id]) {
                    groupedEvals[ev.vendor_id] = [];
                }
                groupedEvals[ev.vendor_id].push(ev);
            });
            setEvaluations(groupedEvals);

            const list = Object.keys(r.vendor_profiles || {}).map(id => ({ id, name: r.vendor_profiles[id]?.company_name || id }));
            setVendors(list);
            if (list.length) setExpanded(list[0].id);
        } finally {
            setLoading(false);
        }
    };

    const getFailures = (vid) => (evaluations[vid] || []).filter(e => e.status === 'NON_COMPLIANT' || e.status === 'PARTIAL');
    const getClause = (cid) => clauses.find(c => c.clause_id === cid);

    if (loading) return <AppLayout title="Audit Trail"><div className="flex items-center justify-center h-64 text-slate-400">Loading...</div></AppLayout>;

    return (
        <AppLayout title="Audit & Explainability" subtitle="Transparent evaluation decisions">
            <Card className="border-blue-200 bg-blue-50 mb-6"><CardContent className="flex items-start gap-3 py-4"><Shield className="w-5 h-5 text-blue-500 mt-0.5" /><div><h3 className="font-semibold text-blue-900">Audit Trail Record</h3><p className="text-sm text-blue-800">Complete traceability for all decisions with AI reasoning.</p></div></CardContent></Card>

            <div className="space-y-4">
                {vendors.map(v => {
                    const failures = getFailures(v.id);
                    const isOpen = expanded === v.id;
                    return (
                        <Card key={v.id}>
                            <button onClick={() => setExpanded(isOpen ? null : v.id)} className="w-full px-5 py-4 flex items-center justify-between hover:bg-slate-50">
                                <div className="flex items-center gap-3">
                                    <div className={cn("w-9 h-9 rounded-full flex items-center justify-center", failures.length ? "bg-red-100" : "bg-emerald-100")}>
                                        {failures.length ? <XCircle className="w-5 h-5 text-red-500" /> : <Shield className="w-5 h-5 text-emerald-500" />}
                                    </div>
                                    <div className="text-left"><h3 className="font-semibold text-slate-900">{v.name}</h3><p className="text-sm text-slate-500">{failures.length ? `${failures.length} issues` : 'All requirements met'}</p></div>
                                </div>
                                {isOpen ? <ChevronDown className="w-5 h-5 text-slate-400" /> : <ChevronRight className="w-5 h-5 text-slate-400" />}
                            </button>
                            {isOpen && (
                                <div className="border-t">
                                    {failures.length === 0 ? <div className="p-6 text-center text-slate-400"><Shield className="w-10 h-10 mx-auto mb-2 opacity-50" /><p>No issues. All requirements met.</p></div> : (
                                        <div className="divide-y">
                                            {failures.map(ev => {
                                                const clause = getClause(ev.clause_id);
                                                return (
                                                    <div key={ev.clause_id} className="p-5">
                                                        <div className="flex items-center gap-2 mb-3">
                                                            <AlertTriangle className={cn("w-4 h-4", ev.status === 'NON_COMPLIANT' ? "text-red-500" : "text-amber-500")} />
                                                            <Badge variant="primary">{ev.clause_id}</Badge>
                                                            <Badge variant={ev.status === 'NON_COMPLIANT' ? 'danger' : 'warning'}>{ev.status.replace('_', ' ')}</Badge>
                                                        </div>
                                                        <div className="ml-6 space-y-3">
                                                            <div><h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">Requirement</h4><p className="text-sm text-slate-700 bg-slate-50 p-3 rounded-lg">{clause?.text || 'N/A'}</p></div>
                                                            {ev.evidence && <div><h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">Evidence</h4><p className="text-sm text-slate-600">{ev.evidence}</p></div>}
                                                            {ev.reasoning && <div><h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">AI Reasoning</h4><p className="text-sm text-slate-600">{ev.reasoning}</p></div>}
                                                        </div>
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    )}
                                </div>
                            )}
                        </Card>
                    );
                })}
            </div>

            <Card className="bg-slate-50 mt-6"><CardContent className="py-4 text-center text-sm text-slate-500">Decision support tool only. Final selection by authorized officers.</CardContent></Card>
        </AppLayout>
    );
}
