import { Search, Bell, ChevronDown, Globe } from 'lucide-react';

export function Header({ title, subtitle }) {
    return (
        <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-6 sticky top-0 z-40">
            {/* Left - Title */}
            <div>
                <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
                {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
            </div>

            {/* Right - Actions */}
            <div className="flex items-center gap-3">
                {/* Search */}
                <div className="relative hidden md:block">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input
                        type="text"
                        placeholder="Search here..."
                        className="w-60 h-9 pl-9 pr-4 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500"
                    />
                </div>

                {/* Language */}
                <button className="flex items-center gap-1 h-9 px-3 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">
                    <Globe className="w-4 h-4" />
                    <span>EN</span>
                    <ChevronDown className="w-3 h-3" />
                </button>

                {/* Notifications */}
                <button className="relative w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg">
                    <Bell className="w-5 h-5" />
                    <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
                </button>

                {/* User */}
                <div className="flex items-center gap-2 pl-3 border-l border-slate-200">
                    <div className="w-8 h-8 bg-violet-100 rounded-full flex items-center justify-center text-violet-600 font-semibold text-sm">
                        M
                    </div>
                    <div className="hidden sm:block text-right">
                        <p className="text-sm font-medium text-slate-900">Admin</p>
                        <p className="text-xs text-slate-500">Officer</p>
                    </div>
                </div>
            </div>
        </header>
    );
}
