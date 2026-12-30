import sample from '../data/demoReview.json';

const portfolioDemo = import.meta.env.VITE_PORTFOLIO_DEMO === 'true';
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

async function fetchAfterWake(url) {
    let lastError;
    for (let attempt = 0; attempt < 9; attempt++) {
        try {
            const response = await fetch(url);
            if (response.ok && response.headers.get('content-type')?.includes('application/json')) return response;
            if (!response.ok && response.status < 500) return response;
            lastError = new Error(`Backend is starting (${response.status})`);
        } catch (error) {
            lastError = error;
        }
        if (attempt < 8) await new Promise(resolve => setTimeout(resolve, Math.min(1000 * 2 ** attempt, 10000)));
    }
    throw lastError;
}

export async function checkHealth() {
    if (portfolioDemo) return { status: 'sample', ai_provider: 'sample data' };
    const res = await fetch(`${API_BASE}/api/health`);
    return res.json();
}

export async function getRecentRfps() {
    if (portfolioDemo) return [{
        rfp_id: sample.rfp_id, project_id: sample.project_id,
        name: 'Sample government IT services RFP', status: sample.status,
        vendor_count: Object.keys(sample.vendor_scores).length,
        clauses_count: sample.clauses.length, evaluation_count: sample.evaluations.length,
        has_report: true, created_at: '2026-01-01T00:00:00Z'
    }];
    const res = await fetchAfterWake(`${API_BASE}/api/rfps`);
    if (!res.ok) throw new Error('Could not load saved reviews');
    return res.json();
}

export async function getProjects() {
    if (portfolioDemo) return [{ id: sample.project_id, name: 'Sample evaluation' }];
    const res = await fetchAfterWake(`${API_BASE}/api/projects`);
    if (!res.ok) throw new Error('Could not load projects');
    return res.json();
}

export async function createProject(name) {
    if (portfolioDemo) throw new Error('Creating projects is available in the local application.');
    const res = await fetch(`${API_BASE}/api/projects`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name })
    });
    if (!res.ok) throw new Error('Could not create project');
    return res.json();
}

// 🎯 DEMO - Load pre-processed sample data instantly
export async function loadDemoData() {
    if (portfolioDemo) return { rfp_id: sample.rfp_id };
    const res = await fetch(`${API_BASE}/api/demo/load`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to load demo');
    return res.json();
}

export async function uploadRfp(file, projectId) {
    if (portfolioDemo) throw new Error('File evaluation is available in the local application.');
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
    if (portfolioDemo) {
        if (rfpId !== sample.rfp_id) throw new Error('Sample review not found.');
        return sample;
    }
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/results`);
    return res.json();
}

export async function generateReport(rfpId) {
    if (portfolioDemo) return { rfp_id: sample.rfp_id, report_markdown: sample.report_markdown };
    const res = await fetch(`${API_BASE}/api/rfp/${rfpId}/report`, { method: 'POST' });
    return res.json();
}
