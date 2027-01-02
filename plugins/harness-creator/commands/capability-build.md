---
name: capability-build
description: ハーネスの監査・改善・新規作成を run-build-skill で実行する。
argument-hint: "audit <対象> | improve <対象> | create <kind> <名前> | --handoff <path>"
allowed-tools: Read, Skill, Bash
kind: command
version: 0.2.0
owner: team-platform
since: 2026-05-24
entrypoint: run-build-skill
---

引数を `run-build-skill` に渡す。呼出し例と成果物は [run-build-skill](../skills/run-build-skill/SKILL.md) を参照する。
