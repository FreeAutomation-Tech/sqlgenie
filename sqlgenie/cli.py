import argparse
import sys
import os
import json
import shutil

from sqlgenie import __version__
from sqlgenie.ai import generate_sql
from sqlgenie.formatter import format_sql, explain_sql

CONFIG_DIR = os.path.expanduser("~/.sqlgenie")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
SCHEMA_FILE = os.path.join(CONFIG_DIR, "schemas.json")

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def _ensure_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w") as f:
            json.dump({}, f)
    if not os.path.exists(SCHEMA_FILE):
        with open(SCHEMA_FILE, "w") as f:
            json.dump([], f)


def _load_config():
    _ensure_config()
    with open(CONFIG_FILE) as f:
        return json.load(f)


def _save_config(cfg):
    _ensure_config()
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


def _load_schemas():
    _ensure_config()
    with open(SCHEMA_FILE) as f:
        return json.load(f)


def _save_schemas(schemas):
    _ensure_config()
    with open(SCHEMA_FILE, "w") as f:
        json.dump(schemas, f, indent=2)


def _has_stdout_pipe():
    return not os.isatty(sys.stdout.fileno())


def cmd_config(args):
    cfg = _load_config()
    if args.config_action == "show":
        if not cfg:
            print(f"{DIM}No configuration set.{RESET}")
            return
        for k, v in cfg.items():
            val = v
            if "KEY" in k or "key" in k:
                val = v[:8] + "*" * (len(v) - 8) if len(v) > 8 else "****"
            print(f"  {GREEN}{k}{RESET} = {CYAN}{val}{RESET}")
    elif args.config_action == "set":
        cfg[args.key] = args.value
        _save_config(cfg)
        print(f"  {GREEN}OK{RESET} Set {BOLD}{args.key}{RESET} = {CYAN}{args.value}{RESET}")


def cmd_schema(args):
    if args.schema_action == "list":
        schemas = _load_schemas()
        if not schemas:
            print(f"{DIM}No schemas defined. Add one with: sqlgenie schema add <name> <columns>{RESET}")
            return
        for s in schemas:
            print(f"  {BOLD}{s['name']}{RESET}: {CYAN}{s['columns']}{RESET}")
    elif args.schema_action == "add":
        schemas = _load_schemas()
        schemas.append({"name": args.name, "columns": args.columns})
        _save_schemas(schemas)
        print(f"  {GREEN}OK{RESET} Schema added: {BOLD}{args.name}{RESET}")
        print(f"    Columns: {CYAN}{args.columns}{RESET}")


def cmd_ask(question):
    cfg = _load_config()
    provider = cfg.get("PROVIDER", "openai")
    api_key = cfg.get(f"{provider.upper()}_API_KEY", cfg.get("API_KEY", ""))
    model = cfg.get("MODEL", "")
    ollama_url = cfg.get("OLLAMA_URL", "http://localhost:11434")
    schemas = _load_schemas()

    if not api_key and provider != "ollama":
        print(f"{RED}Error: No API key found for provider '{provider}'.{RESET}", file=sys.stderr)
        print(f"Run: {CYAN}sqlgenie config set {provider.upper()}_API_KEY <your-key>{RESET}", file=sys.stderr)
        sys.exit(1)

    print(f"{DIM}Generating SQL...{RESET}", file=sys.stderr)

    try:
        sql = generate_sql(
            question=question,
            provider=provider,
            api_key=api_key,
            model=model if model else None,
            schemas=[(s["name"], s["columns"]) for s in schemas] if schemas else None,
            ollama_url=ollama_url,
        )
    except Exception as e:
        print(f"{RED}Error: {e}{RESET}", file=sys.stderr)
        sys.exit(1)

    if _has_stdout_pipe():
        print(sql)
    else:
        formatted = format_sql(sql)
        print(f"\n  {BOLD}{CYAN}Generated SQL:{RESET}\n")
        for line in formatted.split("\n"):
            print(f"    {YELLOW}{line}{RESET}")
        print()


def cmd_explain(args):
    sql_text = " ".join(args.sql)
    if not sql_text.strip():
        print(f"{RED}Error: No SQL provided.{RESET}", file=sys.stderr)
        sys.exit(1)

    explanation = explain_sql(sql_text)

    if _has_stdout_pipe():
        print(explanation)
    else:
        print(f"\n  {BOLD}{CYAN}SQL Explanation:{RESET}\n")
        print(f"    {explanation}")
        print()
        print(f"  {DIM}Query:{RESET}")
        print(f"    {YELLOW}{sql_text.strip()}{RESET}")
        print()


def main():
    parser = argparse.ArgumentParser(
        prog="sqlgenie",
        description=f"{BOLD}SQLGenie{CYAN}{RESET} — Turn natural language into SQL.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command")

    config_parser = sub.add_parser("config", help="Manage configuration")
    config_parser.add_argument("config_action", choices=["set", "show"])
    config_parser.add_argument("key", nargs="?", help="Config key")
    config_parser.add_argument("value", nargs="?", help="Config value")

    schema_parser = sub.add_parser("schema", help="Manage table schemas")
    schema_parser.add_argument("schema_action", choices=["list", "add"])
    schema_parser.add_argument("name", nargs="?", help="Table name")
    schema_parser.add_argument("columns", nargs="?", help="Column definitions")

    explain_parser = sub.add_parser("explain", help="Explain a SQL query in English")
    explain_parser.add_argument("sql", nargs="+", help="SQL query to explain")

    args, extra = parser.parse_known_args()

    if args.command == "config":
        cmd_config(args)
    elif args.command == "schema":
        cmd_schema(args)
    elif args.command == "explain":
        cmd_explain(args)
    else:
        question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
        if not question:
            parser.print_help()
            sys.exit(1)
        cmd_ask(question)


if __name__ == "__main__":
    main()
