import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Users, ClipboardList, BarChart3, Plus, ArrowRight, Clock, Loader2, Play, Sparkles } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { AppLayout } from '../components/layout/AppLayout';
import { KPICard } from '../components/shared/KPICard';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { getRecentRfps, loadDemoData } from '../api/client';

export function DashboardPage() {
    const navigate = useNavigate();
    const [rfps, setRfps] = useState([]);
    const [loading, setLoading] = useState(true);
    const [demoLoading, setDemoLoading] = useState(false);

    useEffect(() => {
        loadRfps();
    }, []);

    const loadRfps = async () => {
        try {
            const data = await getRecentRfps();
            setRfps(data);
        } catch (err) {
            console.error('Failed to load RFPs:', err);
        } finally {
            setLoading(false);
        }
    };

    // 🎯 Load demo data and navigate to results
    const handleLoadDemo = async () => {
        setDemoLoading(true);
        try {
            const result = await loadDemoData();
            localStorage.setItem('activeRfpId', result.rfp_id);
            navigate(`/rfp/${result.rfp_id}/matrix`);
        } catch (err) {
            console.error('Demo load failed:', err);
            alert('Failed to load demo. Check if backend is running.');
        } finally {
            setDemoLoading(false);
        }
    };

    const totalVendors = rfps.reduce((acc, r) => acc + (r.vendor_count || 0), 0);
    const totalClauses = rfps.reduce((acc, r) => acc + (r.clauses_count || 0), 0);
    const totalEvaluations = rfps.reduce((acc, r) => acc + (r.evaluation_count || 0), 0);

    // Derive Status Data
    const statusCounts = rfps.reduce((acc, r) => {
        const status = r.status === 'rfp_complete' ? 'Completed' : r.status === 'processing' ? 'Processing' : 'Active';
        acc[status] = (acc[status] || 0) + 1;
        return acc;
    }, {});

    const statusData = [
        { name: 'Active', value: statusCounts['Active'] || 0, color: '#22c55e' },
        { name: 'Processing', value: statusCounts['Processing'] || 0, color: '#f59e0b' },
        { name: 'Completed', value: statusCounts['Completed'] || 0, color: '#8B5CF6' },
    ].filter(d => d.value > 0);

    // Derive Weekly Data (mocking distribution based on created_at if available, otherwise simple count)
    // Since we don't have full history, we'll just show the current distribution by day of week for the available RFPs
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    const weeklyCounts = new Array(7).fill(0);
    rfps.forEach(r => {
        if (r.created_at) {
            const d = new Date(r.created_at);
            weeklyCounts[d.getDay()]++;
        }
    });

    const weeklyData = days.map((day, i) => ({ day, value: weeklyCounts[i] }));

    return (
        <AppLayout title="Welcome back, Admin!" subtitle="Here's what's happening with your procurements today.">
            {/* 🎯 DEMO QUICK START - The Magic Button */}
            <Card className="mb-6 bg-gradient-to-r from-violet-600 to-indigo-600 text-white border-0">
                <CardContent className="p-6">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                        <div className="flex items-center gap-4">
                            <div className="p-3 bg-white/20 rounded-xl">
                                <Sparkles className="w-8 h-8" />
                            </div>
                            <div>
                                <h3 className="text-xl font-bold mb-1">🎯 Quick Start Demo</h3>
                                <p className="text-white/80">Try our AI with pre-loaded sample data: Government IT Services RFP + 3 Vendors</p>
                            </div>
                        </div>
                        <div className="flex gap-3">
                            <button
                                onClick={handleLoadDemo}
                                disabled={demoLoading}
                                style={{ backgroundColor: 'white', color: '#6d28d9', fontWeight: 600 }}
                                className="inline-flex items-center gap-2 h-10 px-6 rounded-lg hover:opacity-90 disabled:opacity-50 cursor-pointer"
                            >
                                {demoLoading ? (
                                    <><Loader2 className="w-4 h-4 animate-spin" /> Loading...</>
                                ) : (
                                    <><Play className="w-4 h-4" /> Load Demo Data</>
                                )}
                            </button>
                            <button
                                onClick={() => navigate('/rfp')}
                                style={{ border: '1px solid rgba(255,255,255,0.5)', color: 'white', backgroundColor: 'transparent' }}
                                className="inline-flex items-center gap-2 h-10 px-4 rounded-lg hover:bg-white/10 cursor-pointer"
                            >
                                <Plus className="w-4 h-4" /> Upload Your Own
                            </button>
                        </div>
                    </div>
                    <div className="mt-4 pt-4 border-t border-white/20 grid grid-cols-3 gap-4 text-center text-sm">
                        <div><span className="font-bold text-lg">10</span><br />Requirements</div>
                        <div><span className="font-bold text-lg">3</span><br />Vendors</div>
                        <div><span className="font-bold text-lg">30</span><br />AI Evaluations</div>
                    </div>
                </CardContent>
            </Card>

            {/* KPI Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
                <KPICard title="Total RFPs" value={rfps.length} change={0} icon={FileText} changeLabel="Real-time" />
                <KPICard title="Active Vendors" value={totalVendors} change={0} icon={Users} changeLabel="Real-time" />
                <KPICard title="Clauses Extracted" value={totalClauses} change={0} icon={ClipboardList} changeLabel="Real-time" />
                <KPICard title="Evaluations Done" value={totalEvaluations} change={0} icon={BarChart3} changeLabel="Real-time" />
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                {/* Bar Chart */}
                <Card className="lg:col-span-2">
                    <CardHeader className="flex flex-row items-center justify-between">
                        <CardTitle>Processing Performance</CardTitle>
                        <Button variant="secondary" size="sm">Filter</Button>
                    </CardHeader>
                    <CardContent>
                        <div className="h-64 min-h-[16rem] w-full">
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={weeklyData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                                    <XAxis dataKey="day" tick={{ fill: '#94A3B8', fontSize: 12 }} axisLine={false} tickLine={false} />
                                    <YAxis tick={{ fill: '#94A3B8', fontSize: 12 }} axisLine={false} tickLine={false} />
                                    <Tooltip
                                        contentStyle={{ backgroundColor: 'white', border: '1px solid #E2E8F0', borderRadius: '8px' }}
                                        cursor={{ fill: '#F8FAFC' }}
                                    />
                                    <Bar dataKey="value" fill="#8B5CF6" radius={[4, 4, 0, 0]} maxBarSize={40} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </CardContent>
                </Card>

                {/* Pie Chart */}
                <Card>
                    <CardHeader>
                        <CardTitle>RFP Status</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="h-40 min-h-[10rem] w-full">
                            <ResponsiveContainer width="100%" height="100%">
                                <PieChart>
                                    <Pie data={statusData} cx="50%" cy="50%" innerRadius={40} outerRadius={60} paddingAngle={3} dataKey="value">
                                        {statusData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                                    </Pie>
                                    <Tooltip />
                                </PieChart>
                            </ResponsiveContainer>
                        </div>
                        <div className="space-y-2 mt-4">
                            {statusData.map((item) => (
                                <div key={item.name} className="flex items-center justify-between text-sm">
                                    <div className="flex items-center gap-2">
                                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                                        <span className="text-slate-600">{item.name}</span>
                                    </div>
                                    <span className="font-medium text-slate-900">{item.value}</span>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>
            </div>

            {/* Recent Activity Table */}
            <Card>
                <CardHeader className="flex flex-row items-center justify-between">
                    <CardTitle>Recent RFPs</CardTitle>
                    <Button variant="ghost" size="sm">View All <ArrowRight className="w-4 h-4" /></Button>
                </CardHeader>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead>
                            <tr className="border-b border-slate-200 bg-slate-50">
                                <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase">RFP Name</th>
                                <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase">Status</th>
                                <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase">Vendors</th>
                                <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase">Created</th>
                                <th className="text-right px-5 py-3 text-xs font-semibold text-slate-500 uppercase">Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {loading ? (
                                <tr><td colSpan="5" className="p-8 text-center text-slate-400"><Loader2 className="w-6 h-6 animate-spin mx-auto mb-2" />Loading...</td></tr>
                            ) : rfps.length === 0 ? (
                                <tr><td colSpan="5" className="p-8 text-center text-slate-400">No RFPs found. Upload one to get started.</td></tr>
                            ) : rfps.map((item, i) => (
                                <tr key={item.rfp_id} className={`border-b border-slate-100 hover:bg-slate-50 ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}`}>
                                    <td className="px-5 py-4">
                                        <div className="flex items-center gap-3">
                                            <div className="w-8 h-8 bg-violet-100 rounded-lg flex items-center justify-center">
                                                <FileText className="w-4 h-4 text-violet-600" />
                                            </div>
                                            <span className="font-medium text-slate-900">{item.name}</span>
                                        </div>
                                    </td>
                                    <td className="px-5 py-4">
                                        <Badge variant={item.status === 'rfp_complete' ? 'success' : item.status === 'processing' ? 'warning' : 'neutral'}>
                                            {item.status.replace('_', ' ')}
                                        </Badge>
                                    </td>
                                    <td className="px-5 py-4 text-slate-600">{item.vendor_count} vendors</td>
                                    <td className="px-5 py-4">
                                        <div className="flex items-center gap-1 text-slate-500 text-sm">
                                            <Clock className="w-3 h-3" />
                                            {new Date(item.created_at).toLocaleDateString()}
                                        </div>
                                    </td>
                                    <td className="px-5 py-4 text-right">
                                        <Button variant="ghost" size="sm" onClick={() => navigate(`/rfp/${item.rfp_id}/clauses`)}>View</Button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </Card>
        </AppLayout>
    );
}
