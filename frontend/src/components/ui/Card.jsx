import { cn } from '../../lib/utils';

export function Card({ children, className, ...props }) {
    return <div className={cn("bg-white border border-slate-200 rounded-xl shadow-sm", className)} {...props}>{children}</div>;
}

export function CardHeader({ children, className, ...props }) {
    return <div className={cn("px-5 py-4 border-b border-slate-200", className)} {...props}>{children}</div>;
}

export function CardTitle({ children, className, ...props }) {
    return <h3 className={cn("text-base font-semibold text-slate-900", className)} {...props}>{children}</h3>;
}

export function CardContent({ children, className, ...props }) {
    return <div className={cn("p-5", className)} {...props}>{children}</div>;
}
