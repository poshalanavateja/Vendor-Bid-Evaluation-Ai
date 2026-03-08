import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Search, FileText, ChevronRight } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { Card, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Input } from '../components/ui/Input';
import { getRfpClauses } from '../api/client';
import { cn } from '../lib/utils';

export function ClauseViewPage() {
    const { rfpId } = useParams();
    const navigate = useNavigate();
    const [clauses, setClauses] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selected, setSelected] = useState(null);
    const [search, setSearch] = useState('');

    useEffect(() => { if (rfpId) loadClauses(); }, [rfpId]);
    const loadClauses = async () => { try { const r = await getRfpClauses(rfpId); setClauses(r.clauses || []); if (r.clauses?.length) setSelected(r.clauses[0]); } finally { setLoading(false); } };
    const filtered = clauses.filter(c => c.text.toLowerCase().includes(search.toLowerCase()) || c.clause_id.toLowerCase().includes(search.toLowerCase()));

    return (
        <AppLayout title="Clause Extraction" subtitle={`Session: ${rfpId?.substring(0, 8)}...`}>
            <div className="flex gap-6 h-[calc(100vh-140px)]">
                {/* List */}
                <div className="w-80 flex flex-col bg-white border border-slate-200 rounded-xl overflow-hidden flex-shrink-0">
                    <div className="p-4 border-b border-slate-200">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                            <Input placeholder="Search..." className="pl-9" value={search} onChange={e => setSearch(e.target.value)} />
                        </div>
                    </div>
                    <div className="flex-1 overflow-y-auto">
                        {loading ? <p className="p-4 text-slate-400">Loading...</p> : filtered.map(c => (
                            <button key={c.clause_id} onClick={() => setSelected(c)} className={cn("w-full p-4 text-left border-b border-slate-100", selected?.clause_id === c.clause_id ? "bg-violet-50" : "hover:bg-slate-50")}>
                                <div className="flex justify-between mb-1"><span className="font-medium text-slate-900">{c.clause_id}</span><Badge variant={c.severity === 'MANDATORY' ? 'danger' : 'neutral'}>{c.severity}</Badge></div>
                                <p className="text-sm text-slate-600 line-clamp-2">{c.text}</p>
                            </button>
                        ))}
                    </div>
                    <div className="p-3 border-t border-slate-200 bg-slate-50 text-xs text-slate-500">{filtered.length} of {clauses.length}</div>
                </div>
                {/* Detail */}
                <div className="flex-1 bg-white border border-slate-200 rounded-xl overflow-hidden">
                    {selected ? (
                        <div className="h-full flex flex-col">
                            <div className="p-5 border-b border-slate-200">
                                <div className="flex justify-between mb-2"><h2 className="text-lg font-semibold text-slate-900">{selected.clause_id}</h2><Badge variant={selected.severity === 'MANDATORY' ? 'danger' : 'warning'}>{selected.severity}</Badge></div>
                                {selected.page && <p className="text-sm text-slate-500">Page {selected.page}</p>}
                            </div>
                            <div className="flex-1 p-5 overflow-y-auto space-y-4">
                                <div><h4 className="text-xs font-semibold text-slate-500 uppercase mb-2">Clause Text</h4><p className="text-sm text-slate-700 bg-slate-50 p-4 rounded-lg">{selected.text}</p></div>
                                {selected.reason && <div><h4 className="text-xs font-semibold text-slate-500 uppercase mb-2">Reason</h4><p className="text-sm text-slate-600">{selected.reason}</p></div>}
                            </div>
                            <div className="p-5 border-t border-slate-200 bg-slate-50"><Button onClick={() => navigate(`/rfp/${rfpId}/vendors`)} className="w-full bg-violet-600 hover:bg-violet-700">Proceed to Vendors<ChevronRight className="w-4 h-4" /></Button></div>
                        </div>
                    ) : <div className="h-full flex items-center justify-center text-slate-400"><FileText className="w-10 h-10 opacity-50" /></div>}
                </div>
            </div>
        </AppLayout>
    );
}
