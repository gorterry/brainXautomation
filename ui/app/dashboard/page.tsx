'use client'

import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { taskAPI, sourceAPI, llmAPI } from '@/lib/api'
import { 
  CheckSquare, 
  Database, 
  Bot, 
  Shield, 
  Activity, 
  AlertTriangle,
  TrendingUp,
  Clock
} from 'lucide-react'
import { formatDate } from '@/lib/api'

export default function Dashboard() {
  // Fetch dashboard data
  const { data: tasks } = useQuery({
    queryKey: ['tasks', 'recent'],
    queryFn: () => taskAPI.list({ limit: 10 }),
    select: (response) => response.data
  })

  const { data: sources } = useQuery({
    queryKey: ['sources', 'summary'],
    queryFn: () => sourceAPI.list({ limit: 5 }),
    select: (response) => response.data
  })

  const { data: workerStats } = useQuery({
    queryKey: ['worker-stats'],
    queryFn: () => taskAPI.getWorkerStats(),
    select: (response) => response.data,
    refetchInterval: 30000 // Refresh every 30 seconds
  })

  const { data: llmHealth } = useQuery({
    queryKey: ['llm-health'],
    queryFn: () => llmAPI.health(),
    select: (response) => response.data,
    refetchInterval: 60000 // Refresh every minute
  })

  // Calculate statistics
  const taskStats = tasks ? {
    total: tasks.length,
    pending: tasks.filter(t => t.status === 'pending').length,
    inProgress: tasks.filter(t => t.status === 'in_progress').length,
    completed: tasks.filter(t => t.status === 'completed').length,
    failed: tasks.filter(t => t.status === 'failed').length,
    needingApproval: tasks.filter(t => t.requires_approval && t.status === 'pending').length
  } : null

  const sourceStats = sources ? {
    total: sources.length,
    active: sources.filter(s => s.status === 'active').length,
    totalDocuments: sources.reduce((sum, s) => sum + s.total_documents, 0),
    totalChunks: sources.reduce((sum, s) => sum + s.total_chunks, 0)
  } : null

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">
          Overview of your Enterprise AI Automation Platform
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {/* Active Tasks */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Tasks</CardTitle>
            <CheckSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {taskStats ? taskStats.inProgress : '...'}
            </div>
            <p className="text-xs text-muted-foreground">
              {taskStats && `${taskStats.pending} pending, ${taskStats.completed} completed`}
            </p>
          </CardContent>
        </Card>

        {/* Data Sources */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Data Sources</CardTitle>
            <Database className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {sourceStats ? sourceStats.active : '...'}
            </div>
            <p className="text-xs text-muted-foreground">
              {sourceStats && `${sourceStats.totalDocuments} documents processed`}
            </p>
          </CardContent>
        </Card>

        {/* Pending Approvals */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Approvals</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {taskStats ? taskStats.needingApproval : '...'}
            </div>
            <p className="text-xs text-muted-foreground">
              Human-in-the-loop workflows
            </p>
          </CardContent>
        </Card>

        {/* System Health */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">System Health</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {llmHealth?.status === 'healthy' ? '✅' : '⚠️'}
            </div>
            <p className="text-xs text-muted-foreground">
              {llmHealth?.status === 'healthy' ? 'All systems operational' : 'Some issues detected'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Tasks */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <CheckSquare className="h-5 w-5" />
              <span>Recent Tasks</span>
            </CardTitle>
            <CardDescription>
              Latest automation tasks and their status
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {tasks?.slice(0, 5).map((task) => (
                <div key={task.task_id} className="flex items-center space-x-4">
                  <div className={`w-2 h-2 rounded-full ${
                    task.status === 'completed' ? 'bg-green-500' :
                    task.status === 'failed' ? 'bg-red-500' :
                    task.status === 'in_progress' ? 'bg-blue-500' :
                    'bg-yellow-500'
                  }`} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">
                      {task.name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {task.task_type} • {formatDate(task.created_at)}
                    </p>
                  </div>
                  <div className="flex items-center space-x-2">
                    {task.requires_approval && task.status === 'pending' && (
                      <Shield className="h-4 w-4 text-orange-500" />
                    )}
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      task.status === 'completed' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' :
                      task.status === 'failed' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' :
                      task.status === 'in_progress' ? 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200' :
                      'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
                    }`}>
                      {task.status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
              ))}
              {(!tasks || tasks.length === 0) && (
                <p className="text-sm text-muted-foreground text-center py-4">
                  No recent tasks found
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* System Status */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Activity className="h-5 w-5" />
              <span>System Status</span>
            </CardTitle>
            <CardDescription>
              Real-time system health and performance
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {/* LLM Service */}
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Bot className="h-4 w-4" />
                  <span className="text-sm">LLM Service</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className={`w-2 h-2 rounded-full ${
                    llmHealth?.status === 'healthy' ? 'bg-green-500' : 'bg-red-500'
                  }`} />
                  <span className="text-xs text-muted-foreground">
                    {llmHealth?.status === 'healthy' ? 'Online' : 'Offline'}
                  </span>
                </div>
              </div>

              {/* Worker Queues */}
              {workerStats?.queues && Object.entries(workerStats.queues).map(([name, queue]) => (
                <div key={name} className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Clock className="h-4 w-4" />
                    <span className="text-sm">{queue.name} Queue</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-muted-foreground">
                      {queue.length} jobs
                    </span>
                    <div className={`w-2 h-2 rounded-full ${
                      queue.failed_jobs > 0 ? 'bg-red-500' :
                      queue.length > 10 ? 'bg-yellow-500' :
                      'bg-green-500'
                    }`} />
                  </div>
                </div>
              ))}

              {/* Active Workers */}
              {workerStats?.workers && (
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <TrendingUp className="h-4 w-4" />
                    <span className="text-sm">Active Workers</span>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {workerStats.workers.filter(w => w.state === 'busy').length} / {workerStats.workers.length}
                  </span>
                </div>
              )}

              {/* Redis Status */}
              {workerStats?.redis_info && (
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Database className="h-4 w-4" />
                    <span className="text-sm">Redis Cache</span>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {workerStats.redis_info.used_memory_human}
                  </span>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Data Sources Overview */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Database className="h-5 w-5" />
            <span>Data Sources</span>
          </CardTitle>
          <CardDescription>
            Connected data sources and processing statistics
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {sources?.map((source) => (
              <div key={source.source_id} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center space-x-4">
                  <div className={`w-3 h-3 rounded-full ${
                    source.status === 'active' ? 'bg-green-500' :
                    source.status === 'error' ? 'bg-red-500' :
                    'bg-yellow-500'
                  }`} />
                  <div>
                    <p className="font-medium">{source.name}</p>
                    <p className="text-sm text-muted-foreground">
                      {source.source_type.replace('_', ' ')} • {source.total_documents} documents
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium">{source.total_chunks} chunks</p>
                  <p className="text-xs text-muted-foreground">
                    {source.last_ingestion ? formatDate(source.last_ingestion) : 'Never'}
                  </p>
                </div>
              </div>
            ))}
            {(!sources || sources.length === 0) && (
              <p className="text-sm text-muted-foreground text-center py-4">
                No data sources configured
              </p>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
