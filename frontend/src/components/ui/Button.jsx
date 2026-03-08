import { cn } from '../../lib/utils';

export function Button({ children, variant = 'primary', size = 'default', className, ...props }) {
    const base = "inline-flex items-center justify-center gap-2 font-medium rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer";
    const variants = {
        primary: "bg-indigo-600 text-white hover:bg-indigo-700",
        secondary: "bg-white text-slate-700 border border-slate-300 hover:bg-slate-50",
        ghost: "bg-transparent text-slate-600 hover:bg-slate-100",
        danger: "bg-red-600 text-white hover:bg-red-700",
    };
    const sizes = { sm: "h-8 px-3 text-sm", default: "h-10 px-4 text-sm", lg: "h-11 px-5 text-base" };
    return <button className={cn(base, variants[variant], sizes[size], className)} {...props}>{children}</button>;
}
