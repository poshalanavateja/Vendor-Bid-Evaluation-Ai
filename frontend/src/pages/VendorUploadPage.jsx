import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { FileUploadCard } from '../components/shared/FileUploadCard';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { uploadVendors, streamVendorProgress, getSessionResults } from '../api/client';
import { AgentTimeline } from '../components/shared/AgentTimeline';

export function VendorUploadPage() {
    const { rfpId } = useParams();
    const navigate = useNavigate();
    const [uploading, setUploading] = useState(false);
    const [vendors, setVendors] = useState([]);
    const [scores, setScores] = useState({});
    const [logs, setLogs] = useState([]);

    useEffect(() => {
        if (rfpId) loadExistingVendors();
    }, [rfpId]);

    const loadExistingVendors = async () => {
        try {
            const r = await getSessionResults(rfpId);
            if (r.vendor_profiles) {
                const existing = Object.keys(r.vendor_profiles).map(id => ({ id, status: 'done' }));
                setVendors(existing);

                // Load scores
                const s = {};
                if (r.vendor_scores) {
                    Object.keys(r.vendor_scores).forEach(id => {
                        s[id] = r.vendor_scores[id].final_adjusted_score;
                    });
                    setScores(s);
                }
            }
        } catch (e) {
            // Ignore 404 if no vendors yet
            console.log("No existing vendors found or session new");
        }
    };

    const addLog = (msg, type = 'info') => setLogs(prev => [...prev, { msg, type, time: new Date().toLocaleTimeString() }]);

    const handleUpload = async (files) => {
        const arr = Array.isArray(files) ? files : [files];
        setUploading(true);
        addLog(`Uploading ${arr.length} vendor(s)...`);
        try {
            const result = await uploadVendors(rfpId, arr);
            setVendors(result.vendor_ids.map(id => ({ id, status: 'processing' })));
            streamVendorProgress(rfpId, {
                onAgentProgress: (d) => addLog(d.message || 'Processing...'),
                onVendorComplete: (d) => { setVendors(prev => prev.map(v => v.id === d.vendor_id ? { ...v, status: 'done' } : v)); addLog(`Done: ${d.vendor_id}`, 'success'); },
                onScoreUpdate: (d) => { setScores(prev => ({ ...prev, [d.vendor_id]: d.score })); addLog(`Score: ${d.vendor_id} = ${Math.round((d.score?.final_adjusted_score || d.score) * 100)}%`, 'success'); },
                onError: (m) => addLog(m, 'error'),
                onDone: () => setUploading(false),
            });
        } catch (err) { addLog(err.message, 'error'); setUploading(false); }
    };

    const getIcon = (id) => {
        const v = vendors.find(x => x.id === id);
        if (v?.status === 'processing') return <Loader2 className="w-5 h-5 text-violet-600 animate-spin" />;
        const s = scores?.[id];
        // Handle both direct score value and object with final_adjusted_score
        const scoreVal = typeof s === 'object' ? s?.final_adjusted_score : s;

        if (scoreVal !== undefined && scoreVal !== null) {
            return scoreVal >= 0.5 ? <CheckCircle className="w-5 h-5 text-emerald-500" /> : <XCircle className="w-5 h-5 text-red-500" />;
        }
        return <CheckCircle className="w-5 h-5 text-emerald-500" />;
    };

    return (
        <AppLayout title="Add vendor bids" subtitle="Upload vendor proposals to compare them fairly">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="space-y-6">
                    <FileUploadCard title="2. Upload vendor documents" description="Select all vendor proposals for this project." multiple onUpload={handleUpload} uploading={uploading} />
                    {(uploading || vendors.length > 0) && <Card><CardHeader><CardTitle>{uploading ? 'AI is comparing the documents' : 'Vendor review complete'}</CardTitle></CardHeader><CardContent><AgentTimeline active={uploading ? 2 : 3} complete={!uploading} compact /></CardContent></Card>}
                    {vendors.length > 0 && (
                        <Card><CardHeader><CardTitle>{vendors.length} vendor{vendors.length === 1 ? '' : 's'} added</CardTitle></CardHeader><CardContent className="space-y-2">
                            {vendors.map(v => (
                                <div key={v.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                                    <div className="flex items-center gap-3">{getIcon(v.id)}<span className="font-medium text-slate-900">{v.id.substring(0, 12)}...</span></div>
                                    {(() => {
                                        const s = scores?.[v.id];
                                        const val = typeof s === 'object' ? s?.final_adjusted_score : s;
                                        if (val !== undefined && val !== null) {
                                            return <Badge variant={val >= 0.5 ? 'success' : 'danger'}>{Math.round(val * 100)}%</Badge>;
                                        }
                                        return null;
                                    })()}
                                </div>
                            ))}
                            {!uploading && <Button onClick={() => navigate(`/rfp/${rfpId}/scores`)} className="w-full mt-3 bg-violet-600 hover:bg-violet-700">See the best match</Button>}
                        </CardContent></Card>
                    )}
                </div>
            </div>
        </AppLayout>
    );
}
