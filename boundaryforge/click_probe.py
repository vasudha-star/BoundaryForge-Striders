"""Isolated Click CLI behavior probe for BoundaryForge.

Loads click strictly from a target repository checkout and executes
standardized CliRunner and API probes without touching any external network
or host-global click installation.
"""
from __future__ import annotations

import enum
import json
import os
import sys
from pathlib import Path


def load_click(repo: str | Path):
    """Import click strictly from ``repo/src``."""
    repo_src = (Path(repo).resolve() / "src").resolve()
    existing = sys.modules.get("click")
    if existing is not None and getattr(existing, "__file__", None):
        if Path(existing.__file__).resolve().is_relative_to(repo_src):
            from click.testing import CliRunner  # type: ignore

            existing._bf_runner_cls = CliRunner
            return existing
    for name in list(sys.modules):
        if name == "click" or name.startswith("click."):
            del sys.modules[name]
    if str(repo_src) in sys.path:
        sys.path.remove(str(repo_src))
    sys.path.insert(0, str(repo_src))
    import click  # type: ignore
    from click.testing import CliRunner  # type: ignore

    click_file = Path(click.__file__).resolve()
    if not click_file.is_relative_to(repo_src):
        raise RuntimeError(f"Expected click from {repo_src}, got {click_file}")
    click._bf_runner_cls = CliRunner
    return click


def _run_exclusive_group(click, case: dict) -> dict:
    spec = case["spec"]
    params = []
    try:
        for opt_spec in spec["options"]:
            kwargs = {}
            for k in (
                "is_flag",
                "default",
                "flag_value",
                "envvar",
                "show_envvar",
                "multiple",
                "help",
                "exclusive_group",
                "required",
            ):
                if k in opt_spec:
                    kwargs[k] = opt_spec[k]
            params.append(click.Option(opt_spec["decls"], **kwargs))
    except Exception as exc:
        return {"error": type(exc).__name__}

    captured: dict[str, object] = {}

    def cb(**kwargs):
        captured.update(kwargs)

    cmd = click.Command(
        "cli",
        params=params,
        callback=cb,
        context_settings=spec.get("context_settings") or {},
    )

    if case.get("resilient_parsing"):
        try:
            ctx = cmd.make_context(
                "cli", list(case.get("args", [])), resilient_parsing=True
            )
            return {
                "exit_code": 0,
                "resilient_ok": True,
                "params": {k: ctx.params.get(k) for k in sorted(ctx.params)},
            }
        except Exception as exc:
            return {"exit_code": 2, "resilient_ok": False, "error": type(exc).__name__}

    runner = click._bf_runner_cls()
    res = runner.invoke(
        cmd,
        case.get("args", []),
        env=case.get("env") or {},
    )
    err_text = res.stderr or res.output or ""
    has_conflict_msg = (
        "mutually exclusive" in err_text.lower()
        or "cannot be used together" in err_text.lower()
    )
    has_env_hint = "env var:" in err_text.lower()
    is_help = "--help" in case.get("args", [])
    return {
        "exit_code": res.exit_code,
        "params": (
            {
                k: (list(captured[k]) if isinstance(captured[k], tuple) else captured[k])
                for k in sorted(captured)
            }
            if (res.exit_code == 0 and not is_help)
            else None
        ),
        "conflict": has_conflict_msg,
        "env_hint": has_env_hint,
        "has_help": ("Options:" in (res.stdout or "")) if is_help else False,
    }


