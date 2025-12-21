#!/usr/bin/env python3
"""
Zlecenie.net - Interactive CLI Client with DSL
================================================

Usage:
    python zlecenie-cli.py [--api-url URL]

DSL Commands:
    auth:
        login <email> [password]
        register <email> <password> <first_name> <last_name> [--business] [--nip=NIP]
        logout
        whoami
    
    orders:
        orders list [--category=SLUG] [--city=CITY] [--limit=N] [--page=N]
        orders search <query>
        order <id>
        order create "<title>" --description="<desc>" [--budget=N] [--category=ID]
        order publish <id>
        order cancel <id> [--reason="<reason>"]
        order analyze <id>
    
    offers:
        offers <order_id>
        offer <order_id> --price=N --message="<msg>" [--duration="<dur>"]
        offer accept <offer_id>
        offer reject <offer_id> [--reason="<reason>"]
        my offers
    
    escrow:
        escrow status <order_id>
        escrow fund <order_id> --amount=N
        escrow release <milestone_id>
    
    categories:
        categories
        category <slug>
    
    users:
        user <id>
        profile
        profile update --name="<name>" [--bio="<bio>"]
        verify --nip=<NIP>
    
    system:
        help [command]
        status
        config
        clear
        exit / quit
"""

import os
import sys
import json
import re
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime

try:
    import httpx
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.syntax import Syntax
    from rich.markdown import Markdown
    from rich import box
    from prompt_toolkit import PromptSession
    from prompt_toolkit.history import FileHistory
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
    from prompt_toolkit.completion import WordCompleter
except ImportError:
    print("Installing required packages...")
    os.system("pip install httpx rich prompt_toolkit")
    import httpx
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.syntax import Syntax
    from rich.markdown import Markdown
    from rich import box
    from prompt_toolkit import PromptSession
    from prompt_toolkit.history import FileHistory
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
    from prompt_toolkit.completion import WordCompleter

console = Console()

# ============================================
# Configuration
# ============================================

@dataclass
class Config:
    api_url: str = "http://localhost:18000"
    api_prefix: str = "/api/v1"
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    user: Optional[Dict] = None
    
    @property
    def base_url(self) -> str:
        return f"{self.api_url}{self.api_prefix}"
    
    def save(self, path: str = "~/.zlecenie-cli.json"):
        path = os.path.expanduser(path)
        with open(path, "w") as f:
            json.dump({
                "api_url": self.api_url,
                "access_token": self.access_token,
                "refresh_token": self.refresh_token,
                "user": self.user
            }, f)
    
    @classmethod
    def load(cls, path: str = "~/.zlecenie-cli.json") -> "Config":
        path = os.path.expanduser(path)
        config = cls()
        if os.path.exists(path):
            try:
                with open(path) as f:
                    data = json.load(f)
                    config.api_url = data.get("api_url", config.api_url)
                    config.access_token = data.get("access_token")
                    config.refresh_token = data.get("refresh_token")
                    config.user = data.get("user")
            except:
                pass
        return config

config = Config.load()

# ============================================
# HTTP Client
# ============================================

def get_headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if config.access_token:
        headers["Authorization"] = f"Bearer {config.access_token}"
    return headers

def api_request(method: str, endpoint: str, data: Dict = None, params: Dict = None) -> Dict:
    """Make API request with error handling."""
    url = f"{config.base_url}{endpoint}"
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.request(
                method=method,
                url=url,
                headers=get_headers(),
                json=data,
                params=params
            )
            
            if response.status_code == 401 and config.refresh_token:
                # Try to refresh token
                refresh_response = client.post(
                    f"{config.base_url}/auth/refresh",
                    json={"refresh_token": config.refresh_token}
                )
                if refresh_response.status_code == 200:
                    tokens = refresh_response.json()
                    config.access_token = tokens["access_token"]
                    config.refresh_token = tokens["refresh_token"]
                    config.save()
                    # Retry original request
                    response = client.request(
                        method=method,
                        url=url,
                        headers=get_headers(),
                        json=data,
                        params=params
                    )
            
            return {
                "status": response.status_code,
                "data": response.json() if response.content else None,
                "ok": 200 <= response.status_code < 300
            }
    except httpx.ConnectError:
        return {"status": 0, "data": {"error": f"Cannot connect to {config.api_url}"}, "ok": False}
    except Exception as e:
        return {"status": 0, "data": {"error": str(e)}, "ok": False}

