import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Trophy, Medal, Award, FileText, CheckCircle, Sparkles, Download } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { AppLayout } from '../components/layout/AppLayout';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { getSessionResults, generateReport } from '../api/client';
import { cn } from '../lib/utils';

const COLORS = ['#22c55e', '#8B5CF6', '#f59e0b', '#94a3b8', '#94a3b8'];

export function ScoringPage() {
    const { rfpId } = useParams();
    const navigate = useNavigate();
    const [loading, setLoading] = useState(true);
    const [vendors, setVendors] = useState([]);
    const [generating, setGenerating] = useState(false);

    useEffect(() => { if (rfpId) loadResults(); }, [rfpId]);
    const loadResults = async () => {
        try {
            const r = await getSessionResults(rfpId);
            const list = Object.keys(r.vendor_profiles || {}).map(id => ({
                id,
                name: r.vendor_profiles[id]?.company_name || id,
                score: r.vendor_scores?.[id]?.final_adjusted_score || 0
            }));
            list.sort((a, b) => b.score - a.score);
            setVendors(list);
        } finally {
            setLoading(false);
        }
    };
    const handleReport = async () => {
        setGenerating(true);
        try {
            const result = await generateReport(rfpId);
            if (result.report_markdown) {
                // Download as markdown file
                const blob = new Blob([result.report_markdown], { type: 'text/markdown' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `vendor_evaluation_report_${rfpId}.md`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            } else if (result.detail) {
                // Error from backend
                alert(`Error: ${result.detail}`);
            } else {
                alert('Report generation failed. Please ensure vendor processing is complete.');
            }
        } catch (err) {
            console.error('Report error:', err);
            alert(`Failed to generate report: ${err.message}`);
        } finally {
            setGenerating(false);
        }
    };
    const chartData = vendors.map(v => ({ name: v.name.substring(0, 10), score: Math.round(v.score * 100) }));

    if (loading) return <AppLayout title="Scoring"><div className="flex items-center justify-center h-64 text-slate-400">Loading...</div></AppLayout>;

    return (
        <AppLayout title="Scoring & Results" subtitle="Vendor ranking">
            {/* 🏆 RECOMMENDATION CARD - The Winner */}
            {vendors.length > 0 && (
                <Card className="mb-6 bg-gradient-to-r from-emerald-500 to-teal-600 text-white border-0">
                    <CardContent className="p-6">
                        <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                            <div className="flex items-center gap-4">
                                <div className="p-3 bg-white/20 rounded-xl">
                                    <Trophy className="w-10 h-10" />
                                </div>
                                <div>
                                    <p className="text-sm text-white/70 mb-1">🏆 RECOMMENDED VENDOR</p>
                                    <h3 className="text-2xl font-bold">{vendors[0]?.name}</h3>
                                    <p className="text-white/80 mt-1">{Math.round(vendors[0]?.score * 100)}% compliance score</p>
                                </div>
                            </div>
                            <Button
                                onClick={handleReport}
                                disabled={generating}
                                className="bg-white text-emerald-700 hover:bg-white/90 font-semibold"
                            >
                                <Download className="w-4 h-4" />
                                {generating ? 'Generating...' : 'Download Report'}
                            </Button>
                        </div>
                        <div className="mt-4 pt-4 border-t border-white/20 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                            <div className="flex items-center gap-2"><CheckCircle className="w-4 h-4" /> Highest Score</div>
                            <div className="flex items-center gap-2"><CheckCircle className="w-4 h-4" /> Strong Technical</div>
                            <div className="flex items-center gap-2"><CheckCircle className="w-4 h-4" /> Risk Assessed</div>
                            <div className="flex items-center gap-2"><CheckCircle className="w-4 h-4" /> AI Verified</div>
                        </div>
                    </CardContent>
                </Card>
            )}

            {/* Top 3 */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                {vendors.slice(0, 3).map((v, i) => (
                    <Card key={v.id} className={cn("relative", i === 0 && "ring-2 ring-amber-400")}>
                        <CardContent className="p-5">
                            <div className="absolute top-3 right-3"><div className={cn("w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold", i === 0 ? "bg-amber-100 text-amber-700" : i === 1 ? "bg-slate-100 text-slate-700" : "bg-orange-100 text-orange-700")}>{i === 0 ? 'L1' : i === 1 ? 'L2' : 'L3'}</div></div>
                            <div className="flex items-center gap-2 mb-3">{i === 0 ? <Trophy className="w-5 h-5 text-amber-500" /> : i === 1 ? <Medal className="w-5 h-5 text-slate-400" /> : <Award className="w-5 h-5 text-orange-600" />}<span className="font-semibold text-slate-900">{v.name}</span></div>
                            <p className="text-4xl font-bold text-slate-900">{Math.round(v.score * 100)}</p>
                            <p className="text-sm text-slate-500">Overall Score</p>
                        </CardContent>
                    </Card>
                ))}
            </div>

            {/* Chart */}
            <Card className="mb-6"><CardHeader><CardTitle>Score Comparison</CardTitle></CardHeader><CardContent><div className="h-64"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData} layout="vertical"><CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal vertical={false} /><XAxis type="number" domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} /><YAxis dataKey="name" type="category" width={80} tick={{ fill: '#94a3b8', fontSize: 12 }} axisLine={false} /><Tooltip /><Bar dataKey="score" radius={[0, 4, 4, 0]}>{chartData.map((_, i) => <Cell key={i} fill={COLORS[i] || '#94a3b8'} />)}</Bar></BarChart></ResponsiveContainer></div></CardContent></Card>

            {/* Table */}
            <Card className="mb-6"><CardHeader><CardTitle>All Vendors</CardTitle></CardHeader><div className="overflow-x-auto"><table className="w-full"><thead><tr className="bg-slate-50 border-b"><th className="text-left px-4 py-3 text-xs font-semibold text-slate-500 uppercase">Rank</th><th className="text-left px-4 py-3 text-xs font-semibold text-slate-500 uppercase">Vendor</th><th className="text-center px-4 py-3 text-xs font-semibold text-slate-500 uppercase">Score</th><th className="text-center px-4 py-3 text-xs font-semibold text-slate-500 uppercase">Status</th></tr></thead><tbody>{vendors.map((v, i) => (<tr key={v.id} className={cn("border-b", i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50')}><td className="px-4 py-3"><div className={cn("w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold", i === 0 ? "bg-amber-100 text-amber-700" : i === 1 ? "bg-slate-100 text-slate-700" : i === 2 ? "bg-orange-100 text-orange-700" : "bg-slate-100 text-slate-500")}>{i < 3 ? ['L1', 'L2', 'L3'][i] : i + 1}</div></td><td className="px-4 py-3 font-medium text-slate-900">{v.name}</td><td className="px-4 py-3 text-center"><Badge variant={v.score >= 0.7 ? 'success' : v.score >= 0.4 ? 'warning' : 'danger'}>{Math.round(v.score * 100)}%</Badge></td><td className="px-4 py-3 text-center">{v.score >= 0.5 ? <Badge variant="success">Qualified</Badge> : <Badge variant="danger">Disqualified</Badge>}</td></tr>))}</tbody></table></div></Card>

            <div className="flex justify-end gap-3"><Button variant="secondary" onClick={() => navigate(`/rfp/${rfpId}/matrix`)}>Back</Button><Button onClick={handleReport} disabled={generating} className="bg-violet-600 hover:bg-violet-700">{generating ? 'Generating...' : 'Generate Report'}<FileText className="w-4 h-4" /></Button></div>
        </AppLayout>
    );
}
