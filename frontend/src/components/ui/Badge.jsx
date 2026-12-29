import { cn } from '../../lib/utils';

export function Badge({ children, variant = 'neutral', className, ...props }) {
    const variants = {
        success: "bg-emerald-50 text-emerald-700 border-emerald-200",
        warning: "bg-amber-50 text-amber-700 border-amber-200",
        danger: "bg-red-50 text-red-700 border-red-200",
        info: "bg-blue-50 text-blue-700 border-blue-200",
        neutral: "bg-slate-100 text-slate-600 border-slate-200",
        primary: "bg-indigo-50 text-indigo-700 border-indigo-200",
    };
    return <span className={cn("inline-flex items-center h-6 px-2 rounded border text-xs font-medium", variants[variant], className)} {...props}>{children}</span>;
}