# ============================================
# DSL Parser
# ============================================

def parse_args(args_str: str) -> tuple[List[str], Dict[str, str]]:
    """Parse command arguments and flags."""
    args = []
    kwargs = {}
    
    # Match quoted strings, --key=value, --flag, and plain words
    pattern = r'"([^"]+)"|--(\w+)=("[^"]+"|[^\s]+)|--(\w+)|(\S+)'
    
    for match in re.finditer(pattern, args_str):
        quoted, kv_key, kv_val, flag, word = match.groups()
        
        if quoted:
            args.append(quoted)
        elif kv_key and kv_val:
            kwargs[kv_key] = kv_val.strip('"')
        elif flag:
            kwargs[flag] = True
        elif word:
            args.append(word)
    
    return args, kwargs

# ============================================
# Command Handlers
# ============================================

def cmd_login(args: List[str], kwargs: Dict):
    """Login to zlecenie.net"""
    if len(args) < 1:
        console.print("[red]Usage: login <email> [password][/red]")
        return
    
    email = args[0]
    password = args[1] if len(args) > 1 else console.input("[dim]Password: [/dim]", password=True)
    
    with console.status("Logging in..."):
        result = api_request("POST", "/auth/login", {"email": email, "password": password})
    
    if result["ok"]:
        config.access_token = result["data"]["access_token"]
        config.refresh_token = result["data"]["refresh_token"]
        config.user = result["data"]["user"]
        config.save()
        console.print(f"[green]✓ Logged in as {config.user['display_name']}[/green]")
    else:
        console.print(f"[red]✗ Login failed: {result['data'].get('detail', 'Unknown error')}[/red]")

def cmd_logout(args: List[str], kwargs: Dict):
    """Logout from zlecenie.net"""
    config.access_token = None
    config.refresh_token = None
    config.user = None
    config.save()
    console.print("[yellow]Logged out[/yellow]")

def cmd_whoami(args: List[str], kwargs: Dict):
    """Show current user"""
    if not config.user:
        console.print("[yellow]Not logged in[/yellow]")
        return
    
    user = config.user
    table = Table(title="Current User", box=box.ROUNDED)
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    
    table.add_row("ID", user.get("id", "-"))
    table.add_row("Email", user.get("email", "-"))
    table.add_row("Name", user.get("display_name", "-"))
    table.add_row("Type", user.get("user_type", "-"))
    table.add_row("Status", user.get("verification_status", "-"))
    if user.get("company_name"):
        table.add_row("Company", user.get("company_name"))
    
    console.print(table)

def cmd_register(args: List[str], kwargs: Dict):
    """Register new account"""
    if len(args) < 4:
        console.print("[red]Usage: register <email> <password> <first_name> <last_name> [--business] [--nip=NIP][/red]")
        return
    
    data = {
        "email": args[0],
        "password": args[1],
        "first_name": args[2],
        "last_name": args[3],
        "user_type": "business" if kwargs.get("business") else "private"
    }
    
    if kwargs.get("nip"):
        data["nip"] = kwargs["nip"]
    
    with console.status("Registering..."):
        result = api_request("POST", "/auth/register", data)
    
    if result["ok"]:
        config.access_token = result["data"]["access_token"]
        config.refresh_token = result["data"]["refresh_token"]
        config.user = result["data"]["user"]
        config.save()
        console.print(f"[green]✓ Registered and logged in as {config.user['display_name']}[/green]")
    else:
        console.print(f"[red]✗ Registration failed: {result['data'].get('detail', 'Unknown error')}[/red]")

