const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

export async function checkHealth() {
    const res = await fetch(`${API_BASE}/api/health`);
    return res.json();
}

export async function getRecentRfps() {
    const res = await fetch(`${API_BASE}/api/rfps`);
    return res.json();
}

export async function getProjects() {
    const res = await fetch(`${API_BASE}/api/projects`);
    if (!res.ok) throw new Error('Could not load projects');
    return res.json();
}

export async function createProject(name) {
    const res = await fetch(`${API_BASE}/api/projects`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name })
    });
    if (!res.ok) throw new Error('Could not create project');
    return res.json();
}

// 🎯 DEMO - Load pre-processed sample data instantly
export async function loadDemoData() {
    const res = await fetch(`${API_BASE}/api/demo/load`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to load demo');
    return res.json();
}

export async function uploadRfp(file, projectId) {
    const formData = new FormData();
    formData.append('project_id', projectId);
    formData.append('rfp_file', file, file.name.replace(/\.(pdf|txt)$/i, ext => ext.toLowerCase()));
    const res = await fetch(`${API_BASE}/api/rfp/upload`, { method: 'POST', body: formData });
    if (!res.ok) throw new Error('Upload failed');
    return res.json();
}

export function streamRfpProgress(rfpId, handlers) {
    const eventSource = new EventSource(`${API_BASE}/api/rfp/${rfpId}/stream`);
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'agent_start') handlers.onAgentStart?.(data);
        else if (data.type === 'agent_progress') handlers.onAgentProgress?.(data);
        else if (data.type === 'clause_extracted') handlers.onClauseExtracted?.(data.clause);
        else if (data.type === 'rfp_complete') handlers.onRfpComplete?.(data);
        else if (data.type === 'error') handlers.onError?.(data.message);
        else if (data.type === 'done') { handlers.onDone?.(); eventSource.close(); }
    };
    eventSource.onerror = () => { handlers.onError?.('Connection lost'); eventSource.close(); };
    return eventSource;
}

export async function getRfpClauses(rfpId) {
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/clauses`);
    return res.json();
}

export async function uploadVendors(rfpId, files) {
    const formData = new FormData();
    const fileArray = Array.isArray(files) ? files : [files];
    fileArray.forEach(file => {
        formData.append('vendor_files', file, file.name.replace(/\.(pdf|txt)$/i, ext => ext.toLowerCase()));
    });
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/vendors/upload`, { method: 'POST', body: formData });
    if (!res.ok) throw new Error('Upload failed');
    return res.json();
}

export function streamVendorProgress(rfpId, handlers) {
    const eventSource = new EventSource(`${API_BASE}/api/rfp/${rfpId}/vendors/stream`);
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'agent_progress') handlers.onAgentProgress?.(data);
        else if (data.type === 'vendor_parsing') handlers.onVendorParsing?.(data);
        else if (data.type === 'vendor_complete') handlers.onVendorComplete?.(data);
        else if (data.type === 'compliance_update') handlers.onComplianceUpdate?.(data);
        else if (data.type === 'score_update') handlers.onScoreUpdate?.(data);
        else if (data.type === 'error') handlers.onError?.(data.message);
        else if (data.type === 'done') { handlers.onDone?.(); eventSource.close(); }
    };
    eventSource.onerror = () => { handlers.onError?.('Connection lost'); eventSource.close(); };
    return eventSource;
}

export async function getSessionResults(rfpId) {
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/results`);
    return res.json();
}

export async function generateReport(rfpId) {
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/report`, { method: 'POST' });
    return res.json();
}
