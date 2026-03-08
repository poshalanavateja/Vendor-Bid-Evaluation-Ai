import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CheckCircle, XCircle, AlertCircle, HelpCircle, Download, X } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { getSessionResults } from '../api/client';
import { cn } from '../lib/utils';

// Color-coded circle component for visual impact
const StatusCircle = ({ status, onClick }) => {
    const colors = {
        COMPLIANT: 'bg-emerald-500',
        PARTIAL: 'bg-amber-500',
        NON_COMPLIANT: 'bg-red-500',
        UNABLE_TO_DETERMINE: 'bg-slate-400',
    };
    return (
        <button
            onClick={onClick}
            className={cn(
                'w-8 h-8 rounded-full flex items-center justify-center cursor-pointer transition-transform hover:scale-110',
                colors[status] || 'bg-slate-200'
            )}
            title={status?.replace('_', ' ')}
        >
            {status === 'COMPLIANT' && <span className="text-white text-xs font-bold">✓</span>}
            {status === 'PARTIAL' && <span className="text-white text-xs font-bold">~</span>}
            {status === 'NON_COMPLIANT' && <span className="text-white text-xs font-bold">✗</span>}
        </button>
    );
};

export function EvaluationMatrixPage() {
    const { rfpId } = useParams();
    const navigate = useNavigate();
    const [loading, setLoading] = useState(true);
    const [clauses, setClauses] = useState([]);
    const [vendors, setVendors] = useState([]);
    const [vendorProfiles, setVendorProfiles] = useState({});
    const [evaluations, setEvaluations] = useState({});
    const [selectedEval, setSelectedEval] = useState(null); // For modal

    useEffect(() => { if (rfpId) loadResults(); }, [rfpId]);
    const loadResults = async () => {
        try {
            const r = await getSessionResults(rfpId);
            setClauses(r.clauses || []);
            setVendors(Object.keys(r.vendor_profiles || {}));
            setVendorProfiles(r.vendor_profiles || {});

            // Group evaluations by vendor_id
            const grouped = {};
            (r.evaluations || []).forEach(e => {
                if (!grouped[e.vendor_id]) grouped[e.vendor_id] = [];
                grouped[e.vendor_id].push(e);
            });
            setEvaluations(grouped);
        } finally {
            setLoading(false);
        }
    };
    const getEval = (vid, cid) => (evaluations[vid] || []).find(e => e.clause_id === cid);
    const getClause = (cid) => clauses.find(c => c.clause_id === cid);

    if (loading) return <AppLayout title="Evaluation Matrix"><div className="flex items-center justify-center h-64 text-slate-400">Loading...</div></AppLayout>;

    return (
        <AppLayout title="Evaluation Matrix" subtitle="Compliance evaluation sheet">
            <Card className="mb-6">
                <CardHeader className="flex flex-row items-center justify-between"><CardTitle>{clauses.length} Clauses × {vendors.length} Vendors</CardTitle><Button variant="secondary" size="sm"><Download className="w-4 h-4" />Export</Button></CardHeader>
                <div className="overflow-x-auto">
                    <table className="w-full min-w-[600px]">
                        <thead className="bg-slate-50 sticky top-0">
                            <tr>
                                <th className="text-left px-4 py-3 text-xs font-semibold text-slate-500 uppercase border-b">Clause</th>
                                <th className="text-left px-4 py-3 text-xs font-semibold text-slate-500 uppercase border-b min-w-[200px]">Requirement</th>
                                <th className="text-center px-4 py-3 text-xs font-semibold text-slate-500 uppercase border-b">Mandatory</th>
                                {vendors.map(v => <th key={v} className="text-center px-4 py-3 text-xs font-semibold text-slate-500 uppercase border-b">{v.substring(0, 8)}...</th>)}
                            </tr>
                        </thead>
                        <tbody>
                            {clauses.map((c, i) => (
                                <tr key={c.clause_id} className={cn("border-b hover:bg-slate-50", i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50')}>
                                    <td className="px-4 py-3 font-medium text-slate-900">{c.clause_id}</td>
                                    <td className="px-4 py-3 text-sm text-slate-600 line-clamp-2">{c.text}</td>
                                    <td className="px-4 py-3 text-center">{c.severity === 'MANDATORY' ? <Badge variant="danger">Yes</Badge> : <Badge variant="neutral">No</Badge>}</td>
                                    {vendors.map(v => {
                                        const ev = getEval(v, c.clause_id);
                                        return (
                                            <td key={v} className="px-4 py-3 text-center">
                                                {ev ? (
                                                    <StatusCircle
                                                        status={ev.status}
                                                        onClick={() => setSelectedEval({ ...ev, vendor: vendorProfiles[v]?.company_name || v, clause: c })}
                                                    />
                                                ) : <span className="text-slate-300">—</span>}
                                            </td>
                                        );
                                    })}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
                <div className="px-4 py-3 bg-slate-50 border-t flex items-center gap-4 text-xs">
                    <span className="font-medium text-slate-500">Legend:</span>
                    <span className="flex items-center gap-1"><div className="w-4 h-4 rounded-full bg-emerald-500"></div> Compliant</span>
                    <span className="flex items-center gap-1"><div className="w-4 h-4 rounded-full bg-amber-500"></div> Partial</span>
                    <span className="flex items-center gap-1"><div className="w-4 h-4 rounded-full bg-red-500"></div> Non-Compliant</span>
                    <span className="ml-auto text-slate-400">Click any cell for details</span>
                </div>
            </Card>
            <div className="flex justify-end gap-3"><Button variant="secondary" onClick={() => navigate(`/rfp/${rfpId}/clauses`)}>Back</Button><Button onClick={() => navigate(`/rfp/${rfpId}/scores`)} className="bg-violet-600 hover:bg-violet-700">View Scores</Button></div>

            {/* Detail Modal */}
            {selectedEval && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setSelectedEval(null)}>
                    <Card className="w-full max-w-lg m-4" onClick={e => e.stopPropagation()}>
                        <CardHeader className="flex flex-row items-start justify-between">
                            <div>
                                <CardTitle className="flex items-center gap-2">
                                    <StatusCircle status={selectedEval.status} onClick={() => { }} />
                                    <span>{selectedEval.vendor}</span>
                                </CardTitle>
                                <p className="text-sm text-slate-500 mt-1">{selectedEval.clause?.clause_id}</p>
                            </div>
                            <button onClick={() => setSelectedEval(null)} className="p-1 hover:bg-slate-100 rounded">
                                <X className="w-5 h-5 text-slate-400" />
                            </button>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <div>
                                <p className="text-xs font-medium text-slate-500 mb-1">REQUIREMENT</p>
                                <p className="text-sm">{selectedEval.clause?.text}</p>
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <p className="text-xs font-medium text-slate-500 mb-1">STATUS</p>
                                    <Badge variant={selectedEval.status === 'COMPLIANT' ? 'success' : selectedEval.status === 'PARTIAL' ? 'warning' : 'danger'}>
                                        {selectedEval.status?.replace('_', ' ')}
                                    </Badge>
                                </div>
                                <div>
                                    <p className="text-xs font-medium text-slate-500 mb-1">CONFIDENCE</p>
                                    <p className="text-sm font-medium">{Math.round((selectedEval.confidence || 0) * 100)}%</p>
                                </div>
                            </div>
                            {selectedEval.evidence && (
                                <div>
                                    <p className="text-xs font-medium text-slate-500 mb-1">EVIDENCE</p>
                                    <p className="text-sm bg-slate-50 p-2 rounded">{selectedEval.evidence}</p>
                                </div>
                            )}
                            {selectedEval.reasoning && (
                                <div>
                                    <p className="text-xs font-medium text-slate-500 mb-1">AI REASONING</p>
                                    <p className="text-sm bg-slate-50 p-2 rounded">{selectedEval.reasoning}</p>
                                </div>
                            )}
                        </CardContent>
                    </Card>
                </div>
            )}
        </AppLayout>
    );
}