def _run_group_aliases(click, case: dict) -> dict:
    spec = case["spec"]
    grp_kwargs = {"chain": bool(spec.get("chain", False))}
    if "aliases" in spec:
        grp_kwargs["aliases"] = spec["aliases"]
    if "deprecated_aliases" in spec:
        grp_kwargs["deprecated_aliases"] = spec["deprecated_aliases"]
    if spec.get("token_normalize") == "lower":
        grp_kwargs["context_settings"] = {"token_normalize_func": str.lower}

    try:
        @click.group("cli", **grp_kwargs)
        def grp():
            pass
    except Exception as exc:
        return {"error": type(exc).__name__}

    for cname in spec.get("commands", []):
        hidden = cname in set(spec.get("hidden_commands", []))

        def make_sub(cmd_label: str):
            if spec.get("chain"):
                @click.command(cmd_label, hidden=hidden)
                def _sub_chain():
                    ctx = click.get_current_context()
                    click.echo(f"RAN:{cmd_label}:{ctx.info_name}:none")

                return _sub_chain

            @click.command(cmd_label, hidden=hidden)
            @click.argument("item", required=False, default="none")
            def _sub(item):
                ctx = click.get_current_context()
                click.echo(f"RAN:{cmd_label}:{ctx.info_name}:{item}")

            return _sub

        grp.add_command(make_sub(cname))

    runner = click._bf_runner_cls()
    if case.get("check_help"):
        res = runner.invoke(grp, ["--help"])
        cmd_lines = []
        in_cmds = False
        for line in (res.stdout or "").splitlines():
            if line.strip().startswith("Commands:"):
                in_cmds = True
                continue
            if in_cmds and line.strip():
                cmd_lines.append(line.strip().split()[0])
        return {"exit_code": res.exit_code, "listed_commands": sorted(cmd_lines)}

    res = runner.invoke(grp, case.get("args", []))
    ran_lines = [
        line for line in (res.stdout or "").splitlines() if line.startswith("RAN:")
    ]
    stderr_text = res.stderr or ""
    warned = "deprecationwarning" in stderr_text.lower()
    warn_names_alias = (
        bool(case.get("expect_alias_in_warning"))
        and case["expect_alias_in_warning"] in stderr_text
    )
    warn_names_target = (
        bool(case.get("expect_target_in_warning"))
        and case["expect_target_in_warning"] in stderr_text
    )
    return {
        "exit_code": res.exit_code,
        "ran": ran_lines,
        "warned": warned,
        "warn_has_alias": warn_names_alias if case.get("expect_alias_in_warning") else False,
        "warn_has_target": warn_names_target if case.get("expect_target_in_warning") else False,
        "no_such_command": "no such command" in (res.stderr or res.output or "").lower(),
    }


def _make_hidden_predicate(kind: str):
    if kind == "ctx_obj_basic":
        return lambda ctx: bool(isinstance(ctx.obj, dict) and ctx.obj.get("basic"))
    if kind == "env_hide_adv":
        return lambda ctx: os.environ.get("BF_HIDE_ADV") == "1"
    if kind == "parent_obj_restricted":
        return lambda ctx: bool(
            isinstance(ctx.find_object(dict), dict)
            and ctx.find_object(dict).get("restricted")
        )
    if kind == "non_callable":
        return "invalid_non_callable"
    raise ValueError(f"Unknown hidden_if predicate {kind}")


def _run_hidden_if(click, case: dict) -> dict:
    spec = case["spec"]
    try:
        opts = []
        for ospec in spec["options"]:
            kwargs = {"help": ospec.get("help", "")}
            if "default" in ospec:
                kwargs["default"] = ospec["default"]
            if "is_flag" in ospec:
                kwargs["is_flag"] = ospec["is_flag"]
            if "hidden" in ospec:
                kwargs["hidden"] = ospec["hidden"]
            if "hidden_if_kind" in ospec:
                kwargs["hidden_if"] = _make_hidden_predicate(ospec["hidden_if_kind"])
            opts.append(click.Option(ospec["decls"], **kwargs))
    except Exception as exc:
        return {"error": type(exc).__name__}

    captured: dict[str, object] = {}

    def cb(**kwargs):
        captured.update(kwargs)

    cmd = click.Command("cli", params=opts, callback=cb)
    if spec.get("nested"):
        @click.group("root")
        def root():
            pass

        root.add_command(cmd, name="sub")
        target = root
    else:
        target = cmd

    if case.get("check_completion"):
        from click.shell_completion import ShellComplete

        comp = ShellComplete(target, {"obj": spec.get("obj")}, "cli", "_CLI_COMPLETE")
        args = ["sub"] if spec.get("nested") else []
        items = comp.get_completions(args, "--")
        return {
            "completions": sorted(item.value for item in items),
        }

    runner = click._bf_runner_cls()
    args = (["sub"] if spec.get("nested") else []) + list(case.get("args", []))
    res = runner.invoke(
        target,
        args,
        obj=spec.get("obj"),
        env=spec.get("env") or {},
    )
    if "--help" in args:
        stdout = res.stdout or ""
        return {
            "exit_code": res.exit_code,
            "visible_flags": {
                flag: (flag in stdout) for flag in case.get("check_flags", [])
            },
        }
    return {
        "exit_code": res.exit_code,
        "params": {k: captured[k] for k in sorted(captured)} if res.exit_code == 0 else None,
    }


def _resolve_prompt_type(click, type_name: str):
    if type_name == "int":
        return int
    if type_name == "float":
        return float
    if type_name == "choice_ab":
        return click.Choice(["alpha", "beta"])
    return str


