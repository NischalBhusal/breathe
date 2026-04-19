"""
breathe - Terminal micro-break coach
Watches your keyboard idle time and interrupts with breathing/stretch sessions.
"""

import time
import os
import sys
import json
import random
import threading
import signal
from datetime import datetime, timedelta
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.live import Live
from rich.align import Align
from rich.columns import Columns
from rich import box
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.style import Style
from rich.rule import Rule

console = Console()

CONFIG_FILE = Path.home() / ".breathe_config.json"
LOG_FILE = Path.home() / ".breathe_log.json"

DEFAULT_CONFIG = {
    "interval_minutes": 45,
    "session_duration_seconds": 60,
    "skip_allowed_after_seconds": 10,
    "sound": True,
}

BREATHING_EXERCISES = [
    {
        "name": "Box Breathing",
        "desc": "Used by Navy SEALs to stay calm under pressure",
        "emoji": "🟦",
        "steps": [
            ("Inhale", 4, "Fill your lungs slowly through your nose"),
            ("Hold", 4, "Keep the air in, stay still"),
            ("Exhale", 4, "Release slowly through your mouth"),
            ("Hold", 4, "Empty lungs, pause before next breath"),
        ],
        "rounds": 4,
    },
    {
        "name": "4-7-8 Breathing",
        "desc": "Activates your parasympathetic nervous system instantly",
        "emoji": "🌊",
        "steps": [
            ("Inhale", 4, "Breathe in quietly through your nose"),
            ("Hold", 7, "Hold your breath completely"),
            ("Exhale", 8, "Exhale forcefully through your mouth"),
        ],
        "rounds": 3,
    },
    {
        "name": "Resonance Breathing",
        "desc": "5-second rhythm that maximizes heart rate variability",
        "emoji": "💙",
        "steps": [
            ("Inhale", 5, "Slow, steady breath in through nose"),
            ("Exhale", 5, "Slow, steady breath out through mouth"),
        ],
        "rounds": 6,
    },
]

STRETCH_EXERCISES = [
    {
        "name": "Neck Roll",
        "emoji": "🔄",
        "desc": "Releases tension from hours of screen time",
        "instructions": [
            "Drop your chin to your chest",
            "Slowly roll your head to the right shoulder",
            "Roll back to center, then to the left",
            "Repeat 3 times each side — go slow",
            "Feel the release in your trapezius",
        ],
        "duration": 45,
    },
    {
        "name": "Wrist & Finger Reset",
        "emoji": "🤲",
        "desc": "Prevents RSI from keyboard use",
        "instructions": [
            "Extend both arms in front of you",
            "Spread your fingers wide — hold 5 seconds",
            "Make tight fists — hold 5 seconds",
            "Rotate wrists in circles — 10 times each way",
            "Shake out your hands loosely",
        ],
        "duration": 40,
    },
    {
        "name": "Spinal Twist",
        "emoji": "🌀",
        "desc": "Decompresses your spine after sitting",
        "instructions": [
            "Sit upright at the edge of your chair",
            "Place right hand on left knee",
            "Twist gently to the left — look over shoulder",
            "Hold for 15 seconds, breathe deeply",
            "Switch sides and repeat",
        ],
        "duration": 45,
    },
    {
        "name": "Eye Reset — 20-20-20",
        "emoji": "👁️",
        "desc": "Reduces digital eye strain immediately",
        "instructions": [
            "Look away from your screen completely",
            "Find something 20 feet (6m) away",
            "Focus on it softly — don't strain",
            "Hold your gaze for 20 seconds",
            "Blink 10 times slowly, then return",
        ],
        "duration": 30,
    },
]


def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                return {**DEFAULT_CONFIG, **json.load(f)}
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def log_session(session_type, exercise_name, completed):
    log = []
    if LOG_FILE.exists():
        try:
            with open(LOG_FILE) as f:
                log = json.load(f)
        except Exception:
            pass
    log.append({
        "timestamp": datetime.now().isoformat(),
        "type": session_type,
        "exercise": exercise_name,
        "completed": completed,
    })
    # Keep last 100 sessions
    log = log[-100:]
    with open(LOG_FILE, "w") as f:
        json.dump(log, f, indent=2)


def bell():
    """Print terminal bell character"""
    sys.stdout.write("\a")
    sys.stdout.flush()


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def draw_breathing_circle(phase: str, progress: float, color: str) -> str:
    """Draw ASCII breathing circle based on phase"""
    sizes = {
        "expand": ["·", "○", "◯", "⬤"],
        "hold":   ["◉", "◉", "◉", "◉"],
        "shrink": ["⬤", "◯", "○", "·"],
    }
    idx = min(int(progress * 4), 3)
    if phase in ("Inhale",):
        char = sizes["expand"][idx]
    elif phase in ("Exhale",):
        char = sizes["shrink"][idx]
    else:
        char = sizes["hold"][idx]
    return char


