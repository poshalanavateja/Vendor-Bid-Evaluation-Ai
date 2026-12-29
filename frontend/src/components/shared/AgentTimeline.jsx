import { Check, FileSearch, Sparkles, Users, Trophy, Loader2 } from 'lucide-react';

const ICONS = [FileSearch, Sparkles, Users, Trophy];

export function AgentTimeline({ active = 0, complete = false, compact = false }) {
    const steps = [
        { title: 'Read documents', text: 'Looking through the files' },
        { title: 'Find requirements', text: 'Turning rules into a checklist' },
        { title: 'Compare vendors', text: 'Matching evidence to each rule' },
        { title: 'Build recommendation', text: 'Preparing a clear decision' },
    ];
    return <div className={`agent-timeline ${compact ? 'compact' : ''}`}>
        {steps.map((step, index) => {
            const Icon = ICONS[index];
            const done = complete || index < active;
            const current = !complete && index === active;
            return <div className={`agent-step ${done ? 'done' : ''} ${current ? 'current' : ''}`} key={step.title}>
                <div className="agent-step-icon">{done ? <Check size={15} /> : current ? <Loader2 size={15} className="spin" /> : <Icon size={15} />}</div>
                <div className="agent-step-copy"><strong>{step.title}</strong><span>{step.text}</span></div>
                {index < steps.length - 1 && <div className="agent-connector" />}
            </div>;
        })}
    </div>;
}
