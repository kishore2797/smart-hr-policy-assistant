"use client";

import { useState, useEffect } from "react";
import {
  MessageSquare,
  FileText,
  BarChart3,
  Upload,
  Users,
  Shield,
  ChevronLeft,
  ChevronRight,
  Trash2,
  Plus,
  X,
  CheckCircle,
  AlertCircle,
} from "lucide-react";
import { API, Document, Employee } from "../config/api";

type Tab = "chat" | "documents" | "analytics";

interface SidebarProps {
  activeTab: Tab;
  onTabChange: (tab: Tab) => void;
  selectedEmployee: string;
  onEmployeeChange: (id: string) => void;
}

export default function Sidebar({
  activeTab,
  onTabChange,
  selectedEmployee,
  onEmployeeChange,
}: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [uploadCategory, setUploadCategory] = useState("general");

  useEffect(() => {
    fetchDocuments();
    fetchEmployees();
  }, []);

  const fetchDocuments = async () => {
    try {
      const res = await fetch(API.documents);
      if (res.ok) {
        const data = await res.json();
        setDocuments(data.documents || []);
      }
    } catch {
      // silently fail
    }
  };

  const fetchEmployees = async () => {
    try {
      const res = await fetch(API.employees);
      if (res.ok) {
        const data = await res.json();
        setEmployees(data.employees || []);
      }
    } catch {
      // silently fail
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadStatus(null);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("category", uploadCategory);

    try {
      const res = await fetch(API.documentsUpload, {
        method: "POST",
        body: formData,
      });

      if (res.ok) {
        const data = await res.json();
        setUploadStatus({ type: "success", message: data.message });
        fetchDocuments();
        setShowUpload(false);
      } else {
        const err = await res.json();
        setUploadStatus({ type: "error", message: err.detail || "Upload failed" });
      }
    } catch {
      setUploadStatus({ type: "error", message: "Failed to connect to server" });
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      const res = await fetch(API.documentsDelete(docId), { method: "DELETE" });
      if (res.ok) {
        fetchDocuments();
      }
    } catch {
      // silently fail
    }
  };

  const navItems = [
    { id: "chat" as Tab, label: "Chat", icon: MessageSquare },
    { id: "documents" as Tab, label: "Documents", icon: FileText },
    { id: "analytics" as Tab, label: "Analytics", icon: BarChart3 },
  ];

  const categoryColors: Record<string, string> = {
    leave: "bg-blue-500/20 text-blue-400",
    benefits: "bg-emerald-500/20 text-emerald-400",
    reimbursement: "bg-amber-500/20 text-amber-400",
    compliance: "bg-red-500/20 text-red-400",
    onboarding: "bg-purple-500/20 text-purple-400",
    payroll: "bg-cyan-500/20 text-cyan-400",
    general: "bg-slate-500/20 text-slate-400",
  };

  return (
    <div
      className={`h-full bg-slate-900/50 border-r border-slate-800 flex flex-col transition-all duration-300 ${
        collapsed ? "w-16" : "w-72"
      }`}
    >
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
              <Shield size={16} className="text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-white leading-tight">HR Assistant</h1>
              <p className="text-[10px] text-slate-500">Policy & Benefits</p>
            </div>
          </div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="p-2 space-y-1">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => onTabChange(item.id)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 ${
              activeTab === item.id
                ? "bg-indigo-600/20 text-indigo-400 border border-indigo-500/30"
                : "text-slate-400 hover:bg-slate-800/50 hover:text-white"
            }`}
          >
            <item.icon size={18} />
            {!collapsed && <span>{item.label}</span>}
          </button>
        ))}
      </nav>

      {!collapsed && (
        <>
          {/* Employee Selector */}
          <div className="px-4 py-3 border-t border-slate-800">
            <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold mb-2 block">
              <Users size={10} className="inline mr-1" />
              Active Employee
            </label>
            <select
              value={selectedEmployee}
              onChange={(e) => onEmployeeChange(e.target.value)}
              className="w-full bg-slate-800/60 border border-slate-700/50 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500/50"
            >
              {employees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.name} — {emp.department}
                </option>
              ))}
            </select>
          </div>

          {/* Documents List */}
          <div className="flex-1 overflow-y-auto px-4 py-3 border-t border-slate-800">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">
                Knowledge Base
              </span>
              <button
                onClick={() => setShowUpload(!showUpload)}
                className="p-1 rounded hover:bg-slate-800 text-slate-500 hover:text-indigo-400 transition-colors"
                title="Upload PDF"
              >
                {showUpload ? <X size={14} /> : <Plus size={14} />}
              </button>
            </div>

            {/* Upload Area */}
            {showUpload && (
              <div className="mb-3 p-3 bg-slate-800/40 border border-dashed border-slate-700 rounded-lg animate-fade-in">
                <select
                  value={uploadCategory}
                  onChange={(e) => setUploadCategory(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700/50 rounded px-2 py-1.5 text-xs text-white mb-2 focus:outline-none"
                >
                  <option value="general">General</option>
                  <option value="leave">Leave Policy</option>
                  <option value="benefits">Benefits</option>
                  <option value="reimbursement">Travel & Reimbursement</option>
                  <option value="compliance">Compliance</option>
                  <option value="onboarding">Onboarding</option>
                  <option value="payroll">Payroll</option>
                </select>
                <label className="flex items-center justify-center gap-2 cursor-pointer bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/30 rounded-lg px-3 py-2 text-xs text-indigo-400 transition-colors">
                  <Upload size={14} />
                  {uploading ? "Uploading..." : "Choose PDF"}
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={handleUpload}
                    className="hidden"
                    disabled={uploading}
                  />
                </label>
              </div>
            )}

            {/* Upload Status */}
            {uploadStatus && (
              <div
                className={`mb-3 p-2 rounded-lg text-xs flex items-center gap-2 animate-fade-in ${
                  uploadStatus.type === "success"
                    ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                    : "bg-red-500/10 text-red-400 border border-red-500/20"
                }`}
              >
                {uploadStatus.type === "success" ? <CheckCircle size={14} /> : <AlertCircle size={14} />}
                <span className="flex-1">{uploadStatus.message}</span>
                <button onClick={() => setUploadStatus(null)} className="hover:opacity-70">
                  <X size={12} />
                </button>
              </div>
            )}

            {/* Document List */}
            <div className="space-y-1.5">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="group flex items-start gap-2 p-2 rounded-lg hover:bg-slate-800/40 transition-colors"
                >
                  <FileText size={14} className="text-slate-500 mt-0.5 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-slate-300 truncate">{doc.title}</p>
                    <div className="flex items-center gap-1.5 mt-0.5">
                      <span
                        className={`text-[9px] px-1.5 py-0.5 rounded-full ${
                          categoryColors[doc.category] || categoryColors.general
                        }`}
                      >
                        {doc.category}
                      </span>
                      <span className="text-[9px] text-slate-600">{doc.chunk_count} chunks</span>
                    </div>
                  </div>
                  {doc.type === "uploaded" && (
                    <button
                      onClick={() => handleDelete(doc.id)}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-red-500/20 text-slate-600 hover:text-red-400 transition-all"
                    >
                      <Trash2 size={12} />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
