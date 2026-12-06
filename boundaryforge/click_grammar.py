"""Click Behavioral Transformation Grammar, independent oracles, and patch compiler.

Every candidate task starts from unmodified pallets/click (tag 8.5.1), validates
feature absence via AST discovery, builds independent oracle expectations before
generating any reference patch, and emits three witness classes: change,
preservation, and interaction.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
import random
from pathlib import Path


@dataclass(frozen=True)
class ClickRule:
    id: str
    task_slug: str
    title: str
    target_file: str
    symbol: str
    subsystem: str
    transformation_family: str
    new_interface: str
    summary: str
    preservation: str
    interaction: str

    def to_dict(self) -> dict:
        return asdict(self)


CLICK_RULES: dict[str, ClickRule] = {
    "exclusive_group": ClickRule(
        id="exclusive_group",
        task_slug="click-option-exclusive-group",
        title="Mutually Exclusive CLI Option Groups",
        target_file="src/click/core.py",
        symbol="Option",
        subsystem="Parameter Parsing & Constraint Enforcement",
        transformation_family="Conditional Constraint Enforcement",
        new_interface="Option(..., exclusive_group: str | None = None)",
        summary=(
            "Add `exclusive_group: str | None = None` to `click.Option` (forwarded via "
            "`@click.option`). Reject non-`None`/non-`str` values with `TypeError`. During "
            "`Command.parse_args`, if two or more distinct options sharing a non-empty "
            "`exclusive_group` are explicitly supplied via command-line arguments or "
            "environment variables (`ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`), "
            "raise `click.UsageError` citing the conflicting options and group name."
        ),
        preservation=(
            "Options with `exclusive_group=None`, options belonging to distinct groups, "
            "repeated occurrences of a single `multiple=True` option, and inactive defaults "
            "(`DEFAULT` / `DEFAULT_MAP`) remain unaffected. `Option.to_info_dict()` keys "
            "must remain backward compatible."
        ),
        interaction=(
            "Conflicts triggered across a combination of CLI flags and `envvar` inputs must "
            "be rejected, `--no-...` secondary flags count as explicit CLI usage, `show_envvar=True` "
            "hints appear in error messages, and `resilient_parsing=True` (completion / help probing) "
            "must not fail."
        ),
    ),
    "group_aliases": ClickRule(
        id="group_aliases",
        task_slug="click-group-aliases",
        title="Command Group Aliases with Deprecation Warnings",
        target_file="src/click/core.py",
        symbol="Group",
        subsystem="Command Group Resolution & Deprecation Warning",
        transformation_family="Command Resolution & Output Augmentation",
        new_interface="Group(..., aliases: Mapping[str, str] | None = None, deprecated_aliases: Collection[str] | None = None)",
        summary=(
            "Extend `click.Group.__init__` with optional `aliases` (mapping alias names to canonical "
            "subcommand names) and `deprecated_aliases` (collection of deprecated alias names). "
            "In `Group.resolve_command`, resolve registered canonical commands first; if absent, resolve "
            "matching alias names (respecting `ctx.token_normalize_func`) to the target command using "
            "the canonical command name as `cmd_name`, emitting a red `DeprecationWarning` on `stderr` "
            "when invoked through a deprecated alias."
        ),
        preservation=(
            "Canonical commands take precedence over same-named aliases, `list_commands` / `--help` "
            "continue listing only canonical registered commands without duplicating aliases, "
            "`Group.to_info_dict()` preserves existing keys, and unknown aliases raise `NoSuchCommand`."
        ),
        interaction=(
            "Alias resolution and deprecation warnings must work identically inside `chain=True` "
            "multi-command invocations and when `ctx.token_normalize_func` normalizes incoming tokens."
        ),
    ),
    "hidden_if": ClickRule(
        id="hidden_if",
        task_slug="click-help-hidden-if",
        title="Context-Aware Conditional Help Option Visibility",
        target_file="src/click/core.py",
        symbol="Option",
        subsystem="Context-Aware Help Projection",
        transformation_family="Conditional Output Projection",
        new_interface="Option(..., hidden_if: Callable[[Context], bool] | None = None)",
        summary=(
            "Add `hidden_if: Callable[[Context], bool] | None = None` to `click.Option`. "
            "Raise `TypeError` at construction time if `hidden_if` is neither `None` nor callable. "
            "Evaluate `hidden_if(ctx)` dynamically in help record rendering (`get_help_record`) "
            "and shell completion (`Command.shell_complete`), omitting the option when `hidden` is "
            "`True` or `hidden_if(ctx)` evaluates truthy."
        ),
        preservation=(
            "Static `hidden=True` continues hiding the option unconditionally, `hidden_if=None` "
            "preserves exact help formatting, `Option.get_help_spec(ctx)` and `Option.to_info_dict()` "
            "retain exact existing behavior, and an option hidden from help remains accepted when passed on CLI."
        ),
        interaction=(
            "`hidden_if(ctx)` receives the live invocation `Context`, enabling dynamic hiding based on "
            "`ctx.obj`, environment variables, or parent group context in subcommands, and is respected by "
            "both `--help` output and `ShellComplete` option completion."
        ),
    ),
    "max_retries": ClickRule(
        id="max_retries",
        task_slug="click-prompt-max-retries",
        title="Bounded Retry Policy for Interactive Prompts",
        target_file="src/click/termui.py",
        symbol="prompt",
        subsystem="Interactive Prompt Retry Policy",
        transformation_family="Stateful Interactive Retry Policy",
        new_interface="click.prompt(..., max_retries: int | None = None)",
        summary=(
            "Add `max_retries: int | None = None` to `click.prompt`. Reject booleans, non-integers, "
            "or negative integers with `ValueError`. When `max_retries` is non-negative, allow at most "
            "`max_retries` retry attempts after an initial failed type conversion (`UsageError`) or "
            "confirmation mismatch (`max_retries + 1` total attempts). When exhausted, emit the error "
            "for the failed attempt and raise `UsageError('Maximum prompt retries (<n>) exceeded.')`."
        ),
        preservation=(
            "`max_retries=None` retains existing unbounded retry behavior until valid input or abort. "
            "Valid input within the allowed budget returns the converted value, and `default` fallback on "
            "empty input works identically."
        ),
        interaction=(
            "Counts both `value_proc` conversion failures and `confirmation_prompt` mismatches against the "
            "same bounded retry counter while preserving `hide_input=True` masking of invalid values in error output."
        ),
    ),
    "choice_aliases": ClickRule(
        id="choice_aliases",
        task_slug="click-choice-aliases",
        title="Canonical Alias Normalization for Choice Parameters",
        target_file="src/click/types.py",
        symbol="Choice",
        subsystem="Typed Input Normalization",
        transformation_family="Parameter Type Input Normalization",
        new_interface="click.Choice(..., aliases: Mapping[str, Any] | None = None)",
        summary=(
            "Add optional `aliases: Mapping[str, Any] | None = None` to `click.Choice.__init__`. "
            "Validate on construction that every alias target belongs to `self.choices`, raising `ValueError` "
            "otherwise. During `Choice.convert`, match canonical choices first; if unmatched, match normalized "
            "alias keys and return the mapped canonical choice object from `self.choices`."
        ),
        preservation=(
            "`aliases=None` behaves identically to upstream `Choice`. Canonical metavars (`get_metavar`) "
            "and missing/invalid choice messages list only canonical `self.choices` without polluting help text, "
            "and `Choice.to_info_dict()` keeps exact existing keys."
        ),
        interaction=(
            "Alias lookup honors `case_sensitive=False`, `ctx.token_normalize_func`, and `Enum`-backed "
            "`Choice` definitions, always returning the canonical choice/Enum member."
        ),
    ),
}


def discover_click(repo: str | Path, capabilities: list[dict]) -> list[dict]:
    """Verify upstream source files exist via AST and lack proposed extensions."""
    repo_root = Path(repo).resolve()
    discovered = []
    for cap in capabilities:
        rule_id = cap["eligible_rules"][0]
        rule = CLICK_RULES[rule_id]
        src_path = (repo_root / cap["file"]).resolve()
        if not src_path.is_file():
            continue
        source = src_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        target_node = None
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name == cap["symbol"]:
                target_node = node
                break
        if target_node is None:
            continue

        existing_kw_names: set[str] = set()
        if isinstance(target_node, ast.ClassDef):
            for item in target_node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                    existing_kw_names.update(
                        a.arg for a in item.args.posonlyargs + item.args.args + item.args.kwonlyargs
                    )
        else:
            existing_kw_names.update(
                a.arg for a in target_node.args.posonlyargs + target_node.args.args + target_node.args.kwonlyargs
            )

        required_absent = {
            "exclusive_group": {"exclusive_group"},
            "group_aliases": {"aliases", "deprecated_aliases"},
            "hidden_if": {"hidden_if"},
            "max_retries": {"max_retries"},
            "choice_aliases": {"aliases"},
        }[rule_id]

        if existing_kw_names & required_absent:
            # Feature already exists upstream -> reject candidate!
            continue

        discovered.append(
            {
                "id": rule.task_slug,
                "task_slug": rule.task_slug,
                "rule": rule_id,
                "symbol": cap["symbol"],
                "module": cap["module"],
                "file": cap["file"],
                "subsystem": rule.subsystem,
                "transformation_family": rule.transformation_family,
                "evidence": cap["evidence"],
                "regression_files": cap.get("regression_files", []),
                "docstring": ast.get_docstring(target_node) or "",
                "feature_absent_verified": True,
            }
        )
    return discovered


def requirements_click(candidate: dict, meta: dict | None = None) -> str:
    """Compile clean, agent-facing requirement specification without solution leakage."""
    rule = CLICK_RULES[candidate["rule"]]
    repo_url = (meta or {}).get("repository_url", "https://github.com/pallets/click")
    tag = (meta or {}).get("tag", "8.5.1")
    sha = (meta or {}).get("base_commit", "")
    return (
        f"# Task: {rule.title} (`{rule.task_slug}`)\n\n"
        f"**Repository:** `{repo_url}` (release `{tag}`, commit `{sha}`)\n"
        f"**Target Module:** `{candidate['module']}` (`{candidate['file']}`)\n"
        f"**Subsystem:** {rule.subsystem}\n\n"
        f"## Problem Motivation\n\n{candidate['evidence']}\n\n"
        f"## Required Public Interface\n\n`{rule.new_interface}`\n\n"
        f"## Functional Requirements\n\n"
        f"- **C1 (Core Feature Behavior):** {rule.summary}\n"
        f"- **P1 (Backward Compatibility & Preservation):** {rule.preservation}\n"
        f"- **I1 (Subsystem Interactions):** {rule.interaction}\n\n"
        f"## Scope & Constraints\n\n"
        f"- Work directly against the pinned repository codebase; add no external runtime dependencies.\n"
        f"- All existing native `pytest` tests in the repository must continue to pass without modification.\n"
    )


def oracle_click(rule_id: str, case: dict) -> dict:
    """Independently compute expected Click CLI behavior purely from transformation semantics.

    Never imports or calls the patched Click repository implementation under test.
    """
    if rule_id == "exclusive_group":
        return _oracle_exclusive_group(case)
    if rule_id == "group_aliases":
        return _oracle_group_aliases(case)
    if rule_id == "hidden_if":
        return _oracle_hidden_if(case)
    if rule_id == "max_retries":
        return _oracle_max_retries(case)
    if rule_id == "choice_aliases":
        return _oracle_choice_aliases(case)
    raise ValueError(f"Unknown Click rule: {rule_id}")


def _opt_dest(opt_spec: dict) -> str:
    decls = opt_spec["decls"]
    for d in decls:
        if d.isidentifier():
            return d
    longs = [d for d in decls if d.startswith("--")]
    if longs:
        primary = longs[0].split("/")[0].strip().lstrip("-")
        return primary.replace("-", "_").lower()
    primary = decls[0].split("/")[0].strip().lstrip("-")
    return primary.replace("-", "_").lower()


def _oracle_exclusive_group(case: dict) -> dict:
    spec = case["spec"]
    for opt in spec["options"]:
        if "exclusive_group" in opt and opt["exclusive_group"] is not None and not isinstance(opt["exclusive_group"], str):
            return {"error": "TypeError"}

    args = list(case.get("args", []))
    if "--help" in args:
        return {
            "exit_code": 0,
            "params": None,
            "conflict": False,
            "env_hint": False,
            "has_help": True,
        }

    env = case.get("env") or {}
    default_map = (spec.get("context_settings") or {}).get("default_map") or {}
    parsed: dict[str, object] = {}
    sources: dict[str, str] = {}

    # Independent lightweight CLI option resolver for spec inputs
    opt_by_flag: dict[str, tuple[dict, bool]] = {}
    for opt in spec["options"]:
        dest = _opt_dest(opt)
        is_flag = bool(opt.get("is_flag")) or ("/" in "".join(opt["decls"]))
        for decl in opt["decls"]:
            if "/" in decl:
                a, b = [x.strip() for x in decl.split("/", 1)]
                opt_by_flag[a] = (opt, True)
                opt_by_flag[b] = (opt, False)
            elif not decl.isidentifier():
                opt_by_flag[decl] = (opt, None)

        if opt.get("multiple"):
            parsed[dest] = ()
        elif "default" in opt:
            parsed[dest] = opt["default"]
        elif is_flag:
            parsed[dest] = False
        else:
            parsed[dest] = None
        sources[dest] = "DEFAULT"

    i = 0
    while i < len(args):
        tok = args[i]
        opt, bool_dir = opt_by_flag[tok]
        dest = _opt_dest(opt)
        is_flag = bool(opt.get("is_flag")) or ("/" in "".join(opt["decls"]))
        if is_flag:
            val = opt.get("flag_value", True) if bool_dir is None else bool_dir
        else:
            val = args[i + 1]
            i += 1
        if opt.get("multiple"):
            prev = parsed[dest] if sources[dest] == "COMMANDLINE" else ()
            parsed[dest] = tuple(prev) + (val,)
        else:
            parsed[dest] = val
        sources[dest] = "COMMANDLINE"
        i += 1

    for opt in spec["options"]:
        dest = _opt_dest(opt)
        if sources[dest] != "COMMANDLINE":
            ev_name = opt.get("envvar")
            if isinstance(ev_name, str) and env.get(ev_name):
                is_flag = bool(opt.get("is_flag")) or ("/" in "".join(opt["decls"]))
                if is_flag:
                    parsed[dest] = opt.get("flag_value", env[ev_name].lower() in ("1", "true", "yes", "on"))
                else:
                    parsed[dest] = env[ev_name]
                sources[dest] = "ENVIRONMENT"
            elif dest in default_map and default_map[dest] is not None:
                parsed[dest] = default_map[dest]
                sources[dest] = "DEFAULT_MAP"

    # Normalize tuples to lists because JSON converts Python tuples to lists
    json_params = {
        k: (list(v) if isinstance(v, tuple) else v)
        for k, v in sorted(parsed.items())
    }

    if case.get("resilient_parsing"):
        return {
            "exit_code": 0,
            "resilient_ok": True,
            "params": json_params,
        }

    # Check mutual exclusion semantics independently
    groups: dict[str, list[dict]] = {}
    seen_names: dict[str, set[str]] = {}
    for opt in spec["options"]:
        grp = opt.get("exclusive_group")
        if not grp:
            continue
        dest = _opt_dest(opt)
        if sources[dest] in ("COMMANDLINE", "ENVIRONMENT"):
            s = seen_names.setdefault(grp, set())
            if dest not in s:
                s.add(dest)
                groups.setdefault(grp, []).append(opt)

    conflicts = [opts for opts in groups.values() if len(opts) > 1]
    if conflicts:
        has_env_hint = any(
            o.get("show_envvar") and o.get("envvar") for o in conflicts[0]
        )
        return {
            "exit_code": 2,
            "params": None,
            "conflict": True,
            "env_hint": bool(has_env_hint),
            "has_help": False,
        }

    return {
        "exit_code": 0,
        "params": json_params,
        "conflict": False,
        "env_hint": False,
        "has_help": False,
    }


def _oracle_group_aliases(case: dict) -> dict:
    spec = case["spec"]
    commands = set(spec.get("commands", []))
    hidden = set(spec.get("hidden_commands", []))
    aliases = dict(spec.get("aliases") or {})
    dep_aliases = set(spec.get("deprecated_aliases") or ())
    norm = str.lower if spec.get("token_normalize") == "lower" else (lambda s: s)

    if case.get("check_help"):
        return {
            "exit_code": 0,
            "listed_commands": sorted(c for c in commands if c not in hidden),
        }

    args = list(case.get("args", []))
    tokens = [args] if not spec.get("chain") else None
    ran = []
    warned = False
    warn_alias_ok = False
    warn_target_ok = False

    # Parse sequence of subcommands (single or chained with optional 1 arg)
    idx = 0
    while idx < len(args):
        raw_tok = args[idx]
        idx += 1
        item = "none"
        if idx < len(args) and not spec.get("chain"):
            item = args[idx]
            idx += 1
        elif spec.get("chain") and idx < len(args) and args[idx].startswith("arg:"):
            item = args[idx]
            idx += 1

        used_alias = None
        target = None
        if raw_tok in commands:
            target = raw_tok
        elif raw_tok in aliases and aliases[raw_tok] in commands:
            used_alias = raw_tok
            target = aliases[raw_tok]
        else:
            ntok = norm(raw_tok)
            if ntok in commands:
                target = ntok
            else:
                norm_aliases = {norm(k): v for k, v in aliases.items()}
                if ntok in norm_aliases and norm_aliases[ntok] in commands:
                    used_alias = raw_tok
                    target = norm_aliases[ntok]

        if target is None:
            return {
                "exit_code": 2,
                "ran": [],
                "warned": False,
                "warn_has_alias": False,
                "warn_has_target": False,
                "no_such_command": True,
            }

        if used_alias is not None and (used_alias in dep_aliases or norm(used_alias) in {norm(a) for a in dep_aliases}):
            warned = True
            exp_a = case.get("expect_alias_in_warning")
            exp_t = case.get("expect_target_in_warning")
            if exp_a and (used_alias == exp_a or norm(used_alias) == norm(exp_a)):
                warn_alias_ok = True
            if exp_t and target == exp_t:
                warn_target_ok = True

        ran.append(f"RAN:{target}:{target}:{item}")
        if not spec.get("chain"):
            break

    return {
        "exit_code": 0,
        "ran": ran,
        "warned": warned,
        "warn_has_alias": warn_alias_ok,
        "warn_has_target": warn_target_ok,
        "no_such_command": False,
    }


def _eval_hidden_kind(kind: str, spec: dict) -> bool:
    obj = spec.get("obj")
    env = spec.get("env") or {}
    if kind == "ctx_obj_basic":
        return bool(isinstance(obj, dict) and obj.get("basic"))
    if kind == "env_hide_adv":
        return env.get("BF_HIDE_ADV") == "1"
    if kind == "parent_obj_restricted":
        return bool(isinstance(obj, dict) and obj.get("restricted"))
    raise ValueError(kind)


def _oracle_hidden_if(case: dict) -> dict:
    spec = case["spec"]
    for ospec in spec["options"]:
        if ospec.get("hidden_if_kind") == "non_callable":
            return {"error": "TypeError"}

    hidden_flags: set[str] = set()
    for ospec in spec["options"]:
        is_h = bool(ospec.get("hidden", False))
        if not is_h and "hidden_if_kind" in ospec:
            is_h = _eval_hidden_kind(ospec["hidden_if_kind"], spec)
        if is_h:
            for d in ospec["decls"]:
                if d.startswith("-"):
                    hidden_flags.add(d)

    if case.get("check_completion"):
        comps = ["--help"]
        for ospec in spec["options"]:
            longs = [d for d in ospec["decls"] if d.startswith("--")]
            if any(d in hidden_flags for d in longs):
                continue
            comps.extend(longs)
        return {"completions": sorted(comps)}

    args = list(case.get("args", []))
    if "--help" in args:
        return {
            "exit_code": 0,
            "visible_flags": {
                flag: (flag not in hidden_flags)
                for flag in case.get("check_flags", [])
            },
        }

    # Runtime CLI parsing continues to accept hidden options
    params: dict[str, object] = {}
    by_flag: dict[str, dict] = {}
    for ospec in spec["options"]:
        dest = _opt_dest(ospec)
        params[dest] = ospec.get("default", False if ospec.get("is_flag") else None)
        for d in ospec["decls"]:
            by_flag[d] = ospec

    i = 0
    while i < len(args):
        ospec = by_flag[args[i]]
        dest = _opt_dest(ospec)
        if ospec.get("is_flag"):
            params[dest] = True
            i += 1
        else:
            params[dest] = args[i + 1]
            i += 2

    return {"exit_code": 0, "params": {k: params[k] for k in sorted(params)}}


def _try_convert_prompt(val: str, type_name: str):
    if type_name == "int":
        return int(val)
    if type_name == "float":
        return float(val)
    if type_name == "choice_ab":
        if val in ("alpha", "beta"):
            return val
        raise ValueError("invalid choice")
    return val


def _oracle_max_retries(case: dict) -> dict:
    spec = case["spec"]
    if "max_retries" in spec and spec["max_retries"] is not None:
        mr = spec["max_retries"]
        if isinstance(mr, bool) or not isinstance(mr, int) or mr < 0:
            return {"error": "ValueError"}
    max_retries = spec.get("max_retries")
    type_name = spec.get("type", "int")
    default = spec.get("default")
    confirm = spec.get("confirmation_prompt", False)
    lines = case.get("stdin", "").splitlines()
    idx = 0

    def next_line():
        nonlocal idx
        if idx >= len(lines):
            return None
        v = lines[idx]
        idx += 1
        return v

    retries = 0
    errors = 0
    while True:
        while True:
            val = next_line()
            if val is None:
                return {
                    "exit_code": 1,
                    "result_line": None,
                    "error_count": errors,
                    "max_retries_exceeded": False,
                    "masked_ok": True,
                }
            if val:
                break
            if default is not None:
                val = str(default)
                break
        try:
            converted = _try_convert_prompt(val, type_name)
        except ValueError:
            errors += 1
            if max_retries is not None and retries >= max_retries:
                errors += 1  # UsageError printed by Click exception handler
                return {
                    "exit_code": 2,
                    "result_line": None,
                    "error_count": errors,
                    "max_retries_exceeded": True,
                    "masked_ok": True,
                }
            retries += 1
            continue

        if not confirm:
            return {
                "exit_code": 0,
                "result_line": f"RESULT={converted!r}",
                "error_count": errors,
                "max_retries_exceeded": False,
                "masked_ok": True,
            }

        while True:
            val2 = next_line()
            if val2 is None:
                return {
                    "exit_code": 1,
                    "result_line": None,
                    "error_count": errors,
                    "max_retries_exceeded": False,
                    "masked_ok": True,
                }
            if val2 or (not val and not val2):
                break
        if val == val2:
            return {
                "exit_code": 0,
                "result_line": f"RESULT={converted!r}",
                "error_count": errors,
                "max_retries_exceeded": False,
                "masked_ok": True,
            }
        errors += 1
        if max_retries is not None and retries >= max_retries:
            errors += 1
            return {
                "exit_code": 2,
                "result_line": None,
                "error_count": errors,
                "max_retries_exceeded": True,
                "masked_ok": True,
            }
        retries += 1


def _oracle_choice_aliases(case: dict) -> dict:
    spec = case["spec"]
    use_enum = bool(spec.get("enum_mode", False))
    choices = ["FAST", "SAFE"] if use_enum else list(spec["choices"])
    aliases = dict(spec.get("aliases") or {})
    if "aliases" in spec and spec["aliases"] is not None:
        for _, target in aliases.items():
            if target not in choices:
                return {"error": "ValueError"}

    args = list(case.get("args", []))
    if "--help" in args:
        cs = spec.get("case_sensitive", True)
        canonical_strs = [c if cs else c.casefold() for c in choices]
        return {
            "exit_code": 0,
            "metavar_checks": {
                tok: (tok in canonical_strs) for tok in case.get("check_metavar_tokens", [])
            },
        }

    raw = args[1]
    cs = bool(spec.get("case_sensitive", True))
    norm_fn = (lambda s: (s.lower() if spec.get("token_normalize") == "lower" else s))
    key_fn = (lambda s: norm_fn(s).casefold() if not cs else norm_fn(s))
    nval = key_fn(raw)

    canon_map = {key_fn(c): c for c in choices}
    if nval in canon_map:
        return {"exit_code": 0, "mode": canon_map[nval], "invalid_choice": False}

    alias_map = {key_fn(k): v for k, v in aliases.items()}
    if nval in alias_map:
        return {"exit_code": 0, "mode": alias_map[nval], "invalid_choice": False}

    return {"exit_code": 2, "mode": None, "invalid_choice": True}


def cases_for_click(rule_id: str, seed: int = 2026) -> list[dict]:
    """Generate parameterized witness cases across change, preservation, and interaction."""
    rng = random.Random(seed)
    cases: list[dict] = []

    if rule_id == "exclusive_group":
        base_opts = [
            {"decls": ["--json"], "is_flag": True, "exclusive_group": "fmt"},
            {"decls": ["--yaml"], "is_flag": True, "exclusive_group": "fmt"},
            {"decls": ["--verbose", "-v"], "is_flag": True},
        ]
        # Change witnesses: two explicit CLI flags in same group -> exit_code 2
        for a, b in (("--json", "--yaml"), ("--yaml", "--json")):
            cases.append({"kind": "change", "spec": {"options": base_opts}, "args": [a, b]})
        for grp_name, d1, d2 in (
            ("transport", ["--http"], ["--grpc"]),
            ("auth", ["--token"], ["--keyfile"]),
        ):
            opts = [
                {"decls": d1, "exclusive_group": grp_name},
                {"decls": d2, "exclusive_group": grp_name},
            ]
            cases.append({"kind": "change", "spec": {"options": opts}, "args": [d1[0], "a", d2[0], "b"]})
        # Non-string exclusive_group error validation
        cases.append({"kind": "change", "spec": {"options": [{"decls": ["--bad"], "exclusive_group": 123}]}, "args": []})

        # Preservation witnesses: only one option, defaults, multiple occurrences of same option, unrelated groups, --help
        cases.append({"kind": "preservation", "spec": {"options": base_opts}, "args": ["--json", "-v"]})
        cases.append({"kind": "preservation", "spec": {"options": base_opts}, "args": []})
        cases.append({"kind": "preservation", "spec": {"options": base_opts}, "args": ["--help"]})
        default_opts = [
            {"decls": ["--fast"], "is_flag": True, "default": True, "exclusive_group": "mode"},
            {"decls": ["--slow"], "is_flag": True, "exclusive_group": "mode"},
        ]
        cases.append({"kind": "preservation", "spec": {"options": default_opts}, "args": ["--slow"]})
        multi_opts = [
            {"decls": ["--tag"], "multiple": True, "exclusive_group": "src"},
            {"decls": ["--file"], "exclusive_group": "src"},
        ]
        cases.append({"kind": "preservation", "spec": {"options": multi_opts}, "args": ["--tag", "a", "--tag", "b"]})
        two_group_opts = [
            {"decls": ["--a1"], "is_flag": True, "exclusive_group": "g1"},
            {"decls": ["--a2"], "is_flag": True, "exclusive_group": "g1"},
            {"decls": ["--b1"], "is_flag": True, "exclusive_group": "g2"},
            {"decls": ["--b2"], "is_flag": True, "exclusive_group": "g2"},
        ]
        cases.append({"kind": "preservation", "spec": {"options": two_group_opts}, "args": ["--a1", "--b2"]})

        # Interaction witnesses: envvar + CLI, secondary --no-flag + CLI, default_map non-conflict, resilient_parsing
        env_opts = [
            {"decls": ["--json"], "is_flag": True, "envvar": "BF_JSON", "show_envvar": True, "exclusive_group": "fmt"},
            {"decls": ["--yaml"], "is_flag": True, "exclusive_group": "fmt"},
        ]
        cases.append({"kind": "interaction", "spec": {"options": env_opts}, "args": ["--yaml"], "env": {"BF_JSON": "1"}})
        cases.append({"kind": "interaction", "spec": {"options": env_opts}, "args": [], "env": {"BF_JSON": "1"}})
        sec_opts = [
            {"decls": ["--color/--no-color"], "default": True, "exclusive_group": "paint"},
            {"decls": ["--plain"], "is_flag": True, "exclusive_group": "paint"},
        ]
        cases.append({"kind": "interaction", "spec": {"options": sec_opts}, "args": ["--no-color", "--plain"]})
        cases.append({"kind": "interaction", "spec": {"options": sec_opts}, "args": ["--plain"]})
        dm_opts = [
            {"decls": ["--json"], "is_flag": True, "exclusive_group": "fmt"},
            {"decls": ["--yaml"], "is_flag": True, "exclusive_group": "fmt"},
        ]
        cases.append({"kind": "interaction", "spec": {"options": dm_opts, "context_settings": {"default_map": {"json": True}}}, "args": ["--yaml"]})
        cases.append({"kind": "interaction", "spec": {"options": base_opts}, "args": ["--json", "--yaml"], "resilient_parsing": True})

    elif rule_id == "group_aliases":
        spec_basic = {
            "commands": ["deploy", "remove", "status"],
            "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"},
            "deprecated_aliases": ["del"],
        }
        # Change witnesses: non-deprecated alias, deprecated alias warning, alias target info
        cases.append({"kind": "change", "spec": spec_basic, "args": ["dep", "web"]})
        cases.append({"kind": "change", "spec": spec_basic, "args": ["rm", "cache"]})
        cases.append({"kind": "change", "spec": spec_basic, "args": ["del", "tmp"], "expect_alias_in_warning": "del", "expect_target_in_warning": "remove"})
        # Broken alias targeting nonexistent subcommand -> NoSuchCommand
        cases.append({"kind": "change", "spec": {"commands": ["status"], "aliases": {"ghost": "missing"}}, "args": ["ghost"]})

        # Preservation witnesses: direct canonical subcommand, unknown command, help listing omits aliases
        cases.append({"kind": "preservation", "spec": spec_basic, "args": ["deploy", "web"]})
        cases.append({"kind": "preservation", "spec": spec_basic, "args": ["remove", "tmp"]})
        cases.append({"kind": "preservation", "spec": spec_basic, "args": ["unknown"]})
        cases.append({"kind": "preservation", "spec": spec_basic, "check_help": True})
        # Canonical command shadows same-named alias without emitting deprecation warning
        shadow_spec = {
            "commands": ["rm", "remove"],
            "aliases": {"rm": "remove"},
            "deprecated_aliases": ["rm"],
        }
        cases.append({"kind": "preservation", "spec": shadow_spec, "args": ["rm", "node"]})

        # Interaction witnesses: chain=True with mix of alias + deprecated alias + canonical, token_normalize_func=lower
        chain_spec = {
            "commands": ["build", "test", "clean"],
            "aliases": {"b": "build", "c": "clean"},
            "deprecated_aliases": ["c"],
            "chain": True,
        }
        cases.append({"kind": "interaction", "spec": chain_spec, "args": ["b", "c", "test"], "expect_alias_in_warning": "c", "expect_target_in_warning": "clean"})
        norm_spec = {
            "commands": ["deploy", "remove"],
            "aliases": {"dep": "deploy", "del": "remove"},
            "deprecated_aliases": ["del"],
            "token_normalize": "lower",
        }
        cases.append({"kind": "interaction", "spec": norm_spec, "args": ["DEP", "srv"]})
        cases.append({"kind": "interaction", "spec": norm_spec, "args": ["DEL", "srv"], "expect_alias_in_warning": "DEL", "expect_target_in_warning": "remove"})

    elif rule_id == "hidden_if":
        spec_obj = {
            "obj": {"basic": True},
            "options": [
                {"decls": ["--normal"], "help": "Normal flag"},
                {"decls": ["--advanced"], "is_flag": True, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"},
                {"decls": ["--always-hidden"], "is_flag": True, "hidden": True, "help": "Secret"},
            ],
        }
        spec_obj_false = {**spec_obj, "obj": {"basic": False}}
        # Change witnesses: hidden_if(ctx) hides in --help when True, shows when False, non-callable rejected
        cases.append({"kind": "change", "spec": spec_obj, "args": ["--help"], "check_flags": ["--normal", "--advanced", "--always-hidden"]})
        cases.append({"kind": "change", "spec": spec_obj_false, "args": ["--help"], "check_flags": ["--normal", "--advanced", "--always-hidden"]})
        cases.append({"kind": "change", "spec": {"options": [{"decls": ["--bad"], "hidden_if_kind": "non_callable"}]}, "args": []})

        # Preservation: static hidden=True still hides even when predicate false; hidden_if=None shown
        spec_static = {
            "options": [
                {"decls": ["--visible"], "help": "Visible"},
                {"decls": ["--secret"], "hidden": True, "help": "Hidden"},
            ]
        }
        cases.append({"kind": "preservation", "spec": spec_static, "args": ["--help"], "check_flags": ["--visible", "--secret"]})
        # Runtime invocation still parses option hidden from help
        cases.append({"kind": "preservation", "spec": spec_obj, "args": ["--advanced", "--normal", "ok"]})

        # Interaction: envvar-based predicate, parent group context inheritance, ShellComplete omission
        spec_env_1 = {
            "env": {"BF_HIDE_ADV": "1"},
            "options": [
                {"decls": ["--base"], "help": "Base"},
                {"decls": ["--expert"], "hidden_if_kind": "env_hide_adv", "help": "Expert"},
            ],
        }
        spec_env_0 = {**spec_env_1, "env": {"BF_HIDE_ADV": "0"}}
        cases.append({"kind": "interaction", "spec": spec_env_1, "args": ["--help"], "check_flags": ["--base", "--expert"]})
        cases.append({"kind": "interaction", "spec": spec_env_0, "args": ["--help"], "check_flags": ["--base", "--expert"]})
        spec_nested = {
            "nested": True,
            "obj": {"restricted": True},
            "options": [
                {"decls": ["--public"], "help": "Pub"},
                {"decls": ["--admin"], "hidden_if_kind": "parent_obj_restricted", "help": "Admin"},
            ],
        }
        cases.append({"kind": "interaction", "spec": spec_nested, "args": ["--help"], "check_flags": ["--public", "--admin"]})
        cases.append({"kind": "interaction", "spec": spec_obj, "check_completion": True})
        cases.append({"kind": "interaction", "spec": spec_obj_false, "check_completion": True})

    elif rule_id == "max_retries":
        # Change witnesses: boundary retry exhaustion vs success on final allowed retry, invalid max_retries
        cases.append({"kind": "change", "spec": {"type": "int", "max_retries": 0}, "stdin": "bad\n"})
        cases.append({"kind": "change", "spec": {"type": "int", "max_retries": 0}, "stdin": "42\n"})
        cases.append({"kind": "change", "spec": {"type": "int", "max_retries": 2}, "stdin": "x\ny\n7\n"})
        cases.append({"kind": "change", "spec": {"type": "int", "max_retries": 2}, "stdin": "x\ny\nz\n"})
        for bad_mr in (-1, True, "two"):
            cases.append({"kind": "change", "spec": {"type": "int", "max_retries": bad_mr}, "stdin": "1\n"})

        # Preservation: max_retries=None allows >3 retries, default fallback on empty line, immediate valid input
        cases.append({"kind": "preservation", "spec": {"type": "int"}, "stdin": "a\nb\nc\nd\n9\n"})
        cases.append({"kind": "preservation", "spec": {"type": "int", "default": 10}, "stdin": "\n"})
        cases.append({"kind": "preservation", "spec": {"type": "choice_ab", "max_retries": None}, "stdin": "alpha\n"})

        # Interaction: confirmation_prompt mismatches share retry budget, hide_input masks secret on retry failures
        cases.append({"kind": "interaction", "spec": {"type": "str", "confirmation_prompt": True, "max_retries": 1}, "stdin": "sec\nwrong\nsec\nsec\n"})
        cases.append({"kind": "interaction", "spec": {"type": "str", "confirmation_prompt": True, "max_retries": 1}, "stdin": "sec\nw1\nsec\nw2\n"})
        cases.append({"kind": "interaction", "spec": {"type": "int", "confirmation_prompt": True, "max_retries": 2}, "stdin": "badint\n5\n6\n5\n5\n"})
        cases.append({"kind": "interaction", "spec": {"type": "int", "hide_input": True, "max_retries": 1}, "stdin": "secret999\nbad2\n", "masked_secret": "secret999"})

    elif rule_id == "choice_aliases":
        spec_basic = {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}
        # Change witnesses: aliases normalize to canonical choice, bad alias target raises ValueError
        for raw in ("js", "yml"):
            cases.append({"kind": "change", "spec": spec_basic, "args": ["--mode", raw]})
        cases.append({"kind": "change", "spec": spec_basic, "args": ["--mode", "xml"]})
        cases.append({"kind": "change", "spec": {"choices": ["a", "b"], "aliases": {"x": "nonexistent"}}, "args": []})

        # Preservation: direct choices unchanged, metavar omits aliases, aliases=None works identically
        for raw in ("json", "yaml", "toml"):
            cases.append({"kind": "preservation", "spec": spec_basic, "args": ["--mode", raw]})
        cases.append({"kind": "preservation", "spec": {"choices": ["json", "yaml"]}, "args": ["--mode", "json"]})
        cases.append({"kind": "preservation", "spec": spec_basic, "args": ["--help"], "check_metavar_tokens": ["json", "yaml", "toml", "js", "yml"]})

        # Interaction: case_sensitive=False with mixed-case alias, token_normalize_func=lower, Enum choices
        spec_ci = {"choices": ["JSON", "YAML"], "case_sensitive": False, "aliases": {"JS": "JSON", "Yml": "YAML"}}
        cases.append({"kind": "interaction", "spec": spec_ci, "args": ["--mode", "js"]})
        cases.append({"kind": "interaction", "spec": spec_ci, "args": ["--mode", "YML"]})
        spec_norm = {"choices": ["prod", "dev"], "aliases": {"p": "prod"}, "token_normalize": "lower"}
        cases.append({"kind": "interaction", "spec": spec_norm, "args": ["--mode", "P"]})
        spec_enum = {"choices": ["FAST", "SAFE"], "enum_mode": True, "aliases": {"quick": "FAST", "s": "SAFE"}}
        cases.append({"kind": "interaction", "spec": spec_enum, "args": ["--mode", "quick"]})

    # Shuffle deterministically while keeping category coverage
    rng.shuffle(cases)
    return cases


def _replace_once(src: str, target: str, replacement: str, label: str) -> str:
    if target not in src:
        raise ValueError(f"Patch target not found for {label}")
    if src.count(target) != 1:
        raise ValueError(f"Patch target not unique ({src.count(target)}) for {label}")
    return src.replace(target, replacement, 1)


def compile_click_patch(source: str, rule_id: str, variant: str = "reference") -> str:
    """Compile a Click source modification for ``reference``, ``alternative``, or semantic faults."""
    if variant == "missing":
        return source

    if rule_id == "exclusive_group":
        src = source
        # 1. Option.__init__ adds exclusive_group: str | None = None
        src = _replace_once(
            src,
            "    hide_input: bool\n    hidden: bool\n",
            "    hide_input: bool\n    hidden: bool\n    exclusive_group: str | None\n",
            "exclusive_group attr decl",
        )
        src = _replace_once(
            src,
            "        show_envvar: bool = False,\n        deprecated: bool | str = False,\n        **attrs: t.Any,",
            "        show_envvar: bool = False,\n        deprecated: bool | str = False,\n        exclusive_group: str | None = None,\n        **attrs: t.Any,",
            "exclusive_group init sig",
        )
        init_assign = (
            "        if exclusive_group is not None and not isinstance(exclusive_group, str):\n"
            "            raise TypeError(\"'exclusive_group' must be a string or None.\")\n"
            "        self.exclusive_group = exclusive_group\n"
        )
        src = _replace_once(
            src,
            "        self.hide_input = hide_input\n        self.hidden = hidden\n",
            "        self.hide_input = hide_input\n        self.hidden = hidden\n" + init_assign,
            "exclusive_group init assign",
        )
        # 2. Command.parse_args enforcement
        parse_anchor = (
            "        for name, value in ctx.params.items():\n"
            "            if value is UNSET:\n"
            "                ctx.params[name] = None\n"
        )
        if variant == "reference":
            check_code = parse_anchor + (
                "\n        if not ctx.resilient_parsing:\n"
                "            _active_groups: dict[str, list[Option]] = {}\n"
                "            _seen_group_names: dict[str, set[str]] = {}\n"
                "            for param in self.get_params(ctx):\n"
                "                if not isinstance(param, Option) or not param.exclusive_group:\n"
                "                    continue\n"
                "                src = ctx.get_parameter_source(param.name)\n"
                "                if src in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):\n"
                "                    seen = _seen_group_names.setdefault(param.exclusive_group, set())\n"
                "                    if param.name not in seen:\n"
                "                        seen.add(param.name)\n"
                "                        _active_groups.setdefault(param.exclusive_group, []).append(param)\n"
                "            for grp_name, conflict_params in _active_groups.items():\n"
                "                if len(conflict_params) > 1:\n"
                "                    hints = \", \".join(p.get_error_hint(ctx) for p in conflict_params)\n"
                "                    raise UsageError(\n"
                "                        f\"Mutually exclusive options in group {grp_name!r} cannot be used together: {hints}.\",\n"
                "                        ctx=ctx,\n"
                "                    )\n"
            )
        elif variant == "alternative":
            # Different implementation path: helper method tracking first active option per group
            check_code = parse_anchor + "\n        self._validate_exclusive_groups(ctx)\n"
            helper_anchor = (
                "    def parse_args(self, ctx: Context, args: list[str]) -> list[str]:\n"
                "        if not args and self.no_args_is_help and not ctx.resilient_parsing:\n"
                "            raise NoArgsIsHelpError(ctx)\n\n"
                "        parser = self.make_parser(ctx)"
            )
            helper_def = (
                "    def _validate_exclusive_groups(self, ctx: Context) -> None:\n"
                "        if ctx.resilient_parsing:\n"
                "            return\n"
                "        winners: dict[str, Option] = {}\n"
                "        for param in self.get_params(ctx):\n"
                "            if not isinstance(param, Option) or not param.exclusive_group:\n"
                "                continue\n"
                "            source = ctx.get_parameter_source(param.name)\n"
                "            if source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):\n"
                "                continue\n"
                "            prior = winners.get(param.exclusive_group)\n"
                "            if prior is not None and prior.name != param.name:\n"
                "                hints = f\"{prior.get_error_hint(ctx)}, {param.get_error_hint(ctx)}\"\n"
                "                raise UsageError(\n"
                "                    f\"Mutually exclusive options in group {param.exclusive_group!r} cannot be used together: {hints}.\",\n"
                "                    ctx=ctx,\n"
                "                )\n"
                "            winners.setdefault(param.exclusive_group, param)\n\n"
            )
            src = _replace_once(src, helper_anchor, helper_def + helper_anchor, "alt exclusive helper")
        elif variant == "partial":
            # Defect: ignores ENVIRONMENT source (envvar conflicts slip through)
            check_code = parse_anchor + (
                "\n        if not ctx.resilient_parsing:\n"
                "            _active: dict[str, list[Option]] = {}\n"
                "            for param in self.get_params(ctx):\n"
                "                if isinstance(param, Option) and param.exclusive_group:\n"
                "                    if ctx.get_parameter_source(param.name) is ParameterSource.COMMANDLINE:\n"
                "                        _active.setdefault(param.exclusive_group, []).append(param)\n"
                "            for grp_name, conflict_params in _active.items():\n"
                "                if len(conflict_params) > 1:\n"
                "                    hints = \", \".join(p.get_error_hint(ctx) for p in conflict_params)\n"
                "                    raise UsageError(f\"Mutually exclusive options in group {grp_name!r} cannot be used together: {hints}.\", ctx=ctx)\n"
            )
        elif variant == "default_changed":
            # Defect: checks truthy value instead of ParameterSource, causing defaults to conflict
            check_code = parse_anchor + (
                "\n        if not ctx.resilient_parsing:\n"
                "            _active: dict[str, list[Option]] = {}\n"
                "            for param in self.get_params(ctx):\n"
                "                if isinstance(param, Option) and param.exclusive_group:\n"
                "                    if ctx.params.get(param.name) not in (None, False, ()):\n"
                "                        _active.setdefault(param.exclusive_group, []).append(param)\n"
                "            for grp_name, conflict_params in _active.items():\n"
                "                if len(conflict_params) > 1:\n"
                "                    hints = \", \".join(p.get_error_hint(ctx) for p in conflict_params)\n"
                "                    raise UsageError(f\"Mutually exclusive options in group {grp_name!r} cannot be used together: {hints}.\", ctx=ctx)\n"
            )
        elif variant == "interaction":
            # Defect: skips resilient_parsing guard, crashing resilient parsing on conflicting flags
            check_code = parse_anchor + (
                "\n        _active: dict[str, list[Option]] = {}\n"
                "        for param in self.get_params(ctx):\n"
                "            if isinstance(param, Option) and param.exclusive_group:\n"
                "                if ctx.get_parameter_source(param.name) in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):\n"
                "                    _active.setdefault(param.exclusive_group, []).append(param)\n"
                "        for grp_name, conflict_params in _active.items():\n"
                "            if len(conflict_params) > 1:\n"
                "                hints = \", \".join(p.get_error_hint(ctx) for p in conflict_params)\n"
                "                raise UsageError(f\"Mutually exclusive options in group {grp_name!r} cannot be used together: {hints}.\", ctx=ctx)\n"
            )
        else:
            raise ValueError(f"Unknown variant {variant}")
        return _replace_once(src, parse_anchor, check_code, "exclusive_group parse_args")

    if rule_id == "group_aliases":
        src = _replace_once(
            source,
            "    _result_callback: t.Callable[..., t.Any] | None\n",
            "    _result_callback: t.Callable[..., t.Any] | None\n    aliases: dict[str, str]\n    deprecated_aliases: set[str]\n",
            "group_aliases class attrs",
        )
        src = _replace_once(
            src,
            "        chain: bool = False,\n        result_callback: t.Callable[..., t.Any] | None = None,\n        **kwargs: t.Any,",
            "        chain: bool = False,\n        result_callback: t.Callable[..., t.Any] | None = None,\n"
            "        aliases: cabc.Mapping[str, str] | None = None,\n"
            "        deprecated_aliases: cabc.Collection[str] | None = None,\n        **kwargs: t.Any,",
            "group_aliases init sig",
        )
        src = _replace_once(
            src,
            "        self.chain = chain\n",
            "        self.chain = chain\n"
            "        self.aliases = dict(aliases) if aliases is not None else {}\n"
            "        self.deprecated_aliases = set(deprecated_aliases) if deprecated_aliases is not None else set()\n",
            "group_aliases init assign",
        )
        resolve_target = (
            "        cmd_name = make_str(args[0])\n\n"
            "        # Get the command\n"
            "        cmd = self.get_command(ctx, cmd_name)\n\n"
            "        # If we can't find the command but there is a normalization\n"
            "        # function available, we try with that one.\n"
            "        if cmd is None and ctx.token_normalize_func is not None:\n"
            "            cmd_name = ctx.token_normalize_func(cmd_name)\n"
            "            cmd = self.get_command(ctx, cmd_name)\n"
        )
        if variant == "reference":
            resolve_rep = (
                "        raw_cmd_name = make_str(args[0])\n"
                "        cmd_name = raw_cmd_name\n"
                "        used_alias: str | None = None\n\n"
                "        cmd = self.get_command(ctx, cmd_name)\n"
                "        if cmd is None and cmd_name in self.aliases:\n"
                "            target_name = self.aliases[cmd_name]\n"
                "            cmd = self.get_command(ctx, target_name)\n"
                "            if cmd is not None:\n"
                "                used_alias = cmd_name\n"
                "                cmd_name = target_name\n\n"
                "        if cmd is None and ctx.token_normalize_func is not None:\n"
                "            norm_name = ctx.token_normalize_func(raw_cmd_name)\n"
                "            cmd = self.get_command(ctx, norm_name)\n"
                "            if cmd is not None:\n"
                "                cmd_name = norm_name\n"
                "            else:\n"
                "                norm_aliases = {ctx.token_normalize_func(k): v for k, v in self.aliases.items()}\n"
                "                if norm_name in norm_aliases:\n"
                "                    target_name = norm_aliases[norm_name]\n"
                "                    cmd = self.get_command(ctx, target_name)\n"
                "                    if cmd is not None:\n"
                "                        used_alias = raw_cmd_name\n"
                "                        cmd_name = target_name\n\n"
                "        if cmd is not None and used_alias is not None and not ctx.resilient_parsing:\n"
                "            norm_dep = (\n"
                "                {ctx.token_normalize_func(a) for a in self.deprecated_aliases}\n"
                "                if ctx.token_normalize_func is not None\n"
                "                else self.deprecated_aliases\n"
                "            )\n"
                "            alias_check = ctx.token_normalize_func(used_alias) if ctx.token_normalize_func is not None else used_alias\n"
                "            if used_alias in self.deprecated_aliases or alias_check in norm_dep:\n"
                "                msg = f\"DeprecationWarning: The command alias {used_alias!r} is deprecated; use {cmd_name!r} instead.\"\n"
                "                echo(style(msg, fg=\"red\"), err=True)\n"
            )
        elif variant == "alternative":
            # Helper-method based alias resolution
            helper_anchor = "    def resolve_command(\n        self, ctx: Context, args: list[str]\n    ) -> tuple[str | None, Command | None, list[str]]:"
            helper_def = (
                "    def _resolve_alias_target(self, ctx: Context, raw_name: str) -> tuple[str, Command | None, str | None]:\n"
                "        norm = ctx.token_normalize_func\n"
                "        candidates = [raw_name]\n"
                "        if norm is not None:\n"
                "            candidates.append(norm(raw_name))\n"
                "        for cand in candidates:\n"
                "            cmd = self.get_command(ctx, cand)\n"
                "            if cmd is not None:\n"
                "                return cand, cmd, None\n"
                "        alias_table = dict(self.aliases)\n"
                "        if norm is not None:\n"
                "            alias_table.update({norm(k): v for k, v in self.aliases.items()})\n"
                "        for cand in candidates:\n"
                "            if cand in alias_table:\n"
                "                target = alias_table[cand]\n"
                "                cmd = self.get_command(ctx, target)\n"
                "                if cmd is not None:\n"
                "                    return target, cmd, raw_name\n"
                "        return candidates[-1], None, None\n\n"
            )
            src = _replace_once(src, helper_anchor, helper_def + helper_anchor, "alt group alias helper")
            resolve_rep = (
                "        cmd_name, cmd, used_alias = self._resolve_alias_target(ctx, make_str(args[0]))\n"
                "        if cmd is not None and used_alias is not None and not ctx.resilient_parsing:\n"
                "            norm = ctx.token_normalize_func\n"
                "            dep_set = set(self.deprecated_aliases) | ({norm(a) for a in self.deprecated_aliases} if norm else set())\n"
                "            if used_alias in dep_set or (norm is not None and norm(used_alias) in dep_set):\n"
                "                echo(style(f\"DeprecationWarning: The command alias {used_alias!r} is deprecated; use {cmd_name!r} instead.\", fg=\"red\"), err=True)\n"
            )
        elif variant == "partial":
            # Defect: resolves aliases but never emits deprecation warning
            resolve_rep = (
                "        raw = make_str(args[0])\n"
                "        cmd_name = raw\n"
                "        cmd = self.get_command(ctx, cmd_name)\n"
                "        if cmd is None and cmd_name in self.aliases:\n"
                "            cmd_name = self.aliases[cmd_name]\n"
                "            cmd = self.get_command(ctx, cmd_name)\n"
                "        if cmd is None and ctx.token_normalize_func is not None:\n"
                "            cmd_name = ctx.token_normalize_func(raw)\n"
                "            cmd = self.get_command(ctx, cmd_name)\n"
            )
        elif variant == "default_changed":
            # Defect: pollutes list_commands with aliases, breaking help listing preservation
            resolve_rep = (
                "        raw_cmd_name = make_str(args[0])\n"
                "        cmd_name = self.aliases.get(raw_cmd_name, raw_cmd_name)\n"
                "        cmd = self.get_command(ctx, cmd_name)\n"
                "        if raw_cmd_name in self.deprecated_aliases and cmd is not None:\n"
                "            echo(style(f\"DeprecationWarning: The command alias {raw_cmd_name!r} is deprecated; use {cmd_name!r} instead.\", fg=\"red\"), err=True)\n"
            )
            src = _replace_once(
                src,
                "    def list_commands(self, ctx: Context) -> list[str]:\n        \"\"\"Returns a list of subcommand names in the order they should appear.\"\"\"\n        return sorted(self.commands)",
                "    def list_commands(self, ctx: Context) -> list[str]:\n        \"\"\"Returns a list of subcommand names in the order they should appear.\"\"\"\n        return sorted(set(self.commands) | set(self.aliases))",
                "default_changed list_commands",
            )
        elif variant == "interaction":
            # Defect: forgets token_normalize_func on alias lookup and ignores canonical precedence
            resolve_rep = (
                "        raw = make_str(args[0])\n"
                "        used_alias = raw if raw in self.aliases else None\n"
                "        cmd_name = self.aliases[raw] if used_alias else raw\n"
                "        cmd = self.get_command(ctx, cmd_name)\n"
                "        if used_alias and used_alias in self.deprecated_aliases and cmd is not None:\n"
                "            echo(style(f\"DeprecationWarning: The command alias {used_alias!r} is deprecated; use {cmd_name!r} instead.\", fg=\"red\"), err=True)\n"
            )
        else:
            raise ValueError(f"Unknown variant {variant}")
        return _replace_once(src, resolve_target, resolve_rep, "group_aliases resolve")

    if rule_id == "hidden_if":
        src = _replace_once(
            source,
            "    hide_input: bool\n    hidden: bool\n",
            "    hide_input: bool\n    hidden: bool\n    hidden_if: t.Callable[[Context], bool] | None\n",
            "hidden_if attr decl",
        )
        src = _replace_once(
            src,
            "        hidden: bool = False,\n        show_choices: bool = True,",
            "        hidden: bool = False,\n        hidden_if: t.Callable[[Context], bool] | None = None,\n        show_choices: bool = True,",
            "hidden_if init sig",
        )
        src = _replace_once(
            src,
            "        self.hide_input = hide_input\n        self.hidden = hidden\n",
            "        self.hide_input = hide_input\n        self.hidden = hidden\n"
            "        if hidden_if is not None and not callable(hidden_if):\n"
            "            raise TypeError(\"'hidden_if' must be callable or None.\")\n"
            "        self.hidden_if = hidden_if\n",
            "hidden_if init assign",
        )
        help_target = "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n        if self.hidden:\n            return None"
        comp_target = "                    or param.hidden\n"
        if variant == "reference":
            src = _replace_once(
                src,
                help_target,
                "    def is_hidden(self, ctx: Context) -> bool:\n"
                "        return bool(self.hidden or (self.hidden_if is not None and self.hidden_if(ctx)))\n\n"
                "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n"
                "        if self.is_hidden(ctx):\n"
                "            return None",
                "hidden_if help_record",
            )
            src = _replace_once(src, comp_target, "                    or param.is_hidden(ctx)\n", "hidden_if shell_complete")
        elif variant == "alternative":
            # Inline evaluation in both get_help_record and shell_complete without extra public method
            src = _replace_once(
                src,
                help_target,
                "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n"
                "        if self.hidden or (self.hidden_if is not None and bool(self.hidden_if(ctx))):\n"
                "            return None",
                "alt hidden_if help_record",
            )
            src = _replace_once(
                src,
                comp_target,
                "                    or param.hidden or (param.hidden_if is not None and bool(param.hidden_if(ctx)))\n",
                "alt hidden_if shell_complete",
            )
        elif variant == "partial":
            # Defect: checks hidden_if in help_record ONLY, forgets shell_complete
            src = _replace_once(
                src,
                help_target,
                "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n"
                "        if self.hidden or (self.hidden_if is not None and self.hidden_if(ctx)):\n"
                "            return None",
                "partial hidden_if help_record",
            )
        elif variant == "default_changed":
            # Defect: hidden_if overrides static hidden=True when hidden_if returns False
            src = _replace_once(
                src,
                help_target,
                "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n"
                "        if (self.hidden_if is not None and self.hidden_if(ctx)) or (self.hidden_if is None and self.hidden):\n"
                "            return None",
                "default_changed hidden_if",
            )
        elif variant == "interaction":
            # Defect: skips hidden_if in shell_complete AND rejects CLI usage when hidden_if is True
            src = _replace_once(
                src,
                help_target,
                "    def get_help_record(self, ctx: Context) -> tuple[str, str] | None:\n"
                "        if self.hidden or (self.hidden_if is not None and self.hidden_if(ctx)):\n"
                "            return None",
                "interaction hidden_if help",
            )
            src = _replace_once(
                src,
                "        with augment_usage_errors(ctx, param=self):\n            value, source = self.consume_value(ctx, opts)",
                "        if isinstance(self, Option) and self.hidden_if is not None and self.hidden_if(ctx) and opts.get(self.name, UNSET) is not UNSET:\n"
                "            raise UsageError(\"Option is hidden\", ctx=ctx)\n"
                "        with augment_usage_errors(ctx, param=self):\n            value, source = self.consume_value(ctx, opts)",
                "interaction hidden_if runtime block",
            )
        else:
            raise ValueError(f"Unknown variant {variant}")
        return src

    if rule_id == "max_retries":
        src = _replace_once(
            source,
            "    show_choices: bool = True,\n) -> str: ...",
            "    show_choices: bool = True,\n    max_retries: int | None = None,\n) -> str: ...",
            "prompt overload 1",
        )
        src = _replace_once(
            src,
            "    show_choices: bool = True,\n) -> V: ...",
            "    show_choices: bool = True,\n    max_retries: int | None = None,\n) -> V: ...",
            "prompt overload 2",
        )
        src = _replace_once(
            src,
            "    show_choices: bool = True,\n) -> V:\n    \"\"\"Prompts a user for input.",
            "    show_choices: bool = True,\n    max_retries: int | None = None,\n) -> V:\n    \"\"\"Prompts a user for input.",
            "prompt def sig",
        )
        loop_target = (
            "    while True:\n"
            "        while True:\n"
            "            value = prompt_func(prompt)\n"
            "            if value:\n"
            "                break\n"
            "            elif default is not None:\n"
            "                # Defaults of any type are accepted and round trip through\n"
            "                # value_proc like typed input, so the annotation is only\n"
            "                # accurate for typed input.\n"
            "                value = t.cast(\"str\", default)\n"
            "                break\n"
            "        try:\n"
            "            result = value_proc(value)\n"
            "        except UsageError as e:\n"
            "            message = _mask_hidden_input(e.message, value) if hide_input else e.message\n"
            "            echo(_(\"Error: {message}\").format(message=message), err=err)\n"
            "            continue\n"
            "        if not confirmation_prompt:\n"
            "            return result\n"
            "        while True:\n"
            "            value2 = prompt_func(confirmation_prompt)\n"
            "            is_empty = not value and not value2\n"
            "            if value2 or is_empty:\n"
            "                break\n"
            "        if value == value2:\n"
            "            return result\n"
            "        echo(_(\"Error: The two entered values do not match.\"), err=err)"
        )
        validation = (
            "    if max_retries is not None and (isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries < 0):\n"
            "        raise ValueError(\"'max_retries' must be a non-negative integer or None.\")\n"
        )
        if variant == "reference":
            rep = validation + (
                "    _retries = 0\n"
                "    while True:\n"
                "        while True:\n"
                "            value = prompt_func(prompt)\n"
                "            if value:\n"
                "                break\n"
                "            elif default is not None:\n"
                "                value = t.cast(\"str\", default)\n"
                "                break\n"
                "        try:\n"
                "            result = value_proc(value)\n"
                "        except UsageError as e:\n"
                "            message = _mask_hidden_input(e.message, value) if hide_input else e.message\n"
                "            echo(_(\"Error: {message}\").format(message=message), err=err)\n"
                "            if max_retries is not None:\n"
                "                if _retries >= max_retries:\n"
                "                    raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\") from e\n"
                "                _retries += 1\n"
                "            continue\n"
                "        if not confirmation_prompt:\n"
                "            return result\n"
                "        while True:\n"
                "            value2 = prompt_func(confirmation_prompt)\n"
                "            is_empty = not value and not value2\n"
                "            if value2 or is_empty:\n"
                "                break\n"
                "        if value == value2:\n"
                "            return result\n"
                "        echo(_(\"Error: The two entered values do not match.\"), err=err)\n"
                "        if max_retries is not None:\n"
                "            if _retries >= max_retries:\n"
                "                raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\")\n"
                "            _retries += 1"
            )
        elif variant == "alternative":
            # Counts down remaining attempts explicitly from max_retries + 1
            rep = validation + (
                "    remaining = None if max_retries is None else (max_retries + 1)\n"
                "    while True:\n"
                "        while True:\n"
                "            value = prompt_func(prompt)\n"
                "            if value:\n"
                "                break\n"
                "            elif default is not None:\n"
                "                value = t.cast(\"str\", default)\n"
                "                break\n"
                "        failed_exc: UsageError | None = None\n"
                "        try:\n"
                "            result = value_proc(value)\n"
                "        except UsageError as e:\n"
                "            message = _mask_hidden_input(e.message, value) if hide_input else e.message\n"
                "            echo(_(\"Error: {message}\").format(message=message), err=err)\n"
                "            failed_exc = e\n"
                "        if failed_exc is None:\n"
                "            if not confirmation_prompt:\n"
                "                return result\n"
                "            while True:\n"
                "                value2 = prompt_func(confirmation_prompt)\n"
                "                is_empty = not value and not value2\n"
                "                if value2 or is_empty:\n"
                "                    break\n"
                "            if value == value2:\n"
                "                return result\n"
                "            echo(_(\"Error: The two entered values do not match.\"), err=err)\n"
                "        if remaining is not None:\n"
                "            remaining -= 1\n"
                "            if remaining <= 0:\n"
                "                raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\") from failed_exc"
            )
        elif variant == "partial":
            # Defect: handles value_proc errors but forgets confirmation_prompt retry cap
            rep = validation + (
                "    _retries = 0\n"
                "    while True:\n"
                "        while True:\n"
                "            value = prompt_func(prompt)\n"
                "            if value:\n"
                "                break\n"
                "            elif default is not None:\n"
                "                value = t.cast(\"str\", default)\n"
                "                break\n"
                "        try:\n"
                "            result = value_proc(value)\n"
                "        except UsageError as e:\n"
                "            message = _mask_hidden_input(e.message, value) if hide_input else e.message\n"
                "            echo(_(\"Error: {message}\").format(message=message), err=err)\n"
                "            if max_retries is not None and _retries >= max_retries:\n"
                "                raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\") from e\n"
                "            _retries += 1\n"
                "            continue\n"
                "        if not confirmation_prompt:\n"
                "            return result\n"
                "        while True:\n"
                "            value2 = prompt_func(confirmation_prompt)\n"
                "            if value2 or (not value and not value2):\n"
                "                break\n"
                "        if value == value2:\n"
                "            return result\n"
                "        echo(_(\"Error: The two entered values do not match.\"), err=err)"
            )
        elif variant == "default_changed":
            # Defect: off-by-one (raises one retry too early when _retries + 1 >= max_retries)
            rep = validation + (
                "    _retries = 0\n"
                "    while True:\n"
                "        while True:\n"
                "            value = prompt_func(prompt)\n"
                "            if value:\n"
                "                break\n"
                "            elif default is not None:\n"
                "                value = t.cast(\"str\", default)\n"
                "                break\n"
                "        try:\n"
                "            result = value_proc(value)\n"
                "        except UsageError as e:\n"
                "            echo(_(\"Error: {message}\").format(message=e.message), err=err)\n"
                "            _retries += 1\n"
                "            if max_retries is not None and _retries >= max_retries:\n"
                "                raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\") from e\n"
                "            continue\n"
                "        if not confirmation_prompt:\n"
                "            return result\n"
                "        while True:\n"
                "            value2 = prompt_func(confirmation_prompt)\n"
                "            if value2 or (not value and not value2):\n"
                "                break\n"
                "        if value == value2:\n"
                "            return result\n"
                "        echo(_(\"Error: The two entered values do not match.\"), err=err)\n"
                "        _retries += 1\n"
                "        if max_retries is not None and _retries >= max_retries:\n"
                "            raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\")"
            )
        elif variant == "interaction":
            # Defect: omits hide_input masking when emitting error before max_retries check
            rep = (
                "    _retries = 0\n"
                "    while True:\n"
                "        while True:\n"
                "            value = prompt_func(prompt)\n"
                "            if value:\n"
                "                break\n"
                "            elif default is not None:\n"
                "                value = t.cast(\"str\", default)\n"
                "                break\n"
                "        try:\n"
                "            result = value_proc(value)\n"
                "        except UsageError as e:\n"
                "            echo(_(\"Error: {message}\").format(message=e.message), err=err)\n"
                "            if max_retries is not None:\n"
                "                if _retries >= max_retries:\n"
                "                    raise UsageError(f\"Maximum prompt retries ({max_retries}) exceeded.\") from e\n"
                "                _retries += 1\n"
                "            continue\n"
                "        if not confirmation_prompt:\n"
                "            return result\n"
                "        while True:\n"
                "            value2 = prompt_func(confirmation_prompt)\n"
                "            if value2 or (not value and not value2):\n"
                "                break\n"
                "        if value == value2:\n"
                "            return result\n"
                "        echo(_(\"Error: The two entered values do not match.\"), err=err)"
            )
        else:
            raise ValueError(f"Unknown variant {variant}")
        return _replace_once(src, loop_target, rep, "max_retries prompt loop")

    if rule_id == "choice_aliases":
        src = _replace_once(
            source,
            "    choices: tuple[_ValueT_co, ...]\n    case_sensitive: bool\n\n    def __init__(\n        self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True\n    ) -> None:\n        self.choices = tuple(choices)\n        self.case_sensitive = case_sensitive",
            "    choices: tuple[_ValueT_co, ...]\n    case_sensitive: bool\n    aliases: dict[str, _ValueT_co]\n\n    def __init__(\n        self,\n        choices: cabc.Iterable[_ValueT_co],\n        case_sensitive: bool = True,\n        aliases: cabc.Mapping[str, _ValueT_co] | None = None,\n    ) -> None:\n        self.choices = tuple(choices)\n        self.case_sensitive = case_sensitive\n        self.aliases = dict(aliases) if aliases is not None else {}\n        for _alias, _target in self.aliases.items():\n            if _target not in self.choices:\n                raise ValueError(f\"Alias {_alias!r} maps to unknown choice {_target!r}.\")",
            "choice_aliases init",
        )
        convert_target = (
            "        try:\n"
            "            return next(\n"
            "                original\n"
            "                for original, normalized in normalized_mapping.items()\n"
            "                if normalized == normed_value\n"
            "            )\n"
            "        except StopIteration:\n"
            "            self.fail(\n"
            "                self.get_invalid_choice_message(value=value, ctx=ctx),\n"
            "                param=param,\n"
            "                ctx=ctx,\n"
            "            )"
        )
        if variant == "reference":
            convert_rep = (
                "        for original, normalized in normalized_mapping.items():\n"
                "            if normalized == normed_value:\n"
                "                return original\n"
                "        for alias_key, target in self.aliases.items():\n"
                "            if self.normalize_choice(choice=alias_key, ctx=ctx) == normed_value:\n"
                "                return target\n"
                "        self.fail(\n"
                "            self.get_invalid_choice_message(value=value, ctx=ctx),\n"
                "            param=param,\n"
                "            ctx=ctx,\n"
                "        )"
            )
        elif variant == "alternative":
            # Build combined normalized lookup dict favoring canonical choices via setdefault
            convert_rep = (
                "        lookup: dict[str, _ValueT_co] = {}\n"
                "        for original, normalized in normalized_mapping.items():\n"
                "            lookup.setdefault(normalized, original)\n"
                "        for alias_key, target in self.aliases.items():\n"
                "            lookup.setdefault(self.normalize_choice(choice=alias_key, ctx=ctx), target)\n"
                "        if normed_value in lookup:\n"
                "            return lookup[normed_value]\n"
                "        self.fail(\n"
                "            self.get_invalid_choice_message(value=value, ctx=ctx),\n"
                "            param=param,\n"
                "            ctx=ctx,\n"
                "        )"
            )
        elif variant == "partial":
            # Defect: case-sensitive literal alias check only (fails on case_sensitive=False & token_normalize)
            convert_rep = (
                "        for original, normalized in normalized_mapping.items():\n"
                "            if normalized == normed_value:\n"
                "                return original\n"
                "        if isinstance(value, str) and value in self.aliases:\n"
                "            return self.aliases[value]\n"
                "        self.fail(self.get_invalid_choice_message(value=value, ctx=ctx), param=param, ctx=ctx)"
            )
        elif variant == "default_changed":
            # Defect: leaks aliases into get_metavar() help string
            convert_rep = (
                "        for original, normalized in normalized_mapping.items():\n"
                "            if normalized == normed_value:\n"
                "                return original\n"
                "        for alias_key, target in self.aliases.items():\n"
                "            if self.normalize_choice(choice=alias_key, ctx=ctx) == normed_value:\n"
                "                return target\n"
                "        self.fail(self.get_invalid_choice_message(value=value, ctx=ctx), param=param, ctx=ctx)"
            )
            src = _replace_once(
                src,
                "        else:\n            choices_str = \"|\".join(\n                [str(i) for i in self._normalized_mapping(ctx=ctx).values()]\n            )",
                "        else:\n            choices_str = \"|\".join(\n                [str(i) for i in self._normalized_mapping(ctx=ctx).values()] + list(self.aliases.keys())\n            )",
                "default_changed choice metavar leak",
            )
        elif variant == "interaction":
            # Defect: skips Enum target validation and returns raw alias string instead of target
            src = _replace_once(
                src,
                "        for _alias, _target in self.aliases.items():\n            if _target not in self.choices:\n                raise ValueError(f\"Alias {_alias!r} maps to unknown choice {_target!r}.\")",
                "",
                "interaction skip choice alias validation",
            )
            convert_rep = (
                "        for original, normalized in normalized_mapping.items():\n"
                "            if normalized == normed_value:\n"
                "                return original\n"
                "        for alias_key, target in self.aliases.items():\n"
                "            if self.normalize_choice(choice=alias_key, ctx=ctx) == normed_value:\n"
                "                return target\n"
                "        self.fail(self.get_invalid_choice_message(value=value, ctx=ctx), param=param, ctx=ctx)"
            )
        else:
            raise ValueError(f"Unknown variant {variant}")
        return _replace_once(src, convert_target, convert_rep, "choice_aliases convert")

    raise ValueError(f"Unsupported Click rule: {rule_id}")
