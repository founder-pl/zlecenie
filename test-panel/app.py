#!/usr/bin/env python3
"""
Zlecenie.net - Test Panel
=========================

Interactive testing panel with:
- User management (create, list, delete)
- API router testing
- Docker logs viewer
- Action generator
- CLI shell integration
"""

import os
import json
import subprocess
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import uuid4

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel

# Configuration
API_URL = os.getenv("API_URL", "http://backend:8000")
API_PREFIX = "/api/v1"

app = FastAPI(title="Zlecenie Test Panel", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store for test sessions
test_sessions: Dict[str, Dict] = {}

# DSL Action Log - stores all actions in reproducible format
dsl_action_log: List[Dict] = []


def log_dsl_action(action_type: str, params: Dict, result: Dict, session_id: str = None):
    """Log action in DSL format for replay."""
    dsl_entry = {
        "id": str(uuid4()),
        "timestamp": datetime.now().isoformat(),
        "action": action_type,
        "params": params,
        "result": {
            "ok": result.get("ok", False),
            "status": result.get("status"),
            "data_summary": _summarize_data(result.get("data")),
        },
        "session_id": session_id,
        # DSL command that can be replayed
        "dsl": _generate_dsl_command(action_type, params, session_id)
    }
    dsl_action_log.append(dsl_entry)
    # Keep only last 1000 entries
    if len(dsl_action_log) > 1000:
        dsl_action_log.pop(0)
    return dsl_entry


def _summarize_data(data: Any) -> Any:
    """Summarize response data for logging."""
    if data is None:
        return None
    if isinstance(data, dict):
        # Extract key identifiers
        summary = {}
        for key in ["id", "email", "user_id", "order_id", "session_id", "status", "message"]:
            if key in data:
                summary[key] = data[key]
        if "user" in data and isinstance(data["user"], dict):
            summary["user_email"] = data["user"].get("email")
            summary["user_id"] = data["user"].get("id")
        return summary if summary else {"keys": list(data.keys())[:5]}
    return str(data)[:100]


def _generate_dsl_command(action_type: str, params: Dict, session_id: str = None) -> str:
    """Generate DSL command string for replay."""
    if action_type == "create_user":
        return f"""{{
  "action": "create_user",
  "email": "{params.get('email', 'test@example.com')}",
  "password": "{params.get('password', 'TestPass123!')}",
  "user_type": "{params.get('user_type', 'private')}"
}}"""
    
    elif action_type == "login":
        return f"""{{
  "action": "login",
  "email": "{params.get('email')}",
  "password": "{params.get('password')}"
}}"""
    
    elif action_type == "api_request":
        cmd = {
            "action": "api_request",
            "method": params.get("method", "GET"),
            "endpoint": params.get("endpoint"),
        }
        if params.get("body"):
            cmd["body"] = params["body"]
        if session_id:
            cmd["session_id"] = session_id
        return json.dumps(cmd, indent=2)
    
    elif action_type == "create_order":
        return f"""{{
  "action": "create_order",
  "session_id": "{session_id}",
  "title": "{params.get('title', 'Test Order')}",
  "description": "{params.get('description', 'Test description')[:50]}...",
  "category_id": "{params.get('category_id')}"
}}"""
    
    elif action_type == "create_offer":
        return f"""{{
  "action": "create_offer",
  "session_id": "{session_id}",
  "order_id": "{params.get('order_id')}",
  "price": {params.get('price', 1000)}
}}"""
    
    elif action_type == "health_check":
        return '{"action": "health_check"}'
    
    elif action_type == "run_tests":
        return f'{{"action": "run_tests", "pattern": "{params.get("pattern", "")}"}}'
    
    else:
        return json.dumps({"action": action_type, "params": params}, indent=2)


# ============================================
# Schemas
# ============================================

class UserCreate(BaseModel):
    email: str
    password: str = "TestPass123!"
    first_name: str = "Test"
    last_name: str = "User"
    user_type: str = "private"
    company_name: Optional[str] = None
    nip: Optional[str] = None


class ApiRequest(BaseModel):
    method: str = "GET"
    endpoint: str
    body: Optional[Dict] = None
    headers: Optional[Dict] = None
    auth_token: Optional[str] = None


class ActionRequest(BaseModel):
    action: str
    params: Optional[Dict] = None


# ============================================
# API Client
# ============================================

async def api_request(
    method: str,
    endpoint: str,
    body: Dict = None,
    headers: Dict = None,
    auth_token: str = None
) -> Dict:
    """Make request to backend API."""
    url = f"{API_URL}{API_PREFIX}{endpoint}"
    
    req_headers = {"Content-Type": "application/json"}
    if auth_token:
        req_headers["Authorization"] = f"Bearer {auth_token}"
    if headers:
        req_headers.update(headers)
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method,
                url=url,
                json=body,
                headers=req_headers
            )
            
            return {
                "status": response.status_code,
                "data": response.json() if response.content else None,
                "headers": dict(response.headers),
                "time_ms": response.elapsed.total_seconds() * 1000,
                "ok": 200 <= response.status_code < 300
            }
    except httpx.ConnectError as e:
        return {"status": 0, "data": {"error": f"Connection failed: {str(e)}"}, "ok": False}
    except Exception as e:
        return {"status": 0, "data": {"error": str(e)}, "ok": False}