def run_breathing_session(exercise: dict, skip_after: int = 10) -> bool:
    """Run a full breathing session. Returns True if completed."""
    clear()
    completed = False
    skip_available = False
    start_time = time.time()

    console.print()
    console.print(Align.center(
        Panel(
            f"[bold cyan]{exercise['emoji']}  {exercise['name']}[/bold cyan]\n"
            f"[dim]{exercise['desc']}[/dim]\n\n"
            f"[yellow]{exercise['rounds']} rounds  •  ~{sum(s[1] for s in exercise['steps']) * exercise['rounds']}s[/yellow]",
            border_style="cyan",
            padding=(1, 4),
        )
    ))
    console.print()
    time.sleep(2)

    for round_num in range(1, exercise["rounds"] + 1):
        for step_name, duration, tip in exercise["steps"]:
            elapsed_total = time.time() - start_time
            if elapsed_total > skip_after:
                skip_available = True

            colors = {
                "Inhale": "green",
                "Exhale": "blue",
                "Hold": "yellow",
            }
            color = colors.get(step_name, "white")

            with Live(refresh_per_second=10, screen=False) as live:
                step_start = time.time()
                while True:
                    elapsed = time.time() - step_start
                    if elapsed >= duration:
                        break
                    remaining = duration - elapsed
                    frac = elapsed / duration
                    circle = draw_breathing_circle(step_name, frac, color)

                    elapsed_total = time.time() - start_time
                    skip_msg = f"[dim]  (press Ctrl+C to skip — available in {max(0, int(skip_after - elapsed_total))}s)[/dim]" if not skip_available else "[dim]  (press Ctrl+C to skip)[/dim]"

                    content = Text.assemble(
                        "\n",
                        (f"  Round {round_num}/{exercise['rounds']}\n\n", "dim"),
                        (f"  {circle}  ", f"bold {color}"),
                        (f"{step_name}\n\n", f"bold {color}"),
                        (f"  {tip}\n\n", "italic dim"),
                        (f"  {'█' * int(frac * 20)}", color),
                        (f"{'░' * (20 - int(frac * 20))}", "dim"),
                        (f"  {int(remaining)}s\n", "white"),
                    )

                    panel = Panel(
                        Align.center(content),
                        border_style=color,
                        title=f"[bold]{exercise['name']}[/bold]",
                        subtitle=skip_msg,
                        padding=(0, 2),
                    )
                    live.update(Align.center(panel))
                    time.sleep(0.1)

        if round_num < exercise["rounds"]:
            console.print(Align.center(f"[dim]  ✓ Round {round_num} done — preparing next...[/dim]"))
            time.sleep(1)

    completed = True
    return completed


def run_stretch_session(exercise: dict, skip_after: int = 10) -> bool:
    """Run a stretch session. Returns True if completed."""
    clear()
    start_time = time.time()

    console.print()
    console.print(Align.center(
        Panel(
            f"[bold magenta]{exercise['emoji']}  {exercise['name']}[/bold magenta]\n"
            f"[dim]{exercise['desc']}[/dim]\n\n"
            f"[yellow]~{exercise['duration']} seconds[/yellow]",
            border_style="magenta",
            padding=(1, 4),
        )
    ))
    console.print()
    time.sleep(1.5)

    total = exercise["duration"]
    steps = exercise["instructions"]
    step_duration = total / len(steps)

    for i, instruction in enumerate(steps):
        elapsed_total = time.time() - start_time
        skip_available = elapsed_total > skip_after
        skip_msg = "[dim](Ctrl+C to skip)[/dim]" if skip_available else f"[dim](skip available in {max(0, int(skip_after - elapsed_total))}s)[/dim]"

        with Live(refresh_per_second=10) as live:
            step_start = time.time()
            while True:
                elapsed = time.time() - step_start
                if elapsed >= step_duration:
                    break
                frac = elapsed / step_duration
                remaining = step_duration - elapsed

                content = Text.assemble(
                    "\n",
                    (f"  Step {i+1} of {len(steps)}\n\n", "dim"),
                    (f"  {instruction}\n\n", "bold white"),
                    (f"  {'█' * int(frac * 24)}", "magenta"),
                    (f"{'░' * (24 - int(frac * 24))}", "dim"),
                    (f"  {int(remaining)}s\n", "white"),
                )

                panel = Panel(
                    Align.center(content),
                    border_style="magenta",
                    title=f"[bold]{exercise['emoji']} {exercise['name']}[/bold]",
                    subtitle=skip_msg,
                    padding=(0, 2),
                )
                live.update(Align.center(panel))
                time.sleep(0.1)

        console.print(Align.center(f"[green]  ✓ {instruction[:40]}[/green]"))
        time.sleep(0.3)

    return True


