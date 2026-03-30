import { NavLink } from 'react-router-dom';
import { useAppStore } from '../../stores/useAppStore';

const navItems = [
  { to: '/', label: 'Dashboard', icon: '\u2B21' },
  { to: '/pipeline', label: 'Pipeline', icon: '\u2699' },
  { to: '/samples', label: 'Samples', icon: '\u2630' },
  { to: '/admixture', label: 'ADMIXTURE', icon: '\u25A5' },
  { to: '/pca', label: 'PCA', icon: '\u2295' },
  { to: '/selection', label: 'Selection Scan', icon: '\u22EE' },
  { to: '/populations', label: 'Populations', icon: '\u25CE' },
  { to: '/upload', label: 'Upload DNA', icon: '\u2B06' },
];

export function Sidebar() {
  const collapsed = useAppStore((s) => s.sidebarCollapsed);
  const toggle = useAppStore((s) => s.toggleSidebar);
  const sidebarOpen = useAppStore((s) => s.sidebarOpen);
  const setSidebarOpen = useAppStore((s) => s.setSidebarOpen);

  return (
    <>
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`
          fixed left-0 top-0 h-screen bg-[#0f172a] text-white flex flex-col z-50
          transition-all duration-200
          ${collapsed ? 'md:w-16' : 'md:w-56'}
          ${sidebarOpen ? 'w-56 translate-x-0' : '-translate-x-full md:translate-x-0'}
        `}
      >
        <div className="flex items-center gap-3 px-4 h-16 border-b border-white/10">
          <span className="text-2xl">{'\uD83E\uDDEC'}</span>
          {(!collapsed || sidebarOpen) && (
            <span className="font-bold text-sm tracking-wide">Ancestry Browser</span>
          )}
        </div>

        <nav className="flex-1 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 mx-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? 'bg-blue-700 text-white'
                    : 'text-slate-300 hover:bg-[#1e293b] hover:text-white'
                }`
              }
            >
              <span className="text-lg w-6 text-center">{item.icon}</span>
              {(!collapsed || sidebarOpen) && <span>{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <button
          onClick={toggle}
          className="hidden md:block p-4 text-slate-400 hover:text-white text-sm border-t border-white/10"
        >
          {collapsed ? '\u2192' : '\u2190 Collapse'}
        </button>
      </aside>
    </>
  );
}