# ============================================
# User Management
# ============================================

@app.post("/api/users/create")
async def create_test_user(user: UserCreate):
    """Create a test user."""
    data = {
        "email": user.email,
        "password": user.password,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "user_type": user.user_type
    }
    
    if user.company_name:
        data["company_name"] = user.company_name
    if user.nip:
        data["nip"] = user.nip
    
    result = await api_request("POST", "/auth/register", data)
    
    session_id = None
    if result["ok"]:
        # Store session
        session_id = str(uuid4())
        test_sessions[session_id] = {
            "user": result["data"]["user"],
            "access_token": result["data"]["access_token"],
            "refresh_token": result["data"]["refresh_token"],
            "created_at": datetime.now().isoformat()
        }
        result["session_id"] = session_id
    
    # Log DSL action
    log_dsl_action("create_user", {
        "email": user.email,
        "password": user.password,
        "user_type": user.user_type,
        "first_name": user.first_name,
        "last_name": user.last_name
    }, result, session_id)
    
    return result


@app.post("/api/users/login")
async def login_user(email: str, password: str):
    """Login as existing user."""
    result = await api_request("POST", "/auth/login", {"email": email, "password": password})
    
    session_id = None
    if result["ok"]:
        session_id = str(uuid4())
        test_sessions[session_id] = {
            "user": result["data"]["user"],
            "access_token": result["data"]["access_token"],
            "refresh_token": result["data"]["refresh_token"],
            "created_at": datetime.now().isoformat()
        }
        result["session_id"] = session_id
    
    # Log DSL action
    log_dsl_action("login", {"email": email, "password": password}, result, session_id)
    
    return result


@app.get("/api/users/sessions")
async def list_sessions():
    """List active test sessions."""
    return {
        "sessions": [
            {
                "id": sid,
                "email": s["user"]["email"],
                "user_type": s["user"]["user_type"],
                "created_at": s["created_at"]
            }
            for sid, s in test_sessions.items()
        ]
    }


@app.delete("/api/users/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete test session."""
    if session_id in test_sessions:
        del test_sessions[session_id]
        return {"message": "Session deleted"}
    raise HTTPException(status_code=404, detail="Session not found")


@app.get("/api/users/sessions/{session_id}/token")
async def get_session_token(session_id: str):
    """Get access token for session."""
    if session_id not in test_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"access_token": test_sessions[session_id]["access_token"]}


# ============================================
# DSL Logs
# ============================================

@app.get("/api/dsl/logs")
async def get_dsl_logs(limit: int = Query(50, ge=1, le=500)):
    """Get DSL action logs for replay."""
    return {
        "logs": dsl_action_log[-limit:],
        "total": len(dsl_action_log)
    }


@app.get("/api/dsl/export")
async def export_dsl_logs():
    """Export all DSL logs as executable script."""
    commands = [entry["dsl"] for entry in dsl_action_log]
    return {
        "commands": commands,
        "count": len(commands),
        "export_format": "json_dsl"
    }


@app.post("/api/dsl/execute")
async def execute_dsl_command(command: Dict):
    """Execute a DSL command."""
    action = command.get("action")
    
    if action == "create_user":
        user = UserCreate(
            email=command.get("email", f"test_{uuid4().hex[:6]}@test.com"),
            password=command.get("password", "TestPass123!"),
            user_type=command.get("user_type", "private"),
            first_name=command.get("first_name", "Test"),
            last_name=command.get("last_name", "User")
        )
        return await create_test_user(user)
    
    elif action == "login":
        return await login_user(command.get("email"), command.get("password"))
    
    elif action == "api_request":
        req = ApiRequest(
            method=command.get("method", "GET"),
            endpoint=command.get("endpoint"),
            body=command.get("body"),
            auth_token=command.get("auth_token")
        )
        # Get token from session if provided
        if command.get("session_id") and command["session_id"] in test_sessions:
            req.auth_token = test_sessions[command["session_id"]]["access_token"]
        return await test_api_request(req)
    
    elif action == "health_check":
        return await generate_action(ActionRequest(action="health_check"))
    
    elif action == "run_tests":
        return await generate_action(ActionRequest(
            action="run_tests",
            params={"pattern": command.get("pattern", "")}
        ))
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown DSL action: {action}")


