import React, { useState, useEffect } from 'react';
import { 
  Menu, X, Home, Users, Shield, BarChart3, Settings, 
  Bell, Search, Plus, ChevronDown, Smartphone, Tablet, Monitor 
} from 'lucide-react';

interface ResponsiveLayoutProps {
  children: React.ReactNode;
}

const ResponsiveLayout: React.FC<ResponsiveLayoutProps> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [isTablet, setIsTablet] = useState(false);
  const [activeSection, setActiveSection] = useState('dashboard');

  // Responsive breakpoints
  useEffect(() => {
    const checkDevice = () => {
      const width = window.innerWidth;
      setIsMobile(width < 768);
      setIsTablet(width >= 768 && width < 1024);
      if (width >= 1024) {
        setSidebarOpen(false); // Auto-close sidebar on desktop
      }
    };

    checkDevice();
    window.addEventListener('resize', checkDevice);
    return () => window.removeEventListener('resize', checkDevice);
  }, []);

  const navigation = [
    { name: 'Dashboard', icon: Home, id: 'dashboard' },
    { name: 'Accounts', icon: Users, id: 'accounts' },
    { name: 'Keys', icon: Shield, id: 'keys' },
    { name: 'Analytics', icon: BarChart3, id: 'analytics' },
    { name: 'Settings', icon: Settings, id: 'settings' }
  ];

  const renderSidebar = () => (
    <div className={`
      ${isMobile ? 'fixed inset-0 z-50' : 'relative'}
      ${isMobile ? 'bg-gray-900 bg-opacity-50' : ''}
      ${sidebarOpen || !isMobile ? 'block' : 'hidden'}
    `}>
      {/* Mobile overlay */}
      {isMobile && sidebarOpen && (
        <div 
          className="fixed inset-0 bg-gray-900 bg-opacity-50"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      
      {/* Sidebar content */}
      <div className={`
        ${isMobile ? 'fixed left-0 top-0 h-full w-64' : 'h-full'}
        ${isMobile ? 'bg-white' : 'bg-gray-50'}
        border-r border-gray-200 transform transition-transform duration-300
        ${isMobile && sidebarOpen ? 'translate-x-0' : isMobile ? '-translate-x-full' : 'translate-x-0'}
      `}>
        {/* Sidebar Header */}
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">GGM</span>
              </div>
              <span className="font-semibold text-gray-900">GitHub Manager</span>
            </div>
            {isMobile && (
              <button
                onClick={() => setSidebarOpen(false)}
                className="p-2 rounded-md hover:bg-gray-100"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="p-4">
          <ul className="space-y-2">
            {navigation.map((item) => (
              <li key={item.id}>
                <button
                  onClick={() => {
                    setActiveSection(item.id);
                    if (isMobile) setSidebarOpen(false);
                  }}
                  className={`w-full flex items-center space-x-3 px-3 py-2 rounded-lg transition-colors ${
                    activeSection === item.id
                      ? 'bg-blue-100 text-blue-600'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                  }`}
                >
                  <item.icon className="w-5 h-5" />
                  <span className="font-medium">{item.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* Device Indicator */}
        <div className="absolute bottom-4 left-4 right-4">
          <div className="bg-white border border-gray-200 rounded-lg p-3">
            <div className="flex items-center justify-between text-xs text-gray-500">
              <div className="flex items-center space-x-2">
                {isMobile && <Smartphone className="w-4 h-4" />}
                {isTablet && <Tablet className="w-4 h-4" />}
                {!isMobile && !isTablet && <Monitor className="w-4 h-4" />}
                <span>
                  {isMobile ? 'Mobile' : isTablet ? 'Tablet' : 'Desktop'}
                </span>
              </div>
              <span>1.0.0</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderHeader = () => (
    <header className="bg-white border-b border-gray-200">
      <div className="px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Left side */}
          <div className="flex items-center">
            {/* Mobile menu button */}
            {isMobile && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-md hover:bg-gray-100 lg:hidden"
              >
                <Menu className="w-6 h-6 text-gray-500" />
              </button>
            )}

            {/* Search - hidden on mobile, compact on tablet */}
            {!isMobile && (
              <div className="ml-4 flex-1 max-w-lg">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search accounts, keys, settings..."
                    className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
            )}
          </div>

          {/* Right side */}
          <div className="flex items-center space-x-4">
            {/* Quick actions - hidden on mobile */}
            {!isMobile && (
              <button className="flex items-center space-x-2 px-3 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600">
                <Plus className="w-4 h-4" />
                <span className="hidden sm:inline">Quick Add</span>
              </button>
            )}

            {/* Notifications */}
            <button className="relative p-2 text-gray-500 hover:text-gray-700">
              <Bell className="w-5 h-5" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            </button>

            {/* User menu */}
            <div className="relative">
              <button className="flex items-center space-x-2 p-2 rounded-lg hover:bg-gray-100">
                <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full"></div>
                <ChevronDown className="w-4 h-4 text-gray-500" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </header>
  );

  const renderMobileBottomNav = () => {
    if (!isMobile) return null;

    return (
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200">
        <div className="grid grid-cols-5 gap-1">
          {navigation.map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveSection(item.id)}
              className={`flex flex-col items-center justify-center py-2 px-1 ${
                activeSection === item.id
                  ? 'text-blue-600'
                  : 'text-gray-500'
              }`}
            >
              <item.icon className="w-5 h-5" />
              <span className="text-xs mt-1">{item.name}</span>
            </button>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {renderSidebar()}
      
      <div className={`${isMobile ? '' : 'lg:pl-64'}`}>
        {renderHeader()}
        
        {/* Main content */}
        <main className={`
          ${isMobile ? 'pb-16' : ''}
          ${isTablet ? 'px-6' : 'lg:px-8'}
        `}>
          <div className="py-6">
            {/* Mobile-specific adjustments */}
            {isMobile && (
              <div className="mb-6">
                <h1 className="text-2xl font-bold text-gray-900 capitalize">{activeSection}</h1>
              </div>
            )}
            
            {/* Responsive content container */}
            <div className={`
              ${isMobile ? 'px-4' : ''}
              ${isTablet ? '' : 'max-w-7xl mx-auto'}
            `}>
              {children}
            </div>
          </div>
        </main>
        
        {renderMobileBottomNav()}
      </div>
    </div>
  );
};

export default ResponsiveLayout;