def cmd_orders_list(args: List[str], kwargs: Dict):
    """List orders"""
    params = {}
    if kwargs.get("category"):
        params["category_slug"] = kwargs["category"]
    if kwargs.get("city"):
        params["city"] = kwargs["city"]
    if kwargs.get("limit"):
        params["per_page"] = int(kwargs["limit"])
    if kwargs.get("page"):
        params["page"] = int(kwargs["page"])
    
    with console.status("Fetching orders..."):
        result = api_request("GET", "/orders", params=params)
    
    if not result["ok"]:
        console.print(f"[red]Error: {result['data']}[/red]")
        return
    
    orders = result["data"].get("orders", [])
    total = result["data"].get("total", 0)
    
    if not orders:
        console.print("[yellow]No orders found[/yellow]")
        return
    
    table = Table(title=f"Orders ({total} total)", box=box.ROUNDED)
    table.add_column("ID", style="dim", width=8)
    table.add_column("Title", style="cyan", max_width=40)
    table.add_column("Budget", justify="right", style="green")
    table.add_column("Status", style="yellow")
    table.add_column("Score", justify="right")
    table.add_column("City")
    
    for order in orders:
        budget = "-"
        if order.get("budget_max"):
            budget = f"{order['budget_max']:,.0f} PLN"
        
        table.add_row(
            order["id"][:8] + "...",
            order["title"][:40],
            budget,
            order.get("status", "-"),
            str(order.get("quality_score", 0)),
            order.get("city", order.get("location_type", "-"))
        )
    
    console.print(table)

def cmd_order_detail(order_id: str):
    """Show order details"""
    with console.status("Fetching order..."):
        result = api_request("GET", f"/orders/{order_id}")
    
    if not result["ok"]:
        console.print(f"[red]Error: {result['data']}[/red]")
        return
    
    order = result["data"]
    
    panel = Panel(
        f"""[bold cyan]{order['title']}[/bold cyan]

[dim]Reference:[/dim] {order.get('reference_number', '-')}
[dim]Status:[/dim] [yellow]{order.get('status', '-')}[/yellow]
[dim]Quality Score:[/dim] {order.get('quality_score', 0)}/100

[bold]Description:[/bold]
{order.get('description', 'No description')}

[dim]Budget:[/dim] [green]{order.get('budget_min', 0):,.0f} - {order.get('budget_max', 0):,.0f} PLN[/green]
[dim]Location:[/dim] {order.get('city', order.get('location_type', '-'))}
[dim]Urgency:[/dim] {order.get('urgency', '-')}
[dim]Views:[/dim] {order.get('views_count', 0)} | [dim]Offers:[/dim] {order.get('offers_count', 0)}
[dim]Created:[/dim] {order.get('created_at', '-')}
""",
        title=f"Order {order_id[:8]}...",
        box=box.ROUNDED
    )
    console.print(panel)

def cmd_order_create(args: List[str], kwargs: Dict):
    """Create new order"""
    if len(args) < 1:
        console.print("[red]Usage: order create \"<title>\" --description=\"<desc>\" [--budget=N][/red]")
        return
    
    if not config.access_token:
        console.print("[red]You must be logged in to create orders[/red]")
        return
    
    data = {
        "title": args[0],
        "description": kwargs.get("description", ""),
        "budget_type": "fixed",
        "location_type": kwargs.get("location", "remote"),
        "urgency": kwargs.get("urgency", "normal")
    }
    
    if kwargs.get("budget"):
        data["budget_max"] = float(kwargs["budget"])
    if kwargs.get("category"):
        data["category_id"] = kwargs["category"]
    
    with console.status("Creating order..."):
        result = api_request("POST", "/orders", data)
    
    if result["ok"]:
        order = result["data"]
        console.print(f"[green]✓ Order created: {order['id']}[/green]")
        console.print(f"  Reference: {order.get('reference_number')}")
        console.print(f"  Quality Score: {order.get('quality_score', 0)}/100")
    else:
        console.print(f"[red]✗ Failed: {result['data']}[/red]")

