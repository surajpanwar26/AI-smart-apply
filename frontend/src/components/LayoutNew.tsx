import { useState } from 'react'
import { Outlet, NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Briefcase,
  User,
  FileText,
  History,
  Settings,
  Rocket,
  Bell,
  Search,
  BarChart3,
  Mail,
  Target,
  PenTool,
  Menu,
  X,
  ChevronLeft,
  HelpCircle,
  Sparkles,
} from 'lucide-react'
import clsx from 'clsx'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard', color: 'indigo' },
  { to: '/jobs', icon: Briefcase, label: 'Jobs', color: 'blue' },
  { to: '/tracker', icon: Target, label: 'Job Tracker', color: 'orange' },
  { to: '/resumes', icon: FileText, label: 'Resumes', color: 'purple' },
  { to: '/resume-builder', icon: PenTool, label: 'AI Resume Builder', color: 'pink' },
  { to: '/cover-letter', icon: Sparkles, label: 'Cover Letter', color: 'cyan' },
  { to: '/history', icon: History, label: 'History', color: 'gray' },
  { to: '/analytics', icon: BarChart3, label: 'Analytics', color: 'green' },
  { to: '/gmail', icon: Mail, label: 'Gmail Integration', color: 'red' },
  { to: '/profile', icon: User, label: 'Profile', color: 'teal' },
  { to: '/settings', icon: Settings, label: 'Settings', color: 'slate' },
]

export default function Layout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <div className="min-h-screen flex bg-gray-50">
      {/* Mobile Menu Overlay */}
      {mobileMenuOpen && (
        <button
          type="button"
          className="fixed inset-0 bg-black/50 z-40 lg:hidden border-0 cursor-default"
          onClick={() => setMobileMenuOpen(false)}
          aria-label="Close menu"
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:static inset-y-0 left-0 z-50 flex flex-col bg-white border-r border-gray-200 transition-all duration-300',
          sidebarCollapsed ? 'w-20' : 'w-72',
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        {/* Logo */}
        <div className="h-16 flex items-center justify-between px-4 border-b border-gray-200">
          <div className={clsx(
            'flex items-center gap-3 overflow-hidden transition-all',
            sidebarCollapsed && 'justify-center'
          )}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center flex-shrink-0 shadow-lg shadow-indigo-500/30">
              <Rocket className="w-5 h-5 text-white" />
            </div>
            {!sidebarCollapsed && (
              <div className="overflow-hidden">
                <h1 className="font-bold text-lg bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent whitespace-nowrap">
                  AI Smart Apply
                </h1>
                <p className="text-[10px] text-gray-400 uppercase tracking-wider">Job Automation</p>
              </div>
            )}
          </div>
          
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="hidden lg:flex p-1.5 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ChevronLeft className={clsx(
              'w-4 h-4 text-gray-500 transition-transform',
              sidebarCollapsed && 'rotate-180'
            )} />
          </button>
          
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="lg:hidden p-1.5 hover:bg-gray-100 rounded-lg"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-3 overflow-y-auto">
          <ul className="space-y-1">
            {navItems.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    clsx(
                      'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all group relative',
                      sidebarCollapsed && 'justify-center px-2',
                      isActive
                        ? 'bg-indigo-50 text-indigo-700'
                        : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                    )
                  }
                >
                  {({ isActive }) => (
                    <>
                      <div className={clsx(
                        'flex items-center justify-center w-8 h-8 rounded-lg transition-colors',
                        isActive
                          ? 'bg-indigo-100'
                          : 'bg-transparent group-hover:bg-gray-200'
                      )}>
                        <item.icon className={clsx(
                          'w-[18px] h-[18px]',
                          isActive ? 'text-indigo-600' : 'text-gray-500'
                        )} />
                      </div>
                      {!sidebarCollapsed && (
                        <span className="whitespace-nowrap">{item.label}</span>
                      )}
                      
                      {/* Tooltip for collapsed state */}
                      {sidebarCollapsed && (
                        <div className="absolute left-full ml-2 px-2 py-1 bg-gray-900 text-white text-xs rounded-md opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none whitespace-nowrap z-50">
                          {item.label}
                        </div>
                      )}
                    </>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        {/* User section */}
        <div className={clsx(
          'p-3 border-t border-gray-200',
          sidebarCollapsed && 'flex justify-center'
        )}>
          <div className={clsx(
            'flex items-center gap-3 p-3 rounded-xl bg-gradient-to-br from-gray-50 to-gray-100',
            sidebarCollapsed && 'p-2'
          )}>
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-indigo-500 to-purple-500 flex items-center justify-center text-white font-semibold flex-shrink-0 shadow-md">
              U
            </div>
            {!sidebarCollapsed && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">
                  User
                </p>
                <p className="text-xs text-gray-500 truncate">user@email.com</p>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-white/80 backdrop-blur-xl border-b border-gray-200 flex items-center justify-between px-4 lg:px-6">
          {/* Left section */}
          <div className="flex items-center gap-4">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 hover:bg-gray-100 rounded-lg"
            >
              <Menu className="w-5 h-5 text-gray-600" />
            </button>
            
            {/* Search */}
            <div className="relative hidden sm:block">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search jobs, companies..."
                className="w-64 lg:w-80 pl-10 pr-4 py-2 bg-gray-100 border-0 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white transition-all"
              />
            </div>
          </div>

          {/* Right section */}
          <div className="flex items-center gap-2">
            <button className="p-2 hover:bg-gray-100 rounded-xl transition-colors sm:hidden">
              <Search className="w-5 h-5 text-gray-600" />
            </button>
            
            <button className="p-2 hover:bg-gray-100 rounded-xl transition-colors">
              <HelpCircle className="w-5 h-5 text-gray-600" />
            </button>
            
            <button className="relative p-2 hover:bg-gray-100 rounded-xl transition-colors">
              <Bell className="w-5 h-5 text-gray-600" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full ring-2 ring-white" />
            </button>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-auto">
          <div className="max-w-7xl mx-auto p-4 lg:p-6">
            <Outlet />
          </div>
        </main>

        {/* Footer */}
        <footer className="border-t border-gray-200 bg-white px-6 py-3">
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>© 2026 AI Smart Apply</span>
            <span>v1.0.0</span>
          </div>
        </footer>
      </div>
    </div>
  )
}
