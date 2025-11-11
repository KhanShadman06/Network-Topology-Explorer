import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { flowAPI, FlowTalker, ProtocolStats, ConversationStats, FlowCollectorStats } from '../services/api';

const FlowAnalysis: React.FC = () => {
  const [timeRange, setTimeRange] = useState<number>(24);
  const [direction, setDirection] = useState<string>('both');
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);

  // Query for top talkers
  const { data: talkersData, isLoading: talkersLoading, error: talkersError, refetch: refetchTalkers } = useQuery({
    queryKey: ['topTalkers', timeRange, direction],
    queryFn: () => flowAPI.getTopTalkers(timeRange, 10, direction),
    refetchInterval: autoRefresh ? 30000 : false, // Refresh every 30 seconds
    retry: 1,
  });

  // Query for protocols
  const { data: protocolsData, isLoading: protocolsLoading, error: protocolsError, refetch: refetchProtocols } = useQuery({
    queryKey: ['protocols', timeRange],
    queryFn: () => flowAPI.getProtocols(timeRange, 10),
    refetchInterval: autoRefresh ? 30000 : false,
    retry: 1,
  });

  // Query for conversations
  const { data: conversationsData, isLoading: conversationsLoading, error: conversationsError, refetch: refetchConversations } = useQuery({
    queryKey: ['conversations', timeRange],
    queryFn: () => flowAPI.getConversations(timeRange, 10),
    refetchInterval: autoRefresh ? 30000 : false,
    retry: 1,
  });

  // Query for collector stats
  const { data: statsData, isLoading: statsLoading, error: statsError, refetch: refetchStats } = useQuery({
    queryKey: ['flowStats', timeRange],
    queryFn: () => flowAPI.getStats(timeRange),
    refetchInterval: autoRefresh ? 30000 : false,
    retry: 1,
  });

  const formatBytes = (bytes: number): string => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
  };

  const formatNumber = (num: number): string => {
    return num.toLocaleString();
  };

  const handleRefreshAll = () => {
    refetchTalkers();
    refetchProtocols();
    refetchConversations();
    refetchStats();
  };

  // Check if all queries have errors
  const hasErrors = talkersError || protocolsError || conversationsError || statsError;

  return (
    <div className="space-y-6">
      {/* Error Banner */}
      {hasErrors && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <div className="text-red-600">
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
            </div>
            <div>
              <h3 className="text-sm font-medium text-red-800">Error Loading Flow Data</h3>
              <p className="text-sm text-red-700 mt-1">
                {statsError ? 'Unable to connect to flow collector. ' : ''}
                Please check that the backend service is running and the flow collector is configured.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Flow Analysis</h1>
          <p className="text-gray-600 mt-1">NetFlow & sFlow Traffic Analysis</p>
        </div>
        <div className="flex gap-3">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded border-gray-300"
            />
            <span className="text-sm text-gray-700">Auto-refresh (30s)</span>
          </label>
          <button
            onClick={handleRefreshAll}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Refresh All
          </button>
        </div>
      </div>

      {/* Time Range Selector */}
      <div className="bg-white rounded-lg shadow p-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">Time Range</label>
        <div className="flex gap-2">
          {[1, 6, 12, 24, 48, 168].map((hours) => (
            <button
              key={hours}
              onClick={() => setTimeRange(hours)}
              className={`px-4 py-2 rounded-lg transition-colors ${
                timeRange === hours
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {hours < 24 ? `${hours}h` : `${hours / 24}d`}
            </button>
          ))}
        </div>
      </div>

      {/* Collector Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statsLoading ? (
          <div className="col-span-4 text-center py-8 text-gray-500">Loading statistics...</div>
        ) : statsData ? (
          <>
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm text-gray-600 mb-1">Total Flows</div>
              <div className="text-3xl font-bold text-gray-900">
                {formatNumber(statsData.statistics.total_flows)}
              </div>
            </div>
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm text-gray-600 mb-1">Total Traffic</div>
              <div className="text-3xl font-bold text-gray-900">
                {formatBytes(statsData.statistics.total_bytes)}
              </div>
            </div>
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm text-gray-600 mb-1">Unique IPs</div>
              <div className="text-3xl font-bold text-gray-900">
                {formatNumber(statsData.statistics.unique_source_ips + statsData.statistics.unique_destination_ips)}
              </div>
            </div>
            <div className="bg-white rounded-lg shadow p-6">
              <div className="text-sm text-gray-600 mb-1">Active Devices</div>
              <div className="text-3xl font-bold text-gray-900">
                {formatNumber(statsData.statistics.devices_exporting_flows)}
              </div>
            </div>
          </>
        ) : (
          <div className="col-span-4 text-center py-8 text-gray-500">No flow data available</div>
        )}
      </div>

      {/* Top Talkers */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-6 border-b border-gray-200">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold text-gray-900">Top Bandwidth Consumers</h2>
            <div className="flex gap-2">
              <button
                onClick={() => setDirection('src')}
                className={`px-3 py-1 text-sm rounded ${
                  direction === 'src' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'
                }`}
              >
                Uploaders
              </button>
              <button
                onClick={() => setDirection('dst')}
                className={`px-3 py-1 text-sm rounded ${
                  direction === 'dst' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'
                }`}
              >
                Downloaders
              </button>
              <button
                onClick={() => setDirection('both')}
                className={`px-3 py-1 text-sm rounded ${
                  direction === 'both' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'
                }`}
              >
                Both
              </button>
            </div>
          </div>
        </div>
        <div className="overflow-x-auto">
          {talkersLoading ? (
            <div className="text-center py-8 text-gray-500">Loading top talkers...</div>
          ) : talkersData && talkersData.talkers.length > 0 ? (
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Rank</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">IP Address</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Direction</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Total Traffic</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Packets</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Flows</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Bandwidth</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {talkersData.talkers.map((talker, index) => (
                  <tr key={talker.ip_address} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">#{index + 1}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">{talker.ip_address}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      <span className={`px-2 py-1 rounded text-xs ${
                        talker.direction === 'src' ? 'bg-orange-100 text-orange-800' :
                        talker.direction === 'dst' ? 'bg-green-100 text-green-800' :
                        'bg-blue-100 text-blue-800'
                      }`}>
                        {talker.direction === 'src' ? 'Upload' : talker.direction === 'dst' ? 'Download' : 'Both'}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-900">
                      {formatBytes(talker.total_bytes)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-600">
                      {formatNumber(talker.total_packets)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-600">
                      {formatNumber(talker.flow_count)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-right font-medium text-gray-900">
                      {talker.bandwidth_mbps.toFixed(2)} Mbps
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="text-center py-8 text-gray-500">
              No flow data available. Configure your switches to export NetFlow/sFlow.
            </div>
          )}
        </div>
      </div>

      {/* Protocol Distribution and Top Conversations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Protocol Distribution */}
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b border-gray-200">
            <h2 className="text-xl font-semibold text-gray-900">Protocol Distribution</h2>
          </div>
          <div className="p-6">
            {protocolsLoading ? (
              <div className="text-center py-8 text-gray-500">Loading protocols...</div>
            ) : protocolsData && protocolsData.protocols.length > 0 ? (
              <div className="space-y-4">
                {protocolsData.protocols.map((proto) => (
                  <div key={proto.protocol_number}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="font-medium text-gray-900">
                        {proto.protocol} <span className="text-gray-500">({proto.protocol_number})</span>
                      </span>
                      <span className="text-gray-600">{proto.percentage.toFixed(1)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full transition-all"
                        style={{ width: `${proto.percentage}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-xs text-gray-500 mt-1">
                      <span>{formatBytes(proto.total_bytes)}</span>
                      <span>{formatNumber(proto.total_packets)} packets</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">No protocol data available</div>
            )}
          </div>
        </div>

        {/* Top Conversations */}
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b border-gray-200">
            <h2 className="text-xl font-semibold text-gray-900">Top Conversations</h2>
          </div>
          <div className="p-6">
            {conversationsLoading ? (
              <div className="text-center py-8 text-gray-500">Loading conversations...</div>
            ) : conversationsData && conversationsData.conversations.length > 0 ? (
              <div className="space-y-3">
                {conversationsData.conversations.map((conv, index) => (
                  <div key={`${conv.source_ip}-${conv.destination_ip}`} className="border border-gray-200 rounded-lg p-4">
                    <div className="flex justify-between items-start mb-2">
                      <div className="flex-1">
                        <div className="font-mono text-sm text-gray-900">{conv.source_ip}</div>
                        <div className="text-gray-400 text-xs my-1">↓</div>
                        <div className="font-mono text-sm text-gray-900">{conv.destination_ip}</div>
                      </div>
                      <div className="text-right">
                        <div className="text-sm font-medium text-gray-900">{formatBytes(conv.total_bytes)}</div>
                        <div className="text-xs text-gray-500">{formatNumber(conv.total_packets)} packets</div>
                      </div>
                    </div>
                    <div className="flex gap-2 flex-wrap mt-2">
                      {conv.protocols.map((proto) => (
                        <span key={proto} className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded">
                          {proto}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">No conversation data available</div>
            )}
          </div>
        </div>
      </div>

      {/* Info Banner */}
      {statsData && statsData.statistics.total_flows === 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <div className="text-blue-600 mt-1">
              <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
              </svg>
            </div>
            <div>
              <h3 className="text-lg font-semibold text-blue-900 mb-2">No Flow Data Yet</h3>
              <p className="text-blue-800 mb-3">
                The flow collector is running and ready to receive NetFlow/sFlow packets on UDP ports 2055 and 6343.
                Configure your network switches to export flows to this collector.
              </p>
              <div className="text-sm text-blue-700">
                <strong>Example Cisco IOS Configuration:</strong>
                <pre className="bg-blue-100 p-3 rounded mt-2 overflow-x-auto">
{`ip flow-export version 5
ip flow-export destination <collector-ip> 2055
interface GigabitEthernet0/1
  ip flow ingress
  ip flow egress`}
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default FlowAnalysis;
