
"""
Simple Shell (Command Line Interpreter)
A basic shell supporting system calls and built-in commands.

"""

import os
import sys
import shlex
import subprocess
import signal


GREEN  = "\033[92m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BOLD   = "\033[1m"
RESET  = "\033[0m"



def cmd_cd(args):
    """Change current directory."""
    if len(args) == 0:
        # cd with no args → go to home directory
        target = os.path.expanduser("~")
    elif len(args) == 1:
        target = args[0]
    else:
        print(f"{RED}cd: too many arguments{RESET}")
        return
    try:
        os.chdir(target)
    except FileNotFoundError:
        print(f"{RED}cd: {target}: No such file or directory{RESET}")
    except NotADirectoryError:
        print(f"{RED}cd: {target}: Not a directory{RESET}")
    except PermissionError:
        print(f"{RED}cd: {target}: Permission denied{RESET}")


def cmd_pwd(_args):
    """Print working directory."""
    print(os.getcwd())


def cmd_echo(args):
    """Print arguments to stdout."""
    print(" ".join(args))


def cmd_env(_args):
    """Print all environment variables."""
    for key, value in sorted(os.environ.items()):
        print(f"{CYAN}{key}{RESET}={value}")


def cmd_export(args):
    """Set environment variable. Usage: export VAR=VALUE"""
    if not args:
        cmd_env([])
        return
    for arg in args:
        if "=" in arg:
            key, _, value = arg.partition("=")
            os.environ[key.strip()] = value.strip()
            print(f"{GREEN}Exported:{RESET} {key}={value}")
        else:
            print(f"{RED}export: invalid syntax '{arg}'. Use VAR=VALUE{RESET}")


def cmd_unset(args):
    """Unset an environment variable."""
    for var in args:
        if var in os.environ:
            del os.environ[var]
            print(f"{YELLOW}Unset:{RESET} {var}")
        else:
            print(f"{RED}unset: {var} not found{RESET}")


def cmd_history(args, history):
    """Show command history."""
    n = len(history)
    if args:
        try:
            n = int(args[0])
        except ValueError:
            print(f"{RED}history: numeric argument required{RESET}")
            return
    start = max(0, len(history) - n)
    for i, entry in enumerate(history[start:], start=start + 1):
        print(f"  {CYAN}{i:4}{RESET}  {entry}")


def cmd_clear(_args):
    """Clear the terminal screen."""
    os.system("clear" if os.name != "nt" else "cls")


def cmd_help(_args):
    """Print help for built-in commands."""
    builtins = [
        ("cd [dir]",        "Change directory (default: home)"),
        ("pwd",             "Print working directory"),
        ("echo [args]",     "Print text to stdout"),
        ("env",             "List environment variables"),
        ("export VAR=VAL",  "Set an environment variable"),
        ("unset VAR",       "Remove an environment variable"),
        ("history [n]",     "Show last n commands"),
        ("clear",           "Clear the screen"),
        ("help",            "Show this help message"),
        ("exit [code]",     "Exit the shell"),
    ]
    print(f"\n{BOLD}Built-in Commands{RESET}")
    print("─" * 42)
    for name, desc in builtins:
        print(f"  {GREEN}{name:<20}{RESET} {desc}")
    print(f"\n  Any other command is executed via the system.\n")


def cmd_exit(args):
    """Exit the shell with optional exit code."""
    code = 0
    if args:
        try:
            code = int(args[0])
        except ValueError:
            print(f"{RED}exit: numeric argument required{RESET}")
            return
    print(f"{YELLOW}Goodbye!{RESET}")
    sys.exit(code)




def run_external(tokens):
    """
    Execute an external program via subprocess (system call: execvp-style).
    Supports:
      - Foreground execution  (waits for completion)
      - Background execution  (trailing '&')
      - Output redirection    (>  and >>)
      - Input redirection     (<)
    """
    background = False
    stdin_file  = None
    stdout_file = None
    append_mode = False

    # Parse redirection operators and background flag
    clean_tokens = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "&":
            background = True
        elif tok == ">":
            i += 1
            stdout_file = tokens[i]
            append_mode = False
        elif tok == ">>":
            i += 1
            stdout_file = tokens[i]
            append_mode = True
        elif tok == "<":
            i += 1
            stdin_file = tokens[i]
        else:
            clean_tokens.append(tok)
        i += 1

    if not clean_tokens:
        return 0

    # Set up file handles
    stdin_h  = open(stdin_file, "r")  if stdin_file  else None
    stdout_h = open(stdout_file, "a" if append_mode else "w") if stdout_file else None

    try:
        proc = subprocess.Popen(
            clean_tokens,
            stdin=stdin_h,
            stdout=stdout_h,
            env=os.environ.copy(),
        )
        if background:
            print(f"{CYAN}[{proc.pid}] running in background{RESET}")
            return 0
        else:
            proc.wait()
            return proc.returncode
    except FileNotFoundError:
        print(f"{RED}{clean_tokens[0]}: command not found{RESET}")
        return 127
    except PermissionError:
        print(f"{RED}{clean_tokens[0]}: Permission denied{RESET}")
        return 126
    finally:
        if stdin_h:  stdin_h.close()
        if stdout_h: stdout_h.close()




def build_prompt():
    user = os.environ.get("USER", "user")
    host = os.uname().nodename if hasattr(os, "uname") else "host"
    cwd  = os.getcwd().replace(os.path.expanduser("~"), "~")
    return f"{BOLD}{GREEN}{user}@{host}{RESET}:{CYAN}{cwd}{RESET}$ "




BUILTINS = {
    "cd":      cmd_cd,
    "pwd":     cmd_pwd,
    "echo":    cmd_echo,
    "env":     cmd_env,
    "export":  cmd_export,
    "unset":   cmd_unset,
    "clear":   cmd_clear,
    "help":    cmd_help,
    "exit":    cmd_exit,
}


def main():
    # Ignore Ctrl+C at the shell level (child processes still receive it)
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    history = []

    print(f"\n{BOLD}{CYAN}Simple Shell  •  SDG4 Quality Education{RESET}")
    print(f"  Type {GREEN}help{RESET} for built-in commands, {GREEN}exit{RESET} to quit.\n")

    while True:
        try:
            line = input(build_prompt()).strip()
        except EOFError:
            # Ctrl+D
            print(f"\n{YELLOW}Goodbye!{RESET}")
            break
        except KeyboardInterrupt:
            print()
            continue

        if not line:
            continue

        # Record in history (skip duplicate of last entry)
        if not history or history[-1] != line:
            history.append(line)

       
        try:
            tokens = shlex.split(line)
        except ValueError as e:
            print(f"{RED}Parse error: {e}{RESET}")
            continue

        if not tokens:
            continue

        command = tokens[0]
        args    = tokens[1:]

       
        if command == "history":
            cmd_history(args, history)
        elif command in BUILTINS:
            BUILTINS[command](args)
        
        else:
            run_external(tokens)


if __name__ == "__main__":
    main()