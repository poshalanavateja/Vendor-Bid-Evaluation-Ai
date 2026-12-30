import { createElement, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Check, FileText, ListChecks, Loader2, Plus, Upload, X, Landmark, Building2, ChartNoAxesColumn } from 'lucide-react';

import { getSessionResults, loadDemoData, uploadRfp, uploadVendors } from '../api/client';

function DocumentPicker({ id, title, hint, files, multiple, disabled, onChange, onError, summary }) {
    const input = useRef(null);
    const [dragging, setDragging] = useState(false);

    function addFiles(incoming) {
        if (disabled || !incoming.length) return;
        if ((!multiple && incoming.length > 1) || incoming.some(file => !/\.(pdf|txt)$/i.test(file.name))) {
            onError(multiple ? 'Choose PDF or TXT files.' : 'Choose one PDF or TXT file.');
            return;
        }
        const selected = multiple ? [...files, ...incoming] : incoming;
        onChange(selected.filter((file, index) => selected.findIndex(
            other => other.name === file.name && other.size === file.size && other.lastModified === file.lastModified
        ) === index));
        onError('');
    }

    return (
        <section className="bid-picker" data-multiple={multiple || false} aria-labelledby={id}>
            <div className="bid-picker-heading">
                <div className="paper" aria-hidden="true"><i /><i /><b>{multiple ? <Building2 /> : <Landmark />}</b></div>
                <div><h2 id={id}>{title}</h2><p>{hint}</p></div>
            </div>
            <input ref={input} type="file" accept=".pdf,.txt" multiple={multiple} hidden disabled={disabled}
                onChange={event => {
                    addFiles(Array.from(event.target.files));
                    event.target.value = '';
                }} />
            {summary ? <p className="bid-uploaded"><Check size={18} />{summary}</p> : (
                <button type="button" className="bid-drop" data-dragging={dragging} disabled={disabled}
                    onClick={() => input.current.click()}
                    onDragOver={event => { event.preventDefault(); if (!disabled) setDragging(true); }}
                    onDragLeave={() => setDragging(false)}
                    onDrop={event => {
                        event.preventDefault();
                        setDragging(false);
                        addFiles(Array.from(event.dataTransfer.files));
                    }}>
                    {files.length ? <Plus size={17} /> : <Upload size={17} />}
                    {files.length ? (multiple ? 'Add more bids' : 'Change document') : multiple ? 'Choose bids' : 'Choose document'}
                    {!files.length && <span>or drop here</span>}
                </button>
            )}
            {files.length > 0 && !summary && (
                <ul className="bid-file-list" aria-label={title + ' selected'}>
                    {files.map((file, index) => (
                        <li key={index}><span title={file.name}>{file.name}</span>
                            <button type="button" disabled={disabled} aria-label={`Remove ${file.name}`}
                                onClick={() => onChange(files.filter((_, i) => i !== index))}><X size={15} /></button>
                        </li>
                    ))}
                </ul>
            )}
        </section>
    );
}

const steps = [
    { label: 'Read requirements', icon: FileText },
    { label: 'Match bid evidence', icon: ListChecks },
    { label: 'Rank vendors', icon: ChartNoAxesColumn },
];

