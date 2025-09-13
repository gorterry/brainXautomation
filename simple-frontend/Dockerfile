FROM nginx:alpine

# Copy the built static files
COPY public/ /usr/share/nginx/html/
COPY src/ /usr/share/nginx/html/

# Create a simple index.html that includes our React app
COPY <<EOF /usr/share/nginx/html/index.html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Enterprise AI Automation Platform</title>
    <script src="https://unpkg.com/react@18/umd/react.development.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
    <script src="https://unpkg.com/axios/dist/axios.min.js"></script>
    <style>
        body {
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background-color: #f0f2f5;
            color: #333;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 2rem;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 2rem;
        }
        .header h1 {
            margin: 0 0 0.5rem 0;
            font-size: 2.5rem;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
            margin: 2rem 0;
        }
        .card {
            background: white;
            padding: 1.5rem;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .card h3 {
            margin: 0 0 1rem 0;
            color: #2d3748;
        }
        .button {
            background: #4299e1;
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 1rem;
            margin: 0.25rem;
            transition: background-color 0.2s;
        }
        .button:hover {
            background: #3182ce;
        }
        .button.active {
            background: #2b6cb0;
        }
        .status {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.875rem;
            font-weight: 600;
            text-transform: uppercase;
        }
        .status-healthy {
            background: #c6f6d5;
            color: #22543d;
        }
        .status-pending {
            background: #fef5e7;
            color: #744210;
        }
        .loading {
            text-align: center;
            padding: 4rem 2rem;
        }
    </style>
</head>
<body>
    <div id="root">
        <div class="container">
            <div class="header">
                <h1>🤖 Enterprise AI Automation Platform</h1>
                <p>Simplified Demo Version - Ready for Testing</p>
            </div>
            
            <div class="grid">
                <div class="card">
                    <h3>📊 System Status</h3>
                    <div class="status status-healthy">OPERATIONAL</div>
                    <p>All core services are running</p>
                    <button class="button" onclick="testBackend()">🔄 Test Backend</button>
                </div>
                
                <div class="card">
                    <h3>📋 Task Management</h3>
                    <p>Create and manage automation tasks</p>
                    <button class="button" onclick="createTask()">➕ Create Demo Task</button>
                    <button class="button" onclick="listTasks()">📝 List Tasks</button>
                </div>
                
                <div class="card">
                    <h3>🗄️ Data Sources</h3>
                    <p>Configure data input connections</p>
                    <button class="button" onclick="createSource()">➕ Create Demo Source</button>
                    <button class="button" onclick="listSources()">📂 List Sources</button>
                </div>
                
                <div class="card">
                    <h3>🎮 Demo Features</h3>
                    <p>Test platform capabilities</p>
                    <button class="button" onclick="testEmailProcessing()">📧 Email Processing</button>
                    <button class="button" onclick="testAIChat()">💬 AI Chat</button>
                </div>
                
                <div class="card">
                    <h3>📖 API Documentation</h3>
                    <p>Interactive API explorer</p>
                    <button class="button" onclick="window.open('http://localhost:8000/docs', '_blank')">🔍 Open API Docs</button>
                    <button class="button" onclick="window.open('http://localhost:8000/healthz', '_blank')">❤️ Health Check</button>
                </div>
                
                <div class="card">
                    <h3>📈 System Monitoring</h3>
                    <p>Real-time metrics and logs</p>
                    <button class="button" onclick="getSystemStatus()">📊 System Status</button>
                    <button class="button" onclick="window.open('http://localhost:8000/api/status', '_blank')">🔍 View JSON</button>
                </div>
            </div>
            
            <div id="results" style="margin-top: 2rem;"></div>
        </div>
    </div>

    <script>
        const API_BASE = 'http://localhost:8000';
        const resultsDiv = document.getElementById('results');
        
        function showResult(title, data) {
            resultsDiv.innerHTML = '<div class="card"><h3>' + title + '</h3><pre style="background: #f7fafc; padding: 1rem; border-radius: 4px; overflow-x: auto;">' + JSON.stringify(data, null, 2) + '</pre></div>';
        }
        
        function showError(title, error) {
            resultsDiv.innerHTML = '<div class="card" style="border-left: 4px solid #e53e3e;"><h3 style="color: #e53e3e;">' + title + '</h3><p>' + error + '</p></div>';
        }
        
        async function testBackend() {
            try {
                const response = await axios.get(API_BASE + '/healthz');
                showResult('✅ Backend Health Check', response.data);
            } catch (error) {
                showError('❌ Backend Connection Failed', error.message);
            }
        }
        
        async function createTask() {
            try {
                const response = await axios.post(API_BASE + '/api/tasks', {
                    name: 'Demo Task ' + Date.now(),
                    description: 'Test automation task created from frontend'
                });
                showResult('✅ Task Created Successfully', response.data);
            } catch (error) {
                showError('❌ Task Creation Failed', error.message);
            }
        }
        
        async function listTasks() {
            try {
                const response = await axios.get(API_BASE + '/api/tasks');
                showResult('📋 Current Tasks', response.data);
            } catch (error) {
                showError('❌ Failed to Load Tasks', error.message);
            }
        }
        
        async function createSource() {
            try {
                const response = await axios.post(API_BASE + '/api/sources', {
                    name: 'Demo Source ' + Date.now(),
                    type: 'email_imap'
                });
                showResult('✅ Source Created Successfully', response.data);
            } catch (error) {
                showError('❌ Source Creation Failed', error.message);
            }
        }
        
        async function listSources() {
            try {
                const response = await axios.get(API_BASE + '/api/sources');
                showResult('🗄️ Current Sources', response.data);
            } catch (error) {
                showError('❌ Failed to Load Sources', error.message);
            }
        }
        
        async function testEmailProcessing() {
            try {
                const response = await axios.post(API_BASE + '/api/demo/email-processing');
                showResult('📧 Email Processing Demo', response.data);
            } catch (error) {
                showError('❌ Email Processing Failed', error.message);
            }
        }
        
        async function testAIChat() {
            try {
                const response = await axios.post(API_BASE + '/api/demo/chat?message=Hello from the frontend!');
                showResult('💬 AI Chat Demo', response.data);
            } catch (error) {
                showError('❌ AI Chat Failed', error.message);
            }
        }
        
        async function getSystemStatus() {
            try {
                const response = await axios.get(API_BASE + '/api/status');
                showResult('📈 System Status', response.data);
            } catch (error) {
                showError('❌ System Status Failed', error.message);
            }
        }
        
        // Test backend connection on page load
        window.onload = function() {
            setTimeout(testBackend, 1000);
        };
    </script>
</body>
</html>
EOF

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]