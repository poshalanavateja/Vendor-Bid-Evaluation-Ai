import { useState, useRef } from 'react';
import { X } from 'lucide-react';

const labels = {
    COMPLIANT: ['✓', 'Met'],
    PARTIAL: ['◐', 'Partial'],
    NON_COMPLIANT: ['×', 'Failed'],
    UNABLE_TO_DETERMINE: ['?', 'Unclear'],
};

export function EvaluationMatrixPage({ session }) {
    const [search, setSearch] = useState('');
    const [detail, setDetail] = useState(null);
    const dialog = useRef(null);
    const vendors = Object.keys(session.vendor_scores);
    const name = id => session.vendor_profiles[id]?.company_name || id;
    const rows = session.clauses.filter(c => (c.clause_id + ' ' + c.text).toLowerCase().includes(search.trim().toLowerCase()));
    const cells = new Map(session.evaluations.map(e => [JSON.stringify([e.vendor_id, e.clause_id]), e]));

    return <section>
        <div className="title-row"><h1>Bid comparison</h1>
            <input type="search" placeholder="Find a requirement" aria-label="Find a requirement" value={search} onChange={e => setSearch(e.target.value)} />
        </div>
        <div className="legend">Select a mark to see the evidence.
            {Object.entries(labels).map(([key,[symbol,label]]) => <span key={key}><b data-status={key}>{symbol}</b> {label}</span>)}
        </div>
        <div className="grid-scroll">
            <table>
                <thead><tr><th>Requirements ({rows.length})</th>{vendors.map(v => <th key={v}>{name(v)}</th>)}</tr></thead>
                <tbody>{rows.map(c => <tr key={c.clause_id}>
                    <th scope="row"><small>{c.clause_id} · {c.severity}</small>{c.text}</th>
                    {vendors.map(v => {
                        const entry = cells.get(JSON.stringify([v, c.clause_id]));
                        const [symbol,label] = labels[entry?.status] || ['–','No assessment'];
                        return <td key={v}><button disabled={!entry} aria-label={[name(v), c.clause_id, label].join(', ')}
                            data-status={entry?.status} onClick={() => {
                                setDetail({ entry, vendor: name(v), clause: c, label });
                                dialog.current.showModal();
                            }}>{symbol}</button></td>;
                    })}
                </tr>)}</tbody>
            </table>
            {!rows.length && <p>No matching requirements.</p>}
        </div>
        <dialog ref={dialog}>
            <button aria-label="Close" onClick={() => dialog.current.close()}><X /></button>
            {detail && <>
                <small>{detail.clause.clause_id} · {detail.label}</small>
                <h2>{detail.vendor}</h2><p>{detail.clause.text}</p>
                <h3>Bid evidence</h3><p>{detail.entry.evidence || 'No supporting passage found.'}</p>
                <small>{detail.entry.evidence_location}</small>
                <h3>Assessment</h3><p>{detail.entry.reasoning}</p>
            </>}
        </dialog>
    </section>;
}
