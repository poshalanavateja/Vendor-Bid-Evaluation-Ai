import { useState } from 'react';
import { Download } from 'lucide-react';
import { generateReport } from '../api/client';

export function ReportPage({ session, onUpdate }) {
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const report = session.report_markdown?.replace(/^\*\*Status:\*\* GENERATING_REPORT\s*$/m, '');

    async function create() {
        setBusy(true);
        setError('');
        try {
            const result = await generateReport(session.rfp_id);
            if (!result.report_markdown) throw new Error(result.detail || 'No report returned.');
            onUpdate();
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    function download() {
        const link = document.createElement('a');
        link.href = URL.createObjectURL(new Blob([report], { type: 'text/markdown' }));
        link.download = 'BidPilot-' + session.rfp_id + '.md';
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    return <section>
        <div className="title-row">
            <h1>Evaluation report</h1>
            {report ? <button className="primary" onClick={download}><Download size={17} />Download .md</button>
                : <button className="primary" disabled={busy} onClick={create}>{busy ? 'Generating…' : 'Generate report'}</button>}
        </div>
        {error && <p role="alert">{error}</p>}
        {report ? <article className="report-sheet">
            {report.split('\n').map((line, i) => {
                if (!line.trim() || line.startsWith('---') || line.startsWith('# ')) return null;
                if (line.startsWith('##')) return <h2 key={i}>{line.replace(/^#+ /, '')}</h2>;
                return <p key={i}>{line.replace(/^- /, '• ').split('**').map((part, j) =>
                    j % 2 ? <strong key={j}>{part}</strong> : part)}</p>;
            })}
        </article> : <p>Generate a summary of the rankings, evidence and risks for this review.</p>}
    </section>;
}