@app.delete("/api/dsl/logs")
async def clear_dsl_logs():
    """Clear all DSL logs."""
    global dsl_action_log
    count = len(dsl_action_log)
    dsl_action_log = []
    return {"message": f"Cleared {count} log entries"}


# ============================================
# API Testing
# ============================================

@app.post("/api/test/request")
async def test_api_request(req: ApiRequest):
    """Execute API request for testing."""
    result = await api_request(
        method=req.method,
        endpoint=req.endpoint,
        body=req.body,
        headers=req.headers,
        auth_token=req.auth_token
    )
    
    # Log DSL action
    log_dsl_action("api_request", {
        "method": req.method,
        "endpoint": req.endpoint,
        "body": req.body
    }, result)
    
    return result


@app.get("/api/test/routes")
async def list_routes():
    """List available API routes."""
    routes = [
        # Auth
        {"method": "POST", "path": "/auth/register", "description": "Register new user"},
        {"method": "POST", "path": "/auth/login", "description": "Login"},
        {"method": "POST", "path": "/auth/refresh", "description": "Refresh token"},
        {"method": "GET", "path": "/auth/me", "description": "Get current user", "auth": True},
        {"method": "POST", "path": "/auth/logout", "description": "Logout", "auth": True},
        
        # Users
        {"method": "GET", "path": "/users/{user_id}", "description": "Get user profile"},
        {"method": "PATCH", "path": "/users/me", "description": "Update profile", "auth": True},
        
        # Orders
        {"method": "GET", "path": "/orders", "description": "List orders"},
        {"method": "POST", "path": "/orders", "description": "Create order", "auth": True},
        {"method": "GET", "path": "/orders/{order_id}", "description": "Get order"},
        {"method": "PATCH", "path": "/orders/{order_id}", "description": "Update order", "auth": True},
        {"method": "POST", "path": "/orders/{order_id}/publish", "description": "Publish order", "auth": True},
        {"method": "POST", "path": "/orders/{order_id}/cancel", "description": "Cancel order", "auth": True},
        {"method": "POST", "path": "/orders/{order_id}/analyze", "description": "AI analyze order", "auth": True},
        
        # Offers
        {"method": "GET", "path": "/offers/{order_id}", "description": "List offers for order"},
        {"method": "POST", "path": "/offers/{order_id}", "description": "Create offer", "auth": True},
        {"method": "GET", "path": "/offers/my", "description": "My offers", "auth": True},
        {"method": "POST", "path": "/offers/{offer_id}/accept", "description": "Accept offer", "auth": True},
        {"method": "POST", "path": "/offers/{offer_id}/reject", "description": "Reject offer", "auth": True},
        
        # Categories
        {"method": "GET", "path": "/categories", "description": "List categories"},
        {"method": "GET", "path": "/categories/{slug}", "description": "Get category"},
        
        # Escrow
        {"method": "GET", "path": "/escrow/{order_id}/status", "description": "Escrow status", "auth": True},
        {"method": "POST", "path": "/escrow/fund", "description": "Fund escrow", "auth": True},
        {"method": "POST", "path": "/escrow/release", "description": "Release funds", "auth": True},
        
        # Admin
        {"method": "GET", "path": "/admin/dashboard", "description": "Admin dashboard", "auth": True},
        {"method": "GET", "path": "/admin/users", "description": "List users (admin)", "auth": True},
        {"method": "GET", "path": "/admin/orders", "description": "List orders (admin)", "auth": True},
    ]
    return {"routes": routes}


# ============================================
# Docker Logs
# ============================================

@app.get("/api/logs/{service}")
async def get_service_logs(
    service: str,
    lines: int = Query(100, ge=1, le=1000),
    since: Optional[str] = None
):
    """Get Docker logs for a service."""
    valid_services = ["backend", "frontend", "postgres", "redis", "celery-worker", "celery-beat"]
    
    if service not in valid_services:
        raise HTTPException(status_code=400, detail=f"Invalid service. Valid: {valid_services}")
    
    try:
        cmd = ["docker", "logs", f"zlecenie-{service}", "--tail", str(lines)]
        if since:
            cmd.extend(["--since", since])
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        return {
            "service": service,
            "logs": result.stdout + result.stderr,
            "lines": lines
        }
    except subprocess.TimeoutExpired:
        return {"service": service, "logs": "Timeout fetching logs", "error": True}
    except Exception as e:
        return {"service": service, "logs": str(e), "error": True}


