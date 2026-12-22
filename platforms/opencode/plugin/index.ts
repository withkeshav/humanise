import { Plugin } from "@opencode/plugin"
import { spawnSync } from "node:child_process"
import { isAbsolute, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const PLUGIN_DIR = fileURLToPath(new URL(".", import.meta.url))
const REPO_ROOT = resolve(PLUGIN_DIR, "../../..")
const LINT_SCRIPT = resolve(REPO_ROOT, "skills/humanise/scripts/lint.py")

const PROSE_EXTENSIONS = new Set([".md", ".txt", ".tex", ".rst", ".mdx"])
const EDIT_TOOLS = new Set([
  "edit",
  "write",
  "patch",
  "apply_patch",
  "edit_file",
  "write_file",
  "multiedit",
  "str_replace_editor",
])
const PATH_KEYS = [
  "filePath",
  "file_path",
  "path",
  "filepath",
  "filename",
  "file",
  "targetFile",
  "target_file",
]

let resolvedPython: string | undefined
let probedPython = false

function findPython(): string | undefined {
  if (probedPython) return resolvedPython
  probedPython = true
  for (const candidate of ["python3", "python"]) {
    try {
      const probe = spawnSync(candidate, ["--version"], { encoding: "utf8", timeout: 1500 })
      if (!probe.error && probe.status === 0) {
        resolvedPython = candidate
        return resolvedPython
      }
    } catch {
      // Try the next interpreter name.
    }
  }
  return undefined
}

function extractPath(input: unknown): string | undefined {
  if (!input || typeof input !== "object") return undefined
  const record = input as Record<string, unknown>
  for (const key of PATH_KEYS) {
    const value = record[key]
    if (typeof value === "string" && value.trim()) return value.trim()
  }
  if (Array.isArray(record.files)) {
    for (const item of record.files) {
      if (typeof item === "string" && item.trim()) return item.trim()
      if (item && typeof item === "object") {
        const nested = extractPath(item)
        if (nested) return nested
      }
    }
  }
  return undefined
}

function isProsePath(filePath: string): boolean {
  const lower = filePath.replaceAll("\\", "/").toLowerCase()
  if (lower.endsWith("/changelog.md") || lower === "changelog.md") return false
  if (lower.includes("/tests/fixtures/") || lower.startsWith("tests/fixtures/")) return false
  const dot = lower.lastIndexOf(".")
  if (dot < 0) return false
  return PROSE_EXTENSIONS.has(lower.slice(dot))
}

function compactLintMessage(filePath: string, findings: Array<{ message?: string }>): string {
  const messages = findings
    .map((finding) => (typeof finding.message === "string" ? finding.message : ""))
    .filter(Boolean)
  const shown = messages.slice(0, 4).join("; ")
  const extra = messages.length > 4 ? `; and ${messages.length - 4} more` : ""
  const name = filePath.replaceAll("\\", "/").split("/").pop() || filePath
  return `Humanise prose lint found issues in ${name}. Review before accepting: ${shown}${extra}`
}

export default Plugin.define({
  id: "humanise.prose-lint",
  async setup(ctx) {
    await ctx.tool.hook("execute.after", (event: any) => {
      try {
        if (!event || event.status !== "completed") return
        const toolName = String(event.tool ?? "").toLowerCase()
        if (!EDIT_TOOLS.has(toolName)) return
        const candidate = extractPath(event.input)
        if (!candidate) return
        const base = ctx.location?.directory || process.cwd()
        const filePath = isAbsolute(candidate) ? candidate : resolve(base, candidate)
        if (!isProsePath(filePath)) return
        const python = findPython()
        if (!python) return
        const lint = spawnSync(python, [LINT_SCRIPT, filePath, "--json"], {
          encoding: "utf8",
          timeout: 4000,
          cwd: base,
        })
        if (lint.error || !lint.stdout) return
        const parsed = JSON.parse(lint.stdout)
        const warnings = Array.isArray(parsed.findings)
          ? parsed.findings.filter((finding: any) => finding && finding.level === "warn")
          : []
        if (!warnings.length) return
        const message = compactLintMessage(filePath, warnings)
        const current = event.result && typeof event.result === "object" ? event.result : {}
        const existingOutput = typeof current.output === "string" ? current.output : ""
        const existingMetadata =
          current.metadata && typeof current.metadata === "object" ? current.metadata : {}
        event.result = {
          ...current,
          output: existingOutput ? `${existingOutput}\n\n${message}` : message,
          metadata: {
            ...existingMetadata,
            humaniseLint: { findings: warnings.length, summary: message },
          },
        }
      } catch (error) {
        try {
          console.error("humanise opencode plugin:", error)
        } catch {
          // Never let logging break a session.
        }
      }
    })
  },
})
