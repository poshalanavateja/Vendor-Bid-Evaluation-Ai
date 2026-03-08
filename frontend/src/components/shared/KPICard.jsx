import { TrendingUp, TrendingDown } from 'lucide-react';
import { cn } from '../../lib/utils';

export function KPICard({ title, value, change, changeLabel = 'vs Prev. Month', icon: Icon }) {
    const isPositive = change >= 0;

    return (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                    {Icon && (
                        <div className="w-10 h-10 bg-violet-50 rounded-lg flex items-center justify-center">
                            <Icon className="w-5 h-5 text-violet-600" />
                        </div>
                    )}
                    <div>
                        <p className="text-sm text-slate-500 mb-1">{title}</p>
                        <p className="text-2xl font-bold text-slate-900">{value}</p>
                    </div>
                </div>

                {change !== undefined && (
                    <div className={cn(
                        "flex items-center gap-1 px-2 py-1 rounded text-xs font-medium",
                        isPositive ? "bg-emerald-50 text-emerald-600" : "bg-red-50 text-red-600"
                    )}>
                        {isPositive ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                        <span>{isPositive ? '+' : ''}{change}%</span>
                    </div>
                )}
            </div>

            {change !== undefined && (
                <p className="text-xs text-slate-400 mt-3">{changeLabel}</p>
            )}
        </div>
    );
}
