"""Entry point — interactive ReAct browser agent."""

from __future__ import annotations

import argparse
import asyncio
import sys
import uuid

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from config import config

from agent.assignment import run_assignment
from agent.react_agent import create_agent, create_model, enhance_query
from cli import ui
from logger import setup_logging
from tools import browser_tools as browser


def is_exit_command(text: str) -> bool:
    return text.strip().lower() in {"exit", "quit", "q"}


def _tool_name_from_message(msg: AIMessage) -> str | None:
    if not getattr(msg, "tool_calls", None):
        return None
    call = msg.tool_calls[0]
    if isinstance(call, dict):
        return call.get("name")
    return getattr(call, "name", None)


def _tool_name_from_result(msg: ToolMessage) -> str:
    return getattr(msg, "name", None) or "tool"


async def run_interactive_agent(enhance: bool = False) -> int:
    ui.banner()

    model = create_model()
    agent = create_agent(model)

    print("Opening browser...")
    await browser.open_browser()
    ui.success("Browser ready")
    ui.info("Type 'exit' to quit.")
    if config.skip_query_enhancement and not enhance:
        ui.info(f"Fast mode: {config.nvidia_model or 'default model'} (no query rewrite)")

    try:
        while True:
            try:
                raw_input = input(ui.prompt("\nUser > ")).strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if is_exit_command(raw_input):
                break
            if not raw_input:
                continue

            if config.skip_query_enhancement and not enhance:
                enhanced = raw_input
            else:
                ui.info("Enhancing task...")
                enhanced = await enhance_query(raw_input, model)
                if enhanced != raw_input:
                    ui.info(f"Task: {enhanced}")

            ui.section("Agent")
            final_content: str | None = None
            turn_id = f"chat-{uuid.uuid4().hex[:8]}"

            try:
                async for chunk in agent.astream(
                    {"messages": [HumanMessage(content=enhanced)]},
                    config={
                        "configurable": {"thread_id": turn_id},
                        "recursion_limit": 50,
                    },
                    stream_mode="updates",
                ):
                    if "agent" in chunk:
                        messages = chunk["agent"].get("messages", [])
                        if not messages:
                            continue
                        msg = messages[-1]
                        if isinstance(msg, AIMessage):
                            tool_name = _tool_name_from_message(msg)
                            if tool_name:
                                ui.info(f"{tool_name}()")
                            elif msg.content:
                                content = msg.content
                                if isinstance(content, list):
                                    content = " ".join(str(c) for c in content)
                                final_content = str(content)

                    if "tools" in chunk:
                        messages = chunk["tools"].get("messages", [])
                        if messages:
                            tool_msg = messages[-1]
                            name = _tool_name_from_result(tool_msg)
                            if tool_msg.content and "Error" in str(tool_msg.content):
                                ui.error(f"{name} failed: {tool_msg.content}")
                            else:
                                ui.success(f"{name} completed")
            except Exception as exc:
                ui.error(f"Agent step failed: {exc}")
                ui.info("Browser stays open — try another command or type 'exit'.")

            ui.section("Assistant")
            print(ui.WHITE + (final_content or "Action completed.") + ui.RESET)
            print(ui.GRAY + "\n" + "─" * 46 + ui.RESET)

    except Exception as exc:
        ui.error(f"Runtime error: {exc}")
        return 1
    finally:
        ui.section("Shutdown")
        print("Closing browser...")
        await browser.close_browser()
        print("Browser closed")
        print("\nSession ended.\n")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Autonomous AI browser agent powered by Playwright + LangGraph.",
    )
    parser.add_argument(
        "--assignment",
        action="store_true",
        help="Run the college assignment demo (shadcn form fill, no AI)",
    )
    parser.add_argument(
        "--enhance",
        action="store_true",
        help="Rewrite your prompt via LLM before running (slower but clearer)",
    )
    return parser


async def main() -> int:
    setup_logging()
    args = build_parser().parse_args()

    if args.assignment:
        try:
            await run_assignment()
            return 0
        except Exception as exc:
            print(f"Assignment failed: {exc}", file=sys.stderr)
            return 1

    return await run_interactive_agent(enhance=args.enhance)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