def cmd_order_publish(order_id: str):
    """Publish order"""
    with console.status("Publishing..."):
        result = api_request("POST", f"/orders/{order_id}/publish")
    
    if result["ok"]:
        console.print(f"[green]✓ Order published[/green]")
    else:
        console.print(f"[red]✗ Failed: {result['data']}[/red]")

def cmd_categories(args: List[str], kwargs: Dict):
    """List categories"""
    with console.status("Fetching categories..."):
        result = api_request("GET", "/categories")
    
    if not result["ok"]:
        console.print(f"[red]Error: {result['data']}[/red]")
        return
    
    categories = result["data"].get("categories", [])
    
    table = Table(title="Categories", box=box.ROUNDED)
    table.add_column("Slug", style="cyan")
    table.add_column("Name")
    table.add_column("Active Orders", justify="right", style="green")
    
    for cat in categories:
        table.add_row(
            cat["slug"],
            cat["name"],
            str(cat.get("active_orders", 0))
        )
    
    console.print(table)

def cmd_offers_list(order_id: str):
    """List offers for order"""
    with console.status("Fetching offers..."):
        result = api_request("GET", f"/offers/{order_id}")
    
    if not result["ok"]:
        console.print(f"[red]Error: {result['data']}[/red]")
        return
    
    offers = result["data"].get("offers", [])
    
    if not offers:
        console.print("[yellow]No offers yet[/yellow]")
        return
    
    table = Table(title=f"Offers for order {order_id[:8]}...", box=box.ROUNDED)
    table.add_column("ID", style="dim", width=8)
    table.add_column("Contractor")
    table.add_column("Price", justify="right", style="green")
    table.add_column("Status", style="yellow")
    table.add_column("Created")
    
    for offer in offers:
        table.add_row(
            offer["id"][:8] + "...",
            offer.get("contractor", {}).get("display_name", "-"),
            f"{offer.get('proposed_price', 0):,.0f} PLN",
            offer.get("status", "-"),
            offer.get("created_at", "-")[:10]
        )
    
    console.print(table)

def cmd_offer_create(order_id: str, kwargs: Dict):
    """Create offer"""
    if not kwargs.get("price") or not kwargs.get("message"):
        console.print("[red]Usage: offer <order_id> --price=N --message=\"<msg>\"[/red]")
        return
    
    data = {
        "message": kwargs["message"],
        "proposed_price": float(kwargs["price"]),
        "price_type": "fixed"
    }
    
    if kwargs.get("duration"):
        data["proposed_duration"] = kwargs["duration"]
    
    with console.status("Creating offer..."):
        result = api_request("POST", f"/offers/{order_id}", data)
    
    if result["ok"]:
        console.print(f"[green]✓ Offer submitted[/green]")
    else:
        console.print(f"[red]✗ Failed: {result['data']}[/red]")

def cmd_escrow_status(order_id: str):
    """Show escrow status"""
    with console.status("Fetching escrow status..."):
        result = api_request("GET", f"/escrow/{order_id}/status")
    
    if not result["ok"]:
        console.print(f"[red]Error: {result['data']}[/red]")
        return
    
    data = result["data"]
    
    panel = Panel(
        f"""[bold]Escrow Status:[/bold] [yellow]{data.get('escrow_status', '-')}[/yellow]

[dim]Total Amount:[/dim] [green]{data.get('escrow_amount', 0):,.2f} PLN[/green]
[dim]Funded:[/dim] {data.get('total_funded', 0):,.2f} PLN
[dim]Released:[/dim] {data.get('total_released', 0):,.2f} PLN
[dim]Pending:[/dim] {data.get('total_pending', 0):,.2f} PLN

[bold]Milestones:[/bold]
""" + "\n".join([
            f"  • {m['title']}: {m['amount']:,.0f} PLN [{m['status']}]"
            for m in data.get("milestones", [])
        ]),
        title=f"Escrow for {order_id[:8]}...",
        box=box.ROUNDED
    )
    console.print(panel)

