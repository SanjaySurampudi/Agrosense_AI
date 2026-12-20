import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  Gauge,
  KeyRound,
  Lock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { aiService } from '../services/aiService';

const ROLE_BADGES = {
  farmer: {
    label: 'Farmer',
    cls: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  },
  agri_officer: {
    label: 'Agri Officer',
    cls: 'bg-sky-100 text-sky-800 border-sky-200',
  },
  admin: {
    label: 'Admin',
    cls: 'bg-amber-100 text-amber-800 border-amber-200',
  },
};

const PORTAL_LINKS = [
  { role: 'farmer', label: 'Farmer (/login)', path: '/login' },
  { role: 'agri_officer', label: 'Pre-Admin (/agrosense/preadmin)', path: '/agrosense/preadmin' },
  { role: 'admin', label: 'Admin (/agrosense/admin)', path: '/agrosense/admin' },
];

export default function AuditSecurity() {
  const { user, logout } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const currentRole = (user?.role || 'farmer').toLowerCase();

  const [matrix, setMatrix] = useState([]);
  const [logs, setLogs] = useState([]);
  const [logsStatus, setLogsStatus] = useState({ code: null, message: '' });
  const [usersList, setUsersList] = useState([]);
  const [actionFilter, setActionFilter] = useState('all');
  const [rateTestResult, setRateTestResult] = useState([]);
  const [rateTesting, setRateTesting] = useState(false);
  const [rbacProbe, setRbacProbe] = useState(null);
  const [roleBanner, setRoleBanner] = useState('');

  const loadSecurityData = useCallback(async () => {
    try {
      const m = await aiService.getPermissionsMatrix();
      setMatrix(m.roles || []);
    } catch {
      setMatrix([]);
    }

    try {
      const auditData = await aiService.getAuditLogs({ action: actionFilter, limit: 80 });
      setLogs(auditData.logs || []);
      setLogsStatus({ code: 200, message: `Showing ${auditData.total || 0} audit entries.` });
    } catch (err) {
      const status = err.response?.status || 500;
      const detail = err.response?.data?.detail || 'Unable to load audit log.';
      setLogs([]);
      setLogsStatus({ code: status, message: detail });
    }

    if (currentRole === 'admin') {
      try {
        const uData = await aiService.listUsers();
        setUsersList(uData.users || []);
      } catch {
        setUsersList([]);
      }
    } else {
      setUsersList([]);
    }
  }, [actionFilter, currentRole]);

  useEffect(() => {
    loadSecurityData();
  }, [loadSecurityData]);

  const handleOpenPortal = (portal) => {
    logout();
    navigate(portal.path);
  };

  const handleTestRateLimit = async () => {
    setRateTesting(true);
    const results = [];
    for (let i = 1; i <= 7; i += 1) {
      try {
        const res = await aiService.probeRateLimit();
        results.push({
          attempt: i,
          status: res.status,
          remaining: res.headers?.['x-ratelimit-remaining'] ?? '—',
          detail: res.data?.message || 'Allowed',
        });
      } catch (err) {
        results.push({
          attempt: i,
          status: err.response?.status || 429,
          remaining: '0',
          detail: err.response?.data?.detail || 'Rate limit exceeded (429 Too Many Requests)',
        });
      }
    }
    setRateTestResult(results);
    setRateTesting(false);
  };

  const handleTestRbac = async () => {
    try {
      const data = await aiService.getAuditLogs({ limit: 5 });
      setRbacProbe({
        status: 200,
        ok: true,
        detail: `Access granted for role '${currentRole}'. Retrieved ${data.total} admin audit records.`,
      });
    } catch (err) {
      setRbacProbe({
        status: err.response?.status || 403,
        ok: false,
        detail: err.response?.data?.detail || '403 Forbidden: role lacks Admin access.',
      });
    }
    loadSecurityData();
  };

  const handleChangeUserRole = async (userId, nextRole) => {
    try {
      await aiService.updateUserRole(userId, nextRole);
      setRoleBanner(`Updated user #${userId} role to ${nextRole} (logged to Audit Trail).`);
      loadSecurityData();
    } catch (err) {
      setRoleBanner(err.response?.data?.detail || 'Could not update role.');
    }
  };

  const badge = ROLE_BADGES[currentRole] || ROLE_BADGES.farmer;

  return (
    <div className="space-y-6">
      {/* Current Role & 1-Click Role Switcher */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center">
              <ShieldCheck className="w-6 h-6 text-emerald-700" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="font-display font-bold text-lg text-slate-900">
                  {t('secHeading')}
                </h2>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${badge.cls}`}>
                  {badge.label}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Signed in as <span className="font-semibold text-slate-700">{user?.email}</span> · JWT Bearer + bcrypt + Sliding-Window Rate Limiter + Audit Log
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-slate-600 mr-1">{t('openPortalLabel')}:</span>
            {PORTAL_LINKS.map((portal) => {
              const active = currentRole === portal.role;
              return (
                <button
                  key={portal.path}
                  type="button"
                  disabled={active}
                  onClick={() => handleOpenPortal(portal)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                    active
                      ? 'bg-emerald-700 text-white border-emerald-700'
                      : 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-200'
                  }`}
                >
                  {portal.label}
                </button>
              );
            })}
          </div>
        </div>

        {roleBanner && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-900 font-medium">
            {roleBanner}
          </div>
        )}
      </div>

      {/* Role Permissions Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {matrix.map((item) => {
          const isCurrent = item.role === currentRole;
          const rBadge = ROLE_BADGES[item.role] || ROLE_BADGES.farmer;
          return (
            <div
              key={item.role}
              className={`bg-white rounded-2xl border p-5 space-y-3 ${
                isCurrent ? 'border-emerald-400 ring-2 ring-emerald-500/15' : 'border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`px-2.5 py-1 rounded-full text-xs font-bold border ${rBadge.cls}`}>
                  {item.label}
                </span>
                {isCurrent && (
                  <span className="text-[11px] font-semibold text-emerald-700 flex items-center gap-1">
                    <UserCheck className="w-3.5 h-3.5" /> Current Session
                  </span>
                )}
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 mb-1.5">
                  Allowed Actions
                </p>
                <ul className="space-y-1 text-xs text-slate-600">
                  {item.allowed.map((line) => (
                    <li key={line} className="flex items-start gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                      <span>{line}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {item.denied_403?.length > 0 && (
                <div className="pt-2 border-t border-slate-100">
                  <p className="text-[11px] font-bold uppercase tracking-wider text-rose-700 mb-1.5">
                    Blocked (HTTP 403)
                  </p>
                  <ul className="space-y-1 text-xs text-slate-600">
                    {item.denied_403.map((line) => (
                      <li key={line} className="flex items-start gap-1.5">
                        <Lock className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                        <span>{line}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Live Security Controls Tester (RBAC 403 & Rate Limit 429) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h3 className="font-display font-bold text-sm text-slate-900 flex items-center gap-2">
                <KeyRound className="w-4 h-4 text-emerald-700" />
                Verify Role Access Control (403 Check)
              </h3>
              <p className="text-xs text-slate-500">
                Probes an Admin-only endpoint using your current session token and records denied attempts.
              </p>
            </div>
            <button
              type="button"
              onClick={handleTestRbac}
              className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shrink-0"
            >
              Test Admin Endpoint
            </button>
          </div>

          {rbacProbe && (
            <div
              className={`p-3 rounded-xl border text-xs ${
                rbacProbe.ok
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                  : 'bg-rose-50 border-rose-200 text-rose-900'
              }`}
            >
              <span className="font-mono font-bold mr-2">HTTP {rbacProbe.status}</span>
              <span>{rbacProbe.detail}</span>
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h3 className="font-display font-bold text-sm text-slate-900 flex items-center gap-2">
                <Gauge className="w-4 h-4 text-amber-600" />
                API Rate Limiter Verification (429 Check)
              </h3>
              <p className="text-xs text-slate-500">
                Sends 7 rapid requests against a 5 req/min endpoint to demonstrate HTTP 429 protection.
              </p>
            </div>
            <button
              type="button"
              disabled={rateTesting}
              onClick={handleTestRateLimit}
              className="px-3.5 py-2 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold shrink-0 disabled:opacity-60"
            >
              {rateTesting ? 'Testing...' : 'Trigger Rate Limit'}
            </button>
          </div>

          {rateTestResult.length > 0 && (
            <div className="max-h-40 overflow-y-auto border border-slate-200 rounded-xl divide-y divide-slate-100 text-xs">
              {rateTestResult.map((r) => (
                <div key={r.attempt} className="px-3 py-1.5 flex items-center justify-between gap-3">
                  <span className="font-mono text-slate-700">#{r.attempt}</span>
                  <span
                    className={`px-2 py-0.5 rounded-full font-mono font-bold ${
                      r.status === 429
                        ? 'bg-rose-100 text-rose-700'
                        : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    HTTP {r.status}
                  </span>
                  <span className="text-slate-600 truncate flex-1">{r.detail}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Admin Audit Log Viewer */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-display font-bold text-base text-slate-900 flex items-center gap-2">
              <ShieldAlert className="w-4.5 h-4.5 text-emerald-700" />
              Critical Actions Audit Log
            </h3>
            <p className="text-xs text-slate-500">
              Records logins, denied access (403), analysis runs, role changes, feedback verification, and history clears.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700"
            >
              <option value="all">All Actions</option>
              <option value="ACCESS_DENIED">ACCESS_DENIED (403)</option>
              <option value="USER_LOGIN">USER_LOGIN</option>
              <option value="LOGIN_FAILED">LOGIN_FAILED</option>
              <option value="RUN_AI_ANALYSIS">RUN_AI_ANALYSIS</option>
              <option value="VERIFY_LAB_FEEDBACK">VERIFY_LAB_FEEDBACK</option>
              <option value="CLEAR_FARM_HISTORY">CLEAR_FARM_HISTORY</option>
              <option value="CHANGE_USER_ROLE">CHANGE_USER_ROLE</option>
            </select>
            <button
              type="button"
              onClick={loadSecurityData}
              className="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>
        </div>

        {logsStatus.code && logsStatus.code !== 200 ? (
          <div className="p-5 rounded-2xl bg-rose-50 border border-rose-200 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-rose-900">
                HTTP {logsStatus.code} — Audit Trail Restricted to Admin Role
              </p>
              <p className="text-xs text-rose-700 mt-1">{logsStatus.message}</p>
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 uppercase text-[11px]">
                  <th className="py-2.5 pr-3">Timestamp</th>
                  <th className="py-2.5 pr-3">User</th>
                  <th className="py-2.5 pr-3">Role</th>
                  <th className="py-2.5 pr-3">Action</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5 pr-3">Resource</th>
                  <th className="py-2.5">Detail</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-6 text-center text-slate-400">
                      No audit log entries match this filter.
                    </td>
                  </tr>
                ) : (
                  logs.map((entry) => (
                    <tr key={entry.id} className="hover:bg-slate-50/70">
                      <td className="py-2.5 pr-3 font-mono text-slate-500 whitespace-nowrap">
                        {entry.created_at ? new Date(entry.created_at).toLocaleString() : '—'}
                      </td>
                      <td className="py-2.5 pr-3 font-semibold text-slate-800">{entry.user_email}</td>
                      <td className="py-2.5 pr-3">{entry.user_role}</td>
                      <td className="py-2.5 pr-3 font-mono font-semibold text-slate-700">{entry.action}</td>
                      <td className="py-2.5 pr-3">
                        <span
                          className={`px-2 py-0.5 rounded-full font-mono font-bold ${
                            entry.status_code >= 400
                              ? 'bg-rose-100 text-rose-700'
                              : 'bg-emerald-100 text-emerald-700'
                          }`}
                        >
                          {entry.status_code}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-slate-600">{entry.resource}</td>
                      <td className="py-2.5 text-slate-600">{entry.detail}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Admin User Role Management */}
      {currentRole === 'admin' && usersList.length > 0 && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-3">
          <h3 className="font-display font-bold text-sm text-slate-900 flex items-center gap-2">
            <Users className="w-4 h-4 text-emerald-700" />
            Registered Farm Accounts &amp; Role Assignment
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 uppercase text-[11px]">
                  <th className="py-2 pr-3">Name</th>
                  <th className="py-2 pr-3">Email</th>
                  <th className="py-2 pr-3">Farm / Unit</th>
                  <th className="py-2">Assigned Role</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {usersList.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 pr-3 font-semibold text-slate-800">{u.full_name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{u.email}</td>
                    <td className="py-2.5 pr-3 text-slate-500">{u.farm_name}</td>
                    <td className="py-2.5">
                      <select
                        value={u.role || 'farmer'}
                        disabled={u.email === user?.email}
                        onChange={(e) => handleChangeUserRole(u.id, e.target.value)}
                        className="px-2.5 py-1 rounded-lg border border-slate-200 text-xs font-semibold text-slate-800 disabled:opacity-60"
                      >
                        <option value="farmer">Farmer</option>
                        <option value="agri_officer">Agri Officer</option>
                        <option value="admin">Admin</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
