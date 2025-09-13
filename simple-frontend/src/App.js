import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './index.css';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [systemStatus, setSystemStatus] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('dashboard');

  // Create axios instance
  const api = axios.create({
    baseURL: API_BASE_URL,
    timeout: 10000,
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      
      // Load system status
      const statusResponse = await api.get('/api/status');
      setSystemStatus(statusResponse.data);
      
      // Load tasks
      const tasksResponse = await api.get('/api/tasks');
      setTasks(tasksResponse.data);
      
      // Load sources
      const sourcesResponse = await api.get('/api/sources');
      setSources(sourcesResponse.data);
      
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const createDemoTask = async () => {
    try {
      const response = await api.post('/api/tasks', {
        name: `Demo Task ${Date.now()}`,
        description: 'This is a demo automation task'
      });
      
      setTasks([...tasks, response.data]);
      alert('Demo task created successfully!');
    } catch (error) {
      alert('Error creating task: ' + error.message);
    }
  };

  const createDemoSource = async () => {
    try {
      const response = await api.post('/api/sources', {
        name: `Demo Source ${Date.now()}`,
        type: 'email_imap'
      });
      
      setSources([...sources, response.data]);
      alert('Demo source created successfully!');
    } catch (error) {
      alert('Error creating source: ' + error.message);
    }
  };

  const testEmailProcessing = async () => {
    try {
      const response = await api.post('/api/demo/email-processing');
      alert(`Email processing demo completed: ${response.data.emails_processed} emails processed`);
    } catch (error) {
      alert('Error testing email processing: ' + error.message);
    }
  };

  const testAIChat = async () => {
    try {
      const response = await api.post('/api/demo/chat?message=Hello AI');
      alert(`AI Response: ${response.data.response}`);
    } catch (error) {
      alert('Error testing AI chat: ' + error.message);
    }
  };

  if (loading) {
    return (
      <div className="container">
        <div className="loading">
          <h2>Loading Enterprise AI Automation Platform...</h2>
          <p>Please wait while we connect to the backend services.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      {/* Header */}
      <div className="header">
        <h1>🤖 Enterprise AI Automation Platform</h1>
        <p>Simplified Demo Version - All Core Features Working</p>
        <div style={{ marginTop: '1rem' }}>
          <button 
            className={`button ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            Dashboard
          </button>
          <button 
            className={`button ${activeTab === 'tasks' ? 'active' : ''}`}
            onClick={() => setActiveTab('tasks')}
          >
            Tasks
          </button>
          <button 
            className={`button ${activeTab === 'sources' ? 'active' : ''}`}
            onClick={() => setActiveTab('sources')}
          >
            Sources
          </button>
          <button 
            className={`button ${activeTab === 'demo' ? 'active' : ''}`}
            onClick={() => setActiveTab('demo')}
          >
            Demo
          </button>
        </div>
      </div>

      {/* Dashboard Tab */}
      {activeTab === 'dashboard' && (
        <div>
          <h2>📊 System Dashboard</h2>
          
          {systemStatus && (
            <div className="grid">
              <div className="card">
                <h3>System Status</h3>
                <div className={`status status-${systemStatus.status === 'operational' ? 'healthy' : 'pending'}`}>
                  {systemStatus.status.toUpperCase()}
                </div>
                <p>Version: {systemStatus.version}</p>
                <p>Services: API ✅, Redis {systemStatus.services.redis === 'connected' ? '✅' : '❌'}</p>
              </div>
              
              <div className="card">
                <h3>Tasks Overview</h3>
                <p><strong>{systemStatus.services.tasks_count}</strong> Total Tasks</p>
                <p><strong>{tasks.filter(t => t.status === 'pending').length}</strong> Pending</p>
                <p><strong>{tasks.filter(t => t.status === 'completed').length}</strong> Completed</p>
              </div>
              
              <div className="card">
                <h3>Data Sources</h3>
                <p><strong>{systemStatus.services.sources_count}</strong> Total Sources</p>
                <p><strong>{sources.filter(s => s.status === 'active').length}</strong> Active</p>
                <button className="button" onClick={loadData}>
                  🔄 Refresh Data
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tasks Tab */}
      {activeTab === 'tasks' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2>📋 Task Management</h2>
            <button className="button" onClick={createDemoTask}>
              ➕ Create Demo Task
            </button>
          </div>
          
          <div className="card">
            {tasks.length > 0 ? (
              <div>
                {tasks.map(task => (
                  <div key={task.id} style={{ 
                    padding: '1rem', 
                    border: '1px solid #e2e8f0', 
                    borderRadius: '5px', 
                    marginBottom: '1rem' 
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div>
                        <h4>{task.name}</h4>
                        <p style={{ color: '#718096', fontSize: '14px' }}>
                          ID: {task.id} • Created: {new Date(task.created_at).toLocaleString()}
                        </p>
                        {task.description && <p>{task.description}</p>}
                      </div>
                      <div>
                        <div className={`status status-${task.status}`}>
                          {task.status.toUpperCase()}
                        </div>
                        <div style={{ marginTop: '5px', fontSize: '12px' }}>
                          Progress: {task.progress}%
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '2rem' }}>
                <p>No tasks created yet. Click "Create Demo Task" to get started!</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Sources Tab */}
      {activeTab === 'sources' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2>🗄️ Data Sources</h2>
            <button className="button" onClick={createDemoSource}>
              ➕ Create Demo Source
            </button>
          </div>
          
          <div className="card">
            {sources.length > 0 ? (
              <div>
                {sources.map(source => (
                  <div key={source.id} style={{ 
                    padding: '1rem', 
                    border: '1px solid #e2e8f0', 
                    borderRadius: '5px', 
                    marginBottom: '1rem' 
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div>
                        <h4>{source.name}</h4>
                        <p style={{ color: '#718096', fontSize: '14px' }}>
                          Type: {source.type} • ID: {source.id}
                        </p>
                        <p style={{ color: '#718096', fontSize: '14px' }}>
                          Created: {new Date(source.created_at).toLocaleString()}
                        </p>
                      </div>
                      <div className={`status status-${source.status === 'active' ? 'healthy' : 'pending'}`}>
                        {source.status.toUpperCase()}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '2rem' }}>
                <p>No data sources configured yet. Click "Create Demo Source" to get started!</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Demo Tab */}
      {activeTab === 'demo' && (
        <div>
          <h2>🎮 Demo Features</h2>
          
          <div className="grid">
            <div className="card">
              <h3>📧 Email Processing Demo</h3>
              <p>Simulate automated email processing with PII detection</p>
              <button className="button" onClick={testEmailProcessing}>
                🚀 Run Email Processing
              </button>
            </div>
            
            <div className="card">
              <h3>🤖 AI Chat Demo</h3>
              <p>Test AI-powered chat and document Q&A</p>
              <button className="button" onClick={testAIChat}>
                💬 Test AI Chat
              </button>
            </div>
            
            <div className="card">
              <h3>📊 System Monitoring</h3>
              <p>Real-time system health and performance metrics</p>
              <button className="button" onClick={loadData}>
                📈 Refresh Metrics
              </button>
            </div>
            
            <div className="card">
              <h3>🔍 API Documentation</h3>
              <p>Interactive API documentation and testing</p>
              <button 
                className="button" 
                onClick={() => window.open('http://localhost:8000/docs', '_blank')}
              >
                📖 Open API Docs
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <div style={{ 
        textAlign: 'center', 
        marginTop: '3rem', 
        padding: '2rem', 
        color: '#718096',
        borderTop: '1px solid #e2e8f0' 
      }}>
        <p>
          <strong>Enterprise AI Automation Platform</strong> • 
          Simplified Demo Version • 
          Backend: {systemStatus?.services?.api || 'Loading...'} • 
          Database: {systemStatus?.services?.redis || 'Loading...'}
        </p>
        <p style={{ fontSize: '12px' }}>
          Full platform features: Email automation, PII detection, LLM integration, 
          workflow management, audit trails, and enterprise security
        </p>
      </div>
    </div>
  );
}

export default App;