def show_break_prompt(config: dict) -> str:
    """Show the break announcement. Returns 'breathe', 'stretch', or 'skip'"""
    clear()
    bell()

    console.print()
    console.print(Rule("[bold yellow]⏰  Time for a Break[/bold yellow]", style="yellow"))
    console.print()
    console.print(Align.center(
        Panel(
            "[bold white]You've been working hard.[/bold white]\n"
            "[dim]A 60-second break now saves you hours of burnout later.[/dim]",
            border_style="yellow",
            padding=(1, 6),
        )
    ))
    console.print()

    table = Table(box=box.ROUNDED, border_style="dim", show_header=False, padding=(0, 2))
    table.add_column(justify="center")
    table.add_column(justify="left")
    table.add_column(justify="left")

    table.add_row("[bold cyan]1[/bold cyan]", "🧘  [bold]Breathe[/bold]", "[dim]Guided breathing exercise[/dim]")
    table.add_row("[bold magenta]2[/bold magenta]", "🤸  [bold]Stretch[/bold]", "[dim]Quick body stretch[/dim]")
    table.add_row("[bold red]3[/bold red]", "⏭️   [bold]Skip[/bold]", f"[dim](locked for {config['skip_allowed_after_seconds']}s)[/dim]")

    console.print(Align.center(table))
    console.print()

    # Lock skip for N seconds
    lock_until = time.time() + config["skip_allowed_after_seconds"]

    while True:
        remaining_lock = lock_until - time.time()
        if remaining_lock <= 0:
            console.print(Align.center("[dim]Enter choice (1/2/3): [/dim]"), end="")
        else:
            console.print(Align.center(f"[dim]Choose 1 or 2 (skip unlocks in {int(remaining_lock)}s): [/dim]"), end="")

        # Non-blocking input check
        import select
        if sys.stdin in select.select([sys.stdin], [], [], 0.5)[0]:
            choice = sys.stdin.readline().strip()
            if choice == "1":
                return "breathe"
            elif choice == "2":
                return "stretch"
            elif choice == "3":
                if time.time() >= lock_until:
                    return "skip"
                else:
                    console.print(Align.center(f"[red]  Skip locked for {int(lock_until - time.time())} more seconds.[/red]"))
        elif time.time() >= lock_until:
            # Auto-nudge after lock expires
            pass


def show_stats():
    """Show break history stats"""
    if not LOG_FILE.exists():
        console.print("[dim]No sessions logged yet. Run 'breathe watch' to start.[/dim]")
        return

    with open(LOG_FILE) as f:
        log = json.load(f)

    if not log:
        console.print("[dim]No sessions yet.[/dim]")
        return

    total = len(log)
    completed = sum(1 for s in log if s["completed"])
    skipped = total - completed
    breathe_count = sum(1 for s in log if s["type"] == "breathing")
    stretch_count = sum(1 for s in log if s["type"] == "stretch")

    # Last 7 days
    week_ago = datetime.now() - timedelta(days=7)
    recent = [s for s in log if datetime.fromisoformat(s["timestamp"]) > week_ago]

    console.print()
    console.print(Rule("[bold cyan]📊  breathe — Your Stats[/bold cyan]"))
    console.print()

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column(style="dim")
    table.add_column(style="bold white")

    table.add_row("Total sessions", str(total))
    table.add_row("Completed", f"[green]{completed}[/green]")
    table.add_row("Skipped", f"[red]{skipped}[/red]")
    table.add_row("Breathing sessions", f"[cyan]{breathe_count}[/cyan]")
    table.add_row("Stretch sessions", f"[magenta]{stretch_count}[/magenta]")
    table.add_row("This week", f"[yellow]{len(recent)}[/yellow]")

    console.print(Align.center(table))

    if log:
        last = log[-1]
        dt = datetime.fromisoformat(last["timestamp"])
        console.print()
        console.print(Align.center(f"[dim]Last session: {dt.strftime('%b %d %H:%M')} — {last['exercise']} ({'✓' if last['completed'] else '✗'})[/dim]"))

    console.print()


