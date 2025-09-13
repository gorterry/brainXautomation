'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { taskAPI, formatDate, getPriorityLabel, getPriorityColor, getStatusColor } from '@/lib/api'
import { 
  CheckSquare, 
  Plus, 
  Search, 
  Filter,
  MoreHorizontal,
  Play,
  Pause,
  X,
  Eye,
  RefreshCw
} from 'lucide-react'
import toast from 'react-hot-toast'

export default function TasksPage() {
  const queryClient = useQueryClient()
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [typeFilter, setTypeFilter] = useState<string>('all')

  // Fetch tasks
  const { data: tasks, isLoading, refetch } = useQuery({
    queryKey: ['tasks', 'list', { status: statusFilter !== 'all' ? statusFilter : undefined }],
    queryFn: () => taskAPI.list({ 
      limit: 100,
      status: statusFilter !== 'all' ? statusFilter : undefined
    }),
    select: (response) => response.data
  })

  // Filter tasks based on search and filters
  const filteredTasks = tasks?.filter(task => {
    const matchesSearch = !searchTerm || 
      task.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      task.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      task.task_id.includes(searchTerm)
    
    const matchesType = typeFilter === 'all' || task.task_type === typeFilter
    
    return matchesSearch && matchesType
  })

  // Cancel task mutation
  const cancelMutation = useMutation({
    mutationFn: (taskId: string) => taskAPI.cancel(taskId),
    onSuccess: () => {
      toast.success('Task cancelled successfully')
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
    },
    onError: (error: any) => {
      toast.error(`Failed to cancel task: ${error.response?.data?.detail || error.message}`)
    }
  })

  const handleCancelTask = (taskId: string) => {
    if (confirm('Are you sure you want to cancel this task?')) {
      cancelMutation.mutate(taskId)
    }
  }

  const getStatusBadge = (status: string) => {
    const color = getStatusColor(status)
    return (
      <Badge 
        variant={color === 'red' ? 'destructive' : color === 'green' ? 'default' : 'secondary'}
        className={`status-${status.replace('_', '-')}`}
      >
        {status.replace('_', ' ')}
      </Badge>
    )
  }

  const getPriorityBadge = (priority: number) => {
    const color = getPriorityColor(priority)
    const label = getPriorityLabel(priority)
    return (
      <Badge 
        variant={color === 'red' ? 'destructive' : 'secondary'}
        className={`priority-${color}`}
      >
        {label}
      </Badge>
    )
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Tasks</h1>
          <p className="text-muted-foreground">
            Monitor and manage automation tasks
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button onClick={() => refetch()} variant="outline" size="sm">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            New Task
          </Button>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search tasks..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-full sm:w-[180px]">
                <SelectValue placeholder="Filter by status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                <SelectItem value="pending">Pending</SelectItem>
                <SelectItem value="in_progress">In Progress</SelectItem>
                <SelectItem value="completed">Completed</SelectItem>
                <SelectItem value="failed">Failed</SelectItem>
                <SelectItem value="cancelled">Cancelled</SelectItem>
              </SelectContent>
            </Select>
            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger className="w-full sm:w-[180px]">
                <SelectValue placeholder="Filter by type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="DATA_INGESTION">Data Ingestion</SelectItem>
                <SelectItem value="EMAIL_PROCESSING">Email Processing</SelectItem>
                <SelectItem value="DOCUMENT_ANALYSIS">Document Analysis</SelectItem>
                <SelectItem value="PII_REDACTION">PII Redaction</SelectItem>
                <SelectItem value="EMBEDDING_GENERATION">Embedding Generation</SelectItem>
                <SelectItem value="WORKFLOW_EXECUTION">Workflow Execution</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Tasks Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <CheckSquare className="h-5 w-5" />
            <span>Task List</span>
          </CardTitle>
          <CardDescription>
            {filteredTasks?.length || 0} tasks found
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {filteredTasks?.map((task) => (
              <div 
                key={task.task_id}
                className="flex items-center justify-between p-4 border rounded-lg hover:bg-muted/50 transition-colors"
              >
                <div className="flex items-center space-x-4 flex-1">
                  <div className="flex flex-col space-y-1">
                    <div className="flex items-center space-x-2">
                      <h3 className="font-medium">{task.name}</h3>
                      {task.requires_approval && (
                        <Badge variant="outline" className="text-xs">
                          Requires Approval
                        </Badge>
                      )}
                    </div>
                    <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                      <span>ID: {task.task_id.slice(0, 8)}...</span>
                      <span>{task.task_type.replace('_', ' ')}</span>
                      <span>Created: {formatDate(task.created_at)}</span>
                    </div>
                    {task.description && (
                      <p className="text-sm text-muted-foreground line-clamp-1">
                        {task.description}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-center space-x-4">
                  {/* Progress */}
                  {task.status === 'in_progress' && (
                    <div className="flex items-center space-x-2">
                      <div className="w-24 bg-muted rounded-full h-2">
                        <div 
                          className="bg-primary h-2 rounded-full transition-all"
                          style={{ width: `${task.progress}%` }}
                        />
                      </div>
                      <span className="text-xs text-muted-foreground min-w-[3rem]">
                        {task.progress}%
                      </span>
                    </div>
                  )}

                  {/* Priority */}
                  {getPriorityBadge(task.priority)}

                  {/* Status */}
                  {getStatusBadge(task.status)}

                  {/* Actions */}
                  <div className="flex items-center space-x-1">
                    <Button variant="ghost" size="sm">
                      <Eye className="h-4 w-4" />
                    </Button>
                    {(task.status === 'pending' || task.status === 'in_progress') && (
                      <Button 
                        variant="ghost" 
                        size="sm"
                        onClick={() => handleCancelTask(task.task_id)}
                        disabled={cancelMutation.isPending}
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}

            {(!filteredTasks || filteredTasks.length === 0) && (
              <div className="text-center py-12">
                <CheckSquare className="mx-auto h-12 w-12 text-muted-foreground" />
                <h3 className="mt-2 text-sm font-semibold">No tasks found</h3>
                <p className="mt-1 text-sm text-muted-foreground">
                  {searchTerm || statusFilter !== 'all' || typeFilter !== 'all'
                    ? 'Try adjusting your search criteria.'
                    : 'Get started by creating your first automation task.'
                  }
                </p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
