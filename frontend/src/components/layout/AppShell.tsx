import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { useAppStore } from '../../stores/useAppStore';

export function AppShell() {
  const collapsed = useAppStore((s) => s.sidebarCollapsed);
  const setSidebarOpen = useAppStore((s) => s.setSidebarOpen);

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar />

      {/* Mobile top bar */}
      <div className="sticky top-0 z-30 flex items-center h-14 px-4 bg-[#0f172a] md:hidden">
        <button
          onClick={() => setSidebarOpen(true)}
          className="text-white text-xl mr-3"
          aria-label="Open menu"
        >
          &#9776;
        </button>
        <span className="text-white font-bold text-sm tracking-wide">{'\uD83E\uDDEC'} Ancestry Browser</span>
      </div>

      <main className={`transition-all duration-200 ml-0 ${collapsed ? 'md:ml-16' : 'md:ml-56'}`}>
        <div className="p-4 md:p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