def cmd_status(args: List[str], kwargs: Dict):
    """Show API status"""
    with console.status("Checking API..."):
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{config.api_url}/health")
                data = response.json()
                console.print(f"[green]✓ API is healthy[/green]")
                console.print(f"  App: {data.get('app', '-')}")
                console.print(f"  Version: {data.get('version', '-')}")
                console.print(f"  Environment: {data.get('environment', '-')}")
        except:
            console.print(f"[red]✗ Cannot connect to {config.api_url}[/red]")

def cmd_help(args: List[str], kwargs: Dict):
    """Show help"""
    console.print(Markdown(__doc__))

def cmd_config(args: List[str], kwargs: Dict):
    """Show current config"""
    console.print(f"[dim]API URL:[/dim] {config.api_url}")
    console.print(f"[dim]Logged in:[/dim] {'Yes' if config.access_token else 'No'}")
    if config.user:
        console.print(f"[dim]User:[/dim] {config.user.get('email')}")

# ============================================
# Command Router
# ============================================

def execute_command(cmd_line: str):
    """Parse and execute command."""
    cmd_line = cmd_line.strip()
    if not cmd_line:
        return
    
    parts = cmd_line.split(maxsplit=1)
    cmd = parts[0].lower()
    rest = parts[1] if len(parts) > 1 else ""
    args, kwargs = parse_args(rest)
    
    # Route commands
    if cmd == "login":
        cmd_login(args, kwargs)
    elif cmd == "logout":
        cmd_logout(args, kwargs)
    elif cmd == "whoami":
        cmd_whoami(args, kwargs)
    elif cmd == "register":
        cmd_register(args, kwargs)
    elif cmd == "orders":
        if args and args[0] == "list":
            cmd_orders_list(args[1:], kwargs)
        elif args and args[0] == "search":
            kwargs["search"] = " ".join(args[1:])
            cmd_orders_list([], kwargs)
        else:
            cmd_orders_list(args, kwargs)
    elif cmd == "order":
        if args and args[0] == "create":
            cmd_order_create(args[1:], kwargs)
        elif args and args[0] == "publish" and len(args) > 1:
            cmd_order_publish(args[1])
        elif args:
            cmd_order_detail(args[0])
        else:
            console.print("[red]Usage: order <id> | order create ... | order publish <id>[/red]")
    elif cmd == "categories":
        cmd_categories(args, kwargs)
    elif cmd == "category" and args:
        # Show single category
        with console.status("Fetching..."):
            result = api_request("GET", f"/categories/{args[0]}")
        if result["ok"]:
            console.print(result["data"])
    elif cmd == "offers" and args:
        cmd_offers_list(args[0])
    elif cmd == "offer":
        if args and args[0] == "accept" and len(args) > 1:
            result = api_request("POST", f"/offers/{args[1]}/accept")
            console.print("[green]✓ Offer accepted[/green]" if result["ok"] else f"[red]Error: {result['data']}[/red]")
        elif args and args[0] == "reject" and len(args) > 1:
            result = api_request("POST", f"/offers/{args[1]}/reject", {"reason": kwargs.get("reason", "")})
            console.print("[green]✓ Offer rejected[/green]" if result["ok"] else f"[red]Error: {result['data']}[/red]")
        elif args:
            cmd_offer_create(args[0], kwargs)
        else:
            console.print("[red]Usage: offer <order_id> --price=N --message=\"...\"[/red]")
    elif cmd == "my":
        if args and args[0] == "offers":
            with console.status("Fetching..."):
                result = api_request("GET", "/offers/my")
            if result["ok"]:
                offers = result["data"].get("offers", [])
                for o in offers:
                    console.print(f"• {o['id'][:8]}... - {o.get('proposed_price', 0):,.0f} PLN [{o.get('status')}]")
    elif cmd == "escrow":
        if args and args[0] == "status" and len(args) > 1:
            cmd_escrow_status(args[1])
        elif args and args[0] == "fund" and len(args) > 1:
            result = api_request("POST", "/escrow/fund", {
                "order_id": args[1],
                "amount": float(kwargs.get("amount", 0)),
                "payment_method": "card"
            })
            if result["ok"]:
                console.print(f"[green]✓ Payment intent created[/green]")
                console.print(f"  Client secret: {result['data'].get('client_secret', '-')[:20]}...")
            else:
                console.print(f"[red]Error: {result['data']}[/red]")
        elif args and args[0] == "release" and len(args) > 1:
            result = api_request("POST", "/escrow/release", {"milestone_id": args[1]})
            console.print("[green]✓ Funds released[/green]" if result["ok"] else f"[red]Error: {result['data']}[/red]")
        else:
            console.print("[red]Usage: escrow status <order_id> | escrow fund <order_id> --amount=N[/red]")
    elif cmd == "user" and args:
        with console.status("Fetching..."):
            result = api_request("GET", f"/users/{args[0]}")
        if result["ok"]:
            console.print(result["data"])
    elif cmd == "profile":
        if args and args[0] == "update":
            data = {}
            if kwargs.get("name"):
                data["display_name"] = kwargs["name"]
            if kwargs.get("bio"):
                data["bio"] = kwargs["bio"]
            result = api_request("PATCH", "/users/me", data)
            console.print("[green]✓ Profile updated[/green]" if result["ok"] else f"[red]Error: {result['data']}[/red]")
        else:
            cmd_whoami(args, kwargs)
    elif cmd == "verify" and kwargs.get("nip"):
        result = api_request("POST", "/users/me/verify-business", params={"nip": kwargs["nip"]})
        console.print("[green]✓ Verification started[/green]" if result["ok"] else f"[red]Error: {result['data']}[/red]")
    elif cmd == "status":
        cmd_status(args, kwargs)
    elif cmd == "config":
        cmd_config(args, kwargs)
    elif cmd == "help":
        cmd_help(args, kwargs)
    elif cmd == "clear":
        console.clear()
    elif cmd in ("exit", "quit", "q"):
        raise KeyboardInterrupt
    else:
        console.print(f"[red]Unknown command: {cmd}[/red]")
        console.print("[dim]Type 'help' for available commands[/dim]")

