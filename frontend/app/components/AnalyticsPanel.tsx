"use client";

import { useState, useEffect } from "react";
import {
  BarChart3,
  MessageSquare,
  Clock,
  ThumbsUp,
  ThumbsDown,
  AlertTriangle,
  CheckCircle,
  FileText,
  Database,
  Users,
  TrendingUp,
  RefreshCw,
} from "lucide-react";
import { API, Analytics } from "../config/api";

export default function AnalyticsPanel() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const res = await fetch(API.analytics);
      if (res.ok) {
        const data = await res.json();
        setAnalytics(data);
      }
    } catch {
      // silently fail
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
    const interval = setInterval(fetchAnalytics, 10000);
    return () => clearInterval(interval);
  }, []);

  if (loading && !analytics) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <RefreshCw size={24} className="text-indigo-400 animate-spin mx-auto mb-3" />
          <p className="text-sm text-slate-400">Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="flex items-center justify-center h-full">
        <p className="text-sm text-slate-500">Could not load analytics. Is the backend running?</p>
      </div>
    );
  }

  const statCards = [
    {
      label: "Total Queries",
      value: analytics.total_queries,
      icon: MessageSquare,
      color: "text-indigo-400",
      bg: "bg-indigo-500/10",
      border: "border-indigo-500/20",
    },
    {
      label: "Avg Response Time",
      value: `${analytics.avg_response_time}s`,
      icon: Clock,
      color: "text-emerald-400",
      bg: "bg-emerald-500/10",
      border: "border-emerald-500/20",
    },
    {
      label: "Deflection Rate",
      value: `${analytics.deflection_rate}%`,
      icon: CheckCircle,
      color: "text-blue-400",
      bg: "bg-blue-500/10",
      border: "border-blue-500/20",
    },
    {
      label: "Escalated",
      value: analytics.escalated,
      icon: AlertTriangle,
      color: "text-amber-400",
      bg: "bg-amber-500/10",
      border: "border-amber-500/20",
    },
    {
      label: "Satisfaction Rate",
      value: `${analytics.satisfaction_rate}%`,
      icon: ThumbsUp,
      color: "text-green-400",
      bg: "bg-green-500/10",
      border: "border-green-500/20",
    },
    {
      label: "Active Sessions",
      value: analytics.active_sessions,
      icon: Users,
      color: "text-purple-400",
      bg: "bg-purple-500/10",
      border: "border-purple-500/20",
    },
  ];

  const categoryData = Object.entries(analytics.queries_by_category).sort(
    (a, b) => b[1] - a[1]
  );

  const maxCategoryCount = categoryData.length > 0 ? categoryData[0][1] : 1;

  const categoryColors: Record<string, string> = {
    leave: "bg-blue-500",
    benefits: "bg-emerald-500",
    reimbursement: "bg-amber-500",
    compliance: "bg-red-500",
    onboarding: "bg-purple-500",
    payroll: "bg-cyan-500",
  };

  const totalFeedback = analytics.feedback_positive + analytics.feedback_negative;

  return (
    <div className="h-full overflow-y-auto p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <BarChart3 size={22} className="text-indigo-400" />
            Analytics Dashboard
          </h2>
          <p className="text-xs text-slate-500 mt-1">Real-time chatbot performance metrics</p>
        </div>
        <button
          onClick={fetchAnalytics}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800/60 hover:bg-slate-700/60 border border-slate-700/50 text-xs text-slate-400 hover:text-white transition-colors"
        >
          <RefreshCw size={12} />
          Refresh
        </button>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-3 mb-6">
        {statCards.map((stat) => (
          <div
            key={stat.label}
            className={`${stat.bg} border ${stat.border} rounded-xl p-4 animate-fade-in`}
          >
            <div className="flex items-center justify-between mb-2">
              <stat.icon size={18} className={stat.color} />
              <TrendingUp size={12} className="text-slate-600" />
            </div>
            <p className="text-2xl font-bold text-white">{stat.value}</p>
            <p className="text-xs text-slate-400 mt-0.5">{stat.label}</p>
          </div>
        ))}
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Queries by Category */}
        <div className="bg-slate-800/30 border border-slate-700/50 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <FileText size={14} className="text-indigo-400" />
            Queries by Category
          </h3>
          {categoryData.length === 0 ? (
            <p className="text-xs text-slate-500 text-center py-8">No queries yet. Start chatting!</p>
          ) : (
            <div className="space-y-3">
              {categoryData.map(([category, count]) => (
                <div key={category}>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs text-slate-300 capitalize">{category}</span>
                    <span className="text-xs text-slate-500">{count}</span>
                  </div>
                  <div className="w-full bg-slate-700/30 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full transition-all duration-500 ${
                        categoryColors[category] || "bg-slate-500"
                      }`}
                      style={{ width: `${(count / maxCategoryCount) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Feedback & System Info */}
        <div className="space-y-4">
          {/* Feedback */}
          <div className="bg-slate-800/30 border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <ThumbsUp size={14} className="text-emerald-400" />
              User Feedback
            </h3>
            {totalFeedback === 0 ? (
              <p className="text-xs text-slate-500 text-center py-4">No feedback yet</p>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-1.5 text-emerald-400">
                    <ThumbsUp size={14} />
                    <span className="text-sm font-semibold">{analytics.feedback_positive}</span>
                  </div>
                  <div className="flex-1 bg-slate-700/30 rounded-full h-3 overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                      style={{
                        width: `${totalFeedback > 0 ? (analytics.feedback_positive / totalFeedback) * 100 : 0}%`,
                      }}
                    />
                  </div>
                  <div className="flex items-center gap-1.5 text-red-400">
                    <span className="text-sm font-semibold">{analytics.feedback_negative}</span>
                    <ThumbsDown size={14} />
                  </div>
                </div>
                <p className="text-xs text-slate-500 text-center">
                  {analytics.satisfaction_rate}% satisfaction rate
                </p>
              </div>
            )}
          </div>

          {/* System Info */}
          <div className="bg-slate-800/30 border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Database size={14} className="text-cyan-400" />
              Knowledge Base
            </h3>
            <div className="grid grid-cols-2 gap-3">
              <div className="text-center">
                <p className="text-lg font-bold text-white">{analytics.documents_indexed}</p>
                <p className="text-[10px] text-slate-500">Documents</p>
              </div>
              <div className="text-center">
                <p className="text-lg font-bold text-white">{analytics.chunks_indexed}</p>
                <p className="text-[10px] text-slate-500">Chunks Indexed</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
