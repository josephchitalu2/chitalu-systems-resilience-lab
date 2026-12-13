"""Offline review of a synthetic directory snapshot for least-privilege risks."""
from __future__ import annotations
import json
import os
import re
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from . import json_bounds

MAX_INPUT_BYTES = 1_048_576
_USERNAME = re.compile(r"^[A-Za-z0-9._@-]{2,80}$")

class DirectoryReviewError(ValueError):
    """Invalid or unsafe directory inventory."""

def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DirectoryReviewError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result

def _read_json(path_text: str) -> Any:
    path = Path(path_text)
    if path.is_symlink():
        raise DirectoryReviewError("Directory snapshot must not be a symbolic link.")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise DirectoryReviewError("Directory snapshot must be a regular file.")
        if before.st_size > MAX_INPUT_BYTES:
            raise DirectoryReviewError("Directory snapshot exceeds the 1 MiB limit.")
        chunks, total = [], 0
        while True:
            chunk = os.read(fd, min(65536, MAX_INPUT_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_INPUT_BYTES:
                raise DirectoryReviewError("Directory snapshot exceeds the 1 MiB limit.")
            chunks.append(chunk)
        after = os.fstat(fd)
        identity_before = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        identity_after = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        if identity_before != identity_after:
            raise DirectoryReviewError("Directory snapshot changed while being read.")
        text = b"".join(chunks).decode("utf-8")
        try:
            json_bounds.check_depth(text)
        except json_bounds.JsonBoundsError as exc:
            raise DirectoryReviewError(str(exc)) from exc
        try:
            return json.loads(
                text,
                object_pairs_hook=_no_duplicate_keys,
                parse_constant=lambda value: (_ for _ in ()).throw(DirectoryReviewError(f"Invalid JSON constant: {value}")),
            )
        except RecursionError as exc:
            raise DirectoryReviewError("Directory snapshot exceeds the JSON nesting limit.") from exc
    finally:
        os.close(fd)

def _string_list(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item or len(item) > 100 for item in value):
        raise DirectoryReviewError(f"{field} must be an array of non-empty strings.")
    if len(set(value)) != len(value):
        raise DirectoryReviewError(f"{field} must not contain duplicates.")
    return value

def review_directory(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Return explainable review findings from a synthetic directory inventory."""
    required = {"version", "privileged_permissions", "groups", "users"}
    if not isinstance(snapshot, Mapping) or set(snapshot) != required:
        raise DirectoryReviewError("Snapshot must contain version, privileged_permissions, groups and users.")
    if type(snapshot["version"]) is not int or snapshot["version"] != 1:
        raise DirectoryReviewError("Only directory snapshot version 1 is supported.")

    privileged = set(_string_list(snapshot["privileged_permissions"], "privileged_permissions"))
    groups = snapshot["groups"]
    users = snapshot["users"]
    if not isinstance(groups, Mapping) or len(groups) > 500:
        raise DirectoryReviewError("groups must be an object with at most 500 entries.")
    if not isinstance(users, list) or len(users) > 5000:
        raise DirectoryReviewError("users must be an array with at most 5000 entries.")

    group_permissions: dict[str, set[str]] = {}
    for group_name, record in groups.items():
        if not isinstance(group_name, str) or not _USERNAME.fullmatch(group_name):
            raise DirectoryReviewError("Group names must be 2-80 safe characters.")
        if not isinstance(record, Mapping) or set(record) != {"permissions"}:
            raise DirectoryReviewError(f"Group {group_name} must contain only permissions.")
        group_permissions[group_name] = set(_string_list(record["permissions"], f"permissions for {group_name}"))

    seen_users = set()
    findings = []
    reviewed_users = []
    for index, user in enumerate(users):
        user_fields = {"username", "active", "groups", "direct_permissions", "last_login_days_ago"}
        if not isinstance(user, Mapping) or set(user) != user_fields:
            raise DirectoryReviewError(f"User {index + 1} has an invalid structure.")
        username = user["username"]
        active = user["active"]
        if not isinstance(username, str) or not _USERNAME.fullmatch(username):
            raise DirectoryReviewError(f"User {index + 1} has an invalid username.")
        if username.casefold() in seen_users:
            raise DirectoryReviewError(f"Duplicate username: {username}")
        seen_users.add(username.casefold())
        if not isinstance(active, bool):
            raise DirectoryReviewError(f"active for {username} must be boolean.")
        memberships = _string_list(user["groups"], f"groups for {username}")
        direct = _string_list(user["direct_permissions"], f"direct_permissions for {username}")
        last_login = user["last_login_days_ago"]
        if isinstance(last_login, bool) or not isinstance(last_login, int) or last_login < 0:
            raise DirectoryReviewError(f"last_login_days_ago for {username} must be a non-negative integer.")
        unknown = sorted(set(memberships) - set(group_permissions))
        if unknown:
            raise DirectoryReviewError(f"User {username} references unknown groups: {', '.join(unknown)}")

        effective = set(direct)
        for group_name in memberships:
            effective.update(group_permissions[group_name])
        effective_sorted = sorted(effective)
        reviewed_users.append({
            "username": username,
            "active": active,
            "groups": memberships,
            "effective_permissions": effective_sorted,
            "last_login_days_ago": last_login,
        })

        def add(code: str, severity: str, summary: str, evidence: list[str]) -> None:
            findings.append({
                "code": code, "severity": severity, "username": username,
                "summary": summary, "evidence": evidence,
            })

        if not active and effective:
            add("DISABLED_ACCOUNT_HAS_ACCESS", "HIGH",
                "Disabled account still inherits or holds permissions.",
                [f"effective_permissions={','.join(effective_sorted)}"])
        elevated = sorted(effective.intersection(privileged))
        if elevated:
            add("PRIVILEGED_PERMISSION_REVIEW", "HIGH",
                "Account has one or more permissions designated as privileged.",
                [f"privileged_permissions={','.join(elevated)}"])
        if direct:
            add("DIRECT_PERMISSION_GRANT", "MEDIUM",
                "Direct user grants bypass group-based access review and need justification.",
                [f"direct_permissions={','.join(sorted(direct))}"])
        if active and last_login >= 90 and effective:
            add("DORMANT_ACCOUNT_REVIEW", "MEDIUM",
                "Active account has not logged in for at least 90 days but retains access.",
                [f"last_login_days_ago={last_login}"])

    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    findings.sort(key=lambda item: (order[item["severity"]], item["username"], item["code"]))
    counts = {severity: sum(item["severity"] == severity for item in findings)
              for severity in ("HIGH", "MEDIUM", "LOW")}
    return {
        "schema_version": 1,
        "summary": {"users_reviewed": len(reviewed_users), "findings": len(findings), "by_severity": counts},
        "users": reviewed_users,
        "findings": findings,
        "limitations": [
            "This is a static review of a supplied synthetic snapshot, not a live directory query.",
            "Group nesting, conditional access, resource-specific ACLs and effective rights outside this snapshot are not evaluated.",
            "Findings are review prompts, not proof of compromise or policy violation."
        ],
    }

def review_file(path: str) -> dict[str, Any]:
    return review_directory(_read_json(path))
