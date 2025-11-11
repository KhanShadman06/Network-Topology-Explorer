import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'react-hot-toast'

import Dashboard from './pages/Dashboard'
import DeviceList from './pages/DeviceList'
import DeviceDetail from './pages/DeviceDetail'
import EnhancedDeviceDetail from './pages/EnhancedDeviceDetail'
import TopologyView from './pages/TopologyView'
import FlowAnalysis from './pages/FlowAnalysis'
import OLTManagement from './pages/OLTManagement'
import OLTDetail from './pages/OLTDetail'
import Discovery from './pages/Discovery'
import Credentials from './pages/Credentials'
import Sites from './pages/Sites'
import Connections from './pages/Connections'
import Settings from './pages/Settings'
import Layout from './components/Layout'

// Create React Query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 30000, // 30 seconds
    },
  },
})

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/topology" element={<TopologyView />} />
            <Route path="/devices" element={<DeviceList />} />
            <Route path="/devices/:deviceId" element={<EnhancedDeviceDetail />} />
            <Route path="/flows" element={<FlowAnalysis />} />
            <Route path="/olts" element={<OLTManagement />} />
            <Route path="/olts/:id" element={<OLTDetail />} />
            <Route path="/discovery" element={<Discovery />} />
            <Route path="/credentials" element={<Credentials />} />
            <Route path="/sites" element={<Sites />} />
            <Route path="/connections" element={<Connections />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </Layout>
      </BrowserRouter>
      <Toaster position="top-right" />
    </QueryClientProvider>
  )
}

export default App
