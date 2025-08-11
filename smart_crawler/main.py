#!/usr/bin/env python3
import argparse
from backend.agent_manager import run_task_sync

def main():
    p = argparse.ArgumentParser()
    p.add_argument("prompt")
    p.add_argument("--provider", choices=["openai", "anthropic", "gemini"])
    p.add_argument("--api-key")
    args = p.parse_args()
    keys = None
    if args.provider and args.api_key:
        keys = {"provider": args.provider, "api_key": args.api_key, "session_id": "cli"}
    res = run_task_sync(args.prompt, keys=keys)
    import json
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
