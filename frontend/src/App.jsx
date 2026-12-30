import { createElement, useCallback, useEffect, useRef, useState } from 'react';
import { Link, Navigate, Route, Routes, useLocation, useMatch, useNavigate } from 'react-router-dom';
import { ArrowLeft, BarChart3, Columns3, FileDown, Files, FolderOpen, FolderPlus, History, LogOut } from 'lucide-react';
import { createProject, getProjects, getRecentRfps, getSessionResults } from './api/client';
import { RfpUploadPage } from './pages/RfpUploadPage';
import { ScoringPage } from './pages/ScoringPage';
import { EvaluationMatrixPage } from './pages/EvaluationMatrixPage';
import { ReportPage } from './pages/ReportPage';
import { AuditPage } from './pages/AuditPage';
import { ClauseViewPage } from './pages/ClauseViewPage';

const pages = [
    ['documents', 'Documents', Files],
    ['scores', 'Results', BarChart3],
    ['matrix', 'Comparison', Columns3],
    ['report', 'Report', FileDown],
];
const portfolioDemo = import.meta.env.VITE_PORTFOLIO_DEMO === 'true' && window.location.hostname.endsWith('github.io');

function App() {
    const match = useMatch('/rfp/:rfpId/:page');
    const projectMatch = useMatch('/projects/:projectId');
    const { pathname } = useLocation();
    const navigate = useNavigate();
    const home = pathname === '/projects' || pathname === '/';
    const routeId = match?.params.rfpId === 'current' ? null : match?.params.rfpId;
    const page = match?.params.page || 'documents';
    const documents = home || !!projectMatch || page === 'documents' || page === 'vendors';
    const [selected, setSelected] = useState(() => localStorage.getItem('lastReview'));
    const [recent, setRecent] = useState([]);
    const [projects, setProjects] = useState([]);
    const [loadingProjects, setLoadingProjects] = useState(true);
    const [projectId, setProjectId] = useState(() => projectMatch?.params.projectId || localStorage.getItem('selectedProject'));
    const [projectName, setProjectName] = useState('');
    const [creatingProject, setCreatingProject] = useState(false);
    const projectDialog = useRef(null);
    const [savingProject, setSavingProject] = useState(false);
    useEffect(() => {
        if (creatingProject) projectDialog.current?.showModal();
        else projectDialog.current?.close();
    }, [creatingProject]);
    const [projectError, setProjectError] = useState('');
    const [historyError, setHistoryError] = useState(false);
    const [uploadId, setUploadId] = useState(() => page === 'vendors' ? routeId : localStorage.getItem('activeRfpId'));
    const [session, setSession] = useState(null);
    const [error, setError] = useState('');
    const [revision, setRevision] = useState(0);
    const id = routeId || selected || recent.find(item => item.evaluation_count)?.rfp_id;
    const base = '/rfp/' + (id || 'current');

    const remember = useCallback(value => {
        setSelected(value);
        localStorage.setItem('lastReview', value);
    }, []);

    useEffect(() => {
        let active = true;
        getRecentRfps().then(items => {
            if (!active) return;
            setHistoryError(!Array.isArray(items));
            if (Array.isArray(items)) setRecent(items);
        }).catch(() => { if (active) setHistoryError(true); });
        return () => { active = false; };
    }, [pathname, revision, selected]);

    useEffect(() => {
        let active = true;
        setLoadingProjects(true);
        getProjects().then(items => {
            if (!active) return;
            setProjects(items);
            setProjectError('');
        }).catch(() => {
            if (active) setProjectError('Could not load projects. Check the backend.');
        }).finally(() => {
            if (active) setLoadingProjects(false);
        });
        return () => { active = false; };
    }, [revision]);

    function chooseProject(value) {
        setProjectId(value);
        localStorage.setItem('selectedProject', value);
        setUploadId(null);
        localStorage.removeItem('activeRfpId');
        navigate('/projects/' + value);
    }

    async function addProject(event) {
        event.preventDefault();
        if (savingProject) return;
        setSavingProject(true);
        try {
            const item = await createProject(projectName.trim());
            setProjects(items => [item, ...items]);
            setProjectName('');
            setCreatingProject(false);
            setProjectError('');
            chooseProject(item.id);
        } catch (err) { setProjectError(err.message); }
        finally { setSavingProject(false); }
    }

    useEffect(() => {
        if (routeId && !documents) remember(routeId);
        window.scrollTo(0, 0);
    }, [routeId, documents, pathname, remember]);

    useEffect(() => {
        if (!id || documents) return;
        let active = true;
        let timer;
        async function load() {
            try {
                const result = await getSessionResults(id);
                if (!active) return;
                if (!result.rfp_id) throw new Error('This review is no longer on the server. Choose another review or upload the files again.');
                setSession(result);
                setError('');
                if (['processing_vendors', 'parsing_rfp'].includes(result.status)) {
                    timer = setTimeout(load, 3000);
                }
            } catch (err) {
                if (active) setError(err.message);
            }
        }
        load();
        return () => { active = false; clearTimeout(timer); };
    }, [id, documents, revision]);

    useEffect(() => {
        if (!routeId && !documents && id) navigate(base + '/' + page, { replace: true });
    }, [routeId, documents, id, base, page, navigate]);

    function openReview(value) {
        setError('');
        const item = recent.find(review => review.rfp_id === value);
        if (item?.project_id) {
            setProjectId(item.project_id);
            localStorage.setItem('selectedProject', item.project_id);
        }
        if (item && !item.evaluation_count && item.status !== 'processing_vendors') {
            setUploadId(value);
            localStorage.setItem('activeRfpId', value);
            navigate('/rfp/' + value + '/vendors');
        } else {
            navigate('/rfp/' + value + '/scores');
        }
    }

    const current = session?.rfp_id === id ? session : null;
    const ready = current?.processing_complete && Object.keys(current.vendor_scores || {}).length > 0;
    const reportName = recent.find(item => item.rfp_id === id)?.name || (id?.startsWith('demo_') ? 'Sample review' : 'Current review');
    const currentProjectId = projectMatch?.params.projectId || projectId;
    const activeProject = projects.find(item => item.id === currentProjectId);
    const projectReviews = recent.filter(item => item.project_id === currentProjectId);
    const reports = projectReviews.filter(item => item.has_report || (session?.rfp_id === item.rfp_id && session.report_markdown));
    const destination = key => key === 'documents' ? '/projects/' + (currentProjectId || '')
        : key === 'report' && documents && reports.length ? '/rfp/' + reports[0].rfp_id + '/report' : base + '/' + key;
    const activePage = documents ? 'documents' : ['clauses', 'audit'].includes(page) ? 'matrix' : page;

    return (
        <div className="studio">
            <header className="mast">
                <div className="frame mast-inner">
                    <Link to="/projects" className="wordmark"><i aria-hidden="true" />BidPilot</Link>
                    {!home && <nav aria-label="Workspace">
                        {pages.map(([key, label, Icon]) => (
                            <Link key={key} to={destination(key)} aria-current={activePage === key ? 'page' : undefined}>
                                {createElement(Icon, { size: 17 })}{label}
                                {key === 'report' && reports.length > 0 && <span className="report-badge" aria-label={reports.length + ' generated reports'}><i aria-hidden="true" />R{reports.length}</span>}
                            </Link>
                        ))}
                    </nav>}
                    <details className="account">
                        <summary aria-label="Account menu">JB</summary>
                        <div><strong>Jordan Bellways</strong>
                            <button onClick={() => {
                                localStorage.removeItem('activeRfpId');
                                localStorage.removeItem('lastReview');
                                window.location.assign('/projects');
                            }}><LogOut size={15} /> Sign out</button>
                        </div>
                    </details>
                </div>
            </header>
            <main className="frame">
                <div className="context-line">
                    {home ? <span>Home / Projects</span> : documents && activeProject ?
                        <div className="project-page-heading">
                            <Link className="back-projects" to="/projects"><ArrowLeft size={17} />Back to projects</Link>
                            <h1>{activeProject.name}</h1>
                        </div> :
                        <div className="project-page-heading">
                            <Link className="back-projects" to="/projects"><ArrowLeft size={17} />Back to projects</Link>
                            <span>{reportName}</span>
                        </div>}
                    {!home && <label><History size={16} /> Saved reviews
                        <select aria-label="Saved reviews" value="" onChange={event => openReview(event.target.value)}>
                            <option value="" disabled>{historyError ? 'History unavailable' : projectReviews.length ? 'Choose a review' : 'No reviews yet'}</option>
                            {projectReviews.map(item => <option key={item.rfp_id} value={item.rfp_id}>
                                {projects.find(project => project.id === item.project_id)?.name || 'Earlier evaluations'} · {item.name} · {item.vendor_count} bids
                            </option>)}
                        </select>
                    </label>}
                </div>
                <div className={home ? 'home-pane' : 'workspace-pane'} hidden={!documents}>
                    {home ? <section className="project-home">
                        <div className="home-heading"><div><small>YOUR WORKSPACE</small><h1>Projects</h1><p>Open a project to review bids or start a new evaluation.</p></div><FolderOpen size={52} /></div>
                        <div className="project-list-heading">
                            <h2>Your projects</h2>
                            {portfolioDemo ? <a className="project-add" href="https://poshalanavateja-bidpilot-app-cr0k.onrender.com/projects">
                                <span className="create-project-icon"><FolderPlus size={20} strokeWidth={1.9} /></span>Create project
                            </a> : <button type="button" className="project-add" aria-haspopup="dialog" onClick={() => { setProjectError(''); setCreatingProject(true); }}>
                                <span className="create-project-icon"><FolderPlus size={20} strokeWidth={1.9} /></span>Create project
                            </button>}
                        </div>
                        <dialog ref={projectDialog} className="project-dialog" aria-labelledby="create-project-title"
                            onCancel={event => { event.preventDefault(); if (!savingProject) setCreatingProject(false); }}>
                        <form onSubmit={addProject} className="project-create">
                            <span className="project-form-icon"><FolderPlus size={29} /></span>
                            <h2 id="create-project-title">Create a project</h2>
                            <p>Give this evaluation a name to keep its bids and reports together.</p>
                            <label htmlFor="new-project">Project name</label>
                            <input id="new-project" autoFocus placeholder="e.g. Highway maintenance" maxLength={100} required disabled={savingProject} value={projectName} onChange={event => setProjectName(event.target.value)} />
                            {projectError && <p role="alert">{projectError}</p>}
                            <div className="project-form-actions">
                                <button type="button" className="link" disabled={savingProject} onClick={() => { setCreatingProject(false); setProjectName(''); }}>Cancel</button>
                                <button className="primary" disabled={savingProject || !projectName.trim()}>{savingProject ? 'Creating…' : 'Create project'}</button>
                            </div>
                        </form>
                        </dialog>
                        <div className="project-grid">
                            {loadingProjects && <p role="status">Opening workspace… The free server may need a minute to start.</p>}
                            {projects.map(item => {
                                const count = recent.filter(review => review.project_id === item.id).length;
                                return <button key={item.id} onClick={() => chooseProject(item.id)}>
                                    <FolderOpen size={27} /><strong>{item.name}</strong><span>{count} {count === 1 ? 'review' : 'reviews'}</span>
                                </button>;
                            })}
                        </div>
                        {projectError && !creatingProject && <p role="alert">{projectError}</p>}
                    </section> : activeProject ? <>
                        <RfpUploadPage key={currentProjectId + (uploadId || 'draft')} projectId={currentProjectId} initialId={uploadId} onComplete={remember}
                            onReset={() => setUploadId(null)} />
                    </> : <p role="status">Opening project…</p>}
                </div>
                {!documents && (
                    <div key={pathname} className="view">
                        {error ? <div role="alert">{error} <button className="link" onClick={() => setRevision(n => n + 1)}>Retry</button></div>
                            : !id ? <Empty label={pages.find(([key]) => key === page)?.[1]} />
                            : !current ? <p role="status">Opening review…</p>
                            : !ready && !['clauses','audit'].includes(page) ? <Empty label="Review in progress" message={current.status === 'error' ? 'The review failed. Check the files and start again.' : 'Results will appear here when the bids have been scored.'} />
                            : <Routes>
                                <Route path=":rfpId/scores" element={<ScoringPage session={current} />} />
                                <Route path=":rfpId/matrix" element={<EvaluationMatrixPage session={current} />} />
                                <Route path=":rfpId/report" element={<ReportPage session={current} onUpdate={() => setRevision(n => n + 1)} />} />
                                <Route path=":rfpId/clauses" element={<ClauseViewPage />} />
                                <Route path=":rfpId/audit" element={<AuditPage />} />
                                <Route path="*" element={<Navigate to="/projects" replace />} />
                            </Routes>}
                    </div>
                )}
            </main>
        </div>
    );
}

function Empty({ label, message = 'Add a government document and vendor bids to begin.' }) {
    return <div className="empty"><Files size={36} /><h1>{label}</h1><p>{message}</p><Link className="primary" to="/projects">Open projects</Link></div>;
}

export default function Workspace() {
    return <Routes>
        <Route path="/projects" element={<App />} />
        <Route path="/projects/:projectId" element={<App />} />
        <Route path="/rfp" element={<Navigate to="/projects" replace />} />
        <Route path="/rfp/*" element={<App />} />
        <Route path="/scoring" element={<Navigate to="/rfp/current/scores" replace />} />
        <Route path="/evaluation" element={<Navigate to="/rfp/current/matrix" replace />} />
        <Route path="/audit" element={<Navigate to="/rfp/current/audit" replace />} />
        <Route path="*" element={<Navigate to="/projects" replace />} />
    </Routes>;
}
