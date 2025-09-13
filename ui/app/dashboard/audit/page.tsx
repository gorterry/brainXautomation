'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { formatDate } from '@/lib/api'
import { 
  FileText, 
  Search, 
  Shield, 
  AlertTriangle, 
  Eye, 
  User,
  Activity,
  Database,
  Lock
} from 'lucide-react'

// Mock audit logs data - replace with actual API call
const mockAuditLogs = [
  {
    id: 1,
    audit_id: 'audit_001',
    action: 'CREATE',
    severity: 'INFO',
    user_id: 'user_123',
    username: 'john.doe@company.com',
    ip_address: '192.168.1.100',
    resource_type: 'task',
    resource_id: 'task_001',
    resource_name: 'Email Processing Task',
    description: 'Created new email processing task',
    details: { task_type: 'EMAIL_PROCESSING', priority: 5 },
    contains_pii: 'false',
    data_classification: 'internal',
    created_at: new Date(Date.now() - 1000 * 60 * 30).toISOString() // 30 minutes ago
  },
  {
    id: 2,
    audit_id: 'audit_002',
    action: 'APPROVE',
    severity: 'INFO',
    user_id: 'user_456',
    username: 'jane.smith@company.com',
    ip_address: '192.168.1.101',
    resource_type: 'task',
    resource_id: 'task_002',
    resource_name: 'Data Ingestion Task',
    description: 'Approved high-priority data ingestion task',
    details: { approved_by: 'jane.smith@company.com', priority: 1 },
    contains_pii: 'true',
    data_classification: 'confidential',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString() // 2 hours ago
  },
  {
    id: 3,
    audit_id: 'audit_003',
    action: 'ACCESS_DENIED',
    severity: 'WARNING',
    user_id: 'user_789',
    username: 'bob.wilson@company.com',
    ip_address: '192.168.1.102',
    resource_type: 'source',
    resource_id: 'source_001',
    resource_name: 'Corporate Email Source',
    description: 'Access denied to confidential email source',
    details: { reason: 'insufficient_permissions', required_role: 'admin' },
    contains_pii: 'unknown',
    data_classification: 'confidential',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString() // 4 hours ago
  },
  {
    id: 4,
    audit_id: 'audit_004',
    action: 'DELETE',
    severity: 'CRITICAL',
    user_id: 'user_123',
    username: 'john.doe@company.com',
    ip_address: '192.168.1.100',
    resource_type: 'document',
    resource_id: 'doc_001',
    resource_name: 'Sensitive HR Document',
    description: 'Deleted document containing PII data',
    details: { deletion_reason: 'data_retention_policy', pii_types: ['EMAIL', 'SSN'] },
    contains_pii: 'true',
    data_classification: 'restricted',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 6).toISOString() // 6 hours ago
  }
]

