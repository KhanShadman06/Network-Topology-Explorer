import { ReactNode, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Network,
  HardDrive,
  Cable,
  MapPin,
  Menu,
  X,
  HelpCircle,
  Activity,
  TrendingUp,
  Search,
  Key,
  Link as LinkIcon,
  Settings as SettingsIcon,
} from 'lucide-react';

interface LayoutProps {
  children: ReactNode;
}

interface NavItem {
  name: string;
  path: string;
  icon: typeof LayoutDashboard;
  description: string;
}

const navItems: NavItem[] = [
  {
    name: 'Dashboard',
    path: '/',
    icon: LayoutDashboard,
    description: 'Overview of your network status and statistics',
  },
  {
    name: 'Topology',
    path: '/topology',
    icon: Network,
    description: 'Visual network topology map with interactive nodes',
  },
  {
    name: 'Devices',
    path: '/devices',
    icon: HardDrive,
    description: 'Manage routers, switches, and network devices',
  },
  {
    name: 'OLT/ONUs',
    path: '/olts',
    icon: Cable,
    description: 'Fiber optic OLT & ONU management (GPON/EPON)',
  },
  {
    name: 'Flow Analysis',
    path: '/flows',
    icon: TrendingUp,
    description: 'NetFlow & sFlow traffic analysis and bandwidth monitoring',
  },
  {
    name: 'Discovery',
    path: '/discovery',
    icon: Search,
    description: 'Network discovery via SNMP and SSH scanning',
  },
  {
    name: 'Sites',
    path: '/sites',
    icon: MapPin,
    description: 'Manage physical locations and site hierarchy',
  },
  {
    name: 'Connections',
    path: '/connections',
    icon: LinkIcon,
    description: 'Manage device connections and network links',
  },
  {
    name: 'Credentials',
    path: '/credentials',
    icon: Key,
    description: 'Secure credential storage for device access',
  },
  {
    name: 'Settings',
    path: '/settings',
    icon: SettingsIcon,
    description: 'Application settings and configuration',
  },
];

export default function Layout({ children }: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showHelp, setShowHelp] = useState(false);
  const location = useLocation();

  const isActive = (path: string) => {
    if (path === '/' && location.pathname === '/') return true;
    if (path !== '/' && location.pathname.startsWith(path)) return true;
    return false;
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside
        className={`${
          sidebarOpen ? 'w-64' : 'w-20'
        } bg-gradient-to-b from-blue-900 to-blue-800 text-white transition-all duration-300 flex flex-col shadow-xl`}
      >
        {/* Header */}
        <div className="p-4 flex items-center justify-between border-b border-blue-700">
          {sidebarOpen ? (
            <>
              <div className="flex items-center space-x-2">
                <Network className="w-8 h-8 text-blue-300" />
                <div>
                  <h1 className="text-lg font-bold">Network Explorer</h1>
                  <p className="text-xs text-blue-300">ISP Topology Manager</p>
                </div>
              </div>
              <button
                onClick={() => setSidebarOpen(false)}
                className="p-1 hover:bg-blue-700 rounded"
                title="Collapse sidebar"
              >
                <X className="w-5 h-5" />
              </button>
            </>
          ) : (
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-2 hover:bg-blue-700 rounded mx-auto"
              title="Expand sidebar"
            >
              <Menu className="w-6 h-6" />
            </button>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.path);
            
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`
                  flex items-center space-x-3 px-3 py-3 rounded-lg transition-all
                  ${active 
                    ? 'bg-blue-600 text-white shadow-lg' 
                    : 'text-blue-100 hover:bg-blue-700/50'
                  }
                  ${!sidebarOpen && 'justify-center'}
                `}
                title={!sidebarOpen ? item.name : ''}
              >
                <Icon className="w-5 h-5 flex-shrink-0" />
                {sidebarOpen && (
                  <div className="flex-1 min-w-0">
                    <p className="font-medium">{item.name}</p>
                    <p className="text-xs text-blue-200 truncate">{item.description}</p>
                  </div>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Help Button */}
        <div className="p-4 border-t border-blue-700">
          <button
            onClick={() => setShowHelp(!showHelp)}
            className={`
              flex items-center space-x-3 px-3 py-3 rounded-lg w-full
              text-blue-100 hover:bg-blue-700/50 transition-all
              ${!sidebarOpen && 'justify-center'}
            `}
            title={!sidebarOpen ? 'Help & Tips' : ''}
          >
            <HelpCircle className="w-5 h-5 flex-shrink-0" />
            {sidebarOpen && <span>Help & Tips</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <header className="bg-white shadow-sm border-b border-gray-200">
          <div className="px-6 py-4 flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold text-gray-800">
                {navItems.find(item => isActive(item.path))?.name || 'Dashboard'}
              </h2>
              <p className="text-sm text-gray-500">
                {navItems.find(item => isActive(item.path))?.description || 'Welcome to Network Topology Explorer'}
              </p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2 px-3 py-2 bg-green-50 rounded-lg border border-green-200">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-sm font-medium text-green-700">System Online</span>
              </div>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-y-auto p-6 bg-gray-50">
          {children}
        </main>
      </div>

      {/* Help Modal */}
      {showHelp && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h3 className="text-xl font-bold text-gray-800">Help & Quick Guide</h3>
              <button
                onClick={() => setShowHelp(false)}
                className="p-1 hover:bg-gray-100 rounded"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <h4 className="font-semibold text-gray-800 mb-2">🎯 Dashboard</h4>
                <p className="text-gray-600 text-sm">
                  View overall network statistics, device health, and recent activity. Cards show 
                  total devices, connections, and system status at a glance.
                </p>
              </div>
              <div>
                <h4 className="font-semibold text-gray-800 mb-2">🗺️ Topology</h4>
                <p className="text-gray-600 text-sm">
                  Interactive network map showing all devices and their connections. You can:
                  <ul className="list-disc list-inside mt-1 ml-2">
                    <li>Drag nodes to rearrange them</li>
                    <li>Zoom in/out with mouse wheel</li>
                    <li>Click on devices to see details</li>
                    <li>Pan around by clicking and dragging the background</li>
                  </ul>
                </p>
              </div>
              <div>
                <h4 className="font-semibold text-gray-800 mb-2">💻 Devices</h4>
                <p className="text-gray-600 text-sm">
                  Manage all network devices (routers, switches, firewalls). Use the "Add Device" 
                  button to register new equipment. Click on any device to edit or delete it.
                </p>
              </div>
              <div>
                <h4 className="font-semibold text-gray-800 mb-2">📊 Flow Analysis</h4>
                <p className="text-gray-600 text-sm">
                  Real-time NetFlow and sFlow traffic analysis. View top bandwidth consumers, 
                  protocol distribution, and conversation pairs. Configure your switches to export 
                  flows to UDP ports 2055 (NetFlow) or 6343 (sFlow).
                </p>
              </div>
              <div>
                <h4 className="font-semibold text-gray-800 mb-2">⚙️ Settings</h4>
                <p className="text-gray-600 text-sm">
                  Configure discovery settings, credentials, and system preferences.
                </p>
              </div>
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mt-4">
                <p className="text-sm text-blue-800">
                  <strong>💡 Tip:</strong> Hover over buttons and icons to see helpful tooltips 
                  explaining what each feature does!
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