# ============================================
# Main REPL
# ============================================

def main():
    console.print(Panel.fit(
        "[bold cyan]Zlecenie.net[/bold cyan] CLI Client\n"
        "[dim]Type 'help' for commands, 'exit' to quit[/dim]",
        box=box.DOUBLE
    ))
    
    if config.user:
        console.print(f"[dim]Logged in as {config.user.get('email')}[/dim]")
    
    # Command completion
    commands = [
        "login", "logout", "whoami", "register",
        "orders", "order", "categories", "category",
        "offers", "offer", "my", "escrow",
        "user", "profile", "verify",
        "status", "config", "help", "clear", "exit"
    ]
    completer = WordCompleter(commands, ignore_case=True)
    
    session = PromptSession(
        history=FileHistory(os.path.expanduser("~/.zlecenie_history")),
        auto_suggest=AutoSuggestFromHistory(),
        completer=completer
    )
    
    while True:
        try:
            prompt = f"[bold green]zlecenie[/bold green]"
            if config.user:
                prompt += f"[dim]({config.user.get('email', '?').split('@')[0]})[/dim]"
            prompt += "> "
            
            cmd = session.prompt(console.render_str(prompt))
            execute_command(cmd)
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except EOFError:
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")

if __name__ == "__main__":
    main()