def _run_max_retries(click, case: dict) -> dict:
    spec = case["spec"]
    prompt_kwargs = {
        "type": _resolve_prompt_type(click, spec.get("type", "int")),
        "hide_input": bool(spec.get("hide_input", False)),
        "confirmation_prompt": spec.get("confirmation_prompt", False),
    }
    if "default" in spec:
        prompt_kwargs["default"] = spec["default"]
    if "max_retries" in spec:
        prompt_kwargs["max_retries"] = spec["max_retries"]

    @click.command("cli")
    def cmd():
        val = click.prompt(spec.get("text", "Value"), **prompt_kwargs)
        click.echo(f"RESULT={val!r}")

    runner = click._bf_runner_cls()
    res = runner.invoke(cmd, [], input=case.get("stdin", ""))
    if res.exception is not None and not isinstance(
        res.exception, (SystemExit, click.ClickException, click.Abort)
    ):
        return {"error": type(res.exception).__name__}
    stdout = res.stdout or ""
    stderr = res.stderr or ""
    result_lines = [l for l in stdout.splitlines() if l.startswith("RESULT=")]
    secret = case.get("masked_secret")
    masked_ok = True
    if secret and secret in (stdout + stderr):
        masked_ok = False
    error_lines = [
        l for l in (stdout + "\n" + stderr).splitlines() if "Error:" in l
    ]
    return {
        "exit_code": res.exit_code,
        "result_line": result_lines[-1] if result_lines else None,
        "error_count": len(error_lines),
        "max_retries_exceeded": "maximum prompt retries" in (stderr or stdout).lower(),
        "masked_ok": masked_ok,
    }


class _SampleEnum(enum.Enum):
    FAST = "fast_mode"
    SAFE = "safe_mode"


def _run_choice_aliases(click, case: dict) -> dict:
    spec = case["spec"]
    use_enum = bool(spec.get("enum_mode", False))
    choices = [_SampleEnum.FAST, _SampleEnum.SAFE] if use_enum else list(spec["choices"])
    aliases = spec.get("aliases")
    if use_enum and aliases is not None:
        resolved_aliases = {}
        for k, v in aliases.items():
            resolved_aliases[k] = _SampleEnum[v] if v in _SampleEnum.__members__ else v
        aliases = resolved_aliases

    choice_kwargs = {"case_sensitive": bool(spec.get("case_sensitive", True))}
    if "aliases" in spec:
        choice_kwargs["aliases"] = aliases

    try:
        ctype = click.Choice(choices, **choice_kwargs)
    except Exception as exc:
        return {"error": type(exc).__name__}

    ctx_settings = {}
    if spec.get("token_normalize") == "lower":
        ctx_settings["token_normalize_func"] = str.lower

    @click.command("cli", context_settings=ctx_settings)
    @click.option("--mode", type=ctype, required=True)
    def cmd(mode):
        out = mode.name if isinstance(mode, enum.Enum) else str(mode)
        click.echo(f"MODE={out}")

    runner = click._bf_runner_cls()
    res = runner.invoke(cmd, case.get("args", []))
    if "--help" in case.get("args", []):
        stdout = res.stdout or ""
        metavar_tokens: list[str] = []
        for part in stdout.split():
            if part.startswith("[") and part.endswith("]") and "|" in part:
                metavar_tokens = part[1:-1].split("|")
                break
        return {
            "exit_code": res.exit_code,
            "metavar_checks": {
                tok: (tok in metavar_tokens)
                for tok in case.get("check_metavar_tokens", [])
            },
        }
    mode_lines = [l for l in (res.stdout or "").splitlines() if l.startswith("MODE=")]
    return {
        "exit_code": res.exit_code,
        "mode": mode_lines[-1].split("=", 1)[1] if mode_lines else None,
        "invalid_choice": "invalid value" in (res.stderr or res.output or "").lower(),
    }


def observe_click(repo: str | Path, rule: str, case: dict) -> dict:
    click = load_click(repo)
    dispatch = {
        "exclusive_group": _run_exclusive_group,
        "group_aliases": _run_group_aliases,
        "hidden_if": _run_hidden_if,
        "max_retries": _run_max_retries,
        "choice_aliases": _run_choice_aliases,
    }
    if rule not in dispatch:
        raise ValueError(f"Unsupported Click probe rule: {rule}")
    return dispatch[rule](click, case)


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    results = [
        observe_click(payload["repo"], payload["rule"], c) for c in payload["cases"]
    ]
    print(json.dumps(results, ensure_ascii=False))
