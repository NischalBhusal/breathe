# breathe

A terminal micro-break coach that monitors your keyboard idle time and interrupts with guided breathing or stretch sessions. Built for developers and terminal users who forget to take breaks.

---

## The Problem

You sit down to work, look up, and four hours have passed. No water, no movement, eyes burning. breathe fixes this by running quietly in the background and forcing a short, structured break at a set interval. The skip button is intentionally locked for the first few seconds so you actually pause before dismissing it.

---

## Features

- Countdown timer visible in the terminal between breaks
- Three breathing exercises: Box Breathing, 4-7-8, and Resonance Breathing
- Four stretch exercises: Neck Roll, Wrist Reset, Spinal Twist, and Eye 20-20-20
- Skip lock that prevents immediately dismissing a session
- Session logging stored locally as JSON
- Stats command showing completed vs skipped sessions
- Configurable break interval and skip lock duration
- Terminal bell notification when a break triggers
- Animated progress bars for each breath step and stretch instruction

---

## Requirements

- Python 3.8 or higher
- Dependencies listed in [requirements.txt](requirements.txt)

---

## Installation

Clone or download the script, then install dependencies:

```bash
python -m pip install -r requirements.txt
```

Make it executable and optionally move it to your PATH:

```bash
chmod +x breathe.py
mv breathe.py /usr/local/bin/breathe
```

---

## Usage

### Start watching

Runs the countdown and triggers breaks automatically based on the configured interval.

```bash
breathe watch
```

With a custom interval in minutes:

```bash
breathe watch --interval 30
breathe watch -i 30
```

### Trigger a session immediately

Useful for testing or taking a voluntary break outside the schedule.

```bash
breathe now breathe
breathe now stretch
```

### View stats

Shows total sessions, completed count, skipped count, session type breakdown, and the most recent session.

```bash
breathe stats
```

### Configure settings

View current configuration:

```bash
breathe config
```

Change the break interval and skip lock:

```bash
breathe config --interval 45 --skip-lock 15
```

Settings are saved to `~/.breathe_config.json`.

---

## Configuration Options

| Option | Default | Description |
|---|---|---|
| `interval_minutes` | 45 | Minutes between breaks |
| `session_duration_seconds` | 60 | Target session length |
| `skip_allowed_after_seconds` | 10 | How long skip is locked when a break triggers |
| `sound` | true | Terminal bell on break trigger |

---

## How It Works

breathe runs a countdown loop in the terminal. When the interval elapses, it clears the screen and presents a break prompt with three options: breathing, stretch, or skip. The skip option is locked for the first N seconds (default 10), requiring you to at least read the prompt before dismissing it.

Once you choose, a full-screen animated session runs with step-by-step instructions and a live progress bar for each phase. Sessions are logged to `~/.breathe_log.json` with a timestamp, exercise name, type, and whether you completed or exited early.

Exercises are selected randomly each time so sessions do not repeat in a predictable pattern.

---

## Exercises

### Breathing

**Box Breathing** — Four counts in, four hold, four out, four hold. Four rounds. Used to reduce acute stress and improve focus.

**4-7-8 Breathing** — Inhale for four, hold for seven, exhale for eight. Three rounds. Activates the parasympathetic nervous system.

**Resonance Breathing** — Five seconds in, five seconds out. Six rounds. Maximizes heart rate variability and promotes a calm, alert state.

### Stretches

**Neck Roll** — Slow head rolls targeting trapezius tension from screen time.

**Wrist and Finger Reset** — Finger spreads, fists, wrist rotations, and shake-out to prevent repetitive strain.

**Spinal Twist** — Seated spinal rotation to decompress the lower and mid back after prolonged sitting.

**Eye 20-20-20** — Look at something 20 feet away for 20 seconds. The standard intervention for digital eye strain.

---

## Data Storage

All data stays on your machine.

| File | Contents |
|---|---|
| `~/.breathe_config.json` | Your settings |
| `~/.breathe_log.json` | Session history, last 100 entries |

---

## Tips

Set a lower interval when starting out. 25 or 30 minutes feels aggressive at first but becomes natural within a week. Increase the skip lock to 20 or 30 seconds if you find yourself habitually skipping. Use `breathe now stretch` before a long meeting to reset before sitting again.

---

## License

MIT