@app.websocket("/ws/logs/{service}")
async def websocket_logs(websocket: WebSocket, service: str):
    """Stream Docker logs via WebSocket."""
    await websocket.accept()
    
    try:
        process = await asyncio.create_subprocess_exec(
            "docker", "logs", "-f", "--tail", "50", f"zlecenie-{service}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        while True:
            line = await process.stdout.readline()
            if not line:
                break
            await websocket.send_text(line.decode())
            
    except WebSocketDisconnect:
        if process:
            process.terminate()
    except Exception as e:
        await websocket.send_text(f"Error: {str(e)}")
    finally:
        await websocket.close()


@app.get("/api/services")
async def list_services():
    """List Docker services and their status."""
    services = ["backend", "frontend", "postgres", "redis", "celery-worker", "celery-beat", "adminer"]
    result = []
    
    for service in services:
        try:
            cmd_result = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Status}}", f"zlecenie-{service}"],
                capture_output=True,
                text=True,
                timeout=5
            )
            status = cmd_result.stdout.strip() if cmd_result.returncode == 0 else "not found"
        except:
            status = "unknown"
        
        result.append({"name": service, "status": status})
    
    return {"services": result}


# ============================================
# Action Generator
# ============================================

@app.post("/api/actions/generate")
async def generate_action(action: ActionRequest):
    """Generate test actions."""
    params = action.params or {}
    
    if action.action == "create_users":
        # Create multiple test users
        count = params.get("count", 5)
        results = []
        for i in range(count):
            user = UserCreate(
                email=f"testuser{i}_{uuid4().hex[:6]}@test.com",
                first_name=f"Test{i}",
                last_name="User"
            )
            result = await create_test_user(user)
            results.append(result)
        return {"action": "create_users", "count": count, "results": results}
    
    elif action.action == "create_order":
        # Create test order
        session_id = params.get("session_id")
        if not session_id or session_id not in test_sessions:
            raise HTTPException(status_code=400, detail="Valid session_id required")
        
        token = test_sessions[session_id]["access_token"]
        order_data = {
            "title": params.get("title", f"Test Order {uuid4().hex[:8]}"),
            "description": params.get("description", "This is a test order created by the test panel. " * 5),
            "budget_min": params.get("budget_min", 1000),
            "budget_max": params.get("budget_max", 5000),
            "budget_type": "fixed",
            "location_type": "remote",
            "urgency": "normal"
        }
        
        result = await api_request("POST", "/orders", order_data, auth_token=token)
        return {"action": "create_order", "result": result}
    
    elif action.action == "create_offer":
        # Create test offer
        session_id = params.get("session_id")
        order_id = params.get("order_id")
        
        if not session_id or session_id not in test_sessions:
            raise HTTPException(status_code=400, detail="Valid session_id required")
        if not order_id:
            raise HTTPException(status_code=400, detail="order_id required")
        
        token = test_sessions[session_id]["access_token"]
        offer_data = {
            "message": params.get("message", "I would like to complete this order. " * 5),
            "proposed_price": params.get("price", 3000),
            "price_type": "fixed",
            "proposed_duration": "2 weeks"
        }
        
        result = await api_request("POST", f"/offers/{order_id}", offer_data, auth_token=token)
        return {"action": "create_offer", "result": result}
    
    elif action.action == "seed_categories":
        # This would typically be done via CLI or migration
        return {"action": "seed_categories", "message": "Use 'make seed' command to seed categories"}
    
    elif action.action == "run_tests":
        # Run pytest
        try:
            result = subprocess.run(
                ["docker", "exec", "zlecenie-backend", "pytest", "tests/test_auth.py", "-v", "--tb=short"],
                capture_output=True,
                text=True,
                timeout=120
            )
            return {
                "action": "run_tests",
                "output": result.stdout + result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"action": "run_tests", "error": "Test timeout"}
    
    elif action.action == "health_check":
        # Check all services health
        results = {}
        
        # Backend
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{API_URL}/health")
                results["backend"] = resp.json()
        except:
            results["backend"] = {"status": "unhealthy"}
        
        # Redis
        try:
            result = subprocess.run(
                ["docker", "exec", "zlecenie-redis", "redis-cli", "ping"],
                capture_output=True,
                text=True,
                timeout=5
            )
            results["redis"] = {"status": "healthy" if "PONG" in result.stdout else "unhealthy"}
        except:
            results["redis"] = {"status": "unknown"}
        
        # Postgres
        try:
            result = subprocess.run(
                ["docker", "exec", "zlecenie-postgres", "pg_isready", "-U", "zlecenie"],
                capture_output=True,
                text=True,
                timeout=5
            )
            results["postgres"] = {"status": "healthy" if result.returncode == 0 else "unhealthy"}
        except:
            results["postgres"] = {"status": "unknown"}
        
        return {"action": "health_check", "results": results}
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {action.action}")


