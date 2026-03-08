import { cn } from '../../lib/utils';

export function Input({ className, ...props }) {
    return <input className={cn("w-full h-10 px-3 text-sm bg-white border border-slate-300 rounded-lg text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 disabled:opacity-50 disabled:bg-slate-50", className)} {...props} />;
}

export function Label({ children, className, required, ...props }) {
    return <label className={cn("block text-sm font-medium text-slate-700 mb-1.5", className)} {...props}>{children}{required && <span className="text-red-500 ml-0.5">*</span>}</label>;
}
