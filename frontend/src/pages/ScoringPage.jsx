import { Link } from 'react-router-dom';
import { ArrowRight, FileDown } from 'lucide-react';

export function ScoringPage({ session }) {
    const id = session.rfp_id;
    const vendors = Object.entries(session?.vendor_scores || {}).map(([vendorId, score]) => ({
        id: vendorId,
        name: session.vendor_profiles?.[vendorId]?.company_name || vendorId,
        score: score.final_adjusted_score,
        gate: score.is_disqualified ? 2 : score.requires_review ? 1 : 0,
        mandatoryRate: score.mandatory_compliance_rate,
        mandatoryPassed: score.mandatory_passed,
        mandatoryTotal: score.mandatory_total,
    })).sort((a, b) => {
        return a.gate - b.gate || (a.gate ? b.mandatoryRate - a.mandatoryRate : 0) || b.score - a.score;
    });

    const leader = vendors[0];
    return (
        <section>
            <div className="title-row">
                <h1>Vendor results</h1>
                <Link className="primary" to={`/rfp/${id}/report`}><FileDown size={17} />Report</Link>
            </div>
            <div className="spotlight">
                <div>
                    <small>{session.status === 'demo_complete' && 'Sample · '}Highest ranked</small>
                    <h2>{leader.name}</h2>
                    <p>{leader.gate ? 'No bid was confirmed to meet every mandatory requirement.' : 'All mandatory requirements were met.'}</p>
                </div>
                <div className="metric">{leader.mandatoryPassed}<span> / {leader.mandatoryTotal}</span><small>Mandatory checks met</small></div>
            </div>
            <div className="title-row"><h2>Ranking</h2><Link className="link" to={`/rfp/${id}/matrix`}>Compare evidence <ArrowRight size={16} /></Link></div>
            <p>Mandatory checks take priority over the adjusted score.</p>
            <ol className="ranking">
                {vendors.map((vendor, index) => (
                    <li key={vendor.id}>
                        <span>{index + 1}</span>
                        <div><strong>{vendor.name}</strong><small>{['Mandatory checks passed', 'Needs review', 'Mandatory checks failed'][vendor.gate]}</small></div>
                        <div className="meter"><progress value={vendor.mandatoryPassed} max={vendor.mandatoryTotal || 1} />
                            <small>{vendor.mandatoryPassed} / {vendor.mandatoryTotal} mandatory</small></div>
                        <div><strong>{Math.round(vendor.score * 100)}%</strong><small>Adjusted</small></div>
                    </li>
                ))}
            </ol>
        </section>
    );
}