# ============================================
# CLI Shell
# ============================================

@app.post("/api/cli/execute")
async def execute_cli_command(command: str):
    """Execute CLI command."""
    # Parse and execute command similar to zlecenie-cli.py
    parts = command.strip().split()
    if not parts:
        return {"error": "Empty command"}
    
    cmd = parts[0].lower()
    args = parts[1:] if len(parts) > 1 else []
    
    # Map CLI commands to API calls
    if cmd == "status":
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{API_URL}/health")
                return {"output": json.dumps(resp.json(), indent=2), "ok": True}
        except Exception as e:
            return {"output": f"Error: {str(e)}", "ok": False}
    
    elif cmd == "users" and args and args[0] == "list":
        # List test sessions
        sessions = list(test_sessions.values())
        output = "Test Sessions:\n"
        for s in sessions:
            output += f"  - {s['user']['email']} ({s['user']['user_type']})\n"
        return {"output": output or "No sessions", "ok": True}
    
    elif cmd == "orders" and (not args or args[0] == "list"):
        result = await api_request("GET", "/orders")
        if result["ok"]:
            orders = result["data"].get("orders", [])
            output = f"Orders ({len(orders)}):\n"
            for o in orders:
                output += f"  - {o['id'][:8]}... | {o['title'][:30]} | {o['status']}\n"
            return {"output": output or "No orders", "ok": True}
        return {"output": f"Error: {result['data']}", "ok": False}
    
    elif cmd == "categories":
        result = await api_request("GET", "/categories")
        if result["ok"]:
            cats = result["data"].get("categories", [])
            output = "Categories:\n"
            for c in cats:
                output += f"  - {c['slug']}: {c['name']}\n"
            return {"output": output or "No categories", "ok": True}
        return {"output": f"Error: {result['data']}", "ok": False}
    
    elif cmd == "help":
        output = """Available commands:
  status          - Check API health
  users list      - List test sessions
  orders [list]   - List orders
  categories      - List categories
  logs <service>  - Show service logs
  test            - Run auth tests
  help            - Show this help
"""
        return {"output": output, "ok": True}
    
    elif cmd == "logs" and args:
        service = args[0]
        logs_result = await get_service_logs(service, lines=50)
        return {"output": logs_result.get("logs", ""), "ok": not logs_result.get("error")}
    
    elif cmd == "test":
        result = await generate_action(ActionRequest(action="run_tests"))
        return {"output": result.get("output", ""), "ok": result.get("returncode", 1) == 0}
    
    else:
        return {"output": f"Unknown command: {cmd}\nType 'help' for available commands", "ok": False}