def watch_loop(config: dict):
    """Main watch loop — monitors idle and triggers breaks"""
    interval = config["interval_minutes"] * 60
    clear()

    console.print()
    console.print(Rule("[bold green]🧘  breathe is watching[/bold green]"))
    console.print()
    console.print(Align.center(
        f"[dim]Break every [bold white]{config['interval_minutes']} min[/bold white]  •  "
        f"Sessions ~[bold white]{config['session_duration_seconds']}s[/bold white]  •  "
        f"Ctrl+C to stop[/dim]"
    ))
    console.print()

    next_break = time.time() + interval

    try:
        with Live(refresh_per_second=1) as live:
            while True:
                remaining = next_break - time.time()
                if remaining <= 0:
                    live.stop()

                    # Pick exercise
                    choice = show_break_prompt(config)

                    if choice == "breathe":
                        exercise = random.choice(BREATHING_EXERCISES)
                        try:
                            completed = run_breathing_session(exercise, config["skip_allowed_after_seconds"])
                        except KeyboardInterrupt:
                            completed = False
                        log_session("breathing", exercise["name"], completed)

                    elif choice == "stretch":
                        exercise = random.choice(STRETCH_EXERCISES)
                        try:
                            completed = run_stretch_session(exercise, config["skip_allowed_after_seconds"])
                        except KeyboardInterrupt:
                            completed = False
                        log_session("stretch", exercise["name"], completed)

                    else:
                        log_session("skipped", "—", False)

                    # Done message
                    clear()
                    console.print()
                    if choice != "skip":
                        console.print(Align.center(Panel(
                            "[bold green]✓ Great job![/bold green]\n[dim]Back to work. You earned it.[/dim]",
                            border_style="green", padding=(1, 6)
                        )))
                    else:
                        console.print(Align.center(Panel(
                            "[bold yellow]Session skipped.[/bold yellow]\n[dim]Try not to skip the next one.[/dim]",
                            border_style="yellow", padding=(1, 6)
                        )))
                    console.print()
                    time.sleep(2)

                    next_break = time.time() + interval
                    live.start()

                mins = int(remaining // 60)
                secs = int(remaining % 60)
                now = datetime.now().strftime("%H:%M:%S")

                status = Table.grid(padding=(0, 2))
                status.add_column(justify="center")
                status.add_row(f"[dim]{now}[/dim]")
                status.add_row(f"[bold white]Next break in  [cyan]{mins:02d}:{secs:02d}[/cyan][/bold white]")
                status.add_row(f"[dim]{'▓' * int((1 - remaining/interval) * 30)}{'░' * int((remaining/interval) * 30)}[/dim]")

                live.update(Align.center(Panel(status, border_style="dim", padding=(1, 4))))
                time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n[dim]breathe stopped. Take care of yourself. 🧘[/dim]\n")


# ── CLI ──────────────────────────────────────────────────────────────────────

@click.group()
def cli():
    """🧘 breathe — Terminal micro-break coach"""
    pass


@cli.command()
@click.option("--interval", "-i", default=None, type=int, help="Minutes between breaks (default: 45)")
def watch(interval):
    """Start watching and trigger breaks automatically"""
    config = load_config()
    if interval:
        config["interval_minutes"] = interval
    watch_loop(config)


@cli.command()
@click.argument("type", type=click.Choice(["breathe", "stretch"]), default="breathe")
def now(type):
    """Trigger a session right now (breathe or stretch)"""
    config = load_config()
    try:
        if type == "breathe":
            exercise = random.choice(BREATHING_EXERCISES)
            completed = run_breathing_session(exercise, 5)
            log_session("breathing", exercise["name"], completed)
        else:
            exercise = random.choice(STRETCH_EXERCISES)
            completed = run_stretch_session(exercise, 5)
            log_session("stretch", exercise["name"], completed)
        clear()
        console.print(Align.center("\n[bold green]✓ Session complete! Well done.[/bold green]\n"))
    except KeyboardInterrupt:
        console.print("\n[dim]Session ended early.[/dim]\n")


@cli.command()
def stats():
    """Show your break history and streaks"""
    show_stats()


@cli.command()
@click.option("--interval", "-i", type=int, help="Minutes between breaks")
@click.option("--skip-lock", "-s", type=int, help="Seconds before skip is allowed")
def config(interval, skip_lock):
    """Configure breathe settings"""
    cfg = load_config()

    if interval:
        cfg["interval_minutes"] = interval
        console.print(f"[green]✓ Break interval set to {interval} minutes[/green]")
    if skip_lock:
        cfg["skip_allowed_after_seconds"] = skip_lock
        console.print(f"[green]✓ Skip lock set to {skip_lock} seconds[/green]")

    if not interval and not skip_lock:
        # Show current config
        console.print()
        console.print(Rule("[bold]⚙️  Current Config[/bold]"))
        for k, v in cfg.items():
            console.print(f"  [dim]{k}:[/dim] [white]{v}[/white]")
        console.print()
        console.print("[dim]Use --interval and --skip-lock to change settings[/dim]")
        console.print("[dim]Example: breathe config --interval 30 --skip-lock 15[/dim]\n")
        return

    save_config(cfg)


if __name__ == "__main__":
    cli()