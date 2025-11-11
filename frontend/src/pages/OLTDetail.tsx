import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  Radio,
  Activity,
  Users,
  Signal,
  AlertTriangle,
  CheckCircle,
  XCircle,
  RefreshCw
} from 'lucide-react';
import { oltAPI, ponAPI, onuAPI, OLT, PONInterface, ONU } from '../services/api';

export default function OLTDetail() {
  const { id } = useParams<{ id: string }>();
  const [selectedTab, setSelectedTab] = useState<'overview' | 'pon-ports' | 'onus'>('overview');

  const { data: olt, isLoading: oltLoading } = useQuery({
    queryKey: ['olt', id],
    queryFn: () => oltAPI.getById(id!),
    enabled: !!id,
    refetchInterval: 30000,
  });

  const { data: ponData, isLoading: ponLoading } = useQuery({
    queryKey: ['pon-interfaces', id],
    queryFn: () => ponAPI.getByOLT(id!),
    enabled: !!id,
    refetchInterval: 30000,
  });

  const ponInterfaces = ponData?.pon_interfaces || [];

  const { data: onuData, isLoading: onuLoading } = useQuery({
    queryKey: ['onus', id],
    queryFn: () => onuAPI.getByOLT(id!),
    enabled: !!id,
    refetchInterval: 30000,
  });

  const onus = onuData?.onus || [];

  const getStatusColor = (status: string) => {
    return status === 'up' || status === 'online' 
      ? 'text-green-600' 
      : 'text-red-600';
  };

  const getStatusIcon = (status: string) => {
    return status === 'up' || status === 'online'
      ? <CheckCircle className="w-5 h-5 text-green-600" />
      : <XCircle className="w-5 h-5 text-red-600" />;
  };

  const getPowerColor = (power: number | undefined, type: 'tx' | 'rx') => {
    if (power === undefined) return 'text-gray-400';
    // Typical GPON power ranges
    if (type === 'tx') {
      if (power >= 0 && power <= 5) return 'text-green-600';
      if (power > 5) return 'text-red-600';
      return 'text-yellow-600';
    } else {
      if (power >= -28 && power <= -8) return 'text-green-600';
      if (power < -28) return 'text-red-600';
      return 'text-yellow-600';
    }
  };

  if (oltLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!olt) {
    return (
      <div className="text-center py-12">
        <AlertTriangle className="w-16 h-16 text-red-500 mx-auto mb-4" />
        <h3 className="text-xl font-semibold text-gray-900">OLT Not Found</h3>
        <Link to="/olts" className="text-blue-600 hover:underline mt-4 inline-block">
          ← Back to OLT List
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link
            to="/olts"
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            title="Back to OLT List"
          >
            <ArrowLeft className="w-5 h-5 text-gray-600" />
          </Link>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">
              {olt.vendor} {olt.model}
            </h1>
            <p className="text-gray-600 mt-1">
              Serial: {olt.serial_number} • Technology: {olt.pon_technology}
            </p>
          </div>
        </div>
        <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
          <RefreshCw className="w-4 h-4" />
          <span>Refresh Status</span>
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-gray-600">Active PON Ports</p>
            <Signal className="w-5 h-5 text-blue-600" />
          </div>
          <p className="text-2xl font-bold text-gray-900">
            {olt?.active_pon_ports || 0} / {olt?.max_pon_ports || 0}
          </p>
          <div className="mt-2 w-full bg-gray-200 rounded-full h-1.5">
            <div
              className="bg-blue-600 h-1.5 rounded-full"
              style={{ width: `${((olt?.active_pon_ports || 0) / (olt?.max_pon_ports || 1)) * 100}%` }}
            ></div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-gray-600">Connected ONUs</p>
            <Users className="w-5 h-5 text-green-600" />
          </div>
          <p className="text-2xl font-bold text-gray-900">
            {olt.current_onu_count}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            of {olt.total_onus_supported} capacity
          </p>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-gray-600">Firmware</p>
            <Activity className="w-5 h-5 text-purple-600" />
          </div>
          <p className="text-lg font-semibold text-gray-900">
            {olt.firmware_version || 'N/A'}
          </p>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-gray-600">Capacity Used</p>
            <Radio className="w-5 h-5 text-orange-600" />
          </div>
          <p className="text-2xl font-bold text-gray-900">
            {Math.round(((olt?.current_onu_count || 0) / (olt?.total_onus_supported || 1)) * 100)}%
          </p>
          <div className="mt-2 w-full bg-gray-200 rounded-full h-1.5">
            <div
              className="bg-orange-600 h-1.5 rounded-full"
              style={{
                width: `${Math.min(((olt?.current_onu_count || 0) / (olt?.total_onus_supported || 1)) * 100, 100)}%`,
              }}
            ></div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-lg shadow">
        <div className="border-b border-gray-200">
          <div className="flex space-x-8 px-6">
            <button
              onClick={() => setSelectedTab('overview')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                selectedTab === 'overview'
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              Overview
            </button>
            <button
              onClick={() => setSelectedTab('pon-ports')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                selectedTab === 'pon-ports'
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              PON Ports ({ponInterfaces.length})
            </button>
            <button
              onClick={() => setSelectedTab('onus')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                selectedTab === 'onus'
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              ONUs ({onus.length})
            </button>
          </div>
        </div>

        <div className="p-6">
          {/* Overview Tab */}
          {selectedTab === 'overview' && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Device Information</h3>
                  <dl className="space-y-3">
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Vendor</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.vendor}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Model</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.model}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Serial Number</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.serial_number}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Technology</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.pon_technology}</dd>
                    </div>
                  </dl>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Capacity</h3>
                  <dl className="space-y-3">
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Max PON Ports</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.max_pon_ports}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Active Ports</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.active_pon_ports}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Total ONU Capacity</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.total_onus_supported}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-600">Connected ONUs</dt>
                      <dd className="text-sm font-medium text-gray-900">{olt.current_onu_count}</dd>
                    </div>
                  </dl>
                </div>
              </div>
            </div>
          )}

          {/* PON Ports Tab */}
          {selectedTab === 'pon-ports' && (
            <div className="space-y-4">
              {ponLoading ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                </div>
              ) : ponInterfaces.length === 0 ? (
                <div className="text-center py-12">
                  <Signal className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-600">No PON interfaces found</p>
                </div>
              ) : (
                ponInterfaces.map((pon) => (
                  <div key={pon.id} className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50 transition-colors">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center space-x-3">
                        {getStatusIcon(pon.oper_status)}
                        <div>
                          <h4 className="font-semibold text-gray-900">{pon.interface_name}</h4>
                          <p className="text-sm text-gray-500">
                            Split: {pon.split_ratio} • Wavelength: {pon.wavelength_nm}nm
                          </p>
                        </div>
                      </div>
                      <span className={`text-sm font-medium ${getStatusColor(pon.oper_status)}`}>
                        {pon.oper_status.toUpperCase()}
                      </span>
                    </div>

                    <div className="grid grid-cols-4 gap-4 text-sm">
                      <div>
                        <p className="text-gray-600 mb-1">TX Power</p>
                        <p className={`font-semibold ${getPowerColor(pon.tx_power_dbm, 'tx')}`}>
                          {pon.tx_power_dbm} dBm
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">RX Power</p>
                        <p className={`font-semibold ${getPowerColor(pon.rx_power_dbm, 'rx')}`}>
                          {pon.rx_power_dbm} dBm
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">Temperature</p>
                        <p className="font-semibold text-gray-900">
                          {pon.temperature_celsius}°C
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">ONUs</p>
                        <p className="font-semibold text-gray-900">
                          {pon.active_onus} / {pon.max_onus}
                        </p>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* ONUs Tab */}
          {selectedTab === 'onus' && (
            <div className="space-y-4">
              {onuLoading ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                </div>
              ) : onus.length === 0 ? (
                <div className="text-center py-12">
                  <Users className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-600">No ONUs registered</p>
                </div>
              ) : (
                onus.map((onu) => (
                  <div key={onu.id} className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50 transition-colors">
                    <div className="flex items-center justify-between mb-3">
                      <div>
                        <h4 className="font-semibold text-gray-900">
                          ONU {onu.onu_id} - {onu.customer_name || 'Unknown Customer'}
                        </h4>
                        <p className="text-sm text-gray-500">SN: {onu.serial_number}</p>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                        onu.state === 'online' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                      }`}>
                        {onu.state.toUpperCase()}
                      </span>
                    </div>

                    <div className="grid grid-cols-3 gap-4 text-sm">
                      <div>
                        <p className="text-gray-600 mb-1">RX Power</p>
                        <p className={`font-semibold ${getPowerColor(onu.rx_power_dbm, 'rx')}`}>
                          {onu.rx_power_dbm} dBm
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">TX Power</p>
                        <p className={`font-semibold ${getPowerColor(onu.tx_power_dbm, 'tx')}`}>
                          {onu.tx_power_dbm} dBm
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">Distance</p>
                        <p className="font-semibold text-gray-900">
                          {((onu.distance_meters || 0) / 1000).toFixed(2)} km
                        </p>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
