"""Terminal UI helpers."""

from __future__ import annotations

# ANSI color codes
PURPLE = "\033[38;5;141m"
LIGHT_PURPLE = "\033[38;5;183m"
WHITE = "\033[97m"
GRAY = "\033[38;5;245m"
RED = "\033[38;5;210m"
LINE = "\033[38;5;99m"
BOLD = "\033[1m"
RESET = "\033[0m"


def banner() -> None:
    print(f"\n{PURPLE}{BOLD}")
    print("╭──────────────────────────────────────────────╮")
    print("│              Browser Agent                   │")
    print("╰──────────────────────────────────────────────╯")
    print(RESET)
    print(f"{GRAY}Autonomous Browser Automation{RESET}")
    print(f"{GRAY}Type 'exit' to quit{RESET}\n")


def section(title: str) -> None:
    print(f"\n{LINE}{'─' * 15} {LIGHT_PURPLE}{title}{LINE} {'─' * 15}{RESET}")


def success(message: str) -> None:
    print(f"{WHITE}✓ {message}{RESET}")


def info(message: str) -> None:
    print(f"{LIGHT_PURPLE}→ {message}{RESET}")


def error(message: str) -> None:
    print(f"{RED}✗ {message}{RESET}")


def prompt(text: str) -> str:
    return f"{LIGHT_PURPLE}{BOLD}{text}{RESET}"