export function RfpUploadPage({ initialId, projectId, onComplete, onReset }) {
    const portfolioDemo = import.meta.env.VITE_PORTFOLIO_DEMO === 'true' && window.location.hostname.endsWith('github.io');
    const navigate = useNavigate();
    const [id, setId] = useState(initialId);
    const [government, setGovernment] = useState([]);
    const [bids, setBids] = useState([]);
    const [session, setSession] = useState(null);
    const [phase, setPhase] = useState(() => id ? 'restore' : 'idle');
    const [error, setError] = useState('');
    const [submittedIds, setSubmittedIds] = useState([]);
    const busy = phase !== 'idle';
    const rulesReady = session?.rfp_complete;
    const scoreCount = Object.keys(session?.vendor_scores || {}).length;
    const hasResults = session?.processing_complete && scoreCount > 0;

    useEffect(() => {
        if (!id || !['restore', 'rules', 'review'].includes(phase)) return;
        let active = true;
        let timer;
        async function refresh() {
            try {
                const result = await getSessionResults(id);
                if (!active) return;
                if (!result.rfp_id) {
                    localStorage.removeItem('activeRfpId');
                    setId(null);
                    setPhase('idle');
                    return;
                }
                setSession(result);
                if (result.status === 'error') throw new Error('The government document could not be read. Try a different file.');
                if (phase === 'rules' && result.rfp_complete) {
                    setPhase('send-bids');
                    return;
                }
                if (phase === 'review' && result.processing_complete) {
                    const missing = submittedIds.filter(vendor => !result.vendor_scores?.[vendor]);
                    if (missing.length) setError(`${missing.length} bid(s) could not be scored. You can compare the available results or start a new review.`);
                    onComplete(id);
                    setBids([]);
                    setPhase('idle');
                    return;
                }
                if (phase === 'restore' && result.rfp_complete && result.status !== 'processing_vendors') {
                    setPhase('idle');
                    return;
                }
                timer = window.setTimeout(refresh, 1700);
            } catch (err) {
                if (active) {
                    setError(err.message);
                    setPhase('idle');
                }
            }
        }
        void refresh();
        return () => { active = false; window.clearTimeout(timer); };
    }, [id, phase, submittedIds, onComplete]);

    useEffect(() => {
        if (phase !== 'send-bids') return;
        let active = true;
        uploadVendors(id, bids).then(result => {
            if (!active) return;
            setSubmittedIds(result.vendor_ids);
            setPhase('review');
        }).catch(() => {
            if (!active) return;
            setError('Could not upload the vendor bids. Try comparing again.');
            setPhase('idle');
        });
        return () => { active = false; };
    }, [bids, id, phase]);

    async function compare() {
        if (busy || !bids.length || (!government.length && !rulesReady)) return;
        setError('');
        if (rulesReady) {
            setPhase('send-bids');
            return;
        }
        setPhase('upload');
        try {
            const result = await uploadRfp(government[0], projectId);
            localStorage.setItem('activeRfpId', result.rfp_id);
            setId(result.rfp_id);
            setPhase('rules');
        } catch {
            setError('Could not upload the government document. Check your connection and try again.');
            setPhase('idle');
        }
    }

    async function openSample() {
        setError('');
        setPhase('sample');
        try {
            const result = await loadDemoData();
            setPhase('idle');
            navigate(`/rfp/${result.rfp_id}/scores`);
        } catch {
            setError('Could not open the sample review. Try again.');
            setPhase('idle');
        }
    }

    function reset() {
        localStorage.removeItem('activeRfpId');
        onReset();
        navigate('/rfp', { replace: true });
        setSession(null);
        setId(null);
        setGovernment([]);
        setBids([]);
        setSubmittedIds([]);
        setError('');
    }

    const currentStep = hasResults && !busy ? 3 : phase === 'review' && scoreCount > 0 && scoreCount >= submittedIds.length ? 2
        : phase === 'review' || phase === 'send-bids' ? 1 : busy && phase !== 'sample' ? 0 : -1;
    const vendorStatuses = Object.values(session?.vendor_statuses || {});
    const reviewedCount = vendorStatuses.filter(value => value === 'complete' || value === 'error').length;
    const reviewProgress = vendorStatuses.length ? ` (${reviewedCount}/${vendorStatuses.length} reviewed)` : '';
    const status = {
        restore: session?.status === 'processing_vendors'
            ? `Matching bids to requirements…${reviewProgress}`
            : session?.progress_message || 'Restoring review…',
        upload: 'Uploading requirements…',
        rules: session?.progress_message || 'Reading requirements…',
        'send-bids': 'Uploading bids…',
        review: currentStep === 2 ? 'Ranking vendors…' : `Matching bids to requirements…${reviewProgress}`,
        sample: 'Opening sample review…',
    }[phase];

    return (
        <>
            <div className="bid-workspace view">
                <section className="bid-hero" aria-labelledby="review-title">
                    <div className="bid-hero-copy">
                        <h1 id="review-title">{hasResults ? 'Review complete' : busy ? 'Reviewing documents' : 'Compare vendor bids'}</h1>
                        <p>{hasResults ? 'Open results to see how each bid matches the requirements.' : 'Add the government requirements and one file per vendor.'}</p>
                    </div>
                    <ol className="bid-diagram" aria-label="How the review works">
                        {steps.map(({ label, icon: Icon }, index) => (
                            <li key={label} data-state={index === currentStep ? 'active' : index < currentStep ? 'done' : 'waiting'}
                                aria-current={index === currentStep ? 'step' : undefined}>
                                <span className="bid-diagram-node">{createElement(Icon, { size: 22 })}</span>
                                <span>{label}</span>
                            </li>
                        ))}
                    </ol>
                </section>
                {portfolioDemo && <p className="portfolio-demo-note">Choose a government document and vendor bids to see the upload flow. Files stay in your browser in this preview; evaluation needs a hosted backend. Explore the sample results below.</p>}
                <div className="bid-documents">
                    <DocumentPicker id="government-document" title="Government requirements" hint="Single file"
                        files={government} disabled={!portfolioDemo && (busy || rulesReady)} onChange={setGovernment} onError={setError}
                        summary={!portfolioDemo && rulesReady ? `${session.clauses?.length || 0} requirements extracted` : ''} />
                    <DocumentPicker id="vendor-documents" title="Vendor bids" hint="Multiple files" multiple
                        files={bids} disabled={!portfolioDemo && (busy || hasResults)} onChange={setBids} onError={setError}
                        summary={!portfolioDemo && hasResults && !bids.length ? `${scoreCount} bids scored` : ''} />
                </div>
                {error && <p className="bid-error" role="alert">{error}</p>}
                {portfolioDemo ? <div className="bid-actions"><p>Sample RFP · 3 vendors · 10 requirements</p><Link className="primary" to="/rfp/demo_portfolio/scores">Explore sample results <ArrowRight size={16} /></Link></div> : <div className="bid-actions">
                    <p role="status">{status ? <><Loader2 className="spin" size={15} />{status}</> : 'PDF or TXT files'}</p>
                    <div>
                        {!id && !busy && !government.length && !bids.length &&
                            <button className="link" type="button" onClick={openSample}>Try sample review</button>}
                        {id && !busy && <button className="link" type="button" onClick={reset}>Start new review</button>}
                        {hasResults && !busy ? <Link className="primary" to={`/rfp/${id}/scores`}>View results <ArrowRight size={16} /></Link> :
                            <button className="primary" disabled={busy || !bids.length || (!government.length && !rulesReady)}
                                type="button" onClick={compare}>Compare bids <ArrowRight size={16} /></button>}
                    </div>
                </div>}
            </div>
        </>
    );
}
