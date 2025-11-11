import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import {
  Search,
  Play,
  Square,
  CheckCircle,
  AlertCircle,
  Loader,
  Network,
  Server,
  Clock,
  ChevronDown,
  ChevronRight,
  Download
} from 'lucide-react';
import api from '../services/api';

interface DiscoveryJob {
  job_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  devices_found: number;
  started_at: string;
  completed_at?: string;
}

interface DiscoveredDevice {
  ip_address: string;
  hostname?: string;
  device_type?: string;
  vendor?: string;
  model?: string;
  status: 'reachable' | 'unreachable';
  snmp_available: boolean;
  ssh_available: boolean;
  response_time_ms: number;
}

export default function Discovery() {
  const [networkRange, setNetworkRange] = useState('192.168.1.0/24');
  const [snmpCommunity, setSnmpCommunity] = useState('public');
  const [credentialId, setCredentialId] = useState<string>('');
  const [enableSnmp, setEnableSnmp] = useState(true);
  const [enableSsh, setEnableSsh] = useState(true);
  const [currentJobId, setCurrentJobId] = useState<string | null>(null);
  const [discoveredDevices, setDiscoveredDevices] = useState<DiscoveredDevice[]>([]);
  const [selectedDevices, setSelectedDevices] = useState<Set<string>>(new Set());
  const [expandedJob, setExpandedJob] = useState<string | null>(null);

  // Fetch credentials for dropdown
  const { data: credentialsData } = useQuery({
    queryKey: ['credentials'],
    queryFn: async () => {
      const response = await api.get('/api/v1/credentials/');
      return response.data;
    },
  });

  const credentials = credentialsData?.credentials || [];

  // Fetch recent discovery jobs
  const { data: jobsData, refetch: refetchJobs } = useQuery({
    queryKey: ['discovery-jobs'],
    queryFn: async () => {
      // Mock data for now - backend would return actual jobs
      return {
        jobs: [] as DiscoveryJob[]
      };
    },
  });

  const recentJobs = jobsData?.jobs || [];

  // Start discovery mutation
  const startDiscovery = useMutation({
    mutationFn: async (params: {
      network_range: string;
      snmp_community?: string;
      credential_id?: string;
      enable_snmp: boolean;
      enable_ssh: boolean;
    }) => {
      const response = await api.post('/api/v1/discovery/scan', params);
      return response.data;
    },
    onSuccess: (data) => {
      setCurrentJobId(data.job_id);
      setDiscoveredDevices([]);
      refetchJobs();
      // Start polling for job status
      startPolling(data.job_id);
    },
  });

  // Poll for job status
  const startPolling = (jobId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await api.get(`/api/v1/discovery/status/${jobId}`);
        const status = response.data;
        
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(pollInterval);
          if (status.devices) {
            setDiscoveredDevices(status.devices);
          }
          refetchJobs();
        }
      } catch (error) {
        console.error('Error polling job status:', error);
        clearInterval(pollInterval);
      }
    }, 2000); // Poll every 2 seconds
  };

  // Import selected devices
  const importDevices = useMutation({
    mutationFn: async (devices: string[]) => {
      const response = await api.post('/api/v1/discovery/import', {
        ip_addresses: devices
      });
      return response.data;
    },
    onSuccess: () => {
      setSelectedDevices(new Set());
      setDiscoveredDevices([]);
    },
  });

  const handleStartDiscovery = () => {
    startDiscovery.mutate({
      network_range: networkRange,
      snmp_community: enableSnmp ? snmpCommunity : undefined,
      credential_id: credentialId || undefined,
      enable_snmp: enableSnmp,
      enable_ssh: enableSsh,
    });
  };

  const handleSelectAll = () => {
    if (selectedDevices.size === discoveredDevices.length) {
      setSelectedDevices(new Set());
    } else {
      setSelectedDevices(new Set(discoveredDevices.map(d => d.ip_address)));
    }
  };

  const handleToggleDevice = (ip: string) => {
    const newSelected = new Set(selectedDevices);
    if (newSelected.has(ip)) {
      newSelected.delete(ip);
    } else {
      newSelected.add(ip);
    }
    setSelectedDevices(newSelected);
  };

  const handleImportSelected = () => {
    importDevices.mutate(Array.from(selectedDevices));
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Network Discovery</h1>
        <p className="text-gray-600 mt-2">
          Scan your network to discover devices using SNMP and SSH
        </p>
      </div>

      {/* Discovery Configuration Card */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center space-x-2 mb-4">
          <Search className="w-5 h-5 text-blue-600" />
          <h2 className="text-lg font-semibold text-gray-900">Discovery Configuration</h2>
        </div>

        <div className="space-y-4">
          {/* Network Range */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Network Range (CIDR)
            </label>
            <input
              type="text"
              value={networkRange}
              onChange={(e) => setNetworkRange(e.target.value)}
              placeholder="192.168.1.0/24"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">
              Example: 192.168.1.0/24, 10.0.0.0/16
            </p>
          </div>

          {/* Discovery Methods */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* SNMP Configuration */}
            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={enableSnmp}
                    onChange={(e) => setEnableSnmp(e.target.checked)}
                    className="mr-2 w-4 h-4 text-blue-600"
                  />
                  <span className="font-medium text-gray-900">Enable SNMP</span>
                </label>
              </div>
              {enableSnmp && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Community String
                  </label>
                  <input
                    type="text"
                    value={snmpCommunity}
                    onChange={(e) => setSnmpCommunity(e.target.value)}
                    placeholder="public"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              )}
            </div>

            {/* SSH Configuration */}
            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={enableSsh}
                    onChange={(e) => setEnableSsh(e.target.checked)}
                    className="mr-2 w-4 h-4 text-blue-600"
                  />
                  <span className="font-medium text-gray-900">Enable SSH</span>
                </label>
              </div>
              {enableSsh && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Credential Set
                  </label>
                  <select
                    value={credentialId}
                    onChange={(e) => setCredentialId(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">Select credential...</option>
                    {credentials.map((cred: any) => (
                      <option key={cred.id} value={cred.id}>
                        {cred.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>
          </div>

          {/* Start Button */}
          <button
            onClick={handleStartDiscovery}
            disabled={startDiscovery.isPending || !networkRange}
            className="w-full md:w-auto px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
          >
            {startDiscovery.isPending ? (
              <>
                <Loader className="w-4 h-4 animate-spin" />
                <span>Starting Discovery...</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                <span>Start Discovery</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Discovered Devices */}
      {discoveredDevices.length > 0 && (
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Network className="w-5 h-5 text-green-600" />
                <h2 className="text-lg font-semibold text-gray-900">
                  Discovered Devices ({discoveredDevices.length})
                </h2>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={handleSelectAll}
                  className="px-4 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded-lg"
                >
                  {selectedDevices.size === discoveredDevices.length ? 'Deselect All' : 'Select All'}
                </button>
                <button
                  onClick={handleImportSelected}
                  disabled={selectedDevices.size === 0}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center space-x-2"
                >
                  <Download className="w-4 h-4" />
                  <span>Import Selected ({selectedDevices.size})</span>
                </button>
              </div>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    <input
                      type="checkbox"
                      checked={selectedDevices.size === discoveredDevices.length}
                      onChange={handleSelectAll}
                      className="w-4 h-4 text-blue-600"
                    />
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">IP Address</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Hostname</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Device Type</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Vendor</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">SNMP</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">SSH</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Response Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {discoveredDevices.map((device) => (
                  <tr key={device.ip_address} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <input
                        type="checkbox"
                        checked={selectedDevices.has(device.ip_address)}
                        onChange={() => handleToggleDevice(device.ip_address)}
                        className="w-4 h-4 text-blue-600"
                      />
                    </td>
                    <td className="px-6 py-4 text-sm font-medium text-gray-900">
                      {device.ip_address}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {device.hostname || '-'}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {device.device_type || '-'}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {device.vendor || '-'}
                    </td>
                    <td className="px-6 py-4">
                      {device.status === 'reachable' ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          <CheckCircle className="w-3 h-3 mr-1" />
                          Reachable
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          <AlertCircle className="w-3 h-3 mr-1" />
                          Unreachable
                        </span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {device.snmp_available ? (
                        <CheckCircle className="w-4 h-4 text-green-600" />
                      ) : (
                        <AlertCircle className="w-4 h-4 text-gray-400" />
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {device.ssh_available ? (
                        <CheckCircle className="w-4 h-4 text-green-600" />
                      ) : (
                        <AlertCircle className="w-4 h-4 text-gray-400" />
                      )}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {device.response_time_ms} ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recent Discovery Jobs */}
      {recentJobs.length > 0 && (
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <Clock className="w-5 h-5 text-gray-600" />
              <h2 className="text-lg font-semibold text-gray-900">Recent Discovery Jobs</h2>
            </div>
          </div>

          <div className="divide-y divide-gray-200">
            {recentJobs.map((job) => (
              <div key={job.job_id} className="p-4">
                <div
                  className="flex items-center justify-between cursor-pointer"
                  onClick={() => setExpandedJob(expandedJob === job.job_id ? null : job.job_id)}
                >
                  <div className="flex items-center space-x-4">
                    {expandedJob === job.job_id ? (
                      <ChevronDown className="w-4 h-4 text-gray-400" />
                    ) : (
                      <ChevronRight className="w-4 h-4 text-gray-400" />
                    )}
                    <div>
                      <p className="text-sm font-medium text-gray-900">Job #{job.job_id}</p>
                      <p className="text-xs text-gray-500">{job.started_at}</p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-4">
                    <span className="text-sm text-gray-600">{job.devices_found} devices</span>
                    {job.status === 'running' && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                        <Loader className="w-3 h-3 mr-1 animate-spin" />
                        Running {job.progress}%
                      </span>
                    )}
                    {job.status === 'completed' && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                        <CheckCircle className="w-3 h-3 mr-1" />
                        Completed
                      </span>
                    )}
                    {job.status === 'failed' && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                        <AlertCircle className="w-3 h-3 mr-1" />
                        Failed
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {discoveredDevices.length === 0 && !startDiscovery.isPending && recentJobs.length === 0 && (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Server className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No Discovery Jobs Yet</h3>
          <p className="text-gray-600 mb-4">
            Configure your network range and start discovering devices on your network
          </p>
        </div>
      )}
    </div>
  );
}
