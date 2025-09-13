'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { taskAPI, formatDate, getPriorityLabel, getPriorityColor } from '@/lib/api'
import { 
  Shield, 
  CheckCircle, 
  XCircle, 
  Clock, 
  AlertTriangle, 
  User,
  FileText,
  ChevronRight
} from 'lucide-react'
import toast from 'react-hot-toast'

export default function ApprovalsPage() {
  const { data: session } = useSession()
  const queryClient = useQueryClient()
  const [selectedTask, setSelectedTask] = useState<string | null>(null)

  // Fetch pending approval tasks
  const { data: pendingTasks, isLoading } = useQuery({
    queryKey: ['tasks', 'approvals'],
    queryFn: () => taskAPI.list({ status: 'pending' }),
    select: (response) => response.data.filter(task => task.requires_approval)
  })

  // Approve task mutation
  const approveMutation = useMutation({
    mutationFn: ({ taskId, approvedBy }: { taskId: string; approvedBy: string }) =>
      taskAPI.approve(taskId, approvedBy),
    onSuccess: (_, { taskId }) => {
      toast.success('Task approved successfully')
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      setSelectedTask(null)
    },
    onError: (error: any) => {
      toast.error(`Failed to approve task: ${error.response?.data?.detail || error.message}`)
    }
  })

  // Cancel task mutation
  const cancelMutation = useMutation({
    mutationFn: (taskId: string) => taskAPI.cancel(taskId),
    onSuccess: () => {
      toast.success('Task cancelled successfully')
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      setSelectedTask(null)
    },
    onError: (error: any) => {
      toast.error(`Failed to cancel task: ${error.response?.data?.detail || error.message}`)
    }
  })

  const handleApprove = (taskId: string) => {
    if (!session?.user?.name) {
      toast.error('User information not available')
      return
    }
    
    approveMutation.mutate({ 
      taskId, 
      approvedBy: session.user.name 
    })
  }

  const handleCancel = (taskId: string) => {
    cancelMutation.mutate(taskId)
  }

  const selectedTaskData = pendingTasks?.find(t => t.task_id === selectedTask)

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
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Human-in-the-Loop Approvals</h1>
        <p className="text-muted-foreground">
          Review and approve tasks that require human oversight
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Approvals</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{pendingTasks?.length || 0}</div>
            <p className="text-xs text-muted-foreground">
              Awaiting your review
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">High Priority</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {pendingTasks?.filter(t => t.priority <= 3).length || 0}
            </div>
            <p className="text-xs text-muted-foreground">
              Urgent tasks requiring attention
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Your Role</CardTitle>
            <User className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-lg font-bold">{session?.user?.name}</div>
            <p className="text-xs text-muted-foreground">
              {session?.user?.roles?.join(', ') || 'User'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Tasks List */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Shield className="h-5 w-5" />
                <span>Pending Approvals</span>
              </CardTitle>
              <CardDescription>
                Tasks requiring human review and approval
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {pendingTasks?.map((task) => (
                  <div 
                    key={task.task_id} 
                    className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                      selectedTask === task.task_id 
                        ? 'border-primary bg-primary/5' 
                        : 'hover:bg-muted/50'
                    }`}
                    onClick={() => setSelectedTask(task.task_id)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <div className={`w-3 h-3 rounded-full priority-${getPriorityColor(task.priority)}`} />
                        <div>
                          <p className="font-medium">{task.name}</p>
                          <p className="text-sm text-muted-foreground">
                            {task.task_type.replace('_', ' ')} • Created {formatDate(task.created_at)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Badge variant={getPriorityColor(task.priority) === 'red' ? 'destructive' : 'secondary'}>
                          {getPriorityLabel(task.priority)} Priority
                        </Badge>
                        <ChevronRight className="h-4 w-4 text-muted-foreground" />
                      </div>
                    </div>
                    
                    {task.description && (
                      <p className="text-sm text-muted-foreground mt-2 line-clamp-2">
                        {task.description}
                      </p>
                    )}
                  </div>
                ))}
                
                {(!pendingTasks || pendingTasks.length === 0) && (
                  <div className="text-center py-12">
                    <Shield className="mx-auto h-12 w-12 text-muted-foreground" />
                    <h3 className="mt-2 text-sm font-semibold">No pending approvals</h3>
                    <p className="mt-1 text-sm text-muted-foreground">
                      All tasks are either approved or don't require approval.
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Task Details */}
        <div>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <FileText className="h-5 w-5" />
                <span>Task Details</span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {selectedTaskData ? (
                <div className="space-y-6">
                  {/* Basic Info */}
                  <div>
                    <h3 className="font-medium mb-2">{selectedTaskData.name}</h3>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Type:</span>
                        <span>{selectedTaskData.task_type.replace('_', ' ')}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Priority:</span>
                        <Badge variant={getPriorityColor(selectedTaskData.priority) === 'red' ? 'destructive' : 'secondary'}>
                          {getPriorityLabel(selectedTaskData.priority)}
                        </Badge>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Created:</span>
                        <span>{formatDate(selectedTaskData.created_at)}</span>
                      </div>
                    </div>
                  </div>

                  {/* Description */}
                  {selectedTaskData.description && (
                    <div>
                      <h4 className="font-medium mb-2">Description</h4>
                      <p className="text-sm text-muted-foreground">
                        {selectedTaskData.description}
                      </p>
                    </div>
                  )}

                  {/* Parameters */}
                  {Object.keys(selectedTaskData.parameters || {}).length > 0 && (
                    <div>
                      <h4 className="font-medium mb-2">Parameters</h4>
                      <div className="bg-muted rounded-lg p-3">
                        <pre className="text-xs text-muted-foreground overflow-x-auto">
                          {JSON.stringify(selectedTaskData.parameters, null, 2)}
                        </pre>
                      </div>
                    </div>
                  )}

                  {/* Approval Actions */}
                  <div className="space-y-3 pt-4 border-t">
                    <Button
                      onClick={() => handleApprove(selectedTaskData.task_id)}
                      disabled={approveMutation.isPending}
                      className="w-full"
                    >
                      <CheckCircle className="h-4 w-4 mr-2" />
                      {approveMutation.isPending ? 'Approving...' : 'Approve Task'}
                    </Button>
                    
                    <Button
                      variant="destructive"
                      onClick={() => handleCancel(selectedTaskData.task_id)}
                      disabled={cancelMutation.isPending}
                      className="w-full"
                    >
                      <XCircle className="h-4 w-4 mr-2" />
                      {cancelMutation.isPending ? 'Cancelling...' : 'Cancel Task'}
                    </Button>
                  </div>

                  {/* Approval Info */}
                  <div className="text-xs text-muted-foreground bg-muted rounded-lg p-3">
                    <p className="font-medium mb-1">Approval Guidelines:</p>
                    <ul className="space-y-1">
                      <li>• Review task parameters carefully</li>
                      <li>• Ensure compliance with data policies</li>
                      <li>• Check for PII handling requirements</li>
                      <li>• Verify resource allocation is appropriate</li>
                    </ul>
                  </div>
                </div>
              ) : (
                <div className="text-center py-12">
                  <FileText className="mx-auto h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-sm text-muted-foreground">
                    Select a task to view details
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
