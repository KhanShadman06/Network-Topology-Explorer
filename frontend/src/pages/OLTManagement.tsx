import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { 
  Radio, 
  Activity, 
  AlertCircle, 
  Users, 
  Cpu,
  Signal,
  TrendingUp,
  Eye,
  Plus
} from 'lucide-react';
import { oltAPI, OLT } from '../services/api';

export default function OLTManagement() {
  const [searchTerm, setSearchTerm] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['olts'],
    queryFn: () => oltAPI.getAll(),
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  const olts = data?.olts || [];

  const filteredOLTs = olts.filter(olt =>
    olt.vendor?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    olt.model?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    olt.serial_number?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getTechnologyColor = (tech: string) => {
    const colors: Record<string, string> = {
      'GPON': 'bg-blue-100 text-blue-800',
      'EPON': 'bg-green-100 text-green-800',
      'XG_PON': 'bg-purple-100 text-purple-800',
      'XGS_PON': 'bg-indigo-100 text-indigo-800',
      'NG_PON2': 'bg-pink-100 text-pink-800',
    };
    return colors[tech] || 'bg-gray-100 text-gray-800';
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">OLT Management</h1>
          <p className="text-gray-600 mt-1">
            Optical Line Terminals - Fiber Distribution Equipment
          </p>
        </div>
        <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
          <Plus className="w-5 h-5" />
          <span>Add OLT</span>
        </button>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Total OLTs</p>
              <p className="text-2xl font-bold text-gray-900">{olts.length}</p>
            </div>
            <div className="p-3 bg-blue-100 rounded-lg">
              <Radio className="w-6 h-6 text-blue-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Active PON Ports</p>
              <p className="text-2xl font-bold text-gray-900">
                {olts.reduce((sum, olt) => sum + (olt.active_pon_ports || 0), 0)}
              </p>
            </div>
            <div className="p-3 bg-green-100 rounded-lg">
              <Activity className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Connected ONUs</p>
              <p className="text-2xl font-bold text-gray-900">
                {olts.reduce((sum, olt) => sum + (olt.current_onu_count || 0), 0)}
              </p>
            </div>
            <div className="p-3 bg-purple-100 rounded-lg">
              <Users className="w-6 h-6 text-purple-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Capacity Used</p>
              <p className="text-2xl font-bold text-gray-900">
                {olts.length > 0
                  ? Math.round(
                      (olts.reduce((sum, olt) => sum + (olt.current_onu_count || 0), 0) /
                        olts.reduce((sum, olt) => sum + (olt.total_onus_supported || 1), 0)) *
                        100
                    )
                  : 0}
                %
              </p>
            </div>
            <div className="p-3 bg-orange-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-orange-600" />
            </div>
          </div>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <input
          type="text"
          placeholder="Search by vendor, model, or serial number..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* OLT List */}
      {filteredOLTs.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Radio className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-gray-900 mb-2">No OLTs Found</h3>
          <p className="text-gray-600 mb-6">
            {olts.length === 0
              ? 'Get started by adding your first OLT device to monitor fiber optic networks.'
              : 'No OLTs match your search criteria.'}
          </p>
          {olts.length === 0 && (
            <button className="inline-flex items-center space-x-2 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
              <Plus className="w-5 h-5" />
              <span>Add Your First OLT</span>
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {filteredOLTs.map((olt) => (
            <div key={olt.id} className="bg-white rounded-lg shadow hover:shadow-lg transition-shadow">
              {/* Card Header */}
              <div className="p-6 border-b border-gray-200">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-blue-100 rounded-lg">
                      <Radio className="w-6 h-6 text-blue-600" />
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900">
                        {olt.vendor} {olt.model}
                      </h3>
                      <p className="text-sm text-gray-500">SN: {olt.serial_number}</p>
                    </div>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-medium ${getTechnologyColor(olt.pon_technology)}`}>
                    {olt.pon_technology}
                  </span>
                </div>
              </div>

              {/* Card Body */}
              <div className="p-6">
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                    <p className="text-sm text-gray-600 mb-1">PON Ports</p>
                    <div className="flex items-center space-x-2">
                      <Signal className="w-4 h-4 text-gray-400" />
                      <span className="text-sm font-medium text-gray-900">
                        {olt.active_pon_ports} / {olt.max_pon_ports} active
                      </span>
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 mb-1">ONUs</p>
                    <div className="flex items-center space-x-2">
                      <Users className="w-4 h-4 text-gray-400" />
                      <span className="text-sm font-medium text-gray-900">
                        {olt.current_onu_count} / {olt.total_onus_supported}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Progress Bar */}
                <div className="mb-4">
                  <div className="flex items-center justify-between text-sm mb-1">
                    <span className="text-gray-600">Capacity</span>
                    <span className="text-gray-900 font-medium">
                      {(olt.total_onus_supported || 0) > 0
                        ? Math.round(((olt.current_onu_count || 0) / (olt.total_onus_supported || 1)) * 100)
                        : 0}
                      %
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all"
                      style={{
                        width: `${
                          (olt.total_onus_supported || 0) > 0
                            ? Math.min(((olt.current_onu_count || 0) / (olt.total_onus_supported || 1)) * 100, 100)
                            : 0
                        }%`,
                      }}
                    ></div>
                  </div>
                </div>

                {/* Firmware */}
                <div className="flex items-center space-x-2 text-sm text-gray-600 mb-4">
                  <Cpu className="w-4 h-4" />
                  <span>Firmware: {olt.firmware_version || 'N/A'}</span>
                </div>

                {/* Action Button */}
                <Link
                  to={`/olts/${olt.id}`}
                  className="flex items-center justify-center space-x-2 w-full px-4 py-2 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors"
                >
                  <Eye className="w-4 h-4" />
                  <span>View Details</span>
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Info Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-start space-x-3">
        <AlertCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
        <div>
          <p className="text-sm text-blue-900 font-medium">About OLT Management</p>
          <p className="text-sm text-blue-800 mt-1">
            Optical Line Terminals (OLTs) are the core fiber distribution equipment that connect to customer ONUs 
            via PON (Passive Optical Network) technology. Each OLT can support multiple PON ports, with each port 
            serving up to 128 ONUs in a split configuration.
          </p>
        </div>
      </div>
    </div>
  );
}