export default function AuditPage() {
  const [searchTerm, setSearchTerm] = useState('')
  const [actionFilter, setActionFilter] = useState<string>('all')
  const [severityFilter, setSeverityFilter] = useState<string>('all')
  const [selectedLog, setSelectedLog] = useState<any>(null)

  // In a real app, this would be an API call
  const auditLogs = mockAuditLogs

  // Filter logs based on search and filters
  const filteredLogs = auditLogs.filter(log => {
    const matchesSearch = !searchTerm || 
      log.username?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.resource_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.audit_id.includes(searchTerm)
    
    const matchesAction = actionFilter === 'all' || log.action === actionFilter
    const matchesSeverity = severityFilter === 'all' || log.severity === severityFilter
    
    return matchesSearch && matchesAction && matchesSeverity
  })

  const getSeverityBadge = (severity: string) => {
    const variants: Record<string, any> = {
      'INFO': 'default',
      'WARNING': 'secondary',
      'ERROR': 'destructive',
      'CRITICAL': 'destructive'
    }
    
    return (
      <Badge variant={variants[severity] || 'default'}>
        {severity}
      </Badge>
    )
  }

  const getActionIcon = (action: string) => {
    const icons: Record<string, any> = {
      'CREATE': Database,
      'READ': Eye,
      'UPDATE': Activity,
      'DELETE': AlertTriangle,
      'APPROVE': Shield,
      'ACCESS_DENIED': Lock,
      'LOGIN': User,
      'LOGOUT': User
    }
    
    const Icon = icons[action] || Activity
    return <Icon className="h-4 w-4" />
  }

  const getClassificationColor = (classification: string) => {
    const colors: Record<string, string> = {
      'public': 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
      'internal': 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
      'confidential': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
      'restricted': 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
    }
    
    return colors[classification] || colors['internal']
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Audit Logs</h1>
        <p className="text-muted-foreground">
          Complete audit trail of system activities and user actions
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Events</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{auditLogs.length}</div>
            <p className="text-xs text-muted-foreground">Last 24 hours</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Critical Events</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {auditLogs.filter(log => log.severity === 'CRITICAL').length}
            </div>
            <p className="text-xs text-muted-foreground">Requires attention</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">PII Events</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {auditLogs.filter(log => log.contains_pii === 'true').length}
            </div>
            <p className="text-xs text-muted-foreground">Involving sensitive data</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Unique Users</CardTitle>
            <User className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {new Set(auditLogs.map(log => log.user_id).filter(Boolean)).size}
            </div>
            <p className="text-xs text-muted-foreground">Active today</p>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search audit logs..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <Select value={actionFilter} onValueChange={setActionFilter}>
              <SelectTrigger className="w-full sm:w-[180px]">
                <SelectValue placeholder="Filter by action" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Actions</SelectItem>
                <SelectItem value="CREATE">Create</SelectItem>
                <SelectItem value="READ">Read</SelectItem>
                <SelectItem value="UPDATE">Update</SelectItem>
                <SelectItem value="DELETE">Delete</SelectItem>
                <SelectItem value="APPROVE">Approve</SelectItem>
                <SelectItem value="ACCESS_DENIED">Access Denied</SelectItem>
              </SelectContent>
            </Select>
            <Select value={severityFilter} onValueChange={setSeverityFilter}>
              <SelectTrigger className="w-full sm:w-[180px]">
                <SelectValue placeholder="Filter by severity" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Severities</SelectItem>
                <SelectItem value="INFO">Info</SelectItem>
                <SelectItem value="WARNING">Warning</SelectItem>
                <SelectItem value="ERROR">Error</SelectItem>
                <SelectItem value="CRITICAL">Critical</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Audit Logs */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Logs List */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <FileText className="h-5 w-5" />
                <span>Audit Trail</span>
              </CardTitle>
              <CardDescription>
                {filteredLogs.length} events found
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {filteredLogs.map((log) => (
                  <div 
                    key={log.audit_id}
                    className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                      selectedLog?.audit_id === log.audit_id 
                        ? 'border-primary bg-primary/5' 
                        : 'hover:bg-muted/50'
                    }`}
                    onClick={() => setSelectedLog(log)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-start space-x-3">
                        <div className="mt-1">
                          {getActionIcon(log.action)}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center space-x-2 mb-1">
                            <p className="font-medium">{log.description}</p>
                            {log.contains_pii === 'true' && (
                              <Shield className="h-4 w-4 text-orange-500" />
                            )}
                          </div>
                          <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                            <span>{log.username || 'System'}</span>
                            <span>{log.ip_address}</span>
                            <span>{formatDate(log.created_at)}</span>
                          </div>
                          <div className="flex items-center space-x-2 mt-2">
                            <span className={`px-2 py-1 text-xs rounded-full ${getClassificationColor(log.data_classification)}`}>
                              {log.data_classification}
                            </span>
                            {log.resource_name && (
                              <span className="text-xs text-muted-foreground">
                                {log.resource_type}: {log.resource_name}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-col items-end space-y-2">
                        {getSeverityBadge(log.severity)}
                        <Badge variant="outline" className="text-xs">
                          {log.action}
                        </Badge>
                      </div>
                    </div>
                  </div>
                ))}

                {filteredLogs.length === 0 && (
                  <div className="text-center py-12">
                    <FileText className="mx-auto h-12 w-12 text-muted-foreground" />
                    <h3 className="mt-2 text-sm font-semibold">No audit logs found</h3>
                    <p className="mt-1 text-sm text-muted-foreground">
                      Try adjusting your search criteria.
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Log Details */}
        <div>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Eye className="h-5 w-5" />
                <span>Event Details</span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {selectedLog ? (
                <div className="space-y-4">
                  <div>
                    <h4 className="font-medium mb-2">Event Information</h4>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">ID:</span>
                        <span className="font-mono">{selectedLog.audit_id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Action:</span>
                        <Badge variant="outline">{selectedLog.action}</Badge>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Severity:</span>
                        {getSeverityBadge(selectedLog.severity)}
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Timestamp:</span>
                        <span>{formatDate(selectedLog.created_at)}</span>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-medium mb-2">User Information</h4>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">User:</span>
                        <span>{selectedLog.username || 'System'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">IP Address:</span>
                        <span className="font-mono">{selectedLog.ip_address}</span>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-medium mb-2">Resource Information</h4>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Type:</span>
                        <span>{selectedLog.resource_type}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Name:</span>
                        <span>{selectedLog.resource_name || 'N/A'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Classification:</span>
                        <span className={`px-2 py-1 text-xs rounded-full ${getClassificationColor(selectedLog.data_classification)}`}>
                          {selectedLog.data_classification}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Contains PII:</span>
                        <span className={selectedLog.contains_pii === 'true' ? 'text-red-600' : 'text-green-600'}>
                          {selectedLog.contains_pii === 'true' ? 'Yes' : selectedLog.contains_pii === 'false' ? 'No' : 'Unknown'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {selectedLog.details && Object.keys(selectedLog.details).length > 0 && (
                    <div>
                      <h4 className="font-medium mb-2">Additional Details</h4>
                      <div className="bg-muted rounded-lg p-3">
                        <pre className="text-xs text-muted-foreground overflow-x-auto">
                          {JSON.stringify(selectedLog.details, null, 2)}
                        </pre>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Eye className="mx-auto h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-sm text-muted-foreground">
                    Select an audit log to view details
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
