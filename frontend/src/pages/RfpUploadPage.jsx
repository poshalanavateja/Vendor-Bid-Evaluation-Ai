import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle, Circle, Loader2 } from 'lucide-react';
import { AppLayout } from '../components/layout/AppLayout';
import { FileUploadCard } from '../components/shared/FileUploadCard';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { uploadRfp, streamRfpProgress, getSessionResults } from '../api/client';

const STAGES = [
    { id: 'upload', label: 'Uploading Document' },
    { id: 'parsing', label: 'Parsing PDF' },
    { id: 'extracting', label: 'Extracting Clauses' },
    { id: 'complete', label: 'Complete' },
];

export function RfpUploadPage() {
    const navigate = useNavigate();
    const [rfpId, setRfpId] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [stage, setStage] = useState(-1);
    const [logs, setLogs] = useState([]);
    const [clauses, setClauses] = useState([]);

    const addLog = (msg, type = 'info') => setLogs(prev => [...prev, { msg, type, time: new Date().toLocaleTimeString() }]);

    // Restore session on mount
    useEffect(() => {
        const storedRfpId = localStorage.getItem('activeRfpId');
        if (storedRfpId) {
            setRfpId(storedRfpId);
            setStage(1); // Immediately show progress UI while we fetch session
            setUploading(true);
            addLog(`Restoring session: ${storedRfpId}`, 'info');

            getSessionResults(storedRfpId)
                .then(session => {
                    if (session.clauses?.length > 0) {
                        setClauses(session.clauses);
                        addLog(`Loaded ${session.clauses.length} clauses`, 'success');
                    }

                    if (session.rfp_complete) {
                        setStage(3);
                        setUploading(false);
                        addLog('RFP processing complete', 'success');
                    } else {
                        // Still processing - reconnect to stream
                        setStage(session.clauses?.length > 0 ? 2 : 1);
                        streamRfpProgress(storedRfpId, {
                            onAgentProgress: (d) => { addLog(d.message || 'Processing...'); if (d.phase >= 3) setStage(2); },
                            onClauseExtracted: (c) => { setClauses(prev => [...prev, c]); addLog(`Clause: ${c.clause_id}`); },
                            onRfpComplete: (d) => { setStage(3); addLog(`Done: ${d.total_clauses} clauses`, 'success'); },
                            onError: (m) => addLog(m, 'error'),
                            onDone: () => setUploading(false),
                        });
                    }
                })
                .catch(() => {
                    localStorage.removeItem('activeRfpId');
                    setRfpId(null);
                    setStage(-1);
                    setUploading(false);
                    addLog('Session expired, please upload again', 'info');
                });
        }
    }, []);

    const handleUpload = async (file) => {
        setUploading(true); setStage(0);
        addLog(`Uploading ${file.name}...`);
        try {
            const result = await uploadRfp(file);
            setRfpId(result.rfp_id);
            // Save to localStorage for session persistence
            localStorage.setItem('activeRfpId', result.rfp_id);
            addLog(`RFP ID: ${result.rfp_id}`, 'success');
            setStage(1);
            streamRfpProgress(result.rfp_id, {
                onAgentProgress: (d) => { addLog(d.message || 'Processing...'); if (d.phase >= 3) setStage(2); },
                onClauseExtracted: (c) => { setClauses(prev => [...prev, c]); addLog(`Clause: ${c.clause_id}`); },
                onRfpComplete: (d) => { setStage(3); setUploading(false); addLog(`Done: ${d.total_clauses} clauses`, 'success'); },
                onError: (m) => { addLog(m, 'error'); setUploading(false); },
                onDone: () => setUploading(false),
            });
        } catch (err) { addLog(err.message, 'error'); setUploading(false); }
    };

    // Helper to reset and start new upload
    const handleStartNew = () => {
        localStorage.removeItem('activeRfpId');
        setRfpId(null);
        setStage(-1);
        setUploading(false);
        setLogs([]);
        setClauses([]);
    };

    return (
        <AppLayout title="RFP Processing" subtitle="Upload and analyze RFP documents">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="space-y-6">
                    {/* Only show upload card when no active session */}
                    {stage < 0 && !uploading && (
                        <FileUploadCard title="Upload RFP Document" description="AI-powered clause extraction" onUpload={handleUpload} uploading={uploading} />
                    )}
                    {stage >= 0 && (
                        <Card>
                            <CardHeader className="flex flex-row items-center justify-between">
                                <CardTitle>📋 RFP Analysis in Progress</CardTitle>
                                <Button variant="secondary" size="sm" onClick={handleStartNew}>Start New</Button>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                {/* Progress Bar */}
                                <div>
                                    <div className="flex justify-between text-sm mb-2">
                                        <span className="font-medium">{STAGES[Math.min(stage, 3)]?.label || 'Complete'}</span>
                                        <span className="text-slate-500">{Math.round((stage + 1) / 4 * 100)}%</span>
                                    </div>
                                    <div className="h-3 bg-slate-200 rounded-full overflow-hidden">
                                        <div
                                            className="h-full bg-gradient-to-r from-violet-500 to-indigo-600 transition-all duration-500"
                                            style={{ width: `${(stage + 1) / 4 * 100}%` }}
                                        />
                                    </div>
                                </div>
                                {/* Stages */}
                                <div className="space-y-2">
                                    {STAGES.map((s, i) => (
                                        <div key={s.id} className="flex items-center gap-3">
                                            {i < stage ? <CheckCircle className="w-5 h-5 text-emerald-500" /> : i === stage ? <Loader2 className="w-5 h-5 text-violet-600 animate-spin" /> : <Circle className="w-5 h-5 text-slate-300" />}
                                            <span className={i === stage ? 'text-slate-900 font-medium' : i < stage ? 'text-emerald-600' : 'text-slate-400'}>{s.label}</span>
                                        </div>
                                    ))}
                                </div>
                                {/* Live Preview */}
                                {clauses.length > 0 && (
                                    <div className="mt-4 p-3 bg-slate-50 rounded-lg">
                                        <p className="text-xs font-medium text-slate-500 mb-2">📊 LIVE EXTRACTION PREVIEW</p>
                                        <div className="space-y-2 max-h-32 overflow-y-auto">
                                            {clauses.slice(-3).map((c, i) => (
                                                <div key={i} className="text-sm bg-white p-2 rounded border-l-2 border-violet-500">
                                                    <span className="font-mono text-violet-600">{c.clause_id}</span>
                                                </div>
                                            ))}
                                            {clauses.length > 3 && <p className="text-xs text-slate-400">+{clauses.length - 3} more extracted...</p>}
                                        </div>
                                    </div>
                                )}
                                {stage === 3 && rfpId && <Button onClick={() => navigate(`/rfp/${rfpId}/clauses`)} className="w-full mt-4 bg-violet-600 hover:bg-violet-700">✅ View Extracted Clauses</Button>}
                            </CardContent>
                        </Card>
                    )}
                </div>
                <Card className="h-fit">
                    <CardHeader><CardTitle>Logs</CardTitle></CardHeader>
                    <CardContent className="max-h-96 overflow-y-auto">
                        <div className="space-y-1 font-mono text-xs">
                            {logs.length === 0 ? <p className="text-slate-400">Upload to see logs...</p> : logs.map((l, i) => (
                                <div key={i} className="flex gap-2"><span className="text-slate-400">[{l.time}]</span><span className={l.type === 'error' ? 'text-red-500' : l.type === 'success' ? 'text-emerald-600' : 'text-slate-600'}>{l.msg}</span></div>
                            ))}
                        </div>
                    </CardContent>
                </Card>
            </div>
        </AppLayout>
    );
}