# ============================================
# Frontend
# ============================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zlecenie.net - Test Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/vue@3/dist/vue.global.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; }
        .tab-active { border-bottom: 2px solid #3b82f6; color: #3b82f6; }
        pre { white-space: pre-wrap; word-wrap: break-word; }
        .log-container { max-height: 400px; overflow-y: auto; }
    </style>
</head>
<body class="bg-gray-900 text-gray-100 min-h-screen">
    <div id="app">
        <!-- Header -->
        <header class="bg-gray-800 border-b border-gray-700 px-6 py-4">
            <div class="flex items-center justify-between">
                <h1 class="text-2xl font-bold text-blue-400">🧪 Zlecenie.net Test Panel</h1>
                <div class="flex items-center gap-4">
                    <span class="text-sm text-gray-400">API: {{ apiUrl }}</span>
                    <button @click="healthCheck" class="px-3 py-1 bg-green-600 hover:bg-green-700 rounded text-sm">
                        Health Check
                    </button>
                </div>
            </div>
        </header>

        <!-- Tabs -->
        <nav class="bg-gray-800 px-6 border-b border-gray-700">
            <div class="flex gap-6">
                <button v-for="tab in tabs" :key="tab.id" 
                    @click="activeTab = tab.id"
                    :class="['py-3 px-1 text-sm font-medium', activeTab === tab.id ? 'tab-active' : 'text-gray-400 hover:text-gray-200']">
                    {{ tab.icon }} {{ tab.name }}
                </button>
            </div>
        </nav>

        <!-- Content -->
        <main class="p-6">
            <!-- Users Tab -->
            <div v-show="activeTab === 'users'" class="space-y-6">
                <div class="grid grid-cols-2 gap-6">
                    <!-- Create User -->
                    <div class="bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">➕ Create Test User</h2>
                        <div class="space-y-4">
                            <input v-model="newUser.email" placeholder="Email" class="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                            <input v-model="newUser.password" placeholder="Password" type="password" class="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                            <div class="grid grid-cols-2 gap-2">
                                <input v-model="newUser.first_name" placeholder="First Name" class="px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                                <input v-model="newUser.last_name" placeholder="Last Name" class="px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                            </div>
                            <select v-model="newUser.user_type" class="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                                <option value="private">Private</option>
                                <option value="business">Business</option>
                            </select>
                            <button @click="createUser" class="w-full py-2 bg-blue-600 hover:bg-blue-700 rounded font-medium">
                                Create User
                            </button>
                        </div>
                    </div>

                    <!-- Sessions -->
                    <div class="bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">👥 Active Sessions</h2>
                        <div class="space-y-2 max-h-64 overflow-y-auto">
                            <div v-for="session in sessions" :key="session.id" 
                                class="flex items-center justify-between p-3 bg-gray-700 rounded">
                                <div>
                                    <div class="font-medium">{{ session.email }}</div>
                                    <div class="text-sm text-gray-400">{{ session.user_type }}</div>
                                </div>
                                <div class="flex gap-2">
                                    <button @click="copyToken(session.id)" class="px-2 py-1 bg-gray-600 hover:bg-gray-500 rounded text-xs">
                                        Copy Token
                                    </button>
                                    <button @click="deleteSession(session.id)" class="px-2 py-1 bg-red-600 hover:bg-red-700 rounded text-xs">
                                        Delete
                                    </button>
                                </div>
                            </div>
                            <div v-if="sessions.length === 0" class="text-gray-500 text-center py-4">
                                No active sessions
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- API Testing Tab -->
            <div v-show="activeTab === 'api'" class="space-y-6">
                <div class="grid grid-cols-3 gap-6">
                    <!-- Request Builder -->
                    <div class="col-span-2 bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">🔧 API Request</h2>
                        <div class="space-y-4">
                            <div class="flex gap-2">
                                <select v-model="apiRequest.method" class="px-3 py-2 bg-gray-700 rounded border border-gray-600">
                                    <option>GET</option>
                                    <option>POST</option>
                                    <option>PATCH</option>
                                    <option>DELETE</option>
                                </select>
                                <input v-model="apiRequest.endpoint" placeholder="/endpoint" class="flex-1 px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none">
                                <button @click="sendRequest" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded font-medium">
                                    Send
                                </button>
                            </div>
                            <div>
                                <label class="block text-sm text-gray-400 mb-1">Auth Token (optional)</label>
                                <input v-model="apiRequest.auth_token" placeholder="Bearer token" class="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none font-mono text-sm">
                            </div>
                            <div>
                                <label class="block text-sm text-gray-400 mb-1">Request Body (JSON)</label>
                                <textarea v-model="apiRequest.body" rows="6" placeholder='{"key": "value"}' class="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none font-mono text-sm"></textarea>
                            </div>
                        </div>
                        
                        <!-- Response -->
                        <div v-if="apiResponse" class="mt-6">
                            <div class="flex items-center justify-between mb-2">
                                <h3 class="font-semibold">Response</h3>
                                <span :class="['px-2 py-1 rounded text-sm', apiResponse.ok ? 'bg-green-600' : 'bg-red-600']">
                                    {{ apiResponse.status }} ({{ apiResponse.time_ms?.toFixed(0) }}ms)
                                </span>
                            </div>
                            <pre class="p-4 bg-gray-900 rounded overflow-auto max-h-64 text-sm">{{ JSON.stringify(apiResponse.data, null, 2) }}</pre>
                        </div>
                    </div>

                    <!-- Routes List -->
                    <div class="bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">📋 Available Routes</h2>
                        <div class="space-y-2 max-h-96 overflow-y-auto">
                            <div v-for="route in routes" :key="route.path" 
                                @click="selectRoute(route)"
                                class="p-2 bg-gray-700 hover:bg-gray-600 rounded cursor-pointer">
                                <div class="flex items-center gap-2">
                                    <span :class="['px-1.5 py-0.5 rounded text-xs font-mono', methodColor(route.method)]">
                                        {{ route.method }}
                                    </span>
                                    <span class="text-sm font-mono">{{ route.path }}</span>
                                    <span v-if="route.auth" class="text-yellow-500 text-xs">🔒</span>
                                </div>
                                <div class="text-xs text-gray-400 mt-1">{{ route.description }}</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Logs Tab -->
            <div v-show="activeTab === 'logs'" class="space-y-6">
                <div class="bg-gray-800 rounded-lg p-6">
                    <div class="flex items-center justify-between mb-4">
                        <h2 class="text-lg font-semibold">📜 Docker Logs</h2>
                        <div class="flex gap-2">
                            <select v-model="selectedService" class="px-3 py-2 bg-gray-700 rounded border border-gray-600">
                                <option v-for="s in services" :key="s.name" :value="s.name">
                                    {{ s.name }} ({{ s.status }})
                                </option>
                            </select>
                            <input v-model.number="logLines" type="number" min="10" max="500" class="w-20 px-3 py-2 bg-gray-700 rounded border border-gray-600">
                            <button @click="fetchLogs" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded">
                                Fetch
                            </button>
                            <button @click="streamLogs" :class="['px-4 py-2 rounded', streaming ? 'bg-red-600' : 'bg-green-600']">
                                {{ streaming ? 'Stop' : 'Stream' }}
                            </button>
                        </div>
                    </div>
                    <div class="log-container bg-gray-900 rounded p-4 font-mono text-sm" ref="logContainer">
                        <pre>{{ logs }}</pre>
                    </div>
                </div>
            </div>

            <!-- Actions Tab -->
            <div v-show="activeTab === 'actions'" class="space-y-6">
                <div class="grid grid-cols-3 gap-6">
                    <div class="bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">⚡ Quick Actions</h2>
                        <div class="space-y-3">
                            <button @click="runAction('health_check')" class="w-full py-2 bg-green-600 hover:bg-green-700 rounded">
                                🏥 Health Check
                            </button>
                            <button @click="runAction('create_users', {count: 3})" class="w-full py-2 bg-blue-600 hover:bg-blue-700 rounded">
                                👥 Create 3 Test Users
                            </button>
                            <button @click="runAction('run_tests')" class="w-full py-2 bg-purple-600 hover:bg-purple-700 rounded">
                                🧪 Run Auth Tests
                            </button>
                            <button @click="runAction('seed_categories')" class="w-full py-2 bg-yellow-600 hover:bg-yellow-700 rounded">
                                📁 Seed Categories
                            </button>
                        </div>
                    </div>

                    <div class="col-span-2 bg-gray-800 rounded-lg p-6">
                        <h2 class="text-lg font-semibold mb-4">📊 Action Results</h2>
                        <pre class="p-4 bg-gray-900 rounded overflow-auto max-h-96 text-sm">{{ JSON.stringify(actionResult, null, 2) }}</pre>
                    </div>
                </div>
            </div>

            <!-- CLI Tab -->
            <div v-show="activeTab === 'cli'" class="space-y-6">
                <div class="bg-gray-800 rounded-lg p-6">
                    <h2 class="text-lg font-semibold mb-4">💻 CLI Shell</h2>
                    <div class="bg-gray-900 rounded p-4 font-mono text-sm">
                        <div class="max-h-96 overflow-y-auto mb-4" ref="cliOutput">
                            <div v-for="(line, i) in cliHistory" :key="i" class="mb-1">
                                <span class="text-green-400">zlecenie></span> {{ line.cmd }}
                                <pre :class="line.ok ? 'text-gray-300' : 'text-red-400'">{{ line.output }}</pre>
                            </div>
                        </div>
                        <div class="flex gap-2">
                            <span class="text-green-400">zlecenie></span>
                            <input v-model="cliCommand" @keyup.enter="executeCommand" 
                                placeholder="Type command (help for list)" 
                                class="flex-1 bg-transparent focus:outline-none">
                        </div>
                    </div>
                </div>
            </div>
        </main>

        <!-- Toast -->
        <div v-if="toast" class="fixed bottom-4 right-4 px-4 py-2 rounded shadow-lg" 
            :class="toast.type === 'error' ? 'bg-red-600' : 'bg-green-600'">
            {{ toast.message }}
        </div>
    </div>

    <script>
    const { createApp, ref, onMounted, nextTick } = Vue;

    createApp({
        setup() {
            const apiUrl = ref('""" + API_URL + """');
            const activeTab = ref('users');
            const tabs = [
                { id: 'users', name: 'Users', icon: '👥' },
                { id: 'api', name: 'API Testing', icon: '🔧' },
                { id: 'logs', name: 'Logs', icon: '📜' },
                { id: 'actions', name: 'Actions', icon: '⚡' },
                { id: 'cli', name: 'CLI', icon: '💻' }
            ];

            // Users
            const newUser = ref({
                email: `test_${Date.now()}@test.com`,
                password: 'TestPass123!',
                first_name: 'Test',
                last_name: 'User',
                user_type: 'private'
            });
            const sessions = ref([]);

            // API Testing
            const apiRequest = ref({ method: 'GET', endpoint: '/orders', body: '', auth_token: '' });
            const apiResponse = ref(null);
            const routes = ref([]);

            // Logs
            const services = ref([]);
            const selectedService = ref('backend');
            const logLines = ref(100);
            const logs = ref('');
            const streaming = ref(false);
            const logContainer = ref(null);
            let ws = null;

            // Actions
            const actionResult = ref(null);

            // CLI
            const cliCommand = ref('');
            const cliHistory = ref([]);
            const cliOutput = ref(null);

            // Toast
            const toast = ref(null);

            const showToast = (message, type = 'success') => {
                toast.value = { message, type };
                setTimeout(() => toast.value = null, 3000);
            };

            // API Methods
            const fetchSessions = async () => {
                const res = await fetch('/api/users/sessions');
                const data = await res.json();
                sessions.value = data.sessions;
            };

            const createUser = async () => {
                const res = await fetch('/api/users/create', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(newUser.value)
                });
                const data = await res.json();
                if (data.ok) {
                    showToast('User created!');
                    fetchSessions();
                    newUser.value.email = `test_${Date.now()}@test.com`;
                } else {
                    showToast(data.data?.detail || 'Error', 'error');
                }
            };

            const deleteSession = async (id) => {
                await fetch(`/api/users/sessions/${id}`, { method: 'DELETE' });
                fetchSessions();
            };

            const copyToken = async (id) => {
                const res = await fetch(`/api/users/sessions/${id}/token`);
                const data = await res.json();
                navigator.clipboard.writeText(data.access_token);
                showToast('Token copied!');
            };

            const fetchRoutes = async () => {
                const res = await fetch('/api/test/routes');
                const data = await res.json();
                routes.value = data.routes;
            };

            const selectRoute = (route) => {
                apiRequest.value.method = route.method;
                apiRequest.value.endpoint = route.path;
            };

            const sendRequest = async () => {
                let body = null;
                if (apiRequest.value.body) {
                    try {
                        body = JSON.parse(apiRequest.value.body);
                    } catch {
                        showToast('Invalid JSON body', 'error');
                        return;
                    }
                }
                
                const res = await fetch('/api/test/request', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        method: apiRequest.value.method,
                        endpoint: apiRequest.value.endpoint,
                        body: body,
                        auth_token: apiRequest.value.auth_token || null
                    })
                });
                apiResponse.value = await res.json();
            };

            const methodColor = (method) => {
                const colors = {
                    GET: 'bg-green-600',
                    POST: 'bg-blue-600',
                    PATCH: 'bg-yellow-600',
                    DELETE: 'bg-red-600'
                };
                return colors[method] || 'bg-gray-600';
            };

            const fetchServices = async () => {
                const res = await fetch('/api/services');
                const data = await res.json();
                services.value = data.services;
            };

            const fetchLogs = async () => {
                const res = await fetch(`/api/logs/${selectedService.value}?lines=${logLines.value}`);
                const data = await res.json();
                logs.value = data.logs;
                nextTick(() => {
                    if (logContainer.value) logContainer.value.scrollTop = logContainer.value.scrollHeight;
                });
            };

            const streamLogs = () => {
                if (streaming.value) {
                    if (ws) ws.close();
                    streaming.value = false;
                    return;
                }
                
                ws = new WebSocket(`ws://${window.location.host}/ws/logs/${selectedService.value}`);
                ws.onmessage = (e) => {
                    logs.value += e.data;
                    nextTick(() => {
                        if (logContainer.value) logContainer.value.scrollTop = logContainer.value.scrollHeight;
                    });
                };
                ws.onclose = () => streaming.value = false;
                streaming.value = true;
            };

            const runAction = async (action, params = {}) => {
                const res = await fetch('/api/actions/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ action, params })
                });
                actionResult.value = await res.json();
                if (action === 'create_users') fetchSessions();
            };

            const healthCheck = () => runAction('health_check');

            const executeCommand = async () => {
                if (!cliCommand.value.trim()) return;
                
                const res = await fetch('/api/cli/execute', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(cliCommand.value)
                });
                const data = await res.json();
                
                cliHistory.value.push({
                    cmd: cliCommand.value,
                    output: data.output,
                    ok: data.ok
                });
                cliCommand.value = '';
                
                nextTick(() => {
                    if (cliOutput.value) cliOutput.value.scrollTop = cliOutput.value.scrollHeight;
                });
            };

            onMounted(() => {
                fetchSessions();
                fetchRoutes();
                fetchServices();
            });

            return {
                apiUrl, activeTab, tabs, toast,
                newUser, sessions, createUser, deleteSession, copyToken,
                apiRequest, apiResponse, routes, selectRoute, sendRequest, methodColor,
                services, selectedService, logLines, logs, streaming, logContainer,
                fetchLogs, streamLogs,
                actionResult, runAction, healthCheck,
                cliCommand, cliHistory, cliOutput, executeCommand
            };
        }
    }).mount('#app');
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve test panel UI."""
    return HTML_TEMPLATE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